from typing import TYPE_CHECKING, ClassVar, Optional, Self

from sqlmodel import Field, Relationship, SQLModel

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.common import (
    EidEffectInUse,
    EidEffectInUseORM,
    ResourceRef,
    SixAttributes,
    SixAttributesORMBase,
)
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField
from seerapi_models.items._common import Item, ItemORM

if TYPE_CHECKING:
    from seerapi_models.pet import Pet, PetORM


class SuitBonusAttrORM(SixAttributesORMBase, table=True):
    __tablename__: ClassVar[str] = 'suit_bonus_attr'  # pyright: ignore

    bonus_id: int = Field(primary_key=True, foreign_key='suit_bonus.id')
    suit_bonus: 'SuitBonusORM' = Relationship(
        back_populates='attribute',
    )


class EquipBonusAttrORM(SixAttributesORMBase, table=True):
    __tablename__: ClassVar[str] = 'equip_bonus_attr'  # pyright: ignore

    bonus_id: int = Field(primary_key=True, foreign_key='equip_bonus.id')
    equip_bonus: 'EquipBonusORM' = Relationship(
        back_populates='attribute',
    )


class PkAttribute(SQLModel):
    """装备PK加成（战队保卫战等远古活动使用）"""

    pk_hp: int = Field(description='装备提供的血量加成')
    pk_atk: int = Field(description='装备提供的攻击力加成')
    pk_fire_range: int = Field(description='装备提供的射击范围加成')


class OtherAttribute(SQLModel):
    """装备部件提供的命中、闪避与暴击百分比加成。"""

    hit_rate: int = Field(default=0, description='命中百分比加成（%）')
    dodge_rate: int = Field(default=0, description='自身闪避百分比加成（%）')
    crit_rate: int = Field(default=0, description='暴击百分比加成（%）')

    @classmethod
    def from_list(cls, other_attr_args: list[int]) -> Self:
        return cls(
            hit_rate=other_attr_args[0],
            dodge_rate=other_attr_args[1],
            crit_rate=other_attr_args[2],
        )


class PetSuitLink(SQLModel, table=True):
    pet_id: int | None = Field(default=None, foreign_key='pet.id', primary_key=True)
    suit_id: int | None = Field(
        default=None, foreign_key='suit_bonus.id', primary_key=True
    )


class EquipEffect(SQLModel):
    newse_id: int | None = Field(
        default=None,
        description='装备部件或套装的特性ID（对应源配置 NewSeId），部分装备部件或套装使用该字段表示效果，不使用时为 null',
    )
    eid_effect: EidEffectInUse | None = Field(
        default=None,
        description='装备部件或套装的 EID 效果，部分装备部件或套装使用该字段表示效果，不使用时为 null',
    )


class EquipBonusBase(SQLModel):
    desc: str = Field(description='部件描述')


class EquipBonus(EquipBonusBase, EquipEffect):
    """装备部件的能力加成详情，包含属性加成、命中/闪避/暴击加成及特效。"""

    attribute: SixAttributes | None = Field(
        default=None, description='属性加成，仅在部件有属性加成时有效，否则为 null'
    )
    other_attribute: OtherAttribute | None = Field(
        default=None,
        description='其他属性加成，仅在部件有命中/闪避/暴击加成时有效，否则为 null',
    )


class EquipBonusORM(EquipBonusBase, table=True):
    __tablename__: ClassVar[str] = 'equip_bonus'  # pyright: ignore
    id: int | None = Field(default=None, primary_key=True, exclude=True)

    equip: 'EquipORM' = Relationship(
        back_populates='bonus',
    )

    effect_in_use_id: int | None = Field(foreign_key='eid_effect_in_use.id')
    effect_in_use: Optional['EidEffectInUseORM'] = Relationship(
        back_populates='equip_bonus',
    )
    newse_id: int | None = Field(default=None)
    attribute: Optional['EquipBonusAttrORM'] = Relationship(
        back_populates='equip_bonus',
    )

    hit_rate: int | None = Field(default=None)
    dodge_rate: int | None = Field(default=None)
    crit_rate: int | None = Field(default=None)


class SuitBonusBase(BaseResModel):
    id: int = Field(
        description='套装效果ID',
        primary_key=True,
        foreign_key='suit.id',
    )
    desc: str = Field(description='套装描述')

    @classmethod
    def resource_name(cls) -> str:
        return 'suit_bonus'


class SuitBonus(SuitBonusBase, EquipEffect):
    """套装穿戴齐全后的能力加成详情，包含生效精灵限制、属性加成及特效。"""

    effective_pets: list[ResourceRef['Pet']] | None = Field(
        default=None,
        description='表示套装效果仅在这些精灵上生效，null 表示对所有精灵都生效',
    )
    attribute: SixAttributes | None = Field(
        default=None, description='属性加成，仅在套装效果为属性加成时有效，否则为 null'
    )


class SuitBonusORM(SuitBonusBase, table=True):
    suit: 'SuitORM' = Relationship(
        back_populates='bonus',
    )

    newse_id: int | None = Field(default=None)
    effect_in_use_id: int | None = Field(
        default=None, foreign_key='eid_effect_in_use.id'
    )
    effect_in_use: Optional['EidEffectInUseORM'] = Relationship(
        back_populates='suit_bonus',
    )
    attribute: Optional['SuitBonusAttrORM'] = Relationship(
        back_populates='suit_bonus',
    )

    effective_pets: list['PetORM'] = Relationship(
        back_populates='exclusive_suit_bonuses',
        link_model=PetSuitLink,
        sa_relationship_kwargs={'order_by': 'PetORM.id'},
    )


class SuitBase(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.SUIT_ICON.template(),
        description='套装图标相对路径',
    )
    swf_icon_path: str | None = AssetPathField(
        template='resource/item/cloth/suitIcon/{id}.swf',
        platform='flash',
        description='套装图标 SWF 相对路径',
    )
    name: str = Field(description='套装名称')
    transform: bool = Field(description='是否可变形')
    tran_speed: float | None = Field(
        default=None, description='变形速度，仅当该套装可变形时有效，否则为 null'
    )
    suit_desc: str = Field(description='套装描述')

    @classmethod
    def resource_name(cls) -> str:
        return 'suit'


class Suit(
    SuitBase,
    BaseAPIResource,
    summary='套装',
    group=ResourceGroup.ITEM,
):
    """赛尔套装资源，包含组成部件引用、变形速度与套装加成效果。"""

    equips: list[ResourceRef['Equip']] = Field(description='部件列表')
    bonus: SuitBonus | None = Field(
        default=None,
        description='套装效果，仅当该套装为能力加成套装时有效，否则为 null',
    )


class SuitORM(SuitBase, table=True):
    equips: list['EquipORM'] = Relationship(
        back_populates='suit',
        sa_relationship_kwargs={'order_by': 'EquipORM.id'},
    )
    bonus: Optional['SuitBonusORM'] = Relationship(
        back_populates='suit',
    )


class EquipBase(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.EQUIP_ICON.template(),
        description='装备图标相对路径',
    )
    preview_path: str | None = AssetPathField(
        template=asset_routes.EQUIP_PREVIEW.template(),
        description='装备预览图相对路径',
    )
    swf_icon_path: str | None = AssetPathField(
        template='resource/item/cloth/icon/{id}.swf',
        platform='flash',
        description='装备图标 SWF 相对路径',
    )
    swf_preview_path: str | None = AssetPathField(
        template='resource/item/cloth/prev/{id}.swf',
        platform='flash',
        description='装备预览图 SWF 相对路径',
    )

    id: int = Field(primary_key=True, foreign_key='item.id', description='部件ID')
    name: str = Field(description='部件名称')
    speed: float | None = Field(
        default=None,
        description='部件移动速度加成，一般只有脚部部件提供，无速度加成时为 null',
    )
    x_position: int = Field(default=0, description='部件在UI中的X坐标偏移')
    y_position: int = Field(default=0, description='部件在UI中的Y坐标偏移')

    @classmethod
    def resource_name(cls) -> str:
        return 'equip'


class Equip(
    EquipBase,
    BaseAPIResource,
    summary='装备部件',
    group=ResourceGroup.ITEM,
):
    """赛尔装备部件资源，内嵌部件类型、能力加成效果及其生效场合与所属套装引用。"""

    item: ResourceRef['Item'] = Field(description='装备部件物品资源引用')
    bonus: EquipBonus | None = Field(
        default=None,
        description='部件效果，仅当该部件为能力加成部件时有效，否则为 null',
    )
    occasion: Optional['EquipEffectiveOccasion'] = Field(
        default=None,
        description='部件生效场合，仅当该部件为能力加成部件时有效，否则为 null',
    )
    suit: ResourceRef[Suit] | None = Field(
        default=None, description='部件所属套装，仅当该部件归属套装时有效，否则为 null'
    )
    part_type: 'EquipType' = Field(description='部件类型')
    pk_attribute: PkAttribute | None = Field(
        default=None,
        description='部件PK加成，战队保卫战等老玩法使用，当三个加成项都为0时为null',
    )


class EquipORM(EquipBase, table=True):
    part_type_id: int = Field(foreign_key='equip_type.id', index=True)
    part_type: 'EquipTypeORM' = Relationship(
        back_populates='equips',
    )
    suit_id: int | None = Field(default=None, foreign_key='suit.id')
    suit: 'SuitORM' = Relationship(
        back_populates='equips',
    )
    bonus_id: int | None = Field(default=None, foreign_key='equip_bonus.id')
    bonus: Optional['EquipBonusORM'] = Relationship(
        back_populates='equip',
    )
    occasion_id: int | None = Field(
        default=None, foreign_key='equip_effective_occasion.id', index=True
    )
    occasion: Optional['EquipEffectiveOccasionORM'] = Relationship(
        back_populates='equips',
    )

    pk_hp: int | None = Field(default=None)
    pk_atk: int | None = Field(default=None)
    pk_fire_range: int | None = Field(default=None)

    item: 'ItemORM' = Relationship(back_populates='equip')


class EquipType(BaseResModel):
    """装备 API 中内嵌的装备部位类型信息。"""

    id: int = Field(
        primary_key=True,
        description='装备部位编号，由 SeerAPI 按源配置部位名映射生成：0=头部，1=面部，2=腰部，3=手部，4=脚部，5=背景，6=星际座驾',
    )
    name: str = Field(description='部件类型名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'equip_type'


class EquipTypeORM(EquipType, table=True):
    equips: list['EquipORM'] = Relationship(
        back_populates='part_type',
    )


class EquipEffectiveOccasion(BaseResModel):
    """装备 API 中内嵌的部件能力加成生效场合信息。"""

    id: int = Field(
        primary_key=True,
        description='部件生效场合编号：0=全部战斗有效，1=仅赛尔间对战有效，2=仅对Boss有效',
    )
    description: str = Field(description='部件生效场合描述')

    @classmethod
    def resource_name(cls) -> str:
        return 'equip_effective_occasion'


class EquipEffectiveOccasionORM(EquipEffectiveOccasion, table=True):
    equips: list['EquipORM'] = Relationship(back_populates='occasion')
