"""SeerAPI 异步客户端入口。"""

from collections.abc import Mapping
from types import TracebackType
from typing import Any, Self

from hishel import AsyncBaseStorage
import httpx2
from httpx2 import URL

from seerapi2._generated import RESOURCE_REGISTRY, SeerAPIBase
from seerapi2._runtime.assets import AssetClient
from seerapi2._runtime.config import DEFAULT_BASE_URL
from seerapi2._runtime.transport import AsyncTransport
from seerapi_models.common import ResourceRef
from seerapi_models.core.assets import AssetPlatform


def _extract_resource_name_from_ref(ref: ResourceRef[Any]) -> str:
    """从 ResourceRef.url 中提取资源名称（兼容完整 URL 与相对路径形式）。"""
    path = URL(ref.url).path.strip('/')
    parts = [part for part in path.split('/') if part]
    id_str = str(ref.id)

    for index in range(len(parts) - 1, 0, -1):
        if parts[index] == id_str and parts[index - 1] in RESOURCE_REGISTRY:
            return parts[index - 1]

    for part in reversed(parts):
        if part in RESOURCE_REGISTRY:
            return part

    raise ValueError(f'无法从 ResourceRef URL 解析有效资源名: {ref.url!r}')


class SeerAPI(SeerAPIBase):
    """SeerAPI V2 异步客户端。

    自动挂载全部 OpenAPI 资源子客户端（如 ``client.pet``、``client.skill``、
    ``client.metadata``），并在反序列化结果上自动绑定 ``.assets`` 二进制资源句柄。
    """

    def __init__(
        self,
        *,
        base_url: str | URL = DEFAULT_BASE_URL,
        asset_base_urls: Mapping[AssetPlatform, str] | None = None,
        cache: bool = True,
        cache_storage: AsyncBaseStorage | None = None,
        timeout: float | httpx2.Timeout = 30.0,
        transport: httpx2.AsyncBaseTransport | None = None,
        http_client: httpx2.AsyncClient | None = None,
        asset_transport: httpx2.AsyncBaseTransport | None = None,
        asset_http_client: httpx2.AsyncClient | None = None,
    ) -> None:
        self._transport = AsyncTransport(
            base_url=base_url,
            cache=cache,
            cache_storage=cache_storage,
            timeout=timeout,
            transport=transport,
            http_client=http_client,
        )
        self.assets = AssetClient(
            asset_base_urls=asset_base_urls,
            cache=cache,
            cache_storage=cache_storage,
            timeout=timeout,
            transport=asset_transport,
            http_client=asset_http_client,
        )

    @property
    def base_url(self) -> URL:
        """当前 API 根地址。"""
        return self._transport.base_url

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """关闭 API 与二进制资源的底层 HTTP 连接。"""
        try:
            await self._transport.aclose()
        finally:
            await self.assets.aclose()

    def get_resource(self, name: str) -> Any:
        """按资源名动态获取对应的资源子客户端（主要用于 CLI 与脚本场景）。"""
        meta = RESOURCE_REGISTRY.get(name)
        if meta is None:
            raise ValueError(f'未知的 API 资源名: {name!r}')
        return getattr(self, meta.attr_name)

    async def _resolve_ref(self, ref: ResourceRef[Any]) -> Any:
        res_name = _extract_resource_name_from_ref(ref)
        meta = RESOURCE_REGISTRY[res_name]
        if not meta.has_get_by_id or meta.get_path is None:
            raise ValueError(f'资源 {res_name!r} 不支持按 ID 解析引用')
        target_model = meta.bound_model or meta.model
        if target_model is None:
            raise ValueError(f'资源 {res_name!r} 缺少响应模型定义')
        path = meta.get_path.replace('{resource_id}', str(ref.id)).replace(
            '{id}', str(ref.id)
        )
        return await self._transport.request_model(
            'GET',
            path,
            response_type=target_model,
            asset_client=self.assets,
        )
