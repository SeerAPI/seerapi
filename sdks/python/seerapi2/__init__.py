"""SeerAPI V2 异步 Python SDK。"""

import asyncio
from collections.abc import Callable, Coroutine
from functools import wraps
from typing import Any, ParamSpec, TypeVar

from seerapi_models.common import Page

from ._client import SeerAPI
from ._runtime.assets import (
    AssetClient,
    AssetContent,
    AssetHandle,
    AssetHandleList,
    AssetsView,
)
from ._runtime.config import DEFAULT_ASSET_BASE_URLS, DEFAULT_BASE_URL
from ._runtime.exceptions import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    NotFoundError,
    SeerAPIError,
    ServerError,
    ValidationError,
)

P = ParamSpec('P')
T = TypeVar('T')


def async_to_sync(async_func: Callable[P, Coroutine[Any, Any, T]]) -> Callable[P, T]:
    """将异步函数包装为同步函数的装饰器。

    若当前线程无运行中的事件循环，直接使用 ``asyncio.run``；
    若已在运行中的事件循环内调用，则在新线程中创建独立事件循环执行。
    """

    @wraps(async_func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
        try:
            _ = asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(async_func(*args, **kwargs))
        else:
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(asyncio.run, async_func(*args, **kwargs))
                return future.result()

    return wrapper


__all__ = [
    'DEFAULT_ASSET_BASE_URLS',
    'DEFAULT_BASE_URL',
    'APIConnectionError',
    'APIStatusError',
    'APITimeoutError',
    'AssetClient',
    'AssetContent',
    'AssetHandle',
    'AssetHandleList',
    'AssetsView',
    'NotFoundError',
    'Page',
    'SeerAPI',
    'SeerAPIError',
    'ServerError',
    'ValidationError',
    'async_to_sync',
]
