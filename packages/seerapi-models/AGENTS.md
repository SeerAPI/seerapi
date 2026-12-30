# seerapi-models

`seerapi_models`（发行名 `seerapi-models`）：所有数据的唯一形状来源。V2 起每个资源同时定义 **ORM 模型** 与 **API 模型**，二者由统一的 `to_api()` 转换。

> 当前处于 V2 beta 预发布阶段（正式版未发布；已打全量预发布标签 `v200.0.0b3`，此前另有单包标签 `seerapi-models/v200.0.0b2`，实时版本见 [pyproject.toml](pyproject.toml)）。发布与版本变更由维护者人工决定，见根 [AGENTS.md](../../AGENTS.md)。

**按需查阅 [docs/model-design.md](docs/model-design.md)**：新建模型、源表重构与多态拆分、编写主键/特殊来源字段描述、处理字段命名或改名、排查 ORM 隐蔽类型约定时先读对应章节。

## 模型分层

每个资源三件套，共享字段只写一次：

```python
class ItemBase(BaseResModel):        # 共享字段 + resource_name()
    name: str = Field(description='物品名称')

class Item(ItemBase, BaseAPIResource, summary='物品', group=ResourceGroup.ITEM):
    """游戏内基础道具资源，内嵌物品分类、堆叠上限与图标相对路径。"""

    category: 'ItemCategory' = Field(description='物品分类')

class ItemORM(ItemBase, table=True): # 表结构，关系用 Relationship / foreign_key
    category: 'ItemCategoryORM'
```

- API 模型不能设 `table=True` 或继承 ORM（`_APIResourceMeta` 直接报错）；具体 `BaseAPIResource` 在导入时自动登记。
- 独立端点必须提供 `summary`、`group` 与纯 Markdown 自身类 docstring（禁止 `<br>`，不继承基类 docstring，`test_api_resources.py` 强制校验）；内嵌模型继承 `BaseResModel` 或 `SQLModel`。
- 具体 API 模型须在 `seerapi_models/__init__.py` 导出、列入 `__all__`，并在底部补 `model_rebuild()`。

## 关键约束（易踩坑）

- **面向消费方领域建模**：不要机械照搬源数据表结构或命名；不要在无关任务中顺手改名存量 API 字段（破坏性变更）。
- **集合默认必填非空**：API 模型的非空集合字段（`list`/`dict`/`tuple`/`set`）不设 `default`/`default_factory`（`test_api_array_fields.py` 强制校验），0 条返回 `[]`/`{}`；仅当 `null` 与 `[]` 存在明确业务语义区分时才可空。
- **特殊字段自解释**：SeerAPI 生成/不连续主键与推算字段必须在 `description`（及类 docstring）写明来源、公式或枚举映射；API 描述统一使用纯 Markdown 与 JSON 字面量（`null`/`true`/`false`）。
- **资源路径**：用 `AssetPathField(template=asset_routes.XXX.template(...))` 引用 `seerapi_assets.routes`。入库前由 `populate_asset_paths` 按模板填充，**不会校验磁盘素材是否存在**，不要泛写“无素材时为 null”。`url_field=` 在 `to_api()` 时生成且不落库；模板只能引用同模型字段，列表路径只引用一个列表字段；支持 `value_maps` 与 `fallback_template`。

## ORM → API 转换

转换集中在 `core/conversion/mappings/<area>.py`，先写函数再用 `register()` 登记：

```python
def convert_item(source: ItemORM) -> Item:
    return Item(category=convert_model(source.category, source, 'category'))

register(ItemORM, plan=ConversionPlan(relations=(Relation('category'),)), build=convert_item)
```

- 全同名直通省略 `build`：`register(PeakSeasonORM, PeakSeason)`。目标类型只声明一次（直通写在第二参数，特殊映射写在 `build` 返回注解）。
- **计划字段即写入契约**：`build` 未显式写入的同名计划字段会从 ORM 自动补齐并重新校验；需保留目标默认值时用 `exclude_fields` 排除（也可用 `infer_fields=False` 关闭自动推断）。
- 关系必须在 `plan.relations` 声明才会预加载；仅需 `id` 的关系用 `REFERENCE`。新增映射模块须在同目录 `__init__.py` 导入。
- 对外调用异步 `to_api(source, session=..., asset_base_urls=...)`（不写库、不提交）；数据不完整抛 `APIConversionError`。

## 新增 / 修改资源

1. 按 [docs/model-design.md](docs/model-design.md) 完成 `XxxBase` / `Xxx` / `XxxORM` 建模、字段描述与命名。
2. 在 `core/conversion/mappings/` 注册转换并在 `__init__.py` 导入。
3. 在 `seerapi_models/__init__.py` 导出并更新 `__all__`，补 `model_rebuild()`。
4. 有图片时先在 `packages/seerapi-assets/seerapi_assets/routes.py` 新增路由再引用。
5. 重新生成存根并运行测试与 `ruff`（再到 `solaris` 补分析器，按需重生成 SDK）。

完成标准：`get_api_resources()` 包含该资源；`to_api()` 可转换完整对象；`__all__` 已导出；存根无 diff；测试（含 `test_api_resources.py`、`test_api_array_fields.py`）全部通过。

## 命令

```bash
uv run pytest packages/seerapi-models/tests
uv run python packages/seerapi-models/scripts/generate_conversion_types.py
uv run ruff check packages/seerapi-models && uv run ruff format packages/seerapi-models
```

`core/conversion/__init__.pyi` 是生成物（`to_api` 精确重载），转换返回类型变化后必须重新生成，不手改。
