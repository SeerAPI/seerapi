"""精灵 ORM 与 API 模型中的因子引用只关联可兑换该精灵的因子。"""

import asyncio

from sqlalchemy.orm import selectinload
from sqlmodel import Session, SQLModel, create_engine, select

import seerapi_models  # noqa: F401  注册全部 SQLModel 表
from seerapi_models import FactorORM, Pet, PetORM
from seerapi_models.core.conversion import to_api
from solaris.analyze.analyzers.pet.pet import PetAnalyzer


def _make_pet_analyzer() -> PetAnalyzer:
    analyzer = object.__new__(PetAnalyzer)
    category = {0: {'id': 0, 'name': 'none', 'description': '无'}}
    analyzer.data = {
        'unity': {
            'pvp_ban.json': {'data': []},
            'pvp_ban_expert.json': {'data': []},
            'pvp_vote.json': {'data': []},
            'pvpCostMode_cost.json': {'item': []},
        },
        'html5': {},
        'flash': {},
        'patch': {
            'pet_gender.json': category,
            'pet_vipbuff.json': category,
            'pet_mount_type.json': category,
        },
    }
    analyzer.__dict__.update(
        pet_origin_data={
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
            for pet_id in (1, 2, 3)
        },
        pet_left_and_right_data={},
    )
    return analyzer


def _run_pet_with_factors(factors: list[FactorORM]) -> dict[int, Pet]:
    engine = create_engine('sqlite://')
    try:
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session:
            _make_pet_analyzer().analyze(session)
            session.add_all(factors)
            session.flush()
            pets = session.exec(
                select(PetORM).options(
                    selectinload(PetORM.skill_links),
                    selectinload(PetORM.soulmarks),
                    selectinload(PetORM.factors),
                    selectinload(PetORM.encyclopedia),
                    selectinload(PetORM.archive_story),
                    selectinload(PetORM.advance),
                    selectinload(PetORM.base_stats),
                    selectinload(PetORM.yielding_ev),
                    selectinload(PetORM.diy_stats),
                    selectinload(PetORM.gender),
                )
            ).all()
            return {pet.id: asyncio.run(to_api(pet)) for pet in pets}
    finally:
        engine.dispose()


def test_pet_references_its_factor_not_a_prerequisite_factor():
    factor = FactorORM(
        id=2400001,
        name='精灵2因子',
        pet_limit=True,
        pet_consume=400,
        pet_id=2,
        need_pet_id=1,
    )
    pets = _run_pet_with_factors([factor])
    assert pets[2].factors is not None
    assert [ref.id for ref in pets[2].factors] == [factor.id]
    assert pets[2].factors[0].url.endswith('/factor/2400001')
    assert pets[1].factors is None
    assert pets[3].factors is None
    assert pets[2].model_dump(mode='json')['factors'][0]['id'] == factor.id


def test_pets_without_factors_have_no_factors():
    pets = _run_pet_with_factors([])
    assert all(pet.factors is None for pet in pets.values())


def test_pet_references_all_its_factors():
    factors = [
        FactorORM(
            id=item_id,
            name=f'因子{item_id}',
            pet_limit=True,
            pet_consume=400,
            pet_id=2,
        )
        for item_id in (2400001, 2400002)
    ]
    pets = _run_pet_with_factors(factors)
    assert pets[2].factors is not None
    assert sorted(ref.id for ref in pets[2].factors) == [2400001, 2400002]
    assert sorted(ref['id'] for ref in pets[2].model_dump(mode='json')['factors']) == [
        2400001,
        2400002,
    ]
