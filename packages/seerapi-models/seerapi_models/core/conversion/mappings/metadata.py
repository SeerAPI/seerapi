"""API 映射与转换契约。"""

from seerapi_models.metadata import ApiMetadata, ApiMetadataORM

from ..registry import register

register(ApiMetadataORM, ApiMetadata)
