"""生成只读列表和详情接口，所有响应复用 ORM → API 转换。"""

from collections.abc import AsyncIterator, Callable, Mapping

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select
from sqlmodel.sql.expression import SelectOfScalar

from seerapi_models.core.assets import AssetPlatform
from seerapi_models.core.conversion import to_api
from seerapi_models.metadata import ApiMetadata, ApiMetadataORM

from .queries import ListQuery
from .resources import ResourceBinding

SessionFactory = Callable[[], AsyncSession]


def _session_dependency(
    session_factory: SessionFactory,
) -> Callable[[], AsyncIterator[AsyncSession]]:
    async def get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    return get_session


def create_metadata_router(session_factory: SessionFactory) -> APIRouter:
    """生成快照元数据接口；元数据是单例文档，不参与资源列表路由。"""
    router = APIRouter(tags=['metadata'])

    async def get_metadata(
        session: AsyncSession = Depends(_session_dependency(session_factory)),
    ) -> ApiMetadata:
        source = await session.scalar(
            select(ApiMetadataORM).order_by(ApiMetadataORM.id).limit(1)
        )
        if source is None:
            raise HTTPException(status_code=404, detail='元数据不存在')
        return await to_api(source)

    router.add_api_route(
        '/metadata',
        get_metadata,
        methods=['GET'],
        response_model=ApiMetadata,
        summary='API 元数据',
        operation_id='get_metadata',
        responses={404: {'description': '元数据不存在'}},
    )
    return router


def create_resource_router(
    binding: ResourceBinding,
    session_factory: SessionFactory,
    *,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
) -> APIRouter:
    name = binding.name
    model = binding.resource.model
    source_type = binding.conversion.source_type
    label = binding.resource.summary or name
    router = APIRouter(prefix=f'/{name}', tags=[name])
    get_session = _session_dependency(session_factory)

    async def list_resources(
        query: ListQuery = Query(),
        session: AsyncSession = Depends(get_session),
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
        statement = (
            statement.order_by(None)
            .order_by(source_type.id)
            .offset(query.offset)
            .limit(query.limit)
        )
        result = await session.scalars(statement)
        sources = list(result.unique().all())
        return await to_api(
            sources,
            session=session,
            asset_base_urls=asset_base_urls,
        )

    async def get_resource(
        resource_id: int,
        session: AsyncSession = Depends(get_session),
    ) -> object:
        source = await session.get(source_type, resource_id)
        if source is None:
            raise HTTPException(status_code=404, detail='资源不存在')
        return await to_api(
            source,
            session=session,
            asset_base_urls=asset_base_urls,
        )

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
    )
    router.add_api_route(
        '/{resource_id}',
        get_resource,
        methods=['GET'],
        response_model=model,
        summary=f'{label}详情',
        operation_id=f'get_{name}',
        responses={404: {'description': '资源不存在'}},
    )
    return router
