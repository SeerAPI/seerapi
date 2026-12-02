"""独立快照自动更新器内核：远程拉取、指纹比对、完整性校验、单飞合并与双槽位切换。"""

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass, field
from datetime import UTC, datetime
import hashlib
import json
import logging
from pathlib import Path
import re
import sqlite3
import tempfile
import time
from typing import Literal, Protocol
from urllib.parse import urlsplit
import uuid

import httpx2
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from seerapi_models.core.hashing import DEFAULT_HASH_BATCH_SIZE

from ..snapshot import (
    DEFAULT_META_SCHEMA,
    DEFAULT_SNAPSHOT_SLOTS,
    validate_pg_identifier,
)
from .publisher import (
    DEFAULT_INSERT_BATCH_SIZE,
    ActiveSnapshotInfo,
    PublishResult,
    ensure_meta_table,
    get_active_snapshot,
    publish_sqlite_snapshot,
    rollback_snapshot,
    validate_slot_pair,
)

logger = logging.getLogger(__name__)

UPDATER_STATE_TABLE = 'updater_state'
DEFAULT_POLL_INTERVAL = 600.0
DEFAULT_REQUEST_TIMEOUT = 120.0
DEFAULT_MAX_DOWNLOAD_BYTES = 512 * 1024 * 1024
DEFAULT_ADVISORY_LOCK_KEY = 'seerapi_snapshot_updater'

_SQLITE_HEADER = b'SQLite format 3\x00'
_SHA256_HEX_RE = re.compile(r'^[0-9a-fA-F]{64}$')
_DOWNLOAD_CHUNK_SIZE = 1024 * 1024

UpdaterStatus = Literal['idle', 'running', 'succeeded', 'skipped', 'failed']
RunOutcome = Literal['succeeded', 'skipped', 'failed']


class SnapshotUpdateError(RuntimeError):
    """快照拉取、校验或发布过程中的业务错误。"""


class ChecksumMismatchError(SnapshotUpdateError):
    """下载后的快照 SHA-256 与远端指纹不一致。"""


class DownloadTooLargeError(SnapshotUpdateError):
    """远端快照超过允许的最大下载体积。"""


class InvalidSnapshotError(SnapshotUpdateError):
    """下载的文件不是有效或完整的 Solaris SQLite 快照。"""


def validate_http_url(url: str, *, label: str = 'URL') -> str:
    """校验远程快照/指纹地址必须是合法的 HTTP(S) URL。"""
    parsed = urlsplit(url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname:
        raise ValueError(f'{label} 必须是合法的 HTTP(S) URL：{url!r}')
    return url


def _normalize_sha256_token(token: str) -> str | None:
    candidate = token.strip()
    if candidate.lower().startswith('sha256:'):
        candidate = candidate[7:].strip()
    if _SHA256_HEX_RE.fullmatch(candidate):
        return candidate.lower()
    return None


def parse_remote_checksum(raw: str) -> str:
    """解析远端指纹响应，支持纯 hex、sha256sum 行、sha256: 前缀以及 JSON 对象。"""
    text_body = raw.strip()
    if not text_body:
        raise ValueError('远端指纹响应为空')

    if text_body.startswith('{'):
        try:
            payload = json.loads(text_body)
        except json.JSONDecodeError as exc:
            raise ValueError(f'远端指纹 JSON 无法解析：{exc}') from exc
        if isinstance(payload, dict):
            lowered = {str(k).lower(): v for k, v in payload.items()}
            for key in ('sha256', 'hash', 'checksum', 'digest'):
                value = lowered.get(key)
                if isinstance(value, str):
                    normalized = _normalize_sha256_token(value)
                    if normalized is not None:
                        return normalized
        raise ValueError('远端指纹 JSON 中未找到有效的 64 位 SHA-256 字段')

    first_line = text_body.splitlines()[0].strip()
    first_token = first_line.split()[0] if first_line else ''
    normalized = _normalize_sha256_token(first_token)
    if normalized is None:
        raise ValueError(f'无法从远端指纹响应解析 64 位 SHA-256：{first_line!r}')
    return normalized


def validate_sqlite_file(sqlite_path: Path) -> None:
    """校验下载文件是否为结构完整且包含 api_metadata 的 SQLite 快照。"""
    if not sqlite_path.is_file():
        raise InvalidSnapshotError(f'快照文件不存在：{sqlite_path}')
    size = sqlite_path.stat().st_size
    if size < len(_SQLITE_HEADER):
        raise InvalidSnapshotError(f'快照文件过小（{size} 字节），不是合法 SQLite 文件')
    with sqlite_path.open('rb') as fp:
        header = fp.read(len(_SQLITE_HEADER))
    if header != _SQLITE_HEADER:
        raise InvalidSnapshotError('快照文件头不是有效的 SQLite 3 格式')

    conn = sqlite3.connect(
        f'file:{sqlite_path.resolve().as_posix()}?mode=ro',
        uri=True,
    )
    try:
        check_row = conn.execute('PRAGMA quick_check(1)').fetchone()
        if check_row is None or check_row[0] != 'ok':
            detail = check_row[0] if check_row else '未知错误'
            raise InvalidSnapshotError(f'SQLite 完整性检查失败：{detail}')
        has_metadata = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'api_metadata'"
        ).fetchone()
        if has_metadata is None:
            raise InvalidSnapshotError('SQLite 快照缺少 api_metadata 表')
        meta_count = conn.execute('SELECT COUNT(*) FROM api_metadata').fetchone()
        if meta_count is None or int(meta_count[0]) < 1:
            raise InvalidSnapshotError('SQLite 快照的 api_metadata 表为空')
    except sqlite3.DatabaseError as exc:
        raise InvalidSnapshotError(f'读取 SQLite 快照失败：{exc}') from exc
    finally:
        conn.close()


@dataclass(frozen=True)
class UpdaterConfig:
    """自动更新器配置。"""

    snapshot_url: str
    checksum_url: str | None = None
    download_headers: Mapping[str, str] = field(default_factory=dict)
    meta_schema: str = DEFAULT_META_SCHEMA
    slots: tuple[str, str] = DEFAULT_SNAPSHOT_SLOTS
    poll_interval: float = DEFAULT_POLL_INTERVAL
    update_on_startup: bool = True
    request_timeout: float = DEFAULT_REQUEST_TIMEOUT
    max_download_bytes: int = DEFAULT_MAX_DOWNLOAD_BYTES
    insert_batch_size: int = DEFAULT_INSERT_BATCH_SIZE
    hash_batch_size: int = DEFAULT_HASH_BATCH_SIZE
    advisory_lock_key: str = DEFAULT_ADVISORY_LOCK_KEY
    work_dir: Path | None = None

    def __post_init__(self) -> None:
        validate_http_url(self.snapshot_url, label='snapshot_url')
        if self.checksum_url is not None:
            validate_http_url(self.checksum_url, label='checksum_url')
        validate_pg_identifier(self.meta_schema, label='元数据 schema')
        validate_slot_pair(self.slots)
        if self.request_timeout <= 0:
            raise ValueError('request_timeout 必须为正数')
        if self.max_download_bytes <= 0:
            raise ValueError('max_download_bytes 必须为正整数')
        if self.insert_batch_size <= 0 or self.hash_batch_size <= 0:
            raise ValueError('批大小必须为正整数')


@dataclass(frozen=True)
class UpdaterStateRecord:
    """持久化在 PG meta.updater_state 中的单行运行状态。"""

    status: UpdaterStatus = 'idle'
    source_url: str = ''
    source_etag: str = ''
    source_last_modified: str = ''
    source_sha256: str = ''
    last_trigger: str = ''
    last_attempt_at: datetime | None = None
    last_success_at: datetime | None = None
    last_duration_ms: int | None = None
    last_error: str = ''


@dataclass(frozen=True)
class TriggerReceipt:
    """被动/主动触发后立即返回的非阻塞受理凭证。"""

    accepted: bool
    status: Literal['started', 'queued']
    run_id: str


@dataclass(frozen=True)
class UpdateRunResult:
    """单次更新执行结果。"""

    run_id: str
    trigger: str
    outcome: RunOutcome
    reason: str
    duration_ms: int
    source_sha256: str = ''
    target_schema: str | None = None
    snapshot_hash: str = ''
    error: str = ''


class UpdaterStateStore(Protocol):
    """更新器状态持久化与分布式锁协议（默认使用 PostgreSQL）。"""

    async def ensure_schema(self) -> None: ...

    async def load_state(self) -> UpdaterStateRecord | None: ...

    async def save_state(self, state: UpdaterStateRecord) -> None: ...

    async def get_active(self) -> ActiveSnapshotInfo | None: ...

    async def rollback(self) -> ActiveSnapshotInfo: ...

    def acquire_lock(self) -> AsyncIterator[bool]: ...


class PgUpdaterStateStore:
    """基于 PostgreSQL meta schema 与会话级 Advisory Lock 的状态存储。"""

    def __init__(
        self,
        engine: AsyncEngine,
        *,
        meta_schema: str = DEFAULT_META_SCHEMA,
        slots: tuple[str, str] = DEFAULT_SNAPSHOT_SLOTS,
        advisory_lock_key: str = DEFAULT_ADVISORY_LOCK_KEY,
    ) -> None:
        self._engine = engine
        self._meta_schema = validate_pg_identifier(meta_schema, label='元数据 schema')
        self._slots = validate_slot_pair(slots)
        self._lock_key = advisory_lock_key

    async def ensure_schema(self) -> None:
        async with self._engine.begin() as conn:
            await ensure_meta_table(conn, meta_schema=self._meta_schema)
            await conn.execute(
                text(
                    f'CREATE TABLE IF NOT EXISTS '
                    f'"{self._meta_schema}"."{UPDATER_STATE_TABLE}" ('
                    '  id smallint PRIMARY KEY CHECK (id = 1),'
                    "  status text NOT NULL DEFAULT 'idle',"
                    "  source_url text NOT NULL DEFAULT '',"
                    "  source_etag text NOT NULL DEFAULT '',"
                    "  source_last_modified text NOT NULL DEFAULT '',"
                    "  source_sha256 text NOT NULL DEFAULT '',"
                    "  last_trigger text NOT NULL DEFAULT '',"
                    '  last_attempt_at timestamptz,'
                    '  last_success_at timestamptz,'
                    '  last_duration_ms integer,'
                    "  last_error text NOT NULL DEFAULT ''"
                    ')'
                )
            )

    async def load_state(self) -> UpdaterStateRecord | None:
        async with self._engine.connect() as conn:
            row = (
                await conn.execute(
                    text(
                        'SELECT status, source_url, source_etag, source_last_modified, '
                        'source_sha256, last_trigger, last_attempt_at, last_success_at, '
                        'last_duration_ms, last_error '
                        f'FROM "{self._meta_schema}"."{UPDATER_STATE_TABLE}" '
                        'WHERE id = 1'
                    )
                )
            ).first()
        if row is None:
            return None
        return UpdaterStateRecord(
            status=row[0],
            source_url=str(row[1] or ''),
            source_etag=str(row[2] or ''),
            source_last_modified=str(row[3] or ''),
            source_sha256=str(row[4] or ''),
            last_trigger=str(row[5] or ''),
            last_attempt_at=row[6],
            last_success_at=row[7],
            last_duration_ms=row[8],
            last_error=str(row[9] or ''),
        )

    async def save_state(self, state: UpdaterStateRecord) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(
                text(
                    f'INSERT INTO "{self._meta_schema}"."{UPDATER_STATE_TABLE}" ('
                    '  id, status, source_url, source_etag, source_last_modified, '
                    '  source_sha256, last_trigger, last_attempt_at, last_success_at, '
                    '  last_duration_ms, last_error'
                    ') VALUES ('
                    '  1, :status, :source_url, :source_etag, :source_last_modified, '
                    '  :source_sha256, :last_trigger, :last_attempt_at, :last_success_at, '
                    '  :last_duration_ms, :last_error'
                    ') ON CONFLICT (id) DO UPDATE SET '
                    '  status = EXCLUDED.status,'
                    '  source_url = EXCLUDED.source_url,'
                    '  source_etag = EXCLUDED.source_etag,'
                    '  source_last_modified = EXCLUDED.source_last_modified,'
                    '  source_sha256 = EXCLUDED.source_sha256,'
                    '  last_trigger = EXCLUDED.last_trigger,'
                    '  last_attempt_at = EXCLUDED.last_attempt_at,'
                    '  last_success_at = EXCLUDED.last_success_at,'
                    '  last_duration_ms = EXCLUDED.last_duration_ms,'
                    '  last_error = EXCLUDED.last_error'
                ),
                {
                    'status': state.status,
                    'source_url': state.source_url,
                    'source_etag': state.source_etag,
                    'source_last_modified': state.source_last_modified,
                    'source_sha256': state.source_sha256,
                    'last_trigger': state.last_trigger,
                    'last_attempt_at': state.last_attempt_at,
                    'last_success_at': state.last_success_at,
                    'last_duration_ms': state.last_duration_ms,
                    'last_error': state.last_error,
                },
            )

    async def get_active(self) -> ActiveSnapshotInfo | None:
        async with self._engine.connect() as conn:
            return await get_active_snapshot(conn, meta_schema=self._meta_schema)

    async def rollback(self) -> ActiveSnapshotInfo:
        return await rollback_snapshot(
            self._engine,
            meta_schema=self._meta_schema,
            slots=self._slots,
        )

    @asynccontextmanager
    async def acquire_lock(self) -> AsyncIterator[bool]:
        """使用独立连接持有 PG 会话级咨询锁，避免多实例或手工发布冲突。"""
        async with self._engine.connect() as conn:
            acquired = bool(
                await conn.scalar(
                    text('SELECT pg_try_advisory_lock(hashtext(:key))'),
                    {'key': self._lock_key},
                )
            )
            if not acquired:
                yield False
                return
            try:
                yield True
            finally:
                with suppress(Exception):
                    await conn.execute(
                        text('SELECT pg_advisory_unlock(hashtext(:key))'),
                        {'key': self._lock_key},
                    )


PublishCallable = Callable[[Path], Awaitable[PublishResult]]
HttpClientFactory = Callable[[], httpx2.AsyncClient]


@dataclass(frozen=True)
class _DownloadResult:
    not_modified: bool
    file_path: Path | None = None
    sha256: str = ''
    etag: str = ''
    last_modified: str = ''


class SnapshotUpdater:
    """独立 Sidecar 快照自动更新调度器。

    - 主动触发：后台按 poll_interval 定期检查远端指纹 / HTTP 条件请求。
    - 被动触发：通过 trigger() 立即返回受理凭证，后台单飞合并执行。
    - 并发保护：进程内单飞合并（最多排队 1 次），进程间由 PG Advisory Lock 互斥。
    """

    def __init__(
        self,
        config: UpdaterConfig,
        *,
        pg_engine: AsyncEngine | None = None,
        state_store: UpdaterStateStore | None = None,
        publish_fn: PublishCallable | None = None,
        http_client_factory: HttpClientFactory | None = None,
    ) -> None:
        if state_store is None:
            if pg_engine is None:
                raise ValueError('必须提供 pg_engine 或自定义 state_store')
            state_store = PgUpdaterStateStore(
                pg_engine,
                meta_schema=config.meta_schema,
                slots=config.slots,
                advisory_lock_key=config.advisory_lock_key,
            )
        if publish_fn is None:
            if pg_engine is None:
                raise ValueError('必须提供 pg_engine 或自定义 publish_fn')
            engine = pg_engine

            async def _default_publish(sqlite_path: Path) -> PublishResult:
                return await publish_sqlite_snapshot(
                    engine,
                    sqlite_path,
                    meta_schema=config.meta_schema,
                    slots=config.slots,
                    insert_batch_size=config.insert_batch_size,
                    hash_batch_size=config.hash_batch_size,
                    switch=True,
                )

            publish_fn = _default_publish

        if http_client_factory is None:
            timeout = httpx2.Timeout(config.request_timeout)
            headers = dict(config.download_headers)

            def _default_http_client() -> httpx2.AsyncClient:
                return httpx2.AsyncClient(
                    timeout=timeout,
                    headers=headers,
                    follow_redirects=True,
                )

            http_client_factory = _default_http_client

        self.config = config
        self._store = state_store
        self._publish_fn = publish_fn
        self._http_client_factory = http_client_factory

        self._wakeup = asyncio.Event()
        self._stop_event = asyncio.Event()
        self._idle_event = asyncio.Event()
        self._idle_event.set()

        self._running = False
        self._pending = False
        self._pending_force = False
        self._pending_trigger = ''
        self._pending_run_id: str | None = None
        self._current_run_id: str | None = None
        self._last_result: UpdateRunResult | None = None

        self._worker_task: asyncio.Task[None] | None = None
        self._poll_task: asyncio.Task[None] | None = None

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def is_pending(self) -> bool:
        return self._pending

    @property
    def current_run_id(self) -> str | None:
        return self._current_run_id

    @property
    def last_result(self) -> UpdateRunResult | None:
        return self._last_result

    async def start(self) -> None:
        """初始化元数据表并启动后台执行循环与主动轮询循环。"""
        if self._worker_task is not None:
            return
        await self._store.ensure_schema()
        self._stop_event.clear()
        self._worker_task = asyncio.create_task(
            self._worker_loop(), name='seerapi-snapshot-updater-worker'
        )
        if self.config.update_on_startup:
            self.trigger('startup', force=False)
        if self.config.poll_interval > 0:
            self._poll_task = asyncio.create_task(
                self._poll_loop(), name='seerapi-snapshot-updater-poll'
            )

    async def stop(self) -> None:
        """优雅停止轮询与后台工作协程。"""
        self._stop_event.set()
        self._wakeup.set()
        tasks = [
            task for task in (self._poll_task, self._worker_task) if task is not None
        ]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._poll_task = None
        self._worker_task = None
        self._running = False
        self._pending = False
        self._idle_event.set()

    def trigger(self, reason: str, *, force: bool = False) -> TriggerReceipt:
        """非阻塞提交一次更新任务；若当前正在执行，则合并为单次后续重试。"""
        if self._pending:
            self._pending_force = self._pending_force or force
            run_id = self._pending_run_id or uuid.uuid4().hex[:12]
            self._pending_run_id = run_id
            return TriggerReceipt(accepted=True, status='queued', run_id=run_id)

        run_id = uuid.uuid4().hex[:12]
        self._pending = True
        self._pending_force = force
        self._pending_trigger = reason
        self._pending_run_id = run_id
        self._idle_event.clear()
        self._wakeup.set()
        status: Literal['started', 'queued'] = 'queued' if self._running else 'started'
        return TriggerReceipt(accepted=True, status=status, run_id=run_id)

    async def wait_until_idle(self) -> None:
        """等待当前及已排队的更新任务全部结束（主要用于测试与优雅停机）。"""
        await self._idle_event.wait()

    async def get_status_snapshot(self) -> dict[str, object]:
        """汇总当前活跃槽位、持久化状态与内存队列状态。"""
        active = await self._store.get_active()
        persisted = await self._store.load_state()
        return {
            'running': self._running,
            'pending': self._pending,
            'current_run_id': self._current_run_id,
            'snapshot_url': self.config.snapshot_url,
            'checksum_url': self.config.checksum_url,
            'poll_interval': self.config.poll_interval,
            'active_snapshot': (
                {
                    'active_schema': active.active_schema,
                    'snapshot_hash': active.snapshot_hash,
                    'switched_at': (
                        active.switched_at.isoformat() if active.switched_at else None
                    ),
                }
                if active is not None
                else None
            ),
            'updater_state': (
                {
                    'status': persisted.status,
                    'source_url': persisted.source_url,
                    'source_etag': persisted.source_etag,
                    'source_last_modified': persisted.source_last_modified,
                    'source_sha256': persisted.source_sha256,
                    'last_trigger': persisted.last_trigger,
                    'last_attempt_at': (
                        persisted.last_attempt_at.isoformat()
                        if persisted.last_attempt_at
                        else None
                    ),
                    'last_success_at': (
                        persisted.last_success_at.isoformat()
                        if persisted.last_success_at
                        else None
                    ),
                    'last_duration_ms': persisted.last_duration_ms,
                    'last_error': persisted.last_error,
                }
                if persisted is not None
                else None
            ),
        }

    async def rollback(self) -> ActiveSnapshotInfo:
        """持有分布式锁时原子切回另一热备槽位，防止与正在进行的导入冲突。"""
        async with self._store.acquire_lock() as acquired:
            if not acquired:
                raise SnapshotUpdateError('已有快照更新任务正在运行，请稍后再执行回滚')
            return await self._store.rollback()

    async def _poll_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=self.config.poll_interval,
                )
            except TimeoutError:
                self.trigger('poll', force=False)

    async def _worker_loop(self) -> None:
        while not self._stop_event.is_set():
            await self._wakeup.wait()
            if self._stop_event.is_set():
                break
            while self._pending and not self._stop_event.is_set():
                trigger = self._pending_trigger
                force = self._pending_force
                run_id = self._pending_run_id or uuid.uuid4().hex[:12]
                self._pending = False
                self._pending_force = False
                self._pending_trigger = ''
                self._pending_run_id = None
                self._wakeup.clear()

                self._running = True
                self._current_run_id = run_id
                try:
                    self._last_result = await self.run_once(
                        trigger=trigger,
                        force=force,
                        run_id=run_id,
                    )
                except asyncio.CancelledError:
                    raise
                except Exception:
                    logger.exception('快照更新任务 %s 出现未预期异常', run_id)
                finally:
                    self._running = False
                    self._current_run_id = None
            if not self._pending:
                self._idle_event.set()

    async def run_once(
        self,
        *,
        trigger: str = 'manual',
        force: bool = False,
        run_id: str | None = None,
    ) -> UpdateRunResult:
        """执行单次完整的检查、下载、校验、导入与切换流程。"""
        resolved_run_id = run_id or uuid.uuid4().hex[:12]
        started = time.monotonic()
        attempt_at = datetime.now(UTC)

        async with self._store.acquire_lock() as acquired:
            if not acquired:
                duration_ms = int((time.monotonic() - started) * 1000)
                logger.info(
                    '跳过更新任务 %s：其他更新实例已持有分布式锁', resolved_run_id
                )
                return UpdateRunResult(
                    run_id=resolved_run_id,
                    trigger=trigger,
                    outcome='skipped',
                    reason='lock_busy',
                    duration_ms=duration_ms,
                )

            prev = await self._store.load_state() or UpdaterStateRecord()
            same_source = prev.source_url == self.config.snapshot_url
            await self._store.save_state(
                UpdaterStateRecord(
                    status='running',
                    source_url=prev.source_url or self.config.snapshot_url,
                    source_etag=prev.source_etag,
                    source_last_modified=prev.source_last_modified,
                    source_sha256=prev.source_sha256,
                    last_trigger=trigger,
                    last_attempt_at=attempt_at,
                    last_success_at=prev.last_success_at,
                    last_duration_ms=prev.last_duration_ms,
                    last_error=prev.last_error,
                )
            )

            try:
                async with self._http_client_factory() as client:
                    expected_sha256: str | None = None
                    if self.config.checksum_url is not None:
                        expected_sha256 = await self._fetch_remote_checksum(client)
                        if (
                            not force
                            and same_source
                            and prev.source_sha256
                            and prev.source_sha256 == expected_sha256
                        ):
                            duration_ms = int((time.monotonic() - started) * 1000)
                            await self._store.save_state(
                                UpdaterStateRecord(
                                    status='skipped',
                                    source_url=self.config.snapshot_url,
                                    source_etag=prev.source_etag,
                                    source_last_modified=prev.source_last_modified,
                                    source_sha256=prev.source_sha256,
                                    last_trigger=trigger,
                                    last_attempt_at=attempt_at,
                                    last_success_at=prev.last_success_at,
                                    last_duration_ms=duration_ms,
                                    last_error='',
                                )
                            )
                            return UpdateRunResult(
                                run_id=resolved_run_id,
                                trigger=trigger,
                                outcome='skipped',
                                reason='checksum_unchanged',
                                duration_ms=duration_ms,
                                source_sha256=expected_sha256,
                            )

                    with tempfile.TemporaryDirectory(
                        prefix='seerapi-snapshot-',
                        dir=self.config.work_dir,
                    ) as tmp_dir_name:
                        download = await self._download_snapshot(
                            client,
                            Path(tmp_dir_name),
                            if_none_match=(
                                prev.source_etag
                                if (
                                    not force
                                    and same_source
                                    and expected_sha256 is None
                                    and prev.source_etag
                                )
                                else None
                            ),
                            if_modified_since=(
                                prev.source_last_modified
                                if (
                                    not force
                                    and same_source
                                    and expected_sha256 is None
                                    and prev.source_last_modified
                                )
                                else None
                            ),
                        )

                        if download.not_modified:
                            duration_ms = int((time.monotonic() - started) * 1000)
                            await self._store.save_state(
                                UpdaterStateRecord(
                                    status='skipped',
                                    source_url=self.config.snapshot_url,
                                    source_etag=prev.source_etag,
                                    source_last_modified=prev.source_last_modified,
                                    source_sha256=prev.source_sha256,
                                    last_trigger=trigger,
                                    last_attempt_at=attempt_at,
                                    last_success_at=prev.last_success_at,
                                    last_duration_ms=duration_ms,
                                    last_error='',
                                )
                            )
                            return UpdateRunResult(
                                run_id=resolved_run_id,
                                trigger=trigger,
                                outcome='skipped',
                                reason='http_304',
                                duration_ms=duration_ms,
                                source_sha256=prev.source_sha256,
                            )

                        assert download.file_path is not None
                        if (
                            expected_sha256 is not None
                            and download.sha256 != expected_sha256
                        ):
                            raise ChecksumMismatchError(
                                f'快照文件 SHA-256 校验失败：期望 {expected_sha256}，'
                                f'实际 {download.sha256}'
                            )

                        if (
                            not force
                            and same_source
                            and prev.source_sha256
                            and prev.source_sha256 == download.sha256
                        ):
                            duration_ms = int((time.monotonic() - started) * 1000)
                            await self._store.save_state(
                                UpdaterStateRecord(
                                    status='skipped',
                                    source_url=self.config.snapshot_url,
                                    source_etag=download.etag or prev.source_etag,
                                    source_last_modified=(
                                        download.last_modified
                                        or prev.source_last_modified
                                    ),
                                    source_sha256=download.sha256,
                                    last_trigger=trigger,
                                    last_attempt_at=attempt_at,
                                    last_success_at=prev.last_success_at,
                                    last_duration_ms=duration_ms,
                                    last_error='',
                                )
                            )
                            return UpdateRunResult(
                                run_id=resolved_run_id,
                                trigger=trigger,
                                outcome='skipped',
                                reason='sha256_unchanged',
                                duration_ms=duration_ms,
                                source_sha256=download.sha256,
                            )

                        await asyncio.to_thread(
                            validate_sqlite_file, download.file_path
                        )
                        publish_result = await self._publish_fn(download.file_path)

                duration_ms = int((time.monotonic() - started) * 1000)
                finished_at = datetime.now(UTC)
                await self._store.save_state(
                    UpdaterStateRecord(
                        status='succeeded',
                        source_url=self.config.snapshot_url,
                        source_etag=download.etag,
                        source_last_modified=download.last_modified,
                        source_sha256=download.sha256,
                        last_trigger=trigger,
                        last_attempt_at=attempt_at,
                        last_success_at=finished_at,
                        last_duration_ms=duration_ms,
                        last_error='',
                    )
                )
                logger.info(
                    '快照更新完成 run_id=%s slot=%s snapshot_hash=%s duration_ms=%d',
                    resolved_run_id,
                    publish_result.target_schema,
                    publish_result.hashes.snapshot_hash[:12],
                    duration_ms,
                )
                return UpdateRunResult(
                    run_id=resolved_run_id,
                    trigger=trigger,
                    outcome='succeeded',
                    reason='published',
                    duration_ms=duration_ms,
                    source_sha256=download.sha256,
                    target_schema=publish_result.target_schema,
                    snapshot_hash=publish_result.hashes.snapshot_hash,
                )
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                duration_ms = int((time.monotonic() - started) * 1000)
                error_text = f'{type(exc).__name__}: {exc}'
                logger.exception(
                    '快照更新失败 run_id=%s: %s', resolved_run_id, error_text
                )
                await self._store.save_state(
                    UpdaterStateRecord(
                        status='failed',
                        source_url=prev.source_url,
                        source_etag=prev.source_etag,
                        source_last_modified=prev.source_last_modified,
                        source_sha256=prev.source_sha256,
                        last_trigger=trigger,
                        last_attempt_at=attempt_at,
                        last_success_at=prev.last_success_at,
                        last_duration_ms=duration_ms,
                        last_error=error_text,
                    )
                )
                return UpdateRunResult(
                    run_id=resolved_run_id,
                    trigger=trigger,
                    outcome='failed',
                    reason='error',
                    duration_ms=duration_ms,
                    error=error_text,
                )

    async def _fetch_remote_checksum(self, client: httpx2.AsyncClient) -> str:
        assert self.config.checksum_url is not None
        response = await client.get(self.config.checksum_url)
        response.raise_for_status()
        return parse_remote_checksum(response.text)

    async def _download_snapshot(
        self,
        client: httpx2.AsyncClient,
        tmp_dir: Path,
        *,
        if_none_match: str | None,
        if_modified_since: str | None,
    ) -> _DownloadResult:
        headers: dict[str, str] = {}
        if if_none_match:
            headers['If-None-Match'] = if_none_match
        if if_modified_since:
            headers['If-Modified-Since'] = if_modified_since

        part_path = tmp_dir / 'snapshot.db.part'
        final_path = tmp_dir / 'snapshot.db'
        hasher = hashlib.sha256()
        total_bytes = 0

        async with client.stream(
            'GET', self.config.snapshot_url, headers=headers
        ) as response:
            if response.status_code == 304:
                return _DownloadResult(not_modified=True)
            response.raise_for_status()

            content_length = response.headers.get('content-length')
            if content_length is not None:
                with suppress(ValueError):
                    if int(content_length) > self.config.max_download_bytes:
                        raise DownloadTooLargeError(
                            f'远端快照体积 {content_length} 字节超过上限 '
                            f'{self.config.max_download_bytes} 字节'
                        )

            etag = response.headers.get('etag', '').strip()
            last_modified = response.headers.get('last-modified', '').strip()

            with part_path.open('wb') as fp:
                async for chunk in response.aiter_bytes(_DOWNLOAD_CHUNK_SIZE):
                    if not chunk:
                        continue
                    total_bytes += len(chunk)
                    if total_bytes > self.config.max_download_bytes:
                        raise DownloadTooLargeError(
                            f'远端快照下载超过上限 {self.config.max_download_bytes} 字节'
                        )
                    hasher.update(chunk)
                    fp.write(chunk)

        part_path.replace(final_path)
        return _DownloadResult(
            not_modified=False,
            file_path=final_path,
            sha256=hasher.hexdigest(),
            etag=etag,
            last_modified=last_modified,
        )


__all__ = [
    'DEFAULT_ADVISORY_LOCK_KEY',
    'DEFAULT_MAX_DOWNLOAD_BYTES',
    'DEFAULT_POLL_INTERVAL',
    'DEFAULT_REQUEST_TIMEOUT',
    'UPDATER_STATE_TABLE',
    'ChecksumMismatchError',
    'DownloadTooLargeError',
    'InvalidSnapshotError',
    'PgUpdaterStateStore',
    'RunOutcome',
    'SnapshotUpdateError',
    'SnapshotUpdater',
    'TriggerReceipt',
    'UpdateRunResult',
    'UpdaterConfig',
    'UpdaterStateRecord',
    'UpdaterStateStore',
    'UpdaterStatus',
    'parse_remote_checksum',
    'validate_http_url',
    'validate_sqlite_file',
]
