# SeerAPI Assets Backend

[![SeerAPI v2](https://img.shields.io/badge/SeerAPI-v2-FF5722?labelColor=3F51B5&logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSIjZmZmIj48cGF0aCBkPSJNMTAuNSAyTDEzIDkuNUwyMC41IDEyTDEzIDE0LjVMMTAuNSAyMkw4IDE0LjVMMC41IDEyTDggOS41WiIvPjxwYXRoIGQ9Ik0xOSAxLjVMMjAgNEwyMi41IDVMMjAgNkwxOSA4LjVMMTggNkwxNS41IDVMMTggNFoiLz48L3N2Zz4%3D)](https://github.com/SeerAPI/seerapi)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Framework-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Deploy-Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/v1.0/LICENSE)

独立的赛尔号静态图片服务。

基于 FastAPI 与共享路径契约包 `seerapi-assets` 构建，直接读取本地资源仓库中的 PNG 文件并对外提供统一的公开访问路径。不依赖数据库或主 API 服务，可单独部署。

所有公开路由、参数校验与源文件映射统一定义在 `packages/seerapi-assets/seerapi_assets/routes.py`。

## 快速开始

### 本地运行

在 monorepo 根目录执行：

```bash
uv sync --package seerapi-assets-backend
SEERAPI_ASSET_ROOT=/path/to/seer-unity-assets \
  uv run --package seerapi-assets-backend uvicorn seerapi_assets_backend.app:create_default_app --factory --host 127.0.0.1 --port 8099 --reload
```

- `SEERAPI_ASSET_ROOT` 指向 `seer-unity-assets` 仓库根目录，默认为当前目录下的 `assets`。
- 服务允许启动时资源目录尚未创建；每次请求直接读取当前文件，资源更新后无需重启。
- 交互文档：http://127.0.0.1:8099/docs/v2
- OpenAPI Schema：http://127.0.0.1:8099/docs/v2/openapi.json

### Docker Compose 部署

Compose 配置包含两个容器：

- **`assets-server`**：非 root 用户运行，以只读方式挂载资源目录，监听 `8099` 端口。
- **`assets-updater`**：定时从 Git 仓库拉取最新资源并写入共享目录，内置健康检查（同步失败时保留旧资源继续服务）。

在 `services/assets-backend` 目录执行：

```bash
cd services/assets-backend
cp .env.example .env
# 编辑 .env，至少填写 ASSETS_REPO_URL
docker compose up --build -d
```

`.env` 配置项说明：

| 变量名 | 默认值 | 说明 |
| --- | --- | --- |
| `ASSETS_REPO_URL` | *(必填)* | 资源 Git 仓库地址（如 `https://github.com/SeerAPI/seer-unity-assets.git`） |
| `ASSETS_GIT_REF` | `main` | 跟踪的分支名 |
| `GH_TOKEN` | 空 | 私有仓库访问令牌（推荐只读 fine-grained PAT，仅对 `https://` URL 生效且不落盘） |
| `HOST_PORT` | `8099` | 宿主机映射端口 |
| `ASSETS_HOST_DIR` | `./assets` | 宿主机资源目录路径，首次运行由 `assets-updater` 自动克隆 |
| `PULL_INTERVAL` | `600` | 自动同步间隔（秒） |
| `GIT_DEPTH` | `1` | 浅克隆深度；设为 `0` 表示拉取完整历史 |

> **说明**：`assets-updater` 通过 `git reset --hard` 原地更新共享目录，不保证多文件跨版本更新的原子性。如需严格的快照一致性，请改用版本目录切换方案。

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
- **安全边界**：流式发送原始资源二进制，不暴露源目录结构，禁止通过路径穿越或符号链接读取 `SEERAPI_ASSET_ROOT` 以外的文件。

## 嵌入已有应用

```python
from seerapi_assets_backend import create_app

app = create_app('/path/to/seer-unity-assets')
```
