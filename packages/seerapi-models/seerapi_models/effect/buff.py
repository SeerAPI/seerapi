from sqlmodel import JSON, Field

from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import api_resource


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


@api_resource(summary='通用战斗效果')
class Buff(BaseBuff):
    pass


class BuffORM(BaseBuff, table=True):
    pass
