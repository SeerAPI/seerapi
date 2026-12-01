"""验证快照元数据从 SQLite 到 API 响应的链路。"""

import asyncio
from datetime import UTC, datetime

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import Session

from seerapi_backend.app import create_app
from seerapi_models.metadata import ApiMetadataORM


@pytest.fixture
def metadata_database(tmp_path):
    database = tmp_path / 'metadata.db'
    engine = create_engine(f'sqlite:///{database.as_posix()}')
    ApiMetadataORM.__table__.create(engine)
    with Session(engine) as session:
        session.add(
            ApiMetadataORM(
                api_url='https://api.example.com',
                api_version='v2',
                generator_name='solaris',
                generator_version='2.0.0',
                generate_time=datetime(2026, 11, 19, tzinfo=UTC),
                data_source='https://github.com/SeerAPI/config-sources.git',
                data_version='abc123',
                patch_source='https://github.com/SeerAPI/patch-sources.git',
                patch_version='def456',
            )
        )
        session.commit()
    engine.dispose()
    return database


def test_metadata_is_served_from_database(metadata_database):
    async_engine = create_async_engine(
        f'sqlite+aiosqlite:///{metadata_database.as_posix()}'
    )
    app = create_app(
        async_sessionmaker(async_engine, expire_on_commit=False),
        resources=[],
    )
    with TestClient(app) as client:
        response = client.get('/v2/metadata')

    asyncio.run(async_engine.dispose())

    assert response.status_code == 200
    assert response.json() == {
        'api_url': 'https://api.example.com',
        'api_version': 'v2',
        'generator_name': 'solaris',
        'generator_version': '2.0.0',
        'generate_time': '2026-11-19T00:00:00Z',
        'data_source': 'https://github.com/SeerAPI/config-sources.git',
        'data_version': 'abc123',
        'patch_source': 'https://github.com/SeerAPI/patch-sources.git',
        'patch_version': 'def456',
        'snapshot_hash': '',
        'resources': {},
    }


def test_missing_metadata_returns_404(tmp_path):
    database = tmp_path / 'empty.db'
    engine = create_engine(f'sqlite:///{database.as_posix()}')
    ApiMetadataORM.__table__.create(engine)
    engine.dispose()

    async_engine = create_async_engine(f'sqlite+aiosqlite:///{database.as_posix()}')
    app = create_app(
        async_sessionmaker(async_engine, expire_on_commit=False),
        resources=[],
    )
    with TestClient(app) as client:
        response = client.get('/v2/metadata')

    asyncio.run(async_engine.dispose())

    assert response.status_code == 404
    assert response.json() == {'detail': '元数据不存在'}


def test_metadata_is_documented_in_openapi(metadata_database):
    async_engine = create_async_engine(
        f'sqlite+aiosqlite:///{metadata_database.as_posix()}'
    )
    app = create_app(
        async_sessionmaker(async_engine, expire_on_commit=False),
        resources=[],
    )
    schema = app.openapi()
    asyncio.run(async_engine.dispose())

    operation = schema['paths']['/v2/metadata']['get']
    assert operation['operationId'] == 'get_metadata'
    response = operation['responses']['200']['content']['application/json']['schema']
    assert response['$ref'] == '#/components/schemas/ApiMetadata'
    assert 'data_source' in schema['components']['schemas']['ApiMetadata']['properties']
