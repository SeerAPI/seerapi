"""统一的异步 ORM → API 转换入口。"""

from collections.abc import Mapping, Sequence
from contextlib import nullcontext

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from seerapi_models.core.assets import AssetPlatform, AssetURLGenerator

from .loading import load_for_conversion
from .registry import ConversionInfo, get_conversion, get_conversions
from .state import APIConversionError

__all__ = ['APIConversionError', 'ConversionInfo', 'get_conversions', 'to_api']


async def to_api(
    source: object | Sequence[object],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> BaseModel | list[BaseModel]:
    """加载所需数据，将单个 ORM 对象或同类对象序列转换为 API 模型。

    保留输入顺序与重复项。数据完整的游离或临时对象无需提供 Session。
    补齐缺失数据时，对象必须已持久化且属于传入的 AsyncSession。
    转换不会自动写入、提交、合并或覆盖已加载值；事务与 Session 生命周期由调用方管理。
    资源相对路径非空且 include_asset_urls 为 True 时，必须通过 asset_base_urls
    提供对应平台的基础 URL；计算与部署域名无关的内容哈希时可传入
    include_asset_urls=False。
    """
    if session is not None and not isinstance(session, AsyncSession):
        raise TypeError('session 必须是 SQLAlchemy AsyncSession')

    assets = (
        AssetURLGenerator(asset_base_urls=asset_base_urls or {})
        if include_asset_urls
        else None
    )
    sources: list[object]
    if isinstance(source, Sequence) and not isinstance(source, (str, bytes)):
        sources = list(source)
        is_batch = True
    else:
        sources = [source]
        is_batch = False
    if not sources:
        return []

    source_type = type(sources[0])
    if any(type(item) is not source_type for item in sources):
        raise TypeError('批量转换要求所有对象具有相同的 ORM 类型')

    conversion = get_conversion(source_type)
    with session.no_autoflush if session is not None else nullcontext():
        await load_for_conversion(sources, conversion.plan, session)
        results = []
        for item in sources:
            result = conversion.build(item)
            results.append(
                assets.generate(result)
                if assets is not None and isinstance(result, BaseModel)
                else result
            )
    return results if is_batch else results[0]
