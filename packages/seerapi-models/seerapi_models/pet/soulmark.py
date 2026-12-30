from typing import TYPE_CHECKING, ClassVar, Optional

from pydantic import AliasChoices
from sqlmodel import Field, Relationship, SQLModel

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.common import (
    EidEffectInUse,
    EidEffectInUseORM,
    ResourceRef,
)
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField

if TYPE_CHECKING:
    from seerapi_models.items import FactorORM

    from .pet import Pet, PetORM
    from .pet_advance import PetAdvance, PetAdvanceORM
    from .pet_partner import PetPartner, PetPartnerMemberORM


class PetSoulmarkLink(SQLModel, table=True):
    pet_id: int | None = Field(default=None, primary_key=True, foreign_key='pet.id')
    soulmark_id: int | None = Field(
        default=None, primary_key=True, foreign_key='soulmark.id'
    )


class SoulmarkTagLink(SQLModel, table=True):
    soulmark_id: int | None = Field(
        default=None, primary_key=True, foreign_key='soulmark.id'
    )
    tag_id: int | None = Field(
        default=None, primary_key=True, foreign_key='soulmark_tag.id', index=True
    )


class SoulmarkBase(BaseResModel):
    icon_id: int = Field(description='魂印图标资源编号，对应源配置的 icon_id')
    icon_path: str | None = AssetPathField(
        template=asset_routes.SOULMARK_ICON.template(id='{icon_id}'),
        description='魂印图标相对路径（使用源配置的 icon_id）',
    )
    swf_icon_path: str | None = AssetPathField(
        template='resource/effectIcon/{icon_id}.swf',
        platform='flash',
        description='魂印 SWF 图标相对路径（使用源配置的 icon_id）',
    )

    desc: str = Field(description='魂印描述')
    desc_formatting_adjustment: str | None = Field(
        default=None,
        description='Unity 客户端历史格式的魂印描述文本（部分旧魂印专用，应优先使用 analyze_desc 字段），无历史格式文本时为 null',
    )
    analyze_desc: str | None = Field(
        default=None,
        description='当前 Unity 端采用的格式化魂印描述文本，未配置时为 null',
    )
    pve_effective: bool | None = Field(
        default=None,
        description='该魂印是否 PVE 生效（优先取游戏展示配置，否则由 SeerAPI 依据魂印标签推断），为 null 时表示无法从数据层面推断',
    )
    intensified: bool = Field(description='是否是强化的魂印')
    is_adv: bool = Field(description='是否是神谕觉醒魂印')

    @classmethod
    def resource_name(cls) -> str:
        return 'soulmark'


class Soulmark(
    SoulmarkBase,
    BaseAPIResource,
    summary='魂印',
    group=ResourceGroup.PET,
):
    """精灵魂印资源，包含魂印效果、标签、PVE 生效推断以及魂印之间的强化/觉醒关系。"""

    __name_fields__: ClassVar[list[str]] = ['effect_alias']

    pets: list[ResourceRef['Pet']] = Field(description='可持有该魂印的精灵列表')
    effect: EidEffectInUse | None = Field(
        description='魂印 EID 效果，未关联具体 EID 效果时为 null'
    )
    effect_alias: str | None = Field(
        default=None,
        description='效果别名，由 SeerAPI 按规则拼接生成（alias_[效果ID]_[参数1]_[参数2]_…），当 effect 为 null 时为 null',
    )
    tags: list['SoulmarkTagCategory'] = Field(
        description='魂印标签，例如强攻，断回合等'
    )
    intensified_to: ResourceRef['Soulmark'] | None = Field(
        description='强化后的魂印资源，该字段仅在该魂印有强化版时有效，否则为null'
    )
    from_: ResourceRef['Soulmark'] | None = Field(
        description='强化前的魂印资源，仅在该魂印是强化/觉醒魂印时有效，否则为 null',
        schema_extra={
            'serialization_alias': 'from',
            'validation_alias': AliasChoices('from', 'from_'),
        },
    )
    advance: ResourceRef['PetAdvance'] | None = Field(
        default=None,
        description='关联的精灵神谕觉醒信息，仅在该魂印是通过神谕觉醒开启的魂印时有效，否则为 null',
    )
    partner: ResourceRef['PetPartner'] | None = Field(
        default=None,
        description='关联的精灵契约/王联伙伴组合，仅在该魂印是通过伙伴系统强化后的魂印时有效，否则为 null',
    )


class SoulmarkORM(SoulmarkBase, table=True):
    factors: list['FactorORM'] = Relationship(back_populates='soulmark')
    pets: list['PetORM'] = Relationship(
        back_populates='soulmarks',
        link_model=PetSoulmarkLink,
        sa_relationship_kwargs={'order_by': 'PetORM.id'},
    )
    tags: list['SoulmarkTagORM'] = Relationship(
        back_populates='soulmarks',
        link_model=SoulmarkTagLink,
        sa_relationship_kwargs={'order_by': 'SoulmarkTagORM.id'},
    )
    effect_in_use_id: int | None = Field(
        default=None, foreign_key='eid_effect_in_use.id'
    )
    effect_in_use: EidEffectInUseORM | None = Relationship(
        back_populates='soulmark',
    )

    from_: Optional['SoulmarkORM'] = Relationship(
        back_populates='intensified_to',
        sa_relationship_kwargs={
            # "foreign_keys": "[SoulmarkORM.from_id]",
            # "primaryjoin": "SoulmarkORM.from_id == SoulmarkORM.id",
            # "remote_side": "SoulmarkORM.id",
            'uselist': False,
        },
    )
    intensified_to_id: int | None = Field(default=None, foreign_key='soulmark.id')
    intensified_to: Optional['SoulmarkORM'] = Relationship(
        back_populates='from_',
        sa_relationship_kwargs={
            'foreign_keys': '[SoulmarkORM.intensified_to_id]',
            'primaryjoin': 'SoulmarkORM.intensified_to_id == SoulmarkORM.id',
            'remote_side': 'SoulmarkORM.id',
            'uselist': False,
        },
    )
    advance: Optional['PetAdvanceORM'] = Relationship(
        back_populates='soulmark',
        sa_relationship_kwargs={
            'uselist': False,
        },
    )
    partner_member: Optional['PetPartnerMemberORM'] = Relationship(
        back_populates='after_soulmark',
        sa_relationship_kwargs={
            'foreign_keys': '[PetPartnerMemberORM.after_soulmark_id]',
            'uselist': False,
        },
    )


class SoulmarkTagCategory(BaseResModel):
    """魂印 API 中内嵌的标签分类信息（如强攻、断回合）。"""

    name: str = Field(description='魂印标签名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'soulmark_tag'


class SoulmarkTagORM(SoulmarkTagCategory, table=True):
    soulmarks: list['SoulmarkORM'] = Relationship(
        back_populates='tags', link_model=SoulmarkTagLink
    )
