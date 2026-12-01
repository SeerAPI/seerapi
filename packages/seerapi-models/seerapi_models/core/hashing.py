"""按已发布 API 端点计算规范化内容哈希（SHA-256）。"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
import hashlib
import json

from pydantic import BaseModel
from sqlalchemy import delete, inspect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from seerapi_models.core.api import ResourceSpec, get_api_resources
from seerapi_models.core.conversion import get_conversions, to_api
from seerapi_models.metadata import ApiMetadataORM, ResourceHash, ResourceHashORM

DEFAULT_HASH_BATCH_SIZE = 500


@dataclass(frozen=True)
class SnapshotHashResult:
    """整库与各已发布 API 端点的哈希计算结果。"""

    snapshot_hash: str
    resources: dict[str, ResourceHash]


def canonical_model_json(model: BaseModel) -> str:
    """将 API 模型序列化为键有序、无多余空白的规范 JSON 字符串。"""
    return json.dumps(
        model.model_dump(mode='json'),
        sort_keys=True,
        ensure_ascii=False,
        separators=(',', ':'),
    )


def compute_snapshot_hash(resources: Mapping[str, ResourceHash]) -> str:
    """将各端点哈希按资源名排序汇总为整库快照哈希。"""
    hasher = hashlib.sha256()
    for name in sorted(resources):
        entry = resources[name]
        hasher.update(f'{name}:{entry.hash}:{entry.count}\n'.encode())
    return hasher.hexdigest()


def _resolve_published_sources(
    resources: Iterable[ResourceSpec] | None = None,
) -> tuple[tuple[str, type], ...]:
    """解析每个已发布 API 端点对应的唯一 ORM 源模型。"""
    conversions = get_conversions()
    declarations = get_api_resources() if resources is None else tuple(resources)
    resolved: list[tuple[str, type]] = []
    seen_names: set[str] = set()
    for spec in declarations:
        name = spec.model.resource_name()
        if name in seen_names:
            raise ValueError(f'API 资源名重复：{name!r}')
        seen_names.add(name)
        candidates = [
            conversion
            for conversion in conversions
            if conversion.result_type is spec.model
        ]
        if len(candidates) != 1:
            raise ValueError(f'{spec.model.__name__} 必须具有唯一的直接 API 转换')
        source_type = candidates[0].source_type
        mapper = inspect(source_type, raiseerr=False)
        if (
            mapper is None
            or len(mapper.primary_key) != 1
            or mapper.get_property_by_column(mapper.primary_key[0]).key != 'id'
        ):
            raise ValueError(f'{name} 的来源必须是具有单个 id 主键的 ORM 模型')
        resolved.append((name, source_type))
    return tuple(sorted(resolved, key=lambda item: item[0]))


async def compute_resource_hash(
    session: AsyncSession,
    source_type: type,
    *,
    batch_size: int = DEFAULT_HASH_BATCH_SIZE,
) -> ResourceHash:
    """按主键升序分批转换单个资源并流式计算 SHA-256 哈希。

    转换时跳过资源 URL 拼接，仅哈希持久化相对路径，确保数据哈希与部署域名解耦。
    """
    if batch_size <= 0:
        raise ValueError('batch_size 必须为正整数')

    id_column = getattr(source_type, 'id')
    hasher = hashlib.sha256()
    count = 0
    last_id: int | None = None

    while True:
        statement = select(source_type).order_by(id_column).limit(batch_size)
        if last_id is not None:
            statement = statement.where(id_column > last_id)
        result = await session.scalars(statement)
        batch = list(result.unique().all())
        if not batch:
            break
        api_items = await to_api(
            batch,
            session=session,
            include_asset_urls=False,
        )
        for item in api_items:
            hasher.update(canonical_model_json(item).encode('utf-8'))
            hasher.update(b'\n')
        count += len(batch)
        last_id = getattr(batch[-1], 'id')
        if not (session.new or session.dirty or session.deleted):
            session.expunge_all()

    return ResourceHash(hash=hasher.hexdigest(), count=count)


async def compute_resource_hashes(
    session: AsyncSession,
    *,
    resources: Iterable[ResourceSpec] | None = None,
    batch_size: int = DEFAULT_HASH_BATCH_SIZE,
) -> SnapshotHashResult:
    """计算所有已发布 API 端点的内容哈希与快照总哈希。"""
    resolved = _resolve_published_sources(resources)
    digests: dict[str, ResourceHash] = {}
    for name, source_type in resolved:
        digests[name] = await compute_resource_hash(
            session,
            source_type,
            batch_size=batch_size,
        )
    return SnapshotHashResult(
        snapshot_hash=compute_snapshot_hash(digests),
        resources=digests,
    )


async def write_resource_hashes(
    session: AsyncSession,
    *,
    resources: Iterable[ResourceSpec] | None = None,
    batch_size: int = DEFAULT_HASH_BATCH_SIZE,
) -> SnapshotHashResult:
    """计算并写入 resource_hash 表，同时回写 api_metadata.snapshot_hash。

    仅执行 flush，不提交事务；事务边界由调用方控制。
    """
    result = await compute_resource_hashes(
        session,
        resources=resources,
        batch_size=batch_size,
    )
    await session.execute(delete(ResourceHashORM))
    session.add_all(
        [
            ResourceHashORM(
                resource_name=name,
                content_hash=digest.hash,
                item_count=digest.count,
            )
            for name, digest in sorted(result.resources.items())
        ]
    )
    metadata_row = await session.scalar(
        select(ApiMetadataORM).order_by(ApiMetadataORM.id).limit(1)
    )
    if metadata_row is not None:
        metadata_row.snapshot_hash = result.snapshot_hash
    await session.flush()
    return result


__all__ = [
    'DEFAULT_HASH_BATCH_SIZE',
    'SnapshotHashResult',
    'canonical_model_json',
    'compute_resource_hash',
    'compute_resource_hashes',
    'compute_snapshot_hash',
    'write_resource_hashes',
]
