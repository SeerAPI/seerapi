import re
from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.achievement import (
    AchievementBranchORM,
    AchievementORM,
    AchievementTypeORM,
    TitleAttrBonusORM,
    TitlePartORM,
)
from seerapi_models.common import SixAttributes
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig

if TYPE_CHECKING:
    from seer_config_parser.parsers.achievements import (
        AchievementBranchItem,
        AchievementRuleItem,
        AchievementsConfig,
        AchievementTypeItem,
    )

ATTRIBUTE_FIELDS = {
    '攻击': 'atk',
    '防御': 'def',
    '特攻': 'sp_atk',
    '特防': 'sp_def',
    '速度': 'spd',
    '体力': 'hp',
}
# 客户端复用了称号 79；为战斗圣光斗士保留独立身份，避免覆盖另一称号。
TITLE_ID_OVERRIDES = {(79, '战斗圣光斗士'): 10079}


def parse_title_attributes(description: str) -> SixAttributes | None:
    if not description:
        return None
    if match := re.search(r'全属性[+＋](\d+)', description):
        values = dict.fromkeys(ATTRIBUTE_FIELDS.values(), int(match.group(1)))
        return SixAttributes(**values, percent=False)

    values = dict.fromkeys(ATTRIBUTE_FIELDS.values(), 0)
    percent = False
    for label, field in ATTRIBUTE_FIELDS.items():
        if match := re.search(rf'{label}[+＋](\d+)', description):
            values[field] = int(match.group(1))
            percent = percent or bool(re.search(rf'{label}[+＋]\d+%', description))
    if not any(values.values()):
        return None
    return SixAttributes(**values, percent=percent)


def build_achievement_id(type_id: int, branch_id: int, rule_id: int) -> int:
    """客户端的规则 ID 仅在分支内唯一，组合分类、分支和规则得到资源 ID。"""
    return (type_id + 1) * 1000000 + branch_id * 1000 + rule_id


class AchievementAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(unity_paths=('achievements.json',))

    def analyze(self, session: Session) -> None:
        achievements_config: 'AchievementsConfig' = self._get_data(
            'unity', 'achievements.json'
        )
        categories: list['AchievementTypeItem'] = achievements_config[
            'achievement_rules'
        ]['type']
        # 同一分支可能出现在多个分类中（例如 112），仅保留最后出现的定义。
        # 必须在累计积分前去重，避免旧分类继续计入已迁移的分支积分。
        branches = {
            branch['id']: branch
            for category in categories
            for group in category['branches']
            for branch in group['branch']
        }
        for category in categories:
            self._add_category(session, category, branches)

    def _add_category(
        self,
        session: Session,
        category: 'AchievementTypeItem',
        branches: dict[int, 'AchievementBranchItem'],
    ) -> None:
        category_record = AchievementTypeORM(
            id=category['id'], name=category['desc'], point_total=0
        )
        for group in category['branches']:
            for branch in group['branch']:
                if branches[branch['id']] is branch:
                    self._add_branch(session, branch, category_record)
        session.add(category_record)

    def _add_branch(
        self,
        session: Session,
        branch: 'AchievementBranchItem',
        category: AchievementTypeORM,
    ) -> None:
        branch_record = AchievementBranchORM(
            id=branch['id'],
            type_id=category.id,
            name=branch['desc'],
            point_total=0,
            is_series=branch['is_show_pro'] == 1,
            type=category,
        )
        previous = None
        for rule in branch['rule']:
            achievement = self._create_achievement(rule, branch_record)
            # 系列成就按配置顺序连接；独立成就即使同属分支也不形成升级链。
            if branch_record.is_series and previous is not None:
                previous.next_level_achievement_id = achievement.id
            previous = achievement
            achievement.title_part = self._create_title(rule, achievement)
            branch_record.point_total += achievement.point
            session.add(achievement)
        category.point_total += branch_record.point_total
        session.add(branch_record)

    @staticmethod
    def _create_achievement(
        rule: 'AchievementRuleItem', branch: AchievementBranchORM
    ) -> AchievementORM:
        name = rule['ach_name']
        if not name and rule['hide'] != 1:
            name = branch.name
        return AchievementORM(
            id=build_achievement_id(branch.type_id, branch.id, rule['id']),
            name=name,
            proicon=rule['proicon'],
            point=rule['achievement_point'],
            desc=rule['desc'],
            is_hide=rule['hide'] == 1,
            is_ability_bonus=rule['ability_title'] == 1,
            ability_desc=rule['abtext'] or None,
            type_id=branch.type_id,
            branch_id=branch.id,
            type=branch.type,
            branch=branch,
        )

    @staticmethod
    def _create_title(
        rule: 'AchievementRuleItem', achievement: AchievementORM
    ) -> TitlePartORM | None:
        title_id = rule['spe_name_bonus']
        if not title_id:
            return None
        title_id = TITLE_ID_OVERRIDES.get((title_id, achievement.name), title_id)
        attributes = parse_title_attributes(rule['abtext'])
        return TitlePartORM(
            id=title_id,
            achievement_id=achievement.id,
            name=rule['title'].replace('|', ''),
            original_name=rule['title'],
            ability_desc=rule['abtext'] or None,
            attr_bonus=TitleAttrBonusORM(**attributes.model_dump(exclude={'total'}))
            if attributes
            else None,
        )
