# SeerAPI Backend

[![SeerAPI v2](https://img.shields.io/badge/SeerAPI-v2-FF5722?labelColor=3F51B5&logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSIjZmZmIj48cGF0aCBkPSJNMTAuNSAyTDEzIDkuNUwyMC41IDEyTDEzIDE0LjVMMTAuNSAyMkw4IDE0LjVMMC41IDEyTDggOS41WiIvPjxwYXRoIGQ9Ik0xOSAxLjVMMjAgNEwyMi41IDVMMjAgNkwxOSA4LjVMMTggNkwxNS41IDVMMTggNFoiLz48L3N2Zz4%3D)](https://github.com/SeerAPI/seerapi)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Framework-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Database](https://img.shields.io/badge/Database-SQLite%20%26%20PostgreSQL-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Deploy-Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/v1.0/LICENSE)

SeerAPI V2 只读游戏数据 API 服务。

基于 FastAPI 与 `seerapi-models` 构建，自动根据模型发布声明生成 `/v2/` 列表、详情接口与 OpenAPI 文档。服务直接读取由 Solaris 生成的只读数据库快照，不负责建表、迁移或托管图片文件。

## 快速开始

在 monorepo 根目录执行：

```bash
uv sync --package seerapi-backend --group dev
SEERAPI_DATABASE_URL='sqlite+aiosqlite:///path/to/seerapi.db' \
  uv run --package seerapi-backend uvicorn seerapi_backend.app:create_default_app --factory --reload
```

> Windows PowerShell 可先设置 `$env:SEERAPI_DATABASE_URL = 'sqlite+aiosqlite:///D:/data/seerapi.db'` 再执行启动命令。

启动后访问：

- 交互式 API 文档：http://127.0.0.1:8000/docs/v2
- OpenAPI Schema：http://127.0.0.1:8000/docs/v2/openapi.json

## 环境变量

| 变量名 | 必填 | 说明 |
| --- | --- | --- |
| `SEERAPI_DATABASE_URL` | 是 | 异步数据库连接串（内置 `aiosqlite`，PostgreSQL 可安装 `postgres` 可选依赖使用 `asyncpg` 或 `psycopg`） |
| `SEERAPI_UNITY_ASSET_BASE_URL` | 否 | Unity 资源基础 URL，用于将模型中的相对路径拼为完整 URL（未指定平台时默认使用） |
| `SEERAPI_FLASH_ASSET_BASE_URL` | 否 | Flash 资源基础 URL |
| `SEERAPI_HTML5_ASSET_BASE_URL` | 否 | HTML5 资源基础 URL |
| `SEERAPI_PG_BLUE_GREEN` | 否 | 是否启用 PostgreSQL 双槽位蓝绿模式（`true`/`1` 启用，默认 `false`） |
| `SEERAPI_META_SCHEMA` | 否 | 蓝绿控制表 `active_snapshot` 所在 schema（默认 `meta`） |
| `SEERAPI_SNAPSHOT_SLOTS` | 否 | 允许切换的槽位列表，逗号分隔（默认 `slot_a,slot_b`） |
| `SEERAPI_SNAPSHOT_CACHE_TTL` | 否 | 服务端内存缓存活跃槽位与端点哈希的秒数（默认 `5.0`） |

> 图片等二进制文件由独立服务（如 `services/assets-backend`）或 CDN 托管。当某条记录的资源路径非空时，必须配置对应平台的基础 URL。

## API 概览

### 端点结构

| 路径 | 说明 |
| --- | --- |
| `GET /v2/metadata` | 返回当前数据快照的元数据（含 `snapshot_hash` 与各端点的 `resources[name].{hash, count}`）；无元数据时返回 `404` |
| `GET /v2/{resource}` | 返回按 ID 排序（默认升序，支持 `order=desc` 倒序）的分页切片对象 `Page[T]`（`{total, offset, limit, items}`），并按需下发 RFC 8288 `Link` 头；存在端点哈希时下发弱 `ETag`，命中 `If-None-Match` 直接返回 `304` |
| `GET /v2/{resource}/{resource_id}` | 返回单个资源详情；存在端点哈希时下发弱 `ETag`，命中 `If-None-Match` 直接返回 `304`；不存在时返回 `404` |

### PostgreSQL 双槽位发布

生产环境使用 PostgreSQL 时，建议先由 Solaris 导出 SQLite 快照，再通过发布工具导入非活跃槽位、计算全部端点哈希并原子切换：

```bash
# 发布新快照到非活跃槽位（slot_a / slot_b）并切换
uv run --package seerapi-backend --extra postgres seerapi-publish-snapshot \
  publish --sqlite ./solaris.db --pg-url 'postgresql+asyncpg://user:pass@localhost:5432/seerapi'

# 查看当前活跃槽位与 snapshot_hash
uv run --package seerapi-backend --extra postgres seerapi-publish-snapshot \
  status --pg-url 'postgresql+asyncpg://user:pass@localhost:5432/seerapi'

# 秒级回滚至另一热备槽位
uv run --package seerapi-backend --extra postgres seerapi-publish-snapshot \
  rollback --pg-url 'postgresql+asyncpg://user:pass@localhost:5432/seerapi'
```

后端启动时开启 `SEERAPI_PG_BLUE_GREEN=true`，即可自动按 `meta.active_snapshot` 路由到当前活跃槽位，并在单次请求事务内锁定 `SET LOCAL search_path` 防止跨快照撕裂读。

### 独立 Sidecar 自动更新器（主动轮询 + 被动触发）

自动更新器位于独立子包 `seerapi_backend.updater`，额外 HTTP 客户端依赖通过可选依赖 `updater`（`httpx2`）隔离，主只读 API 服务无需安装。更新器以独立 Sidecar 进程运行，支持**主动定时轮询**与**被动 HTTP/Webhook 触发**（触发接口立即返回 `202 Accepted` 并在后台单飞合并执行，且通过 PG Advisory Lock 防多实例并发冲突）：

```bash
SEERAPI_DATABASE_URL='postgresql+asyncpg://user:pass@localhost:5432/seerapi' \
SEERAPI_SNAPSHOT_URL='https://example.com/snapshots/solaris.db' \
SEERAPI_SNAPSHOT_CHECKSUM_URL='https://example.com/snapshots/solaris.db.sha256' \
SEERAPI_UPDATER_TOKEN='replace-with-strong-token' \
SEERAPI_GITHUB_WEBHOOK_SECRET='replace-with-github-webhook-secret' \
  uv run --package seerapi-backend --extra postgres --extra updater seerapi-updater \
    --host 127.0.0.1 --port 8081
```

更新器控制端点（建议仅内网或经反向代理受控暴露）：

| 路径 | 鉴权 | 说明 |
| --- | --- | --- |
| `GET /healthz` | 无 | Sidecar 存活探针 |
| `GET /internal/snapshot/status` | Bearer Token（配置时） | 查看当前活跃槽位与 `meta.updater_state` 持久化状态 |
| `POST /internal/snapshot/trigger` | Bearer Token 或 GitHub `X-Hub-Signature-256` | 非阻塞触发一次更新（立即返回 `202`；Bearer 方式支持 `{"force": true}`；GitHub `ping` 返回 `200 pong`） |
| `POST /internal/snapshot/rollback` | Bearer Token | 持有 PG 咨询锁时原子切回另一热备槽位 |

更新器常用环境变量：

| 变量名 | 必填 | 说明 |
| --- | --- | --- |
| `SEERAPI_DATABASE_URL` | 是 | PostgreSQL 异步连接串（建议使用具备写权限的独立账号） |
| `SEERAPI_SNAPSHOT_URL` | 是 | 远程未压缩 SQLite 快照 URL（仅允许 HTTP/HTTPS，触发接口不可覆盖） |
| `SEERAPI_SNAPSHOT_CHECKSUM_URL` | 否 | 远端指纹 URL（支持纯 64 位 SHA-256、`sha256sum` 文本、`sha256:` 前缀或 JSON 对象），用于零下载预检与下载后校验 |
| `SEERAPI_SNAPSHOT_AUTH_TOKEN` | 否 | 下载远端快照/指纹时附加的 `Authorization: Bearer` 凭据 |
| `SEERAPI_UPDATE_INTERVAL` | 否 | 主动轮询间隔秒数（默认 `600`，`<= 0` 禁用主动轮询） |
| `SEERAPI_UPDATE_ON_STARTUP` | 否 | 启动时是否立即检查一次（默认 `true`） |
| `SEERAPI_UPDATER_TOKEN` | 否 | 管理端点与手动触发的 Bearer Token |
| `SEERAPI_GITHUB_WEBHOOK_SECRET` | 否 | GitHub Webhook `X-Hub-Signature-256` 验签密钥（与 `SEERAPI_UPDATER_TOKEN` 至少配一个才启用被动触发） |
| `SEERAPI_GITHUB_WEBHOOK_EVENTS` | 否 | 允许触发更新的 GitHub 事件白名单，逗号分隔（如 `release,workflow_run`；留空则接受除 `ping` 外的所有事件） |
| `SEERAPI_UPDATER_MAX_BYTES` | 否 | 单次下载大小上限字节数（默认 512 MiB） |
| `SEERAPI_UPDATER_TIMEOUT` | 否 | 远端 HTTP 请求超时秒数（默认 `120`） |

### Docker Compose 部署（主服务 + Sidecar 更新器）

目录内提供多阶段 [dockerfile](dockerfile)、[docker-compose.yml](docker-compose.yml) 与 [.env.example](.env.example)：

- `server` target（默认）：仅安装主只读 API 服务与 `postgres` 驱动（不含 `httpx2`），默认启动 `uvicorn` 监听 `8000`；
- `updater` target：安装 `postgres` + `updater` 可选依赖，内置 `SEERAPI_UPDATER_HOST=0.0.0.0` 与 `CMD ["seerapi-updater"]`，Compose 中无需手写冗长 `command`，且可在容器内直接执行 `seerapi-publish-snapshot status` 等运维命令。

```bash
cd services/seerapi-backend
cp .env.example .env
# 编辑 .env 填入 PG 连接串、SEERAPI_SNAPSHOT_URL 与鉴权密钥

# 连接已有 PostgreSQL 启动主服务与更新器
docker compose up -d --build

# 如需同时启动本地测试 PostgreSQL
docker compose --profile local-pg up -d --build
```

所有已发布资源及其完整业务查询参数请直接查看 `/docs/v2` 或 `/docs/v2/openapi.json`。

### 通用查询参数

所有列表接口统一支持以下参数：

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `ids` | `int[]` | `[]` | 按资源 ID 批量筛选，重复传参如 `ids=1&ids=2`（不支持逗号分隔） |
| `order` | `'asc' \| 'desc'` | `'asc'` | 按资源 ID 的排序方向（`asc` 升序，`desc` 倒序） |
| `offset` | `int` | `0` | 跳过的记录数（`>= 0`） |
| `limit` | `int` | `20` | 返回上限（`1–100`） |

### 分页响应与 RFC 8288 `Link` 头

所有列表接口统一返回 `Page[T]` 分页对象：

```json
{
  "total": 55,
  "offset": 20,
  "limit": 20,
  "items": [...]
}
```

同时响应头按 RFC 8288 下发相对 URI-Reference 导航链接（完整保留当前筛选参数、重复 `ids`、`order` 与 `limit`）：

```http
Link: </v2/pet?offset=0&limit=20>; rel="first", </v2/pet?offset=0&limit=20>; rel="prev", </v2/pet?offset=40&limit=20>; rel="next", </v2/pet?offset=40&limit=20>; rel="last"
```

- **按需下发规则**：空结果（`total == 0`）或首页即全部（`offset == 0` 且 `total <= limit`）时不返回 `Link` 头；首页仅包含 `next` / `last`，末页仅包含 `first` / `prev`；越界页（`offset >= total > 0`）返回 `first` / `prev` / `last` 并将 `prev` 钳制到有效末页。
- **缓存与跨域提示**：命中 `If-None-Match` 返回 `304 Not Modified` 时走快速路径不下发 `Link` 头；如浏览器前端需跨域读取 `Link` 头，请在反向代理/网关层配置 `Access-Control-Expose-Headers: Link`。

### 查询约定

- **组合与排序**：所有筛选条件取交集；先筛选，再按 `id` 依 `order` 方向（默认升序）排列并分页。
- **参数校验**：未知参数、类型错误或非法范围（如下限大于上限）均返回 `422`。
- **文本匹配**：名称、描述类筛选使用字面子串匹配，`%` 和 `_` 不作为通配符。
- **区间与时间**：`min_*` / `max_*` 区间均包含边界；`active_at` 必须携带时区（如 `2026-10-30T00:00:00Z`，使用 `+08:00` 时注意 URL 编码），区间为左闭右开 `[start, end)`。

示例请求：

```http
GET /v2/pet?ids=1&ids=2&type_id=3&offset=0&limit=20
GET /v2/skill?name=雷神&min_power=100&max_power=160
GET /v2/pet_skin?series_id=5&sub_type_id=5001
GET /v2/activity?is_show=true&active_at=2026-10-30T00:00:00Z
```

## 嵌入已有应用

也可以直接调用工厂函数创建 FastAPI 实例，由外部管理数据库引擎生命周期：

```python
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from seerapi_backend import create_app

engine = create_async_engine('sqlite+aiosqlite:///path/to/seerapi.db')
session_factory = async_sessionmaker(engine, expire_on_commit=False)

app = create_app(
    session_factory,
    asset_base_urls={
        'unity': 'https://unity.example.com/assets/',
    },
)
```

需要限定暴露的资源子集时，可额外传入 `resources=[...]`（`ResourceSpec` 集合）。

## 开发指南

### 发布新资源

服务端会自动发现 `seerapi_models` 中所有继承 `BaseAPIResource` 的具体模型，无需手动编写路由或绑定表：

```python
from seerapi_models import BaseAPIResource

class ErrorCode(BaseErrorCode, BaseAPIResource, summary='错误码'):
    pass
```

要求：

1. 模型及对应 ORM → API 转换模块已由 `seerapi_models` 入口加载。
2. 存在唯一的、直接返回该 API 模型的转换函数（不支持可空或联合返回类型）。
3. 来源 ORM 模型具有单个 `id` 主键。

### 添加或修改列表查询

所有内置资源的业务查询定义在 `seerapi_backend/filters.py`。为一个资源增加自定义查询参数时，继承 `ListQuery` 并用 `@resource_query` 注册同步筛选函数：

```python
from pydantic import Field
from sqlmodel.sql.expression import SelectOfScalar

from seerapi_backend import ListQuery, resource_query
from seerapi_models import ErrorCode, ErrorCodeORM


class ErrorCodeQuery(ListQuery):
    name: str | None = Field(default=None, min_length=1, description='错误码名称')


@resource_query(ErrorCode)
def filter_error_code(
    statement: SelectOfScalar[ErrorCodeORM], query: ErrorCodeQuery
) -> SelectOfScalar[ErrorCodeORM]:
    if query.name is not None:
        statement = statement.where(ErrorCodeORM.name == query.name)
    return statement
```

注意事项：

- **不要重复定义** `ids`、`order`、`offset`、`limit`（也不要用字段别名占用它们）；ID 筛选、排序、分页和 `to_api()` 转换均由通用路由统一处理。
- 筛选函数必须是**同步函数**，只负责追加条件并返回 `SelectOfScalar[ORM]`，不要在函数内执行 SQL；涉及一对多/多对多关联时优先使用 `EXISTS`，避免 JOIN 造成分页重复。
- 自定义查询模块必须在调用 `create_app()` 之前被导入；同一资源不可重复注册（修改已有资源请直接编辑 `seerapi_backend/filters.py`）。
