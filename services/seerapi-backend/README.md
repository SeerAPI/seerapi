# SeerAPI Backend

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

- 交互式 API 文档：http://127.0.0.1:8000/docs
- OpenAPI Schema：http://127.0.0.1:8000/openapi.json

## 环境变量

| 变量名 | 必填 | 说明 |
| --- | --- | --- |
| `SEERAPI_DATABASE_URL` | 是 | 异步数据库连接串（内置 `aiosqlite`，使用其他数据库需自行安装对应异步驱动） |
| `SEERAPI_UNITY_ASSET_BASE_URL` | 否 | Unity 资源基础 URL，用于将模型中的相对路径拼为完整 URL（未指定平台时默认使用） |
| `SEERAPI_FLASH_ASSET_BASE_URL` | 否 | Flash 资源基础 URL |
| `SEERAPI_HTML5_ASSET_BASE_URL` | 否 | HTML5 资源基础 URL |

> 图片等二进制文件由独立服务（如 `services/assets-backend`）或 CDN 托管。当某条记录的资源路径非空时，必须配置对应平台的基础 URL。

## API 概览

### 端点结构

| 路径 | 说明 |
| --- | --- |
| `GET /v2/metadata` | 返回当前数据快照的元数据（API 版本、生成器、生成时间、数据源版本等）；无元数据时返回 `404` |
| `GET /v2/{resource}` | 返回按 ID 升序排列的资源列表 |
| `GET /v2/{resource}/{resource_id}` | 返回单个资源详情；不存在时返回 `404` |

所有已发布资源及其完整业务查询参数请直接查看 `/docs` 或 `/openapi.json`。

### 通用查询参数

所有列表接口统一支持以下参数：

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `ids` | `int[]` | `[]` | 按资源 ID 批量筛选，重复传参如 `ids=1&ids=2`（不支持逗号分隔） |
| `offset` | `int` | `0` | 跳过的记录数（`>= 0`） |
| `limit` | `int` | `20` | 返回上限（`1–100`） |

### 查询约定

- **组合与排序**：所有筛选条件取交集；先筛选，再按 `id` 升序排列并分页。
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

- **不要重复定义** `ids`、`offset`、`limit`（也不要用字段别名占用它们）；ID 筛选、排序、分页和 `to_api()` 转换均由通用路由统一处理。
- 筛选函数必须是**同步函数**，只负责追加条件并返回 `SelectOfScalar[ORM]`，不要在函数内执行 SQL；涉及一对多/多对多关联时优先使用 `EXISTS`，避免 JOIN 造成分页重复。
- 自定义查询模块必须在调用 `create_app()` 之前被导入；同一资源不可重复注册（修改已有资源请直接编辑 `seerapi_backend/filters.py`）。

### 生成查询样板

新增模型后，可运行脚本为所有已发布资源生成 `XQuery` + `@resource_query` 样板代码（无需连接数据库）：

```bash
# 输出到终端
uv run --package seerapi-backend python services/seerapi-backend/scripts/generate_queries.py

# 写入文件（覆盖已有文件需加 --force）
uv run --package seerapi-backend python services/seerapi-backend/scripts/generate_queries.py --output query_templates.py
```

将需要的片段合入 `seerapi_backend/filters.py` 并补充业务条件即可。

## 测试与检查

在 monorepo 根目录执行：

```bash
uv run --package seerapi-backend --group dev pytest services/seerapi-backend/tests
uv run ruff check services/seerapi-backend
```
