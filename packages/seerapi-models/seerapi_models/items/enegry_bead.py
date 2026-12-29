from typing import ClassVar, Optional

from sqlmodel import Field, Relationship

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

from ._common import Item, ItemORM


class EnergyBeadBase(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.ITEM_ICON.template(category_id=3),
        description='能量珠图标相对路径',
    )
    swf_icon_path: str | None = AssetPathField(
        template='resource/item/petItem/icon/{id}.swf',
        platform='flash',
        description='能量珠图标 SWF 相对路径',
    )
    id: int = Field(primary_key=True, foreign_key='item.id', description='能量珠ID')
    name: str = Field(description='能量珠名称')
    desc: str = Field(description='能量珠描述')
    idx: int = Field(description='能量珠效果ID')
    use_count: int = Field(description='使用次数')

    @classmethod
    def resource_name(cls) -> str:
        return 'energy_bead'


class EnergyBead(
    EnergyBeadBase,
    BaseAPIResource,
    summary='能量珠',
    group=ResourceGroup.ITEM,
):
    """能量珠道具资源，包含使用次数、EID 效果及属性加成数值。"""

    item: ResourceRef['Item'] = Field(description='能量珠物品资源引用')
    effect: EidEffectInUse = Field(description='能量珠效果')
    ability_buff: SixAttributes | None = Field(
        default=None,
        description='能力加成数值，仅当能量珠效果为属性加成时有效，否则为 null',
    )


class EnergyBeadORM(EnergyBeadBase, table=True):
    effect_in_use: 'EidEffectInUseORM' = Relationship(
        back_populates='energy_bead',
        sa_relationship_kwargs={
            'primaryjoin': 'EnergyBeadORM.effect_in_use_id == EidEffectInUseORM.id',
        },
    )
    effect_in_use_id: int | None = Field(
        default=None, foreign_key='eid_effect_in_use.id'
    )
    ability_buff: Optional['EnergyBeadBuffAttrORM'] = Relationship(
        back_populates='energy_bead',
        sa_relationship_kwargs={
            'uselist': False,
            'primaryjoin': 'EnergyBeadORM.id == EnergyBeadBuffAttrORM.id',
        },
    )
    item: 'ItemORM' = Relationship(back_populates='energy_bead')


class EnergyBeadBuffAttrORM(SixAttributesORMBase, table=True):
    __tablename__: ClassVar[str] = 'energy_bead_buff_attr'  # pyright: ignore

    id: int | None = Field(
        default=None,
        primary_key=True,
        foreign_key='energy_bead.id',
        description='能量珠能力加成ID',
    )
    energy_bead: 'EnergyBeadORM' = Relationship(
        back_populates='ability_buff',
        sa_relationship_kwargs={
            'uselist': False,
            'primaryjoin': 'EnergyBeadORM.id == EnergyBeadBuffAttrORM.id',
        },
    )
