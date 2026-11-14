"""因子关卡分析器的规则选择、资源引用及分析流水线接入。"""

from copy import deepcopy
import json

import pytest

from seerapi_models import FactorDesign, FactorDesignLevel
from solaris.analyze import run_all_analyzer
from solaris.analyze.analyzers.achievement import AchievementAnalyzer
from solaris.analyze.analyzers.factor_design import DesignAnalyzer
from solaris.analyze.base import DataImportConfig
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


def make_analyzer(items, achievement_data):
    achievement_analyzer = AchievementAnalyzer.__new__(AchievementAnalyzer)
    achievement_analyzer.data = {'unity': {'achievements.json': achievement_data}}
    analyzer = DesignAnalyzer.__new__(DesignAnalyzer)
    analyzer.data = {'unity': {'new_super_design.json': {'root': {'design': items}}}}
    analyzer._input_results = {
        AchievementAnalyzer: list(achievement_analyzer.analyze()),
    }
    return analyzer


def test_maps_difficulties_tasks_and_resources(design_item, achievement_data):
    original = deepcopy(design_item)
    (result,) = make_analyzer([design_item], achievement_data).analyze()
    assert result.model is FactorDesign
    design = result.data[11]
    assert design.reward.id == 2400021
    assert design.reward.url.endswith('/factor/2400021')
    assert design.mintmark_reward.id == 42055
    # 成就类型来自 AchievementAnalyzer，不能硬编码为当前配置中的类型2。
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
        assert difficulty.id is None
        assert [task.id for task in difficulty.tasks] == [None, None]
        assert [task.boss_pet.id for task in difficulty.tasks] == [4189, 4078]
        assert [task.is_single_pet for task in difficulty.tasks] == [True, False]
        assert [task.desc for task in difficulty.tasks] == ['单精灵BOSS', '多精灵BOSS']
    assert design_item == original
    payload = json.loads(design.model_dump_json())
    assert payload['difficulties'][0]['level'] == 'easy'
    assert 'id' not in payload['difficulties'][0]['tasks'][0]


@pytest.mark.parametrize(
    'state_values',
    [
        {'time_value': 200723, 'progress_value': 200722, 'fail_times': 200720},
        {'time_value': 0, 'progress_value': 0, 'fail_times': 0},
        None,
    ],
)
def test_maps_player_state_query_ids(design_item, achievement_data, state_values):
    design_item['configure'] = (
        {
            'exchange_id': [],
            'exchange_product_id': [],
            'exchange_mintmark': 0,
            'needmon': 0,
            'times': 3,
            **state_values,
        }
        if state_values is not None
        else None
    )
    (result,) = make_analyzer([design_item], achievement_data).analyze()
    payload = result.data[11].model_dump(mode='json')
    expected = state_values or dict.fromkeys(
        ('time_value', 'progress_value', 'fail_times')
    )
    assert {name: payload[name] for name in expected} == expected


def test_selects_local_rule_ids_and_uses_mould_id_for_bans(
    design_item, achievement_data
):
    (result,) = make_analyzer([design_item], achievement_data).analyze()
    easy, normal, hard = result.data[11].difficulties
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
    assert hard.rules[1] is normal.rules[0]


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
    (result,) = make_analyzer([design_item], achievement_data).analyze()
    design = result.data[11]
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
    (result,) = make_analyzer([design_item, other], achievement_data).analyze()
    assert result.data[11].difficulties[1].rules[0].args == [6]
    assert result.data[12].difficulties[1].rules[0].args == [8]
    assert all(
        task.id is None
        for design in result.data.values()
        for difficulty in design.difficulties
        for task in difficulty.tasks
    )


def test_unknown_rule_reports_design_and_difficulty(design_item, achievement_data):
    design_item['normal_battle']['rule_id'] = '99'
    with pytest.raises(
        ValueError, match=r'Factor design 11 \(normal\) references unknown rule 99'
    ):
        make_analyzer([design_item], achievement_data).analyze()


def test_missing_reward_is_rejected(design_item, achievement_data):
    design_item['reward'] = None
    with pytest.raises(ValueError, match='Factor design 11 has no reward'):
        make_analyzer([design_item], achievement_data).analyze()


def test_empty_design_list(achievement_data):
    (result,) = make_analyzer([], achievement_data).analyze()
    assert result.data == {}


def test_runs_with_achievement_dependency(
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
    results = run_all_analyzer([DesignAnalyzer, AchievementAnalyzer])
    design_result = next(result for result in results if result.model is FactorDesign)
    assert design_result.data[11].achievement.id == 5145004
