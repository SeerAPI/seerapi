"""转换分派；计划字段是写入契约，映射函数只需写特殊字段。"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import wraps
from typing import Any, TypeVar, cast, get_args, get_type_hints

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

    @property
    def result_type(self) -> object:
        """目标类型只由包装函数的返回注解保存，避免另存一份而漂移。"""
        return get_type_hints(self.build)['return']


_conversions: dict[type, Conversion] = {}


@dataclass(frozen=True)
class ConversionInfo:
    """供生成器读取的转换签名，不暴露可变注册表或内部构建函数。"""

    source_type: type
    result_type: object


def get_conversions() -> tuple[ConversionInfo, ...]:
    """加载内置转换，并返回注册时记录的 ORM → API 关系。"""
    from . import mappings  # noqa: F401

    return tuple(
        ConversionInfo(conversion.source_type, conversion.result_type)
        for conversion in _conversions.values()
    )


def register(
    source_type: type[T],
    result_type: type[BaseModel] | None = None,
    *,
    plan: ConversionPlan = ConversionPlan(),
    build: Callable[[T], BaseModel] | None = None,
    infer_fields: bool = True,
    exclude_fields: tuple[str, ...] = (),
) -> None:
    """登记一个 ORM → API 转换。

    直通转换写作 register(SourceORM, API)；特殊映射写作 register(SourceORM, build=fn)，
    目标类型取 fn 的返回注解，只声明一次。
    直通时复制源与目标的同名字段，不写构造函数；目标有源模型没有的必需字段时注册期
    即报错，应改为传入 build。
    传入 build 时，计划字段仍自动推断并作为写入契约，build 只需写特殊字段；构造后，
    计划内但未显式写入的同名字段会从 ORM 自动补齐。
    """
    _validate_model(source_type, '转换源')
    _ensure_new(source_type)

    if build is None:
        if result_type is None:
            raise TypeError('直通转换必须提供目标类型')
        _validate_model(result_type, '转换目标', forbids_table=True)
        if plan != ConversionPlan() or not infer_fields:
            raise TypeError('直通转换不接受 plan 或 infer_fields=False；请传入 build')
        fields = tuple(
            name
            for name in _shared_fields(source_type, result_type)
            if name not in exclude_fields
        )
        missing = sorted(
            name
            for name, field in result_type.model_fields.items()
            if field.is_required() and name not in fields
        )
        if missing:
            raise TypeError(
                f'{source_type.__name__} → {result_type.__name__} 缺少同名字段：'
                f'{", ".join(missing)}，请传入 build'
            )

        def copy_fields(source: T) -> BaseModel:
            return result_type(**{name: getattr(source, name) for name in fields})

        copy_fields.__annotations__ = {'source': source_type, 'return': result_type}
        build = copy_fields
        contract = ConversionPlan(fields=fields)
    else:
        if result_type is not None:
            raise TypeError('传入 build 时目标类型由返回注解决定，不要再传 result_type')
        annotation = get_type_hints(build).get('return')
        if not (isinstance(annotation, type) and issubclass(annotation, BaseModel)):
            raise TypeError(
                f'{getattr(build, "__name__", "build")} 必须标注 BaseModel 子类的返回类型'
            )
        result_type = annotation
        _validate_model(result_type, '转换目标', forbids_table=True)
        fields = _shared_fields(source_type, result_type) if infer_fields else ()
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

    _register(source_type, result_type, contract, build)


def _validate_model(value: object, role: str, *, forbids_table: bool = False) -> None:
    if not (isinstance(value, type) and issubclass(value, BaseModel)):
        raise TypeError(f'{role}必须是 Pydantic 模型类')
    if forbids_table and value.model_config.get('table'):
        raise TypeError(f'{role}不能是 ORM 表模型')


def _ensure_new(source_type: type) -> None:
    if source_type in _conversions:
        raise ValueError(f'{source_type.__name__} 的 API 转换定义重复注册')


def _register(
    source_type: type,
    result_type: object,
    contract: ConversionPlan,
    build: Callable[[Any], Any],
) -> None:
    _conversions[source_type] = Conversion(
        source_type, contract, _wrap(result_type, contract, build)
    )


def _wrap(
    result_type: object, contract: ConversionPlan, build: Callable[[T], R]
) -> Callable[[T], R]:
    @wraps(build)
    @api_conversion
    def wrapped(source: T) -> R:
        from .validation import validate_plan

        validate_plan(source, contract)
        return _complete_plan_fields(source, contract, build(source))

    # 目标类型以注册参数为唯一事实，同步到包装函数的返回注解，避免两个表示漂移。
    wrapped.__annotations__ = {
        **getattr(build, '__annotations__', {}),
        'return': result_type,
    }
    return wrapped


def _complete_plan_fields(source: Any, contract: ConversionPlan, result: R) -> R:
    """补齐计划内、目标模型有、构造时未显式写入的同名字段。

    计划字段来自 ORM 与 API 模型的同名字段，因此新增可选字段不需要改映射；
    显式写入的值始终优先，需要保留目标默认值的字段用 exclude_fields 排除。
    """
    if not isinstance(result, BaseModel):
        return result
    target = type(result)
    source_fields = type(source).model_fields
    missing = tuple(
        name
        for name in contract.fields
        if name in target.model_fields
        and name in source_fields
        and name not in result.model_fields_set
    )
    if not missing:
        return result
    # 重新构造以对补齐值执行完整校验；显式值原样保留。
    provided = {
        name: getattr(result, name)
        for name in target.model_fields
        if name in result.model_fields_set
    }
    copied = {name: getattr(source, name) for name in missing}
    return cast(R, target(**{**copied, **provided}))


def _shared_fields(source_type: type, result_type: object) -> tuple[str, ...]:
    """推导返回模型与源模型同名的字段；联合返回取交集。"""
    targets = [
        target
        for target in (get_args(result_type) or (result_type,))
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
