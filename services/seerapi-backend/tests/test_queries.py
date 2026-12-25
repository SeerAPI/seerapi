from __future__ import annotations

import asyncio

from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, model_validator
import pytest
from sqlalchemy import create_engine
from sqlalchemy import select as sqlalchemy_select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import Session, select
from sqlmodel.sql.expression import SelectOfScalar

from seerapi_backend import ListQuery, create_app, resource_query
from seerapi_backend.resources import resolve_resources
from seerapi_models import ErrorCode, ErrorCodeORM, Pet, PetORM, Skill
from seerapi_models.core import api as api_module
from seerapi_models.core.api import ResourceSpec


class ErrorCodeQuery(ListQuery):
    min_id: int | None = Field(default=None, ge=1)
    max_id: int | None = Field(default=None, ge=1)
    name: str | None = Field(default=None, min_length=1, alias='exact_name')

    @model_validator(mode='after')
    def validate_range(self) -> ErrorCodeQuery:
        if (
            self.min_id is not None
            and self.max_id is not None
            and self.min_id > self.max_id
        ):
            raise ValueError('min_id 不能大于 max_id')
        return self


class OverriddenPagination(ListQuery):
    limit: int = 1000


class OverriddenOrder(ListQuery):
    order: str = 'desc'


class ConflictingAlias(ListQuery):
    count: int = Field(default=0, alias='limit')


class ConflictingValidationAlias(ListQuery):
    count: int = Field(default=0, validation_alias='limit')


def filter_errors(
    statement: SelectOfScalar[ErrorCodeORM], query: ErrorCodeQuery
) -> SelectOfScalar[ErrorCodeORM]:
    if query.min_id is not None:
        statement = statement.where(ErrorCodeORM.id >= query.min_id)
    if query.max_id is not None:
        statement = statement.where(ErrorCodeORM.id <= query.max_id)
    if query.name is not None:
        statement = statement.where(ErrorCodeORM.name == query.name)
    return statement


@pytest.fixture
def query_client(tmp_path):
    resource_query(ErrorCode)(filter_errors)
    database = tmp_path / 'queries.db'
    engine = create_engine(f'sqlite:///{database.as_posix()}')
    ErrorCodeORM.__table__.create(engine)
    with Session(engine) as session:
        session.add_all(
            [
                ErrorCodeORM(id=value, name=f'错误{value}', message=f'说明{value}')
                for value in (5, 3, 1, 4, 2)
            ]
        )
        session.commit()
    engine.dispose()
    async_engine = create_async_engine(f'sqlite+aiosqlite:///{database.as_posix()}')
    app = create_app(
        async_sessionmaker(async_engine, expire_on_commit=False),
        resources=[ResourceSpec(ErrorCode), ResourceSpec(Pet)],
    )
    try:
        with TestClient(app) as client:
            yield client
    finally:
        asyncio.run(async_engine.dispose())


def test_filters_run_before_ordering_and_pagination(query_client):
    response = query_client.get('/v2/error_code?ids=2&ids=4&ids=5&offset=1&limit=1')
    assert response.status_code == 200
    assert response.json() == {
        'total': 3,
        'offset': 1,
        'limit': 1,
        'items': [{'id': 4, 'name': '错误4', 'message': '说明4'}],
    }
    assert [
        row['id'] for row in query_client.get('/v2/error_code').json()['items']
    ] == [
        1,
        2,
        3,
        4,
        5,
    ]
    assert [
        row['id']
        for row in query_client.get('/v2/error_code?order=desc').json()['items']
    ] == [
        5,
        4,
        3,
        2,
        1,
    ]
    desc_paged = query_client.get(
        '/v2/error_code?ids=2&ids=4&ids=5&order=desc&offset=1&limit=1'
    )
    assert desc_paged.status_code == 200
    assert desc_paged.json() == {
        'total': 3,
        'offset': 1,
        'limit': 1,
        'items': [{'id': 4, 'name': '错误4', 'message': '说明4'}],
    }
    desc_filtered = query_client.get('/v2/error_code?min_id=2&max_id=4&order=desc')
    assert desc_filtered.json()['total'] == 3
    assert [row['id'] for row in desc_filtered.json()['items']] == [4, 3, 2]


def test_combined_filters_alias_and_empty_result(query_client):
    response = query_client.get('/v2/error_code?ids=1&ids=3&min_id=2&max_id=4')
    assert response.json()['total'] == 1
    assert [row['id'] for row in response.json()['items']] == [3]
    response = query_client.get('/v2/error_code', params={'exact_name': '错误2'})
    assert response.json()['total'] == 1
    assert [row['id'] for row in response.json()['items']] == [2]
    empty = query_client.get('/v2/error_code?ids=100')
    assert empty.json() == {'total': 0, 'offset': 0, 'limit': 20, 'items': []}
    assert 'Link' not in empty.headers
    assert query_client.get('/v2/error_code/1').json()['id'] == 1


@pytest.mark.parametrize(
    'query',
    [
        'min_id=5&max_id=1',
        'min_id=0',
        'ids=bad',
        'exact_name=',
        'limit=0',
        'limit=101',
        'offset=-1',
        'order=invalid',
        'unknown=1',
    ],
)
def test_invalid_query_returns_422(query_client, query):
    assert query_client.get(f'/v2/error_code?{query}').status_code == 422


def test_query_openapi_and_other_routes_are_isolated(query_client):
    paths = query_client.get('/docs/v2/openapi.json').json()['paths']
    operation = paths['/v2/error_code']['get']
    parameters = {item['name']: item for item in operation['parameters']}
    assert set(parameters) == {
        'offset',
        'limit',
        'ids',
        'order',
        'min_id',
        'max_id',
        'exact_name',
    }
    assert all(item['in'] == 'query' for item in parameters.values())
    assert parameters['ids']['schema']['type'] == 'array'
    assert parameters['ids']['description'] == '资源 ID 列表'
    assert parameters['order']['schema']['enum'] == ['asc', 'desc']
    assert parameters['order']['schema']['default'] == 'asc'
    assert parameters['limit']['schema']['maximum'] == 100
    assert 'requestBody' not in operation
    assert {item['name'] for item in paths['/v2/pet']['get']['parameters']} == {
        'ids',
        'order',
        'offset',
        'limit',
    }
    assert {
        item['name']
        for item in paths['/v2/error_code/{resource_id}']['get']['parameters']
    } == {'resource_id'}


def test_registration_preserves_function_and_binds_concrete_types():
    assert resource_query(ErrorCode)(filter_errors) is filter_errors
    (binding,) = resolve_resources([ResourceSpec(ErrorCode)])
    assert binding.query is not None
    assert binding.query.params_model is ErrorCodeQuery
    assert binding.conversion.source_type is ErrorCodeORM


def test_duplicate_registration_is_rejected():
    resource_query(ErrorCode)(filter_errors)
    with pytest.raises(ValueError, match='重复注册'):
        resource_query(ErrorCode)(filter_errors)


def test_unpublished_target_is_rejected_at_startup(monkeypatch):
    monkeypatch.setattr(
        api_module,
        '_resources',
        {
            model: spec
            for model, spec in api_module._resources.items()
            if model is not ErrorCode
        },
    )
    resource_query(ErrorCode)(filter_errors)
    with pytest.raises(ValueError, match='未发布'):
        create_app(async_sessionmaker())


def test_published_resource_outside_selected_subset_is_ignored():
    @resource_query(Pet)
    def filter_pets(
        statement: SelectOfScalar[PetORM], query: ListQuery
    ) -> SelectOfScalar[PetORM]:
        return statement

    (binding,) = resolve_resources([ResourceSpec(Skill)])
    assert binding.query is None


@pytest.mark.parametrize(
    'statement',
    [
        select(PetORM),
        select(ErrorCodeORM.id),
        select(ErrorCodeORM, ErrorCodeORM.id),
        sqlalchemy_select(ErrorCodeORM),
        None,
    ],
)
def test_invalid_filter_result_is_rejected_before_database_execution(statement):
    @resource_query(ErrorCode)
    def wrong_result(
        statement: SelectOfScalar[ErrorCodeORM], query: ListQuery
    ) -> SelectOfScalar[ErrorCodeORM]:
        return invalid_result

    invalid_result = statement
    app = create_app(async_sessionmaker(), resources=[ResourceSpec(ErrorCode)])
    with TestClient(app) as client, pytest.raises(TypeError, match='筛选'):
        client.get('/v2/error_code')


def test_missing_statement_annotations_are_rejected():
    def invalid(statement, query: ListQuery):
        return statement

    resource_query(ErrorCode)(invalid)
    with pytest.raises(TypeError, match='标注为 SelectOfScalar'):
        resolve_resources([ResourceSpec(ErrorCode)])


def test_invalid_function_signature_is_rejected():
    def invalid(statement):
        return statement

    resource_query(ErrorCode)(invalid)
    with pytest.raises(TypeError, match='两个必填位置参数'):
        resolve_resources([ResourceSpec(ErrorCode)])


def test_async_filter_is_rejected():
    async def invalid(statement, query):
        return statement

    resource_query(ErrorCode)(invalid)
    with pytest.raises(TypeError, match='同步函数'):
        resolve_resources([ResourceSpec(ErrorCode)])


@pytest.mark.parametrize(
    ('model', 'message'),
    [
        (BaseModel, '继承 ListQuery'),
        (OverriddenPagination, '公共列表字段'),
        (OverriddenOrder, '公共列表字段'),
        (ConflictingAlias, '名称冲突'),
        (ConflictingValidationAlias, '名称冲突'),
    ],
)
def test_invalid_parameter_models_are_rejected(model, message):
    def invalid(statement, query):
        return statement

    invalid.__annotations__ = {
        'statement': SelectOfScalar[ErrorCodeORM],
        'query': model,
        'return': SelectOfScalar[ErrorCodeORM],
    }
    resource_query(ErrorCode)(invalid)
    with pytest.raises(TypeError, match=message):
        resolve_resources([ResourceSpec(ErrorCode)])
