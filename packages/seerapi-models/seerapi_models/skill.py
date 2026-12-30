from typing import TYPE_CHECKING, ClassVar, Optional

from sqlmodel import JSON, Field, Relationship, SQLModel

from seerapi_models.core.api import BaseAPIResource, ResourceGroup

from .build_model import BaseResModel
from .common import ResourceRef, SkillEffectInUse, SkillEffectInUseORM

if TYPE_CHECKING:
    from .element_type import TypeCombination, TypeCombinationORM
    from .items import FactorORM
    from .mintmark import MintmarkORM
    from .pet import (
        Pet,
        PetAdvance,
        PetAdvanceORM,
        PetPartner,
        PetPartnerMemberORM,
        SkillInPetORM,
    )


class SkillEffectLink(SQLModel, table=True):
    """技能效果链接表"""

    skill_id: int | None = Field(default=None, foreign_key='skill.id', primary_key=True)
    effect_in_use_id: int | None = Field(
        default=None, foreign_key='skill_effect_in_use.id', primary_key=True
    )


class SkillFriendSkillEffectLink(SQLModel, table=True):
    """伙伴系统强化技能效果链接表"""

    skill_id: int | None = Field(default=None, foreign_key='skill.id', primary_key=True)
    effect_in_use_id: int | None = Field(
        default=None, foreign_key='skill_effect_in_use.id', primary_key=True
    )


class SkillEffectTypeTagLink(SQLModel, table=True):
    effect_id: int | None = Field(
        default=None, foreign_key='skill_effect_type.id', primary_key=True
    )
    tag_id: int | None = Field(
        default=None,
        foreign_key='skill_effect_type_tag.id',
        primary_key=True,
        index=True,
    )


class SkillEffectParam(BaseResModel):
    """技能效果参数类型定义，提供参数值到展示文本的映射表。"""

    infos: list[str] | None = Field(
        default=None,
        description='参数值到描述文本的映射列表（按从 0 开始的参数值索引），无需映射表时为 null',
        sa_type=JSON,
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_effect_param'


class SkillEffectParamORM(SkillEffectParam, table=True):
    param_in_types: list['SkillEffectParamInTypeORM'] = Relationship(
        back_populates='param',
        sa_relationship_kwargs={'passive_deletes': 'all'},
    )


class SkillEffectParamInTypeBase(SQLModel):
    position: int = Field(description='参数在效果参数列表中的位置索引，从 0 开始')


class SkillEffectParamInType(SkillEffectParamInTypeBase):
    """技能效果类型在指定参数位置上使用的参数类型信息。"""

    param: SkillEffectParam = Field(description='参数类型信息')


class SkillEffectParamInTypeORM(SkillEffectParamInTypeBase, table=True):
    """一个技能效果在指定参数位置使用的参数类型。"""

    __tablename__: ClassVar[str] = 'skill_effect_param_in_type'  # pyright: ignore

    effect_id: int = Field(
        primary_key=True, foreign_key='skill_effect_type.id', ondelete='CASCADE'
    )
    position: int = Field(primary_key=True, description='参数位置')
    param_id: int = Field(
        foreign_key='skill_effect_param.id', index=True, ondelete='RESTRICT'
    )
    param: 'SkillEffectParamORM' = Relationship(back_populates='param_in_types')
    effect: 'SkillEffectTypeORM' = Relationship(back_populates='params')


class SkillEffectTypeBase(BaseResModel):
    """描述一条技能效果类型"""

    args_num: int = Field(description='参数数量')
    info: str = Field(description='效果描述')
    info_formatting_adjustment: str | None = Field(
        default=None,
        description='效果描述的「可格式化版本」，用于呈现 Unity 端中的多行描述形式，无此格式文本时为 null',
    )
    analyze_info: str = Field(description='新版 Unity 端采用的格式化技能效果描述文本')
    pve_effective: bool = Field(description='该效果是否 PVE 生效')

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_effect_type'


class SkillEffectType(
    SkillEffectTypeBase,
    BaseAPIResource,
    summary='技能效果类型',
    group=ResourceGroup.SKILL,
):
    """技能附加效果类型定义，描述效果文案模板、参数类型、标签、PVE 生效情况及使用该效果的技能列表。"""

    params: list[SkillEffectParamInType] | None = Field(
        default=None,
        description='参数类型列表，描述参数类型和参数位置，无特殊参数类型映射时为 null',
    )
    skills: list[ResourceRef['Skill']] = Field(description='使用该效果的技能列表')
    tags: list['SkillEffectTypeTag'] = Field(description='标签列表')


class SkillEffectTypeORM(SkillEffectTypeBase, table=True):
    params: list['SkillEffectParamInTypeORM'] = Relationship(
        back_populates='effect',
        sa_relationship_kwargs={
            'order_by': 'SkillEffectParamInTypeORM.position',
            'cascade': 'all, delete-orphan',
            'passive_deletes': True,
        },
    )
    tags: list['SkillEffectTypeTagORM'] = Relationship(
        back_populates='effects',
        link_model=SkillEffectTypeTagLink,
        sa_relationship_kwargs={'order_by': 'SkillEffectTypeTagORM.id'},
    )
    usages: list['SkillEffectInUseORM'] = Relationship(
        back_populates='effect',
        sa_relationship_kwargs={'order_by': 'SkillEffectInUseORM.id'},
    )


class SkillCategory(BaseResModel):
    """技能 API 中内嵌的分类信息。"""

    id: int = Field(
        primary_key=True,
        description='技能分类编号（不连续，跳过 3）：1=物理攻击，2=特殊攻击，4=属性技能',
    )
    name: str = Field(description='技能分类名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_category'


class SkillCategoryORM(SkillCategory, table=True):
    pass


class SkillHideEffect(BaseResModel):
    """技能 API 中内嵌的隐藏效果。"""

    id: int = Field(
        primary_key=True,
        description='技能隐藏效果编号（1–9），由 SeerAPI 将源配置中多个独立隐藏效果字段归并编号生成（游戏内不存在）',
    )
    name: str = Field(description='技能隐藏效果名称')
    description: str = Field(description='技能隐藏效果描述')

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_hide_effect'


class SkillHideEffectORM(SkillHideEffect, table=True):
    """随数据库发布的隐藏效果字典，不作为独立 API 资源输出。"""


class SkillEffectTypeTag(BaseResModel):
    """技能效果类型 API 中内嵌的效果分类标签。"""

    id: int = Field(
        primary_key=True,
        description='技能效果标签ID，由 SeerAPI 对标签名 UTF-8 字节计算 CRC16 生成（游戏内不存在，不连续）',
    )
    name: str = Field(description='标签名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_effect_type_tag'


class SkillEffectTypeTagORM(SkillEffectTypeTag, table=True):
    effects: list['SkillEffectTypeORM'] = Relationship(
        back_populates='tags', link_model=SkillEffectTypeTagLink
    )


class SkillBase(BaseResModel):
    name: str = Field(description='技能名称')
    power: int = Field(description='技能威力')
    max_pp: int = Field(description='技能最大PP')
    accuracy: int = Field(description='技能命中率（百分数整数，通常为 0–100）')
    crit_rate: float | None = Field(
        description='技能暴击率（百分数，由游戏源数据 1/16 步长换算得出），无法暴击的技能为 null（例如属性技能）'
    )
    priority: int = Field(
        description='技能先制等级（数值越大越先出手，普通技能为 0，负值为后手）'
    )
    must_hit: bool = Field(description='技能是否必定命中')
    atk_num: int = Field(
        default=1, description='组队对战中技能可作用目标数量，默认为 1'
    )
    info: str | None = Field(default=None, description='技能描述文本，无描述时为 null')

    @classmethod
    def resource_name(cls) -> str:
        return 'skill'


class Skill(
    SkillBase,
    BaseAPIResource,
    summary='技能',
    group=ResourceGroup.SKILL,
):
    """精灵技能资源，包含威力、PP、命中、先制、属性、内嵌分类与隐藏效果、技能效果及可学习精灵列表。"""

    hide_effect: SkillHideEffect | None = Field(
        default=None,
        description='技能隐藏效果，每个技能最多一个，null表示没有隐藏效果',
    )
    category: SkillCategory = Field(description='技能分类')
    type: ResourceRef['TypeCombination'] = Field(description='技能属性')
    learned_by_pets: list[ResourceRef['Pet']] = Field(
        description='可学习该技能的精灵列表'
    )
    skill_effects: list[SkillEffectInUse] = Field(description='技能效果列表')
    friend_skill_effects: list[SkillEffectInUse] = Field(
        description='旧版伙伴系统强化后的技能效果',
    )
    advance: ResourceRef['PetAdvance'] | None = Field(
        default=None,
        description='技能觉醒信息，仅在该技能是通过神谕觉醒开启的技能时有效，否则为 null',
    )
    partner: ResourceRef['PetPartner'] | None = Field(
        default=None,
        description='关联的精灵契约/王联伙伴组合，仅在该技能是通过伙伴系统解锁或强化的技能时有效，否则为 null',
    )


class SkillORM(SkillBase, table=True):
    hide_effect_id: int | None = Field(
        default=None, foreign_key='skill_hide_effect.id', index=True
    )
    hide_effect: Optional['SkillHideEffectORM'] = Relationship(
        sa_relationship_kwargs={'lazy': 'joined'},
    )

    factors: list['FactorORM'] = Relationship(back_populates='skill')
    category_id: int = Field(foreign_key='skill_category.id', index=True)
    category: SkillCategoryORM = Relationship(sa_relationship_kwargs={'lazy': 'joined'})
    type_id: int = Field(foreign_key='element_type_combination.id')
    type: 'TypeCombinationORM' = Relationship(
        back_populates='skills',
    )
    mintmarks: list['MintmarkORM'] = Relationship(
        back_populates='skills',
        sa_relationship_kwargs={
            'secondary': 'skillmintmarklink',
        },
    )
    skill_effects: list[SkillEffectInUseORM] = Relationship(
        back_populates='skills',
        link_model=SkillEffectLink,
        sa_relationship_kwargs={'order_by': 'SkillEffectInUseORM.id'},
    )
    friend_skill_effects: list[SkillEffectInUseORM] = Relationship(
        back_populates='friend_skills',
        link_model=SkillFriendSkillEffectLink,
        sa_relationship_kwargs={'order_by': 'SkillEffectInUseORM.id'},
    )
    pet_links: list['SkillInPetORM'] = Relationship(
        back_populates='skill',
        sa_relationship_kwargs={
            'order_by': '[SkillInPetORM.pet_id, SkillInPetORM.skill_id]',
        },
    )

    advance_id: int | None = Field(default=None, foreign_key='pet_advance.id')
    advance: Optional['PetAdvanceORM'] = Relationship(back_populates='skills')
    partner_member: Optional['PetPartnerMemberORM'] = Relationship(
        back_populates='skills',
        sa_relationship_kwargs={
            'secondary': 'pet_partner_member_skill_link',
            'uselist': False,
        },
    )
