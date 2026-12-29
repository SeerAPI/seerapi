from sqlmodel import JSON, Field

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField


class BaseBuff(BaseResModel):
    icon_paths: list[str] = AssetPathField(
        template=asset_routes.BUFF_ICON.template(id='{icons}'),
        value_maps={'buff_type': asset_routes.BUFF_ICON_TYPES},
        multiple=True,
        description='战斗效果图标相对路径列表，顺序与 icons 一致',
    )

    desc: str = Field(description='效果描述')
    tag: str = Field(description='效果标签')
    desc_tag: str | None = Field(
        default=None,
        description='效果描述中的标签，用于格式化效果描述；无需额外标签时为 null',
    )
    buff_type: int = Field(
        description='图标类型编号：0=通用效果（buff），1=Boss 特性（bossbuff）'
    )
    icons: list[int] = Field(
        description='图标 ID 列表',
        sa_type=JSON,
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'buff'


class Buff(
    BaseBuff,
    BaseAPIResource,
    summary='通用战斗效果',
    group=ResourceGroup.BATTLE_EFFECT,
):
    """通用战斗 Buff 配置资源，描述战斗中精灵或 Boss 身上显示的增益/减益图标、标签及描述。"""


class BuffORM(BaseBuff, table=True):
    pass
