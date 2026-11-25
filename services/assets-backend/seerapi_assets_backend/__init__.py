"""独立部署的 SeerAPI 图片服务。"""

from .app import create_app, create_default_app

__all__ = ['create_app', 'create_default_app']
