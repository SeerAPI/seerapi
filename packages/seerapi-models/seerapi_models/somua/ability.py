from enum import StrEnum
from typing import ClassVar

from sqlmodel import JSON, Field, Relationship, SQLModel

from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup


class SomuaAbilityKind(StrEnum):
    """苏摩特质词条大类。"""

    movement = 'movement'
    effect = 'effect'


class SomuaAbilityTag(BaseResModel):
    """苏摩特质词条 API 中内嵌的功能标签分类（如移动、中毒、护盾、反制、增伤等）。"""

    id: int = Field(
        primary_key=True,
        description='特质功能标签 ID，对应源筛选配置 category=4 的记录编号（200 起）',
    )
    name: str = Field(description='特质功能标签名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'somua_ability_tag'


class SomuaAbilityTagLink(SQLModel, table=True):
    __tablename__: ClassVar[str] = 'somua_ability_tag_link'  # pyright: ignore

    ability_id: int = Field(foreign_key='somua_ability.id', primary_key=True)
    tag_id: int = Field(foreign_key='somua_ability_tag.id', primary_key=True)

    ability: 'SomuaAbilityORM' = Relationship(back_populates='tag_links')
    tag: 'SomuaAbilityTagORM' = Relationship(back_populates='ability_links')


class SomuaAbilityTagORM(SomuaAbilityTag, table=True):
    ability_links: list['SomuaAbilityTagLink'] = Relationship(back_populates='tag')


class SomuaAbilityBase(BaseResModel):
    id: int = Field(
        primary_key=True,
        description='苏摩特质词条 ID；效果词条从 30001 起（源 type=3），移动词条从 40001 起（源 type=2）',
    )
    name: str = Field(description='苏摩特质词条名称（通常附带 I / II / III 阶后缀）')
    desc: str = Field(
        description='苏摩特质词条描述原文，可能包含方括号动态公式与客户端图标占位标签'
    )
    kind: SomuaAbilityKind = Field(
        description='特质大类：movement 为移动方式词条（源 type=2），effect 为战斗效果词条（源 type=3）'
    )
    rarity: int = Field(
        description='特质稀有度品阶（1=I阶，2=II阶，3=III阶）；1~2 阶出自普通词条池，3 阶出自高阶词条池'
    )
    params: list[int] = Field(
        description='特质数值参数列表（由源配置 value1~value6 去除末尾 0 整理，各项含义随词条机制而异）',
        sa_type=JSON,
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'somua_ability'


class SomuaAbility(
    SomuaAbilityBase,
    BaseAPIResource,
    summary='苏摩特质',
    group=ResourceGroup.SOMUA,
):
    """苏摩乱斗竞技场特质（能力词条）资源，统一涵盖移动方式词条与战斗效果词条。

    已过滤源配置中仅供占位的默认条目（`id=30000`、`id=40000`）；支持通过 `kind` 区分移动/效果词条，通过 `tags` 查看所属功能标签。
    """

    tags: list[SomuaAbilityTag] = Field(
        description='该特质归属的功能标签列表（源自客户端筛选配置 category=4，按标签 ID 升序排列）'
    )


class SomuaAbilityORM(SomuaAbilityBase, table=True):
    tag_links: list['SomuaAbilityTagLink'] = Relationship(
        back_populates='ability',
        sa_relationship_kwargs={'order_by': 'SomuaAbilityTagLink.tag_id'},
    )
