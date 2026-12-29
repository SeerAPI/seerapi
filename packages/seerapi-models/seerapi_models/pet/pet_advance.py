from typing import TYPE_CHECKING, ClassVar

from sqlmodel import Field, Relationship

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef, SixAttributes, SixAttributesORMBase
from seerapi_models.core.api import BaseAPIResource, ResourceGroup

if TYPE_CHECKING:
    from seerapi_models.skill import Skill, SkillORM

    from . import Pet, PetORM, Soulmark, SoulmarkORM


class AdvanceBaseStatORM(SixAttributesORMBase, table=True):
    __tablename__: ClassVar[str] = 'pet_advance_base_stats'  # pyright: ignore

    id: int | None = Field(
        default=None,
        primary_key=True,
        foreign_key='pet_advance.id',
    )
    advance: 'PetAdvanceORM' = Relationship(back_populates='base_stats')


class PetAdvanceBase(BaseResModel):
    id: int = Field(
        primary_key=True, description='神谕觉醒条目ID，对应游戏内觉醒任务编号'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_advance'


class PetAdvance(
    PetAdvanceBase,
    BaseAPIResource,
    summary='精灵觉醒条目',
    group=ResourceGroup.PET,
):
    """精灵神谕觉醒信息，包含对应精灵、觉醒开启技能、觉醒魂印及觉醒后种族值。"""

    pet: ResourceRef['Pet'] = Field(description='该项觉醒对应的精灵')
    skills: list[ResourceRef['Skill']] = Field(description='完成觉醒可开启的技能')
    soulmark: ResourceRef['Soulmark'] = Field(description='完成觉醒可开启的魂印')
    base_stats: SixAttributes = Field(description='觉醒后的种族值')


class PetAdvanceORM(PetAdvanceBase, table=True):
    pet_id: int = Field(foreign_key='pet.id', unique=True)
    pet: 'PetORM' = Relationship(back_populates='advance')
    skills: list['SkillORM'] = Relationship(
        back_populates='advance',
        sa_relationship_kwargs={'order_by': 'SkillORM.id'},
    )
    soulmark_id: int = Field(foreign_key='soulmark.id', unique=True)
    soulmark: 'SoulmarkORM' = Relationship(back_populates='advance')
    base_stats: 'AdvanceBaseStatORM' = Relationship(
        back_populates='advance',
        sa_relationship_kwargs={
            'uselist': False,
        },
    )
