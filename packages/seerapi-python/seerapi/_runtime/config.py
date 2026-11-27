"""SeerAPI Python SDK 默认配置。"""

from collections.abc import Mapping
from types import MappingProxyType

from seerapi_models.core.assets import AssetPlatform

DEFAULT_BASE_URL: str = 'https://api.seerapi.com/v2'

DEFAULT_ASSET_BASE_URLS: Mapping[AssetPlatform, str] = MappingProxyType(
    {
        'unity': 'https://assets.seerapi.com',
        'flash': 'https://seer.61.com',
        'html5': 'https://seerh5.61.com',
    }
)


def merge_asset_base_urls(
    overrides: Mapping[AssetPlatform, str] | None = None,
) -> dict[AssetPlatform, str]:
    """合并默认资源根地址与调用方覆写项。"""
    merged: dict[AssetPlatform, str] = dict(DEFAULT_ASSET_BASE_URLS)
    if overrides:
        merged.update(overrides)
    return merged
