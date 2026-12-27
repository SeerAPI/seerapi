from pathlib import Path
from typing import TypeVar

import click

import solaris
from solaris.analyze import import_analyzer_classes, run_all_analyzer
from solaris.analyze.base import (
    BaseAnalyzer,
    DataImportConfig,
    DataSourceDirSettings,
)
from solaris.analyze.settings import ApiMetadataSettings
from solaris.settings import BaseSettings, CreateSettingsError

TSettings = TypeVar('TSettings', bound=BaseSettings)


def create_settings(
    ctx: click.Context,
    settings_class: type[TSettings],
    *,
    msg_maps: dict[str, str] | None = None,
    **init_kwargs,
) -> TSettings:
    try:
        settings = settings_class.create_settings(
            msg_maps=msg_maps,
            **init_kwargs,
        )
    except CreateSettingsError as e:
        ctx.fail('\n    ' + e.message.replace('\n', '\n    '))

    return settings


@click.group(
    name='solaris',
    invoke_without_command=True,
    context_settings={'help_option_names': ['-h', '--help']},
)
@click.version_option(
    None, '-V', '--version', package_name=solaris.__package_name__, prog_name='solaris'
)
@click.option(
    '-w',
    '--source-dir',
    type=click.Path(file_okay=False, dir_okay=True, exists=True, path_type=Path),
    default=None,
    help='数据源目录，如果未指定，则尝试使用环境变量 SOLARIS_DATA_BASE_DIR 的值，'
    '如果均不存在，则使用./source 目录',
)
@click.option(
    '--package-name',
    type=str,
    multiple=True,
    default=('solaris.analyze.analyzers',),
    show_default=True,
    help='要导入的分析器包名',
)
@click.option(
    '-l',
    '--list-analyzers',
    is_flag=True,
    help='输出分析器信息并退出',
)
@click.pass_context
def analyze(
    ctx: click.Context,
    source_dir: Path | None,
    list_analyzers: bool,
    package_name: tuple[str, ...],
) -> None:
    """解析赛尔号客户端数据并写入数据库。"""

    if ctx.invoked_subcommand is None and not list_analyzers:
        click.echo(ctx.get_help())
        return

    ctx.ensure_object(dict)
    settings = (
        DataSourceDirSettings(BASE_DIR=source_dir)
        if source_dir
        else DataSourceDirSettings()
    )
    DataImportConfig.set_source_dir(settings)
    ctx.obj['source_dir_settings'] = settings
    # 同时指定父包与子包时，每个分析器只执行一次。
    analyzer_classes: list[type[BaseAnalyzer]] = []
    seen_analyzers: set[type[BaseAnalyzer]] = set()
    for name in package_name:
        for analyzer_class in import_analyzer_classes(name):
            if analyzer_class not in seen_analyzers:
                seen_analyzers.add(analyzer_class)
                analyzer_classes.append(analyzer_class)

    ctx.obj['analyzer_classes'] = analyzer_classes

    if list_analyzers:
        string = f'找到 {len(analyzer_classes)} 个分析器:\n'
        string += '\n'.join(
            analyzer_class.get_list_info(settings)
            for analyzer_class in analyzer_classes
        )
        click.echo(string)
        ctx.exit()


@analyze.command(name='data')
@click.option(
    '-d',
    '--db-url',
    default='sqlite:///solaris.db',
    show_default=True,
    help='写入完整数据快照的数据库 URL，成功后替换已有数据。',
)
@click.option(
    '--api-url', default=None, help='API 基础 URL，可通过 SOLARIS_API_URL 设置。'
)
@click.option(
    '--api-version', default=None, help='API 版本，可通过 SOLARIS_API_VERSION 设置。'
)
@click.option(
    '--data-source',
    default=None,
    help='数据源（git 仓库地址或 URL），可通过 SOLARIS_DATA_SOURCE 设置。',
)
@click.option(
    '--data-version',
    default=None,
    help='数据源版本，可通过 SOLARIS_DATA_VERSION 设置。',
)
@click.option(
    '--patch-source',
    default=None,
    help='补丁源（git 仓库地址或 URL），可通过 SOLARIS_PATCH_SOURCE 设置。',
)
@click.option(
    '--patch-version',
    default=None,
    help='补丁源版本，可通过 SOLARIS_PATCH_VERSION 设置。',
)
@click.option(
    '--strict-patches',
    is_flag=True,
    default=False,
    help='启用严格补丁校验，目标文件、路径或前置断言异常时立即失败。',
)
@click.pass_context
def run_command(
    ctx: click.Context,
    db_url: str,
    api_url: str | None,
    api_version: str | None,
    data_source: str | None,
    data_version: str | None,
    patch_source: str | None,
    patch_version: str | None,
    strict_patches: bool,
) -> None:
    """解析客户端配置并在一个事务中写入数据库。"""
    metadata = create_settings(
        ctx,
        ApiMetadataSettings,
        msg_maps={
            'api_url': '请使用 --api-url 或环境变量 SOLARIS_API_URL 指定 API URL',
            'api_version': '请使用 --api-version 或环境变量 SOLARIS_API_VERSION 指定 API 版本',
        },
        api_url=api_url,
        api_version=api_version,
        data_source=data_source,
        data_version=data_version,
        patch_source=patch_source,
        patch_version=patch_version,
        generator_name=solaris.__name__,
        generator_version=solaris.__version__,
    )
    run_all_analyzer(
        ctx.obj['analyzer_classes'],
        db_url=db_url,
        metadata=metadata,
        source_dir_settings=ctx.obj['source_dir_settings'],
        strict_patches=strict_patches,
    )
    click.echo('数据已写入数据库')
