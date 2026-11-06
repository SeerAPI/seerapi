"""API 资源类型、类声明参数与资源目录。"""

from dataclasses import dataclass
from inspect import isabstract
from typing import Any, Generic, TypeVar, cast
from typing_extensions import dataclass_transform

from sqlmodel import Field
from sqlmodel.main import FieldInfo, SQLModelMetaclass

from seerapi_models.build_model import BaseResModel

TResource = TypeVar('TResource', bound='BaseAPIResource')


@dataclass(frozen=True)
class ResourceSpec(Generic[TResource]):
    model: type[TResource]
    summary: str | None = None


_resources: dict[type['BaseAPIResource'], ResourceSpec['BaseAPIResource']] = {}


@dataclass_transform(kw_only_default=True, field_specifiers=(Field, FieldInfo))
class _APIResourceMeta(SQLModelMetaclass):
    """在 SQLModel 过滤类关键字之前接收资源参数。"""

    def __new__(
        mcs,
        name: str,
        bases: tuple[type, ...],
        namespace: dict[str, Any],
        *,
        summary: str | None = None,
    ) -> type['BaseAPIResource']:
        if summary is not None and not isinstance(summary, str):
            raise TypeError('summary 必须是字符串或 None')
        if any(getattr(base, 'model_config', {}).get('table') for base in bases):
            raise TypeError('API 资源不能继承 ORM 模型')
        if namespace.get('model_config', {}).get('table'):
            raise TypeError('API 资源不能是 ORM 模型')
        model = cast(
            type['BaseAPIResource'], super().__new__(mcs, name, bases, namespace)
        )
        if not isabstract(model):
            _resources[model] = ResourceSpec(model, summary)
        return model

    def __init__(
        cls,
        name: str,
        bases: tuple[type, ...],
        namespace: dict[str, Any],
        *,
        summary: str | None = None,
    ) -> None:
        super().__init__(name, bases, namespace)


class BaseAPIResource(BaseResModel, metaclass=_APIResourceMeta):
    """具有独立 API 端点的资源；具体子类自动进入资源目录。

    共享字段应定义在 BaseResModel 子类中，ORM 与 API 模型分别继承它。
    类关键字 summary 提供端点说明，不进入实例字段或 JSON Schema。
    """

    def __init_subclass__(cls, *, summary: str | None = None) -> None:
        super().__init_subclass__()


def get_api_resource(model: type[TResource]) -> ResourceSpec[TResource]:
    """取得具体 API 资源的元数据；抽象类没有发布声明。"""
    try:
        return cast(ResourceSpec[TResource], _resources[model])
    except KeyError:
        raise ValueError(f'{model.__name__} 不是具体的 API 资源') from None


def get_api_resources() -> tuple[ResourceSpec[BaseAPIResource], ...]:
    """返回已导入的具体 API 资源。"""
    return tuple(_resources.values())
