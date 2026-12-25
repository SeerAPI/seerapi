"""CLI 命令：查询资源列表（支持全量 V2 业务筛选与分页）。"""

import click

from seerapi2 import APIStatusError, SeerAPIError
from seerapi2.cli.context import CliContext
from seerapi2.cli.output import dump_model_item, write_error, write_json
from seerapi2.cli.runner import run_async, with_client
from seerapi2.cli.validation import (
    FilterParseError,
    get_resource_meta,
    parse_filters,
    parse_ids_option,
    unknown_resource_error,
)


@click.command('list')
@click.argument('resource')
@click.option(
    '--ids',
    'raw_ids',
    default=None,
    help='Comma-separated resource IDs (e.g. --ids 1,2,3).',
)
@click.option(
    '--order',
    type=click.Choice(['asc', 'desc'], case_sensitive=False),
    default='asc',
    show_default=True,
    help='Sort direction by resource ID.',
)
@click.option('--offset', default=0, type=int, show_default=True)
@click.option('--limit', default=20, type=int, show_default=True)
@click.option(
    '-f',
    '--filter',
    'raw_filters',
    multiple=True,
    help='Resource-specific filter in key=value form (repeatable).',
)
@click.option(
    '--all',
    'fetch_all',
    is_flag=True,
    default=False,
    help='Auto-paginate through all matching results (bounded by --max-items if set).',
)
@click.option(
    '--max-items',
    default=None,
    type=int,
    help='Maximum items to emit when --all is enabled.',
)
@click.option(
    '--fields',
    default=None,
    help='Comma-separated fields to include for each item.',
)
@click.option(
    '--with-asset-urls',
    is_flag=True,
    default=False,
    help='Include resolved asset URLs under _asset_urls for each item.',
)
@click.pass_obj
def list_cmd(
    ctx: CliContext,
    resource: str,
    raw_ids: str | None,
    order: str,
    offset: int,
    limit: int,
    raw_filters: tuple[str, ...],
    fetch_all: bool,
    max_items: int | None,
    fields: str | None,
    with_asset_urls: bool,
) -> None:
    """List resources with V2 business filters and pagination."""
    meta = get_resource_meta(resource)
    if meta is None:
        write_error(unknown_resource_error(resource), exit_code=2)
    if meta.list_path is None:
        write_error(
            {
                'error': 'resource does not support list',
                'resource': resource,
            },
            exit_code=2,
        )

    try:
        filter_kwargs = parse_filters(meta, raw_filters)
        ids = parse_ids_option(raw_ids)
    except FilterParseError as exc:
        write_error(exc.payload, exit_code=2)

    if ids is not None:
        if 'ids' in filter_kwargs:
            filter_kwargs['ids'] = [*filter_kwargs['ids'], *ids]
        else:
            filter_kwargs['ids'] = ids

    if any(param.name == 'order' for param in meta.list_params):
        filter_kwargs['order'] = order.lower()

    field_list = [f.strip() for f in fields.split(',') if f.strip()] if fields else None

    async def _list(client):
        sub = client.get_resource(resource)
        if fetch_all:
            items = []
            async for item in sub.iter(**filter_kwargs, start_offset=offset):
                items.append(
                    dump_model_item(
                        item,
                        fields=field_list,
                        with_asset_urls=with_asset_urls,
                    )
                )
                if max_items is not None and len(items) >= max_items:
                    break
            return items

        page = await sub.list(**filter_kwargs, offset=offset, limit=limit)
        return {
            'total': page.total,
            'offset': page.offset,
            'limit': page.limit,
            'items': [
                dump_model_item(
                    item,
                    fields=field_list,
                    with_asset_urls=with_asset_urls,
                )
                for item in page.items
            ],
        }

    try:
        payload = run_async(with_client(ctx, _list))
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
