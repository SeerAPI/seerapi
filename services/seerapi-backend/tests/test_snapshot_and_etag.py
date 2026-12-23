"""验证端点哈希元数据、HTTP ETag 304 协商、PG 双槽位管理与快照发布工具。"""

import asyncio
from datetime import UTC, datetime

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import MetaData, create_engine, select
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.schema import AddConstraint, CreateIndex, CreateTable
from sqlmodel import Session, SQLModel

from seerapi_backend.app import create_app
from seerapi_backend.snapshot import (
    CACHE_CONTROL_HEADER,
    SnapshotManager,
    build_weak_etag,
    compute_runtime_fingerprint,
    create_database_engine,
    if_none_match_matches,
    validate_pg_identifier,
)
from seerapi_backend.updater.publisher import (
    _create_tables_without_fks,
    _import_sqlite_into_schema,
    choose_rollback_slot,
    choose_target_slot,
    clone_metadata_for_schema,
    validate_slot_pair,
    writable_columns,
)
from seerapi_models import (
    ApiMetadataORM,
    BaseStatORM,
    ErrorCode,
    ErrorCodeORM,
    ResourceHashORM,
    get_api_resource,
    write_resource_hashes,
)


def _create_hashed_database(db_path, rows: list[ErrorCodeORM]) -> None:
    engine = create_engine(f'sqlite:///{db_path.as_posix()}')
    SQLModel.metadata.create_all(
        engine,
        tables=[
            ErrorCodeORM.__table__,
            ApiMetadataORM.__table__,
            ResourceHashORM.__table__,
        ],
    )
    with Session(engine) as session:
        session.add_all(rows)
        session.add(
            ApiMetadataORM(
                api_url='https://api.example.com',
                api_version='v2',
                generator_name='solaris',
                generator_version='2.0.0',
                generate_time=datetime(2026, 11, 30, tzinfo=UTC),
            )
        )
        session.commit()
    engine.dispose()

    async def compute() -> None:
        async_engine = create_async_engine(f'sqlite+aiosqlite:///{db_path.as_posix()}')
        factory = async_sessionmaker(async_engine, expire_on_commit=False)
        async with factory() as session, session.begin():
            await write_resource_hashes(
                session,
                resources=[get_api_resource(ErrorCode)],
            )
        await async_engine.dispose()

    asyncio.run(compute())


def test_metadata_and_resource_endpoints_return_etag_and_304(tmp_path):
    """写入 resource_hash 后，/v2/metadata 与资源端点返回 ETag 并支持 304 协商。"""
    db_path = tmp_path / 'hashed.db'
    _create_hashed_database(
        db_path,
        [
            ErrorCodeORM(id=1, name='E1', message='第一条'),
            ErrorCodeORM(id=2, name='E2', message='第二条'),
        ],
    )
    async_engine = create_async_engine(f'sqlite+aiosqlite:///{db_path.as_posix()}')
    app = create_app(
        async_sessionmaker(async_engine, expire_on_commit=False),
        resources=[get_api_resource(ErrorCode)],
    )

    with TestClient(app) as client:
        meta_resp = client.get('/v2/metadata')
        assert meta_resp.status_code == 200
        meta_json = meta_resp.json()
        assert len(meta_json['snapshot_hash']) == 64
        assert set(meta_json['resources']) == {'error_code'}
        assert meta_json['resources']['error_code']['count'] == 2
        meta_etag = meta_resp.headers['ETag']
        assert meta_etag.startswith('W/"')
        assert meta_resp.headers['Cache-Control'] == CACHE_CONTROL_HEADER

        # /v2/metadata 命中 If-None-Match 返回 304。
        meta_304 = client.get('/v2/metadata', headers={'If-None-Match': meta_etag})
        assert meta_304.status_code == 304
        assert meta_304.headers['ETag'] == meta_etag

        # 列表接口返回 ETag 且支持 304。
        list_resp = client.get('/v2/error_code')
        assert list_resp.status_code == 200
        res_etag = list_resp.headers['ETag']
        assert res_etag != meta_etag
        list_304 = client.get('/v2/error_code', headers={'If-None-Match': res_etag})
        assert list_304.status_code == 304

        # 详情接口复用同一端点 ETag；404 不下发 ETag。
        detail_resp = client.get('/v2/error_code/1')
        assert detail_resp.status_code == 200
        assert detail_resp.headers['ETag'] == res_etag
        detail_304 = client.get(
            '/v2/error_code/1',
            headers={'If-None-Match': f'W/"other", {res_etag}'},
        )
        assert detail_304.status_code == 304
        missing_resp = client.get('/v2/error_code/999')
        assert missing_resp.status_code == 404
        assert 'ETag' not in missing_resp.headers

    asyncio.run(async_engine.dispose())


def test_etag_changes_when_asset_base_urls_change(tmp_path):
    """底层数据不变但部署域名变化时，ETag 必须失效避免旧缓存命中。"""
    db_path = tmp_path / 'cdn.db'
    _create_hashed_database(db_path, [ErrorCodeORM(id=1, name='E1', message='第一条')])
    async_engine = create_async_engine(f'sqlite+aiosqlite:///{db_path.as_posix()}')
    factory = async_sessionmaker(async_engine, expire_on_commit=False)

    app_a = create_app(
        factory,
        resources=[get_api_resource(ErrorCode)],
        asset_base_urls={'unity': 'https://cdn-a.example.com'},
    )
    app_b = create_app(
        factory,
        resources=[get_api_resource(ErrorCode)],
        asset_base_urls={'unity': 'https://cdn-b.example.com'},
    )

    with TestClient(app_a) as client_a, TestClient(app_b) as client_b:
        etag_a = client_a.get('/v2/error_code').headers['ETag']
        etag_b = client_b.get('/v2/error_code').headers['ETag']
        # 纯数据哈希不变，但对外 ETag 随部署配置变化。
        assert (
            client_a.get('/v2/metadata').json()['resources']
            == client_b.get('/v2/metadata').json()['resources']
        )
        assert etag_a != etag_b

    asyncio.run(async_engine.dispose())


def test_if_none_match_weak_comparison():
    fp = compute_runtime_fingerprint({'unity': 'https://cdn.example.com/'})
    etag = build_weak_etag('a' * 64, fp)
    assert if_none_match_matches(etag, etag)
    assert if_none_match_matches(etag.removeprefix('W/'), etag)
    assert if_none_match_matches('*', etag)
    assert if_none_match_matches(f'W/"deadbeef", {etag}', etag)
    assert not if_none_match_matches('W/"deadbeef"', etag)
    assert not if_none_match_matches(None, etag)


def test_pg_blue_green_slot_selection_and_identifier_validation():
    assert choose_target_slot(None) == 'slot_a'
    assert choose_target_slot('slot_a') == 'slot_b'
    assert choose_target_slot('slot_b') == 'slot_a'
    assert choose_rollback_slot('slot_a') == 'slot_b'
    assert choose_rollback_slot('slot_b') == 'slot_a'
    assert validate_slot_pair(('blue', 'green')) == ('blue', 'green')

    with pytest.raises(ValueError, match='小写字母'):
        validate_pg_identifier('slot-a')
    with pytest.raises(ValueError, match='小写字母'):
        validate_pg_identifier('slot_a; DROP TABLE pet')
    with pytest.raises(ValueError, match='不能同名'):
        validate_slot_pair(('slot_a', 'slot_a'))
    with pytest.raises(ValueError, match='不在允许列表'):
        choose_rollback_slot('unknown_slot')


def test_pg_blue_green_manager_executes_set_local_search_path():
    """蓝绿模式下读取控制表并在每个请求事务内执行 SET LOCAL search_path。"""
    executed_sql: list[str] = []

    class _FakeResult:
        def __init__(self, rows):
            self._rows = rows

        def first(self):
            return self._rows[0] if self._rows else None

    class _FakeScalarResult:
        def __init__(self, rows):
            self._rows = rows

        def all(self):
            return self._rows

    class _FakeCtx:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

    class _FakeSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        def begin(self):
            return _FakeCtx()

        def begin_nested(self):
            return _FakeCtx()

        async def execute(self, statement):
            sql = str(statement)
            executed_sql.append(sql)
            if 'active_snapshot' in sql:
                return _FakeResult([('slot_b', 'f' * 64)])
            return _FakeResult([])

        async def scalars(self, statement):
            return _FakeScalarResult(
                [
                    ResourceHashORM(
                        resource_name='error_code',
                        content_hash='1' * 64,
                        item_count=5,
                    )
                ]
            )

    manager = SnapshotManager(
        _FakeSession,
        blue_green=True,
        cache_ttl=60.0,
    )

    async def run() -> None:
        state = await manager.get_state()
        assert state.active_schema == 'slot_b'
        assert state.snapshot_hash == 'f' * 64
        assert state.resources['error_code'].count == 5

        async with manager.open_session() as (_, resolved):
            assert resolved.active_schema == 'slot_b'

        # 缓存生效：再次 get_state 不重复查控制表；invalidate 后重新查询。
        before = len(executed_sql)
        await manager.get_state()
        assert len(executed_sql) == before
        manager.invalidate()
        await manager.get_state()
        assert len(executed_sql) > before

    asyncio.run(run())
    assert any('SET LOCAL search_path TO "slot_b"' in sql for sql in executed_sql)


def test_create_database_engine_disables_pg_statement_cache(monkeypatch):
    """PG 异步驱动默认关闭语句缓存，避免蓝绿槽位重建导致旧 OID 失效。"""
    captured: list[tuple[str, dict[str, object]]] = []

    def fake_create_async_engine(url: str, **kwargs):
        captured.append((url, kwargs))
        return object()

    monkeypatch.setattr(
        'seerapi_backend.snapshot.create_async_engine', fake_create_async_engine
    )
    create_database_engine('postgresql+asyncpg://u:p@localhost/db')
    create_database_engine('postgresql+psycopg://u:p@localhost/db')
    create_database_engine('sqlite+aiosqlite:///local.db')

    assert captured[0][1] == {'connect_args': {'statement_cache_size': 0}}
    assert captured[1][1] == {'connect_args': {'prepare_threshold': None}}
    assert captured[2][1] == {}


def test_publisher_ddl_and_sqlite_import_skips_computed_columns(tmp_path):
    """验证 PG schema 克隆 DDL 编译以及 SQLite → 目标库导入自动跳过计算列与保真类型。"""
    # 1. 验证全量模型复制到 slot_b 后均可编译为合法 PG DDL（表、索引、外键分离）。
    pg_dialect = postgresql.dialect()
    cloned = clone_metadata_for_schema(SQLModel.metadata, 'slot_b')
    assert 'slot_b.pet' in cloned.tables
    assert 'total' not in {c.name for c in writable_columns(BaseStatORM.__table__)}
    for table in cloned.tables.values():
        table_sql = str(
            CreateTable(table, include_foreign_key_constraints=[]).compile(
                dialect=pg_dialect
            )
        )
        assert f'CREATE TABLE slot_b.{table.name}' in table_sql
        for idx in table.indexes:
            str(CreateIndex(idx).compile(dialect=pg_dialect))
        for constraint in table.constraints:
            if constraint.__class__.__name__ == 'ForeignKeyConstraint':
                str(AddConstraint(constraint).compile(dialect=pg_dialect))

    for table_name in ('slot_b.item', 'slot_b.item_category'):
        ddl = str(
            CreateTable(
                cloned.tables[table_name], include_foreign_key_constraints=[]
            ).compile(dialect=pg_dialect)
        )
        assert 'max BIGINT NOT NULL' in ddl

    # 2. 用 SQLite 模拟源库与目标库，验证 UTCDateTime + 计算列 + 跳过 resource_hash。
    src_path = tmp_path / 'source.db'
    dst_path = tmp_path / 'target.db'
    subset_tables = [
        ErrorCodeORM.__table__,
        BaseStatORM.__table__,
        ApiMetadataORM.__table__,
        ResourceHashORM.__table__,
    ]

    src_engine = create_engine(f'sqlite:///{src_path.as_posix()}')
    SQLModel.metadata.create_all(src_engine, tables=subset_tables)
    with Session(src_engine) as session:
        session.add(ErrorCodeORM(id=7, name='E7', message='测试'))
        session.add(
            BaseStatORM(id=1, atk=100, def_=80, sp_atk=90, sp_def=85, spd=110, hp=120)
        )
        session.add(
            ApiMetadataORM(
                api_url='https://api.example.com',
                api_version='v2',
                generator_name='solaris',
                generator_version='2.0.0',
                generate_time=datetime(2026, 11, 30, 12, 30, tzinfo=UTC),
            )
        )
        session.add(
            ResourceHashORM(
                resource_name='error_code',
                content_hash='old',
                item_count=1,
            )
        )
        session.commit()
    src_engine.dispose()

    subset_meta = MetaData()
    for table in subset_tables:
        table.to_metadata(subset_meta)

    async def import_and_verify() -> None:
        dst_engine = create_async_engine(f'sqlite+aiosqlite:///{dst_path.as_posix()}')
        async with dst_engine.begin() as conn:
            await _create_tables_without_fks(conn, subset_meta)
            counts = await _import_sqlite_into_schema(
                conn,
                src_path,
                subset_meta,
                subset_meta,
                insert_batch_size=10,
            )
        assert counts['error_code'] == 1
        assert counts['pet_base_stats'] == 1
        assert counts['api_metadata'] == 1
        assert 'resource_hash' not in counts

        async with dst_engine.connect() as conn:
            stat = (await conn.execute(select(BaseStatORM.__table__))).mappings().one()
            assert stat['total'] == 585
            meta = (
                (await conn.execute(select(ApiMetadataORM.__table__))).mappings().one()
            )
            assert meta['generate_time'] == datetime(2026, 11, 30, 12, 30, tzinfo=UTC)
            hashes = (await conn.execute(select(ResourceHashORM.__table__))).all()
            assert hashes == []
        await dst_engine.dispose()

    asyncio.run(import_and_verify())
