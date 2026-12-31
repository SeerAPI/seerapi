import asyncio
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlmodel import Session, create_engine, select

import seerapi_models  # noqa: F401
from seerapi_models import (
    SomuaAbilityKind,
    SomuaAbilityORM,
    SomuaAchievementORM,
    SomuaActionORM,
    SomuaActionTrigger,
    SomuaAttributeTierORM,
    SomuaGeneORM,
    SomuaMainAttribute,
    SomuaNatureORM,
    SomuaORM,
    SomuaPartSlot,
    SomuaRankingORM,
    SomuaSoulmarkORM,
    SomuaStackRule,
    SomuaStatusEffectORM,
    to_api,
)
from seerapi_models.element_type import ElementTypeORM, TypeCombinationORM
from seerapi_models.items import ItemCategoryORM, ItemORM
from seerapi_models.metadata import ApiMetadataBase
from seerapi_models.pet.pet import (
    BaseStatORM,
    PetGenderORM,
    PetMountTypeORM,
    PetORM,
    PetVipBuffORM,
    YieldingEvORM,
)
from solaris.analyze import run_all_analyzer
from solaris.analyze.analyzers.somua import SomuaAnalyzer
from solaris.analyze.base import BaseAnalyzer
from solaris.analyze.bulk_sqlite import build_record
from solaris.analyze.store import SourceStore


def _make_store() -> SourceStore:
    return SourceStore.from_memory(
        unity={
            'SomuaBasicAttritube.json': {
                'data': [
                    {
                        'id': 5,
                        'attack_value': 30,
                        'health_value': 369,
                        'speed_value': 122,
                        'attack_ratio': 62,
                        'defense_ratio': 19,
                        'body_ratio': 875,
                        'knock_ratio': 123,
                        'critical_chance': 70,
                        'critical_damage_ratio': 397,
                    },
                    {
                        'id': 9,
                        'attack_value': 42,
                        'health_value': 488,
                        'speed_value': 152,
                        'attack_ratio': 85,
                        'defense_ratio': 35,
                        'body_ratio': 975,
                        'knock_ratio': 131,
                        'critical_chance': 110,
                        'critical_damage_ratio': 436,
                    },
                    {
                        'id': 15,
                        'attack_value': 68,
                        'health_value': 739,
                        'speed_value': 212,
                        'attack_ratio': 138,
                        'defense_ratio': 54,
                        'body_ratio': 1075,
                        'knock_ratio': 143,
                        'critical_chance': 160,
                        'critical_damage_ratio': 510,
                    },
                    {
                        'id': 17,
                        'attack_value': 79,
                        'health_value': 849,
                        'speed_value': 237,
                        'attack_ratio': 162,
                        'defense_ratio': 58,
                        'body_ratio': 1125,
                        'knock_ratio': 147,
                        'critical_chance': 180,
                        'critical_damage_ratio': 538,
                    },
                ]
            },
            'SomuaFilterConfig.json': {
                'data': [
                    {
                        'id': 1,
                        'category': 1,
                        'name': '攻击++',
                        'entrys': '20001',
                        'mutual': '6',
                        'icon': '',
                    },
                    {
                        'id': 7,
                        'category': 2,
                        'name': '生命+',
                        'entrys': '20001',
                        'mutual': '2',
                        'icon': '',
                    },
                    {
                        'id': 100,
                        'category': 3,
                        'name': '远程',
                        'entrys': '10001;11001',
                        'mutual': '',
                        'icon': '',
                    },
                    {
                        'id': 200,
                        'category': 4,
                        'name': '移动',
                        'entrys': '40001',
                        'mutual': '',
                        'icon': '',
                    },
                    {
                        'id': 201,
                        'category': 4,
                        'name': '中毒',
                        'entrys': '30001;30003',
                        'mutual': '',
                        'icon': '',
                    },
                    {
                        'id': 222,
                        'category': 4,
                        'name': '增伤',
                        'entrys': '30003',
                        'mutual': '',
                        'icon': '',
                    },
                ]
            },
            'SomuaModelConfig.json': {
                'data': [
                    {
                        'id': 1,
                        'name': '布鲁',
                        'describe': '介绍',
                        'pet_id': 108,
                        'season': '',
                        'main_att': '<sprite name=SPD>速度',
                        'attack_mode': 10001,
                        'attack_mode_sp': 11001,
                        'nature_pool': '20001',
                        'addon_pool': '30001,40001',
                        'addon_pool_sp': '30003',
                        'is_body': 1,
                        'is_expression': 1,
                        'is_hand': 1,
                        'is_ear': 1,
                        'is_tail': 0,
                        'is_head': 0,
                        'is_topwear': 0,
                        'is_back': 0,
                        'is_surrounding': 0,
                    },
                    {
                        'id': 50,
                        'name': '巨婴苏摩',
                        'describe': '巨婴介绍',
                        'pet_id': 999999,
                        'season': '',
                        'main_att': '<sprite name=HLP>生命',
                        'attack_mode': 10050,
                        'attack_mode_sp': 11050,
                        'nature_pool': '20001',
                        'addon_pool': '30001',
                        'addon_pool_sp': '30003',
                        'is_body': 1,
                        'is_expression': 1,
                        'is_hand': 0,
                        'is_ear': 0,
                        'is_tail': 0,
                        'is_head': 0,
                        'is_topwear': 0,
                        'is_back': 0,
                        'is_surrounding': 0,
                    },
                    {
                        'id': 67,
                        'name': '圣光灵神sp',
                        'describe': '圣光介绍',
                        'pet_id': 93311,
                        'season': '1',
                        'main_att': '<sprite name=ATK>攻击',
                        'attack_mode': 10067,
                        'attack_mode_sp': 11067,
                        'nature_pool': '20001',
                        'addon_pool': '30001',
                        'addon_pool_sp': '30003',
                        'is_body': 2,
                        'is_expression': 1,
                        'is_hand': 1,
                        'is_ear': 0,
                        'is_tail': 0,
                        'is_head': 2,
                        'is_topwear': 1,
                        'is_back': 1,
                        'is_surrounding': 1,
                    },
                ]
            },
            'SomuaEntryConfig.json': {
                'data': [
                    # 4 条占位记录应被过滤
                    {
                        'id': 10000,
                        'name': '某种攻击',
                        'desc': '占位',
                        'type': 1,
                        'rarity': 0,
                        'value1': 780,
                        'value2': 0,
                        'value3': 0,
                        'value4': 0,
                        'value5': 0,
                        'value6': 0,
                    },
                    {
                        'id': 20000,
                        'name': '某种性格',
                        'desc': '占位',
                        'type': 4,
                        'rarity': 0,
                        'value1': 11,
                        'value2': 11,
                        'value3': 11,
                        'value4': 11,
                        'value5': 11,
                        'value6': 0,
                    },
                    {
                        'id': 30000,
                        'name': '某种效果',
                        'desc': '占位',
                        'type': 3,
                        'rarity': 1,
                        'value1': 7001,
                        'value2': 0,
                        'value3': 0,
                        'value4': 0,
                        'value5': 0,
                        'value6': 0,
                    },
                    {
                        'id': 40000,
                        'name': '某种移动',
                        'desc': '占位',
                        'type': 2,
                        'rarity': 1,
                        'value1': 0,
                        'value2': 0,
                        'value3': 0,
                        'value4': 0,
                        'value5': 0,
                        'value6': 0,
                    },
                    # 正式魂印
                    {
                        'id': 10001,
                        'name': '海洋之心',
                        'desc': '发射水泡[99%*ATK]',
                        'type': 1,
                        'rarity': 0,
                        'value1': 990,
                        'value2': 5001,
                        'value3': 0,
                        'value4': 1,
                        'value5': 0,
                        'value6': 0,
                    },
                    {
                        'id': 11001,
                        'name': '真·海洋之心',
                        'desc': '强化水泡',
                        'type': 1,
                        'rarity': 0,
                        'value1': 1090,
                        'value2': 5001,
                        'value3': 0,
                        'value4': 0,
                        'value5': 0,
                        'value6': 0,
                    },
                    {
                        'id': 10050,
                        'name': '巨婴冲撞',
                        'desc': '冲撞',
                        'type': 1,
                        'rarity': 0,
                        'value1': 500,
                        'value2': 0,
                        'value3': 0,
                        'value4': 0,
                        'value5': 0,
                        'value6': 0,
                    },
                    {
                        'id': 11050,
                        'name': '真·巨婴冲撞',
                        'desc': '真冲撞',
                        'type': 1,
                        'rarity': 0,
                        'value1': 600,
                        'value2': 0,
                        'value3': 0,
                        'value4': 0,
                        'value5': 0,
                        'value6': 0,
                    },
                    {
                        'id': 10067,
                        'name': '圣光审判',
                        'desc': '审判',
                        'type': 1,
                        'rarity': 0,
                        'value1': 800,
                        'value2': 0,
                        'value3': 0,
                        'value4': 0,
                        'value5': 0,
                        'value6': 0,
                    },
                    {
                        'id': 11067,
                        'name': '真·圣光审判',
                        'desc': '真审判',
                        'type': 1,
                        'rarity': 0,
                        'value1': 900,
                        'value2': 0,
                        'value3': 0,
                        'value4': 0,
                        'value5': 0,
                        'value6': 0,
                    },
                    # 性格
                    {
                        'id': 20001,
                        'name': '固执',
                        'desc': '压制 攻击力17级，防御力9级，生命力15级，暴击力5级，速度力9级。',
                        'type': 4,
                        'rarity': 0,
                        'value1': 17,
                        'value2': 9,
                        'value3': 15,
                        'value4': 5,
                        'value5': 9,
                        'value6': 0,
                    },
                    # 特质词条（效果 + 移动）
                    {
                        'id': 30001,
                        'name': '中毒攻击I',
                        'desc': '施加中毒',
                        'type': 3,
                        'rarity': 1,
                        'value1': 7001,
                        'value2': 12,
                        'value3': 2000,
                        'value4': 2000,
                        'value5': 0,
                        'value6': 0,
                    },
                    {
                        'id': 30003,
                        'name': '中毒攻击III',
                        'desc': '施加高级中毒',
                        'type': 3,
                        'rarity': 3,
                        'value1': 7001,
                        'value2': 17,
                        'value3': 6000,
                        'value4': 2000,
                        'value5': 0,
                        'value6': 0,
                    },
                    {
                        'id': 40001,
                        'name': '追逐步伐 I',
                        'desc': '加速追逐',
                        'type': 2,
                        'rarity': 1,
                        'value1': 300,
                        'value2': 400,
                        'value3': 0,
                        'value4': 0,
                        'value5': 0,
                        'value6': 0,
                    },
                ]
            },
            'SomuaStatusEffectConfig.json': {
                'data': [
                    {
                        'id': 7001,
                        'status_name': '中毒',
                        'status_desc': '每秒受到 value% 伤害',
                        'type': 2,
                        'max_stack': 1,
                        'stack_rule': 'refresh',
                        'value_rule': '',
                        'icon': 0,
                        'fx_on_get': '',
                        'fx_on_load': 'fx_poison',
                        'fx_on_trig': 'fx_poisonTrig',
                    },
                    {
                        'id': 7022,
                        'status_name': '韧性',
                        'status_desc': '减少控制时长',
                        'type': 1,
                        'max_stack': 1,
                        'stack_rule': 'replaceStronger',
                        'value_rule': '',
                        'icon': 0,
                        'fx_on_get': '',
                        'fx_on_load': '',
                        'fx_on_trig': '',
                    },
                ]
            },
            'SomuaGeneConfig.json': {
                'data': [
                    {
                        'id': 1,
                        'gene': '可爱',
                        'rarity': 3,
                        'foodid': 1727526,
                        'shop_id': 1,
                        'skinbaby': '',
                        'skinteen': '',
                        'sort': 8,
                    },
                    {
                        'id': 14,
                        'gene': '突变',
                        'rarity': 0,
                        'foodid': 0,
                        'shop_id': 0,
                        'skinbaby': '',
                        'skinteen': '',
                        'sort': 0,
                    },
                ]
            },
            'SomuaRankingConfig.json': {
                'data': [
                    {
                        'id': 1,
                        'name': '青铜I',
                        'phase': 1,
                        'level': '1',
                        'minscore': '',
                        'icon': 1,
                        'is_falling': 1,
                    },
                    {
                        'id': 16,
                        'name': '苏摩大师',
                        'phase': 6,
                        'level': '',
                        'minscore': '1000',
                        'icon': 16,
                        'is_falling': 0,
                    },
                ]
            },
            'SomuaAchievementConfig.json': {
                'data': [
                    {
                        'id': 1,
                        'name': '完美基因',
                        'desc': '6种基因完全匹配',
                        'type': 1,
                        'condition': 6,
                        'icon': 1,
                    }
                ]
            },
            'dangoAction.json': {
                'data': [
                    {
                        'id': 1,
                        'action_team': 1,
                        'action': 'happy',
                        'describ': '今天天气真好！',
                        'dango_id': None,
                        'limit_dango': 0,
                        'limit_type': 1,
                        'value': 30,
                    },
                    {
                        'id': 127,
                        'action_team': 2,
                        'action': 'power',
                        'describ': '遇到大块头了！',
                        'dango_id': [1],
                        'limit_dango': 50,
                        'limit_type': 1,
                        'value': 30,
                    },
                    {
                        'id': 204,
                        'action_team': 3,
                        'action': '',
                        'describ': '别戳我啦~',
                        'dango_id': [67],
                        'limit_dango': 0,
                        'limit_type': 1,
                        'value': 30,
                    },
                ]
            },
        }
    )


def _seed_dependencies(session: Session) -> None:
    session.add_all(
        [
            build_record(session, ElementTypeORM, id=0, name='无属性', name_en='none'),
            build_record(
                session,
                TypeCombinationORM,
                id=0,
                name='无属性',
                name_en='none',
                primary_id=0,
            ),
            build_record(
                session, PetGenderORM, id=0, name='无性别', description='无性别'
            ),
            build_record(
                session, PetVipBuffORM, id=0, name='无加成', description='无加成'
            ),
            build_record(
                session, PetMountTypeORM, id=0, name='不可骑乘', description='不可骑乘'
            ),
            build_record(session, ItemCategoryORM, id=1, name='道具', max=9999),
            build_record(
                session, ItemORM, id=1727526, name='可爱糖果', max=999, category_id=1
            ),
        ]
    )
    stats = {'atk': 1, 'def_': 2, 'sp_atk': 3, 'sp_def': 4, 'spd': 5, 'hp': 6}
    for pet_id, name in ((108, '布鲁'), (13311, '圣光灵神SP')):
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
                has_resistance=False,
                resource_id=pet_id,
                gender_id=0,
                type_id=0,
                base_stats=build_record(session, BaseStatORM, id=pet_id, **stats),
                yielding_ev=build_record(session, YieldingEvORM, id=pet_id, **stats),
            )
        )


class _SeedDepsAnalyzer(BaseAnalyzer):
    def analyze(self, session: Session) -> None:
        _seed_dependencies(session)


def _metadata() -> ApiMetadataBase:
    return ApiMetadataBase(
        api_url='https://api.example.com',
        api_version='v2',
        generator_name='solaris',
        generator_version='200.0.0b1',
        generate_time=datetime(2026, 12, 30, 0, 0, 0, tzinfo=UTC),
    )


def test_somua_analyzer_and_to_api_roundtrip(tmp_path) -> None:
    """验证 SomuaAnalyzer 写入快照并通过 AsyncSession 完整转换为 9 个 P0 API 资源。"""
    db_path = tmp_path / 'somua.db'
    run_all_analyzer(
        [_SeedDepsAnalyzer, SomuaAnalyzer],
        db_url=f'sqlite:///{db_path.as_posix()}',
        metadata=_metadata(),
        source_store=_make_store(),
    )

    async def _verify() -> None:
        async_engine = create_async_engine(f'sqlite+aiosqlite:///{db_path.as_posix()}')
        try:
            async with AsyncSession(async_engine) as session:
                # 占位条目均被过滤
                assert await session.get(SomuaSoulmarkORM, 10000) is None
                assert await session.get(SomuaNatureORM, 20000) is None
                assert await session.get(SomuaAbilityORM, 30000) is None
                assert await session.get(SomuaAbilityORM, 40000) is None

                # 验证 Somua 转换：普通、巨婴苏摩(pet=None)、圣光灵神sp(93311 -> 13311)
                bulu_orm = await session.get(SomuaORM, 1)
                assert bulu_orm is not None
                bulu = await to_api(bulu_orm, session=session)
                assert bulu.pet is not None
                assert bulu.pet.id == 108
                assert bulu.resource_id == 108
                assert bulu.icon_path == 'somua/108.png'
                assert bulu.season is None
                assert bulu.main_attribute is SomuaMainAttribute.spd
                assert bulu.available_parts == [
                    SomuaPartSlot.body,
                    SomuaPartSlot.expression,
                    SomuaPartSlot.hand,
                    SomuaPartSlot.ear,
                ]
                assert bulu.soulmark.id == 10001
                assert bulu.sp_soulmark.id == 11001
                assert [ref.id for ref in bulu.nature_pool] == [20001]
                assert [ref.id for ref in bulu.ability_pool] == [30001, 40001]
                assert [ref.id for ref in bulu.sp_ability_pool] == [30003]

                baby_orm = await session.get(SomuaORM, 50)
                assert baby_orm is not None
                baby = await to_api(baby_orm, session=session)
                assert baby.resource_id == 999999
                assert baby.pet is None
                assert baby.icon_path == 'somua/999999.png'

                sp_orm = await session.get(SomuaORM, 67)
                assert sp_orm is not None
                sp = await to_api(sp_orm, session=session)
                assert sp.resource_id == 93311
                assert sp.pet is not None
                assert sp.pet.id == 13311
                assert sp.season == 1
                assert sp.icon_path == 'somua/93311.png'
                assert SomuaPartSlot.body in sp.available_parts
                assert SomuaPartSlot.head in sp.available_parts

                # 魂印（有流派与无流派、参数去尾0）
                sm_orm = await session.get(SomuaSoulmarkORM, 10001)
                assert sm_orm is not None
                sm = await to_api(sm_orm, session=session)
                assert sm.is_sp is False
                assert sm.combat_style is not None
                assert sm.combat_style.name == '远程'
                assert sm.somua.id == 1
                assert sm.params == [990, 5001, 0, 1]

                sm_no_style_orm = await session.get(SomuaSoulmarkORM, 11050)
                assert sm_no_style_orm is not None
                sm_no_style = await to_api(sm_no_style_orm, session=session)
                assert sm_no_style.is_sp is True
                assert sm_no_style.combat_style is None
                assert sm_no_style.somua.id == 50

                # 性格（5维档位 + 查表换算8项面板）
                nature_orm = await session.get(SomuaNatureORM, 20001)
                assert nature_orm is not None
                nature = await to_api(nature_orm, session=session)
                assert nature.primary_boost is SomuaMainAttribute.atk
                assert nature.secondary_boost is SomuaMainAttribute.hp
                assert nature.attribute_levels.attack == 17
                assert nature.attribute_levels.defense == 9
                assert nature.attribute_levels.health == 15
                assert nature.attribute_levels.critical == 5
                assert nature.attribute_levels.speed == 9
                assert nature.battle_stats.attack == 79
                assert nature.battle_stats.defense_ratio == 35
                assert nature.battle_stats.health == 739
                assert nature.battle_stats.knock_ratio == 143
                assert nature.battle_stats.critical_chance == 70
                assert nature.battle_stats.critical_damage_ratio == 397
                assert nature.battle_stats.speed == 152
                assert nature.battle_stats.attack_ratio == 85

                # 特质词条（效果多标签 & 移动）
                ab_effect_orm = await session.get(SomuaAbilityORM, 30003)
                assert ab_effect_orm is not None
                ab_effect = await to_api(ab_effect_orm, session=session)
                assert ab_effect.kind is SomuaAbilityKind.effect
                assert ab_effect.rarity == 3
                assert [tag.id for tag in ab_effect.tags] == [201, 222]

                ab_move_orm = await session.get(SomuaAbilityORM, 40001)
                assert ab_move_orm is not None
                ab_move = await to_api(ab_move_orm, session=session)
                assert ab_move.kind is SomuaAbilityKind.movement
                assert [tag.name for tag in ab_move.tags] == ['移动']

                # 属性档位、状态效果、基因、段位、成就
                tier_orm = await session.get(SomuaAttributeTierORM, 17)
                assert tier_orm is not None
                tier = await to_api(tier_orm, session=session)
                assert tier.attack_value == 79

                se_debuff_orm = await session.get(SomuaStatusEffectORM, 7001)
                assert se_debuff_orm is not None
                se_debuff = await to_api(se_debuff_orm, session=session)
                assert se_debuff.is_buff is False
                assert se_debuff.stack_rule is SomuaStackRule.refresh
                assert se_debuff.icon_path == 'somua/status_effect/7001.png'

                se_buff_orm = await session.get(SomuaStatusEffectORM, 7022)
                assert se_buff_orm is not None
                se_buff = await to_api(se_buff_orm, session=session)
                assert se_buff.is_buff is True
                assert se_buff.stack_rule is SomuaStackRule.replace_stronger

                gene1_orm = await session.get(SomuaGeneORM, 1)
                assert gene1_orm is not None
                gene1 = await to_api(gene1_orm, session=session)
                assert gene1.food_item is not None
                assert gene1.food_item.id == 1727526
                gene14_orm = await session.get(SomuaGeneORM, 14)
                assert gene14_orm is not None
                gene14 = await to_api(gene14_orm, session=session)
                assert gene14.food_item is None

                rank1_orm = await session.get(SomuaRankingORM, 1)
                assert rank1_orm is not None
                rank1 = await to_api(rank1_orm, session=session)
                assert rank1.min_score == 0
                assert rank1.level == 1
                assert rank1.is_falling is True
                assert rank1.icon_path == 'somua/rank/1.png'
                rank16_orm = await session.get(SomuaRankingORM, 16)
                assert rank16_orm is not None
                rank16 = await to_api(rank16_orm, session=session)
                assert rank16.min_score == 1000
                assert rank16.level is None
                assert rank16.is_falling is False

                ach_orm = await session.get(SomuaAchievementORM, 1)
                assert ach_orm is not None
                ach = await to_api(ach_orm, session=session)
                assert ach.type.id == 1
                assert ach.type.name == '基因血统'
                assert ach.icon_path == 'somua/achievement/1.png'

                # 互动动作（通用定时、限定相遇彩蛋、无表情点击反馈）
                act1_orm = await session.get(SomuaActionORM, 1)
                assert act1_orm is not None
                act1 = await to_api(act1_orm, session=session)
                assert act1.trigger_type is SomuaActionTrigger.interval
                assert act1.expression == 'happy'
                assert act1.text == '今天天气真好！'
                assert act1.somuas is None
                assert act1.target_somua is None

                act2_orm = await session.get(SomuaActionORM, 127)
                assert act2_orm is not None
                act2 = await to_api(act2_orm, session=session)
                assert act2.trigger_type is SomuaActionTrigger.meet
                assert act2.expression == 'power'
                assert act2.somuas is not None
                assert [ref.id for ref in act2.somuas] == [1]
                assert act2.target_somua is not None
                assert act2.target_somua.id == 50

                act3_orm = await session.get(SomuaActionORM, 204)
                assert act3_orm is not None
                act3 = await to_api(act3_orm, session=session)
                assert act3.trigger_type is SomuaActionTrigger.click
                assert act3.expression is None
                assert act3.somuas is not None
                assert [ref.id for ref in act3.somuas] == [67]
                assert act3.target_somua is None
        finally:
            await async_engine.dispose()

    asyncio.run(_verify())


def test_somua_analyzer_sqlalchemy_and_bulk_counts(tmp_path) -> None:
    """验证 SQLAlchemy 内存写入与 BulkSQLiteSession 文件写入的行数一致。"""
    run_all_analyzer(
        [_SeedDepsAnalyzer, SomuaAnalyzer],
        db_url='sqlite://',
        metadata=_metadata(),
        source_store=_make_store(),
    )

    db_path = tmp_path / 'somua_bulk.db'
    run_all_analyzer(
        [_SeedDepsAnalyzer, SomuaAnalyzer],
        db_url=f'sqlite:///{db_path.as_posix()}',
        metadata=_metadata(),
        source_store=_make_store(),
    )

    engine = create_engine(f'sqlite:///{db_path.as_posix()}')
    with Session(engine) as session:
        assert len(session.exec(select(SomuaORM)).all()) == 3
        assert len(session.exec(select(SomuaSoulmarkORM)).all()) == 6
        assert len(session.exec(select(SomuaNatureORM)).all()) == 1
        assert len(session.exec(select(SomuaAbilityORM)).all()) == 3
        assert len(session.exec(select(SomuaAttributeTierORM)).all()) == 4
        assert len(session.exec(select(SomuaStatusEffectORM)).all()) == 2
        assert len(session.exec(select(SomuaGeneORM)).all()) == 2
        assert len(session.exec(select(SomuaRankingORM)).all()) == 2
        assert len(session.exec(select(SomuaAchievementORM)).all()) == 1
        assert len(session.exec(select(SomuaActionORM)).all()) == 3
    engine.dispose()
