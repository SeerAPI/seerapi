from typing import ClassVar

from sqlmodel import Field, Relationship

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import (
    EidEffectInUse,
    EidEffectInUseORM,
)
from seerapi_models.core.api import BaseAPIResource, ResourceGroup


class EffectSeDataBase(BaseResModel):
    id: int = Field(
        primary_key=True,
        description='效果ID（对应源配置 NewSeIdx.Idx，与特性和特质共享编号空间，因此在单类资源内不连续）',
    )
    name: str = Field(description='特性或特质名称')
    desc: str = Field(description='特性或特质描述')


class EffectSeData(EffectSeDataBase):
    __name_fields__: ClassVar[list[str]] = ['name', 'effect_alias']
    effect: EidEffectInUse = Field(description='特性或特质对应的 EID 效果')
    effect_alias: str = Field(
        description='效果别名，由 SeerAPI 按规则拼接生成：[效果名称]_[参数1]_[参数2]_…'
    )


class EffectSeDataORM(EffectSeDataBase):
    effect_in_use_id: int | None = Field(
        default=None, foreign_key='eid_effect_in_use.id'
    )


class VariationEffectBase(EffectSeDataBase):
    @classmethod
    def resource_name(cls) -> str:
        return 'pet_variation'


class VariationEffect(VariationEffectBase, EffectSeData):
    """精灵特质效果；与精灵特性共享源配置 `NewSeIdx.Idx` 编号空间，因此 `id` 不连续。"""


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
    """精灵特性 API 中内嵌的特性分组信息，同特性的不同星级归属同一特性组。"""

    id: int = Field(
        primary_key=True,
        description='特性组ID，由 SeerAPI 按特性 Idx 升序遍历首次出现顺序从 1 分配（游戏内不存在该ID）',
    )
    name: str = Field(description='特性组名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_effect_group'


class PetEffectGroupORM(PetEffectGroup, table=True):
    effects: list['PetEffectORM'] = Relationship(
        back_populates='effect_group',
    )
