from typing import TYPE_CHECKING, Optional

from sqlmodel import JSON, Field, Relationship, UniqueConstraint

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup

if TYPE_CHECKING:
    from .somua import Somua, SomuaORM


class SomuaCombatStyle(BaseResModel):
    """苏摩魂印 API 中内嵌的攻击流派分类（如远程、近战、光环、技能、陷阱、召唤、碰撞）。"""

    id: int = Field(
        primary_key=True,
        description='攻击流派分类 ID，对应源筛选配置 category=3 的记录编号（100~106）',
    )
    name: str = Field(description='攻击流派名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'somua_combat_style'


class SomuaCombatStyleORM(SomuaCombatStyle, table=True):
    soulmarks: list['SomuaSoulmarkORM'] = Relationship(back_populates='combat_style')


class SomuaSoulmarkBase(BaseResModel):
    id: int = Field(
        primary_key=True,
        description='苏摩魂印 ID；普通魂印为 10001 起（10000 + 苏摩 ID），真·魂印为 11001 起（11000 + 苏摩 ID）',
    )
    name: str = Field(description='苏摩魂印名称，真·魂印以「真·」开头')
    desc: str = Field(
        description='苏摩魂印描述原文，保留方括号动态公式（如 [99%*ATK]）与客户端图标占位标签（如 <sprite name=ATK>）'
    )
    is_sp: bool = Field(description='是否为高阶「真·魂印」')
    params: list[int] = Field(
        description='魂印战斗与武器参数列表（由源配置 value1~value6 去除末尾 0 整理，各项含义随魂印机制而异）',
        sa_type=JSON,
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'somua_soulmark'


class SomuaSoulmark(
    SomuaSoulmarkBase,
    BaseAPIResource,
    summary='苏摩魂印',
    group=ResourceGroup.SOMUA,
):
    """苏摩乱斗竞技场魂印（攻击方式）资源，包含普通魂印与高阶「真·魂印」。

    已过滤源配置中仅供占位的默认条目（`id=10000`）。`desc` 中的 `[...]` 表达式在客户端按苏摩性格换算出的八项战斗属性动态求值。
    """

    combat_style: SomuaCombatStyle | None = Field(
        default=None,
        description='魂印所属的攻击流派分类（如远程、近战、召唤等）；源筛选配置未归类时为 null',
    )
    somua: ResourceRef['Somua'] = Field(description='拥有该魂印的苏摩')


class SomuaSoulmarkORM(SomuaSoulmarkBase, table=True):
    __table_args__ = (UniqueConstraint('somua_id', 'is_sp'),)

    combat_style_id: int | None = Field(
        default=None, foreign_key='somua_combat_style.id', index=True
    )
    combat_style: Optional['SomuaCombatStyleORM'] = Relationship(
        back_populates='soulmarks'
    )
    somua_id: int = Field(foreign_key='somua.id', index=True)
    somua: 'SomuaORM' = Relationship(back_populates='soulmarks')
