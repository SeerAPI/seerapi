"""SeerAPI 应用工厂。"""

from collections import defaultdict
from collections.abc import AsyncIterator, Iterable, Mapping, Sequence
from contextlib import asynccontextmanager
import os
from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from scalar_fastapi import add_scalar_reference
from sqlalchemy.ext.asyncio import async_sessionmaker

from seerapi_models.core.api import ResourceGroup, ResourceSpec
from seerapi_models.core.assets import AssetPlatform, AssetURLGenerator

from . import filters  # noqa: F401 -- 导入模块以注册内置资源查询。
from .resources import ResourceBinding, resolve_resources
from .routes import create_metadata_router, create_resource_router
from .snapshot import (
    DEFAULT_META_SCHEMA,
    DEFAULT_SNAPSHOT_SLOTS,
    SessionFactory,
    SnapshotManager,
    compute_runtime_fingerprint,
    create_database_engine,
)

API_SUMMARY = '赛尔号游戏数据开放 API（V2）'
API_DESCRIPTION = """\
**所有你需要的赛尔号数据，尽在此处。**

SeerAPI 是面向赛尔号游戏数据的开放 API 平台，将客户端数据整理为标准化、强类型的只读接口、多语言 SDK、离线自发现 CLI 与独立素材服务，便于构建图鉴、查表工具、数值分析或 AI 应用。

[文档站](https://docs.seerapi.com) · [GitHub 仓库](https://github.com/SeerAPI/seerapi) · [v2 新特性](https://docs.seerapi.com/v2%E6%96%B0%E7%89%B9%E6%80%A7/) · [迁移指南](https://docs.seerapi.com/%E8%BF%81%E7%A7%BB%E6%8C%87%E5%8D%97/)

> **给 AI Agent 的快速入口**：可安装配套的离线自发现 CLI 与 Agent Skill：
>
> ```bash
> pip install seerapi2  # 或 uv tool install seerapi2
> npx skills add -g SeerAPI/seerapi --skill seerapi-cli
> ```
>
> 详细用法见 [SeerAPI CLI Skill](https://github.com/SeerAPI/seerapi/blob/v2/skills/seerapi-cli/SKILL.md)。

## 数据与素材覆盖

SeerAPI V2 提供 **58 个已发布端点**（覆盖 11 个业务分组，含快照元数据 `/v2/metadata`）与 **29 类二进制素材路径**：

| 覆盖领域 | 核心数据内容 |
| :--- | :--- |
| **精灵与战斗** | 精灵、性格、进化链、皮肤、神谕觉醒、特性、图鉴与档案故事、技能、属性与克制组合、异常状态、Buff、场地效果、战斗印记、EID 通用效果 |
| **养成与道具** | 刻印（能力 / 技能 / 全能 / 系列）、一代与二代宝石、魂印、物品、技能石、技能激活道具、能量珠、精灵因子与因子关卡、装备与套装 |
| **玩法与系统** | 巅峰圣战（赛季 / 限制池 / 专家池 / 大师 Cost 池 / 票选池）、群星牌（卡牌 / 圣域 Buff / 角色）、成就与称号、玩家装饰（头像 / 头像框 / 背景 / 表情）、活动、错误码、描述术语与快照元数据 |
| **二进制素材** | 29 类 Unity PNG 路由（精灵立绘与头像、属性、物品、家具、装备、刻印、宝石、魂印、异常与印记、成就、称号、玩家装饰、群星牌）及 Flash SWF 相对路径 |

## 通用接口约定

### 分页与排序

- 所有列表接口统一返回 `Page[T]` 分页切片（`{total, offset, limit, items}`）。
- 通用查询参数包括 `ids`（批量按 ID 筛选，重复传参如 `ids=1&ids=2`，不支持逗号分隔）、`order`（按 ID 排序，`asc` / `desc`）、`offset` 与 `limit`（1–100）。
- 按需下发 RFC 8288 `Link` 响应头，提供 `first` / `prev` / `next` / `last` 相对导航链接（空结果或首页即全部时省略）。

### 业务筛选

- 多个筛选条件取交集；先筛选，再按 `id` 排序并分页。
- 未知参数、类型错误或非法范围（如下限大于上限）均返回 `422`。
- 名称与描述类文本筛选采用字面子串匹配，`%` 与 `_` 不作为通配符。
- `min_*` / `max_*` 区间均包含边界；时间点参数（如 `active_at`）必须携带时区（如 `2026-10-30T00:00:00Z`），生效区间为左闭右开 `[start, end)`。

### 缓存与条件请求

- `GET /v2/metadata` 提供整库 `snapshot_hash` 及各端点的 SHA-256 内容哈希与记录数。
- 存在哈希时，响应头下发弱 `ETag` 与 `Cache-Control: public, max-age=0, must-revalidate`；请求携带匹配的 `If-None-Match` 直接返回 `304 Not Modified`。

### 二进制素材路径

- 模型中的 `*_path` / `swf_*_path` 字段保存相对路径，与对应平台（Unity / Flash / HTML5）的静态资源服务或 CDN 基础 URL 拼接即可访问。

## SDK 与离线消费

- **Python SDK & CLI**：`pip install seerapi2`（Python ≥ 3.11，内置异步客户端、素材直取与离线 `seerapi2 resources` / `describe`）
- **TypeScript SDK**：`pnpm add @seerapi/client-v2`（提供强类型 OpenAPI 客户端与 Drizzle SQLite Schema）
- **SQLite 快照**：需要复杂联表或离线全量分析时，可结合 `seerapi-models`（Python）或 `@seerapi/client-v2/db`（TypeScript）直接查询底层 SQLite 快照。
"""
API_LICENSE_INFO: dict[str, str] = {
    'name': 'MITNC-1.0',
    'url': 'https://github.com/the-shop/mitnc/blob/v1.0/LICENSE',
}
API_EXTERNAL_DOCS: dict[str, str] = {
    'description': 'SeerAPI 项目文档与源码仓库',
    'url': 'https://github.com/SeerAPI/seerapi',
}

_METADATA_TAG_METADATA: dict[str, Any] = {
    'name': 'metadata',
    'x-displayName': 'API 元数据',
    'description': (
        '当前数据快照的构建元信息、数据源与补丁版本、整库内容哈希（`snapshot_hash`）'
        '以及各已发布端点的内容哈希与记录数。'
    ),
}
_UNGROUPED_TAG_GROUP_NAME = '其他'


def _build_openapi_tags_and_groups(
    bindings: Sequence[ResourceBinding],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """按业务分组生成顶层 OpenAPI tags（含 x-displayName）与 x-tagGroups。"""
    grouped: dict[ResourceGroup | None, list[ResourceBinding]] = defaultdict(list)
    for binding in bindings:
        grouped[binding.resource.group].append(binding)

    tag_groups: list[dict[str, Any]] = []
    openapi_tags: list[dict[str, Any]] = []

    def _resource_tag_entry(binding: ResourceBinding) -> dict[str, Any]:
        entry: dict[str, Any] = {'name': binding.name}
        if binding.resource.summary:
            entry['x-displayName'] = binding.resource.summary
        if binding.resource.description:
            entry['description'] = binding.resource.description
        return entry

    for group in ResourceGroup:
        group_bindings = grouped.get(group, ())
        tag_names: list[str] = []
        if group is ResourceGroup.SYSTEM:
            tag_names.append('metadata')
            openapi_tags.append(dict(_METADATA_TAG_METADATA))
        for binding in group_bindings:
            tag_names.append(binding.name)
            openapi_tags.append(_resource_tag_entry(binding))
        if tag_names:
            tag_groups.append({'name': group.value, 'tags': tag_names})

    ungrouped_bindings = grouped.get(None, ())
    if ungrouped_bindings:
        tag_groups.append(
            {
                'name': _UNGROUPED_TAG_GROUP_NAME,
                'tags': [binding.name for binding in ungrouped_bindings],
            }
        )
        for binding in ungrouped_bindings:
            openapi_tags.append(_resource_tag_entry(binding))

    return openapi_tags, tag_groups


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
    openapi_tags, tag_groups = _build_openapi_tags_and_groups(bindings)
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
        summary=API_SUMMARY,
        version='2',
        description=API_DESCRIPTION,
        license_info=API_LICENSE_INFO,
        openapi_tags=openapi_tags,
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

    def custom_openapi() -> dict[str, Any]:
        if app.openapi_schema is not None:
            return app.openapi_schema
        schema = get_openapi(
            title=app.title,
            version=app.version,
            openapi_version=app.openapi_version,
            summary=app.summary,
            description=app.description,
            routes=app.routes,
            tags=app.openapi_tags,
            license_info=app.license_info,
        )
        schema['externalDocs'] = dict(API_EXTERNAL_DOCS)
        schema['x-tagGroups'] = tag_groups
        app.openapi_schema = schema
        return schema

    app.openapi = custom_openapi  # type: ignore[method-assign]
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
