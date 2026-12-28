<p align="center">
  <img src="docs/assets/logo.svg" alt="SeerAPI Logo" width="128" height="128" />
</p>

# SeerAPI Monorepo

[![SeerAPI v2](https://img.shields.io/badge/SeerAPI-v2-FF5722?labelColor=3F51B5&logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSIjZmZmIj48cGF0aCBkPSJNMTAuNSAyTDEzIDkuNUwyMC41IDEyTDEzIDE0LjVMMTAuNSAyMkw4IDE0LjVMMC41IDEyTDggOS41WiIvPjxwYXRoIGQ9Ik0xOSAxLjVMMjAgNEwyMi41IDVMMjAgNkwxOSA4LjVMMTggNkwxNS41IDVMMTggNFoiLz48L3N2Zz4%3D)](https://github.com/SeerAPI/seerapi)
[![CI](https://img.shields.io/github/actions/workflow/status/SeerAPI/seerapi/ci.yml?branch=v2&logo=githubactions&logoColor=white&label=CI)](https://github.com/SeerAPI/seerapi/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Docs](https://img.shields.io/badge/Docs-docs.seerapi.com-3F51B5)](https://docs.seerapi.com)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/v1.0/LICENSE)

SeerAPI 项目 monorepo — 赛尔号游戏数据开放 API 平台。

> 👋Hi Agent！
> 我们还为 Agent 提供了 SeerAPI CLI 工具和对应 Skill：
> - 查看 [SeerAPI CLI Skill](skills/seerapi-cli/SKILL.md)
> - 安装Skill：`npx skills add -g SeerAPI/seerapi --skill seerapi-cli`


## 包结构

| 路径 | 发行名 | 说明 | 技术栈 |
|---|---|---|---|
| [`packages/seerapi-assets`](packages/seerapi-assets/README.md) | `seerapi-assets` | 二进制资源路径共享契约（零运行时依赖） | Python, uv |
| [`packages/seerapi-models`](packages/seerapi-models/README.md) | `seerapi-models` | 数据模型 / ORM 定义 | Python, uv |
| [`packages/seer-config-parser`](packages/seer-config-parser/README.md) | `seer-config-parser` | Unity `.bytes` 二进制配置解析器 | Python, uv |
| [`packages/solaris`](packages/solaris/README.md) | `seerapi-solaris` | 客户端数据整理与 SQLite 快照工具 CLI | Python, uv |
| [`sdks/python`](sdks/python/README.md) | `seerapi2` | Python 异步 API 客户端与 CLI | Python, uv |
| [`sdks/ts`](sdks/ts/README.md) | `@seerapi/client-v2` | TypeScript SDK（OpenAPI + Drizzle ORM） | TypeScript, pnpm |
| [`services/seerapi-backend`](services/seerapi-backend/README.md) | `seerapi-backend` | V2 只读游戏数据 API 服务（含 PG 蓝绿发布与更新器） | Python, FastAPI |
| [`services/assets-backend`](services/assets-backend/README.md) | `seerapi-assets-backend` | 独立二进制资源静态图片服务 | Python, FastAPI |

## 开发环境部署

本仓库使用 [uv workspace](https://docs.astral.sh/uv/concepts/workspaces/) 统一管理所有 Python 包与后端服务，使用 [pnpm workspace](https://pnpm.io/workspaces) 管理 TypeScript SDK，推荐始终在 monorepo 根目录执行开发、测试与检查命令。

### 环境要求

- Python >= 3.11
- [uv](https://docs.astral.sh/uv/)（推荐使用最新版）
- [Node.js](https://nodejs.org/) 与 [pnpm](https://pnpm.io/)（仅 TypeScript SDK 需要）
- 可选：[mise](https://mise.jdx.dev/)（根目录 `mise.toml` 统一声明了 `node`、`pnpm`、`uv` 版本）

### 方式一：本地部署

1. **克隆仓库**

   ```bash
   git clone https://github.com/SeerAPI/seerapi.git
   cd seerapi
   ```

2. **安装工具链**

   如果已安装 `mise`，可一键安装所需工具：

   ```bash
   mise install
   ```

   或手动安装 `uv`（TypeScript 包另需安装 Node.js 与 `pnpm`）：

   ```bash
   # macOS / Linux
   curl -LsSf https://astral.sh/uv/install.sh | sh

   # Windows (PowerShell)
   powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```

3. **同步依赖**

   ```bash
   # 同步全部 Python workspace 依赖
   uv sync

   # 安装 TypeScript 依赖（仅开发 TS SDK 时需要）
   pnpm install
   ```

### 方式二：Dev Container（推荐）

仓库根目录提供了 `.devcontainer` 配置，支持在 VS Code 中一键启动完整开发环境：

1. 使用 VS Code 打开 monorepo 根目录
2. 安装 **Dev Containers** 扩展
3. 按 `Ctrl+Shift+P` 打开命令面板
4. 选择 **Dev Containers: Reopen in Container**

容器会通过 `mise` 按 `mise.toml` 自动安装 `uv`、Node.js、`pnpm`，并配置 GitHub CLI 以及 Ruff / basedpyright / mise 等 VS Code 扩展，创建后自动执行 `uv python install`、`uv sync` 与 `pnpm install`。

### 常用开发命令

#### 运行测试

```bash
# 运行全部 Python 测试
uv run pytest --import-mode=importlib \
  packages/seerapi-assets/tests \
  packages/seerapi-models/tests \
  packages/seer-config-parser/tests \
  packages/solaris/tests \
  sdks/python/tests \
  services/assets-backend/tests \
  services/seerapi-backend/tests

# 运行单个包或服务的测试（按需替换路径）
uv run pytest --import-mode=importlib packages/solaris/tests
uv run pytest packages/seerapi-models/tests
uv run pytest sdks/python/tests
uv run pytest services/seerapi-backend/tests
uv run pytest services/assets-backend/tests
```

#### 代码检查与格式化

项目统一使用 Ruff 进行代码检查与格式化（根 `pyproject.toml` 配置）：

```bash
# 检查全部代码
uv run ruff check .

# 自动修复可修复的问题
uv run ruff check --fix .

# 格式化代码
uv run ruff format .
```

#### 生成与构建 SDK

```bash
# 从当前 OpenAPI 契约重新生成 Python SDK
uv run python sdks/python/scripts/generate_sdk.py

# 导出 V2 OpenAPI、生成 schema-only.db 并构建 TypeScript SDK
pnpm run build:ts
```

#### 运行仓库内 CLI 与文档站

```bash
# 运行内置 CLI
uv run solaris --help
uv run seer-config-parser --help
uv run seerapi2 --help

# 本地预览文档站
uv run zensical serve
```

> 后端服务的本地启动参数与 Docker Compose 生产部署配置请参见 [services/seerapi-backend/README.md](services/seerapi-backend/README.md) 与 [services/assets-backend/README.md](services/assets-backend/README.md)。

## 使用已发布的包

```bash
# Python
pip install seerapi2
pip install seerapi-models
pip install seerapi-assets
pip install seerapi-solaris
pip install seer-config-parser

# TypeScript
pnpm add @seerapi/client-v2
```

## 相关链接

- [在线文档](https://docs.seerapi.com)
- [API 参考](https://api.seerapi.com/docs/v1/api_reference.html)
- [GitHub 仓库](https://github.com/SeerAPI/seerapi)

## 许可证

[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)（源码可用，非 OSI 开源）
