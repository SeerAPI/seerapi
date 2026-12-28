"""用于 SDK 代码生成的极简 OpenAPI 3.1 强类型子集模型。"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from seerapi_models.core.assets import AssetPlatform

HTTP_METHODS: tuple[str, ...] = ('get', 'post', 'put', 'patch', 'delete')

_CONSTRAINT_FIELDS: tuple[tuple[str, str], ...] = (
    ('minimum', 'minimum'),
    ('maximum', 'maximum'),
    ('exclusive_minimum', 'exclusiveMinimum'),
    ('exclusive_maximum', 'exclusiveMaximum'),
    ('min_length', 'minLength'),
    ('max_length', 'maxLength'),
    ('pattern', 'pattern'),
    ('format', 'format'),
)


class _OpenAPIModel(BaseModel):
    """忽略未消费 OpenAPI 字段的公共基类。"""

    model_config = ConfigDict(extra='ignore', populate_by_name=True)


class AssetPathExtension(_OpenAPIModel):
    """SeerAPI OpenAPI 扩展字段 ``x-asset-path`` 的强类型声明。"""

    template: str | None = None
    platform: AssetPlatform = 'unity'
    multiple: bool = False
    url_field: str | None = None


class SchemaNode(_OpenAPIModel):
    """OpenAPI 3.1 / JSON Schema 2020-12 节点（合并 ``$ref`` 与内联定义）。"""

    ref: str | None = Field(default=None, alias='$ref')
    type: str | list[str] | None = None
    any_of: list[SchemaNode] | None = Field(default=None, alias='anyOf')
    properties: dict[str, SchemaNode] | None = None
    required: list[str] | None = None
    items: SchemaNode | bool | None = None
    additional_properties: SchemaNode | bool | None = Field(
        default=None, alias='additionalProperties'
    )
    enum: list[Any] | None = None
    default: Any = None
    description: str | None = None
    format: str | None = None
    minimum: int | float | None = None
    maximum: int | float | None = None
    exclusive_minimum: int | float | None = Field(
        default=None, alias='exclusiveMinimum'
    )
    exclusive_maximum: int | float | None = Field(
        default=None, alias='exclusiveMaximum'
    )
    min_length: int | None = Field(default=None, alias='minLength')
    max_length: int | None = Field(default=None, alias='maxLength')
    pattern: str | None = None
    asset_path: AssetPathExtension | None = Field(default=None, alias='x-asset-path')

    @property
    def ref_name(self) -> str | None:
        """从 ``#/components/schemas/<Name>`` 提取组件名。"""
        if self.ref is None:
            return None
        return self.ref.rsplit('/', 1)[-1]

    @property
    def is_null(self) -> bool:
        """是否为 JSON Schema null 类型节点。"""
        return self.type == 'null'

    @property
    def has_default(self) -> bool:
        """是否显式声明了 ``default``（区分未声明与显式 ``default: null``）。"""
        return 'default' in self.model_fields_set

    @property
    def array_item(self) -> SchemaNode | None:
        """若为数组且 ``items`` 是 Schema 对象，返回元素节点。"""
        if self.type == 'array' and isinstance(self.items, SchemaNode):
            return self.items
        return None

    @property
    def dict_value(self) -> SchemaNode | None:
        """若为对象且 ``additionalProperties`` 是 Schema 对象，返回值节点。"""
        if self.type == 'object' and isinstance(self.additional_properties, SchemaNode):
            return self.additional_properties
        return None

    def split_any_of(self) -> tuple[list[SchemaNode], bool]:
        """将 ``anyOf`` 拆分为 ``(非 null 变体列表, 是否可空)``。"""
        variants = self.any_of or []
        non_null = [variant for variant in variants if not variant.is_null]
        return non_null, len(non_null) < len(variants)

    def unwrap_nullable(self) -> tuple[SchemaNode, bool]:
        """若为单非空变体的 ``anyOf``（如 ``T | None``），解包返回 ``(内层节点, 是否可空)``。"""
        if self.any_of is not None:
            non_null, nullable = self.split_any_of()
            if len(non_null) == 1:
                return non_null[0], nullable
        return self, False

    def extract_constraints(self) -> dict[str, Any]:
        """提取校验约束，自动穿透单变体可空 ``anyOf``。"""
        target, _ = self.unwrap_nullable()
        constraints: dict[str, Any] = {}
        for attr_name, key in _CONSTRAINT_FIELDS:
            value = getattr(target, attr_name)
            if value is not None:
                constraints[key] = value
        return constraints


class MediaType(_OpenAPIModel):
    """OpenAPI Media Type 对象。"""

    schema_: SchemaNode | None = Field(default=None, alias='schema')


class Response(_OpenAPIModel):
    """OpenAPI Response 对象。"""

    description: str | None = None
    content: dict[str, MediaType] | None = None

    @property
    def json_schema(self) -> SchemaNode | None:
        """提取 ``application/json`` 响应体的 Schema 节点。"""
        if not self.content:
            return None
        media = self.content.get('application/json')
        return media.schema_ if media is not None else None


class Parameter(_OpenAPIModel):
    """OpenAPI Parameter 对象（path / query / header / cookie）。"""

    name: str
    location: str = Field(alias='in')
    required: bool | None = None
    description: str | None = None
    schema_: SchemaNode | None = Field(default=None, alias='schema')

    @property
    def is_required(self) -> bool:
        """判断参数是否必填（path 参数默认必填）。"""
        if self.required is not None:
            return self.required
        return self.location == 'path'

    @property
    def schema_node(self) -> SchemaNode:
        """返回参数 Schema 节点，缺省时返回空节点。"""
        return self.schema_ if self.schema_ is not None else SchemaNode()

    @property
    def resolved_description(self) -> str:
        """优先取参数级描述，其次回退到 Schema 级描述。"""
        return (
            self.description
            or (self.schema_.description if self.schema_ else None)
            or ''
        )


class Operation(_OpenAPIModel):
    """OpenAPI Operation 对象。"""

    tags: list[str] | None = None
    operation_id: str | None = Field(default=None, alias='operationId')
    summary: str | None = None
    description: str | None = None
    parameters: list[Parameter] | None = None
    responses: dict[str, Response] | None = None

    @property
    def primary_tag(self) -> str:
        """提取主 tag，缺失时回退到 ``'root'``。"""
        return self.tags[0] if self.tags else 'root'

    def ok_response_schema(self) -> SchemaNode | None:
        """提取 200 或 201 JSON 响应体的 Schema 节点。"""
        if not self.responses:
            return None
        ok_resp = self.responses.get('200') or self.responses.get('201')
        return ok_resp.json_schema if ok_resp is not None else None


class PathItem(_OpenAPIModel):
    """OpenAPI Path Item 对象。"""

    parameters: list[Parameter] | None = None
    get: Operation | None = None
    post: Operation | None = None
    put: Operation | None = None
    patch: Operation | None = None
    delete: Operation | None = None

    def iter_operations(self) -> Iterator[tuple[str, Operation]]:
        """按固定 HTTP 方法顺序迭代所有已定义的端点操作。"""
        for method in HTTP_METHODS:
            op = getattr(self, method)
            if op is not None:
                yield method, op


class TagObject(_OpenAPIModel):
    """OpenAPI 顶层 Tag 对象（含 ``x-displayName`` 扩展）。"""

    name: str
    description: str | None = None
    display_name: str | None = Field(default=None, alias='x-displayName')


class TagGroup(_OpenAPIModel):
    """OpenAPI ``x-tagGroups`` 顶层分组对象。"""

    name: str
    tags: list[str] = Field(default_factory=list)


class Components(_OpenAPIModel):
    """OpenAPI Components 对象。"""

    schemas: dict[str, SchemaNode] | None = None


class OpenAPIDocument(_OpenAPIModel):
    """OpenAPI 3.1 根文档子集模型。"""

    tags: list[TagObject] | None = None
    tag_groups: list[TagGroup] | None = Field(default=None, alias='x-tagGroups')
    paths: dict[str, PathItem] = Field(default_factory=dict)
    components: Components | None = None

    @property
    def schemas(self) -> dict[str, SchemaNode]:
        """快捷访问 ``components.schemas``。"""
        if self.components is None or self.components.schemas is None:
            return {}
        return self.components.schemas


SchemaNode.model_rebuild()
OpenAPIDocument.model_rebuild()
