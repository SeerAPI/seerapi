"""SeerAPI 应用工厂。"""

from collections.abc import AsyncIterator, Iterable, Mapping
from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from seerapi_models.core.api import ResourceSpec
from seerapi_models.core.assets import AssetPlatform, AssetURLGenerator

from . import filters  # noqa: F401 -- 导入模块以注册内置资源查询。
from .resources import resolve_resources
from .routes import (
    SessionFactory,
    create_metadata_router,
    create_resource_router,
)


def create_app(
    session_factory: SessionFactory,
    *,
    resources: Iterable[ResourceSpec] | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
) -> FastAPI:
    """自动生成已发布资源的路由；调用方负责传入引擎的生命周期。"""
    # 启动时验证并复制部署配置，避免调用方修改映射影响运行中的应用。
    assets = AssetURLGenerator(asset_base_urls=asset_base_urls or {})
    bindings = resolve_resources(resources)
    app = FastAPI(title='SeerAPI', version='2')
    app.include_router(create_metadata_router(session_factory), prefix='/v2')
    for binding in bindings:
        app.include_router(
            create_resource_router(
                binding, session_factory, asset_base_urls=assets.asset_base_urls
            ),
            prefix='/v2',
        )
    return app


def create_default_app() -> FastAPI:
    """供 Uvicorn --factory 使用，从环境变量读取异步数据库 URL。"""
    database_url = os.environ.get('SEERAPI_DATABASE_URL')
    if not database_url:
        raise RuntimeError('请设置 SEERAPI_DATABASE_URL，指向已有的异步数据库')
    engine = create_async_engine(database_url)
    asset_base_urls: dict[AssetPlatform, str] = {}
    for platform in ('unity', 'flash', 'html5'):
        base_url = os.environ.get(f'SEERAPI_{platform.upper()}_ASSET_BASE_URL')
        if base_url is not None:
            asset_base_urls[platform] = base_url
    app = create_app(
        async_sessionmaker(engine, expire_on_commit=False),
        asset_base_urls=asset_base_urls,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            await engine.dispose()

    app.router.lifespan_context = lifespan
    return app
