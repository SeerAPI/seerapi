# solaris

`solaris`（发行名 `seerapi-solaris`）：把 `source/` 下的赛尔号客户端配置整理成一份 SQLite 数据快照。

## 阶段：V2 beta 预发布中（正式版未发布）

V2 已把执行模型从「分析器返回 API 模型 → 多格式输出」改为「分析器直接写 ORM → 单事务快照」：

- `solaris/analyze/output/`（JSON / DB / OpenAPI / Schema 输出）已删除。
- `solaris/parse/` 已拆到独立的 `seer-config-parser` 包，本包不再有 `parse` 命令。
- 当前只有 `solaris data` 一个子命令。
- 当前版本为 `200.0.0b3`（已打全量预发布标签 `v200.0.0b3`，此前另有单包标签 `solaris/200.0.0b2`；实时版本见 [pyproject.toml](pyproject.toml)）。发布与版本变更由维护者人工决定，见根 [AGENTS.md](../../AGENTS.md)。

## 命令

```bash
solaris -h                                  # 顶层帮助（Commands: data）
solaris --list-analyzers                    # 列出分析器及其源文件
solaris data --db-url sqlite:///solaris.db  # 解析并写库
solaris -w ./source data --api-url https://api.seerapi.com --api-version v2
```

- 顶层选项：`-w/--source-dir`、`--package-name`（可重复，默认 `solaris.analyze.analyzers`）、`-l/--list-analyzers`。
- `data` 选项：`-d/--db-url`（默认 `sqlite:///solaris.db`）、`--api-url`、`--api-version`、`--data-source`、`--data-version`、`--patch-source`、`--patch-version`、`--strict-patches`。
- 环境变量：`SOLARIS_DATA_BASE_DIR`、`SOLARIS_DATA_{PATCH,HTML5,UNITY,FLASH}_DIR`、`SOLARIS_API_URL`、`SOLARIS_API_VERSION`、`SOLARIS_DATA_SOURCE`、`SOLARIS_DATA_VERSION`、`SOLARIS_PATCH_SOURCE`、`SOLARIS_PATCH_VERSION`（定义在 `solaris/settings.py`、`solaris/analyze/settings.py`）。
- 二进制解析用 `seer-config-parser`，不要在 solaris 里补 parser。

## 执行模型（改代码前必须理解）

入口：`solaris/analyze/__init__.py` 的 `run_all_analyzer`。单个事务内依次：

1. `SQLModel.metadata.create_all` 建表；
2. `_clear_snapshot` 删除旧快照（SQLite 下 `PRAGMA defer_foreign_keys=ON`）；
3. 顺序执行分析器；
4. 对新记录调用 `populate_asset_paths` 填充资源相对路径；
5. 写入 `ApiMetadataORM`，`flush`；
6. `PRAGMA foreign_key_check`，有坏外键则报错。

任一分析器抛错 → 事务整体回滚，旧快照保留；异常被包成 `AnalyzerExecutionError` 并带上分析器类名。SQLite 外键延后检查，所以分析器之间不需要按依赖排序，也不能依赖执行顺序。

分析器边界：

- 只调用 `session.add` / `session.add_all`；事务、提交、flush、清空快照都由 `run_all_analyzer` 负责。
- 不返回数据给下一个分析器；跨分析器的数据共享走数据库与外键。
- 共享 EID 定义用 `solaris/analyze/effects.py` 的 `build_eid_effect(session, eid, args)`，它把定义缓存在 `session.info` 里。

## 分析器写法

放在 `solaris/analyze/analyzers/`（可建子包），继承 `BaseDataSourceAnalyzer` 或 `BaseAnalyzer`：

```python
class ErrorCodeAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(unity_paths=('language.json',))

    def analyze(self, session: Session) -> None:
        data = self._get_data('unity', 'language.json')
        session.add_all(...)
```

- `get_data_import_config()` 声明用到的 html5 / unity / flash 源文件，以及显式依赖的外部补充表（`patch_paths`，仅限无法由客户端推导且可能随版本扩展的补充表，如 `battle_effects_custom.json`、`pet_archive_story_book.json`）。
- 与代码逻辑强绑定的封闭枚举（如精灵性别/骑乘/VIP 加成、技能分类/隐藏效果、刻印类型、装备部位/生效场合、异常状态分类/抗性分类、群星牌类型）直接内置于对应分析器模块，不依赖外部补丁文件。
- `SourceStore`（`solaris/analyze/store.py`）负责统一读取并缓存源文件，自动扫描 `PATCH_DIR` 中针对 `unity` / `flash` / `html5` 的热修补丁（兼容遗留 `append`/`create` 与结构化主键操作 `add_missing`/`replace`/`merge`/`remove`），并在首次加载目标源文件时透明应用；分析器无需在 `patch_paths` 中声明热修补丁，单元测试可直接用 `SourceStore.from_memory(...)` 注入夹具。`PATCH_DIR/assets/` 子目录保留给 `seerapi-assets` 的二进制素材补丁，`SourceStore` 扫描时会自动忽略。
- 源数据类型从 `seer_config_parser.parsers.*` 的 TypedDict 导入，放 `TYPE_CHECKING` 块，避免运行时依赖。
- 文件即注册：`import_all_classes` 扫描包内 `BaseAnalyzer` 子类，没有登记表；执行顺序按模块名、类名排序。
- 解析失败时抛原始异常即可，调度层会补上分析器名称和位置。

完成标准：`solaris --list-analyzers` 能看到；`solaris data` 在真实 source 上跑通；`PRAGMA foreign_key_check` 无输出；旧快照在失败时不被破坏。

## 测试

```bash
uv run pytest --import-mode=importlib packages/solaris/tests
uv run ruff check packages/solaris && uv run ruff format packages/solaris
```
