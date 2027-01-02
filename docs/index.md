# SeerAPI 文档

**所有你需要的赛尔号数据，尽在此处。** ~~（如果不在此处，欢迎去 GitHub 提 Issue 或 PR 😋）~~

SeerAPI 是面向赛尔号游戏数据的开放 API 平台，将客户端数据整理为标准化、强类型的接口、多语言 SDK、CLI 工具与独立素材服务，让你专注于构建图鉴、查表工具、数值分析等应用，而不必反复折腾文件解析与数据结构。

[GitHub 仓库](https://github.com/SeerAPI/seerapi) · [Scalar 交互式 API 参考](https://api.seerapi.com/docs/v2) · [零基础教程](tutorial/前言.md)

/// warning | SeerAPI v1 将于 2027 年 3 月 1 日下线
届时 `/v1/` 接口与 v1 API 参考、`seerapi` / `@seerapi/client` 等 `1xx` 旧包、`config-sources` 的 `main` 分支、`api-data` 的 JSON 数据与 Schema、`eo-seerapi` 仓库将停止服务或归档，CNB 上的 `seer-unity-assets` 仓库将转为私有（**GitHub 上的 `SeerAPI/seer-unity-assets` 不会下线**）。请尽快参考 [迁移指南](迁移指南.md#v1) 完成升级。
///

/// tip | 给 AI Agent 的快速入口 🤖
想让你的 Coding Agent 直接用？我们提供了配套的离线自发现 CLI 与 Agent Skill：

```bash
pip install seerapi2  # 或 uv tool install seerapi2
npx skills add -g SeerAPI/seerapi --skill seerapi-cli
```

详细用法见 [SeerAPI CLI Skill](https://github.com/SeerAPI/seerapi/blob/v2/skills/seerapi-cli/SKILL.md)。
///

---

## 为什么选择 SeerAPI？✨

<div class="grid cards" markdown>

-   **🔎 动态 API 与多维业务筛选**

    ---

    不再需要把整张表抱回家手动过滤。`/v2/` 接口支持按名称、属性、威力区间、生效时间与批量 `ids` 精准筛选，并采用简洁的 `Page[T]` 分页与 RFC 8288 `Link` 响应头。

-   **🎯 强类型契约与多端消费**

    ---

    数据形状由 `seerapi-models` 统一定义，自动同步至 OpenAPI 契约、Python SDK 与 TypeScript SDK，IDE 自动补全与类型检查直接拉满；需要离线分析时，也可直接查询 SQLite 快照。

-   **🖼️ 图数分离的二进制素材服务**

    ---

    数据模型只保存清爽的相对路径（`*_path` / `swf_*_path`），由独立静态服务托管图片素材，切换 CDN 或自建镜像只需改一个根地址，Python SDK 还内置并发批量下载。

-   **🔄 自动同步与开箱缓存**

    ---

    随游戏版本更新自动同步最新数据，省去人工维护；提供 `/v2/metadata` 端点级 SHA-256 哈希、弱 `ETag` 与 `304 Not Modified` 缓存协商，数据没变就不白跑流量。

</div>

---

## 数据与素材覆盖 📦

SeerAPI v2 提供 **58 个已发布端点**（覆盖 11 个业务分组，含快照元数据 `/v2/metadata`）与 **29 类二进制素材路径**：

| 覆盖领域 | 核心数据内容 |
| :--- | :--- |
| **精灵与战斗** | 精灵、性格、进阶、特性、图鉴与档案故事、技能、属性与克制组合、异常状态、Buff、场地效果、战斗印记 |
| **养成与道具** | 刻印（能力 / 技能 / 全能）、一代与二代宝石、魂印、道具、技能石、技能激活道具、能量珠、因子、装备与套装 |
| **玩法与系统** | 巅峰圣战（赛季 / 禁选与专家池 / 投票）、群星牌（卡牌 / 场地 / 角色）、成就与称号、玩家装饰（头像 / 头像框 / 背景 / 表情）、活动、错误码与术语表 |
| **二进制素材** | 29 类 Unity PNG 路由（精灵立绘与头像、属性图标、道具、家具、装备、刻印、宝石、魂印、异常与印记、成就、称号、玩家装饰、群星牌）及 Flash SWF 相对路径 |

想查看全部端点的实时条数、筛选参数与字段结构？可以直接运行 `seerapi2 resources`（完全离线），或打开 [Scalar 交互式 API 参考](https://api.seerapi.com/docs/v2)。

---

## 快速开始 🚀

挑一个最顺手的方式，几行代码就能拿到数据：

/// tab | Python SDK
安装 `seerapi2`（需 Python ≥ 3.11）：

```bash
pip install seerapi2
```

```python
import asyncio
from seerapi2 import SeerAPI


async def main() -> None:
    async with SeerAPI() as client:
        # 1. 按 ID 查询精灵，并一键下载头像
        pet = await client.pet.get(1)
        print(f'精灵名称: {pet.name}')
        await pet.assets.head.download('./1_head.png')

        # 2. 按业务条件筛选技能（IDE 自动提示全部筛选参数）
        page = await client.skill.list(min_power=150, must_hit=True, limit=10)
        for skill in page.items:
            print(skill.id, skill.name, skill.power)


asyncio.run(main())
```
///

/// tab | TypeScript SDK
安装 `@seerapi/client-v2`：

```bash
pnpm add @seerapi/client-v2
```

```typescript
import { createClient } from '@seerapi/client-v2/client';
import { getPet, listSkill } from '@seerapi/client-v2';

// 生成路径已自带 /v2/... 前缀，baseURL 填域名根地址即可
const client = createClient({ baseURL: 'https://api.seerapi.com' });

const { data: pet } = await getPet({ client, path: { resource_id: 1 } });
const { data: page } = await listSkill({
  client,
  query: { min_power: 150, must_hit: true, limit: 10 },
});
console.log(pet?.name, page?.total);
```
///

/// tab | CLI / AI Agent
安装 CLI 与可选的 Agent Skill：

```bash
pip install seerapi2  # 或 uv tool install seerapi2
npx skills add -g SeerAPI/seerapi --skill seerapi-cli
```

```bash
# 离线查看全部资源、筛选字段与素材定义
seerapi2 resources
seerapi2 describe pet --fields id,name,head_path

# 按条件筛选技能，或直接下载精灵头像
seerapi2 list skill -f min_power=150 -f must_hit=true --limit 5 --pretty
seerapi2 asset download pet/1/head.png -o ./1_head.png
```
///

/// tab | HTTP API
任意语言或工具均可直接请求 `/v2/` REST 接口：

```bash
# 获取单个精灵详情
curl "https://api.seerapi.com/v2/pet/1"

# 多条件筛选技能（翻页链接位于 Link 响应头）
curl -i "https://api.seerapi.com/v2/skill?min_power=150&must_hit=true&limit=10"

# 查看快照元数据与各端点 SHA-256 哈希
curl "https://api.seerapi.com/v2/metadata"
```
///

/// info | 需要做复杂联表或离线全量分析？
除了 HTTP 接口，SeerAPI 也支持直接消费底层 SQLite 快照：TypeScript 可通过 `@seerapi/client-v2/db` 搭配 Drizzle ORM 查询，Python 可结合 `seerapi-models` 直接使用 SQLModel / SQL 读取。
///

---

## 接下来去哪？🧭

<div class="grid cards" markdown>

-   **🌱 零基础入门教程**

    ---

    完全看不懂上面的代码？没关系，从零~~点五~~基础开始，手把手带你理解 API 并跑通第一个请求。

    [开始阅读教程 →](tutorial/前言.md)

-   **⚡ v2 新特性一览**

    ---

    了解 v2 的整体架构演进、多维筛选与分页缓存机制、素材契约以及 SDK / CLI 的全部升级亮点。

    [查看 v2 新特性 →](v2新特性.md)

-   **🚚 从 v1 迁移至 v2**

    ---

    已有 v1 项目准备升级？这里整理了破坏性变更速览、端点改名对照表与前后端代码迁移示例。

    [查看迁移指南 →](迁移指南.md)

-   **📖 交互式 API 参考**

    ---

    浏览全部 58 个端点的完整参数与响应 Schema，并直接在浏览器中发起测试请求。

    [打开 Scalar 文档 →](https://api.seerapi.com/docs/v2)

-   **🏷️ 版本控制规范**

    ---

    好奇为什么版本号是 `200.x.x`？两分钟了解 SeerAPI 的百分位主版本号约定与兼容性规则。

    [了解版本控制 →](版本控制.md)

</div>
