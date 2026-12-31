# seerapi-assets

[![SeerAPI v2](https://img.shields.io/badge/SeerAPI-v2-FF5722?labelColor=3F51B5&logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSIjZmZmIj48cGF0aCBkPSJNMTAuNSAyTDEzIDkuNUwyMC41IDEyTDEzIDE0LjVMMTAuNSAyMkw4IDE0LjVMMC41IDEyTDggOS41WiIvPjxwYXRoIGQ9Ik0xOSAxLjVMMjAgNEwyMi41IDVMMjAgNkwxOSA4LjVMMTggNkwxNS41IDVMMTggNFoiLz48L3N2Zz4%3D)](https://github.com/SeerAPI/seerapi)
[![PyPI](https://img.shields.io/pypi/v/seerapi-assets?logo=pypi&logoColor=white)](https://pypi.org/project/seerapi-assets/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Free-Threaded](https://img.shields.io/badge/Free--Threaded-Beta-4B8BBE?logo=python&logoColor=white)](https://py-free-threading.github.io/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/v1.0/LICENSE)

SeerAPI 二进制资源路径的共享契约与声明式素材补丁工具（模块名 `seerapi_assets`）。数据模型通过它声明资源相对路径模板，图片服务通过它定位底层源文件，同步更新器通过它将上游资源镜像与人工补丁物化为可服务的版本目录。

核心包零运行时依赖，不依赖 ORM、Web 框架或网络；视觉指纹计算与补丁物化功能通过可选依赖 `[patch]` 提供。

## 安装

需要 Python >= 3.11。

```bash
# 仅使用路径契约与路由解析（零依赖）
pip install seerapi-assets

# 需要使用视觉指纹校验、补丁审计与版本物化 CLI 时安装可选依赖（引入 Pillow）
pip install 'seerapi-assets[patch]'

# 或使用 uv
uv add seerapi-assets
```

## 核心概念

每条资源路由（`AssetRoute`）同时描述两个坐标：

- **公开路径（`path`）**：`/` 分隔的相对路径，不含部署前缀和域名；由数据模型持久化并通过 API 暴露，同时也是素材补丁清单中的逻辑路径。
- **源文件路径（`source`）**：对应 `seer-unity-assets` 仓库根目录下的真实文件位置，由图片服务与物化工具用来读取文件。

路径参数由 `AssetParameter` 描述（`name`、`description`、`pattern`、`values`、`example`）；当公开参数值需要转换才能得到源文件目录或文件名时，通过 `value_maps` 声明映射表。

## 路径契约用法

```python
from seerapi_assets import AssetParameter, AssetRoute, routes

# 1. 在数据模型中绑定字段占位符或常量，传给 AssetPathField
routes.PET_HEAD.template(id='{resource_id}')
# -> 'pet/{resource_id}/head.png'

routes.ITEM_ICON.template(category_id=11, id='{item_id}')
# -> 'item/11/{item_id}.png'

# 2. 将公开参数解析为源文件路径
routes.ITEM_ICON.source_path(category_id='11', id='1100105')
# -> 'newseer/assets/art/ui/assets/item/skillstone/icon/1100105.png'

routes.PET_GENDER.source_path(id='2')
# -> 'newseer/assets/art/ui/common/sex_female.png'

# 3. 反向解析公开路径到路由与底层源文件路径
resolved = routes.resolve_public_path('pet/101/head.png')
# -> ResolvedAssetRoute(
#        route=PET_HEAD,
#        public_path='pet/101/head.png',
#        parameters={'id': '101'},
#        source_path='newseer/assets/art/ui/assets/pet/head/101.png',
#    )

# 4. 遍历全部已注册路由（具体路径排在泛化分类路径之前）
for route in routes.ASSET_ROUTES:
    print(route.name, route.path)
```

## 二进制素材补丁与同步期物化

### 工作原理

游戏客户端资源包偶发两张素材互换、原图画错/导出损坏或漏打包缺失。为了避免直接篡改上游镜像仓库 `seer-unity-assets`（会导致重提取覆盖、二次互换或丢失官方原图对照基准），素材补丁采用**同步期物化（Build/Sync-time Materialization）**模型：

1. **上游镜像保持纯净**：`SeerAPI/seer-unity-assets` 始终与上游完全一致，永不手工修改。
2. **声明式补丁集中管理**：补丁清单与人工补充 PNG 统一维护在 `SeerAPI/patch-sources` 的 `assets/` 目录下，路径一律按 `seerapi-assets` 的**公开路径**书写。
3. **视觉指纹前置校验**：不使用原始文件 SHA-256（上游 PNG 常因重压缩、图集 4×4 块压缩漂移或 4px 对齐补边导致字节变化但肉眼无差异），而是采用**严格 PNG 解码 + Alpha 预乘 `16×16 BOX` 视觉指纹**。只有上游图像视觉上仍与出错基线一致时才应用补丁；一旦官方真正修复或补齐资源，补丁**自动跳过**并输出 `stale` / `expect_mismatch` 审计告警，避免把修好的图反向改坏。
4. **零拷贝物化与原子切换**：物化阶段将未受补丁影响的上游文件以**硬链接**写入新版本目录 `releases/<id>`，将命中的补丁文件独立复制并刷新 `mtime`（防 ETag 碰撞），完成后通过相对符号链接 `current -> releases/<id>` 原子切换。

### 补丁目录结构与清单格式

```text
patch-sources/
└── assets/
    ├── manifest.json          # 声明式补丁清单
    └── files/                 # add_missing / replace 使用的人工 PNG 文件
        ├── pet/head/5432.png
        └── mintmark/40512.png
```

`manifest.json` 支持 4 类操作（`schema` 固定为 `"seerapi-asset-patch/v1"`）：

| 操作 `op` | 适用场景 | 前置条件 | 上游变动/修复后的行为 |
| --- | --- | --- | --- |
| `add_missing` | 上游资源不存在，需要人工补充 PNG | 上游目标文件缺失 | 上游新增可正常解码的 PNG 后自动跳过（`stale`）；若新增文件损坏则继续保留补充图（`upstream_corrupt`） |
| `replace` | 上游原图画错或损坏，用人工 PNG 覆写 | `expect` 视觉指纹匹配，或显式声明 `"corrupt"` | 上游视觉变化或恢复正常解码后自动跳过 |
| `swap` | 两个（或一组循环）上游资源错误互换 | `expect` 覆盖组内全部路径且视觉指纹全匹配 | **整组原子跳过**：任一文件缺失、损坏或视觉变化即跳过整组，不会换一半 |
| `alias` | 让 `path` 复用 `target` 的上游源文件 | `expect` 支持 `"missing"`、`"corrupt"` 或视觉指纹；可选 `expect_target` 校验引用目标 | 条件失配或目标缺失/损坏时自动跳过 |

示例 `assets/manifest.json`：

```json
{
  "schema": "seerapi-asset-patch/v1",
  "patches": [
    {
      "op": "add_missing",
      "path": "pet/5432/head.png",
      "file": "files/pet/head/5432.png",
      "reason": "客户端漏打包该精灵头像，使用人工截取图补充"
    },
    {
      "op": "swap",
      "paths": ["pet/101/head.png", "pet/102/head.png"],
      "expect": {
        "pet/101/head.png": { "size": [200, 200], "box16": "..." },
        "pet/102/head.png": { "size": [200, 200], "box16": "..." }
      },
      "reason": "101 与 102 头像被官方互换"
    },
    {
      "op": "replace",
      "path": "mintmark/40512.png",
      "file": "files/mintmark/40512.png",
      "expect": "corrupt",
      "reason": "上游导出 PNG 损坏，临时使用修复图覆盖"
    }
  ]
}
```

### CLI 使用示例

安装 `seerapi-assets[patch]` 后，可用 `seerapi-assets` CLI 自动计算指纹、生成补丁条目、审计与物化：

```bash
# 1. 计算单张 PNG 的视觉指纹
seerapi-assets fingerprint ./path/to/icon.png

# 2. 生成可直接粘贴进 manifest.json 的补丁条目（自动校验路由与上游文件）
seerapi-assets init-swap pet/101/head.png pet/102/head.png --upstream ./seer-unity-assets --reason "互换头像"
seerapi-assets init-replace mintmark/40512.png files/mintmark/40512.png --upstream ./seer-unity-assets --patch-root ./patch-sources/assets
seerapi-assets init-add-missing pet/5432/head.png files/pet/head/5432.png --patch-root ./patch-sources/assets
seerapi-assets init-alias effect/abnormal/9.png effect/abnormal/10.png --upstream ./seer-unity-assets --expect-target

# 3. 只读审计所有补丁（CI 中加 --strict 在存在过期/失配/坏图告警时返回非零退出码）
seerapi-assets audit --upstream ./seer-unity-assets --patch-root ./patch-sources/assets --strict

# 4. 执行版本目录物化并原子切换 current 相对软链
seerapi-assets materialize \
  --upstream ./seer-unity-assets \
  --patch-root ./patch-sources/assets \
  --output ./served \
  --release-id rev1 \
  --keep-releases 2
```

## 约束与约定

- 路径模板只支持 `{字段名}` 占位符，不支持格式说明符或类型转换。
- 公开路径与源文件路径一律为 `/` 分隔的相对路径，不得包含 `..`、`.`、空路径段、反斜杠、`?`、`#`、`:` 或控制字符。
- `ASSET_ROUTES` 中的路由按匹配优先级排列：具体路径（如 `effect/abnormal/{id}.png`、`effect/sign/{id}.png`）必须位于分类参数路径（如 `effect/{buff_type}/{id}.png`）之前。

## 许可证

本项目基于 [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE) 发布（源码可用，非 OSI 开源）。
