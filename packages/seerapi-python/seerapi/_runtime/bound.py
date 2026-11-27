"""SDK 客户端绑定模型基类。"""

from typing import TYPE_CHECKING, Any

from pydantic import PrivateAttr
from sqlmodel import SQLModel
from sqlmodel.main import SQLModelMetaclass

from seerapi_models.core.api import _APIResourceMeta

if TYPE_CHECKING:
    from .assets import AssetClient


class _BoundModelMeta(_APIResourceMeta):
    """SDK 绑定模型元类。

    继承 _APIResourceMeta 以避免多重继承 BaseAPIResource 时的元类冲突，
    同时直接委托 SQLModelMetaclass.__new__，确保 SDK 子类不会被误登记到
    seerapi_models.core.api._resources 资源目录中。
    """

    def __new__(
        mcs,
        name: str,
        bases: tuple[type, ...],
        namespace: dict[str, Any],
        **kwargs: Any,
    ) -> type[Any]:
        return SQLModelMetaclass.__new__(mcs, name, bases, namespace, **kwargs)


class BoundModel(SQLModel, metaclass=_BoundModelMeta):
    """绑定了 AssetClient 的 SDK 代理模型基类。"""

    _asset_client: 'AssetClient | None' = PrivateAttr(default=None)

    def _bind_assets(self, asset_client: 'AssetClient') -> None:
        self._asset_client = asset_client

    def _require_assets(self) -> 'AssetClient':
        if self._asset_client is None:
            raise RuntimeError(
                f'{type(self).__name__} 实例未绑定 SeerAPI 客户端；'
                '请通过 SeerAPI 获取数据，或使用 client.assets 访问二进制资源'
            )
        return self._asset_client
