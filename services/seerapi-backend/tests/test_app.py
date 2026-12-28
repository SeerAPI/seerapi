import asyncio

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import Session

from seerapi_backend.app import create_app, create_default_app
from seerapi_models import ErrorCode, ErrorCodeORM, Pet
from seerapi_models.core.api import (
    ResourceGroup,
    ResourceSpec,
    get_api_resource,
    get_api_resources,
)


@pytest.fixture
def client(tmp_path):
    database = tmp_path / 'api.db'
    engine = create_engine(f'sqlite:///{database.as_posix()}')
    ErrorCodeORM.__table__.create(engine)
    with Session(engine) as session:
        session.add_all(
            [
                ErrorCodeORM(id=3, name='第三条', message='消息三'),
                ErrorCodeORM(id=1, name='第一条', message='消息一'),
                ErrorCodeORM(id=2, name='第二条', message='消息二'),
            ]
        )
        session.commit()
    engine.dispose()

    async_engine = create_async_engine(f'sqlite+aiosqlite:///{database.as_posix()}')
    app = create_app(
        async_sessionmaker(async_engine, expire_on_commit=False),
        resources=[get_api_resource(ErrorCode)],
    )
    with TestClient(app) as client:
        yield client
    asyncio.run(async_engine.dispose())


def test_list_and_detail_use_actual_database_and_conversion(client):
    response = client.get('/v2/error_code?offset=1&limit=1')
    assert response.status_code == 200
    assert response.json() == {
        'total': 3,
        'offset': 1,
        'limit': 1,
        'items': [{'id': 2, 'name': '第二条', 'message': '消息二'}],
    }
    assert response.headers['Link'] == (
        '</v2/error_code?offset=0&limit=1>; rel="first", '
        '</v2/error_code?offset=0&limit=1>; rel="prev", '
        '</v2/error_code?offset=2&limit=1>; rel="next", '
        '</v2/error_code?offset=2&limit=1>; rel="last"'
    )
    assert client.get('/v2/error_code/1').json() == {
        'id': 1,
        'name': '第一条',
        'message': '消息一',
    }
    out_of_range = client.get('/v2/error_code?offset=3')
    assert out_of_range.json() == {
        'total': 3,
        'offset': 3,
        'limit': 20,
        'items': [],
    }
    assert out_of_range.headers['Link'] == (
        '</v2/error_code?offset=0&limit=20>; rel="first", '
        '</v2/error_code?offset=0&limit=20>; rel="prev", '
        '</v2/error_code?offset=0&limit=20>; rel="last"'
    )
    assert client.get('/v2/error_code/999').status_code == 404
    assert client.post('/v2/error_code').status_code == 405
    assert client.get('/v2/pet_gender').status_code == 404


@pytest.mark.parametrize('query', ['limit=0', 'limit=101', 'offset=-1', 'unknown=1'])
def test_pagination_validation(client, query):
    assert client.get(f'/v2/error_code?{query}').status_code == 422


def test_openapi_has_concrete_models_and_stable_operation_ids(client):
    schema = client.get('/docs/v2/openapi.json').json()
    listing = schema['paths']['/v2/error_code']['get']
    detail = schema['paths']['/v2/error_code/{resource_id}']['get']
    assert listing['operationId'] == 'list_error_code'
    assert detail['operationId'] == 'get_error_code'
    ok_response = listing['responses']['200']
    assert 'Link' in ok_response['headers']
    assert ok_response['headers']['Link']['schema'] == {'type': 'string'}
    response = ok_response['content']['application/json']['schema']
    assert response['$ref'] == '#/components/schemas/Page_ErrorCode_'
    page_schema = schema['components']['schemas']['Page_ErrorCode_']
    assert set(page_schema['properties']) == {'total', 'offset', 'limit', 'items'}
    assert page_schema['properties']['items']['type'] == 'array'
    assert (
        page_schema['properties']['items']['items']['$ref']
        == '#/components/schemas/ErrorCode'
    )
    assert set(schema['components']['schemas']['ErrorCode']['properties']) == {
        'id',
        'name',
        'message',
    }


def test_default_app_requires_explicit_database_url(monkeypatch):
    monkeypatch.delenv('SEERAPI_DATABASE_URL', raising=False)
    with pytest.raises(RuntimeError, match='SEERAPI_DATABASE_URL'):
        create_default_app()


def test_builtin_resource_schemas_can_be_generated_without_database():
    app = create_app(async_sessionmaker())
    schema = app.openapi()
    assert set(schema['paths']) == {
        '/v2/metadata',
        *(
            f'/v2/{spec.model.resource_name()}{suffix}'
            for spec in get_api_resources()
            for suffix in ('', '/{resource_id}')
        ),
    }
    assert 'PetGender' in schema['components']['schemas']
    assert '/v2/pet_gender' not in schema['paths']


def test_scalar_docs_served_at_v2_path(client):
    response = client.get('/docs/v2')
    assert response.status_code == 200
    assert 'Scalar.createApiReference' in response.text
    assert '/docs/v2/openapi.json' in response.text
    for legacy_path in ('/docs', '/openapi.json', '/redoc'):
        assert client.get(legacy_path).status_code == 404


def test_openapi_metadata_tags_groups_and_descriptions():
    app = create_app(async_sessionmaker())
    schema = app.openapi()

    info = schema['info']
    assert info['title'] == 'SeerAPI'
    assert info['version'] == '2'
    assert info['summary']
    assert info['description']
    assert info['license']['name'] == 'MITNC-1.0'
    assert schema['externalDocs']['url'] == 'https://github.com/SeerAPI/seerapi'

    tags_by_name = {tag['name']: tag for tag in schema['tags']}
    expected_tags = {
        'metadata',
        *(spec.model.resource_name() for spec in get_api_resources()),
    }
    assert set(tags_by_name) == expected_tags
    for tag_name, tag in tags_by_name.items():
        assert tag.get('x-displayName'), f'{tag_name} 缺少 x-displayName'
        assert tag.get('description'), f'{tag_name} 缺少 description'

    tag_groups = schema['x-tagGroups']
    assert [group['name'] for group in tag_groups] == [g.value for g in ResourceGroup]
    grouped_tags = [tag for group in tag_groups for tag in group['tags']]
    assert len(grouped_tags) == len(set(grouped_tags))
    assert set(grouped_tags) == expected_tags
    assert tag_groups[0]['tags'][0] == 'metadata'

    for path, path_item in schema['paths'].items():
        op = path_item['get']
        assert len(op['tags']) == 1
        assert op['tags'][0] in tags_by_name
        assert op.get('summary'), f'{path} 缺少 summary'
        assert op.get('description'), f'{path} 缺少 description'
        assert '<br' not in op['description'].lower()
        ok_resp = op['responses']['200']
        assert ok_resp['description'] != 'Successful Response'
        assert {'ETag', 'Cache-Control'} <= ok_resp['headers'].keys()
        assert {'ETag', 'Cache-Control'} <= op['responses']['304']['headers'].keys()
        if path.endswith('/{resource_id}'):
            path_params = [p for p in op['parameters'] if p['in'] == 'path']
            assert len(path_params) == 1
            assert path_params[0]['description']
        elif path != '/v2/metadata':
            assert 'Link' in ok_resp['headers']


def test_openapi_tags_and_groups_trim_to_selected_resources():
    app = create_app(
        async_sessionmaker(),
        resources=[get_api_resource(Pet), ResourceSpec(ErrorCode)],
    )
    schema = app.openapi()

    tag_names = [tag['name'] for tag in schema['tags']]
    assert tag_names == ['metadata', 'pet', 'error_code']
    assert schema['x-tagGroups'] == [
        {'name': ResourceGroup.SYSTEM.value, 'tags': ['metadata']},
        {'name': ResourceGroup.PET.value, 'tags': ['pet']},
        {'name': '其他', 'tags': ['error_code']},
    ]
