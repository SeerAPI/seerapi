"""API 映射与转换契约。"""

from seerapi_models.metadata import ApiMetadata, ApiMetadataORM

from ..registry import register


def convert_api_metadata(source: ApiMetadataORM) -> ApiMetadata:
    return ApiMetadata(
        api_url=source.api_url,
        api_version=source.api_version,
        generator_name=source.generator_name,
        generator_version=source.generator_version,
        generate_time=source.generate_time,
        data_source=source.data_source,
        data_version=source.data_version,
        patch_source=source.patch_source,
        patch_version=source.patch_version,
        snapshot_hash=source.snapshot_hash,
        resources={},
    )


register(ApiMetadataORM, build=convert_api_metadata)
