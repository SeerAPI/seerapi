"""因子兑换配置写入 ORM 并正确转换为 API 模型。"""

import asyncio
from copy import deepcopy

import pytest
from sqlalchemy.orm import selectinload
from sqlmodel import Session, SQLModel, create_engine, select

import seerapi_models  # noqa: F401  注册全部 SQLModel 表
from seerapi_models import Factor, FactorDesignORM, FactorORM
from seerapi_models.core.conversion import to_api
from solaris.analyze.analyzers.items.factor import FactorAnalyzer


@pytest.fixture
def fragments():
    return [
        {
            'id': 2400001,
            'monster_id': 4246,
            'move_id': 35220,
            'moves_consume': 108,
            'needmon_id': 4213,
            'new_se_idx': 5736,
            'new_se_consume': 270,
            'pet_consume': 540,
            'pet_limit': 1,
            'rarity': 3,
            'effect_id': 1466,
            'show': 1,
        },
        {
            'id': 2400002,
            'monster_id': 4228,
            'move_id': 0,
            'moves_consume': 0,
            'needmon_id': 0,
            'new_se_idx': 0,
            'new_se_consume': 0,
            'pet_consume': 200,
            'pet_limit': 0,
            'rarity': 1,
            'effect_id': 0,
            'show': 0,
        },
    ]


def _make_analyzer(fragments, *, fragment_root=None):
    analyzer = object.__new__(FactorAnalyzer)
    analyzer.data = {
        'unity': {
            'itemsOptimizeCat.json': {
                'root': {
                    'cats': [
                        {
                            'id': 24,
                            'db_cat_id': 24,
                            'max': 9999,
                            'name': '因子',
                            'url': '',
                        }
                    ]
                }
            },
            'itemsTip.json': {'root': {'item': []}},
            'itemsOptimizeCatItems24.json': {
                'root': {
                    'items': [
                        {
                            'id': item_id,
                            'name': f'因子{item_id}',
                            'max': 9999,
                            'cat_id': 24,
                        }
                        for item_id in (2400001, 2400002)
                    ]
                }
            },
            'Fragment.json': {
                'root': {'fragment': fragments}
                if fragment_root is None
                else fragment_root
            },
        },
        'html5': {},
        'flash': {},
        'patch': {},
    }
    return analyzer


def _run_factor_analyzer(
    fragments, *, with_design: bool = True, fragment_root=None
) -> tuple[dict[int, FactorORM], dict[int, Factor]]:
    engine = create_engine('sqlite://')
    try:
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session:
            _make_analyzer(fragments, fragment_root=fragment_root).analyze(session)
            if with_design:
                session.add(FactorDesignORM(id=5, reward_id=2400001))
            session.flush()
            orm_map = {
                record.id: record
                for record in session.exec(
                    select(FactorORM).options(selectinload(FactorORM.design))
                ).all()
            }
            api_map = {
                factor_id: asyncio.run(to_api(record))
                for factor_id, record in orm_map.items()
            }
            return orm_map, api_map
    finally:
        engine.dispose()


def test_maps_exchange_fields_and_resource_references(fragments):
    original = deepcopy(fragments)
    orm_map, api_map = _run_factor_analyzer(fragments)

    orm = orm_map[2400001]
    assert orm.pet_id == 4246
    assert orm.need_pet_id == 4213
    assert orm.skill_id == 35220
    assert orm.soulmark_id == 1466

    factor = api_map[2400001]
    assert factor.name == '因子2400001'
    assert factor.item.id == factor.id
    assert factor.item.url.endswith('/item/2400001')
    assert factor.design is not None
    assert factor.design.id == 5
    assert factor.design.url.endswith('/factor_design/5')
    assert factor.pet.id == 4246
    assert factor.pet_limit is True
    assert factor.pet_consume == 540
    assert factor.need_pet is not None
    assert factor.need_pet.id == 4213
    assert factor.skill is not None
    assert factor.skill.id == 35220
    assert factor.skill_consume == 108
    # effect_id 是魂印资源ID；new_se_idx 是兑换道具效果索引。
    assert factor.soulmark is not None
    assert factor.soulmark.id == 1466
    assert factor.soulmark.url.endswith('/soulmark/1466')
    assert factor.soulmark_consume == 270
    assert fragments == original
    assert factor.model_dump(mode='json')['design']['id'] == 5


def test_optional_exchanges_and_design_are_null(fragments):
    # 无兑换目标时，即使配置残留消耗数量，也不对外声明可兑换。
    fragments[1]['moves_consume'] = 100
    fragments[1]['new_se_consume'] = 200
    _, api_map = _run_factor_analyzer(fragments)
    factor = api_map[2400002]
    assert factor.pet.id == 4228
    assert factor.pet_limit is False
    assert factor.pet_consume == 200
    assert factor.design is None
    assert factor.need_pet is None
    assert factor.skill is factor.skill_consume is None
    assert factor.soulmark is factor.soulmark_consume is None


def test_zero_exchange_cost_is_preserved_for_existing_targets(fragments):
    fragments[0]['moves_consume'] = 0
    fragments[0]['new_se_consume'] = 0
    _, api_map = _run_factor_analyzer(fragments)
    assert api_map[2400001].skill_consume == 0
    assert api_map[2400001].soulmark_consume == 0


@pytest.mark.parametrize('root', [None, {'fragment': []}])
def test_empty_fragment_config(root):
    engine = create_engine('sqlite://')
    try:
        SQLModel.metadata.create_all(engine)
        analyzer = _make_analyzer([])
        analyzer.data['unity']['Fragment.json'] = {'root': root}
        with Session(engine) as session:
            analyzer.analyze(session)
            session.flush()
            assert session.exec(select(FactorORM)).all() == []
    finally:
        engine.dispose()


def test_multiple_factors_for_the_same_pet_are_preserved(fragments):
    fragments[1]['monster_id'] = fragments[0]['monster_id']
    _, api_map = _run_factor_analyzer(fragments, with_design=False)
    assert set(api_map) == {2400001, 2400002}
    assert all(factor.pet.id == 4246 for factor in api_map.values())
