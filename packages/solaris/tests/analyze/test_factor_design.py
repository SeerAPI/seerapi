"""因子关卡分析器的规则选择、资源引用及分析流水线接入。"""

import asyncio
from copy import deepcopy
from datetime import UTC, datetime
import json

import pytest
from sqlalchemy.orm import selectinload
from sqlmodel import Session, SQLModel, create_engine, select

import seerapi_models  # noqa: F401  注册全部 SQLModel 表
from seerapi_models import (
    BaseStatORM,
    ElementTypeORM,
    FactorDesign,
    FactorDesignDifficultyORM,
    FactorDesignDifficultyRuleLink,
    FactorDesignLevel,
    FactorDesignORM,
    FactorORM,
    ItemCategoryORM,
    ItemORM,
    MintmarkORM,
    MintmarkTypeORM,
    PetGenderORM,
    PetMountTypeORM,
    PetORM,
    PetVipBuffORM,
    TypeCombinationORM,
    YieldingEvORM,
)
from seerapi_models.core.conversion import to_api
from seerapi_models.metadata import ApiMetadataBase
from solaris.analyze import run_all_analyzer
from solaris.analyze.analyzers.achievement import AchievementAnalyzer
from solaris.analyze.analyzers.factor_design import DesignAnalyzer
from solaris.analyze.base import BaseAnalyzer, DataImportConfig
from solaris.analyze.settings import DataSourceDirSettings


@pytest.fixture
def achievement_data():
    return {
        'achievement_rules': {
            'type': [
                {
                    'id': 4,
                    'desc': '挑战成就',
                    'branches': [
                        {
                            'branch': [
                                {
                                    'id': 145,
                                    'desc': '因子关卡',
                                    'is_show_pro': 0,
                                    'is_single': 0,
                                    'text': '',
                                    'rule': [
                                        {
                                            'id': 4,
                                            'ach_name': '通关',
                                            'desc': '通关困难难度',
                                            'achievement_point': 5,
                                            'hide': 0,
                                            'ability_title': 0,
                                            'abtext': '',
                                            'title': '',
                                            'title_color': '',
                                            'spe_name_bonus': 0,
                                            'threshold': '',
                                            'proicon': 0,
                                        }
                                    ],
                                }
                            ],
                        }
                    ],
                }
            ],
        },
    }


@pytest.fixture
def design_item():
    tasks = [
        {
            'id': 1,
            'desc': '单精灵BOSS',
            'battle_boss': 4189,
            'battle_type': 1,
            'battlelevel': 3,
        },
        {
            'id': 2,
            'desc': '多精灵BOSS',
            'battle_boss': 4078,
            'battle_type': 2,
            'battlelevel': 4,
        },
    ]

    def battle(reward_count, rule_ids=None):
        data = {
            'desc': '依次挑战',
            'task': deepcopy(tasks),
            'battle_cnt': 2,
            'out': reward_count,
            'task_style': 1,
        }
        if rule_ids is not None:
            data['rule_id'] = rule_ids
        return data

    return {
        'id': 11,
        'achievement': {'branch_id': 145, 'rule_id': 4},
        'configure': None,
        'easy_battle': battle(12),
        'normal_battle': battle(18, '2 3'),
        'hard_battle': battle(36, '7  2\t3'),
        'reward': {
            'item_id': 2400021,
            'mint_mark_id': 42055,
            'gain_value': 107938,
            'monster_id': 4246,
        },
        'rules': {
            'rule': [
                {
                    'id': 2,
                    'mould_id': 2,
                    'args': '6',
                    'check_tips': '六回合内获胜',
                    'fail_tips': '回合超限',
                    'repeat_tips': '',
                    'user_info': '200699  200700',
                },
                {
                    'id': 3,
                    'mould_id': 4,
                    'args': '100',
                    'check_tips': '精灵等级为100',
                    'fail_tips': '',
                    'repeat_tips': '',
                    'user_info': '',
                },
                {
                    'id': 7,
                    'mould_id': 3,
                    'args': '3022 3460 3022',
                    'check_tips': '禁用精灵',
                    'fail_tips': '',
                    'repeat_tips': '',
                    'user_info': '',
                },
            ],
        },
        'sweep': None,
    }


def _make_analyzer(items, achievement_data) -> DesignAnalyzer:
    analyzer = object.__new__(DesignAnalyzer)
    analyzer.data = {
        'unity': {
            'new_super_design.json': {'root': {'design': items}},
            'achievements.json': achievement_data,
        },
        'html5': {},
        'flash': {},
        'patch': {},
    }
    return analyzer


def _run_design_analyzer(
    items, achievement_data
) -> tuple[dict[int, FactorDesignORM], dict[int, FactorDesign]]:
    engine = create_engine('sqlite://')
    try:
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session:
            _make_analyzer(items, achievement_data).analyze(session)
            session.flush()
            orm_map = {
                record.id: record
                for record in session.exec(select(FactorDesignORM)).all()
            }
            api_map = {
                design_id: asyncio.run(to_api(record))
                for design_id, record in orm_map.items()
            }
            return orm_map, api_map
    finally:
        engine.dispose()


def test_maps_difficulties_tasks_and_resources(design_item, achievement_data):
    original = deepcopy(design_item)
    _, api_map = _run_design_analyzer([design_item], achievement_data)
    design = api_map[11]
    assert design.reward.id == 2400021
    assert design.reward.url.endswith('/factor/2400021')
    assert design.mintmark_reward is not None
    assert design.mintmark_reward.id == 42055
    # 成就类型来自 achievements.json，不能硬编码为当前配置中的类型 2。
    assert design.achievement is not None
    assert design.achievement.id == 5145004
    assert design.achievement.url.endswith('/achievement/5145004')
    assert [difficulty.level for difficulty in design.difficulties] == [
        FactorDesignLevel.easy,
        FactorDesignLevel.normal,
        FactorDesignLevel.hard,
    ]
    assert [difficulty.reward_count for difficulty in design.difficulties] == [
        12,
        18,
        36,
    ]
    for difficulty in design.difficulties:
        assert [task.boss_pet.id for task in difficulty.tasks] == [4189, 4078]
        assert [task.is_single_pet for task in difficulty.tasks] == [True, False]
        assert [task.desc for task in difficulty.tasks] == ['单精灵BOSS', '多精灵BOSS']
    assert design_item == original
    payload = json.loads(design.model_dump_json())
    assert payload['difficulties'][0]['level'] == 'easy'
    assert 'id' not in payload['difficulties'][0]
    assert 'id' not in payload['difficulties'][0]['tasks'][0]


def test_selects_local_rule_ids_and_uses_mould_id_for_bans(
    design_item, achievement_data
):
    orm_map, api_map = _run_design_analyzer([design_item], achievement_data)
    orm_normal, orm_hard = orm_map[11].difficulties[1], orm_map[11].difficulties[2]
    # 同一关卡下不同难度复用同一条 FactorDesignRuleORM 记录。
    assert orm_hard.rule_links[1].rule is orm_normal.rule_links[0].rule

    easy, normal, hard = api_map[11].difficulties
    assert easy.rules == easy.banned_pets == []
    assert [rule.id for rule in normal.rules] == [2, 3]
    assert normal.banned_pets == []
    assert [rule.id for rule in hard.rules] == [7, 2, 3]
    assert [pet.id for pet in hard.banned_pets] == [3022, 3460]
    assert hard.rules[0].args == [3022, 3460, 3022]
    assert hard.rules[0].user_info == []
    assert hard.rules[1].args == [6]
    assert hard.rules[1].user_info == [200699, 200700]
    assert hard.rules[1].fail_tips == '回合超限'
    assert hard.rules[1].tips == '六回合内获胜'
    assert hard.rules[1] == normal.rules[0]


@pytest.mark.parametrize('achievement', [None, {'branch_id': 0, 'rule_id': 0}])
def test_optional_sections_and_zero_references(
    design_item, achievement_data, achievement
):
    design_item['achievement'] = achievement
    design_item['reward']['mint_mark_id'] = 0
    design_item['rules'] = None
    design_item['normal_battle'] = None
    design_item['hard_battle']['rule_id'] = ''
    design_item['hard_battle']['task'] = []
    _, api_map = _run_design_analyzer([design_item], achievement_data)
    design = api_map[11]
    assert design.achievement is None
    assert design.mintmark_reward is None
    assert [difficulty.level for difficulty in design.difficulties] == [
        FactorDesignLevel.easy,
        FactorDesignLevel.hard,
    ]
    assert all(
        difficulty.rules == difficulty.banned_pets == []
        for difficulty in design.difficulties
    )
    assert design.difficulties[1].tasks == []


def test_rule_ids_are_local_to_each_design(design_item, achievement_data):
    other = deepcopy(design_item)
    other['id'] = 12
    other['reward']['item_id'] = 2400022
    other['rules']['rule'][0]['args'] = '8'
    _, api_map = _run_design_analyzer([design_item, other], achievement_data)
    assert api_map[11].difficulties[1].rules[0].args == [6]
    assert api_map[12].difficulties[1].rules[0].args == [8]


def test_unknown_rule_reports_design_and_difficulty(design_item, achievement_data):
    design_item['normal_battle']['rule_id'] = '99'
    with pytest.raises(ValueError, match=r'因子关卡 11（normal）引用了未知规则 99'):
        _run_design_analyzer([design_item], achievement_data)


def test_missing_reward_is_rejected(design_item, achievement_data):
    design_item['reward'] = None
    with pytest.raises(ValueError, match='Factor design 11 has no reward'):
        _run_design_analyzer([design_item], achievement_data)


def test_empty_design_list(achievement_data):
    orm_map, api_map = _run_design_analyzer([], achievement_data)
    assert orm_map == {}
    assert api_map == {}


def test_runs_with_achievement_in_snapshot_pipeline(
    tmp_path, monkeypatch, design_item, achievement_data
):
    unity_dir = tmp_path / 'unity'
    unity_dir.mkdir()
    (unity_dir / 'achievements.json').write_text(
        json.dumps(achievement_data), encoding='utf-8'
    )
    (unity_dir / 'new_super_design.json').write_text(
        json.dumps({'root': {'design': [design_item]}}),
        encoding='utf-8',
    )
    monkeypatch.setattr(
        DataImportConfig,
        'SOURCE_DIR_SETTINGS',
        DataSourceDirSettings(BASE_DIR=tmp_path),
    )

    class _FixtureReferenceAnalyzer(BaseAnalyzer):
        """补充因子关卡外键引用的最小占位记录，使外键检查完整通过。"""

        def analyze(self, session: Session) -> None:
            session.add(ElementTypeORM(id=1, name='普通', name_en='normal'))
            session.add(
                TypeCombinationORM(id=1, name='普通', name_en='normal', primary_id=1)
            )
            session.add(PetGenderORM(id=0, name='none', description='无'))
            session.add(PetVipBuffORM(id=0, name='none', description='无'))
            session.add(PetMountTypeORM(id=0, name='none', description='无'))
            for pet_id in (3022, 3460, 4078, 4189, 4246):
                session.add(
                    PetORM(
                        id=pet_id,
                        name=f'精灵{pet_id}',
                        type_id=1,
                        gender_id=0,
                        vipbuff_id=0,
                        mount_type_id=0,
                        evolution_chain_index=0,
                        yielding_exp=0,
                        catch_rate=0,
                        releaseable=True,
                        fusion_master=False,
                        fusion_sub=False,
                        has_resistance=False,
                        resource_id=pet_id,
                        base_stats_id=pet_id,
                        base_stats=BaseStatORM(
                            id=pet_id,
                            hp=100,
                            atk=100,
                            def_=100,
                            sp_atk=100,
                            sp_def=100,
                            spd=100,
                        ),
                        yielding_ev_id=pet_id,
                        yielding_ev=YieldingEvORM(
                            id=pet_id, hp=0, atk=0, def_=0, sp_atk=0, sp_def=0, spd=1
                        ),
                    )
                )
            session.add(ItemCategoryORM(id=24, name='因子', max=9999))
            session.add(ItemORM(id=2400021, name='测试因子', max=9999, category_id=24))
            session.add(
                FactorORM(
                    id=2400021,
                    name='测试因子',
                    pet_limit=True,
                    pet_consume=100,
                    pet_id=4246,
                )
            )
            session.add(MintmarkTypeORM(id=0, name='ability', description='能力'))
            session.add(
                MintmarkORM(
                    id=42055,
                    name='测试刻印',
                    desc='',
                    rarity=1,
                    type_id=0,
                )
            )

    db_url = f'sqlite:///{(tmp_path / "design.db").as_posix()}'
    metadata = ApiMetadataBase(
        api_url='https://api.example.com',
        api_version='v2',
        generator_name='solaris',
        generator_version='2.0.0',
        generate_time=datetime(2026, 11, 19, tzinfo=UTC),
    )

    # DesignAnalyzer 排在 AchievementAnalyzer 之前也能在单事务内通过外键校验。
    run_all_analyzer(
        [DesignAnalyzer, AchievementAnalyzer, _FixtureReferenceAnalyzer],
        db_url=db_url,
        metadata=metadata,
    )

    engine = create_engine(db_url)
    try:
        with Session(engine) as session:
            design = session.exec(
                select(FactorDesignORM)
                .where(FactorDesignORM.id == 11)
                .options(
                    selectinload(FactorDesignORM.difficulties).selectinload(
                        FactorDesignDifficultyORM.tasks
                    ),
                    selectinload(FactorDesignORM.difficulties)
                    .selectinload(FactorDesignDifficultyORM.rule_links)
                    .selectinload(FactorDesignDifficultyRuleLink.rule),
                    selectinload(FactorDesignORM.difficulties).selectinload(
                        FactorDesignDifficultyORM.banned_pet_links
                    ),
                )
            ).one()
            api_design = asyncio.run(to_api(design))
            assert api_design.achievement is not None
            assert api_design.achievement.id == 5145004
    finally:
        engine.dispose()
