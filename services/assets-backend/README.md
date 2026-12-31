# SeerAPI Assets Backend

[![SeerAPI v2](https://img.shields.io/badge/SeerAPI-v2-FF5722?labelColor=3F51B5&logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSIjZmZmIj48cGF0aCBkPSJNMTAuNSAyTDEzIDkuNUwyMC41IDEyTDEzIDE0LjVMMTAuNSAyMkw4IDE0LjVMMC41IDEyTDggOS41WiIvPjxwYXRoIGQ9Ik0xOSAxLjVMMjAgNEwyMi41IDVMMjAgNkwxOSA4LjVMMTggNkwxNS41IDVMMTggNFoiLz48L3N2Zz4%3D)](https://github.com/SeerAPI/seerapi)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Framework-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Deploy-Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/v1.0/LICENSE)

独立的赛尔号静态图片服务。

基于 FastAPI 与共享路径契约包 `seerapi-assets` 构建，读取本地资源目录（纯净上游仓库或经补丁物化后的版本目录）中的 PNG 文件并对外提供统一的公开访问路径。不依赖数据库或主 API 服务，可单独部署。

所有公开路由、参数校验、源文件映射及素材补丁契约统一定义在 `packages/seerapi-assets`。

## 快速开始

### 本地运行

在 monorepo 根目录执行：

```bash
uv sync --package seerapi-assets-backend
SEERAPI_ASSET_ROOT=/path/to/seer-unity-assets \
  uv run --package seerapi-assets-backend uvicorn seerapi_assets_backend.app:create_default_app --factory --host 127.0.0.1 --port 8099 --reload
```

- `SEERAPI_ASSET_ROOT` 可指向纯净的 `seer-unity-assets` 目录，也可指向 `seerapi-assets materialize` 产出的 `served/current` 符号链接（默认为当前目录下的 `assets`）。
- 服务允许启动时资源目录尚未创建；每次请求都会按当前真实目录读取文件，上游更新或切换版本软链后无需重启。
- 交互文档：http://127.0.0.1:8099/docs/v2
- OpenAPI Schema：http://127.0.0.1:8099/docs/v2/openapi.json

### Docker Compose 部署（定时同步 + 补丁物化与原子切换）

Compose 包含两个协作容器，共享同一个宿主机数据目录（`ASSETS_HOST_DIR`）：

- **`assets-server`**（基于 `dockerfile` 的 `runner` 目标，精简镜像，不含 `git` 与 `Pillow`）：非 root 用户运行，以只读方式挂载共享目录并将 `SEERAPI_ASSET_ROOT` 指向 `/app/assets/served/current`，动态解析相对软链目标，监听 `8099` 端口。
- **`assets-updater`**（基于 `dockerfile` 的 `updater` 目标，包含 `git` 与 `seerapi-assets-backend[updater]`）：定时拉取上游资源仓库（`SeerAPI/seer-unity-assets`）与可选补丁仓库（`SeerAPI/patch-sources`），校验视觉指纹并物化版本快照目录，完成后原子切换 `served/current` 相对软链；内置健康检查，任一步失败时保留现有版本继续对外服务。

共享目录布局如下（均位于同一宿主机卷内，确保硬链接零拷贝生效）：

```text
${ASSETS_HOST_DIR}/
├── upstream/                        # 上游纯净资源镜像（SeerAPI/seer-unity-assets，永不手改）
├── patches/                         # 可选的补丁源镜像（SeerAPI/patch-sources，只读 PATCH_SUBDIR）
└── served/
    ├── releases/
    │   └── <upstream_sha>[-<patch_sha>]/  # 物化版本目录（未改动文件硬链接，补丁文件独立复制）
    ├── current -> releases/<rev>          # 相对符号链接，原子切换
    └── patch-report.json                  # 最近一次物化的补丁审计报告
```

在 `services/assets-backend` 目录执行：

```bash
cd services/assets-backend
cp .env.example .env
# 编辑 .env，至少填写 ASSETS_REPO_URL；如需启用素材补丁再填写 PATCH_REPO_URL
docker compose up --build -d
```

`.env` 配置项说明：

| 变量名 | 默认值 | 说明 |
| --- | --- | --- |
| `ASSETS_REPO_URL` | *(必填)* | 上游纯净资源 Git 仓库地址（如 `https://github.com/SeerAPI/seer-unity-assets.git`） |
| `ASSETS_GIT_REF` | `main` | 资源仓库跟踪的分支名 |
| `GH_TOKEN` | 空 | 私有仓库访问令牌（推荐只读 fine-grained PAT，仅对 `https://` URL 生效且不落盘） |
| `PATCH_REPO_URL` | 空 | 可选，补丁 Git 仓库地址（如 `https://github.com/SeerAPI/patch-sources.git`）；留空时仅同步上游资源并做原子版本切换，不应用补丁 |
| `PATCH_GIT_REF` | `main` | 补丁仓库跟踪分支 |
| `PATCH_SUBDIR` | `assets` | 补丁仓库内的二进制素材补丁子目录（读取其下的 `manifest.json` 与 `files/`，格式见 `packages/seerapi-assets/README.md`） |
| `PATCH_GH_TOKEN` | 空 | 补丁仓库专用只读令牌（留空时回退使用 `GH_TOKEN`） |
| `PATCH_STRICT` | `false` | 存在 `stale`/`expect_mismatch`/`upstream_corrupt` 等补丁告警时是否中止物化（默认 `false`，自动跳过失配补丁并保留其余生效补丁） |
| `KEEP_RELEASES` | `2` | 保留的物化历史版本目录数量 |
| `HOST_PORT` | `8099` | 宿主机映射端口 |
| `ASSETS_HOST_DIR` | `./assets` | 宿主机共享目录路径（包含 `upstream/`、`patches/`、`served/`） |
| `PULL_INTERVAL` | `600` | 自动同步间隔（秒） |
| `GIT_DEPTH` | `1` | 浅克隆深度；设为 `0` 表示拉取完整历史 |

> **原子切换与只读安全边界**：`assets-updater` 在 `served/releases/<rev>` 构建完成后通过相对软链原子切换 `served/current`，保证多文件更新与补丁切换的原子性（且不暴露 `.git` 目录）；`assets-server` 按 `SEERAPI_ASSET_ROOT` 当前解析到的真实版本目录提供静态文件服务，禁止通过符号链接或路径穿越读取该版本目录之外的任何文件。
>
> **从旧版原地同步升级**：如果宿主机 `ASSETS_HOST_DIR` 根目录是旧版直接克隆的 `.git` 仓库，启动时 `assets-updater` 会明确报错退出以防误覆盖，清空旧目录或更换新的 `ASSETS_HOST_DIR` 后重启即可。

## 可用路由

完整参数说明与源文件映射请查看 `/docs/v2` 或 `packages/seerapi-assets/seerapi_assets/routes.py`。

### 精灵与属性

| 资源 | 路径 | 说明 |
| --- | --- | --- |
| 精灵立绘 | `/pet/{id}/body.png` | `id` 为精灵或皮肤的 `resource_id` |
| 精灵头像 | `/pet/{id}/head.png` | `id` 为精灵或皮肤的 `resource_id` |
| 精灵性别图标 | `/pet/gender/{id}.png` | `id` 仅允许 `0`（无性别）、`1`（雄性）、`2`（雌性） |
| 精灵属性图标 | `/type/{id}/icon.png` | 属性图标编号 |

### 物品、装备与家具

| 资源 | 路径 | 说明 |
| --- | --- | --- |
| 物品图标 | `/item/{category_id}/{id}.png` | `category_id` 对应 `Item.category.id`，`id` 为物品 ID（技能石使用 `item_id`） |
| 家具/基地装扮预览图 | `/item/fitment/{id}/preview.png` | 家具物品 ID |
| 装备图像 | `/equip/{id}/preview.png` | 装备图像编号 |
| 装备缩略图 | `/equip/{id}/icon.png` | 装备图标编号 |
| 套装图标 | `/suit/{id}/icon.png` | 套装图标编号 |

> 物品图标 `category_id` 仅接受已注册分类：`0, 1, 2, 3, 4, 5, 6, 10, 11, 12, 13, 14, 15, 17, 18, 23, 24, 25, 26, 27`（其他分类返回 `422`）。

### 成就与称号

| 资源 | 路径 | 说明 |
| --- | --- | --- |
| 成就图标 | `/achievement/icon/{id}.png` | `id` 使用 `Achievement.proicon`（不是成就记录 ID） |
| 成就点数图标 | `/achievement/point/{id}.png` | 成就点数 |
| 称号图标 | `/title/{id}/icon.png` | 称号图标编号 |

### 刻印与魂印

| 资源 | 路径 | 说明 |
| --- | --- | --- |
| 刻印图标 | `/mintmark/{id}.png` | 刻印图标编号 |
| 刻印宝石图标 | `/mintmark/gem/{id}.png` | 宝石图标编号 |
| 魂印图标 | `/soulmark/{id}.png` | `id` 使用 `effectIcon.icon_id`（不是魂印记录 ID） |

### 战斗效果

| 资源 | 路径 | 说明 |
| --- | --- | --- |
| 异常状态图标 | `/effect/abnormal/{id}.png` | 异常状态编号 |
| 战斗印记图标 | `/effect/sign/{id}.png` | 支持纯数字或 `印记编号_图标子编号`（如 `107_9`） |
| 通用效果 / Boss 特性图标 | `/effect/{buff_type}/{id}.png` | `buff_type` 为 `buff`（通用效果）或 `bossbuff`（Boss 特性） |

### 玩家装饰

所有装饰路由的 `{id}` 均使用装饰资源的 `icon_id`（不是装饰记录 ID）。

| 资源 | 路径 |
| --- | --- |
| 玩家头像 | `/decoration/head/{id}.png` |
| 玩家头像框 | `/decoration/head_frame/{id}.png` |
| 信息页背景 | `/decoration/namecard_background/{id}.png` |
| 信息页背景缩略图 | `/decoration/namecard_background/thumbnail/{id}.png` |
| 名称栏背景 | `/decoration/nickname_background/{id}.png` |
| 玩家表情 | `/decoration/emoji/{id}.png` |

### 群星牌

| 资源 | 路径 | 说明 |
| --- | --- | --- |
| 卡牌图像 | `/autocard/card/{id}.png` | 卡牌编号（不含 `card_` 前缀） |
| 小小精灵图像 | `/autocard/minipet/{id}.png` | 小小精灵编号 |
| 角色卡图像 | `/autocard/role/card/{id}.png` | 使用角色 `pic_id`（不是角色记录 ID） |
| 角色头像 | `/autocard/role/head/{id}.png` | 使用角色 `pic_id` |
| 角色技能图标 | `/autocard/role/skill/{id}.png` | 使用角色 `skill_id` |

## HTTP 行为与缓存

- **方法与内容类型**：支持 `GET` 与 `HEAD`，返回附带 `X-Content-Type-Options: nosniff`。
- **缓存与条件请求**：返回 `ETag`、`Last-Modified` 以及 `Cache-Control: public, max-age=0, must-revalidate`，支持 `304 Not Modified`。
- **字节范围请求**：支持 HTTP `Range`，返回 `206 Partial Content` 或 `416 Range Not Satisfiable`。
- **错误响应**：路径参数不符合格式或枚举时返回 `422`；文件缺失或路由未匹配返回 `404`；服务端读取文件失败返回 `500`。
- **安全边界**：流式发送原始资源二进制，不暴露源目录结构与 `.git` 元数据，禁止通过路径穿越或符号链接读取当前版本目录以外的文件。

## 嵌入已有应用

```python
from seerapi_assets_backend import create_app

app = create_app('/path/to/seer-unity-assets')
```
