"""从发布声明和转换签名生成资源绑定。"""

from collections.abc import Iterable
from dataclasses import dataclass
import re
from typing import get_args

from sqlalchemy import inspect

from seerapi_models.core.api import ResourceSpec, get_api_resources
from seerapi_models.core.conversion import ConversionInfo, get_conversions

from .queries import QuerySpec, resolve_queries


@dataclass(frozen=True)
class ResourceBinding:
    resource: ResourceSpec
    conversion: ConversionInfo
    query: QuerySpec | None = None

    @property
    def name(self) -> str:
        return self.resource.model.resource_name()


def resolve_resources(
    resources: Iterable[ResourceSpec] | None = None,
) -> tuple[ResourceBinding, ...]:
    """解析唯一的直接转换；不猜测联合类型或可空结果的查询语义。"""
    conversions = get_conversions()
    published = get_api_resources()
    declarations = published if resources is None else tuple(resources)
    queries = resolve_queries(
        (resource.model for resource in declarations),
        (resource.model for resource in published),
    )
    bindings = []
    names: set[str] = set()
    for resource in declarations:
        name = resource.model.resource_name()
        if not re.fullmatch(r'[a-z][a-z0-9_]*', name):
            raise ValueError(f'资源名必须是小写字母、数字和下划线：{name!r}')
        if name in names:
            raise ValueError(f'API 资源路径重复：/{name}')
        names.add(name)
        candidates = [
            conversion
            for conversion in conversions
            if conversion.result_type is resource.model
        ]
        if not candidates:
            indirect = any(
                resource.model in get_args(conversion.result_type)
                for conversion in conversions
            )
            reason = '不支持联合类型或可空转换' if indirect else '没有匹配的转换'
            raise ValueError(f'{resource.model.__name__}：{reason}')
        if len(candidates) != 1:
            raise ValueError(f'{resource.model.__name__} 的转换不唯一')
        conversion = candidates[0]
        mapper = inspect(conversion.source_type, raiseerr=False)
        if mapper is None or len(mapper.primary_key) != 1:
            raise ValueError(f'{name} 的来源必须是具有单个 id 主键的 ORM 模型')
        if mapper.get_property_by_column(mapper.primary_key[0]).key != 'id':
            raise ValueError(f'{name} 的来源必须使用 id 主键')
        query = queries.get(resource.model)
        bindings.append(ResourceBinding(resource, conversion, query))
    return tuple(sorted(bindings, key=lambda binding: binding.name))
