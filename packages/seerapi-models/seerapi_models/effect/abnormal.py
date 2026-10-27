from sqlmodel import Field, Relationship, SQLModel

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef


class ResistanceCategory(BaseResModel):
    """异常状态 API 中内嵌的抗性类型。"""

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
        default=None, foreign_key='abnormal_effect_type.id', primary_key=True
    )


class AbnormalEffectBase(BaseResModel):
    name: str = Field(description='状态名称')
    desc: str = Field(description='状态描述')

    @classmethod
    def resource_name(cls) -> str:
        return 'abnormal_effect'


class AbnormalEffect(AbnormalEffectBase):
    resistance: ResistanceCategory = Field(description='抗性类型')
    type: list[ResourceRef['AbnormalEffectCategory']] = Field(
        default_factory=list,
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

    type: list['AbnormalEffectCategoryORM'] = Relationship(
        back_populates='effect', link_model=AbnormalEffectCategoryLink
    )


class AbnormalEffectCategoryBase(BaseResModel):
    name: str = Field(description='状态类型名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'abnormal_effect_type'


class AbnormalEffectCategory(AbnormalEffectCategoryBase):
    effect: list[ResourceRef['AbnormalEffect']] = Field(
        default_factory=list, description='异常状态列表'
    )


class AbnormalEffectCategoryORM(AbnormalEffectCategoryBase, table=True):
    effect: list['AbnormalEffectORM'] = Relationship(
        back_populates='type', link_model=AbnormalEffectCategoryLink
    )
