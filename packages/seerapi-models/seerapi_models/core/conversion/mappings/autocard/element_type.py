"""API 映射与转换契约。"""

from seerapi_models.autocard.element_type import (
    AutocardElementType,
    AutocardElementTypeORM,
)

from ...registry import register


@register(AutocardElementTypeORM)
def convert_autocard_element_type(
    source: AutocardElementTypeORM,
) -> AutocardElementType:
    return AutocardElementType(
        id=source.id,
        name=source.name,
    )
