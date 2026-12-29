"""验证 API 模型集合（数组 / 字典）字段的默认值约定。"""

import inspect
import types
import typing

from pydantic import BaseModel
from pydantic_core import PydanticUndefined

import seerapi_models
from seerapi_models import (
    ApiMetadata,
    AutocardField,
    Buff,
    BuffORM,
    GlossaryEntry,
    Sign,
    get_api_resources,
    populate_asset_paths,
)
from seerapi_models.core.assets import _ASSET_PATH_KEY


def _unwrap_nullable(annotation: object) -> tuple[bool, tuple[object, ...]]:
    origin = typing.get_origin(annotation)
    if origin in (typing.Union, types.UnionType):
        args = typing.get_args(annotation)
        is_nullable = type(None) in args
        non_none = tuple(arg for arg in args if arg is not type(None))
        return is_nullable, non_none
    if origin is typing.Annotated:
        return _unwrap_nullable(typing.get_args(annotation)[0])
    return False, (annotation,)


def _is_collection_type(annotation: object) -> bool:
    _, branches = _unwrap_nullable(annotation)
    return bool(branches) and all(
        typing.get_origin(branch) in (list, tuple, set, frozenset, dict)
        for branch in branches
    )


def _collect_api_models() -> list[type[BaseModel]]:
    models: set[type[BaseModel]] = set()
    queue: list[type[BaseModel]] = [spec.model for spec in get_api_resources()]
    for name in seerapi_models.__all__:
        obj = getattr(seerapi_models, name)
        if (
            inspect.isclass(obj)
            and issubclass(obj, BaseModel)
            and not obj.model_config.get('table')
            and not inspect.isabstract(obj)
            and not obj.__name__.endswith('Base')
        ):
            queue.append(obj)

    def walk(annotation: object) -> None:
        if inspect.isclass(annotation) and issubclass(annotation, BaseModel):
            if annotation not in models and not annotation.model_config.get('table'):
                queue.append(annotation)
            return
        for arg in typing.get_args(annotation):
            walk(arg)

    while queue:
        cls = queue.pop(0)
        if cls in models:
            continue
        models.add(cls)
        for field in cls.model_fields.values():
            walk(field.annotation)

    return sorted(models, key=lambda cls: (cls.__module__, cls.__name__))


def test_non_nullable_collection_fields_have_no_defaults():
    """所有 API 模型（含内嵌模型）的非空数组与字典字段均无默认值且在 JSON Schema 中必填。"""
    violations: list[str] = []

    for model in _collect_api_models():
        schema = model.model_json_schema()
        required = set(schema.get('required', ()))
        for field_name, field in model.model_fields.items():
            if not _is_collection_type(field.annotation):
                continue
            is_nullable, _ = _unwrap_nullable(field.annotation)
            if is_nullable:
                continue
            if (
                field.default is not PydanticUndefined
                or field.default_factory is not None
            ):
                violations.append(
                    f'{model.__name__}.{field_name}: '
                    f'default={field.default!r}, default_factory={field.default_factory!r}'
                )
            elif field_name not in required:
                violations.append(
                    f'{model.__name__}.{field_name}: 未出现在 model_json_schema()["required"] 中'
                )

    assert not violations, '\n'.join(violations)


def test_dict_fields_have_no_defaults():
    for model, field_name in (
        (Sign, 'subitems'),
        (ApiMetadata, 'resources'),
        (AutocardField, 'buffs_by_stage'),
    ):
        field = model.model_fields[field_name]
        assert field.default is PydanticUndefined
        assert field.default_factory is None
        assert field_name in model.model_json_schema()['required']


def test_glossary_entry_links_is_non_nullable_required_list():
    field = GlossaryEntry.model_fields['links']
    is_nullable, _ = _unwrap_nullable(field.annotation)
    assert not is_nullable
    assert field.default is PydanticUndefined
    assert field.default_factory is None
    assert 'links' in GlossaryEntry.model_json_schema()['required']


def test_buff_icon_paths_required_on_api_and_populated_on_orm():
    api_field = Buff.model_fields['icon_paths']
    orm_field = BuffORM.model_fields['icon_paths']

    assert api_field.default is PydanticUndefined
    assert api_field.default_factory is None
    assert 'icon_paths' in Buff.model_json_schema()['required']
    assert isinstance(api_field.json_schema_extra, dict)
    assert api_field.json_schema_extra[_ASSET_PATH_KEY]['multiple'] is True

    assert orm_field.default_factory is not None
    assert orm_field.default_factory() == []
    record = BuffORM(id=1, desc='测试', tag='buff', buff_type=1, icons=[18, 2])
    assert record.icon_paths == []
    populate_asset_paths(record)
    assert record.icon_paths == [
        'effect/bossbuff/18.png',
        'effect/bossbuff/2.png',
    ]


def test_all_exported_non_orm_models_checked():
    """确保核心模块导出的 API 资源非空。"""
    assert seerapi_models.get_api_resources()
