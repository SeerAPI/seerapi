import re
from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.somua import (
    SomuaAbilityKind,
    SomuaAbilityORM,
    SomuaAbilityPoolLink,
    SomuaAbilityTagLink,
    SomuaAbilityTagORM,
    SomuaAchievementORM,
    SomuaAchievementTypeORM,
    SomuaActionORM,
    SomuaActionSomuaLink,
    SomuaActionTrigger,
    SomuaAttributeTierORM,
    SomuaCombatStyleORM,
    SomuaGeneORM,
    SomuaMainAttribute,
    SomuaNatureORM,
    SomuaNaturePoolLink,
    SomuaORM,
    SomuaPartSlot,
    SomuaRankingORM,
    SomuaSoulmarkORM,
    SomuaSpAbilityPoolLink,
    SomuaStackRule,
    SomuaStatusEffectORM,
)
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig
from solaris.analyze.bulk_sqlite import build_record

if TYPE_CHECKING:
    from seer_config_parser.parsers.dango_action import DangoActionConfig
    from seer_config_parser.parsers.somua_achievement import (
        SomuaAchievementConfig,
    )
    from seer_config_parser.parsers.somua_basic_attribute import (
        SomuaBasicAttributeConfig,
        SomuaBasicAttributeInfo,
    )
    from seer_config_parser.parsers.somua_entry import SomuaEntryConfig
    from seer_config_parser.parsers.somua_filter import SomuaFilterConfig
    from seer_config_parser.parsers.somua_gene import SomuaGeneConfig
    from seer_config_parser.parsers.somua_model import (
        SomuaModelConfig,
        SomuaModelInfo,
    )
    from seer_config_parser.parsers.somua_ranking import SomuaRankingConfig
    from seer_config_parser.parsers.somua_status_effect import (
        SomuaStatusEffectConfig,
    )

# 客户端配置中仅供代码占位的默认条目（某种攻击/性格/效果/移动）
PLACEHOLDER_ENTRY_IDS = frozenset({10000, 20000, 30000, 40000})

# 源配置 pet_id 与精灵表主键的特殊映射：
# - 圣光灵神sp 源配置 pet_id=93311，实际对应精灵表 13311
# - 巨婴苏摩 源配置 pet_id=999999，游戏内无对应原型精灵
SOMUA_PET_ID_OVERRIDES: dict[int, int] = {93311: 13311}
SOMUA_NO_PET_RESOURCE_IDS = frozenset({0, 999999})

_MAIN_ATTR_CODE_MAP: dict[str, SomuaMainAttribute] = {
    'ATK': SomuaMainAttribute.atk,
    'DEF': SomuaMainAttribute.def_,
    'HLP': SomuaMainAttribute.hp,
    'CRT': SomuaMainAttribute.crt,
    'SPD': SomuaMainAttribute.spd,
}
_MAIN_ATTR_NAME_MAP: dict[str, SomuaMainAttribute] = {
    '攻击': SomuaMainAttribute.atk,
    '防御': SomuaMainAttribute.def_,
    '生命': SomuaMainAttribute.hp,
    '暴击': SomuaMainAttribute.crt,
    '速度': SomuaMainAttribute.spd,
}
_SPRITE_ATTR_RE = re.compile(r'<sprite\s+name=([A-Z]+)>')

_PART_FLAG_COLUMNS: tuple[tuple[str, SomuaPartSlot], ...] = (
    ('is_body', SomuaPartSlot.body),
    ('is_expression', SomuaPartSlot.expression),
    ('is_hand', SomuaPartSlot.hand),
    ('is_ear', SomuaPartSlot.ear),
    ('is_tail', SomuaPartSlot.tail),
    ('is_head', SomuaPartSlot.head),
    ('is_topwear', SomuaPartSlot.topwear),
    ('is_back', SomuaPartSlot.back),
    ('is_surrounding', SomuaPartSlot.surrounding),
)

_STACK_RULE_MAP: dict[str, SomuaStackRule] = {
    'refresh': SomuaStackRule.refresh,
    'stack': SomuaStackRule.stack,
    'reject': SomuaStackRule.reject,
    'extend': SomuaStackRule.extend,
    'replaceStronger': SomuaStackRule.replace_stronger,
}

_ACTION_TRIGGER_MAP: dict[int, SomuaActionTrigger] = {
    1: SomuaActionTrigger.interval,
    2: SomuaActionTrigger.meet,
    3: SomuaActionTrigger.click,
}

SOMUA_ACHIEVEMENT_TYPES: tuple[tuple[int, str], ...] = (
    (1, '基因血统'),
    (2, '世代传承'),
    (3, '累计胜场'),
    (4, '累计败场'),
    (5, '无伤胜场'),
    (6, '好感度'),
    (7, '累计结合'),
)


def _parse_int_list(raw: str, sep: str) -> list[int]:
    if not raw or not raw.strip():
        return []
    result: list[int] = []
    for token in raw.split(sep):
        token = token.strip()
        if not token:
            continue
        result.append(int(token))
    return result


def _trim_trailing_zeros(values: list[int]) -> list[int]:
    end = len(values)
    while end > 0 and values[end - 1] == 0:
        end -= 1
    return values[:end]


def _parse_main_attribute(raw: str) -> SomuaMainAttribute:
    match = _SPRITE_ATTR_RE.search(raw)
    if match and (attr := _MAIN_ATTR_CODE_MAP.get(match.group(1))) is not None:
        return attr
    for label, attr in _MAIN_ATTR_NAME_MAP.items():
        if label in raw:
            return attr
    raise ValueError(f'无法识别苏摩主属性：{raw!r}')


def _resolve_pet_id(resource_id: int) -> int | None:
    if resource_id in SOMUA_NO_PET_RESOURCE_IDS:
        return None
    return SOMUA_PET_ID_OVERRIDES.get(resource_id, resource_id)


def _extract_available_parts(row: 'SomuaModelInfo') -> list[SomuaPartSlot]:
    return [slot for col, slot in _PART_FLAG_COLUMNS if row[col] != 0]  # type: ignore[literal-required]


class SomuaAnalyzer(BaseDataSourceAnalyzer):
    """解析苏摩系统核心配置（图鉴品种、魂印、性格、特质、属性档位、战斗状态、基因、段位、徽章成就与互动动作）。"""

    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(
            unity_paths=(
                'SomuaModelConfig.json',
                'SomuaEntryConfig.json',
                'SomuaBasicAttritube.json',
                'SomuaFilterConfig.json',
                'SomuaStatusEffectConfig.json',
                'SomuaGeneConfig.json',
                'SomuaRankingConfig.json',
                'SomuaAchievementConfig.json',
                'dangoAction.json',
            )
        )

    def analyze(self, session: Session) -> None:
        tiers = self._add_attribute_tiers(session)
        (
            primary_boosts,
            secondary_boosts,
            combat_style_by_soulmark,
            ability_tags,
        ) = self._add_filter_dictionaries(session)
        soulmark_to_somua, sp_soulmark_ids = self._add_somuas(session)
        self._add_entries(
            session,
            tiers=tiers,
            primary_boosts=primary_boosts,
            secondary_boosts=secondary_boosts,
            combat_style_by_soulmark=combat_style_by_soulmark,
            ability_tags=ability_tags,
            soulmark_to_somua=soulmark_to_somua,
            sp_soulmark_ids=sp_soulmark_ids,
        )
        self._add_status_effects(session)
        self._add_genes(session)
        self._add_rankings(session)
        self._add_achievements(session)
        self._add_actions(session)

    def _add_attribute_tiers(
        self, session: Session
    ) -> dict[int, 'SomuaBasicAttributeInfo']:
        config: 'SomuaBasicAttributeConfig' = self._get_data(
            'unity', 'SomuaBasicAttritube.json'
        )
        tiers: dict[int, 'SomuaBasicAttributeInfo'] = {}
        for row in config['data']:
            tiers[row['id']] = row
            session.add(
                build_record(
                    session,
                    SomuaAttributeTierORM,
                    id=row['id'],
                    attack_value=row['attack_value'],
                    health_value=row['health_value'],
                    speed_value=row['speed_value'],
                    attack_ratio=row['attack_ratio'],
                    defense_ratio=row['defense_ratio'],
                    body_ratio=row['body_ratio'],
                    knock_ratio=row['knock_ratio'],
                    critical_chance=row['critical_chance'],
                    critical_damage_ratio=row['critical_damage_ratio'],
                )
            )
        return tiers

    def _add_filter_dictionaries(
        self, session: Session
    ) -> tuple[
        dict[int, SomuaMainAttribute],
        dict[int, SomuaMainAttribute],
        dict[int, int],
        dict[int, list[int]],
    ]:
        config: 'SomuaFilterConfig' = self._get_data('unity', 'SomuaFilterConfig.json')
        primary_boosts: dict[int, SomuaMainAttribute] = {}
        secondary_boosts: dict[int, SomuaMainAttribute] = {}
        combat_style_by_soulmark: dict[int, int] = {}
        ability_tags: dict[int, list[int]] = {}

        for row in config['data']:
            category = row['category']
            entry_ids = _parse_int_list(row['entrys'], ';')
            if category == 1:
                attr = _parse_main_attribute(row['name'])
                for entry_id in entry_ids:
                    primary_boosts[entry_id] = attr
            elif category == 2:
                attr = _parse_main_attribute(row['name'])
                for entry_id in entry_ids:
                    secondary_boosts[entry_id] = attr
            elif category == 3:
                session.add(
                    build_record(
                        session,
                        SomuaCombatStyleORM,
                        id=row['id'],
                        name=row['name'],
                    )
                )
                for entry_id in entry_ids:
                    combat_style_by_soulmark[entry_id] = row['id']
            elif category == 4:
                session.add(
                    build_record(
                        session,
                        SomuaAbilityTagORM,
                        id=row['id'],
                        name=row['name'],
                    )
                )
                for entry_id in entry_ids:
                    ability_tags.setdefault(entry_id, []).append(row['id'])

        for tag_ids in ability_tags.values():
            tag_ids.sort()

        return (
            primary_boosts,
            secondary_boosts,
            combat_style_by_soulmark,
            ability_tags,
        )

    def _add_somuas(self, session: Session) -> tuple[dict[int, int], set[int]]:
        config: 'SomuaModelConfig' = self._get_data('unity', 'SomuaModelConfig.json')
        soulmark_to_somua: dict[int, int] = {}
        sp_soulmark_ids: set[int] = set()

        for row in config['data']:
            somua_id = row['id']
            resource_id = row['pet_id']
            soulmark_id = row['attack_mode']
            sp_soulmark_id = row['attack_mode_sp']
            soulmark_to_somua[soulmark_id] = somua_id
            soulmark_to_somua[sp_soulmark_id] = somua_id
            sp_soulmark_ids.add(sp_soulmark_id)

            season_raw = row['season'].strip()
            season = int(season_raw) if season_raw else None

            nature_ids = list(dict.fromkeys(_parse_int_list(row['nature_pool'], ',')))
            ability_ids = list(dict.fromkeys(_parse_int_list(row['addon_pool'], ',')))
            sp_ability_ids = list(
                dict.fromkeys(_parse_int_list(row['addon_pool_sp'], ','))
            )

            session.add(
                build_record(
                    session,
                    SomuaORM,
                    id=somua_id,
                    name=row['name'],
                    desc=row['describe'],
                    resource_id=resource_id,
                    pet_id=_resolve_pet_id(resource_id),
                    season=season,
                    main_attribute=_parse_main_attribute(row['main_att']),
                    available_parts=_extract_available_parts(row),
                    nature_links=[
                        build_record(
                            session,
                            SomuaNaturePoolLink,
                            somua_id=somua_id,
                            nature_id=nature_id,
                            position=pos,
                        )
                        for pos, nature_id in enumerate(nature_ids)
                    ],
                    ability_links=[
                        build_record(
                            session,
                            SomuaAbilityPoolLink,
                            somua_id=somua_id,
                            ability_id=ability_id,
                            position=pos,
                        )
                        for pos, ability_id in enumerate(ability_ids)
                    ],
                    sp_ability_links=[
                        build_record(
                            session,
                            SomuaSpAbilityPoolLink,
                            somua_id=somua_id,
                            ability_id=ability_id,
                            position=pos,
                        )
                        for pos, ability_id in enumerate(sp_ability_ids)
                    ],
                )
            )

        return soulmark_to_somua, sp_soulmark_ids

    def _add_entries(
        self,
        session: Session,
        *,
        tiers: dict[int, 'SomuaBasicAttributeInfo'],
        primary_boosts: dict[int, SomuaMainAttribute],
        secondary_boosts: dict[int, SomuaMainAttribute],
        combat_style_by_soulmark: dict[int, int],
        ability_tags: dict[int, list[int]],
        soulmark_to_somua: dict[int, int],
        sp_soulmark_ids: set[int],
    ) -> None:
        config: 'SomuaEntryConfig' = self._get_data('unity', 'SomuaEntryConfig.json')
        for row in config['data']:
            entry_id = row['id']
            if entry_id in PLACEHOLDER_ENTRY_IDS:
                continue

            entry_type = row['type']
            raw_values = [
                row['value1'],
                row['value2'],
                row['value3'],
                row['value4'],
                row['value5'],
                row['value6'],
            ]

            if entry_type == 1:
                if entry_id not in soulmark_to_somua:
                    raise ValueError(f'苏摩魂印 {entry_id} 未关联到任何苏摩模型')
                session.add(
                    build_record(
                        session,
                        SomuaSoulmarkORM,
                        id=entry_id,
                        name=row['name'],
                        desc=row['desc'],
                        is_sp=entry_id in sp_soulmark_ids,
                        params=_trim_trailing_zeros(raw_values),
                        combat_style_id=combat_style_by_soulmark.get(entry_id),
                        somua_id=soulmark_to_somua[entry_id],
                    )
                )
            elif entry_type == 4:
                atk_lv, def_lv, hp_lv, crt_lv, spd_lv = raw_values[:5]
                atk_tier = tiers[atk_lv]
                def_tier = tiers[def_lv]
                hp_tier = tiers[hp_lv]
                crt_tier = tiers[crt_lv]
                spd_tier = tiers[spd_lv]
                session.add(
                    build_record(
                        session,
                        SomuaNatureORM,
                        id=entry_id,
                        name=row['name'],
                        desc=row['desc'],
                        primary_boost=primary_boosts[entry_id],
                        secondary_boost=secondary_boosts[entry_id],
                        attack_level=atk_lv,
                        defense_level=def_lv,
                        health_level=hp_lv,
                        critical_level=crt_lv,
                        speed_level=spd_lv,
                        attack=atk_tier['attack_value'],
                        health=hp_tier['health_value'],
                        defense_ratio=def_tier['defense_ratio'],
                        critical_chance=crt_tier['critical_chance'],
                        speed=spd_tier['speed_value'],
                        knock_ratio=hp_tier['knock_ratio'],
                        critical_damage_ratio=crt_tier['critical_damage_ratio'],
                        attack_ratio=spd_tier['attack_ratio'],
                    )
                )
            elif entry_type in (2, 3):
                kind = (
                    SomuaAbilityKind.movement
                    if entry_type == 2
                    else SomuaAbilityKind.effect
                )
                tag_ids = list(dict.fromkeys(ability_tags.get(entry_id, ())))
                session.add(
                    build_record(
                        session,
                        SomuaAbilityORM,
                        id=entry_id,
                        name=row['name'],
                        desc=row['desc'],
                        kind=kind,
                        rarity=row['rarity'],
                        params=_trim_trailing_zeros(raw_values),
                        tag_links=[
                            build_record(
                                session,
                                SomuaAbilityTagLink,
                                ability_id=entry_id,
                                tag_id=tag_id,
                            )
                            for tag_id in tag_ids
                        ],
                    )
                )
            else:
                raise ValueError(
                    f'未知的 SomuaEntryConfig 类型：id={entry_id}, type={entry_type}'
                )

    def _add_status_effects(self, session: Session) -> None:
        config: 'SomuaStatusEffectConfig' = self._get_data(
            'unity', 'SomuaStatusEffectConfig.json'
        )
        for row in config['data']:
            status_type = row['type']
            if status_type not in (1, 2):
                raise ValueError(
                    f'未知的苏摩战斗状态类型：id={row["id"]}, type={status_type}'
                )
            stack_rule = _STACK_RULE_MAP.get(row['stack_rule'])
            if stack_rule is None:
                raise ValueError(
                    f'未知的苏摩战斗状态叠加规则：id={row["id"]}, stack_rule={row["stack_rule"]!r}'
                )
            session.add(
                build_record(
                    session,
                    SomuaStatusEffectORM,
                    id=row['id'],
                    name=row['status_name'],
                    desc=row['status_desc'],
                    is_buff=status_type == 1,
                    max_stack=row['max_stack'],
                    stack_rule=stack_rule,
                )
            )

    def _add_genes(self, session: Session) -> None:
        config: 'SomuaGeneConfig' = self._get_data('unity', 'SomuaGeneConfig.json')
        for row in config['data']:
            session.add(
                build_record(
                    session,
                    SomuaGeneORM,
                    id=row['id'],
                    name=row['gene'],
                    rarity=row['rarity'],
                    sort=row['sort'],
                    food_item_id=row['foodid'] or None,
                )
            )

    def _add_rankings(self, session: Session) -> None:
        config: 'SomuaRankingConfig' = self._get_data(
            'unity', 'SomuaRankingConfig.json'
        )
        for row in config['data']:
            level_raw = row['level'].strip()
            min_score_raw = row['minscore'].strip()
            session.add(
                build_record(
                    session,
                    SomuaRankingORM,
                    id=row['id'],
                    name=row['name'],
                    phase=row['phase'],
                    level=int(level_raw) if level_raw else None,
                    min_score=int(min_score_raw) if min_score_raw else 0,
                    is_falling=bool(row['is_falling']),
                )
            )

    def _add_achievements(self, session: Session) -> None:
        for type_id, name in SOMUA_ACHIEVEMENT_TYPES:
            session.add(
                build_record(
                    session,
                    SomuaAchievementTypeORM,
                    id=type_id,
                    name=name,
                )
            )

        config: 'SomuaAchievementConfig' = self._get_data(
            'unity', 'SomuaAchievementConfig.json'
        )
        for row in config['data']:
            session.add(
                build_record(
                    session,
                    SomuaAchievementORM,
                    id=row['id'],
                    name=row['name'],
                    desc=row['desc'],
                    condition=row['condition'],
                    type_id=row['type'],
                )
            )

    def _add_actions(self, session: Session) -> None:
        config: 'DangoActionConfig' = self._get_data('unity', 'dangoAction.json')
        for row in config['data']:
            trigger_type = _ACTION_TRIGGER_MAP.get(row['action_team'])
            if trigger_type is None:
                raise ValueError(
                    f'未知的苏摩互动动作触发类型：id={row["id"]}, action_team={row["action_team"]}'
                )
            expression = row['action'].strip() or None
            target_somua_id = row['limit_dango'] or None
            somua_ids = list(dict.fromkeys(row['dango_id'])) if row['dango_id'] else []
            session.add(
                build_record(
                    session,
                    SomuaActionORM,
                    id=row['id'],
                    trigger_type=trigger_type,
                    expression=expression,
                    text=row['describ'],
                    target_somua_id=target_somua_id,
                    somua_links=[
                        build_record(
                            session,
                            SomuaActionSomuaLink,
                            action_id=row['id'],
                            somua_id=somua_id,
                            position=pos,
                        )
                        for pos, somua_id in enumerate(somua_ids)
                    ],
                )
            )
