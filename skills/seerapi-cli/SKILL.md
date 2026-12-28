---
name: seerapi-cli
description: 通过 seerapi2 CLI 查询赛尔号游戏数据（精灵、技能、装备、二进制图片等）。在用户询问 SeerAPI 数据、需要查 pet/skill/item、或提到 seerapi / seerapi2 命令时使用。教 agent 先 resources 再 describe/get/list，并控制 --fields 与 --limit。
---

# SeerAPI CLI (V2)

使用已安装的 `seerapi2` 命令查询赛尔号 V2 游戏数据与二进制资源。stdout 为 JSON，stderr 为错误 JSON。

**前置条件**：`pip install seerapi2`（或 `uv tool install seerapi2`），且 `seerapi2 --version` 可用。

通过 [skills](https://github.com/vercel-labs/skills) 安装本 skill（推荐全局安装）：

```bash
npx skills add -g SeerAPI/seerapi --skill seerapi-cli
```

若仅在当前项目中使用，去掉 `-g` 即可。

## 适用场景

| 场景 | 做法 |
| --- | --- |
| 查元数据、资源、业务筛选、下图片 | `seerapi2` CLI |
| 写 Python 集成 | `from seerapi2 import SeerAPI` |

## 标准工作流

1. `seerapi2 resources` — 离线列出全部资源名、中文说明、业务分组 `group`、详细描述 `description`、支持的筛选字段 `filters` 与二进制资源 `assets`
2. `seerapi2 describe <resource> --fields ...` — 离线查看资源分组与说明、模型 JSON Schema、全部筛选参数定义与二进制资源字段
3. 按情况查询：
   - 快照元数据 → `seerapi2 metadata [--fields]`
   - 已知 ID → `seerapi2 get <resource> <id> [--fields] [--with-asset-urls]`
   - 批量 ID → `seerapi2 list <resource> --ids 1,2,3 [--fields]`
   - 业务条件筛选 → `seerapi2 list <resource> -f name="布布" -f type_id=1 --order desc --limit 20 [--fields]`
   - 获取二进制资源 URL / 下载 → `seerapi2 asset url <path>` / `seerapi2 asset download <path> -o <file>`

## 硬性规则

1. **禁止猜测** resource 名和筛选参数名；先查 `resources` / `describe`，出错时读 stderr 的 `did_you_mean` 或 `available_filters`
2. `describe` 完全离线，输出资源 `group` / `description` + 模型 `schema` + 列表 `filters` + 二进制 `assets`
3. `list` 默认单页 `limit=20`（最大 100），输出分页对象 `{"total","offset","limit","items"}`；启用 `--all` 聚合翻页时输出 JSON 数组，尽量避免无上限 `--all`，需配合 `--max-items`
4. 大对象优先加 `--fields`；仅人类阅读时加 `--pretty`
5. 含空格或中文的筛选值加引号：`seerapi2 list skill -f name="虚妄幻境"`

## 命令速查

| 命令 | 用途 |
| --- | --- |
| `metadata [--fields]` | 获取 `/v2/metadata` 快照元数据 |
| `resources` | 离线列出全部资源、`filters` 与 `assets` |
| `describe <r> [--fields]` | 离线查看 JSON Schema、筛选参数与二进制资源字段 |
| `get <r> <id> [--fields] [--with-asset-urls]` | 按 ID 获取单条资源 |
| `list <r> [--ids] [--order asc\|desc] [--offset] [--limit] [-f k=v] [--all] [--max-items] [--fields] [--with-asset-urls]` | 带业务筛选与排序查询列表 |
| `asset url <path> [--platform unity\|flash\|html5]` | 解析二进制资源完整 URL |
| `asset download <path> -o <file> [--platform ...]` | 下载二进制资源到本地 |

全局选项：`--base-url`、`--unity-asset-url`、`--flash-asset-url`、`--html5-asset-url`、`--no-cache`、`--pretty`；对应环境变量 `SEERAPI_BASE_URL`、`SEERAPI_UNITY_ASSET_BASE_URL`、`SEERAPI_FLASH_ASSET_BASE_URL`、`SEERAPI_HTML5_ASSET_BASE_URL`。

## 错误处理

| exit code | 含义 | 动作 |
| --- | --- | --- |
| 0 | 成功 | 解析 stdout JSON |
| 1 | HTTP / 网络错误 | 读 stderr 的 `error` / `status` / `url` / `detail` |
| 2 | 资源名或筛选参数无效 | 读 `did_you_mean` / `available_filters`，修正后重试 |

## 示例

更多端到端示例见 [examples.md](examples.md)。
