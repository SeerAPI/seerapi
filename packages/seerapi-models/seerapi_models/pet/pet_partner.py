from typing import TYPE_CHECKING, ClassVar, Optional

from sqlmodel import Field, Relationship, SQLModel

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup

if TYPE_CHECKING:
    from seerapi_models.items import Item, ItemORM
    from seerapi_models.skill import Skill, SkillORM

    from . import Pet, PetORM, Soulmark, SoulmarkORM


class PetPartnerCategory(BaseResModel):
    """精灵契约伙伴 API 中内嵌的伙伴分类信息（王联伙伴 / 契约伙伴）。"""

    id: int = Field(
        primary_key=True,
        description='伙伴分类编号：1=王联伙伴，2=契约伙伴',
    )
    name: str = Field(description='伙伴分类名称')
    description: str = Field(description='伙伴分类说明')
    is_group_unlock: bool = Field(
        description='是否为整组一次性开启；true 表示消耗一次徽章同时开启全组精灵效果（契约伙伴），false 表示按单只精灵分别开启（王联伙伴）'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_partner_category'


class PetPartnerCategoryORM(PetPartnerCategory, table=True):
    partners: list['PetPartnerORM'] = Relationship(back_populates='category')


class PetPartnerMemberSkillLink(SQLModel, table=True):
    __tablename__: ClassVar[str] = 'pet_partner_member_skill_link'  # pyright: ignore

    member_id: int = Field(primary_key=True, foreign_key='pet_partner_member.id')
    skill_id: int = Field(primary_key=True, foreign_key='skill.id', unique=True)
    position: int = Field(default=0)


class PetPartnerMember(SQLModel):
    """契约/王联伙伴组合中单只精灵的魂印强化与技能解锁信息。"""

    pet: ResourceRef['Pet'] = Field(description='对应的精灵资源')
    before_soulmark: ResourceRef['Soulmark'] = Field(
        description='开启伙伴效果前的原始魂印资源'
    )
    after_soulmark: ResourceRef['Soulmark'] = Field(
        description='开启伙伴效果后的强化魂印资源'
    )
    skills: list[ResourceRef['Skill']] = Field(
        description='开启伙伴效果后解锁或强化的技能列表，无新增技能时为空列表'
    )


class PetPartnerMemberORM(SQLModel, table=True):
    __tablename__: ClassVar[str] = 'pet_partner_member'  # pyright: ignore

    id: int | None = Field(default=None, primary_key=True, exclude=True)
    partner_id: int = Field(foreign_key='pet_partner.id', index=True)
    partner: 'PetPartnerORM' = Relationship(back_populates='members')
    position: int = Field(description='精灵在伙伴组合中的展示顺序，从 0 开始')

    pet_id: int = Field(foreign_key='pet.id', unique=True)
    pet: 'PetORM' = Relationship(back_populates='partner_member')

    before_soulmark_id: int = Field(foreign_key='soulmark.id', unique=True)
    before_soulmark: 'SoulmarkORM' = Relationship(
        sa_relationship_kwargs={
            'foreign_keys': '[PetPartnerMemberORM.before_soulmark_id]',
        },
    )
    after_soulmark_id: int = Field(foreign_key='soulmark.id', unique=True)
    after_soulmark: 'SoulmarkORM' = Relationship(
        back_populates='partner_member',
        sa_relationship_kwargs={
            'foreign_keys': '[PetPartnerMemberORM.after_soulmark_id]',
        },
    )
    skills: list['SkillORM'] = Relationship(
        back_populates='partner_member',
        link_model=PetPartnerMemberSkillLink,
        sa_relationship_kwargs={'order_by': 'PetPartnerMemberSkillLink.position'},
    )


class PetPartnerBase(BaseResModel):
    id: int = Field(
        primary_key=True,
        description='精灵契约/王联伙伴组合ID，对应源配置 partner.id',
    )
    name: str = Field(description='伙伴组合名称，例如“雷电传承”“沐焰莲华”')
    cost_count: int = Field(
        description='开启伙伴效果所需徽章数量；契约伙伴为整组一次性开启消耗，王联伙伴为单只精灵开启消耗'
    )
    diamond_cost: int | None = Field(
        default=None,
        description='直接消耗钻石开启单只精灵伙伴效果所需的钻石数量，仅王联伙伴支持（固定为 68），不支持钻石直开时为 null',
    )
    bitbuf: int = Field(
        description='游戏内记录玩家开启状态的位图或状态变量编号（对应源配置 bitbuf）；王联伙伴共用 4364 并按 choice 占两位，契约伙伴为各组合独立的位图编号'
    )
    choice: int = Field(
        description='游戏内开启伙伴效果协议使用的选项编号（对应源配置 choice），在王联伙伴与契约伙伴分类下各自从 1 起编号'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_partner'


class PetPartner(
    PetPartnerBase,
    BaseAPIResource,
    summary='精灵契约伙伴',
    group=ResourceGroup.PET,
):
    """精灵契约伙伴与王联伙伴组合资源，包含伙伴分类、开启所需徽章与钻石消耗、状态编号以及各成员精灵的魂印强化和技能解锁信息。"""

    category: PetPartnerCategory = Field(description='伙伴分类（王联伙伴或契约伙伴）')
    cost_item: ResourceRef['Item'] = Field(
        description='开启伙伴效果消耗的徽章道具（王联伙伴为精灵王徽章，契约伙伴为契约徽章）'
    )
    members: list[PetPartnerMember] = Field(
        description='组合内各成员精灵的伙伴强化详情列表，按游戏内展示顺序排列'
    )


class PetPartnerORM(PetPartnerBase, table=True):
    category_id: int = Field(foreign_key='pet_partner_category.id', index=True)
    category: PetPartnerCategoryORM = Relationship(
        back_populates='partners',
        sa_relationship_kwargs={'lazy': 'joined'},
    )
    cost_item_id: int = Field(foreign_key='item.id', index=True)
    cost_item: Optional['ItemORM'] = Relationship()
    members: list[PetPartnerMemberORM] = Relationship(
        back_populates='partner',
        sa_relationship_kwargs={'order_by': 'PetPartnerMemberORM.position'},
    )
