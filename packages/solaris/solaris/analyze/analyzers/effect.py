from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.pet.pet_effect import (
    PetEffectGroupORM,
    PetEffectORM,
    VariationEffectORM,
)
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig
from solaris.analyze.effects import build_eid_effect
from solaris.utils import split_string_arg

if TYPE_CHECKING:
    from seer_config_parser.parsers.new_se import NewSeConfig


class NewSeAnalyzer(BaseDataSourceAnalyzer):
    """解析特性和特质，效果定义随使用记录一并持久化。"""

    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(unity_paths=('new_se.json',))

    def analyze(self, session: Session) -> None:
        groups: dict[str, PetEffectGroupORM] = {}
        new_se_config: 'NewSeConfig' = self._get_data('unity', 'new_se.json')
        # 按 Idx 升序处理，保证特性组 ID 的分配与源数组排列顺序无关。
        items = sorted(
            (
                item
                for item in new_se_config['NewSe']['NewSeIdx']
                if item['Stat'] in (1, 4)
            ),
            key=lambda item: item['Idx'],
        )
        for item in items:
            values = {
                'id': item['Idx'],
                'name': item.get('Desc', ''),
                'desc': item.get('Intro') or item.get('Des') or '',
                'effect_in_use': build_eid_effect(
                    session,
                    item['Eid'],
                    split_string_arg(item['Args'], handle_float=False),
                ),
            }
            if item['Stat'] == 4:
                session.add(VariationEffectORM(**values))
                continue
            name = values['name']
            if name not in groups:
                groups[name] = PetEffectGroupORM(id=len(groups) + 1, name=name)
            session.add(
                PetEffectORM(
                    **values, star_level=item['StarLevel'], effect_group=groups[name]
                )
            )
