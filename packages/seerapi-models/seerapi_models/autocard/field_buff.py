from typing import ClassVar

from sqlmodel import Field, Relationship, SQLModel

from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup


class Buff(SQLModel):
    """群星牌圣域场地在某一阶段可选的单个增益效果项。"""

    name: str = Field(description='圣域 Buff 名称')
    description: str = Field(description='圣域 Buff 描述')
    open_turn: int = Field(
        description='该Buff可被选择的最早回合（即从第几回合起可开放选择）'
    )


class BaseAutocardField(BaseResModel):
    """群星牌圣域Buff"""

    name: str = Field(description='圣域名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'autocard_field'


class AutocardField(
    BaseAutocardField,
    BaseAPIResource,
    summary='群星牌圣域Buff',
    group=ResourceGroup.AUTOCARD,
):
    """群星牌圣域场地 Buff 资源，按阶段提供每阶段可选的场地增益列表。"""

    buffs_by_stage: dict[int, list[Buff]] = Field(
        description='Buff阶段，包含每个阶段的所有可选项'
    )


class AutocardFieldORM(BaseAutocardField, table=True):
    buffs: list['AutocardFieldBuffORM'] = Relationship(
        back_populates='field',
        sa_relationship_kwargs={
            'order_by': '[AutocardFieldBuffORM.stage, AutocardFieldBuffORM.id]'
        },
    )


class AutocardFieldBuffORM(Buff, table=True):
    __tablename__: ClassVar[str] = 'autocard_field_buff'  # pyright: ignore
    id: int | None = Field(default=None, primary_key=True, exclude=True)

    stage: int = Field(description='Buff所属的阶段')
    field_id: int = Field(description='圣域ID', foreign_key='autocard_field.id')
    field: 'AutocardFieldORM' = Relationship(back_populates='buffs')
