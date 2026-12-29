from datetime import datetime

from sqlmodel import Field

from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup


class BaseActivity(BaseResModel):
    name: str = Field(description='活动中文名称')
    start_time: datetime | None = Field(
        default=None, description='活动开始时间，常驻活动时为 null'
    )
    end_time: datetime | None = Field(
        default=None, description='活动结束时间，常驻活动时为 null'
    )
    is_show: bool = Field(description='是否在活动中心界面显示')
    sort_order: int = Field(description='活动中心排序权重（对应源配置 sorting）')
    type_id: int = Field(
        description='活动分类原始编号（对应源配置 type，无完整字典，暂留原始值）'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'activity'


class Activity(
    BaseActivity,
    BaseAPIResource,
    summary='活动',
    group=ResourceGroup.ACTIVITY,
):
    """活动中心条目资源，记录活动时间、展示状态与分类编号；包含已下架的历史活动信息。"""


class ActivityORM(BaseActivity, table=True):
    pass
