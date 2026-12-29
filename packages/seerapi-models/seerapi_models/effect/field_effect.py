from sqlmodel import Field

from seerapi_models.common import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup


class BaseFieldEffect(BaseResModel):
    name: str = Field(description='场地效果名称')
    desc: str = Field(description='场地效果描述')
    type: int = Field(
        description='场地效果分类原始编号（对应源配置 kind，具体分类含义尚无完整字典，暂留原始值）'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'field_effect'


class FieldEffect(
    BaseFieldEffect,
    BaseAPIResource,
    summary='场地效果',
    group=ResourceGroup.BATTLE_EFFECT,
):
    """战斗场地效果资源。"""


class FieldEffectORM(BaseFieldEffect, table=True):
    pass
