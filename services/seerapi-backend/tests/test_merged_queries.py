import asyncio

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import Session, SQLModel, create_engine

from seerapi_backend import create_app
from seerapi_backend.resources import resolve_resources
from seerapi_models import (
    ErrorCode,
    ErrorCodeORM,
    MintmarkORM,
    MintmarkTypeORM,
    SkillMintmark,
    SkillPartORM,
)
from seerapi_models.core.api import ResourceSpec


def test_every_published_resource_has_a_builtin_query(builtin_queries):
    bindings = resolve_resources()
    assert bindings
    assert all(binding.query is not None for binding in bindings)


@pytest.fixture
def client(tmp_path, builtin_queries):
    path = tmp_path / 'merged_queries.db'
    engine = create_engine(f'sqlite:///{path.as_posix()}')
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(MintmarkTypeORM(id=1, name='技能刻印', description='技能刻印'))
        for value in (2, 0, 1):
            session.add(ErrorCodeORM(id=value, name=f'错误{value}', message='说明'))
            session.add(
                MintmarkORM(
                    id=value,
                    name=f'刻印{value}',
                    desc='说明',
                    rarity=1,
                    type_id=1,
                    skill_part=SkillPartORM(id=value, effect=1),
                )
            )
        session.commit()
    engine.dispose()
    async_engine = create_async_engine(f'sqlite+aiosqlite:///{path.as_posix()}')
    app = create_app(
        async_sessionmaker(async_engine, expire_on_commit=False),
        resources=[ResourceSpec(ErrorCode), ResourceSpec(SkillMintmark)],
    )
    try:
        with TestClient(app) as client:
            yield client
    finally:
        asyncio.run(async_engine.dispose())


@pytest.mark.parametrize('resource', ['error_code', 'skill_mintmark'])
def test_merged_queries_filter_ids_before_pagination(client, resource):
    response = client.get(f'/v2/{resource}?ids=2&ids=0&ids=2&offset=1&limit=1')
    assert response.status_code == 200
    body = response.json()
    assert body['total'] == 2
    assert body['offset'] == 1
    assert body['limit'] == 1
    assert [item['id'] for item in body['items']] == [2]
    assert [item['id'] for item in client.get(f'/v2/{resource}').json()['items']] == [
        0,
        1,
        2,
    ]
    assert client.get(f'/v2/{resource}?ids=99').json()['items'] == []
    assert client.get(f'/v2/{resource}/0').json()['id'] == 0
    assert client.get(f'/v2/{resource}/99').status_code == 404
    assert client.get(f'/v2/{resource}?ids=invalid').status_code == 422


def test_mintmark_subresource_uses_id_primary_key():
    (binding,) = resolve_resources([ResourceSpec(SkillMintmark)])
    assert binding.conversion.source_type is SkillPartORM
    assert [column.key for column in inspect(SkillPartORM).primary_key] == ['id']
