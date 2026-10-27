"""API 映射与转换契约。"""

from seerapi_models.autocard.card import Autocard
from seerapi_models.autocard.element_type import (
    AutocardElementType,
    AutocardElementTypeORM,
)
from seerapi_models.autocard.role import AutocardRole
from seerapi_models.common import ResourceRef

from ...plans import REFERENCE, ConversionPlan, Relation
from ...registry import register
from ...state import loaded_id


@register(
    AutocardElementTypeORM,
    ConversionPlan(
        relations=(
            Relation('autocard', REFERENCE),
            Relation('role', REFERENCE),
        ),
    ),
)
def convert_autocard_element_type(
    source: AutocardElementTypeORM,
) -> 'AutocardElementType':

    return AutocardElementType(
        id=source.id,
        name=source.name,
        autocard=[
            ResourceRef.from_model(
                Autocard, id=loaded_id(item, source, 'autocard', 'id')
            )
            for item in source.autocard
        ],
        role=[
            ResourceRef.from_model(
                AutocardRole, id=loaded_id(item, source, 'role', 'id')
            )
            for item in source.role
        ],
    )
