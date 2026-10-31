from functools import cached_property
from typing import TYPE_CHECKING, cast

from sqlmodel import Session

from seerapi_models.common import SixAttributes
from seerapi_models.items.enegry_bead import EnergyBeadBuffAttrORM, EnergyBeadORM
from solaris.analyze.base import DataImportConfig
from solaris.analyze.effects import build_eid_effect
from solaris.utils import split_string_arg

from ._general import BaseItemAnalyzer

if TYPE_CHECKING:
    from seer_config_parser.parsers.items_optimize import Item3
    from seer_config_parser.parsers.items_tip import ItemsTipConfig
    from seer_config_parser.parsers.new_se import NewSeConfig
    from seer_config_parser.parsers.new_se import NewSeItem as UnityNewSeItem


def _convert_beads_arg(args: list[int], primary: bool = False) -> SixAttributes:
    """将能量珠加成项的参数转换为六维属性"""
    ability_args = [0 for _ in range(6)]
    position, value = args[0], args[1]
    # 初级能量珠表示加成项的参数与其他等级不同
    if primary:
        if position == 2:
            position = 3
        elif position == 3:
            position = 0
        elif position == 4:
            position = 2
        elif position == 5:
            position = 4
    else:
        position -= 1
    ability_args[position] = value
    return SixAttributes.from_list(ability_args)


if TYPE_CHECKING:

    class NewSeItem(UnityNewSeItem):
        AddType: int
        Times: int


class EnergyBeadAnalyzer(BaseItemAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return (
            DataImportConfig(
                unity_paths=(
                    'new_se.json',
                    'itemsTip.json',
                ),
                flash_paths=('config.xml.PetEffectXMLInfo.xml',),
            )
            + super().get_data_import_config()
        )

    @cached_property
    def bead_effect_data(self) -> dict[int, 'NewSeItem']:
        new_se_config: 'NewSeConfig' = self._get_data('unity', 'new_se.json')
        unity_data: list['UnityNewSeItem'] = new_se_config['NewSe']['NewSeIdx']
        flash_data = self._get_data('flash', 'config.xml.PetEffectXMLInfo.xml')[
            'NewSe'
        ]['NewSeIdx']
        flash_data_map = {i['Idx']: i for i in flash_data}
        return {
            data['ItemId']: {
                'AddType': flash_data_map[data['Idx']].get('AddType', 0),
                'Times': flash_data_map[data['Idx']]['Times'],
                **data,
            }
            for data in unity_data
            if data['Stat'] == 2
        }

    def analyze(self, session: Session) -> None:
        bead_map: dict[int, EnergyBeadORM] = {}
        bead_effect_data: dict[int, 'NewSeItem'] = self.bead_effect_data
        pet_item_data: dict[int, 'Item3'] = {
            data['id']: cast('Item3', data)
            for data in self.get_category_items(3)['root']['items']
        }
        items_tip_config: 'ItemsTipConfig' = self._get_data('unity', 'itemsTip.json')
        desc_data: dict[int, str] = {
            data['id']: data['des'] for data in items_tip_config['root']['item']
        }

        for item_id, effect in bead_effect_data.items():
            effect_obj = build_eid_effect(
                session,
                effect['Eid'],
                split_string_arg(effect['Args'], handle_float=False),
            )

            ability_buff = self._parse_ability_buff(
                effect, effect_obj.effect_args or []
            )
            bead = EnergyBeadORM(
                id=item_id,
                name=pet_item_data[item_id]['name'],
                desc=desc_data[item_id],
                effect_in_use=effect_obj,
                idx=effect['Idx'],
                use_times=effect['Times'],
                ability_buff=EnergyBeadBuffAttrORM(
                    **ability_buff.model_dump(exclude={'total'})
                )
                if ability_buff
                else None,
            )
            bead_map[bead.id] = bead

        session.add_all(bead_map.values())

    @staticmethod
    def _parse_ability_buff(
        effect: 'NewSeItem', args: list[int]
    ) -> SixAttributes | None:
        # 保留效果实参原值；旧版能力珠的解码过程会调整参数顺序。
        effect_args = args.copy()
        if effect['AddType'] == 1:
            return SixAttributes.from_list(effect_args, hp_first=True)
        if effect['Eid'] == 26:
            return _convert_beads_arg(effect_args, primary=effect['Idx'] < 1006)
        return None
