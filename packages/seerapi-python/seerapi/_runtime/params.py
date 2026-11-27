"""HTTP 查询参数序列化与类型规范化。"""

from collections.abc import Mapping, Sequence
from datetime import datetime
from enum import Enum
from typing import Any


def _encode_scalar(key: str, value: Any) -> str:
    if isinstance(value, Enum):
        return _encode_scalar(key, value.value)
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(f'查询参数 {key!r} 必须包含时区信息（例如 UTC 或 +08:00）')
        return value.isoformat()
    if isinstance(value, (int, float, str)):
        return str(value)
    raise TypeError(f'查询参数 {key!r} 不支持类型 {type(value).__name__}')


def encode_query_params(params: Mapping[str, Any] | None) -> list[tuple[str, str]]:
    """将参数映射编码为 httpx2 重复键列表。

    规则：
    - 仅跳过值为 None 的项，保留 0、False 与空字符串；
    - 序列参数展开为重复键（如 ids=1&ids=2），空序列省略不传；
    - datetime 须带时区并转为 ISO 8601 字符串；
    - Enum 自动提取 .value。
    """
    if not params:
        return []

    encoded: list[tuple[str, str]] = []
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, Sequence) and not isinstance(
            value, (str, bytes, bytearray)
        ):
            for item in value:
                if item is None:
                    continue
                encoded.append((key, _encode_scalar(key, item)))
            continue
        encoded.append((key, _encode_scalar(key, value)))
    return encoded
