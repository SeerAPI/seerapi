from typing import TYPE_CHECKING, ClassVar

from pydantic import computed_field
from sqlmodel import Boolean, Column, Computed, Field, Float, Relationship, SQLModel

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField

if TYPE_CHECKING:
    from .items.skill_stone import SkillStoneCategoryORM
    from .pet import PetORM
    from .skill import SkillORM


class ElementTypeRelation(SQLModel):
    """单属性对单个目标属性的攻击克制倍率条目。"""

    target_type: ResourceRef['ElementType'] = Field(description='目标属性')
    multiple: float = Field(description='克制倍率')


class ElementTypeRelationORM(SQLModel, table=True):
    """单属性克制关系表。双属性克制倍率由公式计算得出。"""

    __tablename__: ClassVar[str] = 'element_type_relation'  # pyright: ignore

    source_id: int = Field(
        foreign_key='element_type.id', description='攻击方属性', primary_key=True
    )
    target_id: int = Field(
        foreign_key='element_type.id', description='防御方属性', primary_key=True
    )
    multiple: float = Field(sa_type=Float, description='克制倍率')

    source: 'ElementTypeORM' = Relationship(
        back_populates='attack_relations',
        sa_relationship_kwargs={
            'primaryjoin': 'ElementTypeRelationORM.source_id == ElementTypeORM.id',
        },
    )
    target: 'ElementTypeORM' = Relationship(
        back_populates='defense_relations',
        sa_relationship_kwargs={
            'primaryjoin': 'ElementTypeRelationORM.target_id == ElementTypeORM.id',
        },
    )


class ElementTypeBase(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.TYPE_ICON.template(),
        description='精灵属性图标相对路径',
    )

    name: str = Field(description='属性中文名')
    name_en: str = Field(description='属性英文名')

    @classmethod
    def resource_name(cls) -> str:
        return 'element_type'


class ElementType(
    ElementTypeBase,
    BaseAPIResource,
    summary='属性',
    group=ResourceGroup.SKILL,
):
    """单属性基础资源，保存各单属性之间的克制倍率表。

    推荐仅用于属性克制关系计算；如需获取包含双属性在内的完整属性列表，请优先使用 `element_type_combination` 端点。
    """

    relations: list[ElementTypeRelation] = Field(description='属性克制关系')


class ElementTypeORM(ElementTypeBase, table=True):
    attack_relations: list['ElementTypeRelationORM'] = Relationship(
        back_populates='source',
        sa_relationship_kwargs={
            'primaryjoin': 'ElementTypeORM.id == ElementTypeRelationORM.source_id',
            'cascade': 'all, delete-orphan',
            'order_by': '[ElementTypeRelationORM.source_id, ElementTypeRelationORM.target_id]',
        },
    )
    defense_relations: list['ElementTypeRelationORM'] = Relationship(
        back_populates='target',
        sa_relationship_kwargs={
            'primaryjoin': 'ElementTypeORM.id == ElementTypeRelationORM.target_id',
            'viewonly': True,
        },
    )

    primary_combinations: list['TypeCombinationORM'] = Relationship(
        back_populates='primary',
        sa_relationship_kwargs={
            'primaryjoin': 'ElementTypeORM.id == TypeCombinationORM.primary_id',
            'viewonly': True,
        },
    )
    secondary_combinations: list['TypeCombinationORM'] = Relationship(
        back_populates='secondary',
        sa_relationship_kwargs={
            'primaryjoin': 'ElementTypeORM.id == TypeCombinationORM.secondary_id',
            'viewonly': True,
        },
    )


class TypeCombinationBase(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.TYPE_ICON.template(),
        description='精灵属性组合图标相对路径',
    )

    name: str = Field(description='组合类型中文名')
    name_en: str = Field(description='组合类型英文名')

    @classmethod
    def resource_name(cls) -> str:
        return 'element_type_combination'


class TypeCombination(
    TypeCombinationBase,
    BaseAPIResource,
    summary='属性组合',
    group=ResourceGroup.SKILL,
):
    """属性组合资源，涵盖游戏内全部单属性与双属性组合。

    注意：`primary`（第一属性）和 `secondary`（第二属性）仅用于区分双属性的两个组成部分，游戏内并无主次之分。
    """

    primary: ResourceRef[ElementType] = Field(description='第一属性')
    secondary: ResourceRef[ElementType] | None = Field(
        default=None, description='第二属性，仅在该属性为双属性时有效，单属性时为 null'
    )

    @computed_field(description='是否是双属性')
    @property
    def is_double(self) -> bool:
        return self.secondary is not None


class TypeCombinationORM(TypeCombinationBase, table=True):
    primary_id: int = Field(foreign_key='element_type.id')
    primary: 'ElementTypeORM' = Relationship(
        back_populates='primary_combinations',
        sa_relationship_kwargs={
            'primaryjoin': 'TypeCombinationORM.primary_id == ElementTypeORM.id',
        },
    )
    secondary_id: int | None = Field(default=None, foreign_key='element_type.id')
    secondary: ElementTypeORM | None = Relationship(
        back_populates='secondary_combinations',
        sa_relationship_kwargs={
            'primaryjoin': 'TypeCombinationORM.secondary_id == ElementTypeORM.id',
        },
    )
    if not TYPE_CHECKING:
        is_double: bool = Field(
            sa_column=Column(
                Boolean,
                Computed('secondary_id IS NOT NULL', persisted=True),
                nullable=False,
            )
        )

    skills: list['SkillORM'] = Relationship(
        back_populates='type',
    )
    pets: list['PetORM'] = Relationship(
        back_populates='type',
    )
    skill_stone_categories: list['SkillStoneCategoryORM'] = Relationship(
        back_populates='type',
    )
