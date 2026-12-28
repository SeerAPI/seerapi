"""CLI 命令：离线查看资源 JSON Schema、查询参数与二进制资源定义。"""

import click

from seerapi2.cli.context import CliContext
from seerapi2.cli.output import filter_schema_fields, write_error, write_json
from seerapi2.cli.validation import get_resource_meta, unknown_resource_error


@click.command('describe')
@click.argument('resource')
@click.option(
    '--fields',
    default=None,
    help='Comma-separated top-level schema fields to include.',
)
@click.pass_obj
def describe_cmd(
    ctx: CliContext,
    resource: str,
    fields: str | None,
) -> None:
    """Show offline JSON Schema, query filters, and asset fields for a resource."""
    meta = get_resource_meta(resource)
    if meta is None:
        write_error(unknown_resource_error(resource), exit_code=2)

    field_list = [f.strip() for f in fields.split(',') if f.strip()] if fields else None
    schema = meta.model.model_json_schema() if meta.model is not None else {}

    payload = {
        'resource': meta.name,
        'summary': meta.summary,
        'group': meta.group,
        'description': meta.description,
        'model': meta.model.__name__ if meta.model is not None else None,
        'operations': {
            'get': meta.get_path is not None,
            'get_by_id': meta.has_get_by_id,
            'list': meta.list_path is not None,
        },
        'filters': [
            {
                'name': param.name,
                'type': param.cli_type,
                'default': param.default,
                'description': param.description,
                'constraints': dict(param.constraints),
                **(
                    {'enum': list(param.enum_values)}
                    if param.enum_values is not None
                    else {}
                ),
            }
            for param in meta.list_params
        ],
        'assets': [
            {
                'name': asset.attr_name,
                'field': asset.field_name,
                'platform': asset.platform,
                'multiple': asset.multiple,
                'url_field': asset.url_field,
                'description': asset.description,
            }
            for asset in meta.assets
        ],
        'schema': filter_schema_fields(schema, field_list),
    }
    write_json(payload, pretty=ctx.pretty)
