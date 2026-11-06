from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.pet.nature import NatureAttrORM, NatureORM
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig

if TYPE_CHECKING:
    from seer_config_parser.parsers.nature import NatureConfig


def _convert_percent(value: float) -> float:
    """将小数转换为百分比（例如1.1倍转换为10%加成），如果value为1，则返回0"""
    if value == 1:
        return 0
    return round((value - 1) * 100, 2)


class NatureAnalyzer(BaseDataSourceAnalyzer):
    """精灵性格修正分析器"""

    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(
            unity_paths=('nature.json',),
        )

    def analyze(self, session: Session) -> None:
        """分析精灵性格修正"""
        data: 'NatureConfig' = self._get_data('unity', 'nature.json')
        nature_map: dict[int, NatureORM] = {}
        for item in data['root']['nature']:
            id_ = item['id']
            nature = NatureORM(
                id=id_,
                name=item['name'],
                des=item['des'],
                des2=item['des2'],
                attributes=NatureAttrORM(
                    atk=_convert_percent(item['atk']),
                    def_=_convert_percent(item['def']),
                    sp_atk=_convert_percent(item['sp_atk']),
                    sp_def=_convert_percent(item['sp_def']),
                    spd=_convert_percent(item['spd']),
                    hp=0,
                    percent=True,
                ),
            )
            nature_map[id_] = nature

        session.add_all(nature_map.values())
