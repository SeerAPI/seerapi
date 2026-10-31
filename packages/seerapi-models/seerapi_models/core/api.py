"""API 资源发布声明；不依赖具体的 Web 框架。"""

from collections.abc import Callable
from dataclasses import dataclass, field
from inspect import isabstract
from typing import Generic, TypeVar, cast

from seerapi_models.build_model import BaseResModel

TResource = TypeVar('TResource', bound=BaseResModel)


@dataclass(frozen=True)
class ResourceSpec(Generic[TResource]):
    model: type[TResource]
    summary: str | None = None
    name_field: frozenset[str] = field(default_factory=frozenset)


_resources: dict[type[BaseResModel], ResourceSpec] = {}


def api_resource(
    *, summary: str | None = None
) -> Callable[[type[TResource]], type[TResource]]:
    """发布一个 API 模型（子类不会自动继承发布声明）。"""

    def decorate(model: type[TResource]) -> type[TResource]:
        if not issubclass(model, BaseResModel) or isabstract(model):
            raise TypeError('API 资源必须是具体的 BaseResModel 子类')
        if model.model_config.get('table'):
            raise TypeError('请在非 ORM 模型上标注 api_resource。')
        if model in _resources:
            raise ValueError(f'{model.__name__} 已声明为 API 资源')
        _resources[model] = ResourceSpec(model, summary)
        return model

    return decorate


def get_api_resource(model: type[TResource]) -> ResourceSpec[TResource] | None:
    """获取传入模型的 API 声明。"""
    return cast(ResourceSpec[TResource] | None, _resources.get(model))


def get_api_resources() -> tuple[ResourceSpec, ...]:
    """返回已导入模型的 API 声明。"""
    return tuple(_resources.values())
