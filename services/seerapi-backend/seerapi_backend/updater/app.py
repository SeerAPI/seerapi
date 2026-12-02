"""独立 Sidecar 快照更新服务：承载主动轮询生命周期与被动触发控制接口。"""

from collections.abc import AsyncIterator, Iterable
from contextlib import asynccontextmanager
import hashlib
import hmac
import json
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from ..snapshot import (
    DEFAULT_META_SCHEMA,
    DEFAULT_SNAPSHOT_SLOTS,
    create_database_engine,
)
from .core import (
    DEFAULT_MAX_DOWNLOAD_BYTES,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_REQUEST_TIMEOUT,
    SnapshotUpdateError,
    SnapshotUpdater,
    UpdaterConfig,
)
from .publisher import validate_slot_pair

AuthMethod = Literal['bearer', 'github']


def verify_bearer_token(header_value: str | None, expected_token: str | None) -> bool:
    """恒定时间校验 Authorization: Bearer <token>。"""
    if not header_value or not expected_token:
        return False
    scheme, _, token = header_value.partition(' ')
    if scheme.lower() != 'bearer' or not token:
        return False
    return hmac.compare_digest(token.strip(), expected_token)


def verify_github_signature(
    header_value: str | None,
    raw_body: bytes,
    webhook_secret: str | None,
) -> bool:
    """校验 GitHub Webhook 的 X-Hub-Signature-256（HMAC-SHA256）。"""
    if not header_value or not webhook_secret:
        return False
    prefix = 'sha256='
    if not header_value.startswith(prefix):
        return False
    expected = (
        prefix
        + hmac.new(
            webhook_secret.encode('utf-8'),
            raw_body,
            hashlib.sha256,
        ).hexdigest()
    )
    return hmac.compare_digest(header_value.strip(), expected)


def _authenticate_trigger(
    request: Request,
    raw_body: bytes,
    *,
    bearer_token: str | None,
    github_webhook_secret: str | None,
) -> AuthMethod:
    if not bearer_token and not github_webhook_secret:
        raise HTTPException(
            status_code=503,
            detail='未配置 SEERAPI_UPDATER_TOKEN 或 SEERAPI_GITHUB_WEBHOOK_SECRET，被动触发已禁用',
        )
    if verify_bearer_token(request.headers.get('authorization'), bearer_token):
        return 'bearer'
    if verify_github_signature(
        request.headers.get('x-hub-signature-256'),
        raw_body,
        github_webhook_secret,
    ):
        return 'github'
    raise HTTPException(status_code=401, detail='鉴权失败')


def _require_bearer_auth(
    request: Request,
    *,
    bearer_token: str | None,
) -> None:
    if not bearer_token:
        raise HTTPException(
            status_code=503,
            detail='未配置 SEERAPI_UPDATER_TOKEN，管理接口已禁用',
        )
    if not verify_bearer_token(request.headers.get('authorization'), bearer_token):
        raise HTTPException(status_code=401, detail='鉴权失败')


def _parse_force_flag(raw_body: bytes) -> bool:
    if not raw_body.strip():
        return False
    try:
        payload = json.loads(raw_body)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return False
    if isinstance(payload, dict) and isinstance(payload.get('force'), bool):
        return payload['force']
    return False


def create_updater_app(
    updater: SnapshotUpdater,
    *,
    bearer_token: str | None = None,
    github_webhook_secret: str | None = None,
    allowed_github_events: Iterable[str] = (),
    manage_lifecycle: bool = True,
) -> FastAPI:
    """创建独立 Sidecar 更新器的 FastAPI 控制应用。

    仅应部署在内网或通过网关受控暴露；不会阻塞主只读 API 服务。
    """
    normalized_events = frozenset(
        event.strip().lower() for event in allowed_github_events if event.strip()
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if manage_lifecycle:
            await updater.start()
        try:
            yield
        finally:
            if manage_lifecycle:
                await updater.stop()

    app = FastAPI(
        title='SeerAPI Snapshot Updater',
        version='2',
        lifespan=lifespan,
    )
    app.state.updater = updater

    @app.get('/healthz', summary='健康检查')
    async def healthz() -> dict[str, object]:
        return {
            'ok': True,
            'running': updater.is_running,
            'pending': updater.is_pending,
        }

    @app.get('/internal/snapshot/status', summary='查询更新器与活跃槽位状态')
    async def get_status(request: Request) -> dict[str, object]:
        if bearer_token is not None:
            _require_bearer_auth(request, bearer_token=bearer_token)
        return await updater.get_status_snapshot()

    @app.post(
        '/internal/snapshot/trigger',
        status_code=202,
        summary='被动触发远程快照更新（支持 Bearer Token 与 GitHub Webhook）',
    )
    async def trigger_update(request: Request) -> Response:
        raw_body = await request.body()
        auth_method = _authenticate_trigger(
            request,
            raw_body,
            bearer_token=bearer_token,
            github_webhook_secret=github_webhook_secret,
        )

        if auth_method == 'github':
            gh_event = request.headers.get('x-github-event', '').strip().lower()
            if gh_event == 'ping':
                return JSONResponse(status_code=200, content={'status': 'pong'})
            if normalized_events and gh_event and gh_event not in normalized_events:
                return JSONResponse(
                    status_code=200,
                    content={'accepted': False, 'status': 'ignored', 'event': gh_event},
                )
            trigger_reason = f'github:{gh_event}' if gh_event else 'github'
            force = False
        else:
            trigger_reason = 'webhook'
            force = _parse_force_flag(raw_body)

        receipt = updater.trigger(trigger_reason, force=force)
        return JSONResponse(
            status_code=202,
            content={
                'accepted': receipt.accepted,
                'status': receipt.status,
                'run_id': receipt.run_id,
                'trigger': trigger_reason,
                'force': force,
            },
        )

    @app.post('/internal/snapshot/rollback', summary='原子回滚至另一热备槽位')
    async def trigger_rollback(request: Request) -> dict[str, object]:
        _require_bearer_auth(request, bearer_token=bearer_token)
        try:
            info = await updater.rollback()
        except SnapshotUpdateError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {
            'active_schema': info.active_schema,
            'snapshot_hash': info.snapshot_hash,
            'switched_at': info.switched_at.isoformat() if info.switched_at else None,
        }

    return app


def _parse_bool_env(name: str, *, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _parse_float_env(name: str, *, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    return float(raw)


def _parse_int_env(name: str, *, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    return int(raw)


def _parse_slots_env(name: str) -> tuple[str, str]:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return DEFAULT_SNAPSHOT_SLOTS
    parts = [part.strip() for part in raw.split(',') if part.strip()]
    return validate_slot_pair(parts)


def create_default_updater_app() -> FastAPI:
    """供 Uvicorn --factory 启动独立 Sidecar 更新器使用。"""
    database_url = os.environ.get('SEERAPI_DATABASE_URL')
    if not database_url:
        raise RuntimeError('请设置 SEERAPI_DATABASE_URL，指向 PostgreSQL 异步连接串')
    snapshot_url = os.environ.get('SEERAPI_SNAPSHOT_URL')
    if not snapshot_url:
        raise RuntimeError(
            '请设置 SEERAPI_SNAPSHOT_URL，指向远程未压缩 SQLite 快照 URL'
        )

    checksum_url = os.environ.get('SEERAPI_SNAPSHOT_CHECKSUM_URL') or None
    download_headers: dict[str, str] = {}
    auth_token = os.environ.get('SEERAPI_SNAPSHOT_AUTH_TOKEN')
    if auth_token:
        download_headers['Authorization'] = f'Bearer {auth_token}'

    work_dir_raw = os.environ.get('SEERAPI_UPDATER_WORK_DIR')
    config = UpdaterConfig(
        snapshot_url=snapshot_url,
        checksum_url=checksum_url,
        download_headers=download_headers,
        meta_schema=os.environ.get('SEERAPI_META_SCHEMA', DEFAULT_META_SCHEMA),
        slots=_parse_slots_env('SEERAPI_SNAPSHOT_SLOTS'),
        poll_interval=_parse_float_env(
            'SEERAPI_UPDATE_INTERVAL', default=DEFAULT_POLL_INTERVAL
        ),
        update_on_startup=_parse_bool_env('SEERAPI_UPDATE_ON_STARTUP', default=True),
        request_timeout=_parse_float_env(
            'SEERAPI_UPDATER_TIMEOUT', default=DEFAULT_REQUEST_TIMEOUT
        ),
        max_download_bytes=_parse_int_env(
            'SEERAPI_UPDATER_MAX_BYTES', default=DEFAULT_MAX_DOWNLOAD_BYTES
        ),
        work_dir=Path(work_dir_raw) if work_dir_raw else None,
    )

    engine = create_database_engine(database_url)
    updater = SnapshotUpdater(config, pg_engine=engine)
    bearer_token = os.environ.get('SEERAPI_UPDATER_TOKEN') or None
    github_secret = os.environ.get('SEERAPI_GITHUB_WEBHOOK_SECRET') or None
    raw_events = os.environ.get('SEERAPI_GITHUB_WEBHOOK_EVENTS', '')
    allowed_events = tuple(
        item.strip() for item in raw_events.split(',') if item.strip()
    )

    app = create_updater_app(
        updater,
        bearer_token=bearer_token,
        github_webhook_secret=github_secret,
        allowed_github_events=allowed_events,
        manage_lifecycle=False,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        await updater.start()
        try:
            yield
        finally:
            await updater.stop()
            await engine.dispose()

    app.router.lifespan_context = lifespan
    return app


__all__ = [
    'AuthMethod',
    'create_default_updater_app',
    'create_updater_app',
    'verify_bearer_token',
    'verify_github_signature',
]
