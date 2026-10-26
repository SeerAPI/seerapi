from typing import TYPE_CHECKING, ClassVar, Optional

from sqlmodel import JSON, Field, Relationship, SQLModel

from .build_model import (
    BaseResModel,
    ConvertToORM,
)
from .common import ResourceRef, SkillEffectInUse, SkillEffectInUseORM

if TYPE_CHECKING:
    from .element_type import TypeCombination, TypeCombinationORM
    from .items import FactorORM
    from .mintmark import MintmarkORM
    from .pet import Pet, PetAdvance, PetAdvanceORM, SkillInPetORM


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
        default=None, foreign_key='skill_effect_type_tag.id', primary_key=True
    )


class SkillEffectParam(BaseResModel, ConvertToORM['SkillEffectParamORM']):
    infos: list[str] | None = Field(
        default=None,
        description='参数类型描述列表',
        sa_type=JSON,
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_effect_param'

    @classmethod
    def get_orm_model(cls) -> type['SkillEffectParamORM']:
        return SkillEffectParamORM

    def to_orm(self) -> 'SkillEffectParamORM':
        return SkillEffectParamORM(
            id=self.id,
            infos=self.infos,
        )


class SkillEffectParamORM(SkillEffectParam, table=True):
    in_type: list['SkillEffectParamInTypeORM'] = Relationship(
        back_populates='param',
        sa_relationship_kwargs={'passive_deletes': 'all'},
    )


class SkillEffectParamInTypeBase(SQLModel):
    position: int = Field(description='参数位置')


class SkillEffectParamInType(
    SkillEffectParamInTypeBase, ConvertToORM['SkillEffectParamInTypeORM']
):
    param: ResourceRef[SkillEffectParam] = Field(description='参数类型引用')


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
    param: 'SkillEffectParamORM' = Relationship(back_populates='in_type')
    effect: 'SkillEffectTypeORM' = Relationship(back_populates='param')


class SkillEffectTypeBase(BaseResModel):
    """描述一条技能效果类型"""

    args_num: int = Field(description='参数数量')
    info: str = Field(description='效果描述')
    info_formatting_adjustment: str | None = Field(
        default=None,
        description='效果描述的"可格式化版本"，用于呈现Unity端中的多行描述形式',
    )
    analyze_info: str = Field(description='新版 Unity 端采用的格式化技能效果描述文本')
    pve_effective: bool = Field(description='该效果是否PVE生效')

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_effect_type'


class SkillEffectType(SkillEffectTypeBase, ConvertToORM['SkillEffectTypeORM']):
    param: list[SkillEffectParamInType] | None = Field(
        default=None, description='参数类型列表，描述参数类型和参数位置'
    )
    skill: list[ResourceRef['Skill']] = Field(
        default_factory=list, description='使用该效果的技能列表'
    )
    tag: list[ResourceRef['SkillEffectTypeTag']] = Field(
        default_factory=list, description='标签列表'
    )

    @classmethod
    def get_orm_model(cls) -> type['SkillEffectTypeORM']:
        return SkillEffectTypeORM

    def to_orm(self) -> 'SkillEffectTypeORM':
        return SkillEffectTypeORM(
            id=self.id,
            args_num=self.args_num,
            info=self.info,
            pve_effective=self.pve_effective,
            info_formatting_adjustment=self.info_formatting_adjustment,
            analyze_info=self.analyze_info,
        )


class SkillEffectTypeORM(SkillEffectTypeBase, table=True):
    param: list['SkillEffectParamInTypeORM'] = Relationship(
        back_populates='effect',
        sa_relationship_kwargs={
            'order_by': 'SkillEffectParamInTypeORM.position',
            'cascade': 'all, delete-orphan',
            'passive_deletes': True,
        },
    )
    tag: list['SkillEffectTypeTagORM'] = Relationship(
        back_populates='effect', link_model=SkillEffectTypeTagLink
    )
    in_use: list['SkillEffectInUseORM'] = Relationship(back_populates='effect')


class SkillCategory(BaseResModel):
    """技能 API 中内嵌的分类信息。"""

    name: str = Field(description='技能分类名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_category'


class SkillCategoryORM(SkillCategory, table=True): ...


class SkillHideEffect(BaseResModel):
    """技能 API 中内嵌的隐藏效果。"""

    name: str = Field(description='技能隐藏效果名称')
    description: str = Field(description='技能隐藏效果描述')

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_hide_effect'


class SkillHideEffectORM(SkillHideEffect, table=True):
    """随数据库发布的隐藏效果字典，不作为独立 API 资源输出。"""


class SkillEffectTypeTagBase(BaseResModel):
    name: str = Field(description='标签名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_effect_type_tag'


class SkillEffectTypeTag(SkillEffectTypeTagBase, ConvertToORM['SkillEffectTypeTagORM']):
    effect: list[ResourceRef['SkillEffectType']] = Field(
        default_factory=list, description='技能效果类型列表'
    )

    @classmethod
    def get_orm_model(cls) -> type['SkillEffectTypeTagORM']:
        return SkillEffectTypeTagORM

    def to_orm(self) -> 'SkillEffectTypeTagORM':
        return SkillEffectTypeTagORM(id=self.id, name=self.name)


class SkillEffectTypeTagORM(SkillEffectTypeTagBase, table=True):
    effect: list['SkillEffectTypeORM'] = Relationship(
        back_populates='tag', link_model=SkillEffectTypeTagLink
    )


class SkillBase(BaseResModel):
    name: str = Field(description='技能名称')
    power: int = Field(description='技能威力')
    max_pp: int = Field(description='技能最大PP')
    accuracy: int = Field(description='技能命中率')
    crit_rate: float | None = Field(
        description='技能暴击率, 该技能无法暴击时为null（例如属性技能）'
    )
    priority: int = Field(description='技能优先级')
    must_hit: bool = Field(description='技能是否必定命中')
    atk_num: int = Field(default=1, description='组队对战中技能可作用目标数量，默认为1')
    info: str | None = Field(default=None, description='技能描述')

    @classmethod
    def resource_name(cls) -> str:
        return 'skill'


class Skill(SkillBase, ConvertToORM['SkillORM']):
    hide_effect: SkillHideEffect | None = Field(
        default=None,
        description='技能隐藏效果，每个技能最多一个，null表示没有隐藏效果',
    )
    category: SkillCategory = Field(description='技能分类')
    type: ResourceRef['TypeCombination'] = Field(description='技能属性')
    learned_by_pet: list[ResourceRef['Pet']] = Field(
        default_factory=list, description='可学习该技能的精灵列表'
    )
    skill_effect: list[SkillEffectInUse] = Field(
        default_factory=list, description='技能效果列表'
    )
    friend_skill_effect: list[SkillEffectInUse] = Field(
        default_factory=list,
        description='旧版伙伴系统强化后的技能效果',
    )
    advance: ResourceRef['PetAdvance'] | None = Field(
        default=None,
        description='技能觉醒信息，仅在该技能是通过神谕觉醒开启的技能时生效',
    )

    @classmethod
    def get_orm_model(cls) -> 'type[SkillORM]':
        return SkillORM

    def to_orm(self) -> 'SkillORM':
        return SkillORM(
            id=self.id,
            name=self.name,
            power=self.power,
            max_pp=self.max_pp,
            accuracy=self.accuracy,
            crit_rate=self.crit_rate,
            priority=self.priority,
            must_hit=self.must_hit,
            info=self.info,
            category_id=self.category.id,  # pyright: ignore[reportAttributeAccessIssue] 旧转换暂保留
            type_id=self.type.id,
            hide_effect_id=self.hide_effect.id if self.hide_effect else None,  # pyright: ignore[reportCallIssue, reportAttributeAccessIssue] 旧转换暂保留
            atk_num=self.atk_num,
            advance_id=self.advance.id if self.advance else None,
        )


class SkillORM(SkillBase, table=True):
    hide_effect_id: int | None = Field(
        default=None, foreign_key='skill_hide_effect.id', index=True
    )
    hide_effect: Optional['SkillHideEffectORM'] = Relationship(
        sa_relationship_kwargs={'lazy': 'joined'},
    )

    factor: list['FactorORM'] = Relationship(back_populates='skill')
    category_id: int = Field(foreign_key='skill_category.id', index=True)
    category: SkillCategoryORM = Relationship(sa_relationship_kwargs={'lazy': 'joined'})
    type_id: int = Field(foreign_key='element_type_combination.id')
    type: 'TypeCombinationORM' = Relationship(
        back_populates='skill',
    )
    mintmark: list['MintmarkORM'] = Relationship(
        back_populates='skill',
        sa_relationship_kwargs={
            'secondary': 'skillmintmarklink',
        },
    )
    skill_effect: list[SkillEffectInUseORM] = Relationship(
        back_populates='skill', link_model=SkillEffectLink
    )
    friend_skill_effect: list[SkillEffectInUseORM] = Relationship(
        back_populates='friend_skill', link_model=SkillFriendSkillEffectLink
    )
    pet_links: list['SkillInPetORM'] = Relationship(
        back_populates='skill',
    )

    advance_id: int | None = Field(default=None, foreign_key='pet_advance.id')
    advance: Optional['PetAdvanceORM'] = Relationship(back_populates='skill')
