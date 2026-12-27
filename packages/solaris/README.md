<div align="center">

# Solaris
~~[序外执行者（不吃香菜版）](https://www.bilibili.com/video/BV17g411b75m)~~</br>
赛尔号客户端数据整理工具

[![SeerAPI v2](https://img.shields.io/badge/SeerAPI-v2-FF5722?labelColor=3F51B5&logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSIjZmZmIj48cGF0aCBkPSJNMTAuNSAyTDEzIDkuNUwyMC41IDEyTDEzIDE0LjVMMTAuNSAyMkw4IDE0LjVMMC41IDEyTDggOS41WiIvPjxwYXRoIGQ9Ik0xOSAxLjVMMjAgNEwyMi41IDVMMjAgNkwxOSA4LjVMMTggNkwxNS41IDVMMTggNFoiLz48L3N2Zz4%3D)](https://github.com/SeerAPI/seerapi)
[![PyPI](https://img.shields.io/pypi/v/seerapi-solaris?logo=pypi&logoColor=white)](https://pypi.org/project/seerapi-solaris/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Free-Threaded](https://img.shields.io/badge/Free--Threaded-Beta-4B8BBE?logo=python&logoColor=white)](https://py-free-threading.github.io/)
[![SQLite](https://img.shields.io/badge/Snapshot-SQLite-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/v1.0/LICENSE)

</div>

## 简介

Solaris（发行名 `seerapi-solaris`）是 SeerAPI 的核心数据整理工具，读取 Flash、HTML5、Unity 及补丁配置，按 [seerapi-models](../seerapi-models/README.md) 定义的数据模型在单个事务中生成完整的 SQLite 数据快照。

> 二进制 `.bytes` 配置文件的解析已拆分为独立包 [seer-config-parser](../seer-config-parser/README.md)，本包只负责消费解析后的 JSON/XML 与补丁配置并写入数据库。

## 功能特性

- 🎮 **多平台支持**: 统一整理 Flash、HTML5、Unity 三平台与补丁配置
- 📊 **数据标准化**: 直接映射到 `seerapi-models` 的 ORM 结构并填充资源相对路径
- 🗃️ **单事务快照**: 建表、清空旧快照、写入与外键校验在同一事务中完成，失败自动回滚
- 🔧 **模块化架构**: 分析器自动发现，按资源拆分为独立模块，易于扩展
- ⚡ **命令行接口**: 提供简洁易用的 Click CLI 工具与环境变量配置

## 安装

需要 Python >= 3.11。

```bash
pip install seerapi-solaris

# 或使用 uv
uv add seerapi-solaris
```

## 使用方法

```bash
# 查看顶层帮助与版本
solaris -h
solaris -V

# 列出所有可用分析器及其依赖的源文件
solaris --list-analyzers

# 解析客户端配置并写入 SQLite 快照
solaris -w ./source data --db-url sqlite:///solaris.db --api-url https://api.seerapi.com --api-version v2

# 附带数据源与补丁源元信息
solaris -w ./source data \
  --db-url sqlite:///solaris.db \
  --api-url https://api.seerapi.com \
  --api-version v2 \
  --data-source https://github.com/SeerAPI/config-sources.git \
  --data-version main \
  --patch-source https://github.com/SeerAPI/patch-sources.git \
  --patch-version main
```

在仓库内也可以通过 `uv run solaris ...` 或 `python -m solaris ...` 运行。

## 命令参数

### 顶层选项

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `-V, --version` | — | 显示版本并退出 |
| `-w, --source-dir` | 环境变量或 `./source` | 数据源根目录 |
| `--package-name` | `solaris.analyze.analyzers` | 分析器包名，可重复指定 |
| `-l, --list-analyzers` | — | 列出可用分析器及其源文件并退出 |
| `-h, --help` | — | 显示帮助信息 |

### `data` 子命令

解析客户端配置并在单个事务中替换目标数据库中的快照：

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `-d, --db-url` | `sqlite:///solaris.db` | 目标数据库 URL，成功后替换已有快照 |
| `--api-url` | 环境变量 `SOLARIS_API_URL` | API 基础 URL（必填） |
| `--api-version` | 环境变量 `SOLARIS_API_VERSION` | API 版本（必填） |
| `--data-source` | 环境变量 `SOLARIS_DATA_SOURCE` | 数据源地址（可选） |
| `--data-version` | 环境变量 `SOLARIS_DATA_VERSION` | 数据源版本（可选） |
| `--patch-source` | 环境变量 `SOLARIS_PATCH_SOURCE` | 补丁源地址（可选） |
| `--patch-version` | 环境变量 `SOLARIS_PATCH_VERSION` | 补丁源版本（可选） |
| `--strict-patches` | `False` | 启用严格补丁校验，目标文件、路径或前置断言异常时立即失败 |

## 环境变量

所有数据源目录与快照元数据均可经由环境变量配置：

```bash
# 数据源根目录；未单独指定分类目录时自动派生 patch/html5/unity/flash 子目录
export SOLARIS_DATA_BASE_DIR="./source"

# 单独覆盖某个分类目录（无法通过命令行指定）
export SOLARIS_DATA_PATCH_DIR="./source/patch"
export SOLARIS_DATA_HTML5_DIR="./source/html5"
export SOLARIS_DATA_UNITY_DIR="./source/unity"
export SOLARIS_DATA_FLASH_DIR="./source/flash"

# API 元数据（必填项，亦可由命令行参数覆盖）
export SOLARIS_API_URL="https://api.seerapi.com"
export SOLARIS_API_VERSION="v2"

# 数据源与补丁源信息（可选）
export SOLARIS_DATA_SOURCE="https://github.com/SeerAPI/config-sources.git"
export SOLARIS_DATA_VERSION="main"
export SOLARIS_PATCH_SOURCE="https://github.com/SeerAPI/patch-sources.git"
export SOLARIS_PATCH_VERSION="main"
```

## 执行模型

`solaris data` 由 `solaris.analyze.run_all_analyzer` 驱动，在单个事务内依次完成：

1. 按 `SQLModel.metadata` 创建缺失的数据表；
2. 清空旧快照（SQLite 下启用 `PRAGMA defer_foreign_keys = ON`）；
3. 依次实例化并运行所有分析器，各分析器仅调用 `session.add` / `session.add_all` 写入 ORM 记录；
4. 对新增记录调用 `populate_asset_paths` 填充二进制资源相对路径；
5. 写入快照元数据 `ApiMetadataORM` 并执行 `flush`；
6. 执行 `PRAGMA foreign_key_check` 校验全库外键完整性。

任意分析器出错或存在无效外键时，事务整体回滚，既有快照不会被破坏。

## 扩展开发

在 `solaris/analyze/analyzers/` 下创建模块并继承 `BaseDataSourceAnalyzer`（或 `BaseAnalyzer`），无需手动注册表，`solaris` 会自动扫描包内子类：

```python
from sqlmodel import Session

from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig


class ExampleAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(unity_paths=('example.json',))

    def analyze(self, session: Session) -> None:
        data = self._get_data('unity', 'example.json')
        session.add_all(...)
```

如果需要使用 `seer-config-parser` 提供的 `TypedDict` 类型注解，请放在 `if TYPE_CHECKING:` 块中，以保持 `solaris` 运行时不依赖解析器包。

## 项目结构

```text
packages/solaris/
├── solaris/
│   ├── analyze/
│   │   ├── analyzers/    # 各资源分析器
│   │   ├── base.py       # BaseAnalyzer / BaseDataSourceAnalyzer / DataImportConfig
│   │   ├── effects.py    # 共享 EID 效果构建
│   │   ├── settings.py   # 数据源目录与元数据配置
│   │   ├── store.py      # SourceStore 统一数据源仓储与透明补丁引擎
│   │   └── __init__.py   # run_all_analyzer 事务调度
│   ├── cli/              # Click CLI 入口
│   ├── settings.py       # 环境变量配置基类
│   ├── typing.py         # 类型定义
│   └── utils.py          # 工具函数
├── tests/                # 单元测试与集成测试
└── pyproject.toml
```

## 许可证

本项目基于 [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE) 发布（源码可用，非 OSI 开源）。
