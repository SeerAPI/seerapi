from abc import ABC
from dataclasses import dataclass
from enum import IntEnum
from functools import cache, cached_property
from string import Formatter
from typing import TYPE_CHECKING, Any

from sqlmodel import Session

from seerapi_models.common import SkillEffectInUseORM
from seerapi_models.skill import (
    SkillCategoryORM,
    SkillEffectParamInTypeORM,
    SkillEffectParamORM,
    SkillEffectTypeORM,
    SkillEffectTypeTagORM,
    SkillHideEffectORM,
    SkillORM,
)
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig
from solaris.analyze.bulk_sqlite import build_record

from .effect_handlers import (
    INFO_HANDLER_MAP,
    EffectArgs,
    InfoArgs,
    effect_handler_default,
)

if TYPE_CHECKING:
    from seer_config_parser.parsers.awakendetail import AwakenDetailConfig
    from seer_config_parser.parsers.effect_info import (
        EffectInfoConfig,
        EffectInfoItem,
        ParamTypeItem,
    )
    from seer_config_parser.parsers.moves import MovesConfig, UnityMoveItem
    from seer_config_parser.parsers.skill_effect import (
        SkillEffectConfig,
        SkillEffectItem,
    )
    from seer_config_parser.parsers.skilltype import SkillTypeConfig


_formatter = Formatter()


@cache
def _parse_format_template(
    template: str,
) -> tuple[tuple[str, int | None, str | None], ...]:
    """缓存技能效果模板的占位符解析结果，避免数万条技能重复扫描相同模板。"""
    parsed: list[tuple[str, int | None, str | None]] = []
    for literal_text, field_name, _, _ in _formatter.parse(template):
        if field_name is None:
            parsed.append((literal_text, None, None))
            continue
        try:
            parsed.append((literal_text, int(field_name), field_name))
        except ValueError:
            parsed.append((literal_text, None, field_name))
    return tuple(parsed)


def _safe_format(template: str, args: list[object] | tuple[object, ...]) -> str:
    """尽可能多地格式化参数，缺失的占位符保留原样。"""
    parts: list[str] = []
    arg_len = len(args)
    for literal_text, field_index, field_name in _parse_format_template(template):
        if literal_text:
            parts.append(literal_text)
        if field_name is None:
            continue
        if field_index is not None and -arg_len <= field_index < arg_len:
            parts.append(str(args[field_index]))
        else:
            parts.append('{' + field_name + '}')
    return ''.join(parts)


def _slice_args(args: EffectArgs, args_nums: list[int]) -> list[EffectArgs]:
    """
    将args按args_nums以切片。
    最后一个切片会包含所有剩余的参数。
    """
    if not args_nums:
        return []

    result = []
    start_index = 0

    for num in args_nums[:-1]:
        end_index = start_index + num
        result.append(args[start_index:end_index])
        start_index = end_index

    # 部分客户端效果携带额外参数，全部交给最后一个效果，避免截断源数据。
    result.append(args[start_index:])
    return result


def add_condition_labels(
    formatting_adjustment: str, condition_strings: list[str]
) -> str | None:
    import re

    if not formatting_adjustment:
        return None

    if not condition_strings:
        return formatting_adjustment

    result = formatting_adjustment
    for condition in condition_strings:
        if not condition:
            continue
        pattern = re.escape(condition)
        replacement = f'<condition>{condition}</condition>'
        result = re.sub(pattern, replacement, result)

    return result


@dataclass(frozen=True, slots=True)
class _EffectTypeSpec:
    id: int
    args_num: int
    info: str
    analyze_info: str
    params: tuple[tuple[int, int], ...]


class SkillCategoryId(IntEnum):
    PHYSICAL = 1
    SPECIAL = 2
    ATTRIBUTE = 4


SKILL_CATEGORIES: tuple[tuple[SkillCategoryId, str], ...] = (
    (SkillCategoryId.PHYSICAL, '物理攻击'),
    (SkillCategoryId.SPECIAL, '特殊攻击'),
    (SkillCategoryId.ATTRIBUTE, '属性技能'),
)


@dataclass(frozen=True, slots=True)
class SkillHideEffectSpec:
    id: int
    name: str
    original: str
    description: str


SKILL_HIDE_EFFECTS: tuple[SkillHideEffectSpec, ...] = (
    SkillHideEffectSpec(1, 'crit_atk_first', 'CritAtkFirst', '先出手时必定暴击'),
    SkillHideEffectSpec(2, 'crit_atk_second', 'CritAtkSecond', '后出手时必定暴击'),
    SkillHideEffectSpec(
        3, 'crit_self_half_hp', 'CritSelfHalfHp', '自身体力低于一半时必定暴击'
    ),
    SkillHideEffectSpec(
        4, 'crit_foe_half_hp', 'CritFoeHalfHp', '对方体力低于一半时必定暴击'
    ),
    SkillHideEffectSpec(5, 'dmg_bind_lv', 'DmgBindLv', '造成的伤害等于自身等级'),
    SkillHideEffectSpec(
        6, 'dmg_bind_hp_dv', 'DmgBindHpDv', '造成的伤害等于自身剩余体力÷2+个体值'
    ),
    SkillHideEffectSpec(7, 'pwr_bind_dv1', 'PwrBindDv', '威力等于自身个体值×5'),
    SkillHideEffectSpec(
        8, 'pwr_bind_dv2', 'PwrBindDv', '威力等于自身最大体力÷3+个体值'
    ),
    SkillHideEffectSpec(
        9, 'pwr_double', 'PwrDouble', '若对方处于异常状态，则技能威力翻倍'
    ),
)


class BaseSkillEffectAnalyzer(BaseDataSourceAnalyzer, ABC):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(
            unity_paths=('effectInfo.json', 'skill_effect.json', 'skillTypes.json'),
        )

    @cached_property
    def other_effect_map(self) -> dict[int, 'SkillEffectItem']:
        skill_effect_config: 'SkillEffectConfig' = self._get_data(
            'unity', 'skill_effect.json'
        )
        other_effect_data: list['SkillEffectItem'] = skill_effect_config['data']
        return {item['id']: item for item in other_effect_data}

    @cached_property
    def effect_type_tag_map(self) -> dict[str, SkillEffectTypeTagORM]:
        import anycrc

        crc16 = anycrc.Model('CRC16')
        tag_set = {
            tag
            for key in ('tagA', 'tagB', 'tagC')
            for item in self.other_effect_map.values()
            if (tag := item[key])
        }
        return {
            tag_str: SkillEffectTypeTagORM(
                id=crc16.calc(tag_str.encode('utf-8')), name=tag_str
            )
            for tag_str in sorted(tag_set)
        }

    @cached_property
    def effect_param_map(self) -> dict[int, SkillEffectParamORM]:
        effect_info_config: 'EffectInfoConfig' = self._get_data(
            'unity', 'effectInfo.json'
        )
        effect_param_data: list['ParamTypeItem'] = effect_info_config['root'][
            'param_type'
        ]

        effect_param_map: dict[int, SkillEffectParamORM] = {}
        for effect_param in effect_param_data:
            id_ = effect_param['id']
            infos = None
            if param_str := effect_param.get('params'):
                infos = param_str.split('|')
            effect_param_map[id_] = SkillEffectParamORM(
                id=id_,
                infos=infos,
            )

        return effect_param_map

    @cached_property
    def effect_type_map(self) -> dict[int, SkillEffectTypeORM]:
        effect_info_config: 'EffectInfoConfig' = self._get_data(
            'unity', 'effectInfo.json'
        )
        effect_types: list['EffectInfoItem'] = effect_info_config['root']['effect']
        return {
            item['id']: self._create_effect_type(item, info)
            for item in effect_types
            if (info := item.get('info')) is not None
        }

    def _create_effect_type(
        self, item: 'EffectInfoItem', info: str
    ) -> SkillEffectTypeORM:
        effect_type = SkillEffectTypeORM(
            id=item['id'],
            args_num=item['args_num'],
            params=self._create_effect_params(item),
            info=info,
            analyze_info=item.get('analyze', info),
            tags=[],
            pve_effective=False,
        )
        description = self.other_effect_map.get(item['id'])
        if description is None:
            return effect_type
        effect_type.info_formatting_adjustment = add_condition_labels(
            description['formattingAdjustment'], description['ifTextItalic'].split('|')
        )
        # 同一效果可能在多个标签槽重复填写标签，关联表只保留一份。
        tags = [
            self.effect_type_tag_map[tag]
            for field in ('tagA', 'tagB', 'tagC')
            if (tag := description[field])
        ]
        effect_type.tags = list({tag.id: tag for tag in tags}.values())
        effect_type.pve_effective = not bool(description['Bosseffective'])
        return effect_type

    def _create_effect_params(
        self, item: 'EffectInfoItem'
    ) -> list[SkillEffectParamInTypeORM]:
        encoded_params = item['param'] or []
        # param 每三个整数为一组；映射使用参数类型和起始位置。
        # 同一参数类型可以占据多个位置，不能按 param_id 去重。
        params = []
        for offset in range(0, len(encoded_params), 3):
            param_id, position, _ = encoded_params[offset : offset + 3]
            params.append(
                SkillEffectParamInTypeORM(
                    effect_id=item['id'],
                    param_id=param_id,
                    position=position,
                    param=self.effect_param_map[param_id],
                )
            )
        return params

    @cached_property
    def type_combination_name_map(self) -> dict[int, str]:
        skill_type_config: 'SkillTypeConfig' = self._get_data(
            'unity', 'skillTypes.json'
        )
        return {item['id']: item['cn'] for item in skill_type_config['root']['item']}

    @cached_property
    def _effect_type_specs(self) -> dict[int, _EffectTypeSpec]:
        """仅包含格式化所需的轻量效果定义，避免非技能分析器批量构造重型 ORM 对象。"""
        effect_info_config: 'EffectInfoConfig' = self._get_data(
            'unity', 'effectInfo.json'
        )
        effect_types: list['EffectInfoItem'] = effect_info_config['root']['effect']
        specs: dict[int, _EffectTypeSpec] = {}
        for item in effect_types:
            info = item.get('info')
            if info is None:
                continue
            encoded_params = item['param'] or []
            params = tuple(
                (encoded_params[offset], encoded_params[offset + 1])
                for offset in range(0, len(encoded_params), 3)
            )
            specs[item['id']] = _EffectTypeSpec(
                id=item['id'],
                args_num=item['args_num'],
                info=info,
                analyze_info=item.get('analyze', info),
                params=params,
            )
        return specs

    def create_skill_effect(
        self,
        type_ids: list[int],
        args: EffectArgs,
        *,
        session: Session | None = None,
    ) -> list[SkillEffectInUseORM]:
        """拆分效果参数并生成使用记录；未知效果或无效配置由调用方报告。"""
        specs = self._effect_type_specs
        definitions = [specs[type_id] for type_id in type_ids if type_id != 0]
        argument_groups = _slice_args(
            list(args), [effect.args_num for effect in definitions]
        )
        return [
            self._create_effect_use(effect, effect_args, session=session)
            for effect, effect_args in zip(definitions, argument_groups)
        ]

    def _create_effect_use(
        self,
        effect: _EffectTypeSpec,
        args: EffectArgs,
        *,
        session: Session | None = None,
    ) -> SkillEffectInUseORM:
        display_args = self._format_effect_args(effect, args)
        # 参数原值供程序使用，格式化副本只参与生成描述，避免丢失业务数值。
        kwargs = {
            'effect_id': effect.id,
            'args': args,
            'info': _safe_format(effect.info, display_args),
            'analyze_info': _safe_format(effect.analyze_info, display_args),
        }
        if session is not None:
            return build_record(session, SkillEffectInUseORM, **kwargs)
        return SkillEffectInUseORM(**kwargs)

    def _format_effect_args(
        self, effect: _EffectTypeSpec, args: EffectArgs
    ) -> InfoArgs:
        display_args: InfoArgs = list(args)
        for param_id, position in effect.params:
            display_args = effect_handler_default(
                args,
                self.effect_param_map[param_id],
                position,
                display_args,
                type_combination_map=self.type_combination_name_map,
            )
        if handler := INFO_HANDLER_MAP.get(effect.id):
            display_args = handler(args, display_args)
        return display_args


def calculate_crit_rate(crit_rate: int) -> float:
    if crit_rate == 0:
        return 0
    # Flash 使用十六分之一为暴击率步长，API 保存百分数。
    return crit_rate / 16 * 100


class SkillAnalyzer(BaseSkillEffectAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        super_config = super().get_data_import_config()
        config = DataImportConfig(
            unity_paths=('moves.json', 'awakendetail.json'),
            flash_paths=('config.xml.SkillXMLInfo.xml',),
        )
        return super_config + config

    @cached_property
    def moves_data(self) -> dict[int, dict[str, Any]]:
        moves_config: 'MovesConfig' = self._get_data('unity', 'moves.json')
        root = moves_config['root']
        if root is None or root['moves'] is None:
            raise ValueError('moves.json 缺少 root.moves 配置')
        unity_data: list['UnityMoveItem'] = root['moves']['move']
        flash_data = self._get_data('flash', 'config.xml.SkillXMLInfo.xml')['root'][
            'item'
        ]
        flash_data_map = {i['ID']: i for i in flash_data}

        result = {}
        for move in unity_data:
            move_id = move['id']
            flash_move = flash_data_map.get(move_id) or {}
            crit_rate = None
            if move['category'] != SkillCategoryId.ATTRIBUTE:
                crit_rate = calculate_crit_rate(flash_move.get('CritRate', 1))

            result[move_id] = {
                **move,
                'crit_rate': crit_rate,
                **flash_move,
            }

        return result

    def analyze(self, session: Session) -> None:
        self._add_definitions(session)
        for skill_id, skill in self.moves_data.items():
            session.add(
                build_record(
                    session,
                    SkillORM,
                    id=skill_id,
                    name=skill['name'],
                    type_id=skill['type'],
                    category_id=skill['category'],
                    hide_effect_id=self._resolve_hide_effect_id(skill),
                    skill_effects=self.create_skill_effect(
                        skill['side_effect'],
                        skill['side_effect_arg'],
                        session=session,
                    ),
                    friend_skill_effects=self.create_skill_effect(
                        skill['friend_side_effect'],
                        skill['friend_side_effect_arg'],
                        session=session,
                    ),
                    power=skill['power'],
                    max_pp=skill['max_pp'],
                    accuracy=skill['accuracy'],
                    crit_rate=skill['crit_rate'],
                    priority=skill['priority'],
                    atk_num=skill['atk_num'] or 1,
                    must_hit=bool(skill['must_hit']),
                    info=skill['info'] or None,
                    advance_id=self.advances_by_skill.get(skill_id),
                )
            )

    def _add_definitions(self, session: Session) -> None:
        for hide_effect in SKILL_HIDE_EFFECTS:
            session.add(
                SkillHideEffectORM(
                    id=hide_effect.id,
                    name=hide_effect.name,
                    description=hide_effect.description,
                )
            )
        for category_id, name in SKILL_CATEGORIES:
            session.add(SkillCategoryORM(id=int(category_id), name=name))
        # 其他分析器仅引用 effect_id；技能分析器统一持久化共享定义，避免重复主键。
        session.add_all(self.effect_param_map.values())
        session.add_all(self.effect_type_tag_map.values())
        session.add_all(self.effect_type_map.values())

    @cached_property
    def advances_by_skill(self) -> dict[int, int]:
        advances = {}
        awaken_detail_config: 'AwakenDetailConfig' = self._get_data(
            'unity', 'awakendetail.json'
        )
        for task in awaken_detail_config['root']['task']:
            advance = task['advances']
            if not advance:
                continue
            if advance['sp_move']:
                for skill_id in advance['sp_move']['sp_moves']:
                    advances[skill_id] = task['id']
            if advance['ex_move']:
                advances[advance['ex_move']['extra_moves']] = task['id']
        return advances

    @staticmethod
    def _resolve_hide_effect_id(skill: dict[str, Any]) -> int | None:
        for effect in SKILL_HIDE_EFFECTS:
            value = skill.get(effect.original)
            if not value:
                continue
            if effect.original == 'PwrBindDv':
                return 7 if value == 1 else 8
            return effect.id
        return None
