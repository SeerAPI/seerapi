from typing import TYPE_CHECKING, Optional

from sqlalchemy import BigInteger
from sqlmodel import Field, Relationship

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField

if TYPE_CHECKING:
    from .enegry_bead import EnergyBeadORM
    from .equip import EquipORM
    from .factor import FactorORM
    from .mintmark_gem import GemORM
    from .skill_activation_item import SkillActivationItemORM
    from .skill_stone import SkillStoneORM


class ItemBase(BaseResModel):
    category_id: int = Field(description='物品分类编号，也是图标路径中的分类编号')
    icon_path: str | None = AssetPathField(
        template=asset_routes.ITEM_ICON.template(),
        description='物品图标相对路径；未开放的分类为 null',
    )
    name: str = Field(description='物品名称')
    desc: str | None = Field(
        default=None, description='物品描述，可能为空（在游戏内显示为默认描述）'
    )
    max: int = Field(description='物品最大数量', sa_type=BigInteger)

    @classmethod
    def resource_name(cls) -> str:
        return 'item'


class Item(
    ItemBase,
    BaseAPIResource,
    summary='物品',
    group=ResourceGroup.ITEM,
):
    """游戏内基础道具资源，内嵌物品分类、堆叠上限与图标相对路径。"""

    category: 'ItemCategory' = Field(description='物品分类')


class ItemORM(ItemBase, table=True):
    skill_stone: Optional['SkillStoneORM'] = Relationship(
        back_populates='item',
    )
    energy_bead: Optional['EnergyBeadORM'] = Relationship(
        back_populates='item',
    )
    skill_activation_item: Optional['SkillActivationItemORM'] = Relationship(
        back_populates='item',
    )
    equip: Optional['EquipORM'] = Relationship(
        back_populates='item',
    )
    gem: Optional['GemORM'] = Relationship(
        back_populates='item',
    )
    factor: Optional['FactorORM'] = Relationship(
        back_populates='item',
    )

    category_id: int = Field(foreign_key='item_category.id', index=True)
    category: 'ItemCategoryORM' = Relationship(
        back_populates='items',
    )


class ItemCategory(BaseResModel):
    """物品 API 中内嵌的物品分类信息，包含分类名称与默认堆叠上限。"""

    name: str = Field(description='物品分类名称')
    max: int = Field(description='物品最大数量', sa_type=BigInteger)

    @classmethod
    def resource_name(cls) -> str:
        return 'item_category'


class ItemCategoryORM(ItemCategory, table=True):
    items: list['ItemORM'] = Relationship(back_populates='category')
