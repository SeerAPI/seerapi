from functools import cached_property
import logging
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
from solaris.analyze.bulk_sqlite import build_record
from solaris.utils import split_string_arg

from .achievement import build_achievement_id, resolve_canonical_branches

if TYPE_CHECKING:
    from seer_config_parser.parsers.achievements import AchievementsConfig
    from seer_config_parser.parsers.new_super_design import (
        Achievement,
        DesignItem,
        NewSuperDesignConfig,
        RuleItem,
        TaskItem,
    )

PET_BAN_RULE_MOULD = 3

logger = logging.getLogger(__name__)


def _rule_priority_key(rule: 'RuleItem') -> tuple[int, str, str, str, str, str]:
    """同一关卡存在重复规则 ID 时提供确定性排序键，避免受源数组顺序影响。"""
    return (
        rule['mould_id'],
        rule['args'],
        rule['check_tips'],
        rule['fail_tips'],
        rule['repeat_tips'],
        rule['user_info'],
    )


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
            session.add(self._create_design(session, item))

    def _create_design(self, session: Session, item: 'DesignItem') -> FactorDesignORM:
        reward = item['reward']
        if reward is None:
            raise ValueError(f'Factor design {item["id"]} has no reward')
        rules, banned_rule_ids = self._create_rules(session, item)
        return build_record(
            session,
            FactorDesignORM,
            id=item['id'],
            reward_id=reward['item_id'],
            mintmark_reward_id=reward['mint_mark_id'] or None,
            achievement_id=self._resolve_achievement_id(item['achievement']),
            rule_definitions=list(rules.values()),
            difficulties=self._create_difficulties(
                session, item, rules, banned_rule_ids
            ),
        )

    @cached_property
    def achievement_branch_types(self) -> dict[int, int]:
        # 与成就分析器共用分支去重策略，避免重复分支的归属分类出现分歧。
        achievements_config: 'AchievementsConfig' = self._get_data(
            'unity', 'achievements.json'
        )
        canonical_branches = resolve_canonical_branches(
            achievements_config['achievement_rules']['type']
        )
        return {
            branch_id: category_id
            for branch_id, (category_id, _) in canonical_branches.items()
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
    def _create_rules(
        session: Session,
        item: 'DesignItem',
    ) -> tuple[dict[int, FactorDesignRuleORM], set[int]]:
        rule_items = item['rules']['rule'] if item['rules'] else []
        deduplicated: dict[int, 'RuleItem'] = {}
        for rule in sorted(
            rule_items, key=lambda entry: (entry['id'], _rule_priority_key(entry))
        ):
            rule_id = rule['id']
            existing = deduplicated.get(rule_id)
            if existing is not None and existing != rule:
                logger.warning(
                    '因子关卡 %s 存在内容冲突的重复规则 ID %s，按确定性优先级采用后者',
                    item['id'],
                    rule_id,
                )
            deduplicated[rule_id] = rule

        rules = {
            rule_id: build_record(
                session,
                FactorDesignRuleORM,
                design_id=item['id'],
                rule_id=rule_id,
                tips=rule['check_tips'],
                fail_tips=rule['fail_tips'],
                args=split_string_arg(rule['args'], handle_float=False),
                user_infos=split_string_arg(rule['user_info'], handle_float=False),
            )
            for rule_id, rule in deduplicated.items()
        }
        banned_rule_ids = {
            rule_id
            for rule_id, rule in deduplicated.items()
            if rule['mould_id'] == PET_BAN_RULE_MOULD
        }
        return rules, banned_rule_ids

    def _create_difficulties(
        self,
        session: Session,
        item: 'DesignItem',
        rules: dict[int, FactorDesignRuleORM],
        banned_rule_ids: set[int],
    ) -> list[FactorDesignDifficultyORM]:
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
                build_record(
                    session,
                    FactorDesignDifficultyORM,
                    design_id=item['id'],
                    level=level,
                    position=len(difficulties),
                    reward_count=battle['out'],
                    tasks=self._create_tasks(session, battle['task']),
                    # 各难度共享同一规则对象，顺序只保存在链接上，避免复制规则定义。
                    rule_links=[
                        build_record(
                            session,
                            FactorDesignDifficultyRuleLink,
                            position=position,
                            rule=rule,
                        )
                        for position, rule in enumerate(selected_rules)
                    ],
                    banned_pet_links=self._create_banned_pet_links(
                        session, selected_rules, banned_rule_ids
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
    def _create_tasks(
        session: Session, tasks: list['TaskItem']
    ) -> list[FactorDesignTaskORM]:
        return [
            # difficulty_id 由父关系在写入时填充，任务位置沿用配置顺序。
            build_record(
                session,
                FactorDesignTaskORM,
                position=position,
                desc=task['desc'],
                is_single_pet=task['battle_type'] == 1,
                boss_pet_id=task['battle_boss'],
            )
            for position, task in enumerate(tasks)
        ]

    @staticmethod
    def _create_banned_pet_links(
        session: Session,
        rules: list[FactorDesignRuleORM],
        banned_rule_ids: set[int],
    ) -> list[FactorDesignDifficultyBannedPetLink]:
        # 同一精灵可能被多个规则重复禁用，去重时保留首次出现的位置。
        pet_ids = dict.fromkeys(
            pet_id
            for rule in rules
            if rule.rule_id in banned_rule_ids
            for pet_id in rule.args
        )
        return [
            build_record(
                session,
                FactorDesignDifficultyBannedPetLink,
                position=position,
                pet_id=pet_id,
            )
            for position, pet_id in enumerate(pet_ids)
        ]
