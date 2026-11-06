from datetime import datetime

from sqlmodel import Field

from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource


class BaseActivity(BaseResModel):
    name: str = Field(description='活动中文名称')
    start_time: datetime | None = Field(
        default=None, description='活动开始时间，常驻活动时为null'
    )
    end_time: datetime | None = Field(
        default=None, description='活动结束时间，常驻活动时为null'
    )
    is_show: bool = Field(description='是否显示')
    sort_order: int = Field(description='活动排序优先级')
    type_id: int = Field(description='活动类型')

    @classmethod
    def resource_name(cls) -> str:
        return 'activity'


class Activity(BaseActivity, BaseAPIResource, summary='活动'):
    pass


class ActivityORM(BaseActivity, table=True):
    pass
