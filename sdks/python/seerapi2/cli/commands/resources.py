"""CLI 命令：离线列出全部可用 API 资源及其筛选字段。"""

import click

from seerapi2._generated import RESOURCE_REGISTRY
from seerapi2.cli.context import CliContext
from seerapi2.cli.output import write_json


@click.command('resources')
@click.pass_obj
def resources_cmd(ctx: CliContext) -> None:
    """List all available API resources and their supported filters."""
    items = [
        {
            'name': meta.name,
            'summary': meta.summary,
            'group': meta.group,
            'description': meta.description,
            'model': meta.model.__name__ if meta.model is not None else None,
            'supports_get': meta.has_get_by_id,
            'supports_list': meta.list_path is not None,
            'filters': [
                param.name
                for param in meta.list_params
                if param.name not in {'order', 'offset', 'limit'}
            ],
            'assets': [asset.attr_name for asset in meta.assets],
        }
        for _, meta in sorted(RESOURCE_REGISTRY.items())
    ]
    write_json(items, pretty=ctx.pretty)
