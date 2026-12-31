from enum import StrEnum
from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField

if TYPE_CHECKING:
    from . import Pet, PetORM


class PetSkinCardShopStatus(StrEnum):
    """精灵皮肤在礼卡商店中的上架状态。"""

    permanent = 'permanent'
    limited_return = 'limited_return'
    unlisted = 'unlisted'


class PetSkinSeries(BaseResModel):
    """精灵皮肤 API 中内嵌的图鉴收集系列信息。"""

    id: int = Field(primary_key=True, description='系列ID')
    name: str = Field(description='系列名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_skin_series'


class PetSkinSeriesSubType(BaseResModel):
    """精灵皮肤 API 中内嵌的图鉴收集系列子类型信息。"""

    id: int = Field(
        primary_key=True,
        description='子类型ID，由 SeerAPI 计算生成（游戏内不存在，且跨系列不连续），公式为：系列ID * 1000 + 系列内子类型序号（从 1 开始）',
    )
    name: str = Field(description='子类型名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_skin_series_sub_type'


class PetSkinSeriesSubTypeORM(PetSkinSeriesSubType, table=True):
    series_id: int = Field(foreign_key='pet_skin_series.id')
    series: 'PetSkinSeriesORM' = Relationship(back_populates='sub_types')
    skins: list['PetSkinORM'] = Relationship(back_populates='sub_type')


class PetSkinSeriesORM(PetSkinSeries, table=True):
    skins: list['PetSkinORM'] = Relationship(back_populates='series')
    sub_types: list['PetSkinSeriesSubTypeORM'] = Relationship(
        back_populates='series',
    )


class PetSkinBase(BaseResModel):
    head_path: str | None = AssetPathField(
        template=asset_routes.PET_HEAD.template(id='{resource_id}'),
        description='皮肤头像相对路径',
    )

    body_path: str | None = AssetPathField(
        template=asset_routes.PET_BODY.template(id='{resource_id}'),
        description='皮肤立绘相对路径',
    )

    swf_head_path: str | None = AssetPathField(
        template='resource/pet/head/{resource_id}.swf',
        platform='flash',
        description='皮肤头像 SWF 相对路径',
    )

    swf_body_path: str | None = AssetPathField(
        template='resource/fightResource/pet/swf/{resource_id}.swf',
        platform='flash',
        description='皮肤立绘 SWF 相对路径',
    )

    swf_follow_path: str | None = AssetPathField(
        template='resource/groupFightResource/pet/swf/{resource_id}.swf',
        platform='flash',
        description='皮肤跟随动画 SWF 相对路径',
    )

    id: int = Field(
        primary_key=True, description='皮肤ID，注意该字段不是头像/立绘等所使用的资源ID'
    )
    name: str = Field(description='皮肤名称')
    resource_id: int = Field(description='皮肤资源ID')
    enemy_resource_id: int | None = Field(
        default=None,
        description='该皮肤在对手侧时使用的素材资源编号，仅少数皮肤存在，无独立对手侧素材时为 null',
    )
    card_price: int | None = Field(
        default=None,
        description='该皮肤使用礼卡购买时的价格（存在多条定价记录时取最低正值），包含常驻礼卡商店、旧版限时回归及未上架的历史定价，未配置时为 null；判断当前是否常驻礼卡商店在售请使用 card_shop_status',
    )
    original_card_price: int | None = Field(
        default=None,
        description='该皮肤在礼卡商店打折前的原价，仅在存在高于 card_price 的折前原价时有值（目前仅见于旧版限时回归与未上架记录），其余情况为 null',
    )
    card_shop_status: PetSkinCardShopStatus | None = Field(
        default=None,
        description='该皮肤在礼卡商店中的上架状态：permanent=常驻礼卡商店在售（无钻石直售价的常驻礼卡页签），limited_return=旧版限时回归（新版皮肤商店已不再展示），unlisted=未上架；未配置礼卡价格时为 null',
    )
    diamond_price: int | None = Field(
        default=None,
        description='该皮肤使用钻石购买时的价格，当皮肤未上架钻石商店时为null',
    )
    skinhouse_price: int | None = Field(
        default=None,
        description='该皮肤在神秘屋购买时的价格，当皮肤未上架神秘屋时为null',
    )
    discounted_skinhouse_price: int | None = Field(
        default=None,
        description='该皮肤在神秘屋的折扣价格，当皮肤未上架神秘屋或没有折扣时为null',
    )
    ticket_num: int | None = Field(
        default=None,
        description='该皮肤在神秘屋购买时可使用的风尚券（道具 ID 1727935）数量上限，每张固定抵扣 10 钻石，抵扣后实付最低可为 0；当皮肤未上架神秘屋时为 null',
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_skin'


class PetSkin(
    PetSkinBase,
    BaseAPIResource,
    summary='精灵皮肤',
    group=ResourceGroup.PET,
):
    """精灵皮肤资源，包含所属精灵、商店价格、图鉴收集系列与子类型以及头像/立绘相对路径。

    注意：皮肤 `id` 并非头像/立绘所使用的素材编号，如需自行拼接素材路径请使用 `resource_id`。
    """

    pet: ResourceRef['Pet'] = Field(description='使用该皮肤的精灵')
    category_id: int = Field(description='皮肤稀有度编号；源数据未提供名称或说明')
    series: PetSkinSeries | None = Field(
        default=None,
        description='该皮肤所属的图鉴收集系列（在Unity端图鉴面板中显示），为null时表示该皮肤不属于任何图鉴收集系列',
    )
    sub_type: PetSkinSeriesSubType | None = Field(
        default=None,
        description='该皮肤所属的系列子类型，为null时表示该皮肤直接归属主系列',
    )


class PetSkinORM(PetSkinBase, table=True):
    pet_id: int = Field(foreign_key='pet.id')
    pet: 'PetORM' = Relationship(back_populates='skins')
    category_id: int = Field(foreign_key='pet_skin_category.id', index=True)
    category: 'PetSkinCategoryORM' = Relationship(back_populates='skins')
    series_id: int | None = Field(
        default=None, foreign_key='pet_skin_series.id', index=True
    )
    series: Optional['PetSkinSeriesORM'] = Relationship(
        back_populates='skins', sa_relationship_kwargs={'lazy': 'joined'}
    )
    sub_type_id: int | None = Field(
        default=None, foreign_key='pet_skin_series_sub_type.id', index=True
    )
    sub_type: Optional['PetSkinSeriesSubTypeORM'] = Relationship(
        back_populates='skins', sa_relationship_kwargs={'lazy': 'joined'}
    )


class PetSkinCategory(BaseResModel):
    """保留源数据中的稀有度编号，供数据库约束使用。"""

    id: int = Field(primary_key=True, description='皮肤稀有度编号')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_skin_category'


class PetSkinCategoryORM(PetSkinCategory, table=True):
    skins: list['PetSkinORM'] = Relationship(back_populates='category')
