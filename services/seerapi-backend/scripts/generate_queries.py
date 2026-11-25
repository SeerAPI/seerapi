"""从 models 的 API 发布声明生成后端查询样板。

在仓库根目录运行：
    uv run --package seerapi-backend python services/seerapi-backend/scripts/generate_queries.py
"""

import argparse
from collections import defaultdict
from collections.abc import Iterable, Sequence
from pathlib import Path
import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from seerapi_backend.resources import ResourceBinding


def load_bindings() -> tuple['ResourceBinding', ...]:
    """通过服务端绑定加载完整模型注册表，并沿用其转换校验。"""
    from seerapi_backend.resources import resolve_resources

    return resolve_resources()


def render_queries(bindings: Iterable['ResourceBinding']) -> str:
    """生成可复制到筛选模块的参数模型和函数，按资源路径稳定排序。"""
    imports: dict[str, set[str]] = defaultdict(set)
    symbols: dict[str, object] = {
        name: name for name in ('SelectOfScalar', 'ListQuery', 'resource_query')
    }
    blocks = []

    def reserve(name: str, owner: object) -> None:
        if name in symbols and symbols[name] is not owner:
            raise ValueError(f'生成代码的名称冲突：{name}')
        symbols[name] = owner

    for binding in sorted(bindings, key=lambda item: item.name):
        model = binding.resource.model
        source = binding.conversion.source_type
        query_name = f'{model.__name__}Query'
        function_name = f'filter_{binding.name}'
        for value in (model, source):
            reserve(value.__name__, value)
            imports[value.__module__].add(value.__name__)
        reserve(query_name, binding)
        reserve(function_name, binding)
        blocks.append(
            f'# /v2/{binding.name}\n'
            f'class {query_name}(ListQuery):\n'
            '    """业务查询参数；ids、offset、limit 继承自 ListQuery。"""\n'
            '    # TODO: 在这里添加业务查询参数。\n'
            '\n\n'
            f'@resource_query({model.__name__})\n'
            f'def {function_name}(\n'
            f'    statement: SelectOfScalar[{source.__name__}], query: {query_name}\n'
            f') -> SelectOfScalar[{source.__name__}]:\n'
            '    # TODO: 添加业务条件；ID 筛选、排序、分页和转换由路由负责。\n'
            '    return statement\n'
        )

    header = (
        '# 由 scripts/generate_queries.py 生成的查询样板，可按业务需要修改。\n'
        '# 将所需定义合入 filters.py；已有资源请更新原定义，避免重复注册。\n'
    )
    if not blocks:
        return header
    import_lines = [
        'from sqlmodel.sql.expression import SelectOfScalar',
        '',
        'from seerapi_backend.queries import ListQuery, resource_query',
    ]
    for module, names in sorted(imports.items()):
        import_lines.append(f'from {module} import (')
        import_lines.extend(f'    {name},' for name in sorted(names))
        import_lines.append(')')
    return header + '\n' + '\n'.join(import_lines) + '\n\n\n' + '\n\n'.join(blocks)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--output', type=Path, help='写入指定 UTF-8 文件；默认输出到终端'
    )
    parser.add_argument('--force', action='store_true', help='允许覆盖指定输出文件')
    args = parser.parse_args(argv)
    if args.force and args.output is None:
        parser.error('--force 必须与 --output 一起使用')

    # 复用服务端的发布和转换绑定校验，不根据类名猜测 ORM，也不扫描未发布模型。
    try:
        content = render_queries(load_bindings())
        if args.output is None:
            sys.stdout.write(content)
        else:
            with args.output.open(
                'w' if args.force else 'x', encoding='utf-8', newline='\n'
            ) as output:
                output.write(content)
    except FileExistsError:
        parser.exit(1, f'输出文件已存在：{args.output}；使用 --force 可覆盖。\n')
    except (ImportError, OSError, TypeError, ValueError) as error:
        parser.exit(1, f'生成查询样板失败：{error}\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
