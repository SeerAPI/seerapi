from typing import Optional

from sqlmodel import Field, Relationship

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField

from .element_type import AutocardElementType, AutocardElementTypeORM


def card_is_spell(type_id: int) -> bool:
    return type_id in (2, 4)


class AutocardBase(BaseResModel):
    card_path: str | None = AssetPathField(
        template=asset_routes.AUTOCARD_CARD.template(),
        description='群星牌卡牌图像相对路径',
    )

    name: str = Field(description='卡牌名称')
    description: str = Field(description='卡牌描述')
    level: int = Field(description='卡牌等级')
    cost: int = Field(description='卡牌费用')
    is_token: bool = Field(description='该卡牌是否是衍生卡')

    @classmethod
    def resource_name(cls) -> str:
        return 'autocard'


class Autocard(
    AutocardBase,
    BaseAPIResource,
    summary='群星牌卡牌',
    group=ResourceGroup.AUTOCARD,
):
    """群星牌卡牌资源，统一包含精灵卡、魔法卡及衍生卡数据。

    可通过内嵌的 `type` 区分卡牌类型；`attack`、`health`、`awaken_card`、`non_awaken_card` 等字段仅在精灵卡中有效。
    """

    attack: int | None = Field(
        default=None, description='卡牌攻击力，仅当该卡牌为精灵卡时有效，否则为 null'
    )
    health: int | None = Field(
        default=None, description='卡牌生命值，仅当该卡牌为精灵卡时有效，否则为 null'
    )
    is_awakened: bool = Field(
        description='该卡牌是否为觉醒后的精灵卡；魔法卡固定为 false'
    )
    awaken_card: ResourceRef['Autocard'] | None = Field(
        default=None,
        description='该卡牌的觉醒版本，仅当该卡牌为可觉醒的精灵卡时有效，否则为 null',
    )
    non_awaken_card: ResourceRef['Autocard'] | None = Field(
        default=None,
        description='该卡牌的非觉醒版本，仅当该卡牌为觉醒后的精灵卡时有效，否则为 null',
    )
    element_type: 'AutocardElementType' = Field(description='卡牌元素属性')
    type: 'AutocardCardType' = Field(description='卡牌类型')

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
        description='该卡牌是否为觉醒后的精灵卡；魔法卡固定为 false'
    )
    type_id: int = Field(foreign_key='autocard_cardtype.id', index=True)
    type: 'AutocardCardTypeORM' = Relationship(back_populates='autocards')
    element_type_id: int = Field(foreign_key='autocard_element_type.id', index=True)
    element_type: 'AutocardElementTypeORM' = Relationship(back_populates='autocards')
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


class AutocardCardType(BaseResModel):
    """群星牌卡牌 API 中内嵌的卡牌类型分类。"""

    id: int = Field(
        primary_key=True,
        description='卡牌类型编号：1=精灵卡，2=魔法卡，3=衍生精灵卡，4=衍生魔法卡',
    )
    name: str = Field(description='卡牌类型名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'autocard_cardtype'


class AutocardCardTypeORM(AutocardCardType, table=True):
    autocards: list['AutocardORM'] = Relationship(back_populates='type')
