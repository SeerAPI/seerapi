from datetime import datetime
from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.peak.peak_cost import PeakCostPoolORM
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig
from solaris.utils import CN_TZ, parse_unity_datetime

if TYPE_CHECKING:
    from seer_config_parser.parsers.pvp_cost_mode_cost import PvpCostModeCostConfig


def parse_start_time(time_str: str) -> datetime:
    time_str = time_str[2:]
    time = datetime.strptime(time_str, '%Y%m%d')
    return time.replace(hour=10, tzinfo=CN_TZ)


class PeakCostAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(
            unity_paths=(
                'pvpCostMode_cost.json',
                # 'pvpCostMode_vote.json',
                # 'pvpCostMode_votePrice.json',
            )
        )

    def analyze(self, session: Session) -> None:
        pvp_cost_data: PvpCostModeCostConfig = self._get_data(
            'unity', 'pvpCostMode_cost.json'
        )
        pool_map: dict[int, PeakCostPoolORM] = {}

        for item in pvp_cost_data['item']:
            cost = item['cost']
            if cost == 0:
                continue

            start_time = parse_start_time(str(item['subkeyMonth']))
            peak_pool = PeakCostPoolORM(
                id=cost,
                cost=cost,
                name=item['name'],
                start_time=start_time,
                end_time=parse_unity_datetime(item['time']),
            )
            pool_map[cost] = peak_pool

        session.add_all(pool_map.values())
