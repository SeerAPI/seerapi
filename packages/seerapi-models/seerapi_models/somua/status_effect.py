from enum import StrEnum

from sqlmodel import Field

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField


class SomuaStackRule(StrEnum):
    """苏摩战斗状态效果重复施加时的叠加规则。"""

    refresh = 'refresh'
    stack = 'stack'
    reject = 'reject'
    extend = 'extend'
    replace_stronger = 'replace_stronger'


class SomuaStatusEffectBase(BaseResModel):
    icon_path: str | None = AssetPathField(
        template=asset_routes.SOMUA_STATUS_EFFECT_ICON.template(),
        description='苏摩战斗状态图标相对路径（按状态 ID 生成）',
    )

    id: int = Field(
        primary_key=True,
        description='苏摩战斗状态效果 ID（从 7001 开始）',
    )
    name: str = Field(description='状态效果名称')
    desc: str = Field(
        description='状态效果描述模板，其中的 value 占位符会在战斗运行时替换为实际数值'
    )
    is_buff: bool = Field(
        description='是否为正面增益状态；true 为增益（源 type=1），false 为负面减益（源 type=2）'
    )
    max_stack: int = Field(description='最大叠加层数，0 表示无层数上限（如护盾）')
    stack_rule: SomuaStackRule = Field(
        description='重复施加该状态时的叠加策略：refresh 刷新持续时间、stack 叠加层数、reject 已有时拒绝施加、extend 延长持续时间、replace_stronger 仅更高数值覆盖'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'somua_status_effect'


class SomuaStatusEffect(
    SomuaStatusEffectBase,
    BaseAPIResource,
    summary='苏摩战斗状态',
    group=ResourceGroup.SOMUA,
):
    """苏摩乱斗竞技场中的战斗状态效果（增益 Buff 与减益 Debuff）定义。"""


class SomuaStatusEffectORM(SomuaStatusEffectBase, table=True):
    pass
