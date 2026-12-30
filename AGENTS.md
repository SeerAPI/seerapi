# SeerAPI Monorepo

赛尔号游戏数据开放 API 平台。数据链路：客户端配置 → 解析 → SQLite 快照 → API 模型 → 多语言 SDK。

## 当前阶段：V2 beta 预发布中（正式版未发布）

`v2` 分支为 V2 主开发线，已进入 beta 预发布阶段；正式版 `200.0.0` 尚未发布（`main` 分支上仍为 v1，`1xx` 版本号、`/v1/` API）。

- **统一版本线**：`seerapi-assets`、`seerapi-models`、`seerapi-solaris`、`seerapi2`、`@seerapi/client-v2`、`seerapi-backend`、`seerapi-assets-backend` 及根 `pyproject.toml` 当前均为 `200.0.0b3`（TS SDK `package.json` 为 `200.0.0-beta3`），已打全量预发布标签 `v200.0.0b3`（此前另有单包标签 `seerapi-models/v200.0.0b2`、`solaris/200.0.0b2`）。
- **独立 CalVer 版本线**：`seer-config-parser` 当前为 `2026.12.25`，已打标签 `seer-config-parser/v2026.12.25`（此前为 `seer-config-parser/v2026.12.18`）；根 `v*` 标签不包含该包。
- **未发版提交与版本核对**：`v2` 分支在 `v200.0.0b3`（`seer-config-parser` 在 `v2026.12.25`）之后仍有未发版提交；具体版本以各包 `pyproject.toml` / `package.json` 为准，注 `release-ts.yml` 对全量标签 `v*` 做严格字符串匹配，`@seerapi/client-v2` 的 `200.0.0-beta3` 与 `v200.0.0b3` 存在格式差异且仓库暂无 `client-v2/*` 标签。
- **发布与文档流水线**：Python（`release-python.yml`）、TS（`release-ts.yml`）、Docker（`release-docker.yml`）与文档部署（`deploy-docs.yml`）工作流均已就绪。

因此：

- **发布与版本是人工决定**：不要自行改版本号、打标签或发布任何包。
- **以 V2 代码为准**：README、CI、生成物与代码冲突时相信代码；目标是修残留，而非恢复 v1 架构。
- 遇到矛盾先验证：跑该包 `AGENTS.md` 里的验证命令，再决定改代码还是改文档。

## 包与职责

| 包 | 发行名 | 职责 |
|---|---|---|
| [seerapi-assets](packages/seerapi-assets/AGENTS.md) | `seerapi-assets` | 二进制资源路径契约 |
| [seerapi-models](packages/seerapi-models/AGENTS.md) | `seerapi-models` | 数据形状的唯一来源：ORM + API 模型 + 转换 |
| [seer-config-parser](packages/seer-config-parser/AGENTS.md) | `seer-config-parser` | Unity `.bytes` → JSON 解析器 |
| [solaris](packages/solaris/AGENTS.md) | `seerapi-solaris` | 把客户端数据整理成 SQLite 快照 |
| [sdks/python](sdks/python/AGENTS.md) | `seerapi2` | Python 异步客户端 + CLI |
| [sdks/ts](sdks/ts/AGENTS.md) | `@seerapi/client-v2` | TypeScript SDK（OpenAPI + Drizzle） |
| [services/seerapi-backend](services/seerapi-backend/README.md) | `seerapi-backend` | V2 只读游戏数据 API 服务（FastAPI + OpenAPI + PG 蓝绿发布与 Sidecar 更新器） |
| [services/assets-backend](services/assets-backend/README.md) | `seerapi-assets-backend` | 独立二进制资源静态图片服务（FastAPI，基于 `seerapi-assets` 路由契约） |

`packages/` 与 `sdks/` 是对外发布的库与多语言 SDK；`services/` 是随仓库维护的可部署后端服务，均已纳入根 `pyproject.toml` 的 uv workspace 并共享根 `.venv`。

## 数据流

```
客户端 .bytes
  └─ seer-config-parser             字节 → JSON（TypedDict 类型）
       └─ solaris data              分析器写 ORM，单事务生成 SQLite 快照
            └─ seerapi-models       to_api()：ORM → API 模型 + 资源 URL
                 └─ services/seerapi-backend   只读 V2 API + OpenAPI（可选 PG 蓝绿快照与更新器）
                      └─ sdks/python（seerapi2）、sdks/ts（@seerapi/client-v2）（由契约生成）

seer-unity-assets 静态资源
  └─ seerapi-assets ──▶ services/assets-backend   按共享路径契约提供 PNG 访问服务
```

字段只在 `seerapi-models` 定义一次，资源路径契约只在 `seerapi-assets` 定义一次；解析器、分析器、服务端与 SDK 只做形状转换或消费。

## 环境与常用命令

Python 由根 `pyproject.toml` 的 uv workspace 管理；`mise.toml` 统一管理工作流与本地工具链（`node`、`pnpm`、`uv`）。

```bash
uv sync                                        # 安装 Python workspace 依赖
uv run pytest --import-mode=importlib packages/seerapi-assets/tests packages/seerapi-models/tests packages/solaris/tests sdks/python/tests packages/seer-config-parser/tests services/assets-backend/tests services/seerapi-backend/tests
uv run ruff check . && uv run ruff format .    # 根配置：单引号、88 列、py311
pnpm install                                   # TS 依赖
pnpm run build:ts                              # 导出 V2 OpenAPI 与 schema-only.db 并构建 TS SDK
uv run zensical serve                          # 文档站（已包含 v2 首页、新特性、迁移指南与 API 参考）
```

逐包的测试与生成命令见各包 `AGENTS.md`，服务端本地运行与部署方式见 `services/*/README.md`。

## 跨包规则

- **模型分层**：共享字段放 `XxxBase`，API 模型继承 `BaseAPIResource`，ORM 继承同一个 base 并 `table=True`；不复制字段。
- **模型设计与命名**：模型和字段面向 API 消费方按领域语义重构，不与源数据一对一或机械照搬原命名；API 可见字段须在 IDE 内自解释（不连续/SeerAPI 生成主键及推算字段须标明来源与规则）；单值用单数、集合用复数。完整规范见 [packages/seerapi-models/docs/model-design.md](packages/seerapi-models/docs/model-design.md)。
- **资源路径**：只在 `seerapi_assets.routes` 声明；模型通过 `AssetPathField(template=...)` 引用，`services/assets-backend` 直接消费 `ASSET_ROUTES` 生成 HTTP 路由。
- **解析器边界**：只产出 JSON + TypedDict，不导入 ORM、数据库或 API 模型；输出 JSON 文件名由源文件名推导，主文件名（不含扩展名）必须与输入完全一致，解析器不得自定义。
- **分析器边界**：只 `session.add*`；清空快照、事务、资源路径填充由 `run_all_analyzer` 统一负责。
- **服务端边界**：`services/seerapi-backend` 只读快照（不建表、不迁移、不托管图片），自动发现 `BaseAPIResource`，自定义列表筛选统一在 `seerapi_backend/filters.py` 注册同步筛选函数且不重复定义 `ids`/`order`/`offset`/`limit`；`services/assets-backend` 仅基于 `seerapi-assets` 读取本地资源文件，不依赖数据库或主 API 服务。
- **SDK 是生成物**：改模型后重新生成，不手改生成文件。
- **Agent Skills 分层**：面向全局工具的 CLI Skill（如 `seerapi-cli`）放仓库根 `skills/<name>/`，走 `vercel-labs/skills`（`npx skills`）分发；面向项目依赖的 SDK 调用 Skill 放对应发布包内 `<pkg>/.agents/skills/<name>/`，随包发布并走 `library-skills.io` 分发以与包版本保持同步。
- **风格**：根 ruff 配置即规范；Python ≥ 3.11；代码与注释用中文。

## 文档指针

- 版本与发布规则：[docs/版本控制.md](docs/版本控制.md)
- Python 客户端生成规则：`sdks/python/scripts/README.md`
- 给终端用户 / LLM 的 CLI 说明：[skills/seerapi-cli/SKILL.md](skills/seerapi-cli/SKILL.md)
- 包与服务说明：上表各包的 `AGENTS.md` 及各服务的 `README.md`
