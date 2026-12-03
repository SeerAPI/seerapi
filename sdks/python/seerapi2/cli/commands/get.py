"""CLI 命令：按 ID 获取单条资源详情。"""

import click

from seerapi2 import APIStatusError, SeerAPIError
from seerapi2.cli.context import CliContext
from seerapi2.cli.output import dump_model_item, write_error, write_json
from seerapi2.cli.runner import run_async, with_client
from seerapi2.cli.validation import get_resource_meta, unknown_resource_error


@click.command('get')
@click.argument('resource')
@click.argument('id', type=int)
@click.option(
    '--fields',
    default=None,
    help='Comma-separated fields to include in the output.',
)
@click.option(
    '--with-asset-urls',
    is_flag=True,
    default=False,
    help='Include resolved asset URLs under _asset_urls.',
)
@click.pass_obj
def get_cmd(
    ctx: CliContext,
    resource: str,
    id: int,
    fields: str | None,
    with_asset_urls: bool,
) -> None:
    """Get a single resource by ID."""
    meta = get_resource_meta(resource)
    if meta is None:
        write_error(unknown_resource_error(resource), exit_code=2)
    if not meta.has_get_by_id:
        write_error(
            {
                'error': 'resource does not support get by ID',
                'resource': resource,
                'hint': f'use seerapi2 {resource}' if resource == 'metadata' else '',
            },
            exit_code=2,
        )

    field_list = [f.strip() for f in fields.split(',') if f.strip()] if fields else None

    async def _get(client):
        sub = client.get_resource(resource)
        return await sub.get(id)

    try:
        model = run_async(with_client(ctx, _get))
    except APIStatusError as exc:
        write_error(
            {
                'error': str(exc),
                'status': exc.status_code,
                'url': exc.url,
                'detail': exc.detail,
            }
        )
    except SeerAPIError as exc:
        write_error({'error': str(exc)})

    data = dump_model_item(model, fields=field_list, with_asset_urls=with_asset_urls)
    write_json(data, pretty=ctx.pretty)
