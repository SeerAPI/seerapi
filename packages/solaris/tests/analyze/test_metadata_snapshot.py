"""验证快照元数据写入 SQLite 并能转换为 API 模型。"""

import asyncio
from datetime import UTC, datetime

from sqlmodel import Session, create_engine, select

from seerapi_models.core.conversion import to_api
from seerapi_models.metadata import ApiMetadata, ApiMetadataORM
from solaris.analyze import run_all_analyzer
from solaris.analyze.base import BaseAnalyzer


class _NoopAnalyzer(BaseAnalyzer):
    def analyze(self, session: Session) -> None:
        return None


def test_metadata_is_written_with_the_snapshot(tmp_path):
    db_url = f'sqlite:///{(tmp_path / "snapshot.db").as_posix()}'
    metadata = ApiMetadata(
        api_url='https://api.example.com',
        api_version='v2',
        generator_name='solaris',
        generator_version='2.0.0',
        generate_time=datetime(2026, 11, 19, tzinfo=UTC),
        data_source='https://github.com/SeerAPI/config-sources.git',
        data_version='abc123',
        patch_source='https://github.com/SeerAPI/patch-sources.git',
        patch_version='def456',
        resources={},
    )

    run_all_analyzer([_NoopAnalyzer], db_url=db_url, metadata=metadata)

    engine = create_engine(db_url)
    with Session(engine) as session:
        record = session.exec(select(ApiMetadataORM)).one()
        api_metadata = asyncio.run(to_api(record))
    engine.dispose()

    assert (record.api_url, record.api_version) == ('https://api.example.com', 'v2')
    assert (record.data_source, record.data_version) == (
        'https://github.com/SeerAPI/config-sources.git',
        'abc123',
    )
    assert (record.patch_source, record.patch_version) == (
        'https://github.com/SeerAPI/patch-sources.git',
        'def456',
    )
    assert api_metadata.model_dump() == metadata.model_dump()
