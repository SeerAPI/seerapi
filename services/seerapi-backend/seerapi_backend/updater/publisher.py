"""SQLite 快照导入 PostgreSQL 双槽位、异步算哈希与原子切换发布器。"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import (
    Column,
    ForeignKeyConstraint,
    MetaData,
    Table,
    create_engine,
    inspect,
    select,
    text,
)
from sqlalchemy import (
    Enum as SAEnum,
)
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, async_sessionmaker
from sqlalchemy.schema import AddConstraint, CreateIndex, CreateTable
from sqlmodel import SQLModel

import seerapi_models  # noqa: F401 -- 导入全部模型以注册 SQLModel.metadata 表定义。
from seerapi_models.core.api import ResourceSpec
from seerapi_models.core.hashing import (
    DEFAULT_HASH_BATCH_SIZE,
    SnapshotHashResult,
    write_resource_hashes,
)
from seerapi_models.metadata import ResourceHashORM

from ..snapshot import (
    ACTIVE_SNAPSHOT_TABLE,
    DEFAULT_META_SCHEMA,
    DEFAULT_SNAPSHOT_SLOTS,
    SNAPSHOT_NOTIFY_CHANNEL,
    create_database_engine,
    validate_pg_identifier,
)

DEFAULT_INSERT_BATCH_SIZE = 1000


@dataclass(frozen=True)
class ActiveSnapshotInfo:
    """控制表中记录的当前活跃快照信息。"""

    active_schema: str
    snapshot_hash: str
    switched_at: datetime | None = None


@dataclass(frozen=True)
class PublishResult:
    """一次蓝绿发布的结果摘要。"""

    target_schema: str
    previous_schema: str | None
    switched: bool
    imported_rows: dict[str, int]
    hashes: SnapshotHashResult


def validate_slot_pair(slots: Sequence[str]) -> tuple[str, str]:
    """校验双槽位名称列表，要求恰好两个不同的合法 PG schema 标识符。"""
    if len(slots) != 2:
        raise ValueError(f'双槽位发布要求恰好 2 个槽位，当前收到 {len(slots)} 个')
    first = validate_pg_identifier(slots[0], label='快照槽位')
    second = validate_pg_identifier(slots[1], label='快照槽位')
    if first == second:
        raise ValueError(f'两个快照槽位不能同名：{first!r}')
    return first, second


def choose_target_slot(
    active_schema: str | None,
    slots: tuple[str, str] = DEFAULT_SNAPSHOT_SLOTS,
) -> str:
    """根据当前线上活跃槽位，选出本次离线写入的非活跃目标槽位。"""
    slot_a, slot_b = validate_slot_pair(slots)
    if active_schema == slot_a:
        return slot_b
    return slot_a


def choose_rollback_slot(
    active_schema: str,
    slots: tuple[str, str] = DEFAULT_SNAPSHOT_SLOTS,
) -> str:
    """根据当前线上活跃槽位，返回可回滚的备用槽位。"""
    slot_a, slot_b = validate_slot_pair(slots)
    if active_schema == slot_a:
        return slot_b
    if active_schema == slot_b:
        return slot_a
    raise ValueError(
        f'当前活跃槽位 {active_schema!r} 不在允许列表 {(slot_a, slot_b)} 中'
    )


def writable_columns(table: Table) -> tuple[Column[Any], ...]:
    """返回可写入列，自动跳过 PG GENERATED ALWAYS 计算列（如 SixAttributes.total）。"""
    return tuple(column for column in table.columns if column.computed is None)


def clone_metadata_for_schema(
    source_metadata: MetaData,
    target_schema: str,
) -> MetaData:
    """将 SQLModel.metadata 复制到目标 PG schema，保留全部表、索引与外键定义。"""
    schema = validate_pg_identifier(target_schema, label='目标 schema')
    target_metadata = MetaData()
    for table in source_metadata.tables.values():
        table.to_metadata(target_metadata, schema=schema)
    return target_metadata


async def ensure_meta_table(
    conn: AsyncConnection,
    *,
    meta_schema: str = DEFAULT_META_SCHEMA,
) -> None:
    """确保控制 schema 与 active_snapshot 指针表存在。"""
    schema = validate_pg_identifier(meta_schema, label='元数据 schema')
    await conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema}"'))
    await conn.execute(
        text(
            f'CREATE TABLE IF NOT EXISTS "{schema}"."{ACTIVE_SNAPSHOT_TABLE}" ('
            '  id smallint PRIMARY KEY CHECK (id = 1),'
            '  active_schema text NOT NULL,'
            "  snapshot_hash text NOT NULL DEFAULT '',"
            '  switched_at timestamptz NOT NULL DEFAULT now()'
            ')'
        )
    )


async def get_active_snapshot(
    conn: AsyncConnection,
    *,
    meta_schema: str = DEFAULT_META_SCHEMA,
) -> ActiveSnapshotInfo | None:
    """查询当前线上活跃槽位；尚未发布过快照时返回 None。"""
    schema = validate_pg_identifier(meta_schema, label='元数据 schema')
    row = (
        await conn.execute(
            text(
                f'SELECT active_schema, snapshot_hash, switched_at '
                f'FROM "{schema}"."{ACTIVE_SNAPSHOT_TABLE}" WHERE id = 1'
            )
        )
    ).first()
    if row is None:
        return None
    return ActiveSnapshotInfo(
        active_schema=str(row[0]),
        snapshot_hash=str(row[1] or ''),
        switched_at=row[2],
    )


async def _recreate_slot_schema(
    conn: AsyncConnection,
    target_schema: str,
) -> None:
    schema = validate_pg_identifier(target_schema, label='目标 schema')
    await conn.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
    await conn.execute(text(f'CREATE SCHEMA "{schema}"'))


def _create_native_enum_types(
    sync_conn: Connection,
    target_metadata: MetaData,
) -> None:
    """在支持原生 ENUM 的方言（如 PostgreSQL）上提前创建枚举类型。

    直接执行 CreateTable 不会触发 MetaData.create_all 的 before_create 事件，
    必须在建表前显式创建。
    """
    if not sync_conn.dialect.supports_native_enum:
        return
    seen: set[tuple[str | None, str | None]] = set()
    for table in target_metadata.tables.values():
        for column in table.columns:
            col_type = column.type
            if not (
                isinstance(col_type, SAEnum)
                and col_type.native_enum
                and col_type.create_type
            ):
                continue
            key = (col_type.schema, col_type.name)
            if col_type.name is not None and key in seen:
                continue
            seen.add(key)
            col_type.create(sync_conn, checkfirst=True)


async def _create_tables_without_fks(
    conn: AsyncConnection,
    target_metadata: MetaData,
) -> list[ForeignKeyConstraint]:
    """先建不含外键的表以便无特权高速批量导入，同时收集全部外键稍后统一校验添加。"""
    await conn.run_sync(_create_native_enum_types, target_metadata)
    foreign_keys: list[ForeignKeyConstraint] = []
    for table in target_metadata.tables.values():
        table_fks = [
            constraint
            for constraint in table.constraints
            if isinstance(constraint, ForeignKeyConstraint)
        ]
        foreign_keys.extend(table_fks)
        await conn.execute(CreateTable(table, include_foreign_key_constraints=[]))
    return foreign_keys


def _resolve_sqlite_readonly_url(sqlite_path: Path) -> str:
    if not sqlite_path.is_file():
        raise FileNotFoundError(f'SQLite 快照文件不存在：{sqlite_path}')
    return f'sqlite:///file:{sqlite_path.resolve().as_posix()}?mode=ro&uri=true'


async def _import_sqlite_into_schema(
    conn: AsyncConnection,
    sqlite_path: Path,
    source_metadata: MetaData,
    target_metadata: MetaData,
    *,
    insert_batch_size: int = DEFAULT_INSERT_BATCH_SIZE,
) -> dict[str, int]:
    """通过 SQLAlchemy 只读连接读取 SQLite 快照并分批写入目标 PG schema。

    复用源表的 SQLAlchemy 列类型处理器，自动保持 UTCDateTime、JSON、Boolean、
    IntEnumType 与 Numeric 的完整类型保真，同时自动跳过计算列与 resource_hash。
    """
    if insert_batch_size <= 0:
        raise ValueError('insert_batch_size 必须为正整数')

    sqlite_url = _resolve_sqlite_readonly_url(sqlite_path)
    imported_rows: dict[str, int] = {}
    sqlite_engine = create_engine(sqlite_url)
    try:
        with sqlite_engine.connect() as sqlite_conn:
            sqlite_inspector = inspect(sqlite_conn)
            sqlite_tables = set(sqlite_inspector.get_table_names())

            for target_table in sorted(
                target_metadata.tables.values(), key=lambda table: table.name
            ):
                table_name = target_table.name
                if table_name == ResourceHashORM.__tablename__:
                    continue
                if table_name not in sqlite_tables:
                    imported_rows[table_name] = 0
                    continue

                source_table = source_metadata.tables[table_name]
                sqlite_cols = {
                    col_info['name']
                    for col_info in sqlite_inspector.get_columns(table_name)
                }
                columns = tuple(
                    col
                    for col in writable_columns(source_table)
                    if col.name in sqlite_cols
                )
                if not columns:
                    imported_rows[table_name] = 0
                    continue

                col_names = tuple(col.name for col in columns)
                read_result = sqlite_conn.execute(
                    select(*columns).execution_options(yield_per=insert_batch_size)
                )
                inserted = 0
                insert_stmt = target_table.insert()
                for partition in read_result.partitions(insert_batch_size):
                    payload = [
                        dict(zip(col_names, row, strict=True)) for row in partition
                    ]
                    if payload:
                        await conn.execute(insert_stmt, payload)
                        inserted += len(payload)
                imported_rows[table_name] = inserted
    finally:
        sqlite_engine.dispose()

    return imported_rows


async def _create_indexes_and_foreign_keys(
    conn: AsyncConnection,
    target_metadata: MetaData,
    foreign_keys: Sequence[ForeignKeyConstraint],
) -> None:
    """在批量导入完成后统一建索引并添加外键（自动完成全库引用完整性校验）。"""
    for table in target_metadata.tables.values():
        for index in table.indexes:
            await conn.execute(CreateIndex(index))
    for fk in foreign_keys:
        await conn.execute(AddConstraint(fk))


async def _switch_active_snapshot(
    conn: AsyncConnection,
    *,
    meta_schema: str,
    target_schema: str,
    snapshot_hash: str,
) -> None:
    schema = validate_pg_identifier(meta_schema, label='元数据 schema')
    slot = validate_pg_identifier(target_schema, label='目标 schema')
    await conn.execute(
        text(
            f'INSERT INTO "{schema}"."{ACTIVE_SNAPSHOT_TABLE}" '
            '(id, active_schema, snapshot_hash, switched_at) '
            'VALUES (1, :active_schema, :snapshot_hash, now()) '
            'ON CONFLICT (id) DO UPDATE SET '
            'active_schema = EXCLUDED.active_schema, '
            'snapshot_hash = EXCLUDED.snapshot_hash, '
            'switched_at = EXCLUDED.switched_at'
        ),
        {'active_schema': slot, 'snapshot_hash': snapshot_hash},
    )
    await conn.execute(
        text('SELECT pg_notify(:channel, :payload)'),
        {'channel': SNAPSHOT_NOTIFY_CHANNEL, 'payload': snapshot_hash},
    )


async def publish_sqlite_snapshot(
    pg_engine: AsyncEngine,
    sqlite_path: Path,
    *,
    meta_schema: str = DEFAULT_META_SCHEMA,
    slots: tuple[str, str] = DEFAULT_SNAPSHOT_SLOTS,
    resources: Iterable[ResourceSpec] | None = None,
    insert_batch_size: int = DEFAULT_INSERT_BATCH_SIZE,
    hash_batch_size: int = DEFAULT_HASH_BATCH_SIZE,
    switch: bool = True,
) -> PublishResult:
    """将 SQLite 快照导入非活跃 PG 槽位，计算全部端点哈希并原子切换线上指针。"""
    slot_pair = validate_slot_pair(slots)
    meta = validate_pg_identifier(meta_schema, label='元数据 schema')

    async with pg_engine.begin() as conn:
        await ensure_meta_table(conn, meta_schema=meta)
        current = await get_active_snapshot(conn, meta_schema=meta)

    previous_schema = current.active_schema if current is not None else None
    target_schema = choose_target_slot(previous_schema, slot_pair)
    target_metadata = clone_metadata_for_schema(SQLModel.metadata, target_schema)

    # 在单一事务中重建非活跃槽位、批量导入数据并添加索引与外键（自动校验外键完整性）。
    async with pg_engine.begin() as conn:
        await _recreate_slot_schema(conn, target_schema)
        foreign_keys = await _create_tables_without_fks(conn, target_metadata)
        imported_rows = await _import_sqlite_into_schema(
            conn,
            sqlite_path,
            SQLModel.metadata,
            target_metadata,
            insert_batch_size=insert_batch_size,
        )
        await _create_indexes_and_foreign_keys(conn, target_metadata, foreign_keys)

    # 在目标槽位上执行全量 to_api 转换与端点哈希写入，顺带完成全库 API 转换校验。
    session_factory = async_sessionmaker(pg_engine, expire_on_commit=False)
    async with session_factory() as session, session.begin():
        await session.execute(text(f'SET LOCAL search_path TO "{target_schema}"'))
        hashes = await write_resource_hashes(
            session,
            resources=resources,
            batch_size=hash_batch_size,
        )

    if switch:
        async with pg_engine.begin() as conn:
            await _switch_active_snapshot(
                conn,
                meta_schema=meta,
                target_schema=target_schema,
                snapshot_hash=hashes.snapshot_hash,
            )

    return PublishResult(
        target_schema=target_schema,
        previous_schema=previous_schema,
        switched=switch,
        imported_rows=imported_rows,
        hashes=hashes,
    )


async def rollback_snapshot(
    pg_engine: AsyncEngine,
    *,
    meta_schema: str = DEFAULT_META_SCHEMA,
    slots: tuple[str, str] = DEFAULT_SNAPSHOT_SLOTS,
) -> ActiveSnapshotInfo:
    """将线上活跃槽位原子切回另一热备槽位。"""
    slot_pair = validate_slot_pair(slots)
    meta = validate_pg_identifier(meta_schema, label='元数据 schema')

    async with pg_engine.begin() as conn:
        await ensure_meta_table(conn, meta_schema=meta)
        current = await get_active_snapshot(conn, meta_schema=meta)
        if current is None:
            raise RuntimeError('当前尚未发布任何快照，无法回滚')
        rollback_schema = choose_rollback_slot(current.active_schema, slot_pair)

        exists = await conn.scalar(
            text(
                'SELECT 1 FROM information_schema.tables '
                'WHERE table_schema = :schema AND table_name = :table'
            ),
            {'schema': rollback_schema, 'table': 'api_metadata'},
        )
        if not exists:
            raise RuntimeError(f'备用槽位 {rollback_schema!r} 中没有可回滚的快照数据')

        rollback_hash = (
            await conn.scalar(
                text(
                    f'SELECT snapshot_hash FROM "{rollback_schema}"."api_metadata" '
                    'ORDER BY id LIMIT 1'
                )
            )
            or ''
        )
        await _switch_active_snapshot(
            conn,
            meta_schema=meta,
            target_schema=rollback_schema,
            snapshot_hash=str(rollback_hash),
        )
        updated = await get_active_snapshot(conn, meta_schema=meta)
        assert updated is not None
        return updated


async def fetch_snapshot_status(
    pg_engine: AsyncEngine,
    *,
    meta_schema: str = DEFAULT_META_SCHEMA,
) -> ActiveSnapshotInfo | None:
    """查询 PG 当前活跃快照槽位与哈希状态。"""
    meta = validate_pg_identifier(meta_schema, label='元数据 schema')
    async with pg_engine.begin() as conn:
        await ensure_meta_table(conn, meta_schema=meta)
        return await get_active_snapshot(conn, meta_schema=meta)


async def run_publish_cli(
    *,
    pg_url: str,
    sqlite_path: Path,
    meta_schema: str = DEFAULT_META_SCHEMA,
    slots: tuple[str, str] = DEFAULT_SNAPSHOT_SLOTS,
    insert_batch_size: int = DEFAULT_INSERT_BATCH_SIZE,
    hash_batch_size: int = DEFAULT_HASH_BATCH_SIZE,
    switch: bool = True,
) -> PublishResult:
    engine = create_database_engine(pg_url)
    try:
        return await publish_sqlite_snapshot(
            engine,
            sqlite_path,
            meta_schema=meta_schema,
            slots=slots,
            insert_batch_size=insert_batch_size,
            hash_batch_size=hash_batch_size,
            switch=switch,
        )
    finally:
        await engine.dispose()


__all__ = [
    'DEFAULT_INSERT_BATCH_SIZE',
    'ActiveSnapshotInfo',
    'PublishResult',
    'choose_rollback_slot',
    'choose_target_slot',
    'clone_metadata_for_schema',
    'ensure_meta_table',
    'fetch_snapshot_status',
    'get_active_snapshot',
    'publish_sqlite_snapshot',
    'rollback_snapshot',
    'run_publish_cli',
    'validate_slot_pair',
    'writable_columns',
]
