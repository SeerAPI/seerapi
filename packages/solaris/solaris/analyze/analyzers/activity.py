from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.activity import ActivityORM
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig
from solaris.utils import parse_unity_datetime

if TYPE_CHECKING:
    from seer_config_parser.parsers.activity_center import _ActivityCenterData


class ActivityAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(unity_paths=('ActivityCenter.json',))

    def analyze(self, session: Session) -> None:
        activity_center_config: '_ActivityCenterData' = self._get_data(
            'unity', 'ActivityCenter.json'
        )
        for item in activity_center_config['item']:
            session.add(
                ActivityORM(
                    id=item['id'],
                    name=item['labelName'],
                    start_time=parse_unity_datetime(item['beginning'])
                    if item['beginning']
                    else None,
                    end_time=parse_unity_datetime(item['ending'])
                    if item['ending']
                    else None,
                    is_show=bool(item['isShow']),
                    sort_order=item['sorting'],
                    type_id=item['type'],
                )
            )
