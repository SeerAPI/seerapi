from datetime import datetime
from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.peak import PeakSeasonORM
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig
from solaris.utils import parse_unity_datetime

if TYPE_CHECKING:
    from seer_config_parser.parsers.activity_time_update_config import (
        ActivityTimeUpdateConfig,
        ActivityTimeUpdateInfo,
    )


class PeakSeasonAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(unity_paths=('Activity_TimeUpdateConfig.json',))

    def analyze(self, session: Session) -> None:
        activity_time_config: 'ActivityTimeUpdateConfig' = self._get_data(
            'unity', 'Activity_TimeUpdateConfig.json'
        )
        activity_times: list[ActivityTimeUpdateInfo] = activity_time_config['root'][
            'item'
        ]
        season = None
        start_time: datetime | None = None
        end_time: datetime | None = None

        for item in activity_times:
            if item.get('id') == 1:
                season = item.get('parameters1')
                start_time = parse_unity_datetime(item['beginning'])
                end_time = parse_unity_datetime(item['ending'])
                break

        if not season:
            raise ValueError('未找到赛季编号')

        if not start_time:
            raise ValueError('未找到赛季开始时间')

        if not end_time:
            raise ValueError('未找到赛季结束时间')

        peak_season = PeakSeasonORM(
            id=1,
            start_time=start_time,
            end_time=end_time,
        )
        session.add(peak_season)
