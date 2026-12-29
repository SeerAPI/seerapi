from typing import Optional

from sqlmodel import Field, Relationship, SQLModel

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef, SkillEffectInUse, SkillEffectInUseORM
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField
from seerapi_models.items import Item, ItemORM


class GemEffectLink(SQLModel, table=True):
    gem_id: int | None = Field(default=None, foreign_key='gem.id', primary_key=True)
    skill_effect_in_use_id: int | None = Field(
        default=None, foreign_key='skill_effect_in_use.id', primary_key=True
    )


class GemBase(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.MINTMARK_GEM.template(),
        description='刻印宝石图标相对路径',
    )
    swf_icon_path: str | None = AssetPathField(
        template='resource/countermark/gem/{category_id}.swf',
        platform='flash',
        description='刻印宝石图标 SWF 相对路径',
    )
    id: int = Field(primary_key=True, foreign_key='item.id', description='宝石ID')
    category_id: int = Field(description='宝石类型ID')

    name: str = Field(description='宝石名称')
    level: int = Field(description='宝石等级')

    @classmethod
    def resource_name(cls) -> str:
        return 'gem'


class GemResRefs(SQLModel):
    generation_id: int = Field(description='宝石世代编号：1=一代，2=二代')
    prev_level_gem: ResourceRef['Gem'] | None = Field(
        default=None,
        description='该宝石的上一等级引用，为 null 时表示该宝石为最低等级',
    )
    next_level_gem: ResourceRef['Gem'] | None = Field(
        default=None,
        description='该宝石的下一等级引用，为 null 时表示该宝石为最高等级',
    )
    category: ResourceRef['GemCategory'] = Field(description='宝石类型引用')
    effects: list[SkillEffectInUse] = Field(description='宝石效果')
    item: ResourceRef['Item'] = Field(description='宝石物品资源引用')


class Gem(
    GemBase,
    BaseAPIResource,
    GemResRefs,
    summary='刻印宝石',
    group=ResourceGroup.MINTMARK,
):
    """刻印宝石汇总资源，同时包含一代与二代宝石字段，可通过 `generation_id` 区分世代。

    如需按世代获取严格字段结构，可使用 `gem_gen1` 或 `gem_gen2` 端点。
    """

    inlay_rate: float | None = Field(
        default=None,
        description='镶嵌成功率（0 到 1 之间），仅在 1 代宝石中有效，否则为 null',
    )
    equivalent_level1_count: int | None = Field(
        default=None,
        description='相当于多少个 1 级宝石，仅在 1 代宝石中有效，否则为 null',
    )
    fail_compensate_range: tuple[int, int] | None = Field(
        default=None,
        description='当镶嵌失败时返还宝石的等级闭区间 [最低等级, 最高等级]，仅在 1 代宝石中有效，否则为 null',
    )

    upgrade_cost: int | None = Field(
        default=None,
        description='升级到该等级需要的石之砂数量，仅在 2 代宝石中有效，否则为 null',
    )


class GemGen1(
    GemBase,
    BaseAPIResource,
    GemResRefs,
    summary='刻印宝石（一代）',
    group=ResourceGroup.MINTMARK,
):
    """一代刻印宝石资源，包含镶嵌成功率、等效 1 级宝石数量及失败返还等级范围。"""

    inlay_rate: float = Field(description='镶嵌成功率（0 到 1 之间）')
    equivalent_level1_count: int = Field(description='相当于多少个 1 级宝石')
    fail_compensate_range: tuple[int, int] = Field(
        description='当镶嵌失败时返还宝石的等级闭区间 [最低等级, 最高等级]'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'gem_gen1'


class GemGen2(
    GemBase,
    BaseAPIResource,
    GemResRefs,
    summary='刻印宝石（二代）',
    group=ResourceGroup.MINTMARK,
):
    """二代刻印宝石资源，包含升级到当前等级所需的石之砂数量。"""

    upgrade_cost: int = Field(description='升级到该等级需要的石之砂数量')

    @classmethod
    def resource_name(cls) -> str:
        return 'gem_gen2'


class GemORM(GemBase, table=True):
    prev_level_gem: Optional['GemORM'] = Relationship(
        back_populates='next_level_gem',
        sa_relationship_kwargs={
            'uselist': False,
        },
    )
    next_level_gem_id: int | None = Field(default=None, foreign_key='gem.id')
    next_level_gem: Optional['GemORM'] = Relationship(
        back_populates='prev_level_gem',
        sa_relationship_kwargs={
            'primaryjoin': 'GemORM.next_level_gem_id == GemORM.id',
            'remote_side': 'GemORM.id',
            'uselist': False,
        },
    )
    category_id: int = Field(foreign_key='gem_category.id', index=True)
    generation: 'GemGenCategoryORM' = Relationship(
        sa_relationship_kwargs={
            'secondary': 'gem_category',
            'primaryjoin': 'GemORM.category_id == GemCategoryORM.id',
            'secondaryjoin': 'GemCategoryORM.generation_id == GemGenCategoryORM.id',
            'uselist': False,
            'viewonly': True,
        },
    )
    category: 'GemCategoryORM' = Relationship(back_populates='gems')
    skill_effect_in_use_id: int | None = Field(
        default=None, foreign_key='skill_effect_in_use.id'
    )
    skill_effects_in_use: list['SkillEffectInUseORM'] = Relationship(
        back_populates='gems',
        link_model=GemEffectLink,
        sa_relationship_kwargs={'order_by': 'SkillEffectInUseORM.id'},
    )

    gen1_part: Optional['GemGen1PartORM'] = Relationship(
        back_populates='gem',
        sa_relationship_kwargs={
            'primaryjoin': 'GemORM.id == GemGen1PartORM.id',
        },
    )
    gen2_part: Optional['GemGen2PartORM'] = Relationship(
        back_populates='gem',
        sa_relationship_kwargs={
            'primaryjoin': 'GemORM.id == GemGen2PartORM.id',
        },
    )

    item: 'ItemORM' = Relationship(back_populates='gem')


class GemGen1PartORM(BaseResModel, table=True):
    id: int = Field(primary_key=True, foreign_key='gem.id')
    inlay_rate: float = Field(description='镶嵌成功率')
    equivalent_level1_count: int = Field(description='相当于多少个1级宝石')

    fail_compensate_level_start: int = Field(
        description='当镶嵌失败时返还的宝石的等级范围'
    )
    fail_compensate_level_end: int = Field(
        description='当镶嵌失败时返还的宝石的等级范围'
    )

    gem: 'GemORM' = Relationship(
        back_populates='gen1_part',
        sa_relationship_kwargs={
            'primaryjoin': 'GemORM.id == GemGen1PartORM.id',
        },
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'gem_gen1_part'


class GemGen2PartORM(BaseResModel, table=True):
    id: int = Field(primary_key=True, foreign_key='gem.id')
    upgrade_cost: int = Field(description='升级到该等级需要的石之砂数量')

    gem: 'GemORM' = Relationship(
        back_populates='gen2_part',
        sa_relationship_kwargs={
            'primaryjoin': 'GemORM.id == GemGen2PartORM.id',
        },
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'gem_gen2_part'


class GemCategoryBase(BaseResModel):
    name: str = Field(description='宝石系列名称')
    generation_id: int = Field(
        description='宝石世代编号：1=一代，2=二代',
        foreign_key='gem_generation_category.id',
        index=True,
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'gem_category'


class GemCategory(
    GemCategoryBase,
    BaseAPIResource,
    summary='宝石系列',
    group=ResourceGroup.MINTMARK,
):
    """刻印宝石系列分类，用于归类同一效果下的不同等级宝石。"""

    gems: list[ResourceRef[Gem]] = Field(description='宝石列表')


class GemCategoryORM(GemCategoryBase, table=True):
    gems: list['GemORM'] = Relationship(
        back_populates='category',
        sa_relationship_kwargs={'order_by': 'GemORM.id'},
    )
    generation: 'GemGenCategoryORM' = Relationship(
        back_populates='categories',
    )


class GemGenCategoryBase(BaseResModel):
    @classmethod
    def resource_name(cls) -> str:
        return 'gem_generation_category'


class GemGenCategoryORM(GemGenCategoryBase, table=True):
    categories: list['GemCategoryORM'] = Relationship(
        back_populates='generation',
    )
