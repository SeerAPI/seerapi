"""验证独立 Sidecar 快照更新器：主动轮询、指纹预检、单飞合并与 GitHub Webhook / Bearer 鉴权。"""

import asyncio
from contextlib import asynccontextmanager
from datetime import UTC, datetime
import hashlib
import hmac
import json
from pathlib import Path

from fastapi.testclient import TestClient
import httpx2
import pytest
from sqlalchemy import create_engine
from sqlmodel import Session, SQLModel

from seerapi_backend.updater import (
    ActiveSnapshotInfo,
    InvalidSnapshotError,
    PublishResult,
    SnapshotUpdater,
    UpdaterConfig,
    UpdaterStateRecord,
    create_default_updater_app,
    create_updater_app,
    parse_remote_checksum,
    validate_sqlite_file,
    verify_bearer_token,
    verify_github_signature,
)
from seerapi_backend.updater.cli import build_publish_parser, build_updater_parser
from seerapi_models import ApiMetadataORM, ErrorCodeORM, SnapshotHashResult


def _build_valid_sqlite_bytes(
    tmp_path: Path, name: str = 'valid.db', version: str = 'v1'
) -> bytes:
    path = tmp_path / name
    engine = create_engine(f'sqlite:///{path.as_posix()}')
    SQLModel.metadata.create_all(
        engine,
        tables=[ApiMetadataORM.__table__, ErrorCodeORM.__table__],
    )
    with Session(engine) as session:
        session.add(
            ApiMetadataORM(
                api_url='https://api.example.com',
                api_version='v2',
                generator_name='solaris',
                generator_version='2.0.0',
                generate_time=datetime(2026, 12, 1, tzinfo=UTC),
                data_version=version,
            )
        )
        session.add(ErrorCodeORM(id=1, name=version, message='测试'))
        session.commit()
    engine.dispose()
    return path.read_bytes()


class _MemoryStateStore:
    def __init__(self, *, lock_available: bool = True) -> None:
        self.schema_ensured = False
        self.state: UpdaterStateRecord | None = None
        self.active: ActiveSnapshotInfo | None = ActiveSnapshotInfo(
            active_schema='slot_a',
            snapshot_hash='a' * 64,
            switched_at=datetime(2026, 12, 1, tzinfo=UTC),
        )
        self.lock_available = lock_available
        self.rollback_calls = 0

    async def ensure_schema(self) -> None:
        self.schema_ensured = True

    async def load_state(self) -> UpdaterStateRecord | None:
        return self.state

    async def save_state(self, state: UpdaterStateRecord) -> None:
        self.state = state

    async def get_active(self) -> ActiveSnapshotInfo | None:
        return self.active

    async def rollback(self) -> ActiveSnapshotInfo:
        self.rollback_calls += 1
        assert self.active is not None
        next_slot = 'slot_b' if self.active.active_schema == 'slot_a' else 'slot_a'
        self.active = ActiveSnapshotInfo(
            active_schema=next_slot,
            snapshot_hash='b' * 64,
            switched_at=datetime(2026, 12, 1, 1, 0, tzinfo=UTC),
        )
        return self.active

    @asynccontextmanager
    async def acquire_lock(self):
        yield self.lock_available


def _fake_publish_result(
    slot: str = 'slot_b', snap_hash: str = 'f' * 64
) -> PublishResult:
    return PublishResult(
        target_schema=slot,
        previous_schema='slot_a',
        switched=True,
        imported_rows={'error_code': 1},
        hashes=SnapshotHashResult(snapshot_hash=snap_hash, resources={}),
    )


def _sign_github(body: bytes, secret: str) -> str:
    digest = hmac.new(secret.encode('utf-8'), body, hashlib.sha256).hexdigest()
    return f'sha256={digest}'


def test_parse_remote_checksum_formats():
    sample = 'A' * 64
    assert parse_remote_checksum(sample) == 'a' * 64
    assert parse_remote_checksum(f'{sample}  solaris.db\n') == 'a' * 64
    assert parse_remote_checksum(f'sha256:{sample}') == 'a' * 64
    assert parse_remote_checksum(json.dumps({'sha256': sample})) == 'a' * 64
    assert parse_remote_checksum(json.dumps({'hash': f'sha256:{sample}'})) == 'a' * 64

    with pytest.raises(ValueError, match='为空'):
        parse_remote_checksum('   ')
    with pytest.raises(ValueError, match='64 位'):
        parse_remote_checksum('not-a-hash')
    with pytest.raises(ValueError, match='SHA-256'):
        parse_remote_checksum(json.dumps({'version': '1.0'}))


def test_validate_sqlite_file_rejects_invalid_or_incomplete_files(tmp_path):
    valid = tmp_path / 'ok.db'
    valid.write_bytes(_build_valid_sqlite_bytes(tmp_path, 'seed.db'))
    validate_sqlite_file(valid)

    garbage = tmp_path / 'garbage.db'
    garbage.write_bytes(b'this is not a sqlite database file')
    with pytest.raises(InvalidSnapshotError, match='SQLite 3'):
        validate_sqlite_file(garbage)

    no_meta = tmp_path / 'no_meta.db'
    engine = create_engine(f'sqlite:///{no_meta.as_posix()}')
    ErrorCodeORM.__table__.create(engine)
    engine.dispose()
    with pytest.raises(InvalidSnapshotError, match='api_metadata'):
        validate_sqlite_file(no_meta)


def test_updater_checksum_url_skips_download_and_detects_mismatch(tmp_path):
    """远端指纹未变时零下载跳过；指纹不匹配时中止发布且不污染历史状态。"""
    db_bytes = _build_valid_sqlite_bytes(tmp_path, 'snap1.db', 'v1')
    db_sha = hashlib.sha256(db_bytes).hexdigest()
    remote_checksum = f'{db_sha}  solaris.db\n'
    requests_log: list[str] = []
    publish_calls: list[Path] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests_log.append(str(request.url))
        if request.url.path.endswith('.sha256'):
            return httpx2.Response(200, text=remote_checksum)
        return httpx2.Response(
            200,
            content=db_bytes,
            headers={'ETag': '"etag-v1"'},
        )

    store = _MemoryStateStore()

    async def fake_publish(path: Path) -> PublishResult:
        publish_calls.append(path)
        return _fake_publish_result()

    updater = SnapshotUpdater(
        UpdaterConfig(
            snapshot_url='https://example.com/solaris.db',
            checksum_url='https://example.com/solaris.db.sha256',
            poll_interval=0,
            update_on_startup=False,
        ),
        state_store=store,
        publish_fn=fake_publish,
        http_client_factory=lambda: httpx2.AsyncClient(
            transport=httpx2.MockTransport(handler)
        ),
    )

    async def scenario() -> None:
        # 1. 首次拉取：下载、校验指纹并发布。
        first = await updater.run_once(trigger='startup')
        assert first.outcome == 'succeeded'
        assert len(publish_calls) == 1
        assert store.state is not None
        assert store.state.source_sha256 == db_sha

        # 2. 指纹未变：仅请求 checksum_url，不下载 .db。
        requests_log.clear()
        second = await updater.run_once(trigger='poll')
        assert second.outcome == 'skipped'
        assert second.reason == 'checksum_unchanged'
        assert requests_log == ['https://example.com/solaris.db.sha256']
        assert len(publish_calls) == 1

        # 3. force=True：跳过指纹比对强制重新导入。
        forced = await updater.run_once(trigger='webhook', force=True)
        assert forced.outcome == 'succeeded'
        assert len(publish_calls) == 2

        # 4. 远端指纹与实际文件不一致：中止发布，保留旧 source_sha256。
        nonlocal remote_checksum
        remote_checksum = '0' * 64
        mismatch = await updater.run_once(trigger='poll')
        assert mismatch.outcome == 'failed'
        assert 'ChecksumMismatchError' in mismatch.error
        assert len(publish_calls) == 2
        assert store.state is not None
        assert store.state.source_sha256 == db_sha

    asyncio.run(scenario())


def test_updater_http_304_sha256_dedup_and_size_limit(tmp_path):
    """无指纹 URL 时支持 HTTP 304、文件 SHA-256 去重与下载体积上限保护。"""
    db_bytes = _build_valid_sqlite_bytes(tmp_path, 'snap2.db', 'v2')
    mode = 'normal'
    publish_count = 0

    def handler(request: httpx2.Request) -> httpx2.Response:
        if mode == 'not_modified' and request.headers.get('If-None-Match') == '"e2"':
            return httpx2.Response(304)
        if mode == 'too_large':
            return httpx2.Response(200, content=b'x' * (len(db_bytes) + 128))
        return httpx2.Response(
            200,
            content=db_bytes,
            headers={
                'ETag': '"e2"',
                'Last-Modified': 'Tue, 01 Dec 2026 00:00:00 GMT',
            },
        )

    store = _MemoryStateStore()

    async def fake_publish(path: Path) -> PublishResult:
        nonlocal publish_count
        publish_count += 1
        return _fake_publish_result()

    updater = SnapshotUpdater(
        UpdaterConfig(
            snapshot_url='https://example.com/solaris.db',
            poll_interval=0,
            update_on_startup=False,
            max_download_bytes=len(db_bytes) + 64,
        ),
        state_store=store,
        publish_fn=fake_publish,
        http_client_factory=lambda: httpx2.AsyncClient(
            transport=httpx2.MockTransport(handler)
        ),
    )

    async def scenario() -> None:
        nonlocal mode
        r1 = await updater.run_once(trigger='startup')
        assert r1.outcome == 'succeeded'
        assert publish_count == 1

        # 命中 304 跳过。
        mode = 'not_modified'
        r2 = await updater.run_once(trigger='poll')
        assert r2.outcome == 'skipped'
        assert r2.reason == 'http_304'
        assert publish_count == 1

        # 远端无视 If-None-Match 仍返 200 同内容：通过文件 SHA-256 去重跳过导库。
        mode = 'normal'
        r3 = await updater.run_once(trigger='poll')
        assert r3.outcome == 'skipped'
        assert r3.reason == 'sha256_unchanged'
        assert publish_count == 1

        # 超出大小上限：直接拒绝。
        mode = 'too_large'
        r4 = await updater.run_once(trigger='webhook', force=True)
        assert r4.outcome == 'failed'
        assert 'DownloadTooLargeError' in r4.error
        assert publish_count == 1

    asyncio.run(scenario())


def test_updater_single_flight_coalescing_and_lock_busy(tmp_path):
    """并发触发单飞合并且绝不重叠；分布式锁被占用时安全跳过。"""
    db_bytes = _build_valid_sqlite_bytes(tmp_path, 'snap3.db', 'v3')
    enter_first = asyncio.Event()
    release_first = asyncio.Event()
    active_runs = 0
    max_concurrency = 0
    call_count = 0

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, content=db_bytes)

    async def slow_publish(path: Path) -> PublishResult:
        nonlocal active_runs, max_concurrency, call_count
        call_count += 1
        active_runs += 1
        max_concurrency = max(max_concurrency, active_runs)
        if call_count == 1:
            enter_first.set()
            await release_first.wait()
        active_runs -= 1
        return _fake_publish_result()

    store = _MemoryStateStore()
    updater = SnapshotUpdater(
        UpdaterConfig(
            snapshot_url='https://example.com/solaris.db',
            poll_interval=0,
            update_on_startup=False,
        ),
        state_store=store,
        publish_fn=slow_publish,
        http_client_factory=lambda: httpx2.AsyncClient(
            transport=httpx2.MockTransport(handler)
        ),
    )

    async def scenario() -> None:
        await updater.start()
        try:
            r1 = updater.trigger('webhook', force=False)
            assert r1.status == 'started'
            await asyncio.wait_for(enter_first.wait(), timeout=2.0)

            # 执行期间连续触发 3 次（含 1 次 force=True），合并为 1 次后续重跑。
            q1 = updater.trigger('poll', force=False)
            q2 = updater.trigger('webhook', force=True)
            q3 = updater.trigger('webhook', force=False)
            assert q1.status == 'queued'
            assert q2.status == 'queued'
            assert q3.run_id == q1.run_id

            release_first.set()
            await asyncio.wait_for(updater.wait_until_idle(), timeout=5.0)
            assert call_count == 2
            assert max_concurrency == 1
        finally:
            await updater.stop()

        # 分布式锁被其他进程持有时直接跳过。
        store.lock_available = False
        busy = await updater.run_once(trigger='poll')
        assert busy.outcome == 'skipped'
        assert busy.reason == 'lock_busy'

    asyncio.run(scenario())


def test_updater_active_polling_runs_periodically(tmp_path):
    """主动模式支持启动检查与按 poll_interval 周期轮询。"""
    db_bytes = _build_valid_sqlite_bytes(tmp_path, 'poll.db', 'v1')
    request_count = 0

    def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal request_count
        request_count += 1
        return httpx2.Response(200, content=db_bytes)

    store = _MemoryStateStore()
    updater = SnapshotUpdater(
        UpdaterConfig(
            snapshot_url='https://example.com/solaris.db',
            poll_interval=0.05,
            update_on_startup=True,
        ),
        state_store=store,
        publish_fn=lambda path: asyncio.sleep(0, result=_fake_publish_result()),
        http_client_factory=lambda: httpx2.AsyncClient(
            transport=httpx2.MockTransport(handler)
        ),
    )

    async def scenario() -> None:
        await updater.start()
        try:
            await asyncio.sleep(0.2)
        finally:
            await updater.stop()
        # 至少包含 startup + 1 次周期 poll。
        assert request_count >= 2

    asyncio.run(scenario())


def test_updater_http_app_auth_github_webhook_and_rollback(tmp_path):
    """验证 Bearer Token、GitHub X-Hub-Signature-256、ping、事件过滤、回滚与 fail-closed。"""
    db_bytes = _build_valid_sqlite_bytes(tmp_path, 'http.db', 'v1')
    publish_calls = 0

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, content=db_bytes)

    async def fake_publish(path: Path) -> PublishResult:
        nonlocal publish_calls
        publish_calls += 1
        return _fake_publish_result()

    store = _MemoryStateStore()
    updater = SnapshotUpdater(
        UpdaterConfig(
            snapshot_url='https://example.com/solaris.db',
            poll_interval=0,
            update_on_startup=False,
        ),
        state_store=store,
        publish_fn=fake_publish,
        http_client_factory=lambda: httpx2.AsyncClient(
            transport=httpx2.MockTransport(handler)
        ),
    )

    # 1. 未配置任何密钥时 fail-closed 返回 503。
    locked_app = create_updater_app(updater, manage_lifecycle=False)
    with TestClient(locked_app) as client:
        assert client.post('/internal/snapshot/trigger').status_code == 503
        assert client.post('/internal/snapshot/rollback').status_code == 503
        assert client.get('/healthz').status_code == 200

    # 2. 同时启用 Bearer Token 与 GitHub Webhook Secret。
    bearer = 'secret-admin-token'
    gh_secret = 'gh-webhook-secret'
    app = create_updater_app(
        updater,
        bearer_token=bearer,
        github_webhook_secret=gh_secret,
        allowed_github_events=('release',),
    )
    with TestClient(app) as client:
        # 鉴权失败返回 401。
        assert client.post('/internal/snapshot/trigger').status_code == 401
        assert (
            client.post(
                '/internal/snapshot/trigger',
                headers={'Authorization': 'Bearer wrong'},
            ).status_code
            == 401
        )
        assert client.get('/internal/snapshot/status').status_code == 401

        # GitHub ping 事件：验签通过后返回 200 pong 且不触发更新。
        ping_body = b'{"zen":"Keep it logically awesome."}'
        ping_resp = client.post(
            '/internal/snapshot/trigger',
            content=ping_body,
            headers={
                'X-GitHub-Event': 'ping',
                'X-Hub-Signature-256': _sign_github(ping_body, gh_secret),
            },
        )
        assert ping_resp.status_code == 200
        assert ping_resp.json() == {'status': 'pong'}

        # 非白名单 GitHub 事件：返回 200 ignored。
        push_body = b'{"ref":"refs/heads/main"}'
        push_resp = client.post(
            '/internal/snapshot/trigger',
            content=push_body,
            headers={
                'X-GitHub-Event': 'push',
                'X-Hub-Signature-256': _sign_github(push_body, gh_secret),
            },
        )
        assert push_resp.status_code == 200
        assert push_resp.json()['status'] == 'ignored'

        # 错误 GitHub 签名返回 401。
        release_body = b'{"action":"published"}'
        assert (
            client.post(
                '/internal/snapshot/trigger',
                content=release_body,
                headers={
                    'X-GitHub-Event': 'release',
                    'X-Hub-Signature-256': _sign_github(release_body, 'wrong-secret'),
                },
            ).status_code
            == 401
        )

        # 合法 GitHub release Webhook 返回 202 Accepted（非阻塞）。
        rel_resp = client.post(
            '/internal/snapshot/trigger',
            content=release_body,
            headers={
                'X-GitHub-Event': 'release',
                'X-Hub-Signature-256': _sign_github(release_body, gh_secret),
            },
        )
        assert rel_resp.status_code == 202
        assert rel_resp.json()['accepted'] is True
        assert rel_resp.json()['trigger'] == 'github:release'

        # Bearer Token 触发支持 force=true。
        bearer_resp = client.post(
            '/internal/snapshot/trigger',
            json={'force': True},
            headers={'Authorization': f'Bearer {bearer}'},
        )
        assert bearer_resp.status_code == 202
        assert bearer_resp.json()['force'] is True

        # 状态查询需 Bearer Token。
        status_resp = client.get(
            '/internal/snapshot/status',
            headers={'Authorization': f'Bearer {bearer}'},
        )
        assert status_resp.status_code == 200
        assert status_resp.json()['active_snapshot']['active_schema'] == 'slot_a'

        # 回滚仅允许 Bearer Token，不接受 GitHub Webhook 签名。
        assert (
            client.post(
                '/internal/snapshot/rollback',
                content=release_body,
                headers={'X-Hub-Signature-256': _sign_github(release_body, gh_secret)},
            ).status_code
            == 401
        )
        rb_resp = client.post(
            '/internal/snapshot/rollback',
            headers={'Authorization': f'Bearer {bearer}'},
        )
        assert rb_resp.status_code == 200
        assert rb_resp.json()['active_schema'] == 'slot_b'
        assert store.rollback_calls == 1

    assert publish_calls >= 1


def test_auth_helpers_and_default_updater_app_env_validation(monkeypatch):
    assert verify_bearer_token('Bearer abc', 'abc')
    assert not verify_bearer_token('Basic abc', 'abc')
    assert not verify_bearer_token('Bearer xyz', 'abc')
    body = b'payload'
    assert verify_github_signature(_sign_github(body, 's'), body, 's')
    assert not verify_github_signature('sha1=deadbeef', body, 's')

    monkeypatch.delenv('SEERAPI_DATABASE_URL', raising=False)
    monkeypatch.delenv('SEERAPI_SNAPSHOT_URL', raising=False)
    with pytest.raises(RuntimeError, match='SEERAPI_DATABASE_URL'):
        create_default_updater_app()

    monkeypatch.setenv('SEERAPI_DATABASE_URL', 'postgresql+asyncpg://u:p@localhost/db')
    with pytest.raises(RuntimeError, match='SEERAPI_SNAPSHOT_URL'):
        create_default_updater_app()


def test_main_package_does_not_reexport_updater_and_cli_env_defaults(monkeypatch):
    import seerapi_backend

    # 主服务顶层包不得暴露更新器符号，确保未安装 updater extra 时可安全导入。
    assert 'SnapshotUpdater' not in seerapi_backend.__all__
    assert 'create_updater_app' not in seerapi_backend.__all__

    monkeypatch.setenv('SEERAPI_UPDATER_HOST', '0.0.0.0')
    monkeypatch.setenv('SEERAPI_UPDATER_PORT', '9090')
    updater_args = build_updater_parser().parse_args([])
    assert updater_args.host == '0.0.0.0'
    assert updater_args.port == 9090

    publish_args = build_publish_parser().parse_args(
        ['status', '--pg-url', 'postgresql+asyncpg://u:p@localhost/db']
    )
    assert publish_args.command == 'status'
    assert publish_args.pg_url == 'postgresql+asyncpg://u:p@localhost/db'
