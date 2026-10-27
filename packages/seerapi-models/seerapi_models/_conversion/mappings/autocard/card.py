"""API 映射与转换契约。"""

from seerapi_models.autocard.card import (
    Autocard,
    AutocardCardType,
    AutocardCardTypeORM,
    AutocardORM,
)
from seerapi_models.autocard.element_type import AutocardElementType
from seerapi_models.common import ResourceRef

from ...plans import REFERENCE, ConversionPlan, Relation
from ...registry import register
from ...state import APIConversionError, loaded_id, required


@register(
    AutocardORM,
    ConversionPlan(
        fields=('type_id', 'element_type_id', 'awaken_card_id'),
        relations=(Relation('non_awaken_card', REFERENCE),),
    ),
)
def convert_autocard(source: AutocardORM) -> 'Autocard':
    if source.type_id not in (1, 2, 3, 4):
        raise APIConversionError(
            source, 'type_id', f'不支持的卡牌类型：{source.type_id}'
        )
    return Autocard(
        type=ResourceRef.from_model(
            AutocardCardType, id=required(source.type_id, source, 'type_id')
        ),
        element_type=ResourceRef.from_model(
            AutocardElementType,
            id=required(source.element_type_id, source, 'element_type_id'),
        ),
        id=source.id,
        name=source.name,
        description=source.description,
        level=source.level,
        cost=source.cost,
        is_token=source.is_token,
        attack=source.attack,
        health=source.health,
        is_awakened=source.is_awakened,
        awaken_card=ResourceRef.from_model(
            Autocard, id=required(source.awaken_card_id, source, 'awaken_card_id')
        )
        if source.awaken_card_id is not None
        else None,
        non_awaken_card=ResourceRef.from_model(
            Autocard, id=loaded_id(source.non_awaken_card, source, 'non_awaken_card')
        )
        if source.non_awaken_card is not None
        else None,
    )


@register(
    AutocardCardTypeORM,
    ConversionPlan(relations=(Relation('autocard', REFERENCE),)),
)
def convert_autocard_card_type(source: AutocardCardTypeORM) -> 'AutocardCardType':
    return AutocardCardType(
        id=source.id,
        name=source.name,
        autocard=[
            ResourceRef.from_model(
                Autocard, id=loaded_id(item, source, 'autocard', 'id')
            )
            for item in source.autocard
        ],
    )
