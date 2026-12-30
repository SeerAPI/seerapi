# sdks/python

`seerapi2`（发行名 `seerapi2`）：SeerAPI V2 的自动生成式异步 Python SDK，附 `seerapi2` CLI（紧凑 JSON 输出，面向脚本和 LLM）。

## 阶段：V2 beta 预发布中（正式版未发布）

- 已完成 V2 重写：由 OpenAPI 3.1 契约自动生成资源子客户端、客户端绑定模型（`.assets`）与静态注册表。
- 当前版本为 `200.0.0b3`（已打全量预发布标签 `v200.0.0b3`，实时版本见 [pyproject.toml](pyproject.toml)），`pyproject.toml` 对 `seerapi-models` 的约束为 `>=200.0.0b3,<201.0.0`；发布与版本变更由维护者人工决定，见根 [AGENTS.md](../../AGENTS.md)。

## 结构

- `_runtime/`：手写运行时（不随生成覆盖）
  - `config.py`：`DEFAULT_BASE_URL`、`DEFAULT_ASSET_BASE_URLS` 占位符配置
  - `transport.py`：`AsyncTransport`（`httpx2` + `hishel` 缓存、支持注入自定义 `http_client` / `transport`）
  - `params.py`：Query 编码（保留 `0`/`False`、重复键列表、带时区 `datetime`、`Enum`）
  - `pagination.py`：`iter_offset_pages` 自动翻页、`fetch_many_by_ids` 分片批量拉取
  - `validation.py`：`TypeAdapter` 缓存 + `validate_json` + 递归绑定 `AssetClient`
  - `bound.py`：`BoundModel` 与 `_BoundModelMeta`（继承 `_APIResourceMeta` 但跳过 `seerapi_models` 资源注册，避免污染 `get_api_resources()`）
  - `assets.py`：`AssetClient`、`AssetContent`、`AssetHandle`、`AssetHandleList`、`AssetsView`
  - `exceptions.py`：`SeerAPIError` → `APIConnectionError` / `APITimeoutError` / `APIStatusError`（`NotFoundError`、`ValidationError`、`ServerError`）
- `_generated/`：全自动生成，不纳入 Git 管理（由 `.gitignore` 忽略），绝不手改
  - `_models.py`：未能映射到 `seerapi_models` 的保底 DTO / 枚举
  - `_bound_models.py`：带二进制资源字段的模型子类（`XxxAssets` + `Xxx(BoundModel, M.Xxx)`）
  - `_resources.py`：全部资源子客户端（`get`、`list`、`iter`、`get_many` 及非 CRUD 端点）
  - `_client_base.py`：`SeerAPIBase`（懒挂载资源属性 + `resolve(ResourceRef)` 精确重载）
  - `_registry.py`：`RESOURCE_REGISTRY`（服务 `resolve()` 与 CLI）
- `_client.py`：`SeerAPI` 公开入口（组合生成基类、`self.assets`、`resolve()`、`get_resource()`）
- `cli/`：由 `_generated/_registry.py` 驱动的 Click 命令：`metadata`、`resources`、`describe`、`get`、`list`、`asset`
- `scripts/generate_sdk.py` + `scripts/codegen/`：OpenAPI → IR → 代码生成器；详见 `scripts/README.md`
- Agent Skills：`seerapi-cli` 位于仓库根 [skills/seerapi-cli/](../../skills/seerapi-cli/)（走 `vercel-labs/skills` 分发），CLI 行为变化时同步；后续若新增 Python SDK 调用 skill，放 `seerapi2/.agents/skills/<name>/` 并随包走 `library-skills.io` 分发

## 生成物规则

- `seerapi2/_generated/` 不纳入 Git 管理，绝不手改其中的任何文件。
- 新克隆仓库，或模型、后端查询筛选、生成器改动后，在运行测试、CLI 或构建打包前，先从仓库根目录执行：

  ```bash
  uv run python sdks/python/scripts/generate_sdk.py
  uv run python sdks/python/scripts/generate_sdk.py --check
  ```

- CI 与发布流水线会在测试及 `uv build` 前自动执行生成，打包产物（wheel / sdist）包含完整的 `seerapi2/_generated/`。
- 仓库暂不提交 `openapi.json`：省略 `--input` 时直接从 `seerapi-backend` 在内存中导出 OpenAPI（无需数据库）；也支持 `--input <file|url>`。
- `--check` 无输出且退出码 0 表示本地生成物与当前契约同步，缺失或有差异则退出码 1 且不改写文件。

## 本地约定

- 仅异步优先；同步能力只通过 `async_to_sync` 提供。
- 模型复用 `seerapi-models`，不复制字段；二进制资源访问通过绑定模型的 `.assets` 视图（如 `pet.assets.head.fetch()`）与 `client.assets` 批量能力统一提供。
- 测试不访问外部网络：通过 `httpx2.MockTransport` 与 `httpx2.ASGITransport` 离线验证。

## 命令

```bash
uv run pytest sdks/python/tests
uv run ruff check sdks/python sdks/python/scripts
uv run ruff format --check sdks/python sdks/python/scripts
```

完成标准：生成器 `--check` 无差异；客户端可导入且不污染 `get_api_resources()`；全部测试通过；`ruff` 通过；CLI `seerapi2 -h` 与 `skills/seerapi-cli/SKILL.md` 一致。
