from typing import ClassVar

from sqlmodel import Field, Relationship

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import (
    EidEffectInUse,
    EidEffectInUseORM,
)
from seerapi_models.core.api import BaseAPIResource, ResourceGroup


class EffectSeDataBase(BaseResModel):
    name: str = Field(description='名称')
    desc: str = Field(description='描述')


class EffectSeData(EffectSeDataBase):
    __name_fields__: ClassVar[list[str]] = ['name', 'effect_alias']
    effect: EidEffectInUse = Field(description='效果')
    effect_alias: str = Field(
        description='效果别名，命名规则为：[效果名称]_[参数1]_[参数2]_…'
    )


class EffectSeDataORM(EffectSeDataBase):
    effect_in_use_id: int | None = Field(
        default=None, foreign_key='eid_effect_in_use.id'
    )


class VariationEffectBase(BaseResModel):
    @classmethod
    def resource_name(cls) -> str:
        return 'pet_variation'


class VariationEffect(VariationEffectBase, EffectSeData):
    """特质效果"""


class VariationEffectORM(VariationEffectBase, EffectSeDataORM, table=True):
    effect_in_use: 'EidEffectInUseORM' = Relationship(
        back_populates='variation_effect',
    )


class PetEffectBase(EffectSeDataBase):
    star_level: int = Field(description='特性星级')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_effect'


class PetEffect(
    PetEffectBase,
    BaseAPIResource,
    EffectSeData,
    summary='精灵特性',
    group=ResourceGroup.PET,
):
    """精灵特性资源，包含星级、对应 EID 效果与内嵌特性组信息；该资源的 `id` 不一定连续。"""

    effect_group: 'PetEffectGroup' = Field(
        description='特性组信息，同特性的不同星级属于同一组'
    )


class PetEffectORM(PetEffectBase, EffectSeDataORM, table=True):
    effect_in_use: 'EidEffectInUseORM' = Relationship(
        back_populates='pet_effect',
    )
    effect_group_id: int = Field(foreign_key='pet_effect_group.id', index=True)
    effect_group: 'PetEffectGroupORM' = Relationship(back_populates='effects')


class PetEffectGroup(BaseResModel):
    name: str = Field(description='名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_effect_group'


class PetEffectGroupORM(PetEffectGroup, table=True):
    effects: list['PetEffectORM'] = Relationship(
        back_populates='effect_group',
    )
