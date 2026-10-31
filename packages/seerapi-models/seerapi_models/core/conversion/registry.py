"""转换分派；各资源的注册定义与映射函数放在一起维护。"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import wraps
from typing import Any, TypeVar, get_args, get_type_hints

from pydantic import BaseModel

from .plans import ConversionPlan
from .state import api_conversion

T = TypeVar('T')
R = TypeVar('R')


@dataclass(frozen=True)
class Conversion:
    source_type: type
    plan: ConversionPlan
    build: Callable[[Any], Any]


_conversions: dict[type, Conversion] = {}


@dataclass(frozen=True)
class ConversionInfo:
    """供生成器读取的转换签名，不暴露可变注册表或内部构建函数。"""

    source_type: type
    result_type: object


def get_conversions() -> tuple[ConversionInfo, ...]:
    """加载内置转换，并读取函数注解中已有的 ORM → API 关系。"""
    from . import mappings  # noqa: F401

    return tuple(
        ConversionInfo(
            conversion.source_type,
            get_type_hints(conversion.build)['return'],
        )
        for conversion in _conversions.values()
    )


def register(
    source_type: type[T],
    plan: ConversionPlan = ConversionPlan(),
    *,
    infer_fields: bool = True,
    exclude_fields: tuple[str, ...] = (),
) -> Callable[[Callable[[T], R]], Callable[[T], R]]:
    def decorate(build: Callable[[T], R]) -> Callable[[T], R]:
        if source_type in _conversions:
            raise ValueError(f'{source_type.__name__} 的 API 转换定义重复注册')
        fields = _shared_fields(source_type, build) if infer_fields else ()
        contract = replace(
            plan,
            fields=tuple(
                dict.fromkeys(
                    (
                        *(name for name in fields if name not in exclude_fields),
                        *plan.fields,
                    )
                )
            ),
        )

        @wraps(build)
        @api_conversion
        def wrapped(source: T) -> R:
            from .validation import validate_plan

            validate_plan(source, contract)
            return build(source)

        _conversions[source_type] = Conversion(source_type, contract, wrapped)
        return wrapped

    return decorate


def _shared_fields(source_type: type, build: Callable) -> tuple[str, ...]:
    """只推导所有返回分支共有的同名字段，特殊映射依赖由契约补充。"""
    annotation = get_type_hints(build)['return']
    targets = [
        target
        for target in (get_args(annotation) or (annotation,))
        if isinstance(target, type) and issubclass(target, BaseModel)
    ]
    if not targets:
        return ()
    common = set.intersection(*(set(target.model_fields) for target in targets))
    return tuple(name for name in source_type.model_fields if name in common)


def get_conversion(source_type: type) -> Conversion:
    # 延迟导入，等待模型包完成循环关联的定义。
    from . import mappings  # noqa: F401

    for cls in source_type.__mro__:
        conversion = _conversions.get(cls)
        if conversion is not None:
            return conversion
    raise TypeError(f'{source_type.__name__} 未定义 API 转换')


def build_api(source: object) -> Any:
    """仅使用已加载状态构造 API 模型；对外通过异步 to_api 调用。"""
    return get_conversion(type(source)).build(source)
