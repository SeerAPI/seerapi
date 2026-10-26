from sqlmodel import JSON, Field

from seerapi_models.build_model import BaseResModel, ConvertToORM


class BaseBuff(BaseResModel):
    desc: str = Field(description='效果描述')
    tag: str = Field(description='效果标签')
    desc_tag: str | None = Field(
        default=None,
        description='效果描述中的标签，用于格式化效果描述',
    )
    buff_type: int = Field(description='图标类型')
    icon: list[int] = Field(
        default_factory=list,
        description='图标 ID 列表',
        sa_type=JSON,
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'buff'


class Buff(BaseBuff, ConvertToORM['BuffORM']):
    @classmethod
    def get_orm_model(cls) -> 'type[BuffORM]':
        return BuffORM

    def to_orm(self) -> 'BuffORM':
        return BuffORM(
            id=self.id,
            desc=self.desc,
            tag=self.tag,
            desc_tag=self.desc_tag,
            icon=self.icon,
            buff_type=self.buff_type,
        )


class BuffORM(BaseBuff, table=True): ...
