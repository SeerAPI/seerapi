from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship

from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import api_resource

if TYPE_CHECKING:
    from .enegry_bead import EnergyBeadORM
    from .equip import EquipORM
    from .factor import FactorORM
    from .mintmark_gem import GemORM
    from .skill_activation_item import SkillActivationItemORM
    from .skill_stone import SkillStoneORM


class ItemBase(BaseResModel):
    name: str = Field(description='物品名称')
    desc: str | None = Field(
        default=None, description='物品描述，可能为空（在游戏内显示为默认描述）'
    )
    max: int = Field(description='物品最大数量')

    @classmethod
    def resource_name(cls) -> str:
        return 'item'


@api_resource(summary='物品')
class Item(ItemBase):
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
        back_populates='item',
    )


class ItemCategory(BaseResModel):
    name: str = Field(description='物品分类名称')
    max: int = Field(description='物品最大数量')

    @classmethod
    def resource_name(cls) -> str:
        return 'item_category'


class ItemCategoryORM(ItemCategory, table=True):
    item: list['ItemORM'] = Relationship(back_populates='category')
