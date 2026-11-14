from collections.abc import Sequence
from pathlib import Path

import click

from seer_config_parser import (
    __package_name__,
    filter_parser_classes,
    import_parser_classes,
    run_all_parser,
)
from seer_config_parser.base import BaseParser, parsed_config_filename


def format_parsers(parser_classes: Sequence[type[BaseParser]]) -> str:
    """"""
    source_filenames: list[str] = []
    parsed_filenames: list[str] = []
    module_names: list[str] = []

    for parser_class in parser_classes:
        source_filenames.append(parser_class.source_config_filename())
        parsed_filenames.append(
            parsed_config_filename(parser_class.source_config_filename())
        )
        module_names.append(parser_class.__module__)

    string = f'找到 {len(parser_classes)} 个 parser:\n'
    max_source_len = max(
        map(len, source_filenames), default=0
    )  # 对齐source_config_filename
    max_parsed_len = max(map(len, parsed_filenames), default=0)  # 对齐输出文件名
    for source_filename, parsed_filename, module_name in zip(
        source_filenames,
        parsed_filenames,
        module_names,
    ):
        string += '\n'.join(
            [
                f'{source_filename.ljust(max_source_len)} -> '
                f'{parsed_filename.ljust(max_parsed_len)}'
                f'    {module_name}\n'
            ]
        )
    return string


@click.command(
    name='seer-config-parser',
    context_settings={'help_option_names': ['-h', '--help']},
)
@click.version_option(
    None,
    '-V',
    '--version',
    package_name=__package_name__,
    prog_name='seer-config-parser',
)
@click.option(
    '--source-dir',
    type=click.Path(
        exists=True,
        dir_okay=True,
        file_okay=False,
        path_type=Path,
    ),
    default='source',
)
@click.option(
    '--output-dir',
    type=click.Path(
        exists=False,
        dir_okay=True,
        file_okay=False,
        path_type=Path,
    ),
    default='output',
)
@click.option(
    '--package-name',
    type=str,
    multiple=True,
    default=('seer_config_parser.parsers',),
    show_default=True,
    help='解析器所在的包名',
)
@click.option('-l', '--list-parsers', is_flag=True, help='输出解析器信息')
@click.option(
    '-p',
    '--parser',
    'parser_names',
    type=str,
    multiple=True,
    help='指定要运行的解析器源文件名（可指定多个），如 -p monsters.bytes -p moves',
)
def main(
    source_dir: Path,
    output_dir: Path,
    package_name: tuple[str, ...],
    list_parsers: bool,
    parser_names: tuple[str, ...],
) -> None:
    """批量解析赛尔号 Unity 端二进制数据"""

    # 重复的包会让同一个 parser 被导入并执行多次
    parser_classes = []
    seen_parsers: set[type[BaseParser]] = set()
    for name in package_name:
        for parser_class in import_parser_classes(name):
            if parser_class not in seen_parsers:
                seen_parsers.add(parser_class)
                parser_classes.append(parser_class)

    if parser_names:
        parser_classes, not_found = filter_parser_classes(parser_classes, parser_names)
        if not_found:
            click.echo(f'未找到以下解析器: {", ".join(sorted(not_found))}', err=True)

    if list_parsers:
        click.echo(format_parsers(parser_classes))
        return

    if not parser_classes:
        click.echo('没有匹配的解析器', err=True)
        return

    run_all_parser(parser_classes, source_dir, output_dir)
