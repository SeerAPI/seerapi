"""将 SpecIR 渲染为格式化后的 ``seerapi2/_generated/*.py`` 文件。

本模块负责代码生成流水线的最后一步：把强类型中间表示（:class:`SpecIR`）
输出为 6 个定位清晰的 Python 模块，并交由 ``ruff`` 统一做 import 清理、
排序与代码格式化：

- ``__init__.py``：生成包公开出口聚合。
- ``_models.py``：OpenAPI 中未能映射到 ``seerapi_models`` 的保底枚举与 DTO。
- ``_bound_models.py``：带二进制资源句柄（``AssetsView``）的绑定模型子类。
- ``_resources.py``：按资源分组的异步子客户端（含自动派生的 ``iter`` / ``get_many``）。
- ``_client_base.py``：``SeerAPIBase``，懒挂载全部资源子客户端与 ``resolve`` 精确重载。
- ``_registry.py``：供 ``client.resolve()`` 与 CLI 离线消费的静态元数据注册表。

约定：
- 所有缩进与多行块均通过 :class:`CodeWriter` 托管，不在渲染逻辑中手写前导空格。
- 大段固定骨架（如基类、静态 dataclass、尾部 ``model_rebuild`` 循环）集中定义在
  模块顶部的原始多行常量中，并通过 ``CodeWriter.raw()`` 嵌入。
"""

from collections.abc import Sequence
from pathlib import Path
import subprocess
import sys
import textwrap

from .ir import AssetFieldIR, BoundModelIR, OperationIR, ParamIR, ResourceIR, SpecIR
from .type_resolver import FallbackEnumIR, FallbackModelIR
from .writer import CodeWriter, escape_docstring

HEADER = '# 由 scripts/generate_sdk.py 自动生成，请勿手动修改。\n'


# ---------------------------------------------------------------------------
# 静态源码骨架（按目标生成文件归类，通过 CodeWriter.raw() 按需嵌入）
# ---------------------------------------------------------------------------

# _generated/__init__.py 为纯静态出口聚合，不依赖 SpecIR 动态内容。
_GENERATED_INIT_SOURCE = textwrap.dedent("""\
    \"\"\"自动生成的 SDK 模块（请勿手动修改）。\"\"\"

    from ._bound_models import BOUND_MODEL_MAP
    from ._client_base import SeerAPIBase
    from ._registry import (
        API_VERSION_PREFIX,
        RESOURCE_REGISTRY,
        AssetFieldMeta,
        ParamMeta,
        ResourceMeta,
    )

    __all__ = [
        'API_VERSION_PREFIX',
        'AssetFieldMeta',
        'BOUND_MODEL_MAP',
        'ParamMeta',
        'RESOURCE_REGISTRY',
        'ResourceMeta',
        'SeerAPIBase',
    ]
""")

# _bound_models.py 尾部的统一 model_rebuild 循环：
# 绑定子类跨模块继承自 seerapi_models 中的原模型，需要把原模型所在模块命名空间、
# seerapi_models 顶层导出与当前模块（含所有绑定子类）合并后重建 Pydantic schema，
# 否则前向引用或内嵌绑定类型解析会失败。
_BOUND_MODEL_REBUILD_SNIPPET = """
for _base_cls, _bound_cls in BOUND_MODEL_MAP.items():
    _ns: dict[str, Any] = {**vars(M)}
    _mod = sys.modules.get(_base_cls.__module__)
    if _mod is not None:
        _ns.update(vars(_mod))
    _ns.update(globals())
    _bound_cls.model_rebuild(force=True, _types_namespace=_ns)
"""

# _resources.py 顶部的公共基类：每个资源子客户端只保存 transport 与 assets 引用。
_BASE_RESOURCE_CLIENT_SNIPPET = """
class _BaseResourceClient:
    \"\"\"所有自动生成资源子客户端的公共基类。\"\"\"

    __slots__ = ('_assets', '_transport')

    def __init__(self, transport: AsyncTransport, assets: AssetClient) -> None:
        self._transport = transport
        self._assets = assets
"""

# _client_base.py 中 SeerAPIBase 的固定成员声明（位于类体内部，由 CodeWriter 自动缩进）。
_SEERAPI_BASE_MEMBERS_SNIPPET = """
_transport: AsyncTransport
assets: AssetClient

async def _resolve_ref(self, ref: ResourceRef[Any]) -> Any:
    raise NotImplementedError
"""

# _client_base.py 中 SeerAPIBase.resolve 的泛型兜底重载与运行期实现。
_SEERAPI_BASE_RESOLVE_FALLBACK_SNIPPET = """
@overload
async def resolve(self, ref: ResourceRef[TResModel]) -> TResModel: ...

async def resolve(self, ref: ResourceRef[Any]) -> Any:
    \"\"\"解析 ResourceRef 引用并返回对应的完整资源实例（带二进制资源绑定）。\"\"\"
    return await self._resolve_ref(ref)
"""

# _registry.py 顶部的三个静态元数据 dataclass，供 CLI 与运行期 resolve() 离线查询。
_REGISTRY_DATACLASSES_SNIPPET = """
@dataclass(frozen=True, slots=True)
class ParamMeta:
    \"\"\"列表查询参数元数据。\"\"\"

    name: str
    cli_type: str
    required: bool
    default: Any
    description: str
    constraints: Mapping[str, Any]
    enum_values: tuple[Any, ...] | None = None


@dataclass(frozen=True, slots=True)
class AssetFieldMeta:
    \"\"\"模型二进制资源字段元数据。\"\"\"

    attr_name: str
    field_name: str
    platform: AssetPlatform
    multiple: bool
    url_field: str | None
    description: str


@dataclass(frozen=True, slots=True)
class ResourceMeta:
    \"\"\"API 资源静态元数据。\"\"\"

    name: str
    attr_name: str
    summary: str
    description: str
    group: str | None
    model: type[BaseModel] | None
    bound_model: type[BaseModel] | None
    get_path: str | None
    list_path: str | None
    has_get_by_id: bool
    list_params: tuple[ParamMeta, ...]
    assets: tuple[AssetFieldMeta, ...]
"""


# ---------------------------------------------------------------------------
# 通用渲染辅助函数
# ---------------------------------------------------------------------------


def _format_path_expr(op: OperationIR) -> str:
    """将端点路径转为 Python 字符串或 f-string 表达式。

    示例：
    - 无路径参数：``/v2/pet`` -> ``'/v2/pet'``
    - 含路径参数：``/v2/pet/{resource_id}``（若 python_name 改写为 ``resource_id``）
      -> ``f'/v2/pet/{resource_id}'``
    """
    if not op.path_params:
        return repr(op.path)
    formatted = op.path
    for param in op.path_params:
        formatted = formatted.replace(f'{{{param.name}}}', f'{{{param.python_name}}}')
    return f"f'{formatted}'"


def _render_param_signature(param: ParamIR) -> str:
    """渲染单个函数参数签名片段。

    示例：
    - 必填：``id: int``
    - 可选：``limit: int = 20``
    """
    if param.required:
        return f'{param.python_name}: {param.type_expr}'
    return f'{param.python_name}: {param.type_expr} = {param.default_repr}'


def _build_param_doc_args(
    params: Sequence[ParamIR],
    extra_args: Sequence[tuple[str, str]] = (),
) -> list[tuple[str, str]]:
    """将参数 IR 与附加参数整理为 ``CodeWriter.docstring(args=...)`` 所需列表。

    若参数的 ``description`` 经清理后为空，则回退为原始参数名，避免生成空描述项。
    """
    doc_args = [
        (param.python_name, escape_docstring(param.description) or param.name)
        for param in params
    ]
    doc_args.extend(extra_args)
    return doc_args


# ---------------------------------------------------------------------------
# 1. _models.py：保底枚举与 DTO
# ---------------------------------------------------------------------------


def _render_fallback_enum(w: CodeWriter, enum_ir: FallbackEnumIR) -> None:
    """渲染单个保底枚举类。

    生成示例::

        class CustomLevel(StrEnum):
            \"\"\"自定义难度枚举\"\"\"

            EASY = 'easy'
            HARD = 'hard'
    """
    with w.block(f'class {enum_ir.class_name}({enum_ir.base_type}):', trailing_blank=2):
        if enum_ir.description:
            w.docstring(enum_ir.description)
            w.blank()
        for member_name, member_val in enum_ir.values:
            w.line(f'{member_name} = {member_val!r}')


def _render_fallback_model(w: CodeWriter, model_ir: FallbackModelIR) -> None:
    """渲染单个保底 Pydantic 模型类。

    生成示例::

        class CustomSummaryDTO(BaseModel):
            total: int = Field(description='总数')
            note: str | None = Field(default=None)
    """
    with w.block(f'class {model_ir.class_name}(BaseModel):', trailing_blank=2):
        if model_ir.description:
            w.docstring(model_ir.description)
            w.blank()
        if not model_ir.fields:
            w.line('pass')
            return
        for field_ir in model_ir.fields:
            if field_ir.required:
                if field_ir.description:
                    w.line(
                        f'{field_ir.name}: {field_ir.type_expr} = '
                        f'Field(description={field_ir.description!r})'
                    )
                else:
                    w.line(f'{field_ir.name}: {field_ir.type_expr}')
            else:
                args = [f'default={field_ir.default_repr}']
                if field_ir.description:
                    args.append(f'description={field_ir.description!r}')
                w.line(
                    f'{field_ir.name}: {field_ir.type_expr} = Field({", ".join(args)})'
                )


def render_models_py(spec: SpecIR) -> str:
    """渲染 ``_models.py``（存放 OpenAPI 中未能映射到 ``seerapi_models`` 的保底类型）。"""
    if not spec.fallback_enums and not spec.fallback_models:
        return (
            '"""保底生成的 OpenAPI 类型（当前全部类型均直接复用 seerapi_models）。"""\n'
        )

    w = CodeWriter()
    w.raw("""
        \"\"\"保底生成的 OpenAPI 类型（未能直接映射到 seerapi_models 的 DTO/枚举）。\"\"\"

        from datetime import datetime
        from enum import IntEnum, StrEnum
        from typing import Any, Literal

        from pydantic import BaseModel, Field

        import seerapi_models as M
    """)
    w.blank()

    for enum_ir in spec.fallback_enums:
        _render_fallback_enum(w, enum_ir)

    for model_ir in spec.fallback_models:
        _render_fallback_model(w, model_ir)

    return w.build()


# ---------------------------------------------------------------------------
# 2. _bound_models.py：二进制资源视图与绑定模型子类
# ---------------------------------------------------------------------------


def _render_asset_property(w: CodeWriter, asset: AssetFieldIR) -> None:
    """在 ``AssetsView`` 中渲染单个二进制资源句柄属性。

    根据 ``asset.multiple`` 区分单文件与多文件列表：
    - 单文件：返回 ``AssetHandle``，委托给 ``self._handle(...)``
    - 多文件：返回 ``AssetHandleList``，委托给 ``self._handle_list(...)``

    生成示例::

        @property
        def head(self) -> AssetHandle:
            \"\"\"头像\"\"\"
            return self._handle(self._model.head_path, platform='unity')
    """
    return_type = 'AssetHandleList' if asset.multiple else 'AssetHandle'
    helper_method = '_handle_list' if asset.multiple else '_handle'
    w.line('@property')
    with w.block(f'def {asset.attr_name}(self) -> {return_type}:', trailing_blank=1):
        if asset.description:
            w.docstring(asset.description)
        w.line(
            f'return self.{helper_method}('
            f'self._model.{asset.field_name}, platform={asset.platform!r})'
        )


def _render_assets_view_class(w: CodeWriter, model: BoundModelIR) -> None:
    """渲染某个绑定模型对应的 ``XxxAssetsView`` 句柄视图类。

    生成示例::

        class PetAssetsView(AssetsView):
            \"\"\"Pet 的二进制资源句柄视图。\"\"\"

            _ASSET_FIELDS: ClassVar[tuple[tuple[str, str, AssetPlatform, bool], ...]] = (
                ('head', 'head_path', 'unity', False),
            )
            _model: M.Pet

            @property
            def head(self) -> AssetHandle:
                ...
    """
    specs = ', '.join(
        f'({f.attr_name!r}, {f.field_name!r}, {f.platform!r}, {f.multiple!r})'
        for f in model.asset_fields
    )
    with w.block(f'class {model.view_class_name}(AssetsView):', trailing_blank=2):
        w.docstring(f'{model.class_name} 的二进制资源句柄视图。')
        w.blank()
        w.line(
            f'_ASSET_FIELDS: ClassVar[tuple[tuple[str, str, AssetPlatform, bool], ...]] = ({specs},)'
        )
        w.line(f'_model: {model.base_expr}')
        w.blank()
        for asset in model.asset_fields:
            _render_asset_property(w, asset)


def _render_bound_subclass(w: CodeWriter, model: BoundModelIR) -> None:
    """渲染 ``class Xxx(BoundModel, M.Xxx)`` 绑定子类。

    生成示例::

        class Pet(BoundModel, M.Pet):
            \"\"\"绑定了二进制资源访问能力的 Pet 模型子类。\"\"\"

            gender: PetGender  # type: ignore[assignment]

            @property
            def assets(self) -> PetAssetsView:
                \"\"\"获取当前 Pet 实例的二进制资源视图。\"\"\"
                return PetAssetsView(self, self._require_assets())

    说明：
    - 内嵌字段将基类属性的类型收窄为绑定子类（如 ``M.PetGender`` -> ``PetGender``），
      静态类型检查器会将其视作可变字段的不安全协变覆写，因此必须附加
      ``# type: ignore[assignment]``；运行期由 ``BoundModel`` 保证字段转换一致。
    """
    with w.block(
        f'class {model.class_name}(BoundModel, {model.base_expr}):',
        trailing_blank=2,
    ):
        w.docstring(f'绑定了二进制资源访问能力的 {model.class_name} 模型子类。')
        w.blank()

        body_written = False
        for nested in model.nested_fields:
            body_written = True
            if nested.default_expr is not None:
                w.line(
                    f'{nested.field_name}: {nested.annotation_expr} = '
                    f'{nested.default_expr}  # type: ignore[assignment]'
                )
            else:
                w.line(
                    f'{nested.field_name}: {nested.annotation_expr}  # type: ignore[assignment]'
                )

        if model.asset_fields:
            if body_written:
                w.blank()
            body_written = True
            w.line('@property')
            with w.block(f'def assets(self) -> {model.view_class_name}:'):
                w.docstring(f'获取当前 {model.class_name} 实例的二进制资源视图。')
                w.line(f'return {model.view_class_name}(self, self._require_assets())')

        if not body_written:
            w.line('pass')


def _render_bound_model_block(w: CodeWriter, model: BoundModelIR) -> None:
    """渲染单个绑定模型的完整定义块（可选的 ``AssetsView`` + ``BoundModel`` 子类）。"""
    if model.asset_fields:
        _render_assets_view_class(w, model)
    _render_bound_subclass(w, model)


def render_bound_models_py(spec: SpecIR) -> str:
    """渲染 ``_bound_models.py``（带二进制资源的绑定子类及 ``AssetsView``）。"""
    uses_models = any(m.base_expr.startswith('_models.') for m in spec.bound_models)
    uses_field = any(
        nested.default_expr is not None
        for m in spec.bound_models
        for nested in m.nested_fields
    )

    w = CodeWriter()
    w.raw("""
        \"\"\"自动生成的客户端绑定模型与二进制资源视图。\"\"\"

        import sys
        from typing import Any, ClassVar
    """)
    w.blank()
    if uses_field:
        w.line('from sqlmodel import Field')
        w.blank()
    w.raw("""
        from seerapi2._runtime.assets import AssetHandle, AssetHandleList, AssetsView
        from seerapi2._runtime.bound import BoundModel
        import seerapi_models as M
        from seerapi_models.core.assets import AssetPlatform
    """)
    if uses_models:
        w.line('from . import _models')
    w.blank(2)

    for model in spec.bound_models:
        _render_bound_model_block(w, model)

    with w.parens(
        'BOUND_MODEL_MAP: dict[type, type[BoundModel]] = {',
        '}',
        trailing_blank=1,
    ):
        for model in spec.bound_models:
            w.line(f'{model.base_expr}: {model.class_name},')

    w.raw(_BOUND_MODEL_REBUILD_SNIPPET)
    w.blank()
    return w.build()


# ---------------------------------------------------------------------------
# 3. _resources.py：异步资源子客户端集合
# ---------------------------------------------------------------------------


def _render_primary_operation(
    w: CodeWriter,
    resource: ResourceIR,
    op: OperationIR,
) -> None:
    """渲染单个 OpenAPI 端点对应的主异步方法（``get`` / ``list`` / 自定义端点）。

    签名约定：
    - 路径参数按顺序作为位置参数。
    - 若存在查询参数，在 ``*`` 之后全部作为关键字参数，避免调用方传错位置。

    生成示例::

        async def list(
            self, *, offset: int = 0, limit: int = 20
        ) -> list[B.Pet]:
            \"\"\"精灵列表\"\"\"
            params: dict[str, Any] = {
                'offset': offset,
                'limit': limit,
            }
            return await self._transport.request_model(
                'GET',
                '/v2/pet',
                response_type=list[B.Pet],
                params=params,
                asset_client=self._assets,
            )
    """
    sig_parts = ['self']
    sig_parts.extend(_render_param_signature(p) for p in op.path_params)
    if op.query_params:
        sig_parts.append('*')
        sig_parts.extend(_render_param_signature(p) for p in op.query_params)

    header = (
        f'async def {op.method_name}({", ".join(sig_parts)}) -> '
        f'{op.response_type_expr}:'
    )
    path_expr = _format_path_expr(op)

    with w.block(header, trailing_blank=1):
        w.docstring(
            op.summary or f'{resource.summary} {op.method_name}',
            op.description,
            args=_build_param_doc_args((*op.path_params, *op.query_params)),
        )
        if op.query_params:
            with w.parens('params: dict[str, Any] = {', '}'):
                for param in op.query_params:
                    w.line(f'{param.name!r}: {param.python_name},')
        with w.parens('return await self._transport.request_model(', ')'):
            w.line(f'{op.http_method!r},')
            w.line(f'{path_expr},')
            w.line(f'response_type={op.response_type_expr},')
            if op.query_params:
                w.line('params=params,')
            w.line('asset_client=self._assets,')


def _render_iter_method(
    w: CodeWriter,
    resource: ResourceIR,
    op: OperationIR,
) -> None:
    """为支持 ``offset``/``limit`` 分页的 ``list`` 端点派生 ``iter()`` 异步迭代器。

    会自动剔除 ``offset`` 与 ``limit``，保留其余筛选参数并透传给 ``self.list(...)``，
    同时补充 ``start_offset`` 与 ``page_size`` 控制翻页行为。

    生成示例::

        def iter(
            self,
            *,
            ids: list[int] = [],
            start_offset: int = 0,
            page_size: int = 50,
        ) -> AsyncIterator[B.Pet]:
            \"\"\"自动翻页迭代精灵列表。\"\"\"
            return iter_offset_pages(
                lambda offset, limit: self.list(ids=ids, offset=offset, limit=limit),
                start_offset=start_offset,
                page_size=page_size,
                max_page_size=50,
            )
    """
    assert op.item_type_expr is not None
    filter_params = tuple(
        p for p in op.query_params if p.name not in {'offset', 'limit'}
    )
    iter_sig = [
        'self',
        '*',
        *(_render_param_signature(p) for p in filter_params),
        'start_offset: int = 0',
        f'page_size: int = {op.max_limit}',
    ]
    call_kwargs = [
        *(f'{p.python_name}={p.python_name}' for p in filter_params),
        'offset=offset',
        'limit=limit',
    ]

    with w.block(
        f'def iter({", ".join(iter_sig)}) -> AsyncIterator[{op.item_type_expr}]:',
        trailing_blank=1,
    ):
        w.docstring(
            f'自动翻页迭代{resource.summary}列表。',
            args=_build_param_doc_args(
                filter_params,
                extra_args=(
                    ('start_offset', '起始偏移量，默认 0'),
                    ('page_size', f'单页请求条数，范围 1-{op.max_limit}'),
                ),
            ),
        )
        with w.parens('return iter_offset_pages(', ')'):
            w.line(f'lambda offset, limit: self.list({", ".join(call_kwargs)}),')
            w.line('start_offset=start_offset,')
            w.line('page_size=page_size,')
            w.line(f'max_page_size={op.max_limit},')


def _render_get_many_method(
    w: CodeWriter,
    resource: ResourceIR,
    op: OperationIR,
) -> None:
    """为支持 ``ids`` 筛选的 ``list`` 端点派生 ``get_many()`` 批量获取方法。

    运行期由 ``fetch_many_by_ids`` 自动去重并按 ``max_limit`` 切分批次请求。

    生成示例::

        async def get_many(
            self, ids: Sequence[int], *, chunk_size: int = 50
        ) -> list[B.Pet]:
            \"\"\"按 ID 列表自动去重并分片批量获取精灵。\"\"\"
            return await fetch_many_by_ids(
                lambda chunk: self.list(ids=chunk, offset=0, limit=len(chunk)),
                ids,
                chunk_size=chunk_size,
                max_chunk_size=50,
            )
    """
    assert op.item_type_expr is not None
    header = (
        f'async def get_many(self, ids: Sequence[int], *, '
        f'chunk_size: int = {op.max_limit}) -> list[{op.item_type_expr}]:'
    )
    with w.block(header, trailing_blank=1):
        w.docstring(
            f'按 ID 列表自动去重并分片批量获取{resource.summary}。',
            args=(
                ('ids', '目标资源 ID 序列'),
                ('chunk_size', f'单次请求的分片大小，范围 1-{op.max_limit}'),
            ),
        )
        with w.parens('return await fetch_many_by_ids(', ')'):
            w.line(
                'lambda chunk: self.list(ids=chunk, offset=0, limit=len(chunk)),',
            )
            w.line('ids,')
            w.line('chunk_size=chunk_size,')
            w.line(f'max_chunk_size={op.max_limit},')


def _render_operation_methods(
    w: CodeWriter,
    resource: ResourceIR,
    op: OperationIR,
) -> None:
    """渲染单个端点对应的主方法及其自动派生的便捷方法（``iter`` / ``get_many``）。"""
    _render_primary_operation(w, resource, op)
    if op.has_pagination and op.item_type_expr is not None:
        _render_iter_method(w, resource, op)
    if op.has_ids and op.item_type_expr is not None:
        _render_get_many_method(w, resource, op)


def render_resources_py(spec: SpecIR) -> str:
    """渲染 ``_resources.py``（全部资源子客户端类）。"""
    uses_models = bool(spec.fallback_enums or spec.fallback_models)
    uses_bound = bool(spec.bound_models)

    w = CodeWriter()
    w.raw("""
        \"\"\"自动生成的异步资源子客户端集合。\"\"\"

        from __future__ import annotations

        from collections.abc import AsyncIterator, Sequence
        from datetime import datetime
        from typing import Any, Literal

        from seerapi2._runtime.assets import AssetClient
        from seerapi2._runtime.pagination import fetch_many_by_ids, iter_offset_pages
        from seerapi2._runtime.transport import AsyncTransport
        import seerapi_models as M
    """)
    if uses_bound:
        w.line('from . import _bound_models as B')
    if uses_models:
        w.line('from . import _models')
    w.blank(2)

    w.raw(_BASE_RESOURCE_CLIENT_SNIPPET)
    w.blank(2)

    for resource in spec.resources:
        with w.block(
            f'class {resource.class_name}(_BaseResourceClient):',
            trailing_blank=1,
        ):
            w.docstring(f'{resource.summary}接口。', resource.description)
            w.blank()
            for op in resource.operations:
                _render_operation_methods(w, resource, op)

    return w.build()


# ---------------------------------------------------------------------------
# 4. _client_base.py：SeerAPIBase 与精确 resolve 重载
# ---------------------------------------------------------------------------


def _collect_bound_resource_models(spec: SpecIR) -> list[tuple[str, str]]:
    """收集需要为 ``SeerAPIBase.resolve()`` 生成精确 ``@overload`` 的模型映射。

    仅收录来源为 ``seerapi_models``（``M.*``）且存在对应绑定子类的主模型，
    并按 ``model_expr`` 去重，防止多个资源 tag 共享同一模型时产出重复重载。

    返回示例：``[('M.Pet', 'B.Pet'), ('M.Skill', 'B.Skill')]``。
    """
    bound_by_schema = {m.schema_name: m for m in spec.bound_models}
    result: list[tuple[str, str]] = []
    seen_base: set[str] = set()
    for resource in spec.resources:
        if (
            resource.model_schema_name in bound_by_schema
            and resource.model_expr is not None
            and resource.model_expr.startswith('M.')
            and resource.model_expr not in seen_base
        ):
            bound_ir = bound_by_schema[resource.model_schema_name]
            result.append((resource.model_expr, f'B.{bound_ir.class_name}'))
            seen_base.add(resource.model_expr)
    return result


def render_client_base_py(spec: SpecIR) -> str:
    """渲染 ``_client_base.py``（``SeerAPIBase``，懒挂载全部资源子客户端）。

    生成示例::

        class SeerAPIBase:
            ...
            @overload
            async def resolve(self, ref: ResourceRef[M.Pet]) -> B.Pet: ...

            @overload
            async def resolve(self, ref: ResourceRef[TResModel]) -> TResModel: ...

            @cached_property
            def pet(self) -> R.PetClient:
                \"\"\"精灵接口。\"\"\"
                return R.PetClient(self._transport, self.assets)
    """
    bound_resource_models = _collect_bound_resource_models(spec)

    w = CodeWriter()
    w.raw("""
        \"\"\"自动生成的 SeerAPI 客户端基类。\"\"\"

        from functools import cached_property
        from typing import Any, TypeVar, overload

        from seerapi2._runtime.assets import AssetClient
        from seerapi2._runtime.transport import AsyncTransport
        import seerapi_models as M
        from seerapi_models.common import ResourceRef
        from seerapi_models.core.api import BaseAPIResource
        from . import _bound_models as B
        from . import _resources as R

        TResModel = TypeVar('TResModel', bound=BaseAPIResource)
    """)
    w.blank(2)

    with w.block('class SeerAPIBase:'):
        w.docstring('挂载所有自动生成资源子客户端的基类。')
        w.blank()
        w.raw(_SEERAPI_BASE_MEMBERS_SNIPPET)
        w.blank()

        for base_expr, bound_expr in bound_resource_models:
            w.line('@overload')
            w.line(
                f'async def resolve(self, ref: ResourceRef[{base_expr}]) -> '
                f'{bound_expr}: ...'
            )
            w.blank()

        w.raw(_SEERAPI_BASE_RESOLVE_FALLBACK_SNIPPET)
        w.blank()

        for resource in spec.resources:
            w.line('@cached_property')
            with w.block(
                f'def {resource.attr_name}(self) -> R.{resource.class_name}:',
                trailing_blank=1,
            ):
                w.docstring(f'{resource.summary}接口。', resource.description)
                w.line(f'return R.{resource.class_name}(self._transport, self.assets)')

    return w.build()


# ---------------------------------------------------------------------------
# 5. _registry.py：离线静态元数据注册表
# ---------------------------------------------------------------------------


def _render_param_meta(w: CodeWriter, param: ParamIR) -> None:
    """渲染单条 ``ParamMeta(...)`` 列表查询参数元数据。"""
    with w.parens('ParamMeta(', '),'):
        w.line(f'name={param.name!r},')
        w.line(f'cli_type={param.cli_type!r},')
        w.line(f'required={param.required!r},')
        w.line(f'default={param.default_value!r},')
        w.line(f'description={param.description!r},')
        w.line(f'constraints={param.constraints!r},')
        w.line(f'enum_values={param.enum_values!r},')


def _render_asset_field_meta(w: CodeWriter, asset: AssetFieldIR) -> None:
    """渲染单条 ``AssetFieldMeta(...)`` 二进制资源字段元数据。"""
    with w.parens('AssetFieldMeta(', '),'):
        w.line(f'attr_name={asset.attr_name!r},')
        w.line(f'field_name={asset.field_name!r},')
        w.line(f'platform={asset.platform!r},')
        w.line(f'multiple={asset.multiple!r},')
        w.line(f'url_field={asset.url_field!r},')
        w.line(f'description={asset.description!r},')


def _render_resource_meta(
    w: CodeWriter,
    resource: ResourceIR,
    bound_ir: BoundModelIR | None,
) -> None:
    """渲染 ``RESOURCE_REGISTRY`` 中的单个资源条目。

    生成示例::

        'pet': ResourceMeta(
            name='pet',
            attr_name='pet',
            summary='精灵',
            description='精灵基础数据资源。',
            group='精灵',
            model=M.Pet,
            bound_model=B.Pet,
            get_path='/v2/pet/{resource_id}',
            list_path='/v2/pet',
            has_get_by_id=True,
            list_params=(ParamMeta(...),),
            assets=(AssetFieldMeta(...),),
        ),
    """
    get_op = next((o for o in resource.operations if o.method_name == 'get'), None)
    list_op = next((o for o in resource.operations if o.method_name == 'list'), None)
    has_get_by_id = bool(get_op is not None and len(get_op.path_params) == 1)

    with w.parens(f'{resource.tag!r}: ResourceMeta(', '),'):
        w.line(f'name={resource.tag!r},')
        w.line(f'attr_name={resource.attr_name!r},')
        w.line(f'summary={resource.summary!r},')
        w.line(f'description={resource.description!r},')
        w.line(f'group={resource.group!r},')
        w.line(f'model={resource.model_expr or "None"},')
        w.line(f'bound_model={resource.bound_model_expr or "None"},')
        w.line(f'get_path={(get_op.path if get_op is not None else None)!r},')
        w.line(f'list_path={(list_op.path if list_op is not None else None)!r},')
        w.line(f'has_get_by_id={has_get_by_id!r},')

        if list_op is not None and list_op.query_params:
            with w.parens('list_params=(', '),'):
                for param in list_op.query_params:
                    _render_param_meta(w, param)
        else:
            w.line('list_params=(),')

        if bound_ir is not None and bound_ir.asset_fields:
            with w.parens('assets=(', '),'):
                for asset in bound_ir.asset_fields:
                    _render_asset_field_meta(w, asset)
        else:
            w.line('assets=(),')


def render_registry_py(spec: SpecIR) -> str:
    """渲染 ``_registry.py``（供 ``client.resolve()`` 与 CLI 离线消费的静态元数据表）。"""
    uses_models = bool(spec.fallback_enums or spec.fallback_models)
    uses_bound = bool(spec.bound_models)
    bound_by_schema = {m.schema_name: m for m in spec.bound_models}

    w = CodeWriter()
    w.raw("""
        \"\"\"自动生成的资源、查询参数与二进制资源静态元数据注册表。\"\"\"

        from collections.abc import Mapping
        from dataclasses import dataclass
        from typing import Any

        from pydantic import BaseModel

        import seerapi_models as M
        from seerapi_models.core.assets import AssetPlatform
    """)
    if uses_bound:
        w.line('from . import _bound_models as B')
    if uses_models:
        w.line('from . import _models')
    w.blank(2)

    w.raw(_REGISTRY_DATACLASSES_SNIPPET)
    w.blank(2)

    w.line(f'API_VERSION_PREFIX: str = {spec.api_version_prefix!r}')
    w.blank()

    with w.parens(
        'RESOURCE_REGISTRY: dict[str, ResourceMeta] = {',
        '}',
        trailing_blank=1,
    ):
        for resource in spec.resources:
            bound_ir = (
                bound_by_schema.get(resource.model_schema_name)
                if resource.model_schema_name is not None
                else None
            )
            _render_resource_meta(w, resource, bound_ir)

    return w.build()


# ---------------------------------------------------------------------------
# 6. __init__.py 与格式化/落盘入口
# ---------------------------------------------------------------------------


def render_generated_init_py(spec: SpecIR) -> str:
    """渲染 ``_generated/__init__.py``。"""
    del spec  # 当前公开导出集合固定，不依赖 SpecIR 字段
    return _GENERATED_INIT_SOURCE


def _format_with_ruff(
    name: str,
    content: str,
    *,
    cwd: Path,
    ruff_bin: str | None = None,
) -> bytes:
    """依次执行 ``ruff check --fix`` 与 ``ruff format``，输出规范化的 LF UTF-8 字节。

    两步分工：
    1. ``ruff check --fix``：清理未使用的保底导入（``F401``）并按项目 isort 规则排序；
    2. ``ruff format``：统一单引号、88 列折行与空行间距，确保生成结果与仓库风格一致。
    """
    raw = (HEADER + content).encode('utf-8')
    cmd_base = [ruff_bin] if ruff_bin else [sys.executable, '-m', 'ruff']

    checked = subprocess.run(
        [
            *cmd_base,
            'check',
            '--fix',
            '--exit-zero',
            '--stdin-filename',
            f'seerapi2/_generated/{name}',
            '-',
        ],
        input=raw,
        capture_output=True,
        cwd=cwd,
        check=True,
    )
    formatted = subprocess.run(
        [
            *cmd_base,
            'format',
            '--stdin-filename',
            f'seerapi2/_generated/{name}',
            '-',
        ],
        input=checked.stdout,
        capture_output=True,
        cwd=cwd,
        check=True,
    )
    return formatted.stdout.replace(b'\r\n', b'\n')


def render_all(
    spec: SpecIR,
    *,
    package_root: Path,
    ruff_bin: str | None = None,
) -> dict[str, bytes]:
    """在内存中渲染并格式化全部 ``_generated`` 文件。"""
    raw_files: dict[str, str] = {
        '__init__.py': render_generated_init_py(spec),
        '_models.py': render_models_py(spec),
        '_bound_models.py': render_bound_models_py(spec),
        '_resources.py': render_resources_py(spec),
        '_client_base.py': render_client_base_py(spec),
        '_registry.py': render_registry_py(spec),
    }
    return {
        name: _format_with_ruff(name, content, cwd=package_root, ruff_bin=ruff_bin)
        for name, content in raw_files.items()
    }


def write_or_check(
    outputs: dict[str, bytes],
    output_dir: Path,
    *,
    check: bool,
) -> list[Path]:
    """写入或比对生成文件，返回有变更的文件列表。"""
    changed: list[Path] = []
    if not check:
        output_dir.mkdir(parents=True, exist_ok=True)
    for name, content in outputs.items():
        target = output_dir / name
        if not target.exists() or target.read_bytes() != content:
            changed.append(target)
            if not check:
                target.write_bytes(content)
    return changed
