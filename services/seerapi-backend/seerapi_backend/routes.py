"""生成只读列表和详情接口，所有响应复用 ORM → API 转换并支持 ETag 协商。"""

from collections.abc import Mapping, Sequence
from typing import Annotated, Any
from urllib.parse import quote, urlencode

from fastapi import APIRouter, HTTPException, Path, Query, Request, Response
from sqlalchemy import func
from sqlmodel import col, select
from sqlmodel.sql.expression import SelectOfScalar

from seerapi_models.common import Page
from seerapi_models.core.assets import AssetPlatform
from seerapi_models.core.conversion import to_api
from seerapi_models.metadata import ApiMetadata, ApiMetadataORM

from .queries import ListQuery
from .resources import ResourceBinding
from .snapshot import (
    CACHE_CONTROL_HEADER,
    SnapshotManager,
    build_weak_etag,
    if_none_match_matches,
)

_ETAG_HEADER_DOC: dict[str, Any] = {
    'description': '基于端点内容哈希与运行配置计算的弱实体标签，用于条件请求缓存协商',
    'schema': {'type': 'string'},
}
_CACHE_CONTROL_HEADER_DOC: dict[str, Any] = {
    'description': f'缓存控制指令（存在哈希时为 `{CACHE_CONTROL_HEADER}`）',
    'schema': {'type': 'string'},
}
_LINK_HEADER_DOC: dict[str, Any] = {
    'description': (
        'RFC 8288 分页导航链接（相对 URI-Reference，按需包含 '
        'first / prev / next / last；空结果或首页即全部时省略）'
    ),
    'schema': {'type': 'string'},
}
_CACHE_HEADERS_DOC: dict[str, dict[str, Any]] = {
    'ETag': _ETAG_HEADER_DOC,
    'Cache-Control': _CACHE_CONTROL_HEADER_DOC,
}


def _join_operation_description(lead: str, resource_description: str | None) -> str:
    if not resource_description:
        return lead
    return f'{lead}\n\n{resource_description}'


def _not_modified_response(etag: str) -> Response:
    return Response(
        status_code=304,
        headers={
            'ETag': etag,
            'Cache-Control': CACHE_CONTROL_HEADER,
        },
    )


def _apply_cache_headers(response: Response, etag: str) -> None:
    response.headers['ETag'] = etag
    response.headers['Cache-Control'] = CACHE_CONTROL_HEADER


def _build_relative_page_url(
    path: str,
    query_items: Sequence[tuple[str, str]],
    *,
    offset: int,
    limit: int,
) -> str:
    """保留原有查询参数（含重复键），仅替换或补齐 offset 与 limit。"""
    params = [
        (key, value) for key, value in query_items if key not in ('offset', 'limit')
    ]
    params.append(('offset', str(offset)))
    params.append(('limit', str(limit)))
    return f'{path}?{urlencode(params, quote_via=quote)}'


def build_pagination_link_header(
    path: str,
    query_items: Sequence[tuple[str, str]],
    *,
    total: int,
    offset: int,
    limit: int,
) -> str | None:
    """按 RFC 8288 生成相对 URI-Reference 分页 Link 头（按需下发风格）。

    规则：
    - 空结果（total == 0）或首页即全部（offset == 0 且 total <= limit）时省略；
    - offset > 0 时下发 first 与 prev（越界页 offset >= total 时将 prev 钳制到有效末页）；
    - offset + limit < total 时下发 next 与 last；
    - 越界页（offset >= total > 0）额外下发 last 指向有效末页。
    """
    if total <= 0 or (offset == 0 and total <= limit):
        return None

    last_offset = ((total - 1) // limit) * limit
    links: list[str] = []

    if offset > 0:
        first_url = _build_relative_page_url(path, query_items, offset=0, limit=limit)
        prev_offset = last_offset if offset >= total else max(0, offset - limit)
        prev_url = _build_relative_page_url(
            path, query_items, offset=prev_offset, limit=limit
        )
        links.append(f'<{first_url}>; rel="first"')
        links.append(f'<{prev_url}>; rel="prev"')

    if offset + limit < total:
        next_url = _build_relative_page_url(
            path, query_items, offset=offset + limit, limit=limit
        )
        last_url = _build_relative_page_url(
            path, query_items, offset=last_offset, limit=limit
        )
        links.append(f'<{next_url}>; rel="next"')
        links.append(f'<{last_url}>; rel="last"')
    elif offset >= total:
        last_url = _build_relative_page_url(
            path, query_items, offset=last_offset, limit=limit
        )
        links.append(f'<{last_url}>; rel="last"')

    return ', '.join(links) if links else None


def create_metadata_router(
    snapshot_manager: SnapshotManager,
    *,
    runtime_fingerprint: str,
) -> APIRouter:
    """生成快照元数据接口；元数据是单例文档，不参与资源列表路由。"""
    router = APIRouter(tags=['metadata'])

    async def get_metadata(
        request: Request,
        response: Response,
    ) -> ApiMetadata | Response:
        state = await snapshot_manager.get_state()
        etag = (
            build_weak_etag(state.snapshot_hash, runtime_fingerprint)
            if state.snapshot_hash
            else None
        )
        if etag is not None and if_none_match_matches(
            request.headers.get('if-none-match'), etag
        ):
            return _not_modified_response(etag)

        async with snapshot_manager.open_session(state) as (session, resolved):
            source = await session.scalar(
                select(ApiMetadataORM).order_by(ApiMetadataORM.id).limit(1)
            )
            if source is None:
                raise HTTPException(status_code=404, detail='元数据不存在')
            metadata = await to_api(source)

        snapshot_hash = resolved.snapshot_hash or metadata.snapshot_hash
        metadata = metadata.model_copy(
            update={
                'snapshot_hash': snapshot_hash,
                'resources': dict(resolved.resources),
            }
        )
        if snapshot_hash:
            resolved_etag = build_weak_etag(snapshot_hash, runtime_fingerprint)
            if if_none_match_matches(
                request.headers.get('if-none-match'), resolved_etag
            ):
                return _not_modified_response(resolved_etag)
            _apply_cache_headers(response, resolved_etag)
        return metadata

    router.add_api_route(
        '/metadata',
        get_metadata,
        methods=['GET'],
        response_model=ApiMetadata,
        summary='API 元数据',
        description=(
            '获取当前数据快照的构建元信息、数据源与补丁版本、整库内容哈希'
            '（`snapshot_hash`）以及全部已发布端点的内容哈希与记录数。'
        ),
        response_description='当前数据快照元数据',
        operation_id='get_metadata',
        responses={
            200: {'headers': _CACHE_HEADERS_DOC},
            304: {'description': '快照元数据未变化', 'headers': _CACHE_HEADERS_DOC},
            404: {'description': '元数据不存在'},
        },
    )
    return router


def create_resource_router(
    binding: ResourceBinding,
    snapshot_manager: SnapshotManager,
    *,
    runtime_fingerprint: str,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
) -> APIRouter:
    name = binding.name
    model = binding.resource.model
    source_type = binding.conversion.source_type
    label = binding.resource.summary or name
    router = APIRouter(prefix=f'/{name}', tags=[name])

    async def list_resources(
        request: Request,
        response: Response,
        query: ListQuery = Query(),
    ) -> object:
        statement = select(source_type)
        has_filters = bool(query.ids)
        if query.ids:
            statement = statement.where(col(source_type.id).in_(query.ids))
        if binding.query is not None:
            filtered = binding.query.apply(statement, query)
            if not isinstance(filtered, SelectOfScalar):
                raise TypeError(f'{name} 的筛选函数必须返回 SelectOfScalar 查询语句')
            columns = filtered.column_descriptions
            if len(columns) != 1 or columns[0].get('expr') is not source_type:
                raise TypeError(f'{name} 的筛选结果必须只选择原 ORM 资源')
            if filtered is not statement:
                has_filters = True
            statement = filtered

        state = await snapshot_manager.get_state()
        digest = state.resources.get(name)
        etag = (
            build_weak_etag(digest.hash, runtime_fingerprint)
            if digest is not None
            else None
        )
        if etag is not None and if_none_match_matches(
            request.headers.get('if-none-match'), etag
        ):
            return _not_modified_response(etag)

        order_clause = (
            col(source_type.id).desc()
            if query.order == 'desc'
            else col(source_type.id).asc()
        )
        page_statement = (
            statement.order_by(None)
            .order_by(order_clause)
            .offset(query.offset)
            .limit(query.limit)
        )
        async with snapshot_manager.open_session(state) as (session, resolved):
            resolved_digest = resolved.resources.get(name)
            if not has_filters and resolved_digest is not None:
                total = resolved_digest.count
            else:
                count_statement = select(func.count()).select_from(
                    statement.with_only_columns(col(source_type.id))
                    .order_by(None)
                    .subquery()
                )
                total = int(await session.scalar(count_statement) or 0)

            if total == 0 or query.offset >= total:
                items: list[object] = []
            else:
                result = await session.scalars(page_statement)
                sources = list(result.unique().all())
                items = await to_api(
                    sources,
                    session=session,
                    asset_base_urls=asset_base_urls,
                )

        if etag is not None:
            _apply_cache_headers(response, etag)
        link_header = build_pagination_link_header(
            request.url.path,
            request.query_params.multi_items(),
            total=total,
            offset=query.offset,
            limit=query.limit,
        )
        if link_header is not None:
            response.headers['Link'] = link_header
        return Page(
            total=total,
            offset=query.offset,
            limit=query.limit,
            items=items,
        )

    async def get_resource(
        resource_id: Annotated[int, Path(description=f'{label} ID')],
        request: Request,
        response: Response,
    ) -> object:
        state = await snapshot_manager.get_state()
        digest = state.resources.get(name)
        etag = (
            build_weak_etag(digest.hash, runtime_fingerprint)
            if digest is not None
            else None
        )
        if etag is not None and if_none_match_matches(
            request.headers.get('if-none-match'), etag
        ):
            return _not_modified_response(etag)

        async with snapshot_manager.open_session(state) as (session, _):
            source = await session.get(source_type, resource_id)
            if source is None:
                raise HTTPException(status_code=404, detail='资源不存在')
            payload = await to_api(
                source,
                session=session,
                asset_base_urls=asset_base_urls,
            )
        if etag is not None:
            _apply_cache_headers(response, etag)
        return payload

    # 在注册前提供具体模型，FastAPI 才能展开该资源的参数及 OpenAPI。
    list_resources.__annotations__['query'] = (
        binding.query.params_model if binding.query is not None else ListQuery
    )
    list_lead = (
        f'分页并按条件筛选{label}列表，默认按 ID 升序返回。'
        if binding.query is not None
        else f'分页获取{label}列表，支持按 ID 批量筛选与排序。'
    )
    detail_lead = f'根据 ID 获取单个{label}详情。'
    resource_description = binding.resource.description

    router.add_api_route(
        '',
        list_resources,
        methods=['GET'],
        response_model=Page[model],
        summary=f'{label}列表',
        description=_join_operation_description(list_lead, resource_description),
        response_description=f'{label}分页列表',
        operation_id=f'list_{name}',
        responses={
            200: {
                'headers': {
                    'Link': _LINK_HEADER_DOC,
                    **_CACHE_HEADERS_DOC,
                }
            },
            304: {'description': '资源数据未变化', 'headers': _CACHE_HEADERS_DOC},
        },
    )
    router.add_api_route(
        '/{resource_id}',
        get_resource,
        methods=['GET'],
        response_model=model,
        summary=f'{label}详情',
        description=_join_operation_description(detail_lead, resource_description),
        response_description=f'{label}详情',
        operation_id=f'get_{name}',
        responses={
            200: {'headers': _CACHE_HEADERS_DOC},
            304: {'description': '资源数据未变化', 'headers': _CACHE_HEADERS_DOC},
            404: {'description': '资源不存在'},
        },
    )
    return router
