"""CLI 命令：二进制资源 URL 解析与下载。"""

from pathlib import Path
from typing import cast

import click

from seerapi2 import APIStatusError, SeerAPIError
from seerapi2.cli.context import CliContext
from seerapi2.cli.output import write_error, write_json
from seerapi2.cli.runner import run_async, with_client
from seerapi_models.core.assets import AssetPlatform


@click.group('asset')
def asset_group() -> None:
    """Resolve and download binary assets."""


@asset_group.command('url')
@click.argument('path')
@click.option(
    '--platform',
    type=click.Choice(['unity', 'flash', 'html5'], case_sensitive=False),
    default='unity',
    show_default=True,
    help='Asset platform.',
)
@click.pass_obj
def asset_url_cmd(ctx: CliContext, path: str, platform: str) -> None:
    """Resolve a relative asset path into a full URL."""
    plat = cast(AssetPlatform, platform.lower())
    client = ctx.create_client()
    try:
        resolved = client.assets.url(path, platform=plat)
    except ValueError as exc:
        write_error({'error': str(exc)}, exit_code=2)
    write_json({'path': path, 'platform': plat, 'url': resolved}, pretty=ctx.pretty)


@asset_group.command('download')
@click.argument('path')
@click.option(
    '-o',
    '--output',
    'output_path',
    type=click.Path(dir_okay=False, path_type=Path),
    required=True,
    help='Destination file path.',
)
@click.option(
    '--platform',
    type=click.Choice(['unity', 'flash', 'html5'], case_sensitive=False),
    default='unity',
    show_default=True,
    help='Asset platform.',
)
@click.pass_obj
def asset_download_cmd(
    ctx: CliContext,
    path: str,
    output_path: Path,
    platform: str,
) -> None:
    """Download a binary asset to disk."""
    plat = cast(AssetPlatform, platform.lower())

    async def _download(client):
        url = client.assets.url(path, platform=plat)
        saved = await client.assets.download(path, output_path, platform=plat)
        return {
            'path': path,
            'platform': plat,
            'url': url,
            'saved_to': str(saved),
            'size': saved.stat().st_size,
        }

    try:
        payload = run_async(with_client(ctx, _download))
    except APIStatusError as exc:
        write_error(
            {
                'error': str(exc),
                'status': exc.status_code,
                'url': exc.url,
                'detail': exc.detail,
            }
        )
    except (SeerAPIError, ValueError) as exc:
        write_error({'error': str(exc)})

    write_json(payload, pretty=ctx.pretty)
