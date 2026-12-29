from datetime import UTC, datetime

from pydantic import BaseModel
from sqlmodel import Field, SQLModel


def _now_utc() -> datetime:
    """生成带 UTC 时区的当前时间。

    ORM 的 datetime 列要求带时区信息，naive datetime 会在写库时
    抛出 ``Datetime values must have timezone information``。
    """
    return datetime.now(UTC)


class ResourceHash(BaseModel):
    """单个已发布 API 端点的内容哈希与记录数摘要。"""

    hash: str = Field(description='该端点全部资源规范化序列化后的内容哈希（SHA-256）')
    count: int = Field(description='该端点当前资源总数')


class ResourceHashORM(SQLModel, table=True):
    __tablename__ = 'resource_hash'  # type: ignore
    resource_name: str = Field(primary_key=True, description='API 资源名')
    content_hash: str = Field(description='端点内容 SHA-256 十六进制摘要')
    item_count: int = Field(description='记录数')


class ApiMetadataBase(SQLModel):
    api_url: str = Field(description='当前API的URL')
    api_version: str = Field(description='API版本')
    generator_name: str = Field(description='生成器名称')
    generator_version: str = Field(description='生成器版本')
    generate_time: datetime = Field(
        default_factory=_now_utc,
        description='生成时间',
    )
    data_source: str = Field(
        default='',
        description='数据源，可填写git仓库地址或url',
    )
    data_version: str = Field(
        default='',
        description='数据版本',
    )
    patch_source: str = Field(
        default='',
        description='补丁源，可填写git仓库地址或url',
    )
    patch_version: str = Field(
        default='',
        description='补丁版本',
    )
    snapshot_hash: str = Field(
        default='',
        description='快照整体内容哈希（由所有已发布端点哈希汇总计算）',
    )


class ApiMetadata(ApiMetadataBase):
    """当前数据快照的元信息，包含生成器版本、数据源/补丁版本、快照总哈希及各端点哈希摘要。"""

    resources: dict[str, ResourceHash] = Field(
        description='各已发布 API 端点的内容哈希与记录数',
    )


class ApiMetadataORM(ApiMetadataBase, table=True):
    __tablename__ = 'api_metadata'  # type: ignore
    id: int | None = Field(default=None, description='ID', primary_key=True)
