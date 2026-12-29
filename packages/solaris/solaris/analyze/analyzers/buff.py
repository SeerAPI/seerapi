from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.effect.buff import BuffORM
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig

if TYPE_CHECKING:
    from seer_config_parser.parsers.buff import BuffConfig


class BuffAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(unity_paths=('buff.json',))

    def analyze(self, session: Session) -> None:
        buff_config: 'BuffConfig' = self._get_data('unity', 'buff.json')
        for item in buff_config['data']:
            session.add(
                BuffORM(
                    id=item['id'],
                    desc=item['desc'],
                    tag=item['tag'],
                    desc_tag=item['desc_tag'] or None,
                    icons=item['icon'],
                    buff_type=item['icontype'],
                )
            )
