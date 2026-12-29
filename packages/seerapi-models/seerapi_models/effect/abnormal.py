from sqlmodel import Field, Relationship, SQLModel

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField


class ResistanceCategory(BaseResModel):
    """异常状态 API 中内嵌的抗性类型。"""

    id: int = Field(
        primary_key=True, description='抗性类型编号：0=控制类，1=弱化类，2=无'
    )
    name: str = Field(description='抗性类型名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'resistance_category'


class ResistanceCategoryORM(ResistanceCategory, table=True):
    pass


class AbnormalEffectCategoryLink(SQLModel, table=True):
    abnormal_effect_id: int | None = Field(
        default=None, foreign_key='abnormal_effect.id', primary_key=True
    )
    type_id: int | None = Field(
        default=None,
        foreign_key='abnormal_effect_type.id',
        primary_key=True,
        index=True,
    )


class AbnormalEffectBase(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.ABNORMAL_ICON.template(),
        description='异常状态图标相对路径',
    )
    swf_icon_path: str | None = AssetPathField(
        template='resource/battleEffect/abnormal/{id}.swf',
        platform='flash',
        description='异常状态 SWF 图标相对路径',
    )

    name: str = Field(description='状态名称')
    desc: str = Field(description='状态描述')

    @classmethod
    def resource_name(cls) -> str:
        return 'abnormal_effect'


class AbnormalEffect(
    AbnormalEffectBase,
    BaseAPIResource,
    summary='异常状态',
    group=ResourceGroup.BATTLE_EFFECT,
):
    """战斗异常状态资源，内嵌所属抗性类型（`resistance`）与状态分类列表（`types`）。"""

    resistance: ResistanceCategory = Field(description='抗性类型')
    types: list['AbnormalEffectCategory'] = Field(
        description='状态类型，可能同时属于多个类型，例如瘫痪同时属于控制类和限制类异常',
    )


class AbnormalEffectORM(AbnormalEffectBase, table=True):
    resistance_id: int = Field(
        foreign_key='resistance_category.id',
        index=True,
        description='抗性类型编号，2表示无抗性类型',
    )
    resistance: ResistanceCategoryORM = Relationship(
        sa_relationship_kwargs={'lazy': 'joined'},
    )

    types: list['AbnormalEffectCategoryORM'] = Relationship(
        back_populates='effects',
        link_model=AbnormalEffectCategoryLink,
        sa_relationship_kwargs={'order_by': 'AbnormalEffectCategoryORM.id'},
    )


class AbnormalEffectCategory(BaseResModel):
    """异常状态 API 中内嵌的状态分类标签（如控制类、限制类）。"""

    id: int = Field(
        primary_key=True,
        description='异常状态分类编号，由 SeerAPI 按源配置标志位映射生成（游戏内不存在）：0=控制类，1=弱化类，2=附属类，3=限制类，4=衍化类',
    )
    name: str = Field(description='状态类型名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'abnormal_effect_type'


class AbnormalEffectCategoryORM(AbnormalEffectCategory, table=True):
    effects: list['AbnormalEffectORM'] = Relationship(
        back_populates='types', link_model=AbnormalEffectCategoryLink
    )
