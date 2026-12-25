import asyncio

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import Session, SQLModel

from seerapi_backend import create_app
from seerapi_backend.app import create_default_app
from seerapi_backend.filters import PetQuery, SkillQuery
from seerapi_backend.resources import resolve_resources
from seerapi_models import (
    BaseStatORM,
    ElementTypeORM,
    Pet,
    PetGenderORM,
    PetMountTypeORM,
    PetORM,
    PetVipBuffORM,
    Skill,
    SkillCategoryORM,
    SkillORM,
    TypeCombinationORM,
    YieldingEvORM,
)
from seerapi_models.core.api import ResourceSpec


@pytest.fixture(scope='module')
def database(tmp_path_factory):
    path = tmp_path_factory.mktemp('builtin_queries') / 'api.db'
    engine = create_engine(f'sqlite:///{path.as_posix()}')
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all(
            [
                ElementTypeORM(id=0, name='无属性', name_en='none'),
                ElementTypeORM(id=1, name='火', name_en='fire'),
                ElementTypeORM(id=2, name='水', name_en='water'),
                TypeCombinationORM(id=0, name='无属性', name_en='none', primary_id=0),
                TypeCombinationORM(id=1, name='火', name_en='fire', primary_id=1),
                TypeCombinationORM(id=2, name='水', name_en='water', primary_id=2),
                TypeCombinationORM(
                    id=101,
                    name='火水',
                    name_en='fire_water',
                    primary_id=1,
                    secondary_id=2,
                ),
                PetGenderORM(id=0, name='无性别', description='无性别'),
                PetVipBuffORM(id=0, name='无加成', description='无加成'),
                PetMountTypeORM(id=0, name='不可骑乘', description='不可骑乘'),
                SkillCategoryORM(id=0, name='属性技能'),
            ]
        )
        stats = {'atk': 1, 'def_': 2, 'sp_atk': 3, 'sp_def': 4, 'spd': 5, 'hp': 6}
        for resource_id, type_id in ((5, 0), (3, 101), (1, 1), (4, 101), (2, 2)):
            session.add(
                PetORM(
                    id=resource_id,
                    name=f'精灵{resource_id}',
                    yielding_exp=1,
                    catch_rate=1,
                    evolution_chain_index=0,
                    releaseable=True,
                    fusion_master=False,
                    fusion_sub=False,
                    has_resistance=False,
                    resource_id=resource_id,
                    gender_id=0,
                    type_id=type_id,
                    base_stats_id=resource_id,
                    yielding_ev_id=resource_id,
                    base_stats=BaseStatORM(id=resource_id, **stats),
                    yielding_ev=YieldingEvORM(id=resource_id, **stats),
                )
            )
            session.add(
                SkillORM(
                    id=resource_id,
                    name=f'技能{resource_id}',
                    power=0,
                    max_pp=5,
                    accuracy=100,
                    crit_rate=None,
                    priority=0,
                    must_hit=False,
                    type_id=type_id,
                    category_id=0,
                )
            )
        session.commit()
    engine.dispose()
    return path


@pytest.fixture
def client(database, builtin_queries):
    engine = create_async_engine(f'sqlite+aiosqlite:///{database.as_posix()}')
    app = create_app(async_sessionmaker(engine, expire_on_commit=False))
    try:
        with TestClient(app) as client:
            yield client
    finally:
        asyncio.run(engine.dispose())


@pytest.mark.parametrize('resource', ['pet', 'skill'])
@pytest.mark.parametrize(
    ('query', 'expected'),
    [
        ('', [1, 2, 3, 4, 5]),
        ('ids=4&ids=1&ids=4', [1, 4]),
        ('ids=999', []),
        ('type_id=1', [1]),
        ('type_id=2', [2]),
        ('type_id=101', [3, 4]),
        ('type_id=0', [5]),
        ('type_id=999', []),
        ('ids=2&ids=4&type_id=101', [4]),
        ('ids=1&type_id=101', []),
        ('ids=1&ids=3&ids=4&type_id=101&offset=1&limit=1', [4]),
        ('ids=1&ids=3&ids=4&type_id=101&order=desc', [4, 3]),
    ],
)
def test_builtin_filters_with_real_conversion(client, resource, query, expected):
    response = client.get(f'/v2/{resource}?{query}')
    assert response.status_code == 200
    assert [item['id'] for item in response.json()['items']] == expected


@pytest.mark.parametrize('resource', ['pet', 'skill'])
@pytest.mark.parametrize(
    'query',
    ['ids=bad', 'ids=1&ids=', 'type_id=bad', 'limit=0', 'order=down', 'unknown=1'],
)
def test_invalid_parameters(client, resource, query):
    assert client.get(f'/v2/{resource}?{query}').status_code == 422


def test_builtin_openapi_and_details(client):
    paths = client.get('/docs/v2/openapi.json').json()['paths']
    for resource in ('pet', 'skill'):
        operation = paths[f'/v2/{resource}']['get']
        parameters = {item['name']: item for item in operation['parameters']}
        assert {'ids', 'order', 'type_id', 'name', 'offset', 'limit'} <= set(parameters)
        assert all(item['in'] == 'query' for item in parameters.values())
        assert parameters['ids']['schema']['items']['type'] == 'integer'
        assert '精确匹配' in parameters['type_id']['description']
        assert 'requestBody' not in operation
        assert client.get(f'/v2/{resource}/3').json()['type']['id'] == 101
        assert {
            item['name']
            for item in paths[f'/v2/{resource}/{{resource_id}}']['get']['parameters']
        } == {'resource_id'}


def test_registration_is_loaded_once_and_respects_resource_subset(builtin_queries):
    for _ in range(2):
        app = create_app(async_sessionmaker(), resources=[ResourceSpec(Pet)])
        assert set(app.openapi()['paths']) == {
            '/v2/metadata',
            '/v2/pet',
            '/v2/pet/{resource_id}',
        }
    bindings = {binding.resource.model: binding for binding in resolve_resources()}
    assert bindings[Pet].query.params_model is PetQuery
    assert bindings[Skill].query.params_model is SkillQuery


def test_default_factory_loads_builtin_filters(database, builtin_queries, monkeypatch):
    monkeypatch.setenv(
        'SEERAPI_DATABASE_URL', f'sqlite+aiosqlite:///{database.as_posix()}'
    )
    with TestClient(create_default_app()) as client:
        response = client.get('/v2/skill?ids=1&ids=4&type_id=101')
        assert response.status_code == 200
        assert [item['id'] for item in response.json()['items']] == [4]
