from typing import TYPE_CHECKING, ClassVar, Optional

from sqlmodel import Field, Relationship, SQLModel

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef, SixAttributes, SixAttributesORMBase
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField

if TYPE_CHECKING:
    from .pet import Pet, PetORM
    from .skill import Skill, SkillORM


class MintmarkType(BaseResModel):
    """刻印 API 中内嵌的类型信息。"""

    id: int = Field(
        primary_key=True,
        description='刻印类型编号（不连续，跳过 2）：0=能力，1=技能，3=全能',
    )
    name: str = Field(description='刻印类型名称')
    description: str = Field(description='刻印类型说明')

    @classmethod
    def resource_name(cls) -> str:
        return 'mintmark_type'


class MintmarkTypeORM(MintmarkType, table=True):
    pass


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
            'primaryjoin': 'AbilityPartORM.id == foreign(MintmarkMaxAttrORM.mintmark_id)',
            'uselist': False,
            'overlaps': 'max_attr_value,universal_mintmark',
        },
    )
    universal_mintmark: Optional['UniversalPartORM'] = Relationship(
        back_populates='max_attr_value',
        sa_relationship_kwargs={
            'primaryjoin': 'UniversalPartORM.id == foreign(MintmarkMaxAttrORM.mintmark_id)',
            'uselist': False,
            'overlaps': 'ability_mintmark,max_attr_value',
        },
    )


class MintmarkBaseAttrORM(SixAttributesORMBase, table=True):
    __tablename__: ClassVar[str] = 'mintmark_base_attr'  # pyright: ignore

    mintmark_id: int = Field(primary_key=True, foreign_key='universal_mintmark_part.id')
    universal_mintmark: 'UniversalPartORM' = Relationship(
        back_populates='base_attr_value',
        sa_relationship_kwargs={'uselist': False},
    )


class MintmarkExtraAttrORM(SixAttributesORMBase, table=True):
    __tablename__: ClassVar[str] = 'mintmark_extra_attr'  # pyright: ignore

    mintmark_id: int = Field(primary_key=True, foreign_key='universal_mintmark_part.id')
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
    """技能刻印绑定的技能增幅效果配置。"""

    effect: int = Field(description='技能增幅效果ID')
    arg: int | None = Field(description='技能增幅效果参数，无附加参数时为 null')


class MintmarkBase(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.MINTMARK_ICON.template(),
        description='刻印图标相对路径',
    )
    swf_icon_path: str | None = AssetPathField(
        template='resource/countermark/icon/{id}.swf',
        platform='flash',
        description='刻印图标 SWF 相对路径',
    )
    name: str = Field(description='刻印名称')
    desc: str = Field(description='刻印描述')
    rarity: int = Field(description='刻印稀有度星级（1–5，数值越高越稀有）')


class MintmarkResRefs(SQLModel):
    type: MintmarkType = Field(description='刻印类型')
    pets: list[ResourceRef['Pet']] | None = Field(
        default=None, description='表示该刻印仅能安装在这些精灵上，null表示无精灵限制'
    )


class AbilityMintmark(
    MintmarkBase,
    BaseAPIResource,
    MintmarkResRefs,
    summary='能力刻印',
    group=ResourceGroup.MINTMARK,
):
    """能力刻印资源，提供满级六维属性加成（`max_attr_value`）。"""

    max_attr_value: SixAttributes = Field(description='刻印属性值')

    @classmethod
    def resource_name(cls) -> str:
        return 'ability_mintmark'


class SkillMintmark(
    MintmarkBase,
    BaseAPIResource,
    MintmarkResRefs,
    summary='技能刻印',
    group=ResourceGroup.MINTMARK,
):
    """技能刻印资源，提供特定技能的增幅效果（`effect`）与绑定技能列表（`skills`）。"""

    effect: SkillMintmarkEffect = Field(description='技能刻印增幅效果')
    skills: list[ResourceRef['Skill']] = Field(description='该刻印所绑定的技能列表')

    @classmethod
    def resource_name(cls) -> str:
        return 'skill_mintmark'


class UniversalMintmark(
    MintmarkBase,
    BaseAPIResource,
    MintmarkResRefs,
    summary='全能刻印',
    group=ResourceGroup.MINTMARK,
):
    """全能刻印资源，包含基础/满级/隐藏属性、所属系列、关联刻印及隐藏标记。"""

    mintmark_class: Optional['MintmarkClassCategory'] = Field(
        default=None, description='刻印所属系列，当该刻印是精灵专属刻印时可能为null'
    )
    base_attr_value: SixAttributes = Field(description='刻印基础属性值')
    max_attr_value: SixAttributes = Field(description='刻印满级属性值')
    extra_attr_value: SixAttributes | None = Field(
        default=None,
        description='刻印隐藏属性值，具有隐藏属性时有效，否则为 null',
    )
    connect: ResourceRef['Mintmark'] | None = Field(
        default=None,
        description='关联刻印，非 null 时表示该刻印在游戏内等效于所关联的刻印，无等效关联时为 null',
    )
    is_hidden: bool = Field(
        default=False, description='是否为隐藏刻印，隐藏刻印不会在图鉴中显示'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'universal_mintmark'


class AbilityPartORM(SQLModel, table=True):
    __tablename__: ClassVar[str] = 'ability_mintmark_part'  # pyright: ignore

    id: int = Field(primary_key=True, foreign_key='mintmark.id')
    mintmark: 'MintmarkORM' = Relationship(
        back_populates='ability_part',
        sa_relationship_kwargs={
            'primaryjoin': 'MintmarkORM.id == AbilityPartORM.id',
        },
    )
    max_attr_value: 'MintmarkMaxAttrORM' = Relationship(
        back_populates='ability_mintmark',
        sa_relationship_kwargs={
            'primaryjoin': 'AbilityPartORM.id == foreign(MintmarkMaxAttrORM.mintmark_id)',
            'uselist': False,
            'overlaps': 'max_attr_value,universal_mintmark',
        },
    )


class SkillPartORM(SQLModel, table=True):
    __tablename__: ClassVar[str] = 'skill_mintmark_part'  # pyright: ignore

    id: int = Field(primary_key=True, foreign_key='mintmark.id')
    mintmark: 'MintmarkORM' = Relationship(
        back_populates='skill_part',
        sa_relationship_kwargs={
            'primaryjoin': 'MintmarkORM.id == SkillPartORM.id',
        },
    )
    effect: int = Field(description='增幅效果ID')
    arg: int | None = Field(default=None, description='增幅效果参数')


class UniversalPartORM(SQLModel, table=True):
    __tablename__: ClassVar[str] = 'universal_mintmark_part'  # pyright: ignore

    id: int = Field(primary_key=True, foreign_key='mintmark.id')
    mintmark: 'MintmarkORM' = Relationship(
        back_populates='universal_part',
        sa_relationship_kwargs={
            'foreign_keys': '[UniversalPartORM.id]',
            'primaryjoin': 'MintmarkORM.id == UniversalPartORM.id',
        },
    )
    mintmark_class_id: int | None = Field(
        default=None, foreign_key='mintmark_class.id', index=True
    )
    mintmark_class: Optional['MintmarkClassCategoryORM'] = Relationship(
        back_populates='mintmarks',
    )
    base_attr_value: 'MintmarkBaseAttrORM' = Relationship(
        back_populates='universal_mintmark',
        sa_relationship_kwargs={'uselist': False},
    )
    max_attr_value: 'MintmarkMaxAttrORM' = Relationship(
        back_populates='universal_mintmark',
        sa_relationship_kwargs={
            'primaryjoin': 'UniversalPartORM.id == foreign(MintmarkMaxAttrORM.mintmark_id)',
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


class Mintmark(
    MintmarkBase,
    BaseAPIResource,
    MintmarkResRefs,
    summary='刻印',
    group=ResourceGroup.MINTMARK,
):
    """刻印汇总资源，同时包含能力刻印、技能刻印与全能刻印数据，可通过内嵌的 `type` 字段区分。

    如需按刻印类型获取更严格的字段结构，可使用 `ability_mintmark`、`skill_mintmark` 或 `universal_mintmark` 端点。
    """

    effect: SkillMintmarkEffect | None = Field(
        default=None,
        description='技能刻印效果，仅当刻印类型为技能刻印时有效，否则为 null',
    )
    mintmark_class: Optional['MintmarkClassCategory'] = Field(
        default=None,
        description='刻印所属系列，仅当该刻印为全能刻印且归属系列时有效，否则为 null',
    )
    base_attr_value: SixAttributes | None = Field(
        default=None,
        description='刻印基础属性值，仅当该刻印为全能刻印时有效，否则为 null',
    )
    max_attr_value: SixAttributes | None = Field(
        default=None,
        description='刻印满级属性值，仅当该刻印为能力刻印或全能刻印时有效，否则为 null',
    )
    extra_attr_value: SixAttributes | None = Field(
        default=None,
        description='刻印隐藏属性值，仅当该刻印为全能刻印并具有隐藏属性时有效，否则为 null',
    )

    skills: list[ResourceRef['Skill']] | None = Field(
        default=None,
        description='该刻印所绑定的技能列表，仅当该刻印为技能刻印时有效，否则为 null',
    )
    connect: ResourceRef['Mintmark'] | None = Field(
        default=None,
        description='关联刻印，非 null 时表示该刻印在游戏内等效于所关联的刻印，无等效关联时为 null',
    )
    is_hidden: bool = Field(
        default=False, description='是否为隐藏刻印，隐藏刻印不会在图鉴中显示'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'mintmark'


class MintmarkORM(MintmarkBase, table=True):
    type_id: int = Field(foreign_key='mintmark_type.id', index=True)
    type: MintmarkTypeORM = Relationship(sa_relationship_kwargs={'lazy': 'joined'})

    ability_part: Optional['AbilityPartORM'] = Relationship(
        back_populates='mintmark',
        sa_relationship_kwargs={
            'primaryjoin': 'MintmarkORM.id == AbilityPartORM.id',
        },
    )
    skill_part: Optional['SkillPartORM'] = Relationship(
        back_populates='mintmark',
        sa_relationship_kwargs={
            'primaryjoin': 'MintmarkORM.id == SkillPartORM.id',
        },
    )
    universal_part: Optional['UniversalPartORM'] = Relationship(
        back_populates='mintmark',
        sa_relationship_kwargs={
            'foreign_keys': '[UniversalPartORM.id]',
            'primaryjoin': 'MintmarkORM.id == UniversalPartORM.id',
        },
    )
    connected_universal_parts: list['UniversalPartORM'] = Relationship(
        back_populates='connect',
        sa_relationship_kwargs={
            'foreign_keys': '[UniversalPartORM.connect_id]',
            'primaryjoin': 'MintmarkORM.id == UniversalPartORM.connect_id',
        },
    )
    pets: list['PetORM'] = Relationship(
        back_populates='exclusive_mintmarks',
        link_model=PetMintmarkLink,
        sa_relationship_kwargs={'order_by': 'PetORM.id'},
    )
    skills: list['SkillORM'] = Relationship(
        back_populates='mintmarks',
        link_model=SkillMintmarkLink,
        sa_relationship_kwargs={'order_by': 'SkillORM.id'},
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'mintmark'


class MintmarkClassCategoryBase(BaseResModel):
    name: str = Field(description='刻印系列名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'mintmark_class'


class MintmarkClassCategory(
    MintmarkClassCategoryBase,
    BaseAPIResource,
    summary='刻印系列',
    group=ResourceGroup.MINTMARK,
):
    """全能刻印系列分类，例如圣战系列、V8系列等。"""


class MintmarkClassCategoryORM(MintmarkClassCategoryBase, table=True):
    mintmarks: list['UniversalPartORM'] = Relationship(
        back_populates='mintmark_class',
    )
