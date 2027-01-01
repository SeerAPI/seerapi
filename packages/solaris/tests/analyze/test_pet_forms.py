"""精灵多形态归属（petCompositio.json）解析与 API 转换测试。"""

import asyncio

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import selectinload
from sqlmodel import Session, SQLModel, create_engine, select

import seerapi_models  # noqa: F401  注册全部 SQLModel 表
from seerapi_models import Pet, PetORM
from seerapi_models.core.conversion import to_api
from seerapi_models.element_type import ElementTypeORM, TypeCombinationORM
from solaris.analyze.analyzers.pet.pet import PetAnalyzer
from solaris.analyze.store import SourceStore


def _make_pet_origin(pet_ids: tuple[int, ...]) -> dict[int, dict]:
    return {
        pet_id: {
            'def_name': f'精灵{pet_id}',
            'type': 1,
            'hp': 100,
            'atk': 100,
            'def': 100,
            'sp_atk': 100,
            'sp_def': 100,
            'spd': 100,
            'YieldingEV': '000001',
            'YieldingExp': 10,
            'CatchRate': 20,
        }
        for pet_id in pet_ids
    }


def _make_pet_analyzer(pet_ids: tuple[int, ...], compositio_data: dict) -> PetAnalyzer:
    store = SourceStore.from_memory(
        unity={
            'pvp_ban.json': {'data': []},
            'pvp_ban_expert.json': {'data': []},
            'pvp_vote.json': {'data': []},
            'pvpCostMode_cost.json': {'item': []},
            'petCompositio.json': compositio_data,
        },
    )
    analyzer = PetAnalyzer(store)
    analyzer.__dict__.update(
        pet_origin_data=_make_pet_origin(pet_ids),
        pet_left_and_right_data={},
    )
    return analyzer


def _seed_type(session: Session) -> None:
    session.add(ElementTypeORM(id=1, name='普通', name_en='normal'))
    session.add(TypeCombinationORM(id=1, name='普通', name_en='normal', primary_id=1))


def test_single_item_compositio_async_conversion(tmp_path):
    """单条 petCompositio 记录写入主/子形态关联并通过 AsyncSession 转换。"""
    db_path = tmp_path / 'pet_forms.db'
    sync_engine = create_engine(f'sqlite:///{db_path.as_posix()}')
    try:
        SQLModel.metadata.create_all(sync_engine)
        with Session(sync_engine) as session:
            _seed_type(session)
            analyzer = _make_pet_analyzer(
                (1, 3311, 13311),
                {
                    'data': [
                        {
                            'activatestat': '2611050900 2611050901',
                            'allpet': [3311, 13311],
                            'changestat': '2611050902 2611050903',
                            'desc': '圣光灵神',
                            'id': 3311,
                            'userinfo': 400230,
                        }
                    ]
                },
            )
            analyzer.analyze(session)
            session.commit()
    finally:
        sync_engine.dispose()

    async def load_and_convert() -> dict[int, Pet]:
        async_engine = create_async_engine(f'sqlite+aiosqlite:///{db_path.as_posix()}')
        try:
            async with AsyncSession(async_engine) as session:
                result = await session.execute(select(PetORM).order_by(PetORM.id))
                pets = result.scalars().all()
                converted = await to_api(pets, session=session)
                return {pet.id: pet for pet in converted}
        finally:
            await async_engine.dispose()

    pets = asyncio.run(load_and_convert())

    assert pets[1].main_form is None
    assert pets[1].forms == []

    assert pets[3311].main_form is not None
    assert pets[3311].main_form.id == 3311
    assert [ref.id for ref in pets[3311].forms] == [3311, 13311]

    assert pets[13311].main_form is not None
    assert pets[13311].main_form.id == 3311
    assert [ref.id for ref in pets[13311].forms] == [3311, 13311]

    dumped = pets[13311].model_dump(mode='json')
    assert dumped['main_form']['id'] == 3311
    assert [item['id'] for item in dumped['forms']] == [3311, 13311]


def test_multiple_groups_preserve_allpet_order_and_eager_load():
    """多组配置保留 allpet 原始顺序（即使子形态 ID 小于主形态 ID）。"""
    engine = create_engine('sqlite://')
    try:
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session:
            _seed_type(session)
            analyzer = _make_pet_analyzer(
                (100, 200, 300, 3311, 13311),
                {
                    'data': [
                        {
                            'activatestat': '',
                            'allpet': [3311, 13311],
                            'changestat': '',
                            'desc': '圣光灵神',
                            'id': 3311,
                            'userinfo': 400230,
                        },
                        {
                            'activatestat': '',
                            'allpet': [300, 200, 100],
                            'changestat': '',
                            'desc': '多形态组',
                            'id': 200,
                            'userinfo': 0,
                        },
                    ]
                },
            )
            analyzer.analyze(session)
            session.flush()
            rows = session.exec(
                select(PetORM)
                .where(PetORM.id.in_((100, 200, 300, 3311, 13311)))
                .options(
                    selectinload(PetORM.skill_links),
                    selectinload(PetORM.soulmarks),
                    selectinload(PetORM.factors),
                    selectinload(PetORM.encyclopedia),
                    selectinload(PetORM.archive_story),
                    selectinload(PetORM.advance),
                    selectinload(PetORM.partner_member),
                    selectinload(PetORM.main_form).selectinload(PetORM.form_members),
                    selectinload(PetORM.base_stats),
                    selectinload(PetORM.yielding_ev),
                    selectinload(PetORM.diy_stats),
                    selectinload(PetORM.gender),
                )
            ).all()
            pets = {row.id: asyncio.run(to_api(row)) for row in rows}
    finally:
        engine.dispose()

    for pet_id in (100, 200, 300):
        assert pets[pet_id].main_form is not None
        assert pets[pet_id].main_form.id == 200
        assert [ref.id for ref in pets[pet_id].forms] == [300, 200, 100]

    for pet_id in (3311, 13311):
        assert pets[pet_id].main_form is not None
        assert pets[pet_id].main_form.id == 3311
        assert [ref.id for ref in pets[pet_id].forms] == [3311, 13311]


@pytest.mark.parametrize(
    ('compositio_data', 'match'),
    [
        ({'data': [{'id': 3311, 'allpet': []}]}, 'allpet 为空'),
        ({'data': [{'id': 3311, 'allpet': [13311]}]}, '不包含主形态自身'),
        (
            {
                'data': [
                    {'id': 3311, 'allpet': [3311, 13311]},
                    {'id': 13311, 'allpet': [13311, 3311]},
                ]
            },
            '多个多形态组',
        ),
    ],
)
def test_invalid_compositio_config_raises(compositio_data, match):
    analyzer = _make_pet_analyzer((3311, 13311), compositio_data)
    with pytest.raises(ValueError, match=match):
        analyzer._collect_pet_forms()
