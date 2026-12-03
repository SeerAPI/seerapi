"""响应 JSON 校验与绑定模型递归挂载。"""

from functools import cache
from typing import TYPE_CHECKING, Any, TypeVar

from pydantic import BaseModel, TypeAdapter

from .bound import BoundModel

if TYPE_CHECKING:
    from .assets import AssetClient

T = TypeVar('T')


@cache
def _get_adapter(response_type: Any) -> TypeAdapter[Any]:
    return TypeAdapter(response_type)


def validate_json_response(content: bytes, response_type: Any) -> Any:
    """使用缓存的 TypeAdapter 直接从响应字节反序列化并校验。"""
    return _get_adapter(response_type).validate_json(content)


def bind_asset_client(value: T, asset_client: 'AssetClient') -> T:
    """递归为响应对象树中的 BoundModel 实例绑定 AssetClient。"""
    if isinstance(value, BoundModel):
        value._bind_assets(asset_client)
        for field_name in type(value).model_fields:
            field_val = getattr(value, field_name)
            if isinstance(field_val, (BoundModel, BaseModel, list, tuple, dict)):
                bind_asset_client(field_val, asset_client)
    elif isinstance(value, BaseModel):
        for field_name in type(value).model_fields:
            field_val = getattr(value, field_name)
            if isinstance(field_val, (BoundModel, BaseModel, list, tuple, dict)):
                bind_asset_client(field_val, asset_client)
    elif isinstance(value, (list, tuple)):
        for item in value:
            if isinstance(item, (BoundModel, BaseModel, list, tuple, dict)):
                bind_asset_client(item, asset_client)
    elif isinstance(value, dict):
        for item in value.values():
            if isinstance(item, (BoundModel, BaseModel, list, tuple, dict)):
                bind_asset_client(item, asset_client)
    return value
