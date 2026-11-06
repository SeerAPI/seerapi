"""供数据模型与图片服务共享的资源声明，不依赖 ORM 或 Web 框架。"""

from . import routes
from .declarations import AssetParameter, AssetRoute

__all__ = ['AssetParameter', 'AssetRoute', 'routes']
