"""基于 _generated._registry 的离线资源名与筛选参数校验。"""

from datetime import datetime
from difflib import get_close_matches
from typing import Any

from seerapi2._generated import RESOURCE_REGISTRY, ParamMeta, ResourceMeta


class FilterParseError(ValueError):
    """CLI 筛选参数解析错误，携带结构化 stderr 详情。"""

    def __init__(self, payload: dict[str, Any]) -> None:
        super().__init__(str(payload.get('error', 'invalid filter')))
        self.payload = payload


def get_resource_meta(name: str) -> ResourceMeta | None:
    return RESOURCE_REGISTRY.get(name)


def unknown_resource_error(resource: str) -> dict[str, Any]:
    matches = get_close_matches(resource, sorted(RESOURCE_REGISTRY), n=5, cutoff=0.5)
    payload: dict[str, Any] = {
        'error': 'unknown resource',
        'resource': resource,
        'hint': 'run seerapi2 resources',
    }
    if matches:
        payload['did_you_mean'] = matches
    return payload


def _parse_bool(raw: str, key: str) -> bool:
    lowered = raw.strip().lower()
    if lowered in {'true', '1', 'yes'}:
        return True
    if lowered in {'false', '0', 'no'}:
        return False
    raise FilterParseError(
        {
            'error': 'invalid boolean filter value',
            'filter': key,
            'value': raw,
            'expected': 'true/false',
        }
    )


def _coerce_value(meta: ParamMeta, raw: str) -> Any:
    cli_type = meta.cli_type
    if cli_type == 'int':
        try:
            return int(raw)
        except ValueError as exc:
            raise FilterParseError(
                {
                    'error': 'invalid integer filter value',
                    'filter': meta.name,
                    'value': raw,
                }
            ) from exc
    if cli_type == 'float':
        try:
            return float(raw)
        except ValueError as exc:
            raise FilterParseError(
                {
                    'error': 'invalid float filter value',
                    'filter': meta.name,
                    'value': raw,
                }
            ) from exc
    if cli_type == 'bool':
        return _parse_bool(raw, meta.name)
    if cli_type == 'list[int]':
        parts = [part.strip() for part in raw.split(',') if part.strip()]
        try:
            return [int(part) for part in parts]
        except ValueError as exc:
            raise FilterParseError(
                {
                    'error': 'invalid integer list filter value',
                    'filter': meta.name,
                    'value': raw,
                }
            ) from exc
    if cli_type == 'enum':
        if meta.enum_values is not None and raw not in meta.enum_values:
            # 尝试整数枚举匹配
            try:
                int_val = int(raw)
            except ValueError:
                int_val = None
            if int_val is not None and int_val in meta.enum_values:
                return int_val
            raise FilterParseError(
                {
                    'error': 'invalid enum filter value',
                    'filter': meta.name,
                    'value': raw,
                    'allowed': list(meta.enum_values),
                }
            )
        return raw
    if cli_type == 'datetime':
        normalized = raw.replace('Z', '+00:00') if raw.endswith('Z') else raw
        try:
            dt = datetime.fromisoformat(normalized)
        except ValueError as exc:
            raise FilterParseError(
                {
                    'error': 'invalid ISO 8601 datetime filter value',
                    'filter': meta.name,
                    'value': raw,
                    'example': '2026-10-30T00:00:00Z',
                }
            ) from exc
        if dt.tzinfo is None or dt.utcoffset() is None:
            raise FilterParseError(
                {
                    'error': 'datetime filter must include timezone offset',
                    'filter': meta.name,
                    'value': raw,
                    'example': '2026-10-30T00:00:00Z',
                }
            )
        return dt
    return raw


def parse_ids_option(raw_ids: str | None) -> list[int] | None:
    if raw_ids is None:
        return None
    parts = [part.strip() for part in raw_ids.split(',') if part.strip()]
    if not parts:
        return []
    try:
        return [int(part) for part in parts]
    except ValueError as exc:
        raise FilterParseError(
            {
                'error': 'invalid --ids value',
                'value': raw_ids,
                'hint': 'provide comma-separated integers, e.g. --ids 1,2,3',
            }
        ) from exc


def parse_filters(
    meta: ResourceMeta,
    raw_filters: tuple[str, ...],
) -> dict[str, Any]:
    """解析并校验一组 `-f key=value` 筛选参数。"""
    param_map = {
        param.name: param
        for param in meta.list_params
        if param.name not in {'order', 'offset', 'limit'}
    }
    parsed: dict[str, Any] = {}
    for entry in raw_filters:
        if '=' not in entry:
            raise FilterParseError(
                {
                    'error': 'invalid filter syntax',
                    'value': entry,
                    'hint': 'use -f key=value',
                }
            )
        key, raw_value = entry.split('=', 1)
        key = key.strip()
        if key not in param_map:
            available = sorted(param_map)
            payload: dict[str, Any] = {
                'error': 'unknown filter',
                'resource': meta.name,
                'filter': key,
                'available_filters': available,
                'hint': f'run seerapi2 describe {meta.name}',
            }
            matches = get_close_matches(key, available, n=3, cutoff=0.5)
            if matches:
                payload['did_you_mean'] = matches
            raise FilterParseError(payload)

        param = param_map[key]
        coerced = _coerce_value(param, raw_value)
        if param.cli_type == 'list[int]' and key in parsed:
            parsed[key].extend(coerced)
        else:
            parsed[key] = coerced

    return parsed
