"""测试端点级内容哈希计算与 PG 确定性关联排序契约。"""

import asyncio
from datetime import UTC, datetime

from sqlalchemy import create_engine, inspect
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import Session, SQLModel, select

import seerapi_models
from seerapi_models import (
    ApiMetadataORM,
    AutocardField,
    AutocardFieldBuffORM,
    AutocardFieldORM,
    AvatarHead,
    AvatarHeadORM,
    ErrorCode,
    ErrorCodeORM,
    ResourceHashORM,
    compute_resource_hashes,
    get_api_resource,
    get_api_resources,
    write_resource_hashes,
)
from seerapi_models.core.conversion import get_conversions
from seerapi_models.core.conversion.registry import get_conversion
from seerapi_models.core.conversion.validation import relation_plan


def test_all_conversion_plan_uselist_relationships_define_order_by():
    """防止 PG 下 selectinload 无序返回导致端点哈希抖动。"""
    assert seerapi_models is not None
    conversions = {c.result_type: c.source_type for c in get_conversions()}
    visited: set[tuple[type, int]] = set()
    unordered: list[tuple[str, str]] = []

    def walk(model: type, plan) -> None:
        key = (model, id(plan))
        if key in visited:
            return
        visited.add(key)
        mapper = inspect(model)
        for relation in plan.relations:
            rel_prop = mapper.relationships[relation.name]
            child_plan = relation_plan(model, relation)
            if rel_prop.uselist and not rel_prop.order_by:
                unordered.append((model.__name__, relation.name))
            walk(rel_prop.mapper.class_, child_plan)
        for branch in plan.branches:
            walk(model, branch.plan)

    for spec in get_api_resources():
        source_type = conversions[spec.model]
        walk(source_type, get_conversion(source_type).plan)

    assert unordered == []


def test_hash_is_independent_of_insertion_order_and_batch_size(tmp_path):
    """不同写入顺序与批大小应产出完全相同的端点哈希。"""
    db_a = tmp_path / 'a.db'
    db_b = tmp_path / 'b.db'

    for db_path, rows in (
        (
            db_a,
            [
                ErrorCodeORM(id=3, name='C', message='三'),
                ErrorCodeORM(id=1, name='A', message='一'),
                ErrorCodeORM(id=2, name='B', message='二'),
            ],
        ),
        (
            db_b,
            [
                ErrorCodeORM(id=1, name='A', message='一'),
                ErrorCodeORM(id=2, name='B', message='二'),
                ErrorCodeORM(id=3, name='C', message='三'),
            ],
        ),
    ):
        engine = create_engine(f'sqlite:///{db_path.as_posix()}')
        ErrorCodeORM.__table__.create(engine)
        with Session(engine) as session:
            session.add_all(rows)
            session.commit()
        engine.dispose()

    async def compute(db_path, batch_size):
        engine = create_async_engine(f'sqlite+aiosqlite:///{db_path.as_posix()}')
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            result = await compute_resource_hashes(
                session,
                resources=[get_api_resource(ErrorCode)],
                batch_size=batch_size,
            )
        await engine.dispose()
        return result

    result_a = asyncio.run(compute(db_a, batch_size=1))
    result_b = asyncio.run(compute(db_b, batch_size=50))
    assert result_a == result_b
    assert result_a.resources['error_code'].count == 3
    assert len(result_a.resources['error_code'].hash) == 64


def test_hash_ignores_surrogate_pk_shift_and_detects_child_changes(tmp_path):
    """代理自增主键偏移不影响哈希，但子表内容变更必须改变端点哈希。"""

    def build_db(path, *, buff_ids: tuple[int, int], desc_second: str):
        engine = create_engine(f'sqlite:///{path.as_posix()}')
        AutocardFieldORM.__table__.create(engine)
        AutocardFieldBuffORM.__table__.create(engine)
        with Session(engine) as session:
            session.add(AutocardFieldORM(id=10, name='圣域'))
            session.add_all(
                [
                    AutocardFieldBuffORM(
                        id=buff_ids[0],
                        field_id=10,
                        stage=1,
                        name='祝福一',
                        description='效果一',
                        open_turn=1,
                    ),
                    AutocardFieldBuffORM(
                        id=buff_ids[1],
                        field_id=10,
                        stage=2,
                        name='祝福二',
                        description=desc_second,
                        open_turn=3,
                    ),
                ]
            )
            session.commit()
        engine.dispose()

    db_1 = tmp_path / 's1.db'
    db_2 = tmp_path / 's2.db'
    db_3 = tmp_path / 's3.db'
    build_db(db_1, buff_ids=(1, 2), desc_second='效果二')
    build_db(db_2, buff_ids=(100, 101), desc_second='效果二')
    build_db(db_3, buff_ids=(100, 101), desc_second='效果二（已修改）')

    async def run_hash(path):
        engine = create_async_engine(f'sqlite+aiosqlite:///{path.as_posix()}')
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            res = await compute_resource_hashes(
                session, resources=[get_api_resource(AutocardField)]
            )
        await engine.dispose()
        return res

    r1 = asyncio.run(run_hash(db_1))
    r2 = asyncio.run(run_hash(db_2))
    r3 = asyncio.run(run_hash(db_3))
    assert r1.resources['autocard_field'] == r2.resources['autocard_field']
    assert r1.resources['autocard_field'].hash != r3.resources['autocard_field'].hash


def test_hash_skips_asset_url_generation_and_writes_tables(tmp_path):
    """包含 AssetPathField 的资源无需配置域名即可算哈希，并正确落库。"""
    db_path = tmp_path / 'assets.db'
    engine = create_engine(f'sqlite:///{db_path.as_posix()}')
    SQLModel.metadata.create_all(
        engine,
        tables=[
            AvatarHeadORM.__table__,
            ApiMetadataORM.__table__,
            ResourceHashORM.__table__,
        ],
    )
    with Session(engine) as session:
        session.add(
            AvatarHeadORM(
                id=1,
                name='默认头像',
                desc='测试头像',
                icon_id=101,
                icon_path='avatar/101.png',
            )
        )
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

    async def write_and_read():
        async_engine = create_async_engine(f'sqlite+aiosqlite:///{db_path.as_posix()}')
        factory = async_sessionmaker(async_engine, expire_on_commit=False)
        async with factory() as session:
            async with session.begin():
                result = await write_resource_hashes(
                    session,
                    resources=[get_api_resource(AvatarHead)],
                )
        async with factory() as session:
            assert isinstance(session, AsyncSession)
            rows = list((await session.scalars(select(ResourceHashORM))).all())
            meta = await session.scalar(select(ApiMetadataORM))
        await async_engine.dispose()
        return result, rows, meta

    result, rows, meta = asyncio.run(write_and_read())
    assert len(rows) == 1
    assert rows[0].resource_name == 'avatar_head'
    assert rows[0].content_hash == result.resources['avatar_head'].hash
    assert rows[0].item_count == 1
    assert meta is not None
    assert meta.snapshot_hash == result.snapshot_hash
    assert len(meta.snapshot_hash) == 64
