import asyncio

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import raiseload
from sqlmodel import Session, SQLModel, create_engine, select

from seerapi_backend import create_app
import seerapi_models as M
from seerapi_models.core.api import get_api_resource


def seed_skins(session):
    session.add_all(
        [
            M.PetGenderORM(id=0, name='无性别', description='无性别'),
            M.PetMountTypeORM(id=0, name='无', description='无'),
            M.PetVipBuffORM(id=0, name='无', description='无'),
            M.ElementTypeORM(id=0, name='无', name_en='none'),
            M.PetSkinCategoryORM(id=0),
            M.PetSkinSeriesORM(id=0, name='零编号系列'),
            M.PetSkinSeriesORM(id=1, name='第一系列'),
            M.PetSkinSeriesORM(id=2, name='第二系列'),
        ]
    )
    session.flush()
    session.add_all(
        [
            M.TypeCombinationORM(id=0, name='无', name_en='none', primary_id=0),
            M.PetSkinSeriesSubTypeORM(id=0, name='零编号子类型', series_id=0),
            M.PetSkinSeriesSubTypeORM(id=1001, name='第一子类型', series_id=1),
            M.PetSkinSeriesSubTypeORM(id=1002, name='第二子类型', series_id=1),
            M.PetSkinSeriesSubTypeORM(id=2001, name='另一系列子类型', series_id=2),
        ]
    )
    session.flush()
    stats = {'atk': 1, 'def_': 2, 'sp_atk': 3, 'sp_def': 4, 'spd': 5, 'hp': 6}
    for identity in (1, 2):
        session.add(
            M.PetORM(
                id=identity,
                name=f'精灵{identity}',
                yielding_exp=1,
                catch_rate=1,
                evolution_chain_index=0,
                releaseable=True,
                fusion_master=False,
                fusion_sub=False,
                has_resistance=False,
                resource_id=identity,
                gender_id=0,
                type_id=0,
                base_stats=M.BaseStatORM(id=identity, **stats),
                yielding_ev=M.YieldingEvORM(id=identity, **stats),
            )
        )
    session.flush()
    for identity, series, sub_type, pet, name in (
        (1, 1, 1001, 1, '限定甲'),
        (2, 1, 1001, 2, '限定乙'),
        (3, 1, 1002, 1, '第二子类型皮肤'),
        (4, 1, None, 1, '直接归属系列'),
        (5, 2, 2001, 1, '另一系列皮肤'),
        (6, None, None, 1, '无系列皮肤'),
        (7, 0, 0, 1, '零编号皮肤'),
    ):
        session.add(
            M.PetSkinORM(
                id=identity,
                name=name,
                resource_id=identity,
                pet_id=pet,
                category_id=0,
                series_id=series,
                sub_type_id=sub_type,
            )
        )


@pytest.fixture(scope='module')
def database(tmp_path_factory):
    path = tmp_path_factory.mktemp('pet_skin_series') / 'api.db'
    engine = create_engine(f'sqlite:///{path.as_posix()}')

    @event.listens_for(engine, 'connect')
    def enable_foreign_keys(connection, _record):
        connection.execute('PRAGMA foreign_keys = ON')

    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        # 精灵与种族值记录互相引用，种子事务提交时统一检查外键。
        session.connection().exec_driver_sql('PRAGMA defer_foreign_keys = ON')
        seed_skins(session)
        session.commit()
    try:
        yield path, engine
    finally:
        engine.dispose()


@pytest.fixture
def client(database, builtin_queries):
    path, _engine = database
    engine = create_async_engine(f'sqlite+aiosqlite:///{path.as_posix()}')
    try:
        app = create_app(
            async_sessionmaker(engine), resources=[get_api_resource(M.PetSkin)]
        )
        with TestClient(app) as client:
            yield client
    finally:
        asyncio.run(engine.dispose())


@pytest.mark.parametrize(
    ('params', 'expected'),
    [
        ({'series_id': 1}, [1, 2, 3, 4]),
        ({'sub_type_id': 1001}, [1, 2]),
        ({'series_id': 1, 'sub_type_id': 1001}, [1, 2]),
        ({'series_id': 2, 'sub_type_id': 1001}, []),
        ({'series_id': 0, 'sub_type_id': 0}, [7]),
        ({'series_id': 999}, []),
        ({'sub_type_id': 999}, []),
        ({'series_id': 1, 'sub_type_id': 1}, []),
        ({'series_id': 1, 'offset': 1, 'limit': 2}, [2, 3]),
        ({'series_id': 1, 'sub_type_id': 1001, 'pet_id': 2, 'name': '限定'}, [2]),
    ],
)
def test_skin_search_by_series_and_sub_type(client, params, expected):
    response = client.get('/v2/pet_skin', params=params)
    assert response.status_code == 200, response.text
    assert [item['id'] for item in response.json()['items']] == expected


def test_list_and_detail_embed_persisted_classification_names(client):
    listing = client.get('/v2/pet_skin?series_id=1&sub_type_id=1001')
    assert listing.status_code == 200
    assert listing.json()['total'] == 2
    for item in listing.json()['items']:
        detail = client.get(f'/v2/pet_skin/{item["id"]}')
        assert detail.status_code == 200
        assert detail.json() == item
        assert item['series'] == {'id': 1, 'name': '第一系列'}
        assert item['sub_type'] == {'id': 1001, 'name': '第一子类型'}


def test_skin_without_series_or_sub_type_preserves_null(client):
    direct = client.get('/v2/pet_skin/4').json()
    assert direct['series'] == {'id': 1, 'name': '第一系列'}
    assert direct['sub_type'] is None
    unclassified = client.get('/v2/pet_skin/6').json()
    assert unclassified['series'] is None
    assert unclassified['sub_type'] is None


@pytest.mark.parametrize('parameter', ['series_id', 'sub_type_id'])
def test_skin_search_rejects_invalid_ids(client, parameter):
    assert client.get('/v2/pet_skin', params={parameter: 'invalid'}).status_code == 422


def test_openapi_exposes_embedded_models_and_filter_parameters(client):
    schema = client.get('/docs/v2/openapi.json').json()
    models = schema['components']['schemas']
    for model in ('PetSkinSeries', 'PetSkinSeriesSubType'):
        assert set(models[model]['properties']) == {'id', 'name'}
    for resource in ('pet_skin_series', 'pet_skin_series_sub_type'):
        assert f'/v2/{resource}' not in schema['paths']
        assert client.get(f'/v2/{resource}/1').status_code == 404
    parameters = {
        parameter['name']: parameter
        for parameter in schema['paths']['/v2/pet_skin']['get']['parameters']
    }
    for parameter in ('series_id', 'sub_type_id'):
        assert {'type': 'integer'} in parameters[parameter]['schema']['anyOf']
    assert '完整 ID' in parameters['sub_type_id']['description']


@pytest.mark.parametrize('field', ['series_id', 'sub_type_id'])
def test_skin_classification_foreign_keys_are_enforced(database, field):
    _path, engine = database
    with engine.begin() as connection, pytest.raises(IntegrityError):
        connection.execute(
            M.PetSkinORM.__table__.update()
            .where(M.PetSkinORM.id == 1)
            .values(**{field: 999})
        )


@pytest.mark.anyio
async def test_conversion_loads_classifications_before_detaching(database):
    path, _engine = database
    engine = create_async_engine(f'sqlite+aiosqlite:///{path.as_posix()}')
    try:
        async with async_sessionmaker(engine)() as session:
            rows = (
                await session.scalars(
                    select(M.PetSkinORM)
                    .options(raiseload('*'))
                    .order_by(M.PetSkinORM.id)
                )
            ).all()
            result = await M.to_api(rows, session=session)
            session.expunge_all()
        assert result[0].series.model_dump() == {'id': 1, 'name': '第一系列'}
        assert result[0].sub_type.model_dump() == {'id': 1001, 'name': '第一子类型'}
        assert result[5].series is None
    finally:
        await engine.dispose()
