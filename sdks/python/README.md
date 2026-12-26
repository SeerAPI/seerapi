# SeerAPI Python 客户端

[![SeerAPI v2](https://img.shields.io/badge/SeerAPI-v2-FF5722?labelColor=3F51B5&logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSIjZmZmIj48cGF0aCBkPSJNMTAuNSAyTDEzIDkuNUwyMC41IDEyTDEzIDE0LjVMMTAuNSAyMkw4IDE0LjVMMC41IDEyTDggOS41WiIvPjxwYXRoIGQ9Ik0xOSAxLjVMMjAgNEwyMi41IDVMMjAgNkwxOSA4LjVMMTggNkwxNS41IDVMMTggNFoiLz48L3N2Zz4%3D)](https://github.com/SeerAPI/seerapi)
[![PyPI](https://img.shields.io/pypi/v/seerapi2?logo=pypi&logoColor=white)](https://pypi.org/project/seerapi2/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Free-Threaded](https://img.shields.io/badge/Free--Threaded-Beta-4B8BBE?logo=python&logoColor=white)](https://py-free-threading.github.io/)
[![Docs](https://img.shields.io/badge/Docs-docs.seerapi.com-3F51B5)](https://docs.seerapi.com)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/v1.0/LICENSE)

[SeerAPI](https://github.com/SeerAPI) 是一个提供赛尔号游戏数据的开放 API 平台。本项目是 SeerAPI 的官方 Python 客户端库，提供了简洁易用的异步接口，支持获取精灵、技能、装备、刻印等 50+ 种游戏资源数据，并内置图片与 Flash 素材获取能力。

## 特性

- 🚀 **异步优先**：基于 `httpx2` 和 `hishel` 构建，提供高性能的异步 HTTP 请求
- 💾 **自动缓存**：集成 HTTP 缓存机制，减少重复请求
- 🎯 **类型安全**：完整的类型提示与中文文档，直接返回 `seerapi-models` 对象，提供良好的 IDE 智能提示
- 🔎 **多维筛选**：支持按名称、属性、威力等业务条件筛选，内置自动翻页与批量按 ID 拉取
- 🖼️ **素材直取**：直接从数据对象获取或下载头像、立绘、图标、Flash SWF 等游戏素材，支持并发批量下载
- 🔗 **引用解析**：通过 `client.resolve(...)` 一键解析关联引用（`ResourceRef`），直接拿到目标对象
- 🔄 **同步兼容**：提供 `async_to_sync` 装饰器，在同步代码中也能使用
- 🖥️ **CLI 工具**：内置 `seerapi2` 命令行，输出紧凑 JSON，适合脚本与 LLM 调用（配套 [Agent Skill](#agent-skill)）

## 安装

使用 pip 安装：

```bash
pip install seerapi2
```

或使用 uv：

```bash
uv add seerapi2
```

## 快速开始

### 异步使用方式

```python
import asyncio
from seerapi2 import SeerAPI


async def main() -> None:
    # 使用异步上下文管理器，自动管理连接
    async with SeerAPI() as client:
        # 获取单个精灵信息，并直接下载头像
        pet = await client.pet.get(1)
        print(f'精灵名称: {pet.name}')
        await pet.assets.head.download('./1_head.png')

        # 按条件遍历技能（自动翻页）
        count = 0
        async for skill in client.skill.iter(min_power=150):
            print(f'ID: {skill.id}, 名称: {skill.name}')
            count += 1
            if count >= 10:  # 只显示前 10 个
                break


if __name__ == '__main__':
    asyncio.run(main())
```

### 同步使用方式

如果你需要在同步代码中使用，可以使用 `async_to_sync` 装饰器：

```python
from seerapi2 import SeerAPI, async_to_sync


@async_to_sync
async def get_pet_info(pet_id: int):
    async with SeerAPI() as client:
        return await client.pet.get(pet_id)


# 像普通同步函数一样调用
pet = get_pet_info(1)
print(pet.name)
```

## API 文档

### SeerAPI 客户端

#### 初始化

```python
from seerapi2 import SeerAPI

# 使用默认配置（指向官方 API）
client = SeerAPI()

# 自定义配置
client = SeerAPI(
    base_url='https://api.seerapi.com/v2',
    asset_base_urls={
        'unity': 'https://assets.example.com/unity',
        'flash': 'https://assets.example.com/flash',
    },
    cache=True,
    timeout=30.0,
)
```

#### 方法

每个资源都挂载在客户端属性上（如 `client.pet`、`client.skill`、`client.equip`、`client.metadata`），均提供一致的查询方法。

##### `client.<resource>.get(id)`

获取单个资源的详细信息。

**示例：**

```python
# 获取精灵信息
pet = await client.pet.get(1)

# 获取技能信息
skill = await client.skill.get(100)

# 获取装备信息
equip = await client.equip.get(50)

# 获取快照元数据
meta = await client.metadata.get()
```

##### `client.<resource>.list(*, ids=None, order='asc', offset=0, limit=20, ...)`

获取单页资源切片，返回 `Page[T]`（包含 `total`、`offset`、`limit`、`items` 字段以及 `has_next` / `has_prev` 只读属性），支持按各资源对应的业务字段筛选。

**参数：**
- `ids` (`Sequence[int] | None`): 按 ID 列表精确过滤
- `order` (`Literal['asc', 'desc']`): 按资源 ID 的排序方向，默认为 `'asc'`（支持 `'desc'` 倒序）
- `offset` (`int`): 偏移量，默认为 `0`
- `limit` (`int`): 单页条数，默认为 `20`（最大 `100`）
- 其余关键字参数因资源而异（例如精灵支持 `name`、`type_id`、`skill_id`，技能支持 `name`、`min_power`、`max_power`、`must_hit` 等），在 IDE 中可直接自动补全。

**示例：**

```python
# 按名称子串搜索精灵
page = await client.pet.list(name='布布', limit=10)
print(f'共匹配 {page.total} 条，本页返回 {len(page.items)} 条')
for pet in page.items:
    print(pet.id, pet.name)

# 按属性组合、威力区间与必中条件筛选技能
skill_page = await client.skill.list(
    type_id=3,
    min_power=100,
    max_power=160,
    must_hit=True,
    limit=20,
)
```

##### `client.<resource>.iter(*, order='asc', start_offset=0, page_size=100, ...)`

返回资源的异步迭代器，自动处理翻页；支持与 `list(...)` 相同的全部筛选参数。直接使用 `async for`，无需 `await`。

**示例：**

```python
# 自动翻页遍历所有符合条件的技能
async for skill in client.skill.iter(min_power=150, must_hit=True):
    print(skill.id, skill.name)

# 遍历名称包含“布布”的精灵
async for pet in client.pet.iter(name='布布'):
    print(pet.id, pet.name)
```

##### `client.<resource>.get_many(ids, *, chunk_size=100)`

按 ID 列表批量获取资源，自动去重并按 `chunk_size` 分片请求。

**示例：**

```python
pets = await client.pet.get_many([1, 2, 3, 4])
```

##### `client.resolve(ref)`

解析模型中的 `ResourceRef[T]` 关联引用，直接返回对应的完整资源对象（保留类型提示与 `.assets` 能力）。

**示例：**

```python
pet = await client.pet.get(1)
# 解析精灵的属性组合引用
combo = await client.resolve(pet.type)
type_icon = await combo.assets.icon.fetch()
```

#### 二进制资源（图片 / SWF）

包含图片或 Flash 素材的资源模型会自动附带 `.assets` 视图，可直接获取 URL、拉取字节内容或流式下载到本地，无需手动拼接地址。

```python
pet = await client.pet.get(1)

# 查看资源完整 URL
print(pet.assets.head.url)

# 拉取到内存并保存（资源字段为 None 时返回 None）
head = await pet.assets.head.fetch()
if head is not None:
    head.save('./1_head.png')

# 流式下载到本地（自动创建父目录）
await pet.assets.body.download('./images/1_body.png')

# 内嵌模型与 Flash SWF 同样适用
gender_icon = await pet.gender.assets.icon.fetch()
await pet.assets.swf_head.download('./1_head.swf')
```

需要同时下载多个对象的素材时，可使用 `client.assets` 提供的并发批量方法：

```python
pets = await client.pet.get_many([1, 2, 3, 4])

# 并发拉取到内存
heads = await client.assets.fetch_many(
    (p.assets.head for p in pets),
    concurrency=8,
    ignore_missing=True,
)

# 并发下载到指定目录（保留相对路径结构）
paths = await client.assets.download_many(
    (p.assets.head for p in pets),
    dest_dir='./assets',
    concurrency=8,
    ignore_missing=True,
)
```

### `async_to_sync` 装饰器

将异步函数转换为同步函数的装饰器。

**示例：**

```python
from seerapi2 import SeerAPI, async_to_sync


@async_to_sync
async def fetch_pet_list(limit: int = 10):
    async with SeerAPI() as client:
        return await client.pet.list(limit=limit)


# 同步调用
page = fetch_pet_list(limit=5)
for pet in page.items:
    print(pet.name)
```

## 错误处理

所有 SDK 异常均继承自 `SeerAPIError`：

- `APIConnectionError` / `APITimeoutError`：网络连接失败或请求超时
- `APIStatusError`：非 2xx HTTP 响应，细分为 `NotFoundError`（404）、`ValidationError`（422）和 `ServerError`（5xx）

```python
import asyncio
from seerapi2 import APIStatusError, NotFoundError, SeerAPI


async def safe_get_pet(pet_id: int):
    async with SeerAPI() as client:
        try:
            return await client.pet.get(pet_id)
        except NotFoundError:
            print(f'精灵 ID {pet_id} 不存在')
            return None
        except APIStatusError as e:
            print(f'HTTP 错误: {e.status_code} ({e.detail})')
            return None


asyncio.run(safe_get_pet(999999))
```

## CLI 用法

安装后可直接使用 `seerapi2` 命令。默认输出紧凑 JSON（stdout），错误信息输出到 stderr。

### 全局选项

```bash
seerapi2 --base-url https://api.seerapi.com/v2 --pretty metadata
```

支持全局选项 `--base-url`、`--unity-asset-url`、`--flash-asset-url`、`--html5-asset-url`、`--no-cache`、`--pretty`，以及对应环境变量 `SEERAPI_BASE_URL`、`SEERAPI_UNITY_ASSET_BASE_URL`、`SEERAPI_FLASH_ASSET_BASE_URL`、`SEERAPI_HTML5_ASSET_BASE_URL`。

### 推荐工作流（LLM / 脚本）

1. 发现资源与筛选参数（离线）：`seerapi2 resources`
2. 查看字段 Schema、筛选条件与素材字段（离线）：`seerapi2 describe pet`
3. 查询数据或下载素材：`seerapi2 get pet 1` / `seerapi2 list skill -f min_power=100` / `seerapi2 asset download ...`

### 命令示例

```bash
# 离线列出所有可用资源、筛选条件与素材字段
seerapi2 resources

# 离线查看单个资源的 JSON Schema、筛选参数与素材字段
seerapi2 describe pet
seerapi2 describe pet --fields id,name,head_path

# 查询快照元数据
seerapi2 metadata

# 按 ID 获取（可附带素材完整 URL）
seerapi2 get pet 1 --fields id,name --with-asset-urls
seerapi2 get skill 38088 --pretty

# 按业务条件筛选与分页（默认 offset=0, limit=20）
seerapi2 list pet -f name="布布" --limit 10 --fields id,name
seerapi2 list skill -f type_id=3 -f min_power=100 -f must_hit=true --limit 10

# 按多个 ID 批量获取，或自动翻页（建议配合 --max-items）
seerapi2 list pet --ids 1,2,3 --fields id,name
seerapi2 list pet -f type_id=1 --all --max-items 50

# 解析或下载二进制资源
seerapi2 asset url pet/1/head.png
seerapi2 asset download pet/1/head.png -o ./1.png
```

无效资源名或筛选参数会返回 exit code 2，stderr 为 JSON 错误对象（含 `did_you_mean` / `available_filters` 提示）。

### Agent Skill

提供配套的 `seerapi-cli` Agent Skill，帮助 AI 按推荐工作流调用 `seerapi2` CLI。通过 [vercel-labs/skills](https://github.com/vercel-labs/skills) 安装（推荐全局安装）：

```bash
npx skills add -g SeerAPI/seerapi --skill seerapi-cli
```

若仅在当前项目中使用，去掉 `-g` 即可。Skill 源文件位于仓库的 `skills/seerapi-cli/`。

## 许可证

[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)（源码可用，非 OSI 开源）
