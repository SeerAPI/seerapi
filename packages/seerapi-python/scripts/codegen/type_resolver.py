"""将 OpenAPI Schema 解析为 seerapi_models 复用类型或 fallback 模型。"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
import inspect
import re
from types import ModuleType
from typing import Any

from pydantic import BaseModel

import seerapi_models as M

from .openapi import SchemaNode

IGNORED_SCHEMAS = frozenset({'HTTPValidationError', 'ValidationError'})


def sanitize_identifier(name: str) -> str:
    """将任意名称清理为合法的 Python 标识符。"""
    cleaned = re.sub(r'[^0-9a-zA-Z_]', '_', name)
    if cleaned and cleaned[0].isdigit():
        cleaned = f'_{cleaned}'
    return cleaned or 'Unknown'


def to_pascal_case(name: str) -> str:
    """将 snake_case / kebab-case 转为 PascalCase。"""
    parts = [part for part in re.split(r'[^0-9a-zA-Z]+', name) if part]
    return ''.join(part[:1].upper() + part[1:] for part in parts) or 'Resource'


@dataclass(frozen=True)
class FallbackEnumIR:
    """当 OpenAPI 枚举不在 seerapi_models 中时生成的保底枚举。"""

    schema_name: str
    class_name: str
    base_type: str
    values: tuple[tuple[str, Any], ...]
    description: str


@dataclass(frozen=True)
class FallbackFieldIR:
    """保底 Pydantic 模型字段。"""

    name: str
    type_expr: str
    required: bool
    default_repr: str | None
    description: str


@dataclass(frozen=True)
class FallbackModelIR:
    """当 OpenAPI 对象模型不在 seerapi_models 中时生成的保底 Pydantic 模型。"""

    schema_name: str
    class_name: str
    fields: tuple[FallbackFieldIR, ...]
    description: str


@dataclass(frozen=True)
class ResolvedSchemaRef:
    """$ref 指向的模型解析结果。"""

    schema_name: str
    type_expr: str
    short_name: str
    is_external: bool
    is_enum: bool
    base_cls: type[Any] | None = None
    enum_values: tuple[Any, ...] | None = None


@dataclass
class TypeResolver:
    """管理 OpenAPI Schema 到 Python 类型的映射与保底模型收集。"""

    models_module: ModuleType = M
    _by_export: dict[str, tuple[str, type[Any]]] = field(
        default_factory=dict, init=False
    )
    _by_qualified: dict[str, tuple[str, type[Any]]] = field(
        default_factory=dict, init=False
    )
    _resolved_refs: dict[str, ResolvedSchemaRef] = field(
        default_factory=dict, init=False
    )
    fallback_enums: dict[str, FallbackEnumIR] = field(default_factory=dict, init=False)
    fallback_models: dict[str, FallbackModelIR] = field(
        default_factory=dict, init=False
    )

    def __post_init__(self) -> None:
        exports = getattr(self.models_module, '__all__', ())
        for export_name in sorted(exports):
            obj = getattr(self.models_module, export_name, None)
            if not inspect.isclass(obj):
                continue
            if not issubclass(obj, (BaseModel, Enum)):
                continue
            if issubclass(obj, BaseModel) and obj.model_config.get('table', False):
                continue
            self._by_export[export_name] = (export_name, obj)
            qualified = f'{obj.__module__.replace(".", "__")}__{obj.__name__}'
            self._by_qualified[qualified] = (export_name, obj)

    def lookup_external(self, schema_name: str) -> tuple[str, type[Any]] | None:
        """在 seerapi_models 公开导出中按短名或 Pydantic 消歧全名查找类。"""
        if schema_name in self._by_qualified:
            return self._by_qualified[schema_name]
        if schema_name in self._by_export:
            return self._by_export[schema_name]
        return None

    def resolve_ref(
        self, schema_name: str, all_schemas: Mapping[str, SchemaNode]
    ) -> ResolvedSchemaRef:
        """解析 #/components/schemas/<schema_name> 到 Python 类型表达式。"""
        if schema_name in self._resolved_refs:
            return self._resolved_refs[schema_name]

        external = self.lookup_external(schema_name)
        if external is not None:
            export_name, cls = external
            is_enum = issubclass(cls, Enum)
            enum_values = tuple(member.value for member in cls) if is_enum else None
            resolved = ResolvedSchemaRef(
                schema_name=schema_name,
                type_expr=f'M.{export_name}',
                short_name=export_name,
                is_external=True,
                is_enum=is_enum,
                base_cls=cls,
                enum_values=enum_values,
            )
            self._resolved_refs[schema_name] = resolved
            return resolved

        schema_def = all_schemas.get(schema_name) or SchemaNode()
        class_name = to_pascal_case(schema_name.split('__')[-1])

        if schema_def.enum is not None:
            return self._register_fallback_enum(schema_name, class_name, schema_def)

        return self._register_fallback_model(
            schema_name, class_name, schema_def, all_schemas
        )

    def _register_fallback_enum(
        self, schema_name: str, class_name: str, schema_def: SchemaNode
    ) -> ResolvedSchemaRef:
        raw_values = list(schema_def.enum or ())
        is_int = all(isinstance(v, int) and not isinstance(v, bool) for v in raw_values)
        base_type = 'IntEnum' if is_int else 'StrEnum'
        members: list[tuple[str, Any]] = []
        for value in raw_values:
            member_name = sanitize_identifier(str(value)).upper()
            if member_name[0].isdigit():
                member_name = f'VALUE_{member_name}'
            members.append((member_name, value))
        self.fallback_enums[schema_name] = FallbackEnumIR(
            schema_name=schema_name,
            class_name=class_name,
            base_type=base_type,
            values=tuple(members),
            description=schema_def.description or '',
        )
        resolved = ResolvedSchemaRef(
            schema_name=schema_name,
            type_expr=f'_models.{class_name}',
            short_name=class_name,
            is_external=False,
            is_enum=True,
            enum_values=tuple(raw_values),
        )
        self._resolved_refs[schema_name] = resolved
        return resolved

    def _register_fallback_model(
        self,
        schema_name: str,
        class_name: str,
        schema_def: SchemaNode,
        all_schemas: Mapping[str, SchemaNode],
    ) -> ResolvedSchemaRef:
        # 先占位，防止递归引用死循环
        placeholder = ResolvedSchemaRef(
            schema_name=schema_name,
            type_expr=f'_models.{class_name}',
            short_name=class_name,
            is_external=False,
            is_enum=False,
        )
        self._resolved_refs[schema_name] = placeholder

        required_set = set(schema_def.required or ())
        fields_ir: list[FallbackFieldIR] = []
        for prop_name, prop_schema in (schema_def.properties or {}).items():
            type_expr, _, _ = self.resolve_schema_expr(
                prop_schema, all_schemas, for_param=False
            )
            is_required = prop_name in required_set
            default_repr: str | None = None
            if not is_required:
                if prop_schema.has_default:
                    default_repr = repr(prop_schema.default)
                elif type_expr.endswith(' | None'):
                    default_repr = 'None'
                else:
                    type_expr = f'{type_expr} | None'
                    default_repr = 'None'
            fields_ir.append(
                FallbackFieldIR(
                    name=prop_name,
                    type_expr=type_expr,
                    required=is_required,
                    default_repr=default_repr,
                    description=prop_schema.description or '',
                )
            )
        self.fallback_models[schema_name] = FallbackModelIR(
            schema_name=schema_name,
            class_name=class_name,
            fields=tuple(fields_ir),
            description=schema_def.description or '',
        )
        return placeholder

    def resolve_schema_expr(
        self,
        schema: SchemaNode,
        all_schemas: Mapping[str, SchemaNode],
        *,
        for_param: bool,
    ) -> tuple[str, str, tuple[Any, ...] | None]:
        """解析任意 OpenAPI Schema 为 (python_type_expr, cli_type, enum_values)。"""
        if schema.ref_name is not None:
            resolved = self.resolve_ref(schema.ref_name, all_schemas)
            cli_type = 'enum' if resolved.is_enum else 'object'
            return resolved.type_expr, cli_type, resolved.enum_values

        if schema.any_of is not None:
            non_null, nullable = schema.split_any_of()
            if len(non_null) == 1:
                inner_expr, cli_type, enum_vals = self.resolve_schema_expr(
                    non_null[0], all_schemas, for_param=for_param
                )
                return (
                    f'{inner_expr} | None' if nullable else inner_expr,
                    cli_type,
                    enum_vals,
                )
            resolved_parts = [
                self.resolve_schema_expr(v, all_schemas, for_param=for_param)[0]
                for v in non_null
            ]
            expr = ' | '.join(dict.fromkeys(resolved_parts))
            if nullable:
                expr = f'{expr} | None'
            return expr, 'string', None

        if schema.type == 'array':
            inner_expr, inner_cli, enum_vals = self.resolve_schema_expr(
                schema.array_item or SchemaNode(), all_schemas, for_param=for_param
            )
            container = 'Sequence' if for_param else 'list'
            return f'{container}[{inner_expr}]', f'list[{inner_cli}]', enum_vals

        if schema.type == 'object':
            if (val_schema := schema.dict_value) is not None:
                val_expr, _, _ = self.resolve_schema_expr(
                    val_schema, all_schemas, for_param=for_param
                )
                return f'dict[str, {val_expr}]', 'object', None
            return 'dict[str, Any]', 'object', None

        if schema.type == 'integer':
            return 'int', 'int', None
        if schema.type == 'number':
            return 'float', 'float', None
        if schema.type == 'boolean':
            return 'bool', 'bool', None
        if schema.type == 'string':
            if schema.format == 'date-time':
                return ('datetime | str' if for_param else 'datetime'), 'datetime', None
            if schema.enum is not None:
                values = tuple(schema.enum)
                literals = ', '.join(repr(v) for v in values)
                return f'Literal[{literals}]', 'enum', values
            return 'str', 'str', None

        return 'Any', 'string', None
