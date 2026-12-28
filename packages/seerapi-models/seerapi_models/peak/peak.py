from datetime import datetime

from sqlmodel import Field

from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup


class BasePeakSeason(BaseResModel):
    id: int = Field(description='该赛季的ID，固定为1', primary_key=True)
    start_time: datetime = Field(description='该赛季的开始时间')
    end_time: datetime = Field(
        description='该赛季的结束时间，由 `start_time`'
        '加上固定时长计算得出，游戏内没有准确数据'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'peak_season'


class PeakSeason(
    BasePeakSeason,
    BaseAPIResource,
    summary='巅峰赛季',
    group=ResourceGroup.PEAK,
):
    """巅峰圣战当前赛季信息。该端点仅包含单条记录且 `id` 固定为 `1`。"""


class PeakSeasonORM(BasePeakSeason, table=True):
    pass
