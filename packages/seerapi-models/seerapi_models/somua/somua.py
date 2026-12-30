from typing import TYPE_CHECKING, ClassVar, Optional

from sqlmodel import JSON, Field, Relationship, SQLModel

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField

from .common import SomuaMainAttribute, SomuaPartSlot

if TYPE_CHECKING:
    from seerapi_models.pet.pet import Pet, PetORM

    from .ability import SomuaAbility, SomuaAbilityORM
    from .nature import SomuaNature, SomuaNatureORM
    from .soulmark import SomuaSoulmark, SomuaSoulmarkORM


class SomuaNaturePoolLink(SQLModel, table=True):
    __tablename__: ClassVar[str] = 'somua_nature_pool_link'  # pyright: ignore

    somua_id: int = Field(foreign_key='somua.id', primary_key=True)
    nature_id: int = Field(foreign_key='somua_nature.id', primary_key=True)
    position: int = Field(description='性格在候选池中的顺序，从 0 开始')

    somua: 'SomuaORM' = Relationship(back_populates='nature_links')
    nature: 'SomuaNatureORM' = Relationship()


class SomuaAbilityPoolLink(SQLModel, table=True):
    __tablename__: ClassVar[str] = 'somua_ability_pool_link'  # pyright: ignore

    somua_id: int = Field(foreign_key='somua.id', primary_key=True)
    ability_id: int = Field(foreign_key='somua_ability.id', primary_key=True)
    position: int = Field(description='特质在普通词条池中的顺序，从 0 开始')

    somua: 'SomuaORM' = Relationship(back_populates='ability_links')
    ability: 'SomuaAbilityORM' = Relationship()


class SomuaSpAbilityPoolLink(SQLModel, table=True):
    __tablename__: ClassVar[str] = 'somua_sp_ability_pool_link'  # pyright: ignore

    somua_id: int = Field(foreign_key='somua.id', primary_key=True)
    ability_id: int = Field(foreign_key='somua_ability.id', primary_key=True)
    position: int = Field(description='特质在高阶词条池中的顺序，从 0 开始')

    somua: 'SomuaORM' = Relationship(back_populates='sp_ability_links')
    ability: 'SomuaAbilityORM' = Relationship()


class SomuaBase(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.SOMUA_ICON.template(id='{resource_id}'),
        description='苏摩图标相对路径（按 resource_id 生成）',
    )

    id: int = Field(
        primary_key=True,
        description='苏摩图鉴 ID（从 1 开始）；注意该字段不是图标与 Spine 部件使用的资源编号',
    )
    name: str = Field(description='苏摩名称')
    desc: str = Field(description='苏摩图鉴介绍文本')
    resource_id: int = Field(
        description='苏摩美术资源与外观部件编号（对应源配置 SomuaModelConfig.pet_id），用于拼接图标与 Spine 部件；注意巨婴苏摩为 999999、圣光灵神sp 为 93311，不直接等同于精灵 ID'
    )
    season: int | None = Field(
        default=None,
        description='所属赛季编号（如 1 表示第 1 赛季新增苏摩），常驻基础苏摩为 null',
    )
    main_attribute: SomuaMainAttribute = Field(
        description='苏摩主属性维度（由源配置 main_att 去除客户端图标标签后规范化得到）'
    )
    available_parts: list[SomuaPartSlot] = Field(
        description='该苏摩成年体具备的可装配/可遗传外观部位列表',
        sa_type=JSON,
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'somua'


class Somua(
    SomuaBase,
    BaseAPIResource,
    summary='苏摩',
    group=ResourceGroup.SOMUA,
):
    """苏摩图鉴品种资源，聚合原型精灵关联、主属性、可装配外观部位、专属魂印及可随机的性格与特质池。

    **注意**：`id` 为苏摩图鉴编号，拼接图标与 Spine 外观部件请使用 `resource_id`；其中「圣光灵神sp」（`resource_id=93311`）由 SeerAPI 映射到合法原型精灵 `13311`，「巨婴苏摩」（`resource_id=999999`）无原型精灵故 `pet` 为 `null`。
    """

    pet: ResourceRef['Pet'] | None = Field(
        default=None,
        description='对应的原型精灵；圣光灵神sp（源 pet_id=93311）由 SeerAPI 映射至精灵 13311，无原型精灵时（如巨婴苏摩）为 null',
    )
    soulmark: ResourceRef['SomuaSoulmark'] = Field(description='该苏摩的普通魂印')
    sp_soulmark: ResourceRef['SomuaSoulmark'] = Field(
        description='该苏摩的高阶「真·魂印」'
    )
    nature_pool: list[ResourceRef['SomuaNature']] = Field(
        description='该苏摩可随机获得的性格候选池'
    )
    ability_pool: list[ResourceRef['SomuaAbility']] = Field(
        description='该苏摩可随机获得的普通特质词条池（1~2 阶）'
    )
    sp_ability_pool: list[ResourceRef['SomuaAbility']] = Field(
        description='该苏摩可随机获得的高阶特质词条池（3 阶）'
    )


class SomuaORM(SomuaBase, table=True):
    pet_id: int | None = Field(default=None, foreign_key='pet.id', index=True)
    pet: Optional['PetORM'] = Relationship()

    soulmarks: list['SomuaSoulmarkORM'] = Relationship(
        back_populates='somua',
        sa_relationship_kwargs={'order_by': 'SomuaSoulmarkORM.id'},
    )

    nature_links: list['SomuaNaturePoolLink'] = Relationship(
        back_populates='somua',
        sa_relationship_kwargs={'order_by': 'SomuaNaturePoolLink.position'},
    )
    ability_links: list['SomuaAbilityPoolLink'] = Relationship(
        back_populates='somua',
        sa_relationship_kwargs={'order_by': 'SomuaAbilityPoolLink.position'},
    )
    sp_ability_links: list['SomuaSpAbilityPoolLink'] = Relationship(
        back_populates='somua',
        sa_relationship_kwargs={'order_by': 'SomuaSpAbilityPoolLink.position'},
    )
