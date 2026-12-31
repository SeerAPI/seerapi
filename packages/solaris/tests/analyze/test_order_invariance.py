"""验证分析器对源数据顺序变化的抗性，防止误覆盖与主键漂移。"""

from copy import deepcopy
import logging

from sqlmodel import Session, SQLModel, create_engine, select

import seerapi_models  # noqa: F401  注册全部 SQLModel 表
from seerapi_models.achievement import (
    AchievementBranchORM,
    AchievementORM,
    AchievementTypeORM,
)
from seerapi_models.factor_design import FactorDesignORM
from seerapi_models.items import FactorORM, ItemORM, SkillActivationItemORM
from seerapi_models.pet.pet_effect import PetEffectGroupORM, PetEffectORM
from seerapi_models.pet.pet_skin import PetSkinCardShopStatus, PetSkinORM
from solaris.analyze.analyzers.achievement import AchievementAnalyzer
from solaris.analyze.analyzers.effect import NewSeAnalyzer
from solaris.analyze.analyzers.factor_design import DesignAnalyzer
from solaris.analyze.analyzers.items._general import ItemAnalyzer
from solaris.analyze.analyzers.items.equip import EquipAnalyzer
from solaris.analyze.analyzers.items.factor import FactorAnalyzer
from solaris.analyze.analyzers.items.skill_activation_item import (
    SkillActivationItemAnalyzer,
)
from solaris.analyze.analyzers.pet.pet import PetAnalyzer
from solaris.analyze.analyzers.pet.pet_skin import PetSkinAnalyzer
from solaris.analyze.store import SourceStore


def _make_analyzer(analyzer_cls, *, unity=None, flash=None, patch=None):
    store = SourceStore.from_memory(
        unity=deepcopy(unity or {}),
        flash=deepcopy(flash or {}),
        patch=deepcopy(patch or {}),
    )
    return analyzer_cls(store)


def _make_session() -> Session:
    engine = create_engine('sqlite://')
    SQLModel.metadata.create_all(engine)
    return Session(engine)


class TestSkillActivationCompoundKey:
    """高风险 #2：同技能多精灵激活道具不得互相覆盖。"""

    def test_same_skill_for_multiple_pets_preserves_all_mappings(self):
        sp_moves = [
            {
                'id': 1,
                'item': 170001,
                'itemname': '道具A',
                'itemnumber': 1,
                'monster': 1001,
                'moves': 50001,
                'movesname': '通用特训技',
                'movetype': 1,
            },
            {
                'id': 2,
                'item': 170002,
                'itemname': '道具B',
                'itemnumber': 2,
                'monster': 1002,
                'moves': 50001,
                'movesname': '通用特训技',
                'movetype': 1,
            },
        ]

        forward = _make_analyzer(
            PetAnalyzer,
            unity={'sp_hide_moves.json': {'config': {'sp_moves': sp_moves}}},
        )
        reversed_ = _make_analyzer(
            PetAnalyzer,
            unity={
                'sp_hide_moves.json': {'config': {'sp_moves': list(reversed(sp_moves))}}
            },
        )

        for analyzer in (forward, reversed_):
            assert analyzer.get_skill_activation_item(50001, 1001) == 170001
            assert analyzer.get_skill_activation_item(50001, 1002) == 170002
            assert analyzer.get_skill_activation_item(50001, 1003) is None

    def test_duplicate_pet_skill_pair_prefers_higher_source_id(self):
        sp_moves = [
            {
                'id': 10,
                'item': 170010,
                'itemname': '新道具',
                'itemnumber': 1,
                'monster': 1001,
                'moves': 50001,
                'movesname': '技能',
                'movetype': 1,
            },
            {
                'id': 5,
                'item': 170005,
                'itemname': '旧道具',
                'itemnumber': 1,
                'monster': 1001,
                'moves': 50001,
                'movesname': '技能',
                'movetype': 1,
            },
        ]
        analyzer = _make_analyzer(
            PetAnalyzer,
            unity={'sp_hide_moves.json': {'config': {'sp_moves': sp_moves}}},
        )
        assert analyzer.get_skill_activation_item(50001, 1001) == 170010


class TestPetSkinPriceAggregation:
    """高风险 #3：皮肤多条商城/抽取/神秘屋记录与输入顺序无关。"""

    def _run_skin_analyzer(self, shops, gachas, pools) -> PetSkinORM:
        unity = {
            'pet_skin.json': {
                'pet_skins': {
                    'skin': [
                        {
                            'id': 101,
                            'name': '测试皮肤',
                            'mon_id': 1,
                            'type': 1,
                            'skin_kind': [{'skin_type': 0, 'year': 0}],
                        }
                    ]
                }
            },
            'pet_skin_rewardtype.json': {'data': []},
            'monsters.json': {'monsters': {'monster': []}},
            'skin_shop.json': {'skins': {'skin': shops}},
            'skinStoregacha.json': {'item': gachas},
            'skinStorePool.json': {'item': pools},
        }
        analyzer = _make_analyzer(
            PetSkinAnalyzer,
            unity=unity,
            flash={'config.xml.PetLeftAndRightXmlInfo_petClass.xml': {}},
        )
        with _make_session() as session:
            analyzer.analyze(session)
            session.flush()
            return session.exec(select(PetSkinORM)).one()

    def test_prices_are_invariant_under_order_changes(self):
        shops = [
            {'id': 101, 'card_price': 0, 'diamond_price': 498},
            {'id': 101, 'card_price': 298, 'diamond_price': 0},
            {'id': 101, 'card_price': 398, 'diamond_price': 398},
        ]
        gachas = [
            {'id': 1, 'skinid': 101, 'diamondprice': 450},
            {'id': 2, 'skinid': 101, 'diamondprice': 360},
        ]
        pools = [
            {
                'id': 1,
                'poolid': 1,
                'skinid': 101,
                'starttime': 100,
                'endtime': 200,
                'dis_num': 500,
                'cos_num': 500,
                'ticket_num': 10,
            },
            {
                'id': 2,
                'poolid': 2,
                'skinid': 101,
                'starttime': 300,
                'endtime': 400,
                'dis_num': 600,
                'cos_num': 420,
                'ticket_num': 20,
            },
        ]

        skin_a = self._run_skin_analyzer(shops, gachas, pools)
        skin_b = self._run_skin_analyzer(
            list(reversed(shops)), list(reversed(gachas)), list(reversed(pools))
        )

        for skin in (skin_a, skin_b):
            assert skin.card_price == 298
            assert skin.original_card_price is None
            assert skin.card_shop_status is PetSkinCardShopStatus.unlisted
            assert skin.diamond_price == 360
            assert skin.skinhouse_price == 600
            assert skin.discounted_skinhouse_price == 420
            assert skin.ticket_num == 20

    def test_card_shop_status_and_original_price_derivation(self):
        permanent_skin = self._run_skin_analyzer(
            [
                {
                    'id': 101,
                    'card_price': 10,
                    'diamond_price': 0,
                    'original_price': 0,
                    'show': [1],
                }
            ],
            [],
            [],
        )
        assert permanent_skin.card_price == 10
        assert permanent_skin.original_card_price is None
        assert permanent_skin.card_shop_status is PetSkinCardShopStatus.permanent

        limited_skin = self._run_skin_analyzer(
            [
                {
                    'id': 101,
                    'card_price': 15,
                    'diamond_price': 0,
                    'original_price': 30,
                    'show': [3, 5],
                }
            ],
            [],
            [],
        )
        assert limited_skin.card_price == 15
        assert limited_skin.original_card_price == 30
        assert limited_skin.card_shop_status is PetSkinCardShopStatus.limited_return

        # 存在钻石直售价时归属直售页签而非礼卡常驻页签，原价不高于现价时忽略。
        mixed_skin = self._run_skin_analyzer(
            [
                {
                    'id': 101,
                    'card_price': 20,
                    'diamond_price': 398,
                    'original_price': 20,
                    'show': [7],
                }
            ],
            [],
            [],
        )
        assert mixed_skin.card_price == 20
        assert mixed_skin.original_card_price is None
        assert mixed_skin.card_shop_status is PetSkinCardShopStatus.unlisted

        # 无礼卡售价时状态与原价均为 None。
        diamond_only_skin = self._run_skin_analyzer(
            [
                {
                    'id': 101,
                    'card_price': 0,
                    'diamond_price': 398,
                    'original_price': 0,
                    'show': [7],
                }
            ],
            [],
            [],
        )
        assert diamond_only_skin.card_price is None
        assert diamond_only_skin.original_card_price is None
        assert diamond_only_skin.card_shop_status is None

    def test_card_offer_tie_breaking_is_order_invariant(self):
        shops = [
            {
                'id': 101,
                'card_price': 20,
                'diamond_price': 0,
                'original_price': 30,
                'show': [0],
            },
            {
                'id': 101,
                'card_price': 20,
                'diamond_price': 0,
                'original_price': 40,
                'show': [3, 5],
            },
            {
                'id': 101,
                'card_price': 20,
                'diamond_price': 0,
                'original_price': 0,
                'show': [2],
            },
        ]
        skin_a = self._run_skin_analyzer(shops, [], [])
        skin_b = self._run_skin_analyzer(list(reversed(shops)), [], [])

        for skin in (skin_a, skin_b):
            assert skin.card_price == 20
            assert skin.card_shop_status is PetSkinCardShopStatus.permanent
            assert skin.original_card_price is None


class TestAchievementBranchAndSeriesOrder:
    """高风险 #5：成就跨分类重复分支与系列升级链不依赖输入顺序。"""

    def _make_rule(self, rule_id: int, point: int) -> dict:
        return {
            'id': rule_id,
            'ach_name': f'成就{rule_id}',
            'desc': f'描述{rule_id}',
            'achievement_point': point,
            'hide': 0,
            'ability_title': 0,
            'abtext': '',
            'title': '',
            'title_color': '',
            'spe_name_bonus': 0,
            'threshold': '',
            'proicon': rule_id,
        }

    def test_duplicate_branch_and_series_chain_are_order_invariant(self):
        old_cat = {
            'id': 1,
            'desc': '旧分类',
            'branches': [
                {
                    'branch': [
                        {
                            'id': 112,
                            'desc': '旧迁移分支',
                            'is_show_pro': 1,
                            'is_single': 0,
                            'text': '',
                            'rule': [self._make_rule(1, 5)],
                        }
                    ]
                }
            ],
        }
        new_cat = {
            'id': 4,
            'desc': '新分类',
            'branches': [
                {
                    'branch': [
                        {
                            'id': 112,
                            'desc': '新迁移分支',
                            'is_show_pro': 1,
                            'is_single': 0,
                            'text': '',
                            'rule': [
                                self._make_rule(3, 15),
                                self._make_rule(1, 5),
                                self._make_rule(2, 10),
                            ],
                        }
                    ]
                }
            ],
        }

        for categories in ([old_cat, new_cat], [new_cat, old_cat]):
            config = {'achievement_rules': {'type': deepcopy(categories)}}
            ach_analyzer = _make_analyzer(
                AchievementAnalyzer, unity={'achievements.json': config}
            )
            design_analyzer = _make_analyzer(
                DesignAnalyzer, unity={'achievements.json': config}
            )

            with _make_session() as session:
                ach_analyzer.analyze(session)
                session.flush()

                branch = session.get(AchievementBranchORM, 112)
                assert branch is not None
                assert branch.type_id == 4
                assert branch.point_total == 30

                old_type = session.get(AchievementTypeORM, 1)
                new_type = session.get(AchievementTypeORM, 4)
                assert old_type is not None
                assert old_type.point_total == 0
                assert new_type is not None
                assert new_type.point_total == 30

                achievements = session.exec(
                    select(AchievementORM).order_by(AchievementORM.id)
                ).all()
                assert [a.id for a in achievements] == [5112001, 5112002, 5112003]
                assert [a.next_level_achievement_id for a in achievements] == [
                    5112002,
                    5112003,
                    None,
                ]

            assert design_analyzer.achievement_branch_types[112] == 4


class TestCrossCategoryItemMerging:
    """中风险引用 1：ItemAnalyzer / FactorAnalyzer / EquipAnalyzer 统一跨分类合并。"""

    def _build_item_unity(self, *, reverse_cats: bool) -> dict:
        cats = [
            {'id': 1, 'db_cat_id': 1, 'max': 1, 'name': '装备1', 'url': ''},
            {'id': 13, 'db_cat_id': 13, 'max': 1, 'name': '装备13', 'url': ''},
            {'id': 24, 'db_cat_id': 24, 'max': 999, 'name': '因子', 'url': ''},
        ]
        if reverse_cats:
            cats = list(reversed(cats))
        return {
            'itemsOptimizeCat.json': {'root': {'cats': cats}},
            'itemsTip.json': {'root': {'item': []}},
            'itemsOptimizeCatItems1.json': {
                'root': {
                    'items': [
                        # 权威分类为 1
                        {'id': 10001, 'name': '正确装备', 'max': 1, 'cat_id': 1},
                        # 误放在分类 1 中的因子条目（声明 cat_id=24）
                        {'id': 24001, 'name': '错误因子名', 'max': 1, 'cat_id': 24},
                    ]
                }
            },
            'itemsOptimizeCatItems13.json': {
                'root': {
                    'items': [
                        # 误放在分类 13 中的旧拷贝（声明 cat_id=1）
                        {'id': 10001, 'name': '错误装备', 'max': 1, 'cat_id': 1},
                    ]
                }
            },
            'itemsOptimizeCatItems24.json': {
                'root': {
                    'items': [
                        # 权威分类为 24
                        {'id': 24001, 'name': '正确因子名', 'max': 999, 'cat_id': 24},
                    ]
                }
            },
            'Fragment.json': {
                'root': {
                    'fragment': [
                        {
                            'id': 24001,
                            'pet_limit': 1,
                            'pet_consume': 100,
                            'moves_consume': 0,
                            'new_se_consume': 0,
                            'needmon_id': 0,
                            'monster_id': 1,
                            'move_id': 0,
                            'effect_id': 0,
                        }
                    ]
                }
            },
        }

    def test_item_factor_and_equip_agree_regardless_of_category_order(self):
        for reverse_cats in (False, True):
            unity = self._build_item_unity(reverse_cats=reverse_cats)

            item_analyzer = _make_analyzer(ItemAnalyzer, unity=unity)
            factor_analyzer = _make_analyzer(FactorAnalyzer, unity=unity)
            equip_analyzer = _make_analyzer(EquipAnalyzer, unity=unity)

            with _make_session() as session:
                item_analyzer.analyze(session)
                factor_analyzer.analyze(session)
                session.flush()

                equip_item = session.get(ItemORM, 10001)
                factor_item = session.get(ItemORM, 24001)
                factor = session.get(FactorORM, 24001)

                assert equip_item is not None
                assert equip_item.name == '正确装备'
                assert factor_item is not None
                assert factor_item.name == '正确因子名'
                assert factor is not None
                assert factor.name == '正确因子名'

            equip_items = equip_analyzer._get_equip_items_data()
            assert equip_items[10001]['name'] == '正确装备'


class TestSkillActivationItemDeduplication:
    """中风险引用 2：同 ID 技能激活道具按确定优先级去重并记录冲突告警。"""

    def test_order_invariant_selection_and_conflict_warning(self, caplog):
        sp_moves = [
            {
                'id': 20,
                'item': 170100,
                'itemname': '高优先级道具',
                'itemnumber': 5,
                'monster': 1002,
                'moves': 50002,
                'movesname': '技能B',
                'movetype': 1,
            },
            {
                'id': 10,
                'item': 170100,
                'itemname': '低优先级道具',
                'itemnumber': 2,
                'monster': 1001,
                'moves': 50001,
                'movesname': '技能A',
                'movetype': 1,
            },
            {
                'id': 30,
                'item': 170100,
                'itemname': '',
                'itemnumber': 99,
                'monster': 1003,
                'moves': 50003,
                'movesname': '技能C',
                'movetype': 1,
            },
        ]

        results = []
        with caplog.at_level(logging.WARNING):
            for entries in (sp_moves, list(reversed(sp_moves))):
                analyzer = _make_analyzer(
                    SkillActivationItemAnalyzer,
                    unity={'sp_hide_moves.json': {'config': {'sp_moves': entries}}},
                )
                with _make_session() as session:
                    analyzer.analyze(session)
                    session.flush()
                    record = session.get(SkillActivationItemORM, 170100)
                    assert record is not None
                    results.append((record.name, record.item_number))

        assert results == [('高优先级道具', 5), ('高优先级道具', 5)]
        assert '存在多条属性不一致的配置' in caplog.text


class TestFactorDesignRuleDeduplication:
    """中风险引用 3：因子关卡局部规则去重与禁宠集合保持一致。"""

    def _make_design(self, rules: list[dict]) -> dict:
        return {
            'id': 11,
            'achievement': None,
            'configure': None,
            'easy_battle': {
                'desc': '简单',
                'task': [],
                'battle_cnt': 0,
                'out': 10,
                'task_style': 1,
                'rule_id': '2',
            },
            'normal_battle': None,
            'hard_battle': None,
            'reward': {
                'item_id': 2400001,
                'mint_mark_id': 0,
                'gain_value': 0,
                'monster_id': 1,
            },
            'rules': {'rule': rules},
            'sweep': None,
        }

    def test_conflicting_duplicate_rule_id_warns_and_stays_order_invariant(
        self, caplog
    ):
        rules = [
            {
                'id': 2,
                'mould_id': 3,
                'args': '3022',
                'check_tips': '禁用精灵',
                'fail_tips': '',
                'repeat_tips': '',
                'user_info': '',
            },
            {
                'id': 2,
                'mould_id': 4,
                'args': '100',
                'check_tips': '精灵等级为100',
                'fail_tips': '',
                'repeat_tips': '',
                'user_info': '',
            },
        ]

        results = []
        with caplog.at_level(logging.WARNING):
            for ordered_rules in (rules, list(reversed(rules))):
                design = self._make_design(deepcopy(ordered_rules))
                analyzer = _make_analyzer(
                    DesignAnalyzer,
                    unity={
                        'new_super_design.json': {'root': {'design': [design]}},
                        'achievements.json': {'achievement_rules': {'type': []}},
                    },
                )
                with _make_session() as session:
                    analyzer.analyze(session)
                    session.flush()
                    record = session.get(FactorDesignORM, 11)
                    assert record is not None
                    assert len(record.rule_definitions) == 1
                    rule_def = record.rule_definitions[0]
                    banned_pets = [
                        link.pet_id for link in record.difficulties[0].banned_pet_links
                    ]
                    results.append((rule_def.tips, rule_def.args, banned_pets))

        # mould_id=4 的普通规则被选中，且不会因被覆盖的 mould_id=3 误生成禁宠记录。
        assert results == [
            ('精灵等级为100', [100], []),
            ('精灵等级为100', [100], []),
        ]
        assert '存在内容冲突的重复规则 ID 2' in caplog.text

    def test_identical_duplicate_rule_id_deduplicates_cleanly(self):
        ban_rule = {
            'id': 2,
            'mould_id': 3,
            'args': '3022 3460',
            'check_tips': '禁用精灵',
            'fail_tips': '',
            'repeat_tips': '',
            'user_info': '',
        }
        design = self._make_design([ban_rule, deepcopy(ban_rule)])
        analyzer = _make_analyzer(
            DesignAnalyzer,
            unity={
                'new_super_design.json': {'root': {'design': [design]}},
                'achievements.json': {'achievement_rules': {'type': []}},
            },
        )
        with _make_session() as session:
            analyzer.analyze(session)
            session.flush()
            record = session.get(FactorDesignORM, 11)
            assert record is not None
            assert len(record.rule_definitions) == 1
            assert [
                link.pet_id for link in record.difficulties[0].banned_pet_links
            ] == [3022, 3460]


class TestPetEffectGroupOrderInvariance:
    """中风险引用 4：特性组 ID 按 Idx 升序分配，不受源数组顺序影响。"""

    def test_group_ids_are_independent_of_input_order(self):
        items = [
            {
                'Idx': 1001,
                'Stat': 1,
                'Desc': '瞬杀',
                'Intro': '瞬杀1星',
                'Des': '',
                'Eid': 10,
                'Args': '1',
                'StarLevel': 1,
                'ItemId': 0,
                'AdditionNum': 0,
                'AdditionType': 0,
            },
            {
                'Idx': 1006,
                'Stat': 1,
                'Desc': '坚硬',
                'Intro': '坚硬1星',
                'Des': '',
                'Eid': 11,
                'Args': '5',
                'StarLevel': 1,
                'ItemId': 0,
                'AdditionNum': 0,
                'AdditionType': 0,
            },
            {
                'Idx': 1002,
                'Stat': 1,
                'Desc': '瞬杀',
                'Intro': '瞬杀2星',
                'Des': '',
                'Eid': 10,
                'Args': '2',
                'StarLevel': 2,
                'ItemId': 0,
                'AdditionNum': 0,
                'AdditionType': 0,
            },
        ]

        group_maps = []
        effect_groups = []
        for ordered in (items, list(reversed(items)), [items[1], items[2], items[0]]):
            analyzer = _make_analyzer(
                NewSeAnalyzer, unity={'new_se.json': {'NewSe': {'NewSeIdx': ordered}}}
            )
            with _make_session() as session:
                analyzer.analyze(session)
                session.flush()
                groups = session.exec(select(PetEffectGroupORM)).all()
                effects = session.exec(select(PetEffectORM)).all()
                group_maps.append({group.name: group.id for group in groups})
                effect_groups.append(
                    {effect.id: effect.effect_group_id for effect in effects}
                )

        assert group_maps == [
            {'瞬杀': 1, '坚硬': 2},
            {'瞬杀': 1, '坚硬': 2},
            {'瞬杀': 1, '坚硬': 2},
        ]
        assert effect_groups[0] == effect_groups[1] == effect_groups[2]
