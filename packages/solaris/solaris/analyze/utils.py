from collections.abc import Hashable, Mapping, MutableMapping
import functools
from typing import Any, TypeVar

import pydantic_core

T = TypeVar('T', bound=Hashable)


def merge_dict_item(
    target: MutableMapping[T, Any], source: Mapping[T, Any], key: T
) -> None:
    """将 source 字典中的key对应的值合并到 target 中，
    若 source 中不存在key，则不进行合并
    """
    if source.get(key) is not None:
        target[key] = source[key]


to_json = functools.partial(
    pydantic_core.to_json,
    by_alias=True,
    indent=2,
)
