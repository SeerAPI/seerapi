from datetime import datetime

from sqlmodel import Field

from seerapi_models.build_model import BaseResModel, ConvertToORM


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


class Activity(BaseActivity, ConvertToORM['ActivityORM']):
    @classmethod
    def get_orm_model(cls) -> 'type[ActivityORM]':
        return ActivityORM

    def to_orm(self) -> 'ActivityORM':
        return ActivityORM(
            id=self.id,
            name=self.name,
            start_time=self.start_time,
            end_time=self.end_time,
            is_show=self.is_show,
            sort_order=self.sort_order,
            type_id=self.type_id,
        )


class ActivityORM(BaseActivity, table=True): ...
