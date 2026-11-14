from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship

from seerapi_models.build_model import BaseResModel

if TYPE_CHECKING:
    from .card import AutocardORM
    from .role import AutocardRoleORM


class AutocardElementType(BaseResModel):
    name: str = Field(description='类型名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'autocard_element_type'


class AutocardElementTypeORM(AutocardElementType, table=True):
    autocards: list['AutocardORM'] = Relationship(back_populates='element_type')
    roles: list['AutocardRoleORM'] = Relationship(back_populates='element_type')
