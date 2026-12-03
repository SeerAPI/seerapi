"""CLI 命令：获取 API 快照元数据。"""

import click

from seerapi2 import APIStatusError, SeerAPIError
from seerapi2.cli.context import CliContext
from seerapi2.cli.output import project_fields, write_error, write_json
from seerapi2.cli.runner import run_async, with_client


@click.command('metadata')
@click.option(
    '--fields',
    default=None,
    help='Comma-separated fields to include in the output.',
)
@click.pass_obj
def metadata_cmd(ctx: CliContext, fields: str | None) -> None:
    """Get API snapshot metadata."""
    field_list = [f.strip() for f in fields.split(',') if f.strip()] if fields else None

    async def _fetch(client):
        return await client.metadata.get()

    try:
        meta = run_async(with_client(ctx, _fetch))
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

    data = project_fields(meta.model_dump(mode='json'), field_list)
    write_json(data, pretty=ctx.pretty)
