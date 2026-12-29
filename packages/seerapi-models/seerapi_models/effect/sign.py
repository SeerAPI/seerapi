from sqlmodel import Field, Relationship, SQLModel

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField


class BaseSign(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.SIGN_ICON.template(),
        description='战斗印记默认图标相对路径',
    )

    name: str = Field(description='战斗印记名称')
    desc: str | None = Field(
        default=None, description='战斗印记描述，当子项描述覆盖主项描述时为 null'
    )
    sort: int = Field(
        description=(
            '战斗界面印记图标的显示顺序权重，数值越小越靠前。'
            '客户端在可见性（isShow）相同时按此字段升序排列；'
            '可见图标始终优先于隐藏图标。'
        ),
    )
    is_show_num: bool = Field(description='是否显示剩余计数')
    num_des: str | None = Field(
        default=None,
        description='计数量词，仅在 is_show_num 为 true 时有效，否则为 null',
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'sign'


class Sign(
    BaseSign,
    BaseAPIResource,
    summary='特殊战斗印记',
    group=ResourceGroup.BATTLE_EFFECT,
):
    """特殊战斗印记资源，包含战斗界面排序权重、计数规则及按内部 ID 映射的子项列表（`subitems`）。"""

    subitems: dict[int, 'SignSubitem'] = Field(
        description='子项，key为子项内部ID，value为子项对象'
    )


class SignORM(BaseSign, table=True):
    subitems: list['SignSubitemORM'] = Relationship(
        back_populates='sign',
        sa_relationship_kwargs={'order_by': 'SignSubitemORM.id'},
    )


class SignSubitem(SQLModel):
    """战斗印记的子项定义，未填写名称、描述或图标子编号时回退使用主项配置。"""

    sign_id: int = Field(description='所属印记编号，也是图标文件的主编号')
    icon_path: str | None = AssetPathField(
        template=asset_routes.SIGN_ICON.template(id='{sign_id}_{icon_subid}'),
        fallback_template=asset_routes.SIGN_ICON.template(id='{sign_id}'),
        description='战斗印记子项图标相对路径，包含所属印记编号及可选子项后缀',
    )

    swf_icon_path: str | None = AssetPathField(
        template='resource/battleEffect/signBuff/{sign_id}_{icon_subid}.swf',
        fallback_template='resource/battleEffect/signBuff/{sign_id}.swf',
        platform='flash',
        description='战斗印记子项 SWF 图标相对路径，包含所属印记编号及可选子项后缀',
    )

    subitem_id: int = Field(description='子项内部编号')
    name: str | None = Field(
        default=None, description='子项名称，为 null 时使用主项名称'
    )
    desc: str | None = Field(
        default=None, description='子项描述，为 null 时使用主项描述'
    )
    icon_subid: int | None = Field(
        default=None, description='图标子编号，为 null 时使用不带子项编号后缀的图标'
    )


class SignSubitemORM(SignSubitem, table=True):
    __tablename__ = 'sign_subitem'  # type: ignore
    id: int = Field(primary_key=True, description='全局子项ID')
    sign_id: int = Field(foreign_key='sign.id')
    sign: 'SignORM' = Relationship(back_populates='subitems')
