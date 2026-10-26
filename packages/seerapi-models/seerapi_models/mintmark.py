from typing import TYPE_CHECKING, ClassVar, Optional, cast

from sqlmodel import Field, Relationship, SQLModel

from seerapi_models.build_model import (
    BaseResModel,
    ConvertToORM,
)
from seerapi_models.common import ResourceRef, SixAttributes, SixAttributesORMBase

if TYPE_CHECKING:
    from .pet import Pet, PetORM
    from .skill import Skill, SkillORM


class MintmarkType(BaseResModel):
    """刻印 API 中内嵌的类型信息。"""

    id: int = Field(
        primary_key=True, description='刻印类型编号：0=能力，1=技能，3=全能'
    )
    name: str = Field(description='刻印类型名称')
    description: str = Field(description='刻印类型说明')

    @classmethod
    def resource_name(cls) -> str:
        return 'mintmark_type'


class MintmarkTypeORM(MintmarkType, table=True): ...


class SkillMintmarkLink(SQLModel, table=True):
    skill_id: int | None = Field(default=None, foreign_key='skill.id', primary_key=True)
    mintmark_id: int | None = Field(
        default=None, foreign_key='mintmark.id', primary_key=True
    )


class MintmarkMaxAttrORM(SixAttributesORMBase, table=True):
    __tablename__: ClassVar[str] = 'mintmark_max_attr'  # pyright: ignore

    mintmark_id: int = Field(primary_key=True, foreign_key='mintmark.id')

    # 两类 part 互斥，共用刻印 ID；最大属性不能同时外键关联两张 part 表。
    ability_mintmark: Optional['AbilityPartORM'] = Relationship(
        back_populates='max_attr_value',
        sa_relationship_kwargs={
            'primaryjoin': 'AbilityPartORM.mintmark_id == foreign(MintmarkMaxAttrORM.mintmark_id)',
            'uselist': False,
            'overlaps': 'max_attr_value,universal_mintmark',
        },
    )
    universal_mintmark: Optional['UniversalPartORM'] = Relationship(
        back_populates='max_attr_value',
        sa_relationship_kwargs={
            'primaryjoin': 'UniversalPartORM.mintmark_id == foreign(MintmarkMaxAttrORM.mintmark_id)',
            'uselist': False,
            'overlaps': 'ability_mintmark,max_attr_value',
        },
    )


class MintmarkBaseAttrORM(SixAttributesORMBase, table=True):
    __tablename__: ClassVar[str] = 'mintmark_base_attr'  # pyright: ignore

    mintmark_id: int = Field(
        primary_key=True, foreign_key='universal_mintmark_part.mintmark_id'
    )
    universal_mintmark: 'UniversalPartORM' = Relationship(
        back_populates='base_attr_value',
        sa_relationship_kwargs={'uselist': False},
    )


class MintmarkExtraAttrORM(SixAttributesORMBase, table=True):
    __tablename__: ClassVar[str] = 'mintmark_extra_attr'  # pyright: ignore

    mintmark_id: int = Field(
        primary_key=True, foreign_key='universal_mintmark_part.mintmark_id'
    )
    universal_mintmark: 'UniversalPartORM' = Relationship(
        back_populates='extra_attr_value',
        sa_relationship_kwargs={'uselist': False},
    )


class PetMintmarkLink(SQLModel, table=True):
    pet_id: int | None = Field(default=None, foreign_key='pet.id', primary_key=True)
    mintmark_id: int | None = Field(
        default=None, foreign_key='mintmark.id', primary_key=True
    )


class SkillMintmarkEffect(SQLModel):
    effect: int = Field(description='增幅效果ID')
    arg: int | None = Field(description='增幅效果参数')


class MintmarkBase(BaseResModel):
    name: str = Field(description='名称')
    desc: str = Field(description='刻印描述')
    rarity: int = Field(description='刻印的稀有度')


class MintmarkResRefs(SQLModel):
    type: MintmarkType = Field(description='刻印类型')
    pet: list[ResourceRef['Pet']] | None = Field(
        default=None, description='表示该刻印仅能安装在这些精灵上，null表示无精灵限制'
    )


class AbilityMintmark(MintmarkBase, MintmarkResRefs):
    max_attr_value: SixAttributes = Field(description='刻印属性值')

    @classmethod
    def resource_name(cls) -> str:
        return 'ability_mintmark'


class SkillMintmark(MintmarkBase, MintmarkResRefs):
    effect: SkillMintmarkEffect = Field(
        description='技能刻印效果，仅当刻印类型为技能刻印时有效'
    )
    skill: list[ResourceRef['Skill']] = Field(
        default_factory=list, description='该刻印所绑定的技能列表'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_mintmark'


class UniversalMintmark(MintmarkBase, MintmarkResRefs):
    mintmark_class: ResourceRef['MintmarkClassCategory'] | None = Field(
        default=None, description='刻印所属系列，当该刻印是精灵专属刻印时可能为null'
    )
    base_attr_value: SixAttributes = Field(
        description='刻印基础属性值，仅当该刻印为全能刻印时有效'
    )
    max_attr_value: SixAttributes = Field(
        description='刻印满级属性值，仅当该刻印为能力刻印或全能刻印时有效'
    )
    extra_attr_value: SixAttributes | None = Field(
        default=None,
        description='刻印隐藏属性值，仅当该刻印为全能刻印并具有隐藏属性时有效',
    )
    connect: ResourceRef['Mintmark'] | None = Field(
        default=None,
        description='关联刻印，非 null 时表示该刻印在游戏内等效于所关联的刻印',
    )
    is_hidden: bool = Field(
        default=False, description='是否为隐藏刻印，隐藏刻印不会在图鉴中显示'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'universal_mintmark'


class AbilityPartORM(SQLModel, table=True):
    __tablename__: ClassVar[str] = 'ability_mintmark_part'  # pyright: ignore

    mintmark_id: int = Field(primary_key=True, foreign_key='mintmark.id')
    mintmark: 'MintmarkORM' = Relationship(
        back_populates='ability_part',
        sa_relationship_kwargs={
            'primaryjoin': 'MintmarkORM.id == AbilityPartORM.mintmark_id',
        },
    )
    max_attr_value: 'MintmarkMaxAttrORM' = Relationship(
        back_populates='ability_mintmark',
        sa_relationship_kwargs={
            'primaryjoin': 'AbilityPartORM.mintmark_id == foreign(MintmarkMaxAttrORM.mintmark_id)',
            'uselist': False,
            'overlaps': 'max_attr_value,universal_mintmark',
        },
    )


class SkillPartORM(SQLModel, table=True):
    __tablename__: ClassVar[str] = 'skill_mintmark_part'  # pyright: ignore

    mintmark_id: int = Field(primary_key=True, foreign_key='mintmark.id')
    mintmark: 'MintmarkORM' = Relationship(
        back_populates='skill_part',
        sa_relationship_kwargs={
            'primaryjoin': 'MintmarkORM.id == SkillPartORM.mintmark_id',
        },
    )
    effect: int = Field(description='增幅效果ID')
    arg: int | None = Field(default=None, description='增幅效果参数')


class UniversalPartORM(SQLModel, table=True):
    __tablename__: ClassVar[str] = 'universal_mintmark_part'  # pyright: ignore

    mintmark_id: int = Field(primary_key=True, foreign_key='mintmark.id')
    mintmark: 'MintmarkORM' = Relationship(
        back_populates='universal_part',
        sa_relationship_kwargs={
            'foreign_keys': '[UniversalPartORM.mintmark_id]',
            'primaryjoin': 'MintmarkORM.id == UniversalPartORM.mintmark_id',
        },
    )
    mintmark_class_id: int | None = Field(default=None, foreign_key='mintmark_class.id')
    mintmark_class: Optional['MintmarkClassCategoryORM'] = Relationship(
        back_populates='mintmark',
    )
    base_attr_value: 'MintmarkBaseAttrORM' = Relationship(
        back_populates='universal_mintmark',
        sa_relationship_kwargs={'uselist': False},
    )
    max_attr_value: 'MintmarkMaxAttrORM' = Relationship(
        back_populates='universal_mintmark',
        sa_relationship_kwargs={
            'primaryjoin': 'UniversalPartORM.mintmark_id == foreign(MintmarkMaxAttrORM.mintmark_id)',
            'uselist': False,
            'overlaps': 'ability_mintmark,max_attr_value',
        },
    )
    extra_attr_value: Optional['MintmarkExtraAttrORM'] = Relationship(
        back_populates='universal_mintmark',
        sa_relationship_kwargs={'uselist': False},
    )
    is_hidden: bool = Field(
        default=False, description='是否为隐藏刻印，隐藏刻印不会在图鉴中显示'
    )
    connect_id: int | None = Field(default=None, foreign_key='mintmark.id')
    connect: Optional['MintmarkORM'] = Relationship(
        back_populates='connected_universal_parts',
        sa_relationship_kwargs={
            'foreign_keys': '[UniversalPartORM.connect_id]',
            'primaryjoin': 'UniversalPartORM.connect_id == MintmarkORM.id',
            'remote_side': 'MintmarkORM.id',
            'uselist': False,
        },
    )


class Mintmark(MintmarkBase, MintmarkResRefs, ConvertToORM['MintmarkORM']):
    effect: SkillMintmarkEffect | None = Field(
        default=None, description='技能刻印效果，仅当刻印类型为技能刻印时有效'
    )
    mintmark_class: ResourceRef['MintmarkClassCategory'] | None = Field(
        default=None, description='刻印所属系列，仅当该刻印为全能刻印时有效'
    )
    base_attr_value: SixAttributes | None = Field(
        default=None, description='刻印基础属性值，仅当该刻印为全能刻印时有效'
    )
    max_attr_value: SixAttributes | None = Field(
        default=None, description='刻印满级属性值，仅当该刻印为能力刻印或全能刻印时有效'
    )
    extra_attr_value: SixAttributes | None = Field(
        default=None,
        description='刻印隐藏属性值，仅当该刻印为全能刻印并具有隐藏属性时有效',
    )

    skill: list[ResourceRef['Skill']] | None = Field(
        default=None, description='该刻印所绑定的技能列表，仅当该刻印为技能刻印时有效'
    )
    connect: ResourceRef['Mintmark'] | None = Field(
        default=None,
        description='关联刻印，非 null 时表示该刻印在游戏内等效于所关联的刻印',
    )
    is_hidden: bool = Field(
        default=False, description='是否为隐藏刻印，隐藏刻印不会在图鉴中显示'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'mintmark'

    @classmethod
    def get_orm_model(cls) -> type['MintmarkORM']:
        return MintmarkORM

    def to_orm(self) -> 'MintmarkORM':
        part_kwargs: dict = {
            'ability_part': None,
            'skill_part': None,
            'universal_part': None,
        }
        type_id = self.type.id  # pyright: ignore[reportAttributeAccessIssue] 旧转换暂保留
        if type_id == 0:
            self = cast(AbilityMintmark, self)
            part_kwargs['ability_part'] = AbilityPartORM(
                mintmark_id=self.id,
                max_attr_value=MintmarkMaxAttrORM(
                    **self.max_attr_value.model_dump(),
                ),
            )
        elif type_id == 1:
            self = cast(SkillMintmark, self)
            part_kwargs['skill_part'] = SkillPartORM(
                mintmark_id=self.id,
                effect=self.effect.effect,
                arg=self.effect.arg,
            )
        elif type_id == 3:
            self = cast(UniversalMintmark, self)
            part_kwargs['universal_part'] = UniversalPartORM(
                mintmark_id=self.id,
                mintmark_class_id=self.mintmark_class.id
                if self.mintmark_class
                else None,
                base_attr_value=MintmarkBaseAttrORM(
                    **self.base_attr_value.model_dump(),
                ),
                max_attr_value=MintmarkMaxAttrORM(
                    **self.max_attr_value.model_dump(),
                ),
                extra_attr_value=MintmarkExtraAttrORM(
                    **self.extra_attr_value.model_dump(),
                )
                if self.extra_attr_value
                else None,
                is_hidden=self.is_hidden,
                connect_id=self.connect.id if self.connect else None,
            )

        return MintmarkORM(
            id=self.id,
            name=self.name,
            desc=self.desc,
            type_id=type_id,  # pyright: ignore[reportCallIssue] 旧转换暂保留
            rarity=self.rarity,
            **part_kwargs,
        )

    def to_detailed(self) -> 'AbilityMintmark | SkillMintmark | UniversalMintmark':
        general_args = {
            'id': self.id,
            'name': self.name,
            'desc': self.desc,
            'pet': self.pet,
            'rarity': self.rarity,
            'type': self.type,
        }
        if self.type.id == 0:  # pyright: ignore[reportAttributeAccessIssue] 旧转换暂保留
            self = cast(AbilityMintmark, self)
            return AbilityMintmark(
                **general_args,
                max_attr_value=self.max_attr_value,
            )
        elif self.type.id == 1:  # pyright: ignore[reportAttributeAccessIssue] 旧转换暂保留
            self = cast(SkillMintmark, self)
            return SkillMintmark(
                **general_args,
                effect=self.effect,
                skill=self.skill or [],
            )
        elif self.type.id == 3:  # pyright: ignore[reportAttributeAccessIssue] 旧转换暂保留
            self = cast(UniversalMintmark, self)
            return UniversalMintmark(
                **general_args,
                mintmark_class=self.mintmark_class,
                base_attr_value=self.base_attr_value,
                max_attr_value=self.max_attr_value,
                extra_attr_value=self.extra_attr_value,
            )

        raise ValueError(f'Invalid mintmark type: {self.type.id}')  # pyright: ignore[reportAttributeAccessIssue] 旧转换暂保留


class MintmarkORM(MintmarkBase, table=True):
    type_id: int = Field(foreign_key='mintmark_type.id', index=True)
    type: MintmarkTypeORM = Relationship(sa_relationship_kwargs={'lazy': 'joined'})

    ability_part: Optional['AbilityPartORM'] = Relationship(
        back_populates='mintmark',
        sa_relationship_kwargs={
            'primaryjoin': 'MintmarkORM.id == AbilityPartORM.mintmark_id',
        },
    )
    skill_part: Optional['SkillPartORM'] = Relationship(
        back_populates='mintmark',
        sa_relationship_kwargs={
            'primaryjoin': 'MintmarkORM.id == SkillPartORM.mintmark_id',
        },
    )
    universal_part: Optional['UniversalPartORM'] = Relationship(
        back_populates='mintmark',
        sa_relationship_kwargs={
            'foreign_keys': '[UniversalPartORM.mintmark_id]',
            'primaryjoin': 'MintmarkORM.id == UniversalPartORM.mintmark_id',
        },
    )
    connected_universal_parts: list['UniversalPartORM'] = Relationship(
        back_populates='connect',
        sa_relationship_kwargs={
            'foreign_keys': '[UniversalPartORM.connect_id]',
            'primaryjoin': 'MintmarkORM.id == UniversalPartORM.connect_id',
        },
    )
    pet: list['PetORM'] = Relationship(
        back_populates='exclusive_mintmark',
        link_model=PetMintmarkLink,
    )
    skill: list['SkillORM'] = Relationship(
        back_populates='mintmark',
        link_model=SkillMintmarkLink,
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'mintmark'


class MintmarkClassBase(BaseResModel):
    name: str = Field(description='名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'mintmark_class'


class MintmarkClassCategory(
    MintmarkClassBase, ConvertToORM['MintmarkClassCategoryORM']
):
    mintmark: list[ResourceRef['UniversalMintmark']] = Field(
        default_factory=list, description='刻印列表'
    )

    @classmethod
    def get_orm_model(cls) -> type['MintmarkClassCategoryORM']:
        return MintmarkClassCategoryORM

    def to_orm(self) -> 'MintmarkClassCategoryORM':
        return MintmarkClassCategoryORM(
            id=self.id,
            name=self.name,
        )


class MintmarkClassCategoryORM(MintmarkClassBase, table=True):
    mintmark: list['UniversalPartORM'] = Relationship(
        back_populates='mintmark_class',
    )
