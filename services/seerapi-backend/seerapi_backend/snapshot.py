"""快照状态管理、PostgreSQL 双槽位路由与 HTTP ETag 协商工具。"""

import asyncio
from collections.abc import AsyncIterator, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
import hashlib
from importlib.metadata import PackageNotFoundError, version
import re
import time

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlmodel import select

from seerapi_models.core.assets import AssetPlatform
from seerapi_models.metadata import ApiMetadataORM, ResourceHash, ResourceHashORM

SessionFactory = Callable[[], AsyncSession]

DEFAULT_META_SCHEMA = 'meta'
DEFAULT_SNAPSHOT_SLOTS = ('slot_a', 'slot_b')
ACTIVE_SNAPSHOT_TABLE = 'active_snapshot'
SNAPSHOT_NOTIFY_CHANNEL = 'seerapi_snapshot_updated'
CACHE_CONTROL_HEADER = 'public, max-age=0, must-revalidate'

_IDENTIFIER_RE = re.compile(r'^[a-z][a-z0-9_]*$')


def validate_pg_identifier(name: str, *, label: str = '标识符') -> str:
    """校验 PostgreSQL schema / 槽位标识符，防止拼接 SQL 时注入。"""
    if not _IDENTIFIER_RE.fullmatch(name):
        raise ValueError(
            f'{label}必须仅包含小写字母、数字和下划线且以字母开头：{name!r}'
        )
    return name


def create_database_engine(database_url: str) -> AsyncEngine:
    """创建异步数据库引擎；PostgreSQL 下自动关闭语句缓存以适配蓝绿槽位重建。"""
    url = make_url(database_url)
    connect_args: dict[str, object] = {}
    if url.drivername.startswith('postgresql'):
        if 'asyncpg' in url.drivername:
            # 蓝绿发布重建 schema 后表 OID 会变更，关闭 statement cache 避免命中旧 OID。
            connect_args['statement_cache_size'] = 0
        elif 'psycopg' in url.drivername:
            connect_args['prepare_threshold'] = None
    if connect_args:
        return create_async_engine(database_url, connect_args=connect_args)
    return create_async_engine(database_url)


def compute_runtime_fingerprint(
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
) -> str:
    """计算影响响应体但不落库的运行期配置指纹（模型版本 + 资源基础域名）。"""
    try:
        models_version = version('seerapi-models')
    except PackageNotFoundError:
        models_version = 'unknown'
    hasher = hashlib.sha256()
    hasher.update(f'seerapi-models={models_version}\n'.encode())
    for platform, base_url in sorted((asset_base_urls or {}).items()):
        hasher.update(f'{platform}={base_url.rstrip("/")}\n'.encode())
    return hasher.hexdigest()[:12]


def build_weak_etag(content_hash: str, runtime_fingerprint: str) -> str:
    """组合内容哈希与运行期指纹，生成符合 RFC 9110 的弱 ETag。"""
    return f'W/"{content_hash[:16]}-{runtime_fingerprint}"'


def _strip_weak_prefix(tag: str) -> str | None:
    candidate = tag.strip()
    if candidate.startswith('W/'):
        candidate = candidate[2:]
    if len(candidate) >= 2 and candidate.startswith('"') and candidate.endswith('"'):
        return candidate
    return None


def _split_etag_header(header_value: str) -> list[str]:
    """按逗号拆分 If-None-Match 列表，正确忽略引号内的逗号。"""
    items: list[str] = []
    current: list[str] = []
    in_quotes = False
    escaped = False
    for ch in header_value:
        if escaped:
            current.append(ch)
            escaped = False
            continue
        if ch == '\\' and in_quotes:
            current.append(ch)
            escaped = True
            continue
        if ch == '"':
            in_quotes = not in_quotes
            current.append(ch)
            continue
        if ch == ',' and not in_quotes:
            token = ''.join(current).strip()
            if token:
                items.append(token)
            current = []
            continue
        current.append(ch)
    token = ''.join(current).strip()
    if token:
        items.append(token)
    return items


def if_none_match_matches(header_value: str | None, etag: str) -> bool:
    """按 RFC 9110 弱比较规则判断 If-None-Match 是否命中当前 ETag。"""
    if not header_value:
        return False
    target = _strip_weak_prefix(etag)
    if target is None:
        return False
    for candidate in _split_etag_header(header_value):
        if candidate == '*':
            return True
        if _strip_weak_prefix(candidate) == target:
            return True
    return False


@dataclass(frozen=True)
class SnapshotState:
    """当前活跃快照的槽位与端点内容哈希映射。"""

    active_schema: str | None
    snapshot_hash: str
    resources: Mapping[str, ResourceHash]


class SnapshotManager:
    """管理当前活跃快照槽位与资源哈希缓存。

    - 单库模式（SQLite 或单 schema PG）：直接读取当前 schema 的 resource_hash / api_metadata。
    - PG 双槽位模式：从 meta.active_snapshot 读取活跃槽位并在每个请求事务内设置
      SET LOCAL search_path，确保一次请求内主查询与多次 selectinload 绝不跨快照撕裂。
    """

    def __init__(
        self,
        session_factory: SessionFactory,
        *,
        blue_green: bool = False,
        meta_schema: str = DEFAULT_META_SCHEMA,
        allowed_slots: tuple[str, ...] = DEFAULT_SNAPSHOT_SLOTS,
        cache_ttl: float = 0.0,
    ) -> None:
        self._session_factory = session_factory
        self.blue_green = blue_green
        self.meta_schema = validate_pg_identifier(meta_schema, label='元数据 schema')
        self.allowed_slots = tuple(
            validate_pg_identifier(slot, label='快照槽位') for slot in allowed_slots
        )
        if not self.allowed_slots:
            raise ValueError('allowed_slots 不能为空')
        self.cache_ttl = max(0.0, cache_ttl)
        self._lock = asyncio.Lock()
        self._cached: SnapshotState | None = None
        self._expires_at = 0.0

    def invalidate(self) -> None:
        """立即清空本地快照状态缓存。"""
        self._cached = None
        self._expires_at = 0.0

    async def get_state(self) -> SnapshotState:
        """获取当前活跃快照状态（在 TTL 内复用内存缓存）。"""
        now = time.monotonic()
        if self.cache_ttl > 0 and self._cached is not None and now < self._expires_at:
            return self._cached
        async with self._lock:
            now = time.monotonic()
            if (
                self.cache_ttl > 0
                and self._cached is not None
                and now < self._expires_at
            ):
                return self._cached
            state = await self._load_state()
            if self.cache_ttl > 0:
                self._cached = state
                self._expires_at = time.monotonic() + self.cache_ttl
            return state

    async def _load_state(self) -> SnapshotState:
        async with self._session_factory() as session:
            active_schema: str | None = None
            snapshot_hash = ''

            if self.blue_green:
                row = (
                    await session.execute(
                        text(
                            f'SELECT active_schema, snapshot_hash '
                            f'FROM "{self.meta_schema}"."{ACTIVE_SNAPSHOT_TABLE}" '
                            f'WHERE id = 1'
                        )
                    )
                ).first()
                if row is None:
                    raise RuntimeError(
                        f'PG 蓝绿模式未找到 {self.meta_schema}.{ACTIVE_SNAPSHOT_TABLE} '
                        '活跃快照记录，请先执行快照发布脚本'
                    )
                active_schema = str(row[0])
                snapshot_hash = str(row[1] or '')
                if active_schema not in self.allowed_slots:
                    raise RuntimeError(
                        f'活跃槽位 {active_schema!r} 不在允许列表 {self.allowed_slots} 中'
                    )
                await session.execute(
                    text(f'SET LOCAL search_path TO "{active_schema}"')
                )

            resources = await self._load_resource_hashes(session)
            if not snapshot_hash:
                snapshot_hash = await self._load_metadata_snapshot_hash(session)

            return SnapshotState(
                active_schema=active_schema,
                snapshot_hash=snapshot_hash,
                resources=resources,
            )

    @staticmethod
    async def _load_resource_hashes(
        session: AsyncSession,
    ) -> dict[str, ResourceHash]:
        try:
            async with session.begin_nested():
                rows = (
                    await session.scalars(
                        select(ResourceHashORM).order_by(ResourceHashORM.resource_name)
                    )
                ).all()
        except (OperationalError, ProgrammingError):
            # 兼容仅建了部分表的最小测试库或尚未生成哈希表的旧 SQLite 快照。
            return {}
        return {
            row.resource_name: ResourceHash(
                hash=row.content_hash,
                count=row.item_count,
            )
            for row in rows
        }

    @staticmethod
    async def _load_metadata_snapshot_hash(session: AsyncSession) -> str:
        try:
            async with session.begin_nested():
                value = await session.scalar(
                    select(ApiMetadataORM.snapshot_hash)
                    .order_by(ApiMetadataORM.id)
                    .limit(1)
                )
        except (OperationalError, ProgrammingError):
            return ''
        return value or ''

    @asynccontextmanager
    async def open_session(
        self,
        state: SnapshotState | None = None,
    ) -> AsyncIterator[tuple[AsyncSession, SnapshotState]]:
        """打开绑定到同一活跃快照槽位的只读数据库会话。"""
        resolved = state if state is not None else await self.get_state()
        async with self._session_factory() as session:
            if resolved.active_schema is not None:
                async with session.begin():
                    await session.execute(
                        text(f'SET LOCAL search_path TO "{resolved.active_schema}"')
                    )
                    yield session, resolved
            else:
                yield session, resolved
