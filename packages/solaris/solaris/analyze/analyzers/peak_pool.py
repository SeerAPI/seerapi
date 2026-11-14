from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.peak.peak_pool import (
    PeakExpertPoolORM,
    PeakPoolORM,
    PeakPoolVoteORM,
)
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig
from solaris.utils import CN_TZ

if TYPE_CHECKING:
    from seer_config_parser.parsers.pvp_ban import PvpBanConfig
    from seer_config_parser.parsers.pvp_ban_expert import PvpBanExpertConfig
    from seer_config_parser.parsers.pvp_vote import PvpVoteConfig, PvpVoteInfo


POOL_DURATION = timedelta(weeks=4)


def parse_pool_start_time(time_str: str) -> datetime:
    # subkey 的前两位是前缀，其余八位为日期；分池起点固定为中国时区 10 点。
    time_str = time_str[2:]
    time = datetime.strptime(time_str, '%Y%m%d')
    return time.replace(hour=10, tzinfo=CN_TZ)


class PeakPoolAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(
            unity_paths=('pvp_ban.json', 'pvp_ban_expert.json', 'pvp_vote.json')
        )

    def analyze(self, session: Session) -> None:
        standard_pools, vote_pools = self._create_standard_pools()
        expert_pools = self._create_expert_pools()
        session.add_all(standard_pools.values())
        session.add_all(expert_pools.values())
        session.add_all(vote_pools.values())

    def _create_standard_pools(
        self,
    ) -> tuple[dict[int, PeakPoolORM], dict[int, PeakPoolVoteORM]]:
        pvp_ban_data: PvpBanConfig = self._get_data('unity', 'pvp_ban.json')
        pvp_vote_data: PvpVoteConfig = self._get_data('unity', 'pvp_vote.json')

        peak_pool_map: dict[int, PeakPoolORM] = {}
        peak_vote_pool_map: dict[int, PeakPoolVoteORM] = {}
        pvp_vote_info: dict[int, PvpVoteInfo] = {
            item['id']: item for item in pvp_vote_data['data']
        }
        for item in pvp_ban_data['data']:
            count = item['quantity']
            start_time = parse_pool_start_time(str(item['subkey']))
            peak_pool = PeakPoolORM(
                id=count,
                count=count,
                start_time=start_time,
                end_time=start_time + POOL_DURATION,
            )
            peak_pool_map[count] = peak_pool

            # 投票配置用内部编号关联，持久化时与普通分池共享 quantity 作为 ID。
            vote_info = pvp_vote_info[item['id']]
            peak_vote_pool = PeakPoolVoteORM(
                id=count,
                subkey=vote_info['subkey'],
                start_time=datetime.fromtimestamp(vote_info['time1'], CN_TZ),
                end_time=datetime.fromtimestamp(vote_info['time2'], CN_TZ),
                count=count,
            )
            peak_vote_pool_map[count] = peak_vote_pool

        return peak_pool_map, peak_vote_pool_map

    def _create_expert_pools(self) -> dict[int, PeakExpertPoolORM]:
        pvp_ban_expert_data: PvpBanExpertConfig = self._get_data(
            'unity', 'pvp_ban_expert.json'
        )
        peak_expert_pool_map: dict[int, PeakExpertPoolORM] = {}
        for item in pvp_ban_expert_data['data']:
            count = item['quantity']
            start_time = parse_pool_start_time(str(item['subkey_month']))
            peak_expert_pool = PeakExpertPoolORM(
                id=count,
                count=count,
                start_time=start_time,
                end_time=start_time + POOL_DURATION,
            )
            peak_expert_pool_map[count] = peak_expert_pool

        return peak_expert_pool_map
