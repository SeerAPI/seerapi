from typing import TYPE_CHECKING, ClassVar

from sqlmodel import Field, Relationship, SQLModel

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef, SkillEffectInUse, SkillEffectInUseORM
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField

from ._common import Item, ItemORM

if TYPE_CHECKING:
    from ..element_type import TypeCombination, TypeCombinationORM


class SkillStoneEffectLink(SQLModel, table=True):
    """技能石效果链接表"""

    skill_stone_effect_id: int | None = Field(
        default=None, foreign_key='skill_stone_effect.id', primary_key=True
    )
    effect_in_use_id: int | None = Field(
        default=None, foreign_key='skill_effect_in_use.id', primary_key=True
    )


class SkillStoneEffectBase(SQLModel):
    inner_id: int = Field(
        description='技能石效果的内部ID，当技能石为完美技能石时，会使用此ID表示效果'
    )
    prob: float = Field(description='技能石效果激活概率，0到1之间')


class SkillStoneEffect(SkillStoneEffectBase):
    """完美技能石的单个可选附加效果项，包含内部编号、激活概率与效果列表。"""

    effects: list['SkillEffectInUse'] = Field(description='技能石效果列表')


class SkillStoneEffectORM(SkillStoneEffectBase, table=True):
    __tablename__: ClassVar[str] = 'skill_stone_effect'  # pyright: ignore

    id: int | None = Field(default=None, primary_key=True, exclude=True)
    effects: list['SkillEffectInUseORM'] = Relationship(
        back_populates='skill_stone_effects',
        link_model=SkillStoneEffectLink,
        sa_relationship_kwargs={'order_by': 'SkillEffectInUseORM.id'},
    )
    skill_stone_id: int = Field(foreign_key='skill_stone.id')
    skill_stone: 'SkillStoneORM' = Relationship(back_populates='effects')


class SkillStoneBase(BaseResModel):
    item_id: int = Field(description='技能石对应的物品编号，也是图标资源编号')
    icon_path: str | None = AssetPathField(
        template=asset_routes.ITEM_ICON.template(category_id=11, id='{item_id}'),
        description='技能石图标相对路径（使用关联的物品 ID）',
    )
    swf_icon_path: str | None = AssetPathField(
        template='resource/item/skillStone/icon/{item_id}.swf',
        platform='flash',
        description='技能石图标 SWF 相对路径（使用关联的物品 ID）',
    )

    id: int = Field(primary_key=True, description='技能石ID')
    name: str = Field(description='技能石名称')
    rank: int = Field(description='技能石等级，1到5分别对应D, C, B, A, S')
    power: int = Field(description='技能石威力')
    max_pp: int = Field(description='技能石最大PP')
    accuracy: int = Field(description='技能石命中率（百分数整数，通常为 0–100）')

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_stone'


class SkillStone(
    SkillStoneBase,
    BaseAPIResource,
    summary='技能石',
    group=ResourceGroup.ITEM,
):
    """技能石资源，包含等级（D/C/B/A/S）、威力、内嵌属性分类与完美技能石效果列表。"""

    category: 'SkillStoneCategory' = Field(description='技能石分类')
    item: ResourceRef['Item'] = Field(description='技能石物品资源引用')
    effects: list['SkillStoneEffect'] = Field(description='完美技能石效果列表')


class SkillStoneORM(SkillStoneBase, table=True):
    category_id: int = Field(
        description='技能石分类ID', foreign_key='skill_stone_category.id', index=True
    )
    category: 'SkillStoneCategoryORM' = Relationship(
        back_populates='skill_stones',
        sa_relationship_kwargs={'lazy': 'joined'},
    )
    item_id: int = Field(foreign_key='item.id')
    item: 'ItemORM' = Relationship(
        back_populates='skill_stone',
    )
    effects: list['SkillStoneEffectORM'] = Relationship(
        back_populates='skill_stone',
        sa_relationship_kwargs={
            'order_by': '[SkillStoneEffectORM.inner_id, SkillStoneEffectORM.id]'
        },
    )


class SkillStoneCategoryBase(BaseResModel):
    name: str = Field(description='技能石分类名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_stone_category'


class SkillStoneCategory(SkillStoneCategoryBase):
    """技能石 API 中内嵌的属性分类信息。"""

    type: ResourceRef['TypeCombination'] = Field(description='技能石属性')


class SkillStoneCategoryORM(SkillStoneCategoryBase, table=True):
    type_id: int = Field(
        description='技能石属性ID',
        foreign_key='element_type_combination.id',
        index=True,
    )
    type: 'TypeCombinationORM' = Relationship(
        back_populates='skill_stone_categories',
    )
    skill_stones: list['SkillStoneORM'] = Relationship(
        back_populates='category',
    )
