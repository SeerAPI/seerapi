from sqlmodel import Field, Relationship, SQLModel

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField
from seerapi_models.pet import Pet, SkillInPetORM
from seerapi_models.skill import Skill

from ._common import Item, ItemORM


class SkillActivationItemBase(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.ITEM_ICON.template(category_id=17),
        description='技能激活道具图标相对路径',
    )

    id: int = Field(
        primary_key=True, foreign_key='item.id', description='技能激活道具ID'
    )
    name: str = Field(description='技能激活道具名称')
    item_number: int = Field(description='激活技能需要的该道具数量')

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_activation_item'


class SkillActivationTarget(SQLModel):
    """同一道具可激活的一个精灵与技能组合。"""

    skill: ResourceRef['Skill'] = Field(description='使用该道具激活的技能')
    pet: ResourceRef['Pet'] = Field(description='使用该道具的精灵')


class SkillActivationItem(
    SkillActivationItemBase,
    BaseAPIResource,
    summary='技能激活道具',
    group=ResourceGroup.ITEM,
):
    """精灵技能激活道具资源，包含所需道具数量以及可激活的所有精灵与技能目标组合（`targets`）。"""

    item: ResourceRef['Item'] = Field(description='道具资源引用')
    targets: list[SkillActivationTarget] = Field(
        description='使用该道具激活的所有精灵与技能组合'
    )


class SkillActivationItemORM(SkillActivationItemBase, table=True):
    item: 'ItemORM' = Relationship(back_populates='skill_activation_item')
    # 同一道具可能对应多组激活目标，按复合主键排序以稳定 API 输出顺序。
    skill_links: list['SkillInPetORM'] = Relationship(
        back_populates='skill_activation_item',
        sa_relationship_kwargs={
            'order_by': '[SkillInPetORM.pet_id, SkillInPetORM.skill_id]'
        },
    )
