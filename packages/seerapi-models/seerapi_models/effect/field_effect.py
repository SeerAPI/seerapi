from sqlmodel import Field

from seerapi_models.common import BaseResModel
from seerapi_models.core.api import api_resource


class BaseFieldEffect(BaseResModel):
    name: str = Field(description='效果名称')
    desc: str = Field(description='效果描述')
    type: int = Field(description='效果类型ID')

    @classmethod
    def resource_name(cls) -> str:
        return 'field_effect'


@api_resource(summary='场地效果')
class FieldEffect(BaseFieldEffect):
    pass


class FieldEffectORM(BaseFieldEffect, table=True):
    pass
