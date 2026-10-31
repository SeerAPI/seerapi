"""ORM → API 转换基础函数；检查属性状态时不会触发加载。"""

from collections.abc import Callable, Iterable
from functools import wraps
from typing import Any, Concatenate, ParamSpec, TypeVar

from pydantic import ValidationError
from sqlalchemy import inspect
from sqlalchemy.orm import InstanceState
from sqlalchemy.orm.base import NO_VALUE

T = TypeVar('T')
R = TypeVar('R')
P = ParamSpec('P')


def api_conversion(
    method: Callable[Concatenate[T, P], R],
) -> Callable[Concatenate[T, P], R]:
    """将 API 校验失败统一包装为转换异常。"""

    @wraps(method)
    def wrapped(source: T, *args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return method(source, *args, **kwargs)
        except ValidationError as exc:
            error = exc.errors()[0]
            path = '.'.join(str(part) for part in error['loc'])
            reason = f'API 字段校验失败（校验类型：{error["type"]}）'
            raise APIConversionError(source, path, reason) from exc

    return wrapped


class APIConversionError(ValueError):
    """转换时无法从已加载的 ORM 状态取得有效值。"""

    def __init__(self, source: object, path: str, reason: str) -> None:
        state = _state(source)
        self.source_model = type(source).__name__
        self.resource_id = state.dict.get('id', state.identity)
        self.path = path
        self.reason = reason
        super().__init__(f'{self.source_model}[{self.resource_id!r}].{path}: {reason}')


def require_loaded(
    source: object, *names: str, parent: object | None = None, path: str = ''
) -> None:
    """读取属性描述符前，拒绝未加载或已过期的属性。"""
    state = _state(source)
    for name in names:
        if name in state.expired_attributes:
            raise APIConversionError(
                parent if parent is not None else source,
                f'{path}.{name}' if path else name,
                '属性已过期',
            )
        if state.attrs[name].loaded_value is NO_VALUE:
            raise APIConversionError(
                parent if parent is not None else source,
                f'{path}.{name}' if path else name,
                '属性尚未加载',
            )


def required(value: T | None, source: object, path: str) -> T:
    if value is None:
        raise APIConversionError(source, path, '缺少必需数据')
    return value


def convert_model(value: Any | None, source: object, path: str) -> Any:
    try:
        from .registry import build_api

        return build_api(required(value, source, path))
    except APIConversionError as exc:
        if exc.source_model == type(source).__name__ and exc.path == path:
            raise
        raise APIConversionError(source, f'{path}.{exc.path}', exc.reason) from exc


def convert_optional(value: Any | None, source: object, path: str) -> Any:
    return None if value is None else convert_model(value, source, path)


def convert_many(values: Iterable[Any], source: object, path: str) -> list[Any]:
    return [
        convert_model(value, source, f'{path}[{index}]')
        for index, value in enumerate(values)
    ]


def ordered(values: Iterable[T], key: str, source: object, path: str) -> list[T]:
    """按指定的位置字段排序，不触发隐式数据库读取。"""
    items = list(values)
    for index, item in enumerate(items):
        try:
            require_loaded(item, key)
        except APIConversionError as exc:
            raise APIConversionError(
                source, f'{path}[{index}].{key}', exc.reason
            ) from exc

    def position(item: T) -> int:
        value = _state(item).attrs[key].loaded_value
        if not isinstance(value, int):
            raise APIConversionError(source, path, f'{key} 必须为整数')
        return value

    return sorted(items, key=position)


def loaded_id(value: object, source: object, path: str, field: str = 'id') -> int:
    try:
        require_loaded(value, field)
    except APIConversionError as exc:
        raise APIConversionError(source, f'{path}.{field}', exc.reason) from exc
    identity = _state(value).attrs[field].loaded_value
    if not isinstance(identity, int):
        raise APIConversionError(source, f'{path}.{field}', '缺少必需的整数 ID')
    return identity


def _state(source: object) -> InstanceState[object]:
    state = inspect(source)
    if not isinstance(state, InstanceState):
        raise TypeError('ORM 转换需要已映射的实例')
    return state
