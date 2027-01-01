# seerapi-assets

`seerapi_assets`（发行名 `seerapi-assets`）：二进制资源路径契约与声明式素材补丁引擎，V2 新增。模型用它声明资源相对路径，图片服务用它定位源文件，更新器用它将上游镜像与素材补丁合成为可服务的版本目录；核心包零运行时依赖，不依赖 ORM、Web 框架或网络。

## 阶段：V2 beta 预发布中（正式版未发布）

- 当前版本为 `200.0.0b3`（已打全量预发布标签 `v200.0.0b3`，实时版本见 [pyproject.toml](pyproject.toml)）。

发布由维护者人工决定，见根 [AGENTS.md](../../AGENTS.md)。

## 模块布局与依赖边界

- `declarations.py`：`AssetParameter`、`AssetRoute`、`ResolvedAssetRoute`、`validate_relative_path`、`match_asset_routes`。
- `routes.py`：全部公开资源路由声明（`ASSET_ROUTES`）与 `resolve_public_path`。
- `fingerprint.py`：PNG 严格解码与抗噪声视觉指纹（`VisualFingerprint`、`compute_visual_fingerprint`、`compare_fingerprints`、`FingerprintTolerance`、`CorruptAssetError`）。
- `patches.py`：声明式补丁清单解析/冲突检测（`parse_asset_patch_manifest`）、只读审计（`audit_asset_patches` / `plan_asset_patches`）与同步期物化（`materialize_directory` / `materialize_release`）。
- `cli.py`：`seerapi-assets` 命令行入口。
- **依赖边界**：包核心保持 `dependencies = []`（避免把 `Pillow` 传递进 `seerapi-models` 和主 API 服务）；图片解码与视觉指纹仅通过可选依赖组 `seerapi-assets[patch]`（`pillow>=11.0`）按需延迟导入。

## 两个坐标与双向解析

- **公开路径**（`AssetRoute.path`）：`/` 分隔的相对路径，不含部署前缀和域名；这是模型持久化、API 暴露以及素材补丁声明使用的唯一逻辑坐标。
- **源文件路径**（`AssetRoute.source`）：`seer-unity-assets` 仓库根目录下的真实文件位置，由图片服务与物化器使用。
- 路径参数由 `AssetParameter` 描述：`name`、`description`、`pattern`（默认纯 ASCII 数字）、`values`、`example`。
- `value_maps` 把参数值映射成源路径片段（例如物品分类 `11` → `item/skillstone/icon`）。

```python
routes.PET_HEAD.template(id='{resource_id}')    # → 'pet/{resource_id}/head.png'，喂给 AssetPathField
routes.ITEM_ICON.source_path(category_id='11', id='1100105')
routes.resolve_public_path('pet/101/head.png')  # 按 ASSET_ROUTES 优先级反向匹配路由与源路径
```

- `template(**bindings)`：把参数绑定到模型字段（传 `'{字段名}'`）或常量，返回带占位符的相对路径；未知参数直接报错。
- `source_path(**parameters)`：用已校验的参数和 `value_maps` 拼出源文件路径。
- `resolve_public_path(public_path)`：按 `ASSET_ROUTES` 顺序反向匹配公开路径并执行参数与相对路径校验。

## 素材补丁与同步期物化机制

当上游客户端二进制资源出现**两张图互换、原图画错/导出损坏或漏打包缺失**时，不直接修改上游资源镜像 `SeerAPI/seer-unity-assets`，也不在数据表里篡改业务 ID，而是在**同步/发布阶段将上游镜像与声明式补丁合并物化为一个独立版本目录**，再通过相对符号链接 `current -> releases/<id>` 原子切换对外提供服务。

### 补丁存放与格式

- 补丁统一维护在 `SeerAPI/patch-sources` 的 `assets/` 目录下（包含 `manifest.json` 与 `files/...`）；`solaris` 的 `SourceStore` 已显式忽略该目录，避免被误扫描为配置热修。
- `manifest.json` 使用 `schema: "seerapi-asset-patch/v1"`，所有路径按**公开路径**书写；加载时通过 `resolve_public_path` 静态校验路由合法性，并检查跨路由的底层写冲突（例如 `equip/100/icon.png` 与 `item/1/100.png` 指向同一源路径时禁止同时写入）。
- 支持 4 类操作，默认策略均为**上游变动/修复后自动跳过（fail-open）并输出审计告警**：
  - `add_missing`：上游缺失时用 `files/...` 中的人工 PNG 补充；上游新增可正常解码的 PNG 后自动跳过并报 `stale`；若上游新增的是损坏 PNG，保留补充图并报 `upstream_corrupt`。
  - `replace`：按 `expect`（视觉指纹或字面量 `'corrupt'`）覆写上游错图/坏图；上游视觉变化或恢复正常后自动跳过。
  - `swap`：成对或循环互换上游资源；`expect` 必须覆盖组内全部路径，任一文件缺失、损坏或视觉失配时**整组原子跳过**（不出现只换一半）。
  - `alias`：让 `path` 复用 `target` 的上游源文件；支持 `expect`（`'missing'` / `'corrupt'` / 视觉指纹）及可选 `expect_target`。

### 视觉指纹策略

`seer-unity-assets` 历史提交中超过 97% 的 PNG 字节变更属于肉眼不可见噪声（CI 重编码、SpriteAtlas 周更重打包引发的 4×4 压缩块漂移、透明区 RGB 噪点、4px 对齐补边），且偶发过等字节长度但 `IDAT` 损坏的 PNG。因此 `fingerprint.py` 采用：

1. **严格解码前置校验**：先 `verify()` 检查块 CRC/结构，再 `load()` 完整解码；解码失败抛 `CorruptAssetError`，绝不误判为“上游已修复”。
2. **Alpha 预乘单通道 `16×16 BOX` 向量**（配合可选 `pixel_sha256` 零差异快速通道）：先按 `alpha` 预乘清除 `alpha=0` 隐形噪点，再对 R/G/B/A 四个单通道独立做 `BOX` 区域平均（避免 Pillow 对 RGBA 整图缩放时的反预乘放大）。默认容差 `max_mae=1.75`、`max_cell_diff=32`、`max_size_delta=4`（比例 ≤ 3%）。

### 物化与原子切换细节

- 未命中补丁的上游文件使用**硬链接**写入 `releases/<id>`（跳过 `.git` / `.github` 及上游符号链接），零额外磁盘占用。
- 命中补丁的文件使用**独立复制并刷新 `mtime`**，避免不同版本或互换文件之间因同大小同时间戳触发错误 `304`（ETag 碰撞）。
- `current` 必须使用**相对软链**（`releases/<id>`），确保跨容器挂载前缀不同时仍可正常解析；清理旧版本时永不删除当前活跃目录。

## 新增一条路由

1. 在 `routes.py` 定义 `AssetRoute(...)`；纯图标用 `_image(...)`，它默认声明一个 `id` 参数。
2. 加入 `ASSET_ROUTES`。顺序有意义：具体路径要排在 `effect/{buff_type}/...` 这类分类参数路径之前。
3. 在模型里用 `AssetPathField(template=routes.XXX.template(...))` 引用；需要 URL 时再声明 `url_field`。
4. 检查 `value_maps` 覆盖了所有声明取值，`source_path()` 与 `resolve_public_path()` 对全部示例与枚举组合都成立。

完成标准：模板占位符与模型字段一一对应；`template()` / `source_path()` / `resolve_public_path()` 对示例参数都成立；`ASSET_ROUTES` 中 `name` 不重复；路径通过相对路径校验（禁止 `..`、反斜杠、`:`、`?`、`#`）。

## 约束

- 模板只支持 `{字段名}` 占位符，不支持格式说明符或转换。
- 路径一律相对、`/` 分隔，允许 Unicode 和空格（URL 生成时统一转义）。
- 资源根目录是 `seer-unity-assets` 仓库根（或经 `materialize` 产出的版本目录）；公开路径不含部署前缀。

## 测试

```bash
uv run pytest --import-mode=importlib packages/seerapi-assets/tests
uv run ruff check packages/seerapi-assets && uv run ruff format packages/seerapi-assets
```
