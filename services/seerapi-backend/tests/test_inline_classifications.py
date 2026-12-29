"""分类对象随主资源返回，分类查询由主资源筛选承接。"""

import asyncio

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import Session, SQLModel

from seerapi_backend import create_app
import seerapi_models as M
from seerapi_models.common import EidEffectInUseORM, EidEffectORM


def seed_categories(session):
    item_category = M.ItemCategoryORM(id=0, name='道具', max=99)
    element = M.AutocardElementTypeORM(id=0, name='中立')
    tag = M.SkillEffectTypeTagORM(id=0, name='伤害')
    param = M.SkillEffectParamORM(id=0, infos=['精灵编号'])
    session.add_all(
        [
            M.ItemORM(id=1, name='部件道具', max=99, category=item_category),
            M.ItemORM(id=2, name='普通道具', max=99, category=item_category),
            M.AutocardORM(
                id=1,
                name='卡牌',
                description='',
                level=1,
                cost=0,
                is_token=False,
                is_awakened=False,
                type=M.AutocardCardTypeORM(id=1, name='精灵卡'),
                element_type=element,
            ),
            M.AutocardRoleORM(
                pic_id=8,
                skill_id=15,
                id=1,
                name='角色',
                description='',
                health=10,
                skill_desc='',
                is_passive_skill=True,
                element_type=element,
            ),
            M.EquipORM(
                id=1,
                name='部件',
                part_type=M.EquipTypeORM(id=0, name='头部'),
                occasion=M.EquipEffectiveOccasionORM(id=0, description='所有对战'),
            ),
            M.EquipORM(id=2, name='普通部件', part_type_id=0),
            M.AbnormalEffectORM(
                id=1,
                name='状态',
                desc='说明',
                resistance=M.ResistanceCategoryORM(id=2, name='无'),
                types=[
                    M.AbnormalEffectCategoryORM(id=0, name='控制类'),
                    M.AbnormalEffectCategoryORM(id=1, name='限制类'),
                ],
            ),
            M.SkillEffectTypeORM(
                id=1,
                args_num=2,
                info='效果',
                analyze_info='效果',
                pve_effective=True,
                tags=[tag],
                params=[
                    M.SkillEffectParamInTypeORM(position=i, param=param) for i in (0, 1)
                ],
            ),
            M.SoulmarkORM(
                icon_id=42,
                id=1,
                desc='魂印',
                intensified=False,
                is_adv=False,
                tags=[M.SoulmarkTagORM(id=0, name='强攻')],
            ),
            M.PetEffectORM(
                id=1,
                name='特性',
                desc='说明',
                star_level=1,
                effect_group=M.PetEffectGroupORM(id=0, name='坚硬'),
                effect_in_use=EidEffectInUseORM(
                    effect=EidEffectORM(id=0, args_num=1),
                    effect_args=[0],
                ),
            ),
        ]
    )
    attributes = {'atk': 1, 'def_': 2, 'sp_atk': 3, 'sp_def': 4, 'spd': 5, 'hp': 6}
    session.add(
        M.MintmarkORM(
            id=1,
            name='刻印',
            desc='',
            rarity=5,
            type=M.MintmarkTypeORM(id=3, name='全能', description='全能刻印'),
            universal_part=M.UniversalPartORM(
                mintmark_class=M.MintmarkClassCategoryORM(id=0, name='系列'),
                base_attr_value=M.MintmarkBaseAttrORM(**attributes),
                max_attr_value=M.MintmarkMaxAttrORM(**attributes),
            ),
        )
    )
    session.add_all(
        [
            M.MintmarkORM(
                id=2,
                name='能力刻印',
                desc='',
                rarity=5,
                type=M.MintmarkTypeORM(id=0, name='ability', description='能力刻印'),
                ability_part=M.AbilityPartORM(
                    max_attr_value=M.MintmarkMaxAttrORM(**attributes)
                ),
            ),
            M.MintmarkORM(
                id=3,
                name='技能刻印',
                desc='',
                rarity=5,
                type=M.MintmarkTypeORM(id=1, name='skill', description='技能刻印'),
                skill_part=M.SkillPartORM(effect=0, arg=0),
            ),
        ]
    )
    # 皮肤的稀有度字典只有编号，保留外键而不补造名称。
    session.add(M.PetSkinCategoryORM(id=0))
    session.add_all(
        M.ElementTypeORM(id=i, name=f'属性{i}', name_en=f'type{i}') for i in (0, 2)
    )
    session.flush()
    session.add_all(
        M.TypeCombinationORM(id=i, name=f'组合{i}', name_en=f'type{i}', primary_id=i)
        for i in (0, 2)
    )
    session.flush()
    categories = {
        identity: M.SkillStoneCategoryORM(
            id=identity, name=f'技能石分类{identity}', type_id=identity
        )
        for identity in (0, 2)
    }
    for identity, category, rank in ((1, 0, 1), (2, 0, 2), (3, 2, 2)):
        session.add(
            M.SkillStoneORM(
                id=identity,
                name=f'技能石{identity}',
                rank=rank,
                power=rank * 10,
                max_pp=5,
                accuracy=100,
                category=categories[category],
                item=M.ItemORM(
                    id=100 + identity,
                    name=f'技能石道具{identity}',
                    max=99,
                    category=item_category,
                ),
            )
        )
    session.flush()


@pytest.fixture(scope='module')
def database(tmp_path_factory):
    path = tmp_path_factory.mktemp('inline_classifications') / 'api.db'
    engine = create_engine(f'sqlite:///{path.as_posix()}')

    @event.listens_for(engine, 'connect')
    def enable_foreign_keys(connection, _record):
        connection.execute('PRAGMA foreign_keys = ON')

    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        seed_categories(session)
        session.commit()
    yield path, engine
    engine.dispose()


@pytest.fixture
def client(database, builtin_queries):
    path, _engine = database
    engine = create_async_engine(f'sqlite+aiosqlite:///{path.as_posix()}')
    try:
        with TestClient(create_app(async_sessionmaker(engine))) as client:
            yield client
    finally:
        asyncio.run(engine.dispose())


@pytest.mark.parametrize(
    ('resource', 'query', 'field', 'expected'),
    [
        ('autocard', 'type_id=1', 'type', {'id': 1, 'name': '精灵卡'}),
        ('autocard', 'element_type_id=0', 'element_type', {'id': 0, 'name': '中立'}),
        (
            'autocard_role',
            'element_type_id=0',
            'element_type',
            {'id': 0, 'name': '中立'},
        ),
        (
            'item',
            'category_id=0&limit=1',
            'category',
            {'id': 0, 'name': '道具', 'max': 99},
        ),
        ('equip', 'part_type_id=0&limit=1', 'part_type', {'id': 0, 'name': '头部'}),
        ('equip', 'occasion_id=0', 'occasion', {'id': 0, 'description': '所有对战'}),
        (
            'mintmark',
            'mintmark_class_id=0',
            'mintmark_class',
            {'id': 0, 'name': '系列'},
        ),
        (
            'abnormal_effect',
            'type_id=0',
            'types',
            [{'id': 0, 'name': '控制类'}, {'id': 1, 'name': '限制类'}],
        ),
        ('skill_effect_type', 'tag_id=0', 'tags', [{'id': 0, 'name': '伤害'}]),
        ('soulmark', 'tag_id=0', 'tags', [{'id': 0, 'name': '强攻'}]),
        ('pet_effect', 'effect_group_id=0', 'effect_group', {'id': 0, 'name': '坚硬'}),
    ],
)
def test_filtered_resources_include_persisted_classification(
    client, resource, query, field, expected
):
    response = client.get(f'/v2/{resource}?{query}')
    assert response.status_code == 200, response.text
    items = response.json()['items']
    assert len(items) == 1
    assert items[0][field] == expected
    detail = client.get(f'/v2/{resource}/1')
    assert detail.status_code == 200
    assert detail.json()[field] == expected
    # 错误分类编号不能退化为未筛选的列表。
    parameter = query.split('=', 1)[0]
    empty = client.get(f'/v2/{resource}?{parameter}=999').json()
    assert empty['total'] == 0
    assert empty['items'] == []


def test_parameter_metadata_is_embedded_and_filter_does_not_duplicate_effects(client):
    response = client.get('/v2/skill_effect_type?tag_id=0&pve_effective=true')
    assert response.status_code == 200
    body = response.json()
    assert body['total'] == 1
    assert len(body['items']) == 1
    assert body['items'][0]['params'] == [
        {'position': position, 'param': {'id': 0, 'infos': ['精灵编号']}}
        for position in (0, 1)
    ]


def test_filters_combine_before_pagination(client):
    assert client.get('/v2/autocard?type_id=2&element_type_id=0').json()['items'] == []
    assert client.get('/v2/equip?part_type_id=0&occasion_id=1').json()['items'] == []
    page = client.get('/v2/item?category_id=0&offset=1&limit=1').json()
    assert page['total'] == 5
    assert [row['id'] for row in page['items']] == [2]


def test_nullable_classification_returns_null(client):
    response = client.get('/v2/equip/2')
    assert response.status_code == 200
    assert response.json()['occasion'] is None
    assert response.json()['part_type'] == {'id': 0, 'name': '头部'}


@pytest.mark.parametrize(
    ('type_id', 'identity', 'name', 'description'),
    [
        (0, 2, 'ability', '能力刻印'),
        (1, 3, 'skill', '技能刻印'),
        (3, 1, '全能', '全能刻印'),
    ],
)
def test_mintmark_type_filter_preserves_dictionary_fields(
    client, type_id, identity, name, description
):
    response = client.get('/v2/mintmark', params={'type_id': type_id})
    assert response.status_code == 200, response.text
    items = response.json()['items']
    assert [row['id'] for row in items] == [identity]
    assert items[0]['type'] == {
        'id': type_id,
        'name': name,
        'description': description,
    }


def test_mintmark_type_filter_combines_with_series_and_pagination(client):
    assert [
        row['id']
        for row in client.get('/v2/mintmark?type_id=3&mintmark_class_id=0').json()[
            'items'
        ]
    ] == [1]
    assert (
        client.get('/v2/mintmark?type_id=0&mintmark_class_id=0').json()['items'] == []
    )
    out_of_range = client.get('/v2/mintmark?type_id=0&offset=1&limit=1').json()
    assert out_of_range['total'] == 1
    assert out_of_range['items'] == []
    assert client.get('/v2/mintmark?type_id=999').json()['items'] == []
    assert client.get('/v2/mintmark?type_id=invalid').status_code == 422


def test_dictionary_endpoints_are_absent_but_nested_schemas_remain(client):
    schema = client.get('/docs/v2/openapi.json').json()
    for name in (
        'autocard_cardtype',
        'autocard_element_type',
        'item_category',
        'equip_type',
        'equip_effective_occasion',
        'mintmark_type',
        'abnormal_effect_type',
        'skill_effect_type_tag',
        'skill_effect_param',
        'soulmark_tag',
        'pet_effect_group',
        'pet_skin_category',
        'skill_stone_category',
    ):
        assert f'/v2/{name}' not in schema['paths']
        assert client.get(f'/v2/{name}/0').status_code == 404
    # 刻印系列已显式发布；其他内嵌字典仍不单独发布。
    assert '/v2/mintmark_class' in schema['paths']
    schemas = schema['components']['schemas']
    assert set(schemas['ItemCategory']['properties']) == {'id', 'name', 'max'}
    assert set(schemas['EquipEffectiveOccasion']['properties']) == {'id', 'description'}
    assert set(schemas['SkillEffectParam']['properties']) == {'id', 'infos'}
    assert set(schemas['MintmarkType']['properties']) == {'id', 'name', 'description'}
    assert 'type_id' in {
        parameter['name']
        for parameter in schema['paths']['/v2/mintmark']['get']['parameters']
    }
    assert 'category_id' in schemas['PetSkin']['properties']
    assert 'category' not in schemas['PetSkin']['properties']
    assert set(schemas['SkillStoneCategory']['properties']) == {'id', 'name', 'type'}
    assert schemas['SkillStone']['properties']['category']['$ref'].endswith(
        '/SkillStoneCategory'
    )


@pytest.mark.parametrize(
    ('params', 'expected'),
    [
        ({'category_id': 0}, [1, 2]),
        ({'category_id': 0, 'rank': 2}, [2]),
        ({'category_id': 0, 'offset': 1, 'limit': 1}, [2]),
        ({'category_id': 0, 'type_id': 0}, [1, 2]),
        ({'category_id': 0, 'type_id': 2}, []),
        ({'category_id': 999}, []),
        ({'type_id': 2}, [3]),
    ],
)
def test_skill_stone_classification_search(client, params, expected):
    response = client.get('/v2/skill_stone', params=params)
    assert response.status_code == 200, response.text
    items = response.json()['items']
    assert [item['id'] for item in items] == expected
    for item in items:
        category = item['category']
        assert set(category) == {'id', 'name', 'type'}
        assert category['name'] == f'技能石分类{category["id"]}'
        assert category['type']['id'] == category['id']
        assert category['type']['url'].endswith(
            f'/element_type_combination/{category["id"]}'
        )
        detail = client.get(f'/v2/skill_stone/{item["id"]}')
        assert detail.status_code == 200
        assert detail.json()['category'] == category


def test_skill_stone_category_rejects_invalid_filter_and_foreign_key(client, database):
    assert client.get('/v2/skill_stone?category_id=invalid').status_code == 422
    _path, engine = database
    with engine.begin() as connection, pytest.raises(IntegrityError):
        connection.execute(
            M.SkillStoneORM.__table__.update()
            .where(M.SkillStoneORM.id == 1)
            .values(category_id=999)
        )


def test_dictionary_foreign_key_is_enforced(database):
    _path, engine = database
    with engine.begin() as connection, pytest.raises(IntegrityError):
        connection.execute(
            M.ItemORM.__table__.update()
            .where(M.ItemORM.id == 1)
            .values(category_id=999)
        )
