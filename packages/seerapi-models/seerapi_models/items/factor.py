from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup

if TYPE_CHECKING:
    from ..factor_design import FactorDesign, FactorDesignORM
    from ..pet import Pet, PetORM, Soulmark, SoulmarkORM
    from ..skill import Skill, SkillORM
    from ._common import Item, ItemORM


class BaseFactor(BaseResModel):
    id: int = Field(primary_key=True, description='因子道具ID', foreign_key='item.id')
    name: str = Field(description='因子道具名称')
    pet_limit: bool = Field(description='该因子兑换的精灵是否具有唯一性')
    pet_consume: int = Field(
        description='兑换精灵所需因子数量',
    )
    skill_consume: int | None = Field(
        default=None,
        description='兑换技能所需因子数量，当因子不可兑换技能时为null',
    )
    soulmark_consume: int | None = Field(
        default=None,
        description='兑换魂印所需因子数量，当因子不可兑换魂印时为null',
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'factor'


class Factor(
    BaseFactor,
    BaseAPIResource,
    summary='精灵因子',
    group=ResourceGroup.ITEM,
):
    """精灵因子道具资源，包含兑换精灵、第五技能和魂印所需的数量及关联资源。

    `pet_limit` 表示兑换的精灵是否唯一；`need_pet` 表示兑换所需的前置精灵；不可兑换的技能、魂印及其消耗数量为 `null`，未关联因子关卡时 `design` 为 `null`。
    """

    item: ResourceRef['Item'] = Field(description='因子道具资源引用')
    design: ResourceRef['FactorDesign'] | None = Field(
        default=None,
        description='关联的因子关卡设计资源引用，未关联因子关卡时为 null',
    )
    need_pet: ResourceRef['Pet'] | None = Field(
        default=None,
        description='兑换该精灵所需的前置精灵，当不需要前置时为 null',
    )
    pet: ResourceRef['Pet'] = Field(
        default=None,
        description='因子所属的精灵资源引用',
    )
    skill: ResourceRef['Skill'] | None = Field(
        default=None,
        description='因子可兑换的技能资源引用，当因子不可兑换技能时为null',
    )
    soulmark: ResourceRef['Soulmark'] | None = Field(
        default=None,
        description='因子可兑换的魂印资源引用，当因子不可兑换魂印时为null',
    )


class FactorORM(BaseFactor, table=True):
    item: 'ItemORM' = Relationship(back_populates='factor')
    design: Optional['FactorDesignORM'] = Relationship(
        back_populates='reward',
        sa_relationship_kwargs={'uselist': False},
    )
    need_pet_id: int | None = Field(default=None, foreign_key='pet.id')
    need_pet: Optional['PetORM'] = Relationship(
        back_populates='required_by_factors',
        sa_relationship_kwargs={
            'foreign_keys': '[FactorORM.need_pet_id]',
        },
    )
    pet_id: int = Field(foreign_key='pet.id')
    pet: 'PetORM' = Relationship(
        back_populates='factors',
        sa_relationship_kwargs={
            'foreign_keys': '[FactorORM.pet_id]',
        },
    )
    skill_id: int | None = Field(default=None, foreign_key='skill.id')
    skill: Optional['SkillORM'] = Relationship(back_populates='factors')
    soulmark_id: int | None = Field(default=None, foreign_key='soulmark.id')
    soulmark: Optional['SoulmarkORM'] = Relationship(back_populates='factors')
