from sqlmodel import JSON, Field

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource
from seerapi_models.core.assets import AssetPathField


class BaseBuff(BaseResModel):
    icon_paths: list[str] = AssetPathField(
        template=asset_routes.BUFF_ICON.template(id='{icon}'),
        value_maps={'buff_type': asset_routes.BUFF_ICON_TYPES},
        multiple=True,
        description='战斗效果图标相对路径列表，顺序与 icon 一致',
    )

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


class Buff(BaseBuff, BaseAPIResource, summary='通用战斗效果'):
    pass


class BuffORM(BaseBuff, table=True):
    pass
