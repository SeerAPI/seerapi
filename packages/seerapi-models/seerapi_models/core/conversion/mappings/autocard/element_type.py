"""API 映射与转换契约。"""

from seerapi_models.autocard.element_type import (
    AutocardElementType,
    AutocardElementTypeORM,
)

from ...registry import register

register(AutocardElementTypeORM, AutocardElementType)
