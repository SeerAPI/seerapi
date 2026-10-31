from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.effect.field_effect import FieldEffectORM
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig

if TYPE_CHECKING:
    from seer_config_parser.parsers.effect_buff import EffectBuffConfig


class FieldEffectAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(unity_paths=('effectBuff.json',))

    def analyze(self, session: Session) -> None:
        effect_buff_config: 'EffectBuffConfig' = self._get_data(
            'unity', 'effectBuff.json'
        )
        for item in effect_buff_config['root']['buff']:
            session.add(
                FieldEffectORM(
                    id=item['id'],
                    name=item['name'],
                    desc=item['desc'],
                    type=item['kind'],
                )
            )
