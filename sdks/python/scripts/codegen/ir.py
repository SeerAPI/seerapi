"""将 OpenAPI 3.1 文档规范化为强类型中间表示（IR）。"""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import re
from types import ModuleType
from typing import Any, get_args, get_origin

from pydantic_core import PydanticUndefined

import seerapi_models as M
from seerapi_models.core.assets import AssetPlatform

from .openapi import OpenAPIDocument, Operation, Parameter, SchemaNode, TagObject
from .type_resolver import (
    IGNORED_SCHEMAS,
    FallbackEnumIR,
    FallbackModelIR,
    TypeResolver,
    sanitize_identifier,
    to_pascal_case,
)

RESERVED_CLIENT_ATTRS = frozenset(
    {'assets', 'base_url', 'aclose', 'resolve', 'get_resource'}
)
_PAGE_REQUIRED_FIELDS = frozenset({'total', 'offset', 'limit', 'items'})


def _match_page_schema(schema: SchemaNode) -> SchemaNode | None:
    """若 Schema 节点表示通用分页容器 ``Page[T]``，返回其 ``items`` 元素节点。"""
    if schema.type != 'object' or not schema.properties:
        return None
    if set(schema.properties) != _PAGE_REQUIRED_FIELDS:
        return None
    if set(schema.required or ()) != _PAGE_REQUIRED_FIELDS:
        return None
    if any(
        schema.properties[field].type != 'integer'
        for field in ('total', 'offset', 'limit')
    ):
        return None
    return schema.properties['items'].array_item


def _collect_page_schemas(
    all_schemas: Mapping[str, SchemaNode],
) -> dict[str, SchemaNode]:
    """收集 ``components.schemas`` 中全部 ``Page[T]`` 具体化包装 Schema。"""
    result: dict[str, SchemaNode] = {}
    for schema_name, schema_def in all_schemas.items():
        if schema_name in IGNORED_SCHEMAS:
            continue
        item_schema = _match_page_schema(schema_def)
        if item_schema is not None:
            result[schema_name] = item_schema
    return result


@dataclass(frozen=True)
class AssetFieldIR:
    """模型上的单个二进制资源路径字段声明。"""

    field_name: str
    attr_name: str
    platform: AssetPlatform
    multiple: bool
    url_field: str | None
    description: str


@dataclass(frozen=True)
class NestedBoundFieldIR:
    """模型上引用其他绑定模型的内嵌字段覆写声明。"""

    field_name: str
    target_schema: str
    annotation_expr: str
    default_expr: str | None


@dataclass(frozen=True)
class BoundModelIR:
    """需要生成客户端绑定子类的模型 IR。"""

    schema_name: str
    class_name: str
    view_class_name: str
    base_expr: str
    asset_fields: tuple[AssetFieldIR, ...]
    nested_fields: tuple[NestedBoundFieldIR, ...]


@dataclass(frozen=True)
class ParamIR:
    """端点参数（path / query）IR。"""

    name: str
    python_name: str
    location: str
    type_expr: str
    cli_type: str
    required: bool
    default_repr: str | None
    default_value: Any
    description: str
    constraints: dict[str, Any]
    enum_values: tuple[Any, ...] | None = None


@dataclass(frozen=True)
class OperationIR:
    """单个 API 端点操作 IR。"""

    method_name: str
    http_method: str
    path: str
    operation_id: str
    summary: str
    description: str
    path_params: tuple[ParamIR, ...]
    query_params: tuple[ParamIR, ...]
    response_type_expr: str
    item_type_expr: str | None
    item_schema_name: str | None
    is_list: bool
    has_pagination: bool
    has_ids: bool
    max_limit: int


@dataclass(frozen=True)
class ResourceIR:
    """按 tag 聚合的资源子客户端 IR。"""

    tag: str
    attr_name: str
    class_name: str
    summary: str
    description: str
    group: str | None
    model_expr: str | None
    bound_model_expr: str | None
    model_schema_name: str | None
    operations: tuple[OperationIR, ...]


@dataclass(frozen=True)
class SpecIR:
    """完整的 SDK 生成中间表示。"""

    api_version_prefix: str
    resources: tuple[ResourceIR, ...]
    bound_models: tuple[BoundModelIR, ...]
    fallback_enums: tuple[FallbackEnumIR, ...]
    fallback_models: tuple[FallbackModelIR, ...]


@dataclass(frozen=True)
class _ResolvedResponse:
    """单个端点的响应类型解析结果。"""

    response_type_expr: str
    item_type_expr: str | None
    item_schema_name: str | None
    is_list: bool


def _detect_version_prefix(paths: Mapping[str, Any]) -> str:
    if not paths:
        return ''
    prefixes: set[str] = set()
    for path in paths:
        parts = [part for part in path.split('/') if part]
        if not parts or not re.fullmatch(r'v\d+', parts[0]):
            return ''
        prefixes.add(f'/{parts[0]}')
    return next(iter(prefixes)) if len(prefixes) == 1 else ''


def _strip_prefix(path: str, prefix: str) -> str:
    if prefix and path.startswith(f'{prefix}/'):
        return path[len(prefix) :]
    if prefix and path == prefix:
        return '/'
    return path


def _derive_asset_attr_name(field_name: str, *, multiple: bool) -> str:
    if multiple:
        if field_name.endswith('_paths'):
            stem = field_name[: -len('_paths')]
            return stem if stem.endswith('s') else f'{stem}s'
        return field_name
    if field_name.endswith('_path'):
        return field_name[: -len('_path')]
    return field_name


def _infer_dict_key_type(prop_name: str, base_cls: type[Any] | None) -> str:
    if base_cls is not None and hasattr(base_cls, 'model_fields'):
        field_info = base_cls.model_fields.get(prop_name)
        if field_info is not None and get_origin(field_info.annotation) is dict:
            args = get_args(field_info.annotation)
            if args and args[0] is int:
                return 'int'
    return 'str'


def _resolve_nested_default_expr(
    kind: str,
    prop_name: str,
    base_cls: type[Any] | None,
    *,
    is_required: bool,
) -> str | None:
    default_expr: str | None = None
    if not is_required:
        if kind == 'optional':
            default_expr = 'Field(default=None)'
        elif kind == 'list':
            default_expr = 'Field(default_factory=list)'
        elif kind == 'dict':
            default_expr = 'Field(default_factory=dict)'

    if (
        default_expr is None
        and base_cls is not None
        and hasattr(base_cls, 'model_fields')
    ):
        field_info = base_cls.model_fields.get(prop_name)
        if field_info is not None:
            if field_info.default_factory is dict:
                default_expr = 'Field(default_factory=dict)'
            elif field_info.default_factory is list:
                default_expr = 'Field(default_factory=list)'
            elif field_info.default is not PydanticUndefined:
                default_expr = f'Field(default={field_info.default!r})'

    return default_expr


def _match_nested_bound_field(
    prop_name: str,
    prop_schema: SchemaNode,
    bound_class_names: Mapping[str, str],
    base_cls: type[Any] | None,
    *,
    is_required: bool,
) -> NestedBoundFieldIR | None:
    target_schema: str | None = None
    kind = ''

    inner, nullable = prop_schema.unwrap_nullable()
    if inner.ref_name is not None and inner.ref_name in bound_class_names:
        target_schema = inner.ref_name
        kind = 'optional' if nullable else 'direct'
    elif (
        (item := prop_schema.array_item) is not None
        and item.ref_name is not None
        and item.ref_name in bound_class_names
    ):
        target_schema, kind = item.ref_name, 'list'
    elif (
        (val := prop_schema.dict_value) is not None
        and val.ref_name is not None
        and val.ref_name in bound_class_names
    ):
        target_schema, kind = val.ref_name, 'dict'

    if target_schema is None:
        return None

    target_cls = bound_class_names[target_schema]
    if kind == 'direct':
        annotation_expr = target_cls
    elif kind == 'optional':
        annotation_expr = f'{target_cls} | None'
    elif kind == 'list':
        annotation_expr = f'list[{target_cls}]'
    else:
        key_type = _infer_dict_key_type(prop_name, base_cls)
        annotation_expr = f'dict[{key_type}, {target_cls}]'

    default_expr = _resolve_nested_default_expr(
        kind, prop_name, base_cls, is_required=is_required
    )
    return NestedBoundFieldIR(
        field_name=prop_name,
        target_schema=target_schema,
        annotation_expr=annotation_expr,
        default_expr=default_expr,
    )


def _collect_direct_asset_fields(
    all_schemas: Mapping[str, SchemaNode],
    *,
    excluded_schemas: frozenset[str] = frozenset(),
) -> dict[str, tuple[AssetFieldIR, ...]]:
    """扫描所有含 ``x-asset-path`` 扩展字段的模型属性。"""
    direct_assets: dict[str, tuple[AssetFieldIR, ...]] = {}
    for schema_name, schema_def in sorted(all_schemas.items()):
        if (
            schema_name in IGNORED_SCHEMAS
            or schema_name in excluded_schemas
            or not schema_def.properties
        ):
            continue
        asset_fields: list[AssetFieldIR] = []
        seen_attrs: set[str] = set()
        for prop_name, prop_def in schema_def.properties.items():
            meta = prop_def.asset_path
            if meta is None:
                continue
            attr_name = _derive_asset_attr_name(prop_name, multiple=meta.multiple)
            if attr_name in seen_attrs:
                raise ValueError(
                    f'模型 {schema_name} 的二进制资源视图属性名冲突: {attr_name!r}'
                )
            seen_attrs.add(attr_name)
            asset_fields.append(
                AssetFieldIR(
                    field_name=prop_name,
                    attr_name=attr_name,
                    platform=meta.platform,
                    multiple=meta.multiple,
                    url_field=meta.url_field,
                    description=prop_def.description or '',
                )
            )
        if asset_fields:
            direct_assets[schema_name] = tuple(asset_fields)
    return direct_assets


def _expand_bound_closure(
    all_schemas: Mapping[str, SchemaNode],
    initial_names: set[str],
    resolver: TypeResolver,
    *,
    excluded_schemas: frozenset[str] = frozenset(),
) -> dict[str, str]:
    """计算包含内嵌绑定模型的父模型不动点闭包，并校验绑定类名无冲突。"""
    bound_names = set(initial_names)
    bound_class_names: dict[str, str] = {
        name: resolver.resolve_ref(name, all_schemas).short_name
        for name in sorted(bound_names)
    }

    changed = True
    while changed:
        changed = False
        for schema_name, schema_def in sorted(all_schemas.items()):
            if (
                schema_name in IGNORED_SCHEMAS
                or schema_name in excluded_schemas
                or schema_name in bound_names
                or not schema_def.properties
            ):
                continue
            required_set = set(schema_def.required or ())
            for prop_name, prop_def in schema_def.properties.items():
                if (
                    _match_nested_bound_field(
                        prop_name,
                        prop_def,
                        bound_class_names,
                        None,
                        is_required=prop_name in required_set,
                    )
                    is not None
                ):
                    bound_names.add(schema_name)
                    bound_class_names[schema_name] = resolver.resolve_ref(
                        schema_name, all_schemas
                    ).short_name
                    changed = True
                    break

    used_class_names: dict[str, str] = {}
    for schema_name in sorted(bound_names):
        cls_name = bound_class_names[schema_name]
        if cls_name in used_class_names:
            raise ValueError(
                f'绑定模型类名冲突 {cls_name!r}: '
                f'{used_class_names[cls_name]} 与 {schema_name}'
            )
        used_class_names[cls_name] = schema_name

    return bound_class_names


def _topological_sort_bound_models(
    models: Mapping[str, BoundModelIR],
    deps: Mapping[str, set[str]],
) -> tuple[BoundModelIR, ...]:
    """按依赖关系拓扑排序绑定模型（被引用模型优先生成）。"""
    ordered: list[BoundModelIR] = []
    remaining = set(models)
    while remaining:
        ready = sorted(name for name in remaining if not (deps[name] & remaining))
        if not ready:
            ready = [sorted(remaining)[0]]
        for name in ready:
            ordered.append(models[name])
            remaining.remove(name)
    return tuple(ordered)


def _discover_bound_models(
    all_schemas: Mapping[str, SchemaNode],
    resolver: TypeResolver,
    *,
    excluded_schemas: frozenset[str] = frozenset(),
) -> tuple[BoundModelIR, ...]:
    """发现全部需要生成绑定子类的模型并按依赖顺序构建 IR。"""
    direct_assets = _collect_direct_asset_fields(
        all_schemas, excluded_schemas=excluded_schemas
    )
    bound_class_names = _expand_bound_closure(
        all_schemas,
        set(direct_assets),
        resolver,
        excluded_schemas=excluded_schemas,
    )

    raw_models: dict[str, BoundModelIR] = {}
    deps: dict[str, set[str]] = {}
    for schema_name in sorted(bound_class_names):
        resolved = resolver.resolve_ref(schema_name, all_schemas)
        schema_def = all_schemas[schema_name]
        required_set = set(schema_def.required or ())
        nested_fields: list[NestedBoundFieldIR] = []
        schema_deps: set[str] = set()
        for prop_name, prop_def in (schema_def.properties or {}).items():
            nested = _match_nested_bound_field(
                prop_name,
                prop_def,
                bound_class_names,
                resolved.base_cls,
                is_required=prop_name in required_set,
            )
            if nested is not None:
                nested_fields.append(nested)
                if nested.target_schema != schema_name:
                    schema_deps.add(nested.target_schema)

        cls_name = bound_class_names[schema_name]
        raw_models[schema_name] = BoundModelIR(
            schema_name=schema_name,
            class_name=cls_name,
            view_class_name=f'{cls_name}Assets',
            base_expr=resolved.type_expr,
            asset_fields=direct_assets.get(schema_name, ()),
            nested_fields=tuple(nested_fields),
        )
        deps[schema_name] = schema_deps

    return _topological_sort_bound_models(raw_models, deps)


def _parse_param(
    param: Parameter,
    all_schemas: Mapping[str, SchemaNode],
    resolver: TypeResolver,
    *,
    is_single_get_path: bool,
) -> ParamIR:
    schema = param.schema_node
    required = param.is_required
    constraints = schema.extract_constraints()
    type_expr, cli_type, enum_values = resolver.resolve_schema_expr(
        schema, all_schemas, for_param=True
    )

    python_name = (
        'id'
        if is_single_get_path
        and param.location == 'path'
        and param.name == 'resource_id'
        else sanitize_identifier(param.name)
    )

    default_repr: str | None = None
    default_value: Any = None
    if not required:
        if schema.has_default:
            raw_default = schema.default
            # 避免可变列表默认值（例如 ids: list[int] = []）
            if isinstance(raw_default, list) and not raw_default:
                if not type_expr.endswith(' | None'):
                    type_expr = f'{type_expr} | None'
                default_repr = 'None'
                default_value = None
            else:
                default_repr = repr(raw_default)
                default_value = raw_default
        else:
            if not type_expr.endswith(' | None'):
                type_expr = f'{type_expr} | None'
            default_repr = 'None'
            default_value = None

    return ParamIR(
        name=param.name,
        python_name=python_name,
        location=param.location,
        type_expr=type_expr,
        cli_type=cli_type,
        required=required,
        default_repr=default_repr,
        default_value=default_value,
        description=param.resolved_description,
        constraints=constraints,
        enum_values=enum_values,
    )


def _derive_method_name(
    *,
    http_method: str,
    rel_path: str,
    tag: str,
    path_params_count: int,
    is_list: bool,
    operation_id: str,
) -> str:
    if http_method == 'get' and rel_path == f'/{tag}':
        return 'list' if is_list else 'get'
    if (
        http_method == 'get'
        and path_params_count == 1
        and re.fullmatch(rf'/{re.escape(tag)}/\{{[^/]+\}}', rel_path)
        and not is_list
    ):
        return 'get'

    candidate = operation_id or f'{http_method}_{rel_path}'
    suffix = f'_{tag}'
    if candidate.endswith(suffix) and len(candidate) > len(suffix):
        candidate = candidate[: -len(suffix)]
    return sanitize_identifier(candidate).lower()


def _clean_resource_summary(tag: str, operations: Sequence[OperationIR]) -> str:
    for op in operations:
        if op.summary:
            for suffix in ('详情', '列表'):
                if op.summary.endswith(suffix) and len(op.summary) > len(suffix):
                    return op.summary[: -len(suffix)]
            return op.summary
    return tag


def _resolve_response_type(
    resp_schema: SchemaNode,
    all_schemas: Mapping[str, SchemaNode],
    resolver: TypeResolver,
    bound_by_schema: Mapping[str, BoundModelIR],
    page_schemas: Mapping[str, SchemaNode],
) -> _ResolvedResponse:
    """解析端点成功响应的返回类型、列表元素类型及主模型名。"""

    def _ref_type_expr(ref_name: str) -> str:
        if ref_name in bound_by_schema:
            return f'B.{bound_by_schema[ref_name].class_name}'
        return resolver.resolve_ref(ref_name, all_schemas).type_expr

    def _resolve_item_node(item_schema: SchemaNode) -> tuple[str, str | None]:
        if (item_ref := item_schema.ref_name) is not None:
            return _ref_type_expr(item_ref), item_ref
        item_type_expr = resolver.resolve_schema_expr(
            item_schema, all_schemas, for_param=False
        )[0]
        return item_type_expr, None

    page_item_schema: SchemaNode | None = None
    if (direct_ref := resp_schema.ref_name) is not None and direct_ref in page_schemas:
        page_item_schema = page_schemas[direct_ref]
    elif direct_ref is None:
        page_item_schema = _match_page_schema(resp_schema)

    if page_item_schema is not None:
        item_type_expr, item_ref = _resolve_item_node(page_item_schema)
        return _ResolvedResponse(
            response_type_expr=f'M.Page[{item_type_expr}]',
            item_type_expr=item_type_expr,
            item_schema_name=item_ref,
            is_list=True,
        )

    if (item_schema := resp_schema.array_item) is not None:
        item_type_expr, item_ref = _resolve_item_node(item_schema)
        return _ResolvedResponse(
            response_type_expr=f'list[{item_type_expr}]',
            item_type_expr=item_type_expr,
            item_schema_name=item_ref,
            is_list=True,
        )

    if direct_ref is not None:
        response_type_expr = _ref_type_expr(direct_ref)
        return _ResolvedResponse(
            response_type_expr=response_type_expr,
            item_type_expr=response_type_expr,
            item_schema_name=direct_ref,
            is_list=False,
        )

    response_type_expr = resolver.resolve_schema_expr(
        resp_schema, all_schemas, for_param=False
    )[0]
    return _ResolvedResponse(
        response_type_expr=response_type_expr,
        item_type_expr=None,
        item_schema_name=None,
        is_list=False,
    )


def _build_operation_ir(
    *,
    http_method: str,
    rel_path: str,
    op: Operation,
    common_params: Sequence[Parameter],
    all_schemas: Mapping[str, SchemaNode],
    resolver: TypeResolver,
    bound_by_schema: Mapping[str, BoundModelIR],
    page_schemas: Mapping[str, SchemaNode],
) -> tuple[str, OperationIR]:
    """将单个 OpenAPI Operation 转换为 ``(tag, OperationIR)``。"""
    tag = op.primary_tag
    operation_id = op.operation_id or ''
    resp_schema = op.ok_response_schema() or SchemaNode()
    resolved_resp = _resolve_response_type(
        resp_schema, all_schemas, resolver, bound_by_schema, page_schemas
    )

    all_params = [*common_params, *(op.parameters or ())]
    raw_path_params = [p for p in all_params if p.location == 'path']
    raw_query_params = [p for p in all_params if p.location == 'query']

    method_name = _derive_method_name(
        http_method=http_method,
        rel_path=rel_path,
        tag=tag,
        path_params_count=len(raw_path_params),
        is_list=resolved_resp.is_list,
        operation_id=operation_id,
    )
    is_single_get_path = method_name == 'get' and len(raw_path_params) == 1

    path_params = tuple(
        _parse_param(p, all_schemas, resolver, is_single_get_path=is_single_get_path)
        for p in raw_path_params
    )
    query_params = tuple(
        _parse_param(p, all_schemas, resolver, is_single_get_path=False)
        for p in raw_query_params
    )
    query_by_name = {p.name: p for p in query_params}

    has_pagination = (
        method_name == 'list'
        and resolved_resp.is_list
        and 'offset' in query_by_name
        and 'limit' in query_by_name
    )
    has_ids = (
        method_name == 'list'
        and resolved_resp.is_list
        and 'ids' in query_by_name
        and query_by_name['ids'].cli_type == 'list[int]'
    )
    max_limit = int(
        query_by_name['limit'].constraints.get('maximum', 100)
        if 'limit' in query_by_name
        else 100
    )

    return tag, OperationIR(
        method_name=method_name,
        http_method=http_method.upper(),
        path=rel_path,
        operation_id=operation_id,
        summary=op.summary or '',
        description=op.description or '',
        path_params=path_params,
        query_params=query_params,
        response_type_expr=resolved_resp.response_type_expr,
        item_type_expr=resolved_resp.item_type_expr,
        item_schema_name=resolved_resp.item_schema_name,
        is_list=resolved_resp.is_list,
        has_pagination=has_pagination,
        has_ids=has_ids,
        max_limit=max_limit,
    )


def _build_resources(
    ops_by_tag: Mapping[str, list[OperationIR]],
    all_schemas: Mapping[str, SchemaNode],
    resolver: TypeResolver,
    bound_by_schema: Mapping[str, BoundModelIR],
    tag_meta_by_name: Mapping[str, TagObject],
    group_by_tag: Mapping[str, str],
) -> tuple[ResourceIR, ...]:
    """按 tag 聚合并校验全部资源子客户端 IR。"""
    resources: list[ResourceIR] = []
    seen_attrs: set[str] = set()
    for tag in sorted(ops_by_tag):
        attr_name = sanitize_identifier(tag).lower()
        if attr_name in RESERVED_CLIENT_ATTRS:
            raise ValueError(f'资源属性名与客户端保留成员冲突: {attr_name!r}')
        if attr_name in seen_attrs:
            raise ValueError(f'资源属性名重复: {attr_name!r}')
        seen_attrs.add(attr_name)

        ops = sorted(ops_by_tag[tag], key=lambda item: item.method_name)
        seen_methods: set[str] = set()
        for op in ops:
            if op.method_name in seen_methods:
                raise ValueError(f'资源 {tag!r} 存在重复方法名: {op.method_name!r}')
            seen_methods.add(op.method_name)

        primary_schema = next(
            (op.item_schema_name for op in ops if op.item_schema_name is not None),
            None,
        )
        model_expr: str | None = None
        bound_model_expr: str | None = None
        if primary_schema is not None:
            resolved = resolver.resolve_ref(primary_schema, all_schemas)
            model_expr = resolved.type_expr
            if primary_schema in bound_by_schema:
                bound_model_expr = f'B.{bound_by_schema[primary_schema].class_name}'
            else:
                bound_model_expr = model_expr

        tag_meta = tag_meta_by_name.get(tag)
        summary = (
            tag_meta.display_name.strip()
            if tag_meta is not None
            and tag_meta.display_name
            and tag_meta.display_name.strip()
            else _clean_resource_summary(tag, ops)
        )
        description = (
            tag_meta.description.strip()
            if tag_meta is not None and tag_meta.description
            else ''
        )

        resources.append(
            ResourceIR(
                tag=tag,
                attr_name=attr_name,
                class_name=f'{to_pascal_case(attr_name)}Resource',
                summary=summary,
                description=description,
                group=group_by_tag.get(tag),
                model_expr=model_expr,
                bound_model_expr=bound_model_expr,
                model_schema_name=primary_schema,
                operations=tuple(ops),
            )
        )
    return tuple(resources)


def build_spec_ir(
    openapi: OpenAPIDocument | Mapping[str, Any],
    *,
    models_module: ModuleType = M,
) -> SpecIR:
    """将 OpenAPI 3.1 文档转换为强类型 SpecIR。"""
    doc = (
        openapi
        if isinstance(openapi, OpenAPIDocument)
        else OpenAPIDocument.model_validate(openapi)
    )
    all_schemas = doc.schemas
    page_schemas = _collect_page_schemas(all_schemas)
    prefix = _detect_version_prefix(doc.paths)
    resolver = TypeResolver(models_module=models_module)

    bound_models = _discover_bound_models(
        all_schemas,
        resolver,
        excluded_schemas=frozenset(page_schemas),
    )
    bound_by_schema = {model.schema_name: model for model in bound_models}

    tag_meta_by_name = {tag.name: tag for tag in (doc.tags or ())}
    group_by_tag: dict[str, str] = {}
    for group in doc.tag_groups or ():
        for tag_name in group.tags:
            group_by_tag.setdefault(tag_name, group.name)

    ops_by_tag: dict[str, list[OperationIR]] = defaultdict(list)
    for raw_path, path_item in sorted(doc.paths.items()):
        rel_path = _strip_prefix(raw_path, prefix)
        common_params = path_item.parameters or ()
        for http_method, op in path_item.iter_operations():
            tag, op_ir = _build_operation_ir(
                http_method=http_method,
                rel_path=rel_path,
                op=op,
                common_params=common_params,
                all_schemas=all_schemas,
                resolver=resolver,
                bound_by_schema=bound_by_schema,
                page_schemas=page_schemas,
            )
            ops_by_tag[tag].append(op_ir)

    resources = _build_resources(
        ops_by_tag,
        all_schemas,
        resolver,
        bound_by_schema,
        tag_meta_by_name,
        group_by_tag,
    )
    return SpecIR(
        api_version_prefix=prefix,
        resources=resources,
        bound_models=bound_models,
        fallback_enums=tuple(
            resolver.fallback_enums[k] for k in sorted(resolver.fallback_enums)
        ),
        fallback_models=tuple(
            resolver.fallback_models[k] for k in sorted(resolver.fallback_models)
        ),
    )
