from typing import Optional

from sqlmodel import Field, Relationship, SQLModel

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef

from .element_type import AutocardElementType, AutocardElementTypeORM


def card_is_spell(type_id: int) -> bool:
    return type_id in (2, 4)


class AutocardBase(BaseResModel):
    name: str = Field(description='卡牌名称')
    description: str = Field(description='卡牌描述')
    level: int = Field(description='卡牌等级')
    cost: int = Field(description='卡牌费用')
    is_token: bool = Field(description='该卡牌是否是衍生卡')

    @classmethod
    def resource_name(cls) -> str:
        return 'autocard'


class AutocardResRefs(SQLModel):
    type: ResourceRef['AutocardCardType'] = Field(description='卡牌类型')
    element_type: ResourceRef['AutocardElementType'] = Field(description='卡牌元素属性')


class PetAutocard(AutocardBase, AutocardResRefs):
    attack: int = Field(description='卡牌攻击力')
    health: int = Field(description='卡牌生命值')
    is_awakened: bool = Field(description='该卡牌是否是觉醒后的卡牌')
    awaken_card: ResourceRef['Autocard'] | None = Field(
        default=None, description='该卡牌的觉醒版本，当卡牌不能觉醒时为null'
    )
    non_awaken_card: ResourceRef['Autocard'] | None = Field(
        default=None,
        description='该卡牌的非觉醒版本，仅当该卡牌为觉醒后的精灵卡时有效',
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'autocard_petcard'


class SpellAutocard(AutocardBase, AutocardResRefs):
    @classmethod
    def resource_name(cls) -> str:
        return 'autocard_spellcard'


class Autocard(AutocardBase, AutocardResRefs):
    attack: int | None = Field(
        default=None, description='卡牌攻击力，仅当该卡牌为精灵卡时有效'
    )
    health: int | None = Field(
        default=None, description='卡牌生命值，仅当该卡牌为精灵卡时有效'
    )
    is_awakened: bool = Field(
        default=None, description='该卡牌是否是觉醒后的卡牌，仅当该卡牌为精灵卡时有效'
    )
    awaken_card: ResourceRef['Autocard'] | None = Field(
        default=None, description='该卡牌的觉醒版本，仅当该卡牌为精灵卡时有效'
    )
    non_awaken_card: ResourceRef['Autocard'] | None = Field(
        default=None,
        description='该卡牌的非觉醒版本，仅当该卡牌为觉醒后的精灵卡时有效',
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'autocard'


class AutocardORM(AutocardBase, table=True):
    attack: int | None = Field(
        default=None, description='卡牌攻击力，仅当该卡牌为精灵卡时有效'
    )
    health: int | None = Field(
        default=None, description='卡牌生命值，仅当该卡牌为精灵卡时有效'
    )
    is_awakened: bool = Field(
        description='该卡牌是否是觉醒后的卡牌，仅当该卡牌为精灵卡时有效'
    )
    type_id: int = Field(foreign_key='autocard_cardtype.id')
    type: 'AutocardCardTypeORM' = Relationship(back_populates='autocard')
    element_type_id: int = Field(foreign_key='autocard_element_type.id')
    element_type: 'AutocardElementTypeORM' = Relationship(back_populates='autocard')
    awaken_card_id: int | None = Field(default=None, foreign_key='autocard.id')
    awaken_card: Optional['AutocardORM'] = Relationship(
        back_populates='non_awaken_card',
        sa_relationship_kwargs={
            'foreign_keys': '[AutocardORM.awaken_card_id]',
            'primaryjoin': 'AutocardORM.awaken_card_id == AutocardORM.id',
            'remote_side': 'AutocardORM.id',
            'uselist': False,
        },
    )
    non_awaken_card: Optional['AutocardORM'] = Relationship(
        back_populates='awaken_card',
        sa_relationship_kwargs={
            'uselist': False,
        },
    )


class BaseAutocardCardType(BaseResModel):
    name: str = Field(description='类型名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'autocard_cardtype'


class AutocardCardType(BaseAutocardCardType):
    autocard: list[ResourceRef['Autocard']] = Field(description='卡牌列表')


class AutocardCardTypeORM(BaseAutocardCardType, table=True):
    autocard: list['AutocardORM'] = Relationship(back_populates='type')
