"""生成只读列表和详情接口，所有响应复用 ORM → API 转换并支持 ETag 协商。"""

from collections.abc import Mapping

from fastapi import APIRouter, HTTPException, Query, Request, Response
from sqlmodel import col, select
from sqlmodel.sql.expression import SelectOfScalar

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
        operation_id='get_metadata',
        responses={
            304: {'description': '快照元数据未变化'},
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
        if query.ids:
            statement = statement.where(col(source_type.id).in_(query.ids))
        if binding.query is not None:
            statement = binding.query.apply(statement, query)
            if not isinstance(statement, SelectOfScalar):
                raise TypeError(f'{name} 的筛选函数必须返回 SelectOfScalar 查询语句')
            columns = statement.column_descriptions
            if len(columns) != 1 or columns[0].get('expr') is not source_type:
                raise TypeError(f'{name} 的筛选结果必须只选择原 ORM 资源')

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
        statement = (
            statement.order_by(None)
            .order_by(order_clause)
            .offset(query.offset)
            .limit(query.limit)
        )
        async with snapshot_manager.open_session(state) as (session, _):
            result = await session.scalars(statement)
            sources = list(result.unique().all())
            payload = await to_api(
                sources,
                session=session,
                asset_base_urls=asset_base_urls,
            )
        if etag is not None:
            _apply_cache_headers(response, etag)
        return payload

    async def get_resource(
        resource_id: int,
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
    router.add_api_route(
        '',
        list_resources,
        methods=['GET'],
        response_model=list[model],
        summary=f'{label}列表',
        operation_id=f'list_{name}',
        responses={304: {'description': '资源数据未变化'}},
    )
    router.add_api_route(
        '/{resource_id}',
        get_resource,
        methods=['GET'],
        response_model=model,
        summary=f'{label}详情',
        operation_id=f'get_{name}',
        responses={
            304: {'description': '资源数据未变化'},
            404: {'description': '资源不存在'},
        },
    )
    return router
