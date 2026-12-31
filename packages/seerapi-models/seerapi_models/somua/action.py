from enum import StrEnum
from typing import TYPE_CHECKING, ClassVar, Optional

from sqlmodel import Field, Relationship, SQLModel

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup

if TYPE_CHECKING:
    from .somua import Somua, SomuaORM


class SomuaActionTrigger(StrEnum):
    """苏摩场景互动动作的触发类型。"""

    interval = 'interval'
    meet = 'meet'
    click = 'click'


class SomuaActionSomuaLink(SQLModel, table=True):
    __tablename__: ClassVar[str] = 'somua_action_somua_link'  # pyright: ignore

    action_id: int = Field(foreign_key='somua_action.id', primary_key=True)
    somua_id: int = Field(foreign_key='somua.id', primary_key=True)
    position: int = Field(description='触发方苏摩在列表中的顺序，从 0 开始')

    action: 'SomuaActionORM' = Relationship(back_populates='somua_links')
    somua: 'SomuaORM' = Relationship()


class SomuaActionBase(BaseResModel):
    id: int = Field(
        primary_key=True,
        description='苏摩互动动作 ID（源配置 dangoAction.id，编号不连续，例如跳过 7、8）',
    )
    trigger_type: SomuaActionTrigger = Field(
        description='触发类型：interval 为定时随机触发（源 actionTeam=1），meet 为两只苏摩相遇触发（源 actionTeam=2），click 为点击抚摸触发（源 actionTeam=3）'
    )
    expression: str | None = Field(
        default=None,
        description='触发时播放的 Spine 表情动画名（常见取值如 happy、power、sad、pain）；仅弹出气泡台词而不播放表情动画时为 null',
    )
    text: str = Field(description='触发时在聊天气泡中显示的台词文本')

    @classmethod
    def resource_name(cls) -> str:
        return 'somua_action'


class SomuaAction(
    SomuaActionBase,
    BaseAPIResource,
    summary='苏摩互动动作',
    group=ResourceGroup.SOMUA,
):
    """苏摩在庄园、仓库与跟随场景中的互动动作与聊天气泡台词资源。

    涵盖定时自言自语（`interval`）、双苏摩相遇彩蛋（`meet`）与点击抚摸反馈（`click`）三类互动。
    `somuas` 为 `null` 表示所有苏摩通用；非 `null` 表示仅限列表中的特定苏摩触发。
    """

    somuas: list[ResourceRef['Somua']] | None = Field(
        default=None,
        description='可触发该互动动作的限定苏摩列表；为 null 表示所有苏摩均可触发（无苏摩限制）',
    )
    target_somua: ResourceRef['Somua'] | None = Field(
        default=None,
        description='相遇或特定彩蛋台词要求的目标苏摩；无特定目标限制时为 null',
    )


class SomuaActionORM(SomuaActionBase, table=True):
    target_somua_id: int | None = Field(
        default=None, foreign_key='somua.id', index=True
    )
    target_somua: Optional['SomuaORM'] = Relationship()

    somua_links: list['SomuaActionSomuaLink'] = Relationship(
        back_populates='action',
        sa_relationship_kwargs={'order_by': 'SomuaActionSomuaLink.position'},
    )
