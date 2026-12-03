"""CLI JSON 输出与字段投影工具。"""

import json
import sys
from typing import Any, NoReturn

import click

from seerapi2._runtime.bound import BoundModel


def write_json(data: Any, *, pretty: bool = False) -> None:
    if pretty:
        click.echo(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        click.echo(json.dumps(data, ensure_ascii=False, separators=(',', ':')))


def write_error(error: dict[str, Any], *, exit_code: int = 1) -> NoReturn:
    click.echo(json.dumps(error, ensure_ascii=False, separators=(',', ':')), err=True)
    sys.exit(exit_code)


def project_fields(data: dict[str, Any], fields: list[str] | None) -> dict[str, Any]:
    if not fields:
        return data
    return {key: data[key] for key in fields if key in data}


def dump_model_item(
    item: Any,
    *,
    fields: list[str] | None = None,
    with_asset_urls: bool = False,
) -> dict[str, Any]:
    raw = item.model_dump(mode='json')
    projected = project_fields(raw, fields)
    if with_asset_urls and isinstance(item, BoundModel) and hasattr(item, 'assets'):
        projected['_asset_urls'] = item.assets.urls()
    return projected


def filter_schema_fields(
    schema: dict[str, Any], fields: list[str] | None
) -> dict[str, Any]:
    if not fields:
        return schema

    filtered = dict(schema)
    properties = schema.get('properties')
    if isinstance(properties, dict):
        filtered['properties'] = {
            key: value for key, value in properties.items() if key in fields
        }
        required = schema.get('required')
        if isinstance(required, list):
            filtered['required'] = [key for key in required if key in fields]
        return filtered

    all_of = schema.get('allOf')
    if isinstance(all_of, list):
        filtered['allOf'] = [
            filter_schema_fields(item, fields)
            if isinstance(item, dict) and 'properties' in item
            else item
            for item in all_of
        ]
    return filtered
