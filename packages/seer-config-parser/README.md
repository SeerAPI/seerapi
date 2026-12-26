# seer-config-parser

[![SeerAPI v2](https://img.shields.io/badge/SeerAPI-v2-FF5722?labelColor=3F51B5&logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSIjZmZmIj48cGF0aCBkPSJNMTAuNSAyTDEzIDkuNUwyMC41IDEyTDEzIDE0LjVMMTAuNSAyMkw4IDE0LjVMMC41IDEyTDggOS41WiIvPjxwYXRoIGQ9Ik0xOSAxLjVMMjAgNEwyMi41IDVMMjAgNkwxOSA4LjVMMTggNkwxNS41IDVMMTggNFoiLz48L3N2Zz4%3D)](https://github.com/SeerAPI/seerapi)
[![PyPI](https://img.shields.io/pypi/v/seer-config-parser?logo=pypi&logoColor=white)](https://pypi.org/project/seer-config-parser/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Free-Threaded](https://img.shields.io/badge/Free--Threaded-Beta-4B8BBE?logo=python&logoColor=white)](https://py-free-threading.github.io/)
[![Versioning](https://img.shields.io/badge/Versioning-CalVer-4B8BBE)](https://calver.org/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/v1.0/LICENSE)

赛尔号 Unity 客户端二进制配置解析器，提供解析结果的 TypedDict 类型定义。
本包独立于 Solaris，运行时仅依赖 Click。

## 安装与使用

需要 Python >= 3.11。

```bash
pip install seer-config-parser
seer-config-parser --help
seer-config-parser --version
seer-config-parser --source-dir ./bytes --output-dir ./source/unity
seer-config-parser --source-dir ./bytes --list-parsers
seer-config-parser --source-dir ./bytes --output-dir ./source/unity -p monsters -p moves.bytes
seer-config-parser --source-dir ./bytes --package-name my_package.parsers
```

也可以使用 `python -m seer_config_parser` 或在仓库内使用 `uv run seer-config-parser`。
输出目录不存在时会自动创建。

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--source-dir` | `source` | 二进制配置目录，必须存在 |
| `--output-dir` | `output` | JSON 输出目录 |
| `--package-name` | `seer_config_parser.parsers` | 解析器包或模块，可重复指定 |
| `-p, --parser` | 全部 | 按源文件名筛选，扩展名可省略，可重复指定 |
| `-l, --list-parsers` | — | 列出匹配的解析器并退出 |

## Python 接口

```python
from pathlib import Path

from seer_config_parser import import_parser_classes, run_all_parser

parsers = import_parser_classes()
run_all_parser(parsers, Path('bytes'), Path('source/unity'))
```

自定义解析器继承 `seer_config_parser.base.BaseParser`，实现源文件名
和 `parse()` 方法。二进制读取工具位于 `seer_config_parser.bytes_reader`。
旧的 `solaris.parse.*` 导入路径统一替换为 `seer_config_parser.*`。

仅引用结果类型时：

```python
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from seer_config_parser.parsers.monsters import MonsterItem


def monster_name(monster: MonsterItem) -> str:
    return monster['def_name']
```

## 版本与发布

使用精度到日的 CalVer：`YYYY.M.D`，例如 `2026.12.17`。月份和日期不补零。
版本代表发布日期，与 Solaris、SDK 和数据模型的版本独立。

发布时更新本包 `pyproject.toml` 的 `project.version` 并刷新根目录 `uv.lock`，
使用独立标签 `seer-config-parser/v2026.12.17` 触发 Python 发布流程。
仓库的统一 `v*` 标签不发布本包，统一 SemVer 升级脚本也不修改本包版本。
同一天的改动合并为同一个日版本，不重复上传已发布版本。

## 许可证

[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)（源码可用，非 OSI 开源）

