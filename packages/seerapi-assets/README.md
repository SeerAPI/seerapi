# seerapi-assets

[![SeerAPI v2](https://img.shields.io/badge/SeerAPI-v2-FF5722?labelColor=3F51B5&logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSIjZmZmIj48cGF0aCBkPSJNMTAuNSAyTDEzIDkuNUwyMC41IDEyTDEzIDE0LjVMMTAuNSAyMkw4IDE0LjVMMC41IDEyTDggOS41WiIvPjxwYXRoIGQ9Ik0xOSAxLjVMMjAgNEwyMi41IDVMMjAgNkwxOSA4LjVMMTggNkwxNS41IDVMMTggNFoiLz48L3N2Zz4%3D)](https://github.com/SeerAPI/seerapi)
[![PyPI](https://img.shields.io/pypi/v/seerapi-assets?logo=pypi&logoColor=white)](https://pypi.org/project/seerapi-assets/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Free-Threaded](https://img.shields.io/badge/Free--Threaded-Beta-4B8BBE?logo=python&logoColor=white)](https://py-free-threading.github.io/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/v1.0/LICENSE)

SeerAPI 二进制资源路径的共享契约（模块名 `seerapi_assets`）。数据模型通过它声明资源相对路径模板，图片与资源服务通过它定位底层源文件。本包零运行时依赖，不依赖 ORM、Web 框架或网络。

## 安装

需要 Python >= 3.11。

```bash
pip install seerapi-assets

# 或使用 uv
uv add seerapi-assets
```

## 核心概念

每条资源路由（`AssetRoute`）同时描述两个坐标：

- **公开路径（`path`）**：`/` 分隔的相对路径，不含部署前缀和域名；由数据模型持久化并通过 API 暴露。
- **源文件路径（`source`）**：对应 `seer-unity-assets` 仓库根目录下的真实文件位置，由资源服务用来读取文件。

路径参数由 `AssetParameter` 描述（`name`、`description`、`pattern`、`values`、`example`）；当公开参数值需要转换才能得到源文件目录或文件名时，通过 `value_maps` 声明映射表。

## 使用方法

```python
from seerapi_assets import AssetParameter, AssetRoute, routes

# 1. 在数据模型中绑定字段占位符或常量，传给 AssetPathField
routes.PET_HEAD.template(id='{resource_id}')
# -> 'pet/{resource_id}/head.png'

routes.ITEM_ICON.template(category_id=11, id='{item_id}')
# -> 'item/11/{item_id}.png'

# 2. 在资源服务中将公开参数解析为源文件路径
routes.ITEM_ICON.source_path(category_id='11', id='1100105')
# -> 'newseer/assets/art/ui/assets/item/skillstone/icon/1100105.png'

routes.PET_GENDER.source_path(id='2')
# -> 'newseer/assets/art/ui/common/sex_female.png'

# 3. 遍历全部已注册路由（具体路径排在泛化分类路径之前）
for route in routes.ASSET_ROUTES:
    print(route.name, route.path)
```

## 约束与约定

- 路径模板只支持 `{字段名}` 占位符，不支持格式说明符或类型转换。
- 公开路径与源文件路径一律为 `/` 分隔的相对路径，不得包含 `..`、`.`、空路径段、反斜杠、`?`、`#`、`:` 或控制字符。
- `ASSET_ROUTES` 中的路由按匹配优先级排列：具体路径（如 `effect/abnormal/{id}.png`、`effect/sign/{id}.png`）必须位于分类参数路径（如 `effect/{buff_type}/{id}.png`）之前。

## 许可证

本项目基于 [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE) 发布（源码可用，非 OSI 开源）。
