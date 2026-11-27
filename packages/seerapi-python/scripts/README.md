# 自动生成 Python SDK

`scripts/generate_sdk.py` 从 OpenAPI 3.1 契约自动生成 `seerapi/_generated/` 下的全部文件：

- `seerapi/_generated/__init__.py`：生成模块公开聚合。
- `seerapi/_generated/_models.py`：未能映射到 `seerapi_models` 的保底 DTO / 枚举（当前 V2 全部复用 `seerapi_models`）。
- `seerapi/_generated/_bound_models.py`：带二进制资源的绑定子类（`BoundModel` + `AssetsView`），提供连贯的 `pet.assets.head.fetch()` 访问能力。
- `seerapi/_generated/_resources.py`：全部异步资源子客户端（`get`、`list`、`iter`、`get_many` 与自定义端点）。
- `seerapi/_generated/_client_base.py`：`SeerAPIBase`，懒挂载所有资源属性及 `resolve(ResourceRef)` 精确重载。
- `seerapi/_generated/_registry.py`：静态资源、筛选参数与二进制资源元数据表（供 `client.resolve()` 与 CLI 离线使用）。

## 运行方式

`seerapi/_generated/` 不纳入 Git 管理（见根 `.gitignore`），本地开发/测试以及 CI/发布打包前需先生成。

在仓库根目录执行（默认直接从 `seerapi-backend` 在内存中导出 OpenAPI，不依赖数据库，也不在仓库落盘契约文件）：

```sh
uv run python packages/seerapi-python/scripts/generate_sdk.py
```

也可以指定任意本地 OpenAPI JSON 文件或远端 URL：

```sh
uv run python packages/seerapi-python/scripts/generate_sdk.py --input path/to/openapi.json
uv run python packages/seerapi-python/scripts/generate_sdk.py --input https://api.seerapi.com/openapi.json
```

仅检查本地生成物是否与当前契约同步（无输出且退出码为 `0` 表示已是最新；缺失或存在漂移时打印文件路径并以退出码 `1` 退出，不改写任何文件）：

```sh
uv run python packages/seerapi-python/scripts/generate_sdk.py --check
```

## 规则说明

- `seerapi/_generated/` 由 `.gitignore` 忽略，不提交到 Git；CI 与发布流水线会在测试和 `uv build` 前自动执行生成脚本。
- 请勿手改 `seerapi/_generated/` 下的任何文件；修改模型、后端筛选或生成器逻辑后重新运行生成脚本即可。
- 生成器优先将 OpenAPI `$ref` 映射到 `seerapi_models.__all__`（包括 Pydantic 消歧后的模块全名如 `seerapi_models__effect__buff__Buff`）；仅对未知 schema 生成保底 Pydantic 模型。
- 所有含 `x-asset-path` 的模型（及内嵌引用它们的父模型，如 `Pet.gender`、`Sign.subitems`）会自动生成绑定子类，并在模块尾部统一执行 `model_rebuild`。
