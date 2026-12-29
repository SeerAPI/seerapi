from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship

from seerapi_models.build_model import BaseResModel

if TYPE_CHECKING:
    from .card import AutocardORM
    from .role import AutocardRoleORM


class AutocardElementType(BaseResModel):
    """群星牌 API 中内嵌的元素属性分类。"""

    id: int = Field(
        primary_key=True,
        description='元素属性编号（不连续，999=中立；源配置中的 0 由 SeerAPI 归一化为 999）',
    )
    name: str = Field(description='元素属性名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'autocard_element_type'


class AutocardElementTypeORM(AutocardElementType, table=True):
    autocards: list['AutocardORM'] = Relationship(back_populates='element_type')
    roles: list['AutocardRoleORM'] = Relationship(back_populates='element_type')
