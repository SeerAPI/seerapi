from functools import cached_property
from typing import TYPE_CHECKING, Any, TypedDict, cast

from sqlmodel import Session

from seerapi_models.common import SixAttributes
from seerapi_models.items.equip import (
    EquipBonusAttrORM,
    EquipBonusORM,
    EquipEffectiveOccasionORM,
    EquipORM,
    EquipTypeORM,
    OtherAttribute,
    PetSuitLink,
    PkAttribute,
    SuitBonusAttrORM,
    SuitBonusORM,
    SuitORM,
)
from solaris.analyze.analyzers.items._general import BaseItemAnalyzer
from solaris.analyze.base import DataImportConfig
from solaris.analyze.effects import build_eid_effect
from solaris.utils import split_string_arg

if TYPE_CHECKING:
    from seer_config_parser.parsers.equip import EquipConfig
    from seer_config_parser.parsers.equip import EquipItem as UnityEquipItem
    from seer_config_parser.parsers.items_optimize import (
        Item1,
        Item13,
    )
    from seer_config_parser.parsers.suit import ItemItem as SuitItem
    from seer_config_parser.parsers.suit import SuitConfig


class ClothPosition(TypedDict):
    id: int
    x: int
    y: int


class ClothPositionConfig(TypedDict):
    clothpos: list[ClothPosition]


def _create_suit_attribute(
    suit_effect_id: int | None,
    suit_effect_args: list[int],
    add_args_string: str | None,
) -> SixAttributes | None:
    """
    创建套装属性加成

    浴火之前的套装使用EffectID+EffectArgs来表示属性加成，
    从浴火开始使用独立的AddArgs字段，
    该字段第一个参数表示是否为百分比加成
    """
    if suit_effect_id == 630:
        return SixAttributes.from_list(suit_effect_args, percent=True)
    elif suit_effect_id == 631:
        return SixAttributes.from_list(suit_effect_args, percent=False)
    elif add_args_string:
        add_args = split_string_arg(add_args_string)
        if not add_args:
            return None

        percent = bool(add_args.pop(0))
        if not any(add_args):
            return None

        return SixAttributes.from_list(add_args, percent=percent)

    return None


class SuitBonusItem(TypedDict):
    desc: str
    mon_id: list[int]
    effect_id: int | None
    effect_args: list[int]
    newse_id: int | None
    add_attr: SixAttributes | None


class EquipBonusItem(TypedDict):
    desc: str
    attribute: SixAttributes | None
    other_attribute: OtherAttribute | None
    effect_id: int | None
    effect_args: list[int]
    newse_id: int | None


if TYPE_CHECKING:

    class EquipItem(UnityEquipItem):
        occasion: int
        equip_bonus: EquipBonusItem | None
        suit_bonus: SuitBonusItem | None


EMPTY_EQUIP_BONUS_ITEM = {
    'Lv': 1,
    'Attribute': '0 0 0 0 0 0',
    'AddWay': 1,
    'BattleLv': '0 0 0 0 0 0',
    'OtherAttribute': '0 0 0',
    'EffectID': '',
    'EffectArgs': '',
    'Desc': '',
}


EQUIP_TYPES: tuple[tuple[int, str, str], ...] = (
    (0, 'head', '头部'),
    (1, 'eye', '面部'),
    (2, 'waist', '腰部'),
    (3, 'hand', '手部'),
    (4, 'foot', '脚部'),
    (5, 'bg', '背景'),
    (6, 'mount', '星际座驾'),
)

EQUIP_EFFECTIVE_OCCASIONS: tuple[tuple[int, str], ...] = (
    (0, '全部战斗有效'),
    (1, '仅赛尔间对战有效'),
    (2, '仅对Boss有效'),
)


class EquipAnalyzer(BaseItemAnalyzer):
    """装备数据解析器"""

    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return (
            DataImportConfig(
                flash_paths=(
                    'config.xml.ItemSeXMLInfo.xml',
                    'config.xml.ItemXMLInfo.xml',
                ),
                unity_paths=('suit.json', 'equip.json', 'clothPos.json'),
            )
            + super().get_data_import_config()
        )

    def _create_equip_bonus_item(
        self, flash_equip: dict[str, Any]
    ) -> EquipBonusItem | None:
        rank_data = flash_equip['Rank']
        if isinstance(rank_data, dict):
            equip_bonus_data = rank_data
        elif isinstance(rank_data, list):
            # 多级装备使用最高级配置，客户端按升级顺序排列 Rank。
            equip_bonus_data = rank_data[-1]
        else:
            raise ValueError(f'Invalid rank data: {rank_data}')

        if equip_bonus_data == EMPTY_EQUIP_BONUS_ITEM:
            return None

        add_way = bool(equip_bonus_data['AddWay'])
        other_attr_args = split_string_arg(equip_bonus_data['OtherAttribute'])
        other_attr = (
            OtherAttribute.from_list(other_attr_args) if any(other_attr_args) else None
        )
        attr_args = split_string_arg(equip_bonus_data['Attribute'])
        equip_attr = SixAttributes(
            hp=attr_args[0],
            atk=attr_args[1],
            def_=attr_args[2],
            sp_atk=attr_args[3],
            sp_def=attr_args[4],
            spd=attr_args[5],
            percent=add_way,
        )
        return EquipBonusItem(
            desc=equip_bonus_data['Desc'],
            attribute=equip_attr,
            other_attribute=other_attr,
            effect_id=equip_bonus_data['EffectID'],
            effect_args=split_string_arg(equip_bonus_data['EffectArgs']),
            newse_id=equip_bonus_data.get('EquipNewseId'),
        )

    def _create_suit_bonus_item(
        self, flash_equip: dict[str, Any]
    ) -> SuitBonusItem | None:
        suit_effect_id = flash_equip.get('SuitEffectID')
        suit_effect_args = split_string_arg(flash_equip.get('SuitEffectArgs', ''))
        suit_newse_id = flash_equip.get('SuitNewseId')
        if not any((suit_effect_id, suit_effect_args, suit_newse_id)):
            return None

        suit_attr = _create_suit_attribute(
            suit_effect_id,
            suit_effect_args,
            flash_equip.get('AddArgs'),
        )
        mon_id = args if any(args := split_string_arg(flash_equip['MonID'])) else []
        return SuitBonusItem(
            desc=flash_equip['Desc'],
            mon_id=mon_id,
            effect_id=suit_effect_id,
            effect_args=suit_effect_args,
            newse_id=suit_newse_id,
            add_attr=suit_attr,
        )

    @cached_property
    def ability_equip_map(self) -> dict[int, 'EquipItem']:
        equip_config: 'EquipConfig' = self._get_data('unity', 'equip.json')
        unity_data: list['UnityEquipItem'] = equip_config['equips']['equip']
        flash_data = self._get_data('flash', 'config.xml.ItemSeXMLInfo.xml')['Equips'][
            'Equip'
        ]
        flash_data_map = {i['ItemID']: i for i in flash_data}

        result: dict[int, 'EquipItem'] = {}
        for equip in unity_data:
            flash_equip = flash_data_map[equip['item_id']]
            item_id = equip['item_id']
            equip_item: 'EquipItem' = {
                **equip,
                'occasion': flash_equip['Occasion'],
                'equip_bonus': self._create_equip_bonus_item(flash_equip),
                'suit_bonus': self._create_suit_bonus_item(flash_equip),
            }
            result[item_id] = equip_item
        return result

    @cached_property
    def cloth_position_map(self) -> dict[int, ClothPosition]:
        cloth_position_config: 'ClothPositionConfig' = self._get_data(
            'unity', 'clothPos.json'
        )
        cloth_pos_data = cloth_position_config['clothpos']
        return {
            cloth['id']: ClothPosition(
                id=cloth['id'],
                x=cloth['x'],
                y=cloth['y'],
            )
            for cloth in cloth_pos_data
        }

    @cached_property
    def suit_data(self) -> list['SuitItem']:
        suit_config: 'SuitConfig' = self._get_data('unity', 'suit.json')
        return suit_config['root']['item']

    @cached_property
    def suit_id_by_equip(self) -> dict[int, int]:
        return {
            equip_id: suit['id']
            for suit in self.suit_data
            for equip_id in suit['cloths']
        }

    def _add_suits(self, session: Session) -> None:
        for item in self.suit_data:
            suit_id = item['id']
            suit = SuitORM(
                id=suit_id,
                name=item['name'],
                suit_desc=item['suitdes'],
                transform=bool(item.get('transform')),
                tran_speed=item.get('tran_speed'),
            )
            # 套装效果随首件装备定义；套装本身只保存元数据和成员列表。
            equip_ids = item['cloths']
            first_piece = (
                self.ability_equip_map.get(equip_ids[0]) if equip_ids else None
            )
            bonus = first_piece['suit_bonus'] if first_piece else None
            if bonus:
                suit.bonus = self._create_suit_bonus(session, suit_id, bonus)
                for pet_id in dict.fromkeys(bonus['mon_id']):
                    session.add(PetSuitLink(pet_id=pet_id, suit_id=suit_id))
            session.add(suit)

    @staticmethod
    def _create_suit_bonus(
        session: Session, suit_id: int, bonus: SuitBonusItem
    ) -> SuitBonusORM:
        attributes = bonus['add_attr']
        return SuitBonusORM(
            id=suit_id,
            desc=bonus['desc'],
            newse_id=bonus['newse_id'],
            attribute=SuitBonusAttrORM(**attributes.model_dump(exclude={'total'}))
            if attributes
            else None,
            effect_in_use=build_eid_effect(
                session, bonus['effect_id'], bonus['effect_args']
            )
            if bonus['effect_id']
            else None,
        )

    @staticmethod
    def _create_equip_bonus(
        session: Session, bonus: EquipBonusItem | None
    ) -> EquipBonusORM | None:
        if bonus is None:
            return None
        attributes = bonus['attribute']
        other_attributes = bonus['other_attribute']
        return EquipBonusORM(
            desc=bonus['desc'],
            newse_id=bonus['newse_id'],
            attribute=EquipBonusAttrORM(**attributes.model_dump(exclude={'total'}))
            if attributes
            else None,
            effect_in_use=build_eid_effect(
                session, bonus['effect_id'], bonus['effect_args']
            )
            if bonus['effect_id']
            else None,
            **(other_attributes.model_dump() if other_attributes else {}),
        )

    @cached_property
    def flash_equip_items_data(self) -> dict[int, dict[str, Any]]:
        flash_data = self._get_data('flash', 'config.xml.ItemXMLInfo.xml')['root'][
            'items'
        ]
        return {
            item['ID']: item
            for category in flash_data
            if category['Name'] == '个人装扮'
            for item in category['item']
        }

    def _create_pk_attribute(self, equip_id: int) -> 'PkAttribute | None':
        equip = self.flash_equip_items_data[equip_id]
        pk_hp = equip.get('PkHp', 0)
        pk_atk = equip.get('PkAtk', 0)
        pk_fire_range = equip.get('PkFireRange', 0)
        if pk_hp or pk_atk or pk_fire_range:
            return PkAttribute(
                pk_hp=pk_hp,
                pk_atk=pk_atk,
                pk_fire_range=pk_fire_range,
            )

        return None

    def _get_equip_items_data(self) -> 'dict[int, Item1 | Item13]':
        return cast('dict[int, Item1 | Item13]', self.collect_items((1, 13)))

    def analyze(self, session: Session) -> None:
        for type_id, name, _ in EQUIP_TYPES:
            session.add(EquipTypeORM(id=type_id, name=name))
        for occasion_id, description in EQUIP_EFFECTIVE_OCCASIONS:
            session.add(
                EquipEffectiveOccasionORM(id=occasion_id, description=description)
            )
        type_ids = {name: type_id for type_id, name, _ in EQUIP_TYPES}
        self._add_suits(session)
        for equip_id, item in self._get_equip_items_data().items():
            ability = self.ability_equip_map.get(equip_id)
            bonus = ability['equip_bonus'] if ability else None
            bonus_record = self._create_equip_bonus(session, bonus)
            position = self.cloth_position_map.get(equip_id)
            pk_attributes = self._create_pk_attribute(equip_id)
            session.add(
                EquipORM(
                    id=equip_id,
                    name=item['name'],
                    part_type_id=type_ids[item['type']],
                    speed=item.get('speed'),
                    suit_id=self.suit_id_by_equip.get(equip_id),
                    bonus=bonus_record,
                    occasion_id=ability['occasion'] if ability and bonus else None,
                    x_position=position['x'] if position else 0,
                    y_position=position['y'] if position else 0,
                    **(pk_attributes.model_dump() if pk_attributes else {}),
                )
            )
