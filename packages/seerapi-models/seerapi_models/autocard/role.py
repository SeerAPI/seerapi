from sqlmodel import Field, Relationship

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField

from .element_type import AutocardElementType, AutocardElementTypeORM


class BaseAutocardRole(BaseResModel):
    pic_id: int = Field(description='角色图像资源编号，对应源配置的 pic_id')
    skill_id: int = Field(description='角色技能图标编号，对应源配置的 skill_id')
    card_path: str | None = AssetPathField(
        template=asset_routes.AUTOCARD_ROLE_CARD.template(id='{pic_id}'),
        description='角色卡图像相对路径（按源配置 pic_id 生成）',
    )

    head_path: str | None = AssetPathField(
        template=asset_routes.AUTOCARD_ROLE_HEAD.template(id='{pic_id}'),
        description='角色头像相对路径（按源配置 pic_id 生成）',
    )

    skill_icon_path: str | None = AssetPathField(
        template=asset_routes.AUTOCARD_ROLE_SKILL.template(id='{skill_id}'),
        description='角色技能图标相对路径（按源配置 skill_id 生成）',
    )

    name: str = Field(description='角色名称')
    description: str = Field(description='角色描述')
    health: int = Field(description='角色初始生命值')
    skill_desc: str = Field(description='角色技能描述')
    is_passive_skill: bool = Field(description='角色技能是否为被动技能')
    skill_cost: int | None = Field(
        default=None,
        description='使用技能消耗的金币数量，为 null 表示该技能为被动技能（此字段无效）',
    )
    skill_game_limit: int | None = Field(
        default=None,
        description='技能在整局游戏中的使用次数限制，0 表示无限制，为 null 表示该技能为被动技能（此字段无效）',
    )
    skill_round_limit: int | None = Field(
        default=None,
        description='技能在单回合中的使用次数限制，0 表示无限制，为 null 表示该技能为被动技能（此字段无效）',
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'autocard_role'


class AutocardRole(
    BaseAutocardRole,
    BaseAPIResource,
    summary='群星牌角色',
    group=ResourceGroup.AUTOCARD,
):
    """群星牌可选角色资源，包含初始生命值、角色技能及对应图像路径。"""

    element_type: AutocardElementType = Field(description='角色元素类型')


class AutocardRoleORM(BaseAutocardRole, table=True):
    element_type: 'AutocardElementTypeORM' = Relationship(back_populates='roles')
    element_type_id: int = Field(foreign_key='autocard_element_type.id', index=True)
