"""API 资源类型、类声明参数与资源目录。"""

from copy import copy
from dataclasses import dataclass
from enum import StrEnum
from inspect import cleandoc, isabstract
from typing import Any, Generic, TypeVar, cast, dataclass_transform

from pydantic_core import PydanticUndefined
from sqlmodel import Field
from sqlmodel.main import FieldInfo, SQLModelMetaclass

from seerapi_models.build_model import BaseResModel
from seerapi_models.core.assets import _ASSET_PATH_KEY

TResource = TypeVar('TResource', bound='BaseAPIResource')


class ResourceGroup(StrEnum):
    """API 资源所属的业务分组，枚举顺序即文档展示顺序。"""

    SYSTEM = '系统与元数据'
    PET = '精灵'
    SKILL = '技能与属性'
    BATTLE_EFFECT = '战斗效果'
    MINTMARK = '刻印与宝石'
    ITEM = '物品与装备'
    ACHIEVEMENT = '成就与称号'
    PEAK = '巅峰圣战'
    AUTOCARD = '群星牌'
    SOMUA = '苏摩'
    DECORATION = '玩家装饰'
    ACTIVITY = '活动'


@dataclass(frozen=True)
class ResourceSpec(Generic[TResource]):
    model: type[TResource]
    summary: str | None = None
    description: str | None = None
    group: ResourceGroup | None = None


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
        group: ResourceGroup | None = None,
    ) -> type['BaseAPIResource']:
        if summary is not None and not isinstance(summary, str):
            raise TypeError('summary 必须是字符串或 None')
        if group is not None and not isinstance(group, ResourceGroup):
            raise TypeError('group 必须是 ResourceGroup 或 None')
        if any(getattr(base, 'model_config', {}).get('table') for base in bases):
            raise TypeError('API 资源不能继承 ORM 模型')
        if namespace.get('model_config', {}).get('table'):
            raise TypeError('API 资源不能是 ORM 模型')
        model = cast(
            type['BaseAPIResource'], super().__new__(mcs, name, bases, namespace)
        )
        # 多值资源路径在共享基类 / ORM 侧带 default_factory=list 以支持入库前填充；
        # 在 API 资源侧去掉默认值，确保非空数组字段在 OpenAPI Schema 中为必填。
        updated = False
        for field_name, field in model.model_fields.items():
            extra = field.json_schema_extra
            if (
                isinstance(extra, dict)
                and isinstance(asset_path := extra.get(_ASSET_PATH_KEY), dict)
                and asset_path.get('multiple')
                and field.default_factory is not None
            ):
                required_field = copy(field)
                required_field.default = PydanticUndefined
                required_field.default_factory = None
                model.model_fields[field_name] = required_field
                updated = True
        if updated:
            model.model_rebuild(force=True)
        raw_doc = namespace.get('__doc__')
        description = (
            cleaned
            if isinstance(raw_doc, str) and (cleaned := cleandoc(raw_doc))
            else None
        )
        if not isabstract(model):
            _resources[model] = ResourceSpec(
                model,
                summary=summary,
                description=description,
                group=group,
            )
        return model

    def __init__(
        cls,
        name: str,
        bases: tuple[type, ...],
        namespace: dict[str, Any],
        *,
        summary: str | None = None,
        group: ResourceGroup | None = None,
    ) -> None:
        super().__init__(name, bases, namespace)


class BaseAPIResource(BaseResModel, metaclass=_APIResourceMeta):
    """具有独立 API 端点的资源；具体子类自动进入资源目录。

    共享字段应定义在 BaseResModel 子类中，ORM 与 API 模型分别继承它。
    类关键字 summary、group 与类 docstring 共同构成 ResourceSpec 元数据，
    其中 summary、group 不进入实例字段或 JSON Schema，类 docstring 同时作为
    OpenAPI Schema 描述与资源说明。
    """

    def __init_subclass__(
        cls,
        *,
        summary: str | None = None,
        group: ResourceGroup | None = None,
    ) -> None:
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
