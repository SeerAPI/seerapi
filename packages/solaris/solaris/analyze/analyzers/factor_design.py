from functools import cached_property
from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.factor_design import (
    FactorDesignDifficultyBannedPetLink,
    FactorDesignDifficultyORM,
    FactorDesignDifficultyRuleLink,
    FactorDesignLevel,
    FactorDesignORM,
    FactorDesignRuleORM,
    FactorDesignTaskORM,
)
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig
from solaris.utils import split_string_arg

from .achievement import build_achievement_id

if TYPE_CHECKING:
    from seer_config_parser.parsers.achievements import AchievementsConfig
    from seer_config_parser.parsers.new_super_design import (
        Achievement,
        DesignItem,
        NewSuperDesignConfig,
        TaskItem,
    )

PET_BAN_RULE_MOULD = 3


class DesignAnalyzer(BaseDataSourceAnalyzer):
    """关卡内共享规则定义，关联记录单独保存各难度的规则、禁用精灵和任务顺序。"""

    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(
            unity_paths=('new_super_design.json', 'achievements.json')
        )

    def analyze(self, session: Session) -> None:
        new_super_design_config: 'NewSuperDesignConfig' = self._get_data(
            'unity', 'new_super_design.json'
        )
        designs: list['DesignItem'] = new_super_design_config['root']['design']
        for item in designs:
            session.add(self._create_design(item))

    def _create_design(self, item: 'DesignItem') -> FactorDesignORM:
        reward = item['reward']
        if reward is None:
            raise ValueError(f'Factor design {item["id"]} has no reward')
        rules = self._create_rules(item)
        return FactorDesignORM(
            id=item['id'],
            reward_id=reward['item_id'],
            mintmark_reward_id=reward['mint_mark_id'] or None,
            achievement_id=self._resolve_achievement_id(item['achievement']),
            rule_definitions=list(rules.values()),
            difficulties=self._create_difficulties(item, rules),
        )

    @cached_property
    def achievement_branch_types(self) -> dict[int, int]:
        # 与成就分析器保持同一取舍：重复分支使用最后一次定义的所属分类。
        achievements_config: 'AchievementsConfig' = self._get_data(
            'unity', 'achievements.json'
        )
        return {
            branch['id']: category['id']
            for category in achievements_config['achievement_rules']['type']
            for group in category['branches']
            for branch in group['branch']
        }

    def _resolve_achievement_id(self, achievement: 'Achievement | None') -> int | None:
        if (
            not achievement
            or not achievement['branch_id']
            or not achievement['rule_id']
        ):
            return None
        branch_id = achievement['branch_id']
        return build_achievement_id(
            self.achievement_branch_types[branch_id], branch_id, achievement['rule_id']
        )

    @staticmethod
    def _create_rules(item: 'DesignItem') -> dict[int, FactorDesignRuleORM]:
        rule_items = item['rules']['rule'] if item['rules'] else []
        return {
            rule['id']: FactorDesignRuleORM(
                design_id=item['id'],
                rule_id=rule['id'],
                tips=rule['check_tips'],
                fail_tips=rule['fail_tips'],
                args=split_string_arg(rule['args'], handle_float=False),
                user_info=split_string_arg(rule['user_info'], handle_float=False),
            )
            for rule in rule_items
        }

    def _create_difficulties(
        self, item: 'DesignItem', rules: dict[int, FactorDesignRuleORM]
    ) -> list[FactorDesignDifficultyORM]:
        rule_items = item['rules']['rule'] if item['rules'] else []
        banned_rule_ids = {
            rule['id'] for rule in rule_items if rule['mould_id'] == PET_BAN_RULE_MOULD
        }
        difficulties = []
        for level, battle in (
            (FactorDesignLevel.easy, item['easy_battle']),
            (FactorDesignLevel.normal, item['normal_battle']),
            (FactorDesignLevel.hard, item['hard_battle']),
        ):
            if battle is None:
                continue
            selected_rules = self._select_rules(
                battle.get('rule_id', ''), rules, item['id'], level
            )
            difficulties.append(
                FactorDesignDifficultyORM(
                    design_id=item['id'],
                    level=level,
                    position=len(difficulties),
                    reward_count=battle['out'],
                    tasks=self._create_tasks(battle['task']),
                    # 各难度共享同一规则对象，顺序只保存在链接上，避免复制规则定义。
                    rule_links=[
                        FactorDesignDifficultyRuleLink(position=position, rule=rule)
                        for position, rule in enumerate(selected_rules)
                    ],
                    banned_pet_links=self._create_banned_pet_links(
                        selected_rules, banned_rule_ids
                    ),
                )
            )
        return difficulties

    @staticmethod
    def _select_rules(
        rule_ids: str,
        rules: dict[int, FactorDesignRuleORM],
        design_id: int,
        level: FactorDesignLevel,
    ) -> list[FactorDesignRuleORM]:
        selected = []
        for rule_id in split_string_arg(rule_ids, handle_float=False):
            if rule_id not in rules:
                raise ValueError(
                    f'因子关卡 {design_id}（{level.value}）引用了未知规则 {rule_id}'
                )
            selected.append(rules[rule_id])
        return selected

    @staticmethod
    def _create_tasks(tasks: list['TaskItem']) -> list[FactorDesignTaskORM]:
        return [
            # difficulty_id 由父关系在写入时填充，任务位置沿用配置顺序。
            FactorDesignTaskORM(  # pyright: ignore[reportCallIssue]
                position=position,
                desc=task['desc'],
                is_single_pet=task['battle_type'] == 1,
                boss_pet_id=task['battle_boss'],
            )
            for position, task in enumerate(tasks)
        ]

    @staticmethod
    def _create_banned_pet_links(
        rules: list[FactorDesignRuleORM], banned_rule_ids: set[int]
    ) -> list[FactorDesignDifficultyBannedPetLink]:
        # 同一精灵可能被多个规则重复禁用，去重时保留首次出现的位置。
        pet_ids = dict.fromkeys(
            pet_id
            for rule in rules
            if rule.rule_id in banned_rule_ids
            for pet_id in rule.args
        )
        return [
            FactorDesignDifficultyBannedPetLink(position=position, pet_id=pet_id)
            for position, pet_id in enumerate(pet_ids)
        ]
