# seer-config-parser

`seer_config_parser`（发行名 `seer-config-parser`）：赛尔号 Unity 客户端 `.bytes` 二进制配置解析器，V2 从 `solaris` 拆出。只依赖 `click`，产出 JSON 文件 + TypedDict 结果类型。

## 阶段：V2 新增包，独立 CalVer 发布线

- 独立版本线与标签：CalVer `YYYY.M.D`，标签 `seer-config-parser/vYYYY.M.D`；根仓库的 `v*` 标签**不会**发布本包。
- 当前版本为 `2026.12.25`（已打标签 `seer-config-parser/v2026.12.25`，此前为 `seer-config-parser/v2026.12.18`；实时版本见 [pyproject.toml](pyproject.toml)）。

发布由维护者人工决定，见根 [AGENTS.md](../../AGENTS.md)。

## 命令

```bash
seer-config-parser --help
seer-config-parser --version
seer-config-parser --source-dir ./bytes --output-dir ./source/unity
seer-config-parser --source-dir ./bytes --output-dir ./source/unity -p monsters -p moves.bytes
seer-config-parser --list-parsers
seer-config-parser --package-name my_package.parsers
```

也可在包内用 `python -m seer_config_parser`。`-p/--parser` 支持带或不带扩展名；`--package-name` 可重复，默认 `seer_config_parser.parsers`。

## 工作契约

每个解析器继承 `BaseParser[T]`，实现两个方法：

```python
class MonstersParser(BaseParser[MonstersConfig]):
    @classmethod
    def source_config_filename(cls) -> str: return 'monsters.bytes'
    def parse(self, data: bytes) -> MonstersConfig: ...
```

**输出文件名固定由源文件名推导，解析器不能自定义**：只把扩展名换成 `.json`，主文件名
（不含扩展名部分）必须与源文件名完全一致。`monsters.bytes` → `monsters.json`，
`Activity_TimeUpdateConfig.bytes` → `Activity_TimeUpdateConfig.json`。

- 基类没有 `parsed_config_filename`；子类一旦定义同名方法，类创建时直接抛 `TypeError`。
- 唯一推导入口是 `seer_config_parser.base.parsed_config_filename()`，不要另写命名逻辑。
- 输出名不可调，因此重命名只能改 `source_config_filename`，而它必须等于客户端配置文件名；
  挪不动时就接受输出名，不要为“好看”加映射层。

`run_all_parser` 的执行顺序与失败语义（改行为前先确认）：

1. `chdir(source_dir)`，逐个读取并解析；源文件缺失只告警并跳过该解析器。
2. 任一解析器抛异常 → 汇总成 `ParserExecutionError`（含 parser 文件与行号），**不写出任何结果**。
3. 全部成功后才 `chdir(output_dir)` 并写 JSON，输出目录自动创建。

`import_parser_classes` 用 `pkgutil` 递归发现子类；不同解析器的源文件主名重复（输出文件名
随之重复）时只告警，后者覆盖前者，命名时避免冲突。

## 解析器约定

- 文件放在 `seer_config_parser/parsers/`（或子包），一个源文件一个模块，文件名与源配置同名。
- 类名 `XxxParser`；对外结果类型 `XxxConfig`，内部结构用 `_Xxx` 前缀。
- 字段名、类型与读取顺序严格对应反编译的 C# 类；读取统一用 `BytesReader` 的 C# 风格别名（`ReadSignedInt()`、`ReadUTFBytesWithLength()` 等），便于与 C# 对照。
- TypedDict 与 C# 字段一一对应；可选字段用 `| None`，条件字段按 C# 的开关位读写。
- 不在这里捕获异常，交给调度层汇总。

## 新增解析器

1. 在 `parsers/` 新建模块，定义结果 TypedDict（`XxxConfig`）。
2. 写 `XxxParser`，两个方法齐全（`source_config_filename`、`parse`），不要写
   `parsed_config_filename`，读取顺序与 C# 一致。
3. 用真实 bytes 验证：`uv run seer-config-parser --source-dir <bytes> --output-dir <out> -p <source-name>`。
4. 在 `tests/` 加最小样本或结构断言；跑 ruff。

完成标准：`--list-parsers` 能看到该解析器；单个 `-p` 运行生成 JSON；全量运行无 `ParserExecutionError`；输出文件名（源文件主名 + `.json`）不与现有解析器冲突。

## 测试

```bash
# 从仓库根运行：
uv run pytest packages/seer-config-parser/tests
uv run ruff check packages/seer-config-parser
```
