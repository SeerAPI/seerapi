"""SeerAPI CLI 主入口。"""

import click

from seerapi2 import DEFAULT_BASE_URL
from seerapi2.cli.commands.asset import asset_group
from seerapi2.cli.commands.describe import describe_cmd
from seerapi2.cli.commands.get import get_cmd
from seerapi2.cli.commands.list_cmd import list_cmd
from seerapi2.cli.commands.metadata import metadata_cmd
from seerapi2.cli.commands.resources import resources_cmd
from seerapi2.cli.context import CliContext
from seerapi_models.core.assets import AssetPlatform


@click.group(
    invoke_without_command=True,
    context_settings={'help_option_names': ['-h', '--help']},
)
@click.option(
    '--base-url',
    default=DEFAULT_BASE_URL,
    envvar='SEERAPI_BASE_URL',
    show_default=True,
    help='SeerAPI V2 base URL.',
)
@click.option(
    '--unity-asset-url',
    default=None,
    envvar='SEERAPI_UNITY_ASSET_BASE_URL',
    help='Unity binary asset base URL override.',
)
@click.option(
    '--flash-asset-url',
    default=None,
    envvar='SEERAPI_FLASH_ASSET_BASE_URL',
    help='Flash binary asset base URL override.',
)
@click.option(
    '--html5-asset-url',
    default=None,
    envvar='SEERAPI_HTML5_ASSET_BASE_URL',
    help='HTML5 binary asset base URL override.',
)
@click.option(
    '--no-cache',
    is_flag=True,
    default=False,
    help='Disable HTTP caching.',
)
@click.option(
    '--pretty',
    is_flag=True,
    default=False,
    help='Pretty-print JSON output.',
)
@click.version_option(
    None,
    '-V',
    '--version',
    package_name='seerapi2',
    prog_name='seerapi2',
)
@click.pass_context
def cli_main(
    ctx: click.Context,
    base_url: str,
    unity_asset_url: str | None,
    flash_asset_url: str | None,
    html5_asset_url: str | None,
    no_cache: bool,
    pretty: bool,
) -> None:
    """SeerAPI V2 command-line client."""
    if not isinstance(ctx.obj, CliContext):
        asset_urls: dict[AssetPlatform, str] = {}
        if unity_asset_url is not None:
            asset_urls['unity'] = unity_asset_url
        if flash_asset_url is not None:
            asset_urls['flash'] = flash_asset_url
        if html5_asset_url is not None:
            asset_urls['html5'] = html5_asset_url
        ctx.obj = CliContext(
            base_url=base_url,
            asset_base_urls=asset_urls,
            cache=not no_cache,
            pretty=pretty,
        )
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


cli_main.add_command(metadata_cmd)
cli_main.add_command(resources_cmd)
cli_main.add_command(describe_cmd)
cli_main.add_command(get_cmd)
cli_main.add_command(list_cmd)
cli_main.add_command(asset_group)
