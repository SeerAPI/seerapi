import asyncio
from datetime import UTC, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlmodel import Session, SQLModel, create_engine, select

import seerapi_models  # noqa: F401
from seerapi_models import (
    BaseStatORM,
    ElementTypeORM,
    ItemCategoryORM,
    ItemORM,
    PetGenderORM,
    PetMountTypeORM,
    PetORM,
    PetPartnerORM,
    PetVipBuffORM,
    SkillCategoryORM,
    SkillORM,
    SoulmarkORM,
    TypeCombinationORM,
    YieldingEvORM,
    to_api,
)
from seerapi_models.metadata import ApiMetadataBase
from seerapi_models.pet.soulmark import PetSoulmarkLink
from solaris.analyze import run_all_analyzer
from solaris.analyze.analyzers.pet.pet_partner import PetPartnerAnalyzer
from solaris.analyze.base import BaseAnalyzer
from solaris.analyze.bulk_sqlite import build_record
from solaris.analyze.store import SourceStore


def _make_store() -> SourceStore:
    return SourceStore.from_memory(
        unity={
            'partner.json': {
                'data': [
                    {
                        'id': 1,
                        'type': '1',
                        'partnerName': '雷电传承',
                        'partnerNumber': 2,
                        'partnerMonsterId': [3142, 3150],
                        'cost': 3,
                        'bitbuf': 4364,
                        'choice': 1,
                    },
                    {
                        'id': 6,
                        'type': '2',
                        'partnerName': '沐焰莲华',
                        'partnerNumber': 2,
                        'partnerMonsterId': [4219, 4407],
                        'cost': 6,
                        'bitbuf': 11018,
                        'choice': 32,
                    },
                ]
            },
            'partnerEffectUpgrade.json': {
                'data': [
                    {
                        'id': 1,
                        'monID': 3142,
                        'descBefore': '雷伊原魂印',
                        'descAfter': '雷伊强魂印',
                        'skill': [],
                    },
                    {
                        'id': 25,
                        'monID': 3150,
                        'descBefore': '雷小伊原魂印',
                        'descAfter': '雷小伊强魂印',
                        'skill': [],
                    },
                    {
                        'id': 99,
                        'monID': 4219,
                        'descBefore': '安卡原魂印',
                        'descAfter': '安卡强魂印',
                        'skill': ['38042|1', ''],
                    },
                    {
                        'id': 100,
                        'monID': 4407,
                        'descBefore': '赤虹原魂印',
                        'descAfter': '赤虹强魂印',
                        'skill': [],
                    },
                ]
            },
            'effectIcon.json': {
                'root': {
                    'effect': [
                        # 3142: 正常 to 链
                        {
                            'id': 484,
                            'pet_id': [3142],
                            'to': 527,
                            'intensify': 0,
                            'is_adv': 0,
                            'effect_id': 701,
                        },
                        {
                            'id': 527,
                            'pet_id': [3142],
                            'to': 0,
                            'intensify': 1,
                            'is_adv': 0,
                            'effect_id': 702,
                        },
                        # 3150: 正常 to 链
                        {
                            'id': 492,
                            'pet_id': [3150],
                            'to': 528,
                            'intensify': 0,
                            'is_adv': 0,
                            'effect_id': 703,
                        },
                        {
                            'id': 528,
                            'pet_id': [3150],
                            'to': 0,
                            'intensify': 1,
                            'is_adv': 0,
                            'effect_id': 704,
                        },
                        # 4219: 官方漏填 to，靠 ID 升序兜底，且排除觉醒魂印
                        {
                            'id': 1438,
                            'pet_id': [4219],
                            'to': 0,
                            'intensify': 0,
                            'is_adv': 0,
                            'effect_id': 1814,
                        },
                        {
                            'id': 1992,
                            'pet_id': [4219],
                            'to': 0,
                            'intensify': 0,
                            'is_adv': 0,
                            'effect_id': 2418,
                        },
                        # 4407: 官方漏填 to
                        {
                            'id': 1625,
                            'pet_id': [4407],
                            'to': 0,
                            'intensify': 0,
                            'is_adv': 0,
                            'effect_id': 2011,
                        },
                        {
                            'id': 1993,
                            'pet_id': [4407],
                            'to': 0,
                            'intensify': 0,
                            'is_adv': 0,
                            'effect_id': 2012,
                        },
                    ]
                }
            },
            'awakendetail.json': {'root': {'task': []}},
        }
    )


class _SeedReferencedFixtures(BaseAnalyzer):
    def analyze(self, session: Session) -> None:
        session.add_all(
            [
                ElementTypeORM(id=1, name='电', name_en='electric'),
                TypeCombinationORM(id=1, name='电', name_en='electric', primary_id=1),
                PetGenderORM(id=1, name='雄性', description='雄性'),
                PetVipBuffORM(id=0, name='无加成', description='无加成'),
                PetMountTypeORM(id=0, name='不可骑乘', description='不可骑乘'),
                SkillCategoryORM(id=1, name='物理攻击'),
                ItemCategoryORM(id=17, name='活动道具', max=9999),
                ItemORM(id=1710459, name='精灵王徽章', max=9999, category_id=17),
                ItemORM(id=1722827, name='契约徽章', max=99, category_id=17),
            ]
        )
        stats = {'atk': 1, 'def_': 1, 'sp_atk': 1, 'sp_def': 1, 'spd': 1, 'hp': 1}
        for pet_id, name in (
            (3142, '王·雷伊'),
            (3150, '雷霆虎卫'),
            (4219, '红莲之誓·安卡'),
            (4407, '赤虹仙凤'),
            (9999, '普通精灵'),
        ):
            session.add(
                build_record(
                    session,
                    PetORM,
                    id=pet_id,
                    name=name,
                    yielding_exp=1,
                    catch_rate=1,
                    evolution_chain_index=0,
                    releaseable=True,
                    fusion_master=False,
                    fusion_sub=False,
                    has_resistance=True,
                    resource_id=pet_id,
                    gender_id=1,
                    type_id=1,
                    base_stats_id=pet_id,
                    yielding_ev_id=pet_id,
                    base_stats=BaseStatORM(id=pet_id, **stats),
                    yielding_ev=YieldingEvORM(id=pet_id, **stats),
                )
            )
        for soulmark_id, pet_id in (
            (484, 3142),
            (527, 3142),
            (492, 3150),
            (528, 3150),
            (1438, 4219),
            (1992, 4219),
            (1625, 4407),
            (1993, 4407),
        ):
            session.add(
                build_record(
                    session,
                    SoulmarkORM,
                    id=soulmark_id,
                    icon_id=soulmark_id,
                    desc=f'魂印{soulmark_id}',
                    intensified=soulmark_id in (527, 528),
                    is_adv=False,
                    intensified_to_id={484: 527, 492: 528}.get(soulmark_id),
                )
            )
            session.add(
                build_record(
                    session,
                    PetSoulmarkLink,
                    pet_id=pet_id,
                    soulmark_id=soulmark_id,
                )
            )
        for skill_id, name in ((38042, '煌引日星曜'), (10001, '普通技能')):
            session.add(
                build_record(
                    session,
                    SkillORM,
                    id=skill_id,
                    name=name,
                    power=150,
                    max_pp=5,
                    accuracy=100,
                    crit_rate=6.25,
                    priority=0,
                    must_hit=True,
                    type_id=1,
                    category_id=1,
                )
            )


def test_pet_partner_end_to_end_and_reverse_links(tmp_path):
    db_path = tmp_path / 'partner.db'
    db_url = f'sqlite:///{db_path.as_posix()}'
    store = _make_store()
    metadata = ApiMetadataBase(
        api_url='https://api.seerapi.com',
        api_version='v2',
        generator_name='solaris',
        generator_version='test',
        generate_time=datetime(2026, 12, 30, tzinfo=UTC),
    )

    run_all_analyzer(
        analyzers=[_SeedReferencedFixtures, PetPartnerAnalyzer],
        db_url=db_url,
        metadata=metadata,
        source_store=store,
    )

    async def _verify() -> None:
        engine = create_async_engine(f'sqlite+aiosqlite:///{db_path.as_posix()}')
        try:
            async with AsyncSession(engine) as session:
                partners = list(
                    (
                        await session.scalars(
                            select(PetPartnerORM).order_by(PetPartnerORM.id)
                        )
                    ).all()
                )
                api_partners = await to_api(partners, session=session)
                assert [p.id for p in api_partners] == [1, 6]

                king, contract = api_partners
                assert king.name == '雷电传承'
                assert king.category.id == 1
                assert king.category.name == '王联伙伴'
                assert king.category.is_group_unlock is False
                assert king.cost_item.id == 1710459
                assert king.cost_count == 3
                assert king.diamond_cost == 68
                assert king.bitbuf == 4364
                assert king.choice == 1
                assert [
                    (
                        m.pet.id,
                        m.before_soulmark.id,
                        m.after_soulmark.id,
                        [s.id for s in m.skills],
                    )
                    for m in king.members
                ] == [
                    (3142, 484, 527, []),
                    (3150, 492, 528, []),
                ]

                assert contract.name == '沐焰莲华'
                assert contract.category.id == 2
                assert contract.category.is_group_unlock is True
                assert contract.cost_item.id == 1722827
                assert contract.cost_count == 6
                assert contract.diamond_cost is None
                assert contract.bitbuf == 11018
                assert contract.choice == 32
                assert [
                    (
                        m.pet.id,
                        m.before_soulmark.id,
                        m.after_soulmark.id,
                        [s.id for s in m.skills],
                    )
                    for m in contract.members
                ] == [
                    (4219, 1438, 1992, [38042]),
                    (4407, 1625, 1993, []),
                ]

                # Pet 反向单数关联
                pet_4219 = await session.get(PetORM, 4219)
                pet_9999 = await session.get(PetORM, 9999)
                assert pet_4219 is not None
                assert pet_9999 is not None
                api_pet_4219 = await to_api(pet_4219, session=session)
                api_pet_9999 = await to_api(pet_9999, session=session)
                assert api_pet_4219.partner is not None
                assert api_pet_4219.partner.id == 6
                assert api_pet_9999.partner is None

                # Soulmark 反向单数关联（仅强化后魂印关联）
                sm_before = await session.get(SoulmarkORM, 1438)
                sm_after = await session.get(SoulmarkORM, 1992)
                assert sm_before is not None
                assert sm_after is not None
                api_sm_before = await to_api(sm_before, session=session)
                api_sm_after = await to_api(sm_after, session=session)
                assert api_sm_before.partner is None
                assert api_sm_after.partner is not None
                assert api_sm_after.partner.id == 6

                # Skill 反向单数关联
                sk_partner = await session.get(SkillORM, 38042)
                sk_normal = await session.get(SkillORM, 10001)
                assert sk_partner is not None
                assert sk_normal is not None
                api_sk_partner = await to_api(sk_partner, session=session)
                api_sk_normal = await to_api(sk_normal, session=session)
                assert api_sk_partner.partner is not None
                assert api_sk_partner.partner.id == 6
                assert api_sk_normal.partner is None
        finally:
            await engine.dispose()

    asyncio.run(_verify())


def test_pet_partner_analyzer_rejects_ambiguous_soulmarks():
    store = SourceStore.from_memory(
        unity={
            'partner.json': {
                'data': [
                    {
                        'id': 1,
                        'type': '2',
                        'partnerName': '异常测试',
                        'partnerNumber': 1,
                        'partnerMonsterId': [5001],
                        'cost': 4,
                        'bitbuf': 100,
                        'choice': 1,
                    }
                ]
            },
            'partnerEffectUpgrade.json': {
                'data': [
                    {
                        'id': 1,
                        'monID': 5001,
                        'descBefore': '',
                        'descAfter': '',
                        'skill': [],
                    }
                ]
            },
            'effectIcon.json': {
                'root': {
                    'effect': [
                        {
                            'id': 1,
                            'pet_id': [5001],
                            'to': 0,
                            'intensify': 0,
                            'is_adv': 0,
                            'effect_id': 1,
                        }
                    ]
                }
            },
            'awakendetail.json': {'root': {'task': []}},
        }
    )
    engine = create_engine('sqlite://')
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        with pytest.raises(ValueError, match='无法唯一确定'):
            PetPartnerAnalyzer(store).analyze(session)
