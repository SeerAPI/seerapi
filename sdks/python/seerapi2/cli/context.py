"""CLI 运行上下文与客户端工厂。"""

from dataclasses import dataclass, field

import httpx2

from seerapi2 import DEFAULT_BASE_URL, SeerAPI
from seerapi_models.core.assets import AssetPlatform


@dataclass
class CliContext:
    """CLI 全局运行配置。"""

    base_url: str = DEFAULT_BASE_URL
    asset_base_urls: dict[AssetPlatform, str] = field(default_factory=dict)
    cache: bool = True
    pretty: bool = False
    transport: httpx2.AsyncBaseTransport | None = field(default=None, repr=False)
    asset_transport: httpx2.AsyncBaseTransport | None = field(default=None, repr=False)

    def create_client(self) -> SeerAPI:
        return SeerAPI(
            base_url=self.base_url,
            asset_base_urls=self.asset_base_urls or None,
            cache=self.cache,
            transport=self.transport,
            asset_transport=self.asset_transport,
        )
