from sqlmodel import Field

from seerapi_models.build_model import ConvertToORM
from seerapi_models.common import BaseResModel


class BaseFieldEffect(BaseResModel):
    name: str = Field(description='效果名称')
    desc: str = Field(description='效果描述')
    type: int = Field(description='效果类型ID')

    @classmethod
    def resource_name(cls) -> str:
        return 'field_effect'


class FieldEffect(BaseFieldEffect, ConvertToORM['FieldEffectORM']):
    @classmethod
    def get_orm_model(cls) -> 'type[FieldEffectORM]':
        return FieldEffectORM

    def to_orm(self) -> 'FieldEffectORM':
        return FieldEffectORM(
            id=self.id,
            name=self.name,
            desc=self.desc,
            type=self.type,
        )


class FieldEffectORM(BaseFieldEffect, table=True): ...
