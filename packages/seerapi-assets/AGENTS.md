# seerapi-assets

`seerapi_assets`（发行名 `seerapi-assets`）：二进制资源路径的共享契约，V2 新增。模型用它声明资源相对路径，图片服务用它定位源文件；不依赖 ORM、Web 框架或网络。

## 阶段：V2 beta 预发布中（正式版未发布）

- 当前版本为 `200.0.0b3`（已打全量预发布标签 `v200.0.0b3`，实时版本见 [pyproject.toml](pyproject.toml)）。

发布由维护者人工决定，见根 [AGENTS.md](../../AGENTS.md)。

## 两个坐标

- **公开路径**（`AssetRoute.path`）：相对路径，`/` 分隔，不含部署前缀和域名；这是模型持久化、API 暴露的路径。
- **源文件路径**（`AssetRoute.source`）：`seer-unity-assets` 仓库根目录下的真实文件位置，由资源服务使用。
- 路径参数由 `AssetParameter` 描述：`name`、`description`、`pattern`（默认纯数字）、`values`、`example`。
- `value_maps` 把参数值映射成源路径片段（例如物品分类 `11` → `item/skillstone/icon`）。

## 接口

```python
routes.PET_HEAD.template(id='{resource_id}')   # → 'pet/{resource_id}/head.png'，喂给 AssetPathField
routes.ITEM_ICON.source_path(category_id='11', id='1100105')
```

- `template(**bindings)`：把参数绑定到模型字段（传 `'{字段名}'`）或常量，返回带占位符的相对路径；未知参数直接报错。
- `source_path(**parameters)`：用已校验的参数和 `value_maps` 拼出源文件路径。

## 新增一条路由

1. 在 `routes.py` 定义 `AssetRoute(...)`；纯图标用 `_image(...)`，它默认声明一个 `id` 参数。
2. 加入 `ASSET_ROUTES`。顺序有意义：具体路径要排在 `effect/{buff_type}/...` 这类分类参数路径之前。
3. 在模型里用 `AssetPathField(template=routes.XXX.template(...))` 引用；需要 URL 时再声明 `url_field`。
4. 检查 `value_maps` 覆盖了所有声明取值，`source_path()` 对每个取值都能取到真实文件。

完成标准：模板占位符与模型字段一一对应；`template()` / `source_path()` 对示例参数都成立；`ASSET_ROUTES` 中 `name` 不重复；路径通过 `core.assets` 的相对路径校验（禁止 `..`、反斜杠、`:`、`?`、`#`）。

## 约束

- 模板只支持 `{字段名}` 占位符，不支持格式说明符或转换。
- 路径一律相对、`/` 分隔，允许 Unicode 和空格（URL 生成时统一转义）。
- 资源根目录是 `seer-unity-assets` 仓库根；公开路径不含部署前缀。

## 测试

```bash
uv run pytest --import-mode=importlib packages/seerapi-assets/tests
uv run ruff check packages/seerapi-assets && uv run ruff format packages/seerapi-assets
```
