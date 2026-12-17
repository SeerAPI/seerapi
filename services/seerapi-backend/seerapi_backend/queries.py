"""后端列表参数与资源筛选函数的注册和校验。"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from inspect import (
    Parameter,
    get_annotations,
    isasyncgenfunction,
    iscoroutinefunction,
    isgeneratorfunction,
    signature,
)
from typing import Generic, Literal, TypeVar, get_type_hints

from pydantic import AliasChoices, BaseModel, ConfigDict, Field
from sqlmodel import SQLModel
from sqlmodel.sql.expression import SelectOfScalar

from seerapi_models.core.api import BaseAPIResource


class ListQuery(BaseModel):
    """列表端点的完整查询输入；资源参数模型应继承此类。"""

    model_config = ConfigDict(extra='forbid')

    ids: list[int] = Field(default_factory=list, description='资源 ID 列表')
    order: Literal['asc', 'desc'] = Field(
        default='asc', description='按资源 ID 的排序方向'
    )
    offset: int = Field(default=0, ge=0, description='跳过的资源数量')
    limit: int = Field(default=20, ge=1, le=100, description='最多返回的资源数量')


TSource = TypeVar('TSource', bound=SQLModel)
TQuery = TypeVar('TQuery', bound=ListQuery)
TFilter = TypeVar('TFilter', bound=Callable[..., SelectOfScalar])


@dataclass(frozen=True)
class QuerySpec(Generic[TSource, TQuery]):
    params_model: type[TQuery]
    apply: Callable[[SelectOfScalar[TSource], TQuery], SelectOfScalar[TSource]]


_queries: dict[type[BaseAPIResource], Callable[..., SelectOfScalar]] = {}


def resource_query(resource: type[BaseAPIResource]) -> Callable[[TFilter], TFilter]:
    """注册同步筛选函数；创建应用时解析注解，装饰器保留原函数。"""
    if (
        not isinstance(resource, type)
        or not issubclass(resource, BaseAPIResource)
        or resource.model_config.get('table')
    ):
        raise TypeError('查询目标必须是 API 资源模型')

    def decorate(function: TFilter) -> TFilter:
        if resource in _queries:
            raise ValueError(f'{resource.__name__} 的查询重复注册')
        _queries[resource] = function
        return function

    return decorate


def _validate_params(model: type[ListQuery]) -> None:
    reserved = set(ListQuery.model_fields)
    for base in model.__mro__:
        if base is ListQuery:
            break
        if reserved.intersection(get_annotations(base)):
            raise TypeError(
                '查询模型不能重新定义公共列表字段 ids、order、offset、limit'
            )
    names: set[str] = set()
    for name, field in model.model_fields.items():
        if name in reserved and (
            field.alias not in (None, name)
            or field.validation_alias not in (None, name)
        ):
            raise TypeError('查询模型不能修改公共列表字段的别名')
        aliases = {field.alias or name}
        if isinstance(field.validation_alias, str):
            aliases.add(field.validation_alias)
        elif isinstance(field.validation_alias, AliasChoices):
            aliases.update(
                alias
                for alias in field.validation_alias.choices
                if isinstance(alias, str)
            )
        for parameter in aliases:
            if parameter in names or (name not in reserved and parameter in reserved):
                raise TypeError(f'查询参数名称冲突：{parameter}')
            names.add(parameter)


def _resolve_query(function: Callable[..., SelectOfScalar]) -> QuerySpec:
    if any(
        check(function)
        for check in (iscoroutinefunction, isgeneratorfunction, isasyncgenfunction)
    ):
        raise TypeError('筛选函数必须是同步函数，返回查询语句')
    parameters = tuple(signature(function).parameters.values())
    if len(parameters) != 2 or any(
        parameter.kind
        not in (Parameter.POSITIONAL_ONLY, Parameter.POSITIONAL_OR_KEYWORD)
        or parameter.default is not Parameter.empty
        for parameter in parameters
    ):
        raise TypeError('筛选函数必须接收查询语句和参数模型两个必填位置参数')
    try:
        hints = get_type_hints(function)
    except (NameError, TypeError) as error:
        raise TypeError(f'无法解析筛选函数 {function.__qualname__} 的注解') from error
    # SelectOfScalar 沿用 SQLAlchemy 的运行时泛型擦除；实体一致性在执行前检查。
    if (
        hints.get(parameters[0].name) is not SelectOfScalar
        or hints.get('return') is not SelectOfScalar
    ):
        raise TypeError('筛选函数的输入语句和返回值必须标注为 SelectOfScalar')
    model = hints.get(parameters[1].name)
    if not isinstance(model, type) or not issubclass(model, ListQuery):
        raise TypeError('查询参数模型必须继承 ListQuery')
    _validate_params(model)
    return QuerySpec(model, function)


def resolve_queries(
    resources: Iterable[type[BaseAPIResource]],
    published: Iterable[type[BaseAPIResource]],
) -> dict[type[BaseAPIResource], QuerySpec]:
    """只绑定本次启用的资源，但拒绝指向未发布资源的注册。"""
    selected = set(resources)
    available = selected.union(published)
    for resource in _queries:
        if resource not in available:
            raise ValueError(f'{resource.__name__} 的查询目标未发布')
    return {
        resource: _resolve_query(function)
        for resource, function in _queries.items()
        if resource in selected
    }
