from typing import ClassVar

from sqlmodel import Field, Relationship

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import SixAttributes, SixAttributesORMBase
from seerapi_models.core.api import BaseAPIResource, ResourceGroup


class NatureAttrORM(SixAttributesORMBase, table=True):
    __tablename__: ClassVar[str] = 'nature_attr'  # pyright: ignore

    id: int | None = Field(
        default=None,
        primary_key=True,
        foreign_key='nature.id',
        description='性格修正属性ID',
    )
    nature: 'NatureORM' = Relationship(back_populates='attributes')


class BaseNature(BaseResModel):
    name: str = Field(description='性格名称')
    des: str = Field(
        description='性格文字描述（不带具体百分比数值，如「提升攻击 降低防御」）'
    )
    des2: str = Field(
        description='性格数值描述（含具体百分比修正，如「攻击+10% ,防御-10%」）'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'nature'


class Nature(
    BaseNature,
    BaseAPIResource,
    summary='精灵性格修正',
    group=ResourceGroup.PET,
):
    """精灵性格资源，包含性格名称、描述及对六维属性的百分比修正系数。"""

    attributes: SixAttributes = Field(description='性格修正属性')


class NatureORM(BaseNature, table=True):
    attributes: NatureAttrORM = Relationship(back_populates='nature')
