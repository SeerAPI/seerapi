from functools import cached_property
from typing import TYPE_CHECKING, cast

from sqlmodel import Session

from seerapi_models.items.skill_stone import (
    SkillStoneCategoryORM,
    SkillStoneEffectORM,
    SkillStoneORM,
)
from solaris.analyze.base import DataImportConfig
from solaris.utils import split_string_arg

from ..skill import BaseSkillEffectAnalyzer
from ._general import BaseItemAnalyzer

if TYPE_CHECKING:
    from seer_config_parser.parsers.items_optimize import Item11


if TYPE_CHECKING:

    class SkillStoneDict(Item11):
        power: int
        max_pp: int
        accuracy: int
        effect: list['SkillStoneEffectORM']


class SkillStoneAnalyzer(BaseSkillEffectAnalyzer, BaseItemAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        config = DataImportConfig(
            flash_paths=('config.xml.SkillXMLInfo_skillStoneClass.xml',),
        )
        return (
            config
            + BaseItemAnalyzer.get_data_import_config()
            + BaseSkillEffectAnalyzer.get_data_import_config()
        )

    @cached_property
    def skill_stone_data(self) -> dict[int, 'SkillStoneDict']:
        unity_data = cast(list['Item11'], self.get_category_items(11)['root']['items'])
        flash_data = self._get_data(
            'flash', 'config.xml.SkillXMLInfo_skillStoneClass.xml'
        )['MoveStones']['MoveStone']
        flash_data_map = {stone['ID']: stone for stone in flash_data}
        result = {}
        for stone in unity_data:
            id_ = stone['id'] - 1100000
            flash_stone = flash_data_map[id_]
            move_effects = [
                SkillStoneEffectORM(
                    skill_stone_id=id_,
                    inner_id=effect['ID'],
                    prob=effect['EffectProb'] / 100,
                    effect=self.create_skill_effect(
                        type_ids=split_string_arg(effect['SideEffect']),
                        args=split_string_arg(effect['SideEffectArg']),
                    ),
                )
                for effect in flash_stone['MoveEffect']
            ]
            result[id_] = {
                **stone,
                'power': flash_stone['Power'],
                'max_pp': flash_stone['MaxPP'],
                'accuracy': flash_stone['Accuracy'],
                'effect': move_effects,
            }
        return result

    def analyze(self, session: Session) -> None:
        categories: dict[int, SkillStoneCategoryORM] = {}
        for stone_id, item in self.skill_stone_data.items():
            type_id = item['type']
            if type_id not in categories:
                categories[type_id] = SkillStoneCategoryORM(
                    id=type_id,
                    name=item['name'].split('级')[1],
                    type_id=type_id,
                )
            session.add(
                SkillStoneORM(
                    id=stone_id,
                    name=item['name'],
                    rank=item['rank'],
                    power=item['power'],
                    max_pp=item['max_pp'],
                    accuracy=item['accuracy'],
                    item_id=stone_id + 1100000,
                    category_id=type_id,
                    category=categories[type_id],
                    effect=item['effect'],
                )
            )
