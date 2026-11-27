"""异步 HTTP 传输层封装（基于 httpx2 + hishel）。"""

from collections.abc import Mapping
from typing import Any, TypeVar

from hishel import AsyncBaseStorage
from hishel.httpx2 import AsyncCacheClient, AsyncCacheTransport
import httpx2
from httpx2 import URL

from .assets import AssetClient
from .exceptions import APIConnectionError, APITimeoutError, raise_for_status
from .params import encode_query_params
from .validation import bind_asset_client, validate_json_response

T = TypeVar('T')


class AsyncTransport:
    """SeerAPI 异步 HTTP 传输层。"""

    def __init__(
        self,
        *,
        base_url: str | URL,
        cache: bool = True,
        cache_storage: AsyncBaseStorage | None = None,
        timeout: float | httpx2.Timeout = 30.0,
        transport: httpx2.AsyncBaseTransport | None = None,
        http_client: httpx2.AsyncClient | None = None,
    ) -> None:
        normalized = URL(str(base_url).rstrip('/'))
        self.base_url: URL = normalized
        if http_client is not None:
            self._client = http_client
            self._owns_client = False
        elif cache:
            effective_transport: httpx2.AsyncBaseTransport | None = transport
            if transport is not None and not isinstance(transport, AsyncCacheTransport):
                effective_transport = AsyncCacheTransport(
                    next_transport=transport,
                    storage=cache_storage,
                    rfc=True,
                )
            self._client = AsyncCacheClient(
                base_url=self.base_url,
                timeout=timeout,
                transport=effective_transport,
                storage=cache_storage,
                rfc=True,
            )
            self._owns_client = True
        else:
            self._client = httpx2.AsyncClient(
                base_url=self.base_url,
                timeout=timeout,
                transport=transport,
            )
            self._owns_client = True

    async def aclose(self) -> None:
        """关闭内部客户端（外部注入的 http_client 不由本类关闭）。"""
        if self._owns_client:
            await self._client.aclose()

    async def request_raw(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
    ) -> httpx2.Response:
        """发送 HTTP 请求并返回已校验状态码的响应对象。"""
        query = encode_query_params(params)
        try:
            response = await self._client.request(
                method,
                path,
                params=query if query else None,
            )
        except httpx2.TimeoutException as exc:
            raise APITimeoutError(f'请求超时: {method} {path}', cause=exc) from exc
        except httpx2.HTTPError as exc:
            raise APIConnectionError(
                f'请求失败: {method} {path}: {exc}', cause=exc
            ) from exc

        raise_for_status(response)
        return response

    async def request_model(
        self,
        method: str,
        path: str,
        *,
        response_type: Any,
        params: Mapping[str, Any] | None = None,
        asset_client: AssetClient | None = None,
    ) -> Any:
        """发送请求、反序列化为目标类型，并为绑定模型挂载 AssetClient。"""
        response = await self.request_raw(method, path, params=params)
        parsed = validate_json_response(response.content, response_type)
        if asset_client is not None:
            bind_asset_client(parsed, asset_client)
        return parsed
