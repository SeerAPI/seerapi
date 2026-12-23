"""SeerAPI 应用工厂。"""

from collections.abc import AsyncIterator, Iterable, Mapping
from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from scalar_fastapi import add_scalar_reference
from sqlalchemy.ext.asyncio import async_sessionmaker

from seerapi_models.core.api import ResourceSpec
from seerapi_models.core.assets import AssetPlatform, AssetURLGenerator

from . import filters  # noqa: F401 -- 导入模块以注册内置资源查询。
from .resources import resolve_resources
from .routes import create_metadata_router, create_resource_router
from .snapshot import (
    DEFAULT_META_SCHEMA,
    DEFAULT_SNAPSHOT_SLOTS,
    SessionFactory,
    SnapshotManager,
    compute_runtime_fingerprint,
    create_database_engine,
)


def _parse_bool_env(name: str, *, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _parse_float_env(name: str, *, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    return float(raw)


def _parse_slots_env(name: str) -> tuple[str, ...]:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return DEFAULT_SNAPSHOT_SLOTS
    slots = tuple(part.strip() for part in raw.split(',') if part.strip())
    return slots or DEFAULT_SNAPSHOT_SLOTS


def create_app(
    session_factory: SessionFactory,
    *,
    resources: Iterable[ResourceSpec] | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    pg_blue_green: bool = False,
    meta_schema: str = DEFAULT_META_SCHEMA,
    snapshot_slots: tuple[str, ...] = DEFAULT_SNAPSHOT_SLOTS,
    snapshot_cache_ttl: float | None = None,
) -> FastAPI:
    """自动生成已发布资源的路由；调用方负责传入引擎的生命周期。"""
    # 启动时验证并复制部署配置，避免调用方修改映射影响运行中的应用。
    assets = AssetURLGenerator(asset_base_urls=asset_base_urls or {})
    bindings = resolve_resources(resources)
    effective_ttl = (
        snapshot_cache_ttl
        if snapshot_cache_ttl is not None
        else (5.0 if pg_blue_green else 0.0)
    )
    snapshot_manager = SnapshotManager(
        session_factory,
        blue_green=pg_blue_green,
        meta_schema=meta_schema,
        allowed_slots=snapshot_slots,
        cache_ttl=effective_ttl,
    )
    runtime_fingerprint = compute_runtime_fingerprint(assets.asset_base_urls)

    app = FastAPI(
        title='SeerAPI',
        version='2',
        openapi_url='/docs/v2/openapi.json',
        docs_url=None,
        redoc_url=None,
    )
    app.state.snapshot_manager = snapshot_manager
    app.include_router(
        create_metadata_router(
            snapshot_manager,
            runtime_fingerprint=runtime_fingerprint,
        ),
        prefix='/v2',
    )
    for binding in bindings:
        app.include_router(
            create_resource_router(
                binding,
                snapshot_manager,
                runtime_fingerprint=runtime_fingerprint,
                asset_base_urls=assets.asset_base_urls,
            ),
            prefix='/v2',
        )

    add_scalar_reference(app, route='/docs/v2')
    return app


def create_default_app() -> FastAPI:
    """供 Uvicorn --factory 使用，从环境变量读取异步数据库 URL。"""
    database_url = os.environ.get('SEERAPI_DATABASE_URL')
    if not database_url:
        raise RuntimeError('请设置 SEERAPI_DATABASE_URL，指向已有的异步数据库')
    engine = create_database_engine(database_url)
    asset_base_urls: dict[AssetPlatform, str] = {}
    for platform in ('unity', 'flash', 'html5'):
        base_url = os.environ.get(f'SEERAPI_{platform.upper()}_ASSET_BASE_URL')
        if base_url and base_url.strip():
            asset_base_urls[platform] = base_url.strip()

    pg_blue_green = _parse_bool_env('SEERAPI_PG_BLUE_GREEN', default=False)
    meta_schema = os.environ.get('SEERAPI_META_SCHEMA', DEFAULT_META_SCHEMA)
    snapshot_slots = _parse_slots_env('SEERAPI_SNAPSHOT_SLOTS')
    snapshot_cache_ttl = _parse_float_env('SEERAPI_SNAPSHOT_CACHE_TTL', default=5.0)

    app = create_app(
        async_sessionmaker(engine, expire_on_commit=False),
        asset_base_urls=asset_base_urls,
        pg_blue_green=pg_blue_green,
        meta_schema=meta_schema,
        snapshot_slots=snapshot_slots,
        snapshot_cache_ttl=snapshot_cache_ttl,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            await engine.dispose()

    app.router.lifespan_context = lifespan
    return app
