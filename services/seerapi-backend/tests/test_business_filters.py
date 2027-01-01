import asyncio
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.dialects import sqlite
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import Session, SQLModel, create_engine, select

from seerapi_backend import ListQuery, create_app
from seerapi_backend.resources import resolve_resources
import seerapi_models as M
from seerapi_models.common import EidEffectInUseORM, EidEffectORM, SkillEffectInUseORM
from seerapi_models.pet.pet import SkillInPetORM

START = datetime(2026, 10, 30, tzinfo=UTC)
END = START + timedelta(days=1)


@pytest.mark.parametrize('resource', [binding.name for binding in resolve_resources()])
def test_every_business_parameter_builds_a_valid_predicate(resource, builtin_queries):
    binding = next(item for item in resolve_resources() if item.name == resource)
    model = binding.query.params_model
    statement = select(binding.conversion.source_type)
    assert binding.query.apply(statement, model()) is statement
    business_fields = set(model.model_fields) - set(ListQuery.model_fields)
    schema = model.model_json_schema()
    for name in business_fields:
        choices = schema['properties'][name]['anyOf']
        field = next(choice for choice in choices if choice.get('type') != 'null')
        if '$ref' in field:
            ref_name = field['$ref'].rsplit('/', 1)[-1]
            sample = schema['$defs'][ref_name]['enum'][0]
        else:
            sample = {
                'integer': 1,
                'number': 1.0,
                'boolean': False,
                'string': '示例',
            }.get(field.get('type'), 'easy')
        if name == 'active_at':
            sample = START
        query = model.model_validate({name: sample})
        filtered = binding.query.apply(statement, query)
        assert filtered.whereclause is not None, (resource, name)
        assert (
            filtered.column_descriptions[0]['entity'] is binding.conversion.source_type
        )
        filtered.compile(dialect=sqlite.dialect())


def seed_pets_and_skills(session):
    session.add_all(
        [
            M.PetGenderORM(id=0, name='无性别', description='无性别'),
            M.PetMountTypeORM(id=0, name='无', description='无'),
            M.PetVipBuffORM(id=0, name='无', description='无'),
            M.ElementTypeORM(id=0, name='无', name_en='none'),
            M.TypeCombinationORM(id=0, name='无', name_en='none', primary_id=0),
            M.SkillCategoryORM(id=0, name='属性技能'),
            M.PeakPoolORM(id=1, count=1, start_time=START, end_time=END),
            M.PeakPoolORM(
                id=2, count=2, start_time=END, end_time=END + timedelta(days=1)
            ),
        ]
    )
    stats = {'atk': 1, 'def_': 2, 'sp_atk': 3, 'sp_def': 4, 'spd': 5, 'hp': 6}
    pets = []
    for identity in (1, 2, 3):
        pet = M.PetORM(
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
            peak_pool_id=1 if identity < 3 else 2,
            main_form_id=1 if identity < 3 else None,
            form_index=identity - 1 if identity < 3 else None,
        )
        session.add(pet)
        pets.append(pet)
    effect = M.SkillEffectTypeORM(
        id=1, args_num=0, info='效果', analyze_info='效果', pve_effective=False
    )
    for identity, power in ((10, 0), (11, 100), (12, 200)):
        session.add(
            M.SkillORM(
                id=identity,
                name=f'技能{identity}',
                power=power,
                max_pp=5,
                accuracy=100,
                priority=0,
                must_hit=identity == 12,
                type_id=0,
                category_id=0,
                skill_effects=[
                    SkillEffectInUseORM(
                        info='效果', analyze_info='效果', args=[], effect=effect
                    )
                    for _ in range(2 if identity == 10 else 0)
                ],
            )
        )
    return pets


def seed_items(session, pets):
    session.add(M.ItemCategoryORM(id=0, name='道具', max=99))
    for identity in (100, 101, 102, 201, 202, 203):
        session.add(
            M.ItemORM(id=identity, name=f'道具{identity}', max=99, category_id=0)
        )
    session.add_all(
        M.SkillActivationItemORM(id=identity, name=f'激活{identity}', item_number=1)
        for identity in (100, 101, 102)
    )
    # 100 同时含 (精灵 1, 技能 10) 和 (精灵 2, 技能 11)，但不含 (1, 11)。
    session.add_all(
        SkillInPetORM(pet_id=pet, skill_id=skill, skill_activation_item_id=item)
        for pet, skill, item in (
            (1, 10, 100),
            (2, 10, 100),
            (2, 11, 100),
            (1, 11, 101),
            (3, 10, 102),
        )
    )
    session.add_all(
        [
            M.GemGenCategoryORM(id=1),
            M.GemGenCategoryORM(id=2),
            M.GemCategoryORM(id=11, name='一代', generation_id=1),
            M.GemCategoryORM(id=22, name='二代', generation_id=2),
            M.GemORM(
                id=201,
                name='闪光宝石',
                level=1,
                category_id=11,
                gen1_part=M.GemGen1PartORM(
                    id=201,
                    inlay_rate=0.5,
                    equivalent_level1_count=1,
                    fail_compensate_level_start=0,
                    fail_compensate_level_end=1,
                ),
            ),
            M.GemORM(
                id=202,
                name='闪光宝石',
                level=2,
                category_id=22,
                gen2_part=M.GemGen2PartORM(id=202, upgrade_cost=0),
            ),
            M.GemORM(
                id=203,
                name='普通宝石',
                level=3,
                category_id=22,
                gen2_part=M.GemGen2PartORM(id=203, upgrade_cost=10),
            ),
            M.MintmarkTypeORM(id=1, name='技能', description='技能刻印'),
            M.MintmarkORM(
                id=301,
                name='闪光刻印',
                desc='',
                rarity=5,
                type_id=1,
                pets=pets[:2],
                skill_part=M.SkillPartORM(id=301, effect=0, arg=0),
            ),
            M.MintmarkORM(
                id=302,
                name='普通刻印',
                desc='',
                rarity=4,
                type_id=1,
                skill_part=M.SkillPartORM(id=302, effect=1, arg=None),
            ),
        ]
    )


def seed_ranges_and_factor_designs(session):
    session.add_all(
        [
            M.AchievementTypeORM(id=0, name='成就类型', point_total=30),
            M.AchievementBranchORM(
                id=0, name='成就分支', point_total=30, is_series=False, type_id=0
            ),
            M.AchievementTypeORM(id=1, name='其他类型', point_total=0),
            M.AchievementBranchORM(
                id=1, name='其他分支', point_total=0, is_series=True, type_id=1
            ),
            EidEffectORM(id=1, args_num=0),
        ]
    )
    for identity, point in enumerate((0, 10, 20), start=1):
        session.add(
            M.AchievementORM(
                id=identity,
                name=f'成就{identity}',
                proicon=identity,
                point=point,
                desc='',
                is_hide=identity == 3,
                is_ability_bonus=False,
                type_id=0,
                branch_id=0,
            )
        )
    for identity, uses in enumerate((0, 5, 10), start=401):
        session.add(
            M.ItemORM(id=identity, name=f'能量珠{identity}', max=99, category_id=0)
        )
        session.add(
            M.EnergyBeadORM(
                id=identity,
                name=f'能量珠{identity}',
                desc='',
                idx=1 if uses < 10 else 2,
                use_count=uses,
                effect_in_use=EidEffectInUseORM(eid=1, effect_args=[]),
            )
        )
    for identity, pet_id, levels in (
        (1, 1, ('easy', 'hard')),
        (2, 2, ('easy',)),
        (3, 1, ('hard',)),
    ):
        item_id = 500 + identity
        session.add(
            M.ItemORM(id=item_id, name=f'因子{identity}', max=99, category_id=0)
        )
        session.add(
            M.FactorDesignORM(
                id=identity,
                achievement_id=1 if identity == 1 else None,
                mintmark_reward_id=301 if identity == 3 else None,
                reward=M.FactorORM(
                    id=item_id,
                    name=f'因子{identity}',
                    pet_limit=True,
                    pet_consume=10,
                    pet_id=pet_id,
                    need_pet_id=3,
                ),
                difficulties=[
                    M.FactorDesignDifficultyORM(
                        level=M.FactorDesignLevel(level),
                        position=position,
                        reward_count=1,
                        tasks=[
                            M.FactorDesignTaskORM(
                                desc='BOSS',
                                is_single_pet=True,
                                position=0,
                                boss_pet_id=3,
                            )
                        ],
                    )
                    for position, level in enumerate(levels)
                ],
            )
        )


@pytest.fixture(scope='module')
def database(tmp_path_factory):
    path = tmp_path_factory.mktemp('business_filters') / 'api.db'
    engine = create_engine(f'sqlite:///{path.as_posix()}')
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        pets = seed_pets_and_skills(session)
        seed_items(session, pets)
        seed_ranges_and_factor_designs(session)
        session.add_all(
            [
                M.PetArchiveStoryBookORM(
                    id=0,
                    name='故事%册',
                    entries=[
                        M.PetArchiveStoryEntryORM(id=i, content=f'故事{i}', pet_id=i)
                        for i in (1, 2)
                    ],
                ),
                M.PetArchiveStoryBookORM(id=1, name='故事册'),
            ]
        )
        session.add_all(
            [
                M.ErrorCodeORM(id=1, name='电%_/光', message='保留文本'),
                M.ErrorCodeORM(id=2, name='电ABC光', message='其他文本'),
                M.ErrorCodeORM(id=3, name='冰光', message='其他文本'),
                M.ActivityORM(
                    id=0, name='常驻', is_show=False, sort_order=0, type_id=0
                ),
                M.ActivityORM(
                    id=1,
                    name='当前',
                    start_time=START,
                    end_time=END,
                    is_show=True,
                    sort_order=1,
                    type_id=0,
                ),
                M.ActivityORM(
                    id=2,
                    name='未来',
                    start_time=END,
                    is_show=False,
                    sort_order=2,
                    type_id=1,
                ),
                M.ActivityORM(
                    id=3,
                    name='过去',
                    end_time=START,
                    is_show=True,
                    sort_order=3,
                    type_id=1,
                ),
                M.SoulmarkORM(
                    icon_id=42,
                    id=1,
                    desc='普通魂印',
                    intensified=False,
                    is_adv=False,
                    pve_effective=False,
                ),
                M.SoulmarkORM(
                    icon_id=42,
                    id=2,
                    desc='高级魂印',
                    intensified=True,
                    is_adv=True,
                    pve_effective=True,
                ),
                M.SoulmarkORM(
                    icon_id=42,
                    id=3,
                    desc='未知魂印',
                    intensified=False,
                    is_adv=False,
                    pve_effective=None,
                ),
                M.PetPartnerCategoryORM(
                    id=1,
                    name='王联伙伴',
                    description='按单只精灵开启',
                    is_group_unlock=False,
                ),
                M.PetPartnerCategoryORM(
                    id=2,
                    name='契约伙伴',
                    description='整组一次性开启',
                    is_group_unlock=True,
                ),
                M.PetPartnerORM(
                    id=1,
                    name='雷电传承',
                    category_id=1,
                    cost_item_id=100,
                    cost_count=3,
                    diamond_cost=68,
                    bitbuf=4364,
                    choice=1,
                ),
                M.PetPartnerORM(
                    id=2,
                    name='沐焰莲华',
                    category_id=2,
                    cost_item_id=101,
                    cost_count=6,
                    diamond_cost=None,
                    bitbuf=11018,
                    choice=32,
                ),
                M.PetPartnerMemberORM(
                    id=1,
                    partner_id=1,
                    position=0,
                    pet_id=1,
                    before_soulmark_id=1,
                    after_soulmark_id=2,
                ),
                M.PetPartnerMemberSkillLink(
                    member_id=1,
                    skill_id=11,
                    position=0,
                ),
            ]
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


@pytest.mark.parametrize(
    ('resource', 'params', 'expected'),
    [
        ('error_code', {'name': '%'}, [1]),
        ('error_code', {'name': '_/'}, [1]),
        ('error_code', {'name': '电', 'message': '保留'}, [1]),
        ('error_code', {'name': "' OR 1=1 --"}, []),
        ('error_code', {'name': '光', 'offset': 1, 'limit': 1}, [2]),
        ('activity', {'is_show': False, 'type_id': 0}, [0]),
        ('activity', {'active_at': START.isoformat()}, [0, 1]),
        ('activity', {'active_at': END.isoformat()}, [0, 2]),
        ('activity', {'active_at': '2026-10-30T08:00:00+08:00'}, [0, 1]),
        ('activity', {'active_at': START.isoformat(), 'is_show': True}, [1]),
        ('peak_pool', {'active_at': START.isoformat(), 'pet_id': 2}, [1]),
        ('peak_pool', {'active_at': END.isoformat(), 'pet_id': 2}, []),
        ('skill', {'min_power': 0, 'max_power': 100, 'must_hit': False}, [10, 11]),
        ('skill', {'min_power': 100, 'max_power': 100}, [11]),
        ('skill', {'effect_id': 1, 'pet_id': 2}, [10]),
        ('skill_activation_item', {'pet_id': 1, 'skill_id': 11}, [101]),
        ('skill_activation_item', {'skill_id': 10, 'offset': 1, 'limit': 1}, [102]),
        ('skill_activation_item', {'pet_id': 99}, []),
        ('gem', {'generation_id': 2, 'name': '闪光'}, [202]),
        ('gem_gen1', {'name': '闪光', 'category_id': 11, 'level': 1}, [201]),
        ('gem_gen2', {'name': '闪光', 'level': 2, 'category_id': 22}, [202]),
        ('gem_gen2', {'category_id': 11}, []),
        (
            'skill_mintmark',
            {'name': '闪光', 'rarity': 5, 'pet_id': 2, 'effect': 0, 'arg': 0},
            [301],
        ),
        ('skill_mintmark', {'pet_id': 3}, []),
        ('soulmark', {'description': '魂印', 'pve_effective': False}, [1]),
        ('soulmark', {'is_adv': False}, [1, 3]),
        ('achievement', {}, [1, 2, 3]),
        ('achievement_type', {}, [0, 1]),
        ('achievement_type', {'name': '成就'}, [0]),
        ('achievement_type', {'ids': [999]}, []),
        ('achievement_branch', {'name': '其他'}, [1]),
        ('achievement_branch', {'offset': 1, 'limit': 1}, [1]),
        ('pet_archive_story_book', {'name': '%'}, [0]),
        ('pet_archive_story_book', {'name': '故事', 'offset': 1, 'limit': 1}, [1]),
        ('pet', {'main_form_id': 1}, [1, 2]),
        ('pet', {'main_form_id': 3}, []),
        ('pet', {'has_multi_form': True}, [1, 2]),
        ('pet', {'has_multi_form': False}, [3]),
        ('achievement', {'min_point': 10}, [2, 3]),
        ('achievement', {'max_point': 10}, [1, 2]),
        ('achievement', {'min_point': 0, 'max_point': 0}, [1]),
        ('achievement', {'min_point': 10, 'max_point': 10}, [2]),
        ('achievement', {'min_point': 11, 'max_point': 19}, []),
        (
            'achievement',
            {
                'min_point': 0,
                'max_point': 20,
                'is_hide': False,
                'type_id': 0,
                'offset': 1,
                'limit': 1,
            },
            [2],
        ),
        ('energy_bead', {}, [401, 402, 403]),
        ('energy_bead', {'min_use_count': 5}, [402, 403]),
        ('energy_bead', {'max_use_count': 5}, [401, 402]),
        ('energy_bead', {'min_use_count': 0, 'max_use_count': 0}, [401]),
        ('energy_bead', {'min_use_count': 5, 'max_use_count': 5}, [402]),
        ('energy_bead', {'min_use_count': 6, 'max_use_count': 9}, []),
        (
            'energy_bead',
            {
                'min_use_count': 0,
                'max_use_count': 10,
                'idx': 1,
                'effect_id': 1,
                'offset': 1,
                'limit': 1,
            },
            [402],
        ),
        ('factor_design', {'pet_id': 1}, [1, 3]),
        ('factor_design', {'pet_id': 2}, [2]),
        ('factor_design', {'pet_id': 3}, []),  # BOSS 和前置精灵不属于奖励精灵。
        ('factor_design', {'pet_id': 0}, []),
        ('factor_design', {'pet_id': 999}, []),
        (
            'factor_design',
            {'pet_id': 1, 'difficulty': 'hard', 'offset': 1, 'limit': 1},
            [3],
        ),
        (
            'factor_design',
            {'pet_id': 1, 'difficulty': 'easy', 'achievement_id': 1},
            [1],
        ),
        ('factor_design', {'pet_id': 1, 'mintmark_reward_id': 301}, [3]),
        ('factor_design', {'pet_id': 1, 'reward_id': 502}, []),
        ('pet_partner', {'name': '雷电'}, [1]),
        ('pet_partner', {'category_id': 2}, [2]),
        ('pet_partner', {'cost_item_id': 100}, [1]),
        ('pet_partner', {'pet_id': 1}, [1]),
        ('pet_partner', {'soulmark_id': 1}, [1]),
        ('pet_partner', {'soulmark_id': 2}, [1]),
        ('pet_partner', {'soulmark_id': 3}, []),
        ('pet_partner', {'skill_id': 11}, [1]),
        ('pet_partner', {'skill_id': 12}, []),
    ],
)
def test_business_filters_against_database(client, resource, params, expected):
    response = client.get(f'/v2/{resource}', params=params)
    assert response.status_code == 200, response.text
    assert [row['id'] for row in response.json()['items']] == expected


@pytest.mark.parametrize(
    ('resource', 'params'),
    [
        ('error_code', {'name': ''}),
        ('error_code', {'name': 'a' * 101}),
        ('skill', {'min_power': 100, 'max_power': 50}),
        ('skill', {'min_power': -1}),
        ('skill_stone', {'rank': 6}),
        ('activity', {'active_at': '2026-10-30T00:00:00'}),
        ('activity', {'is_show': 'maybe'}),
        ('factor_design', {'difficulty': 'unknown'}),
        ('gem_gen1', {'level': -1}),
        ('achievement', {'min_point': 20, 'max_point': 10}),
        ('achievement', {'min_point': -1}),
        ('achievement', {'max_point': -1}),
        ('achievement', {'min_point': 'invalid'}),
        ('achievement', {'point': 10}),
        ('energy_bead', {'min_use_count': 10, 'max_use_count': 5}),
        ('energy_bead', {'min_use_count': -1}),
        ('energy_bead', {'max_use_count': -1}),
        ('energy_bead', {'max_use_count': 'invalid'}),
        ('energy_bead', {'use_count': 5}),
        ('factor_design', {'pet_id': 'invalid'}),
    ],
)
def test_invalid_business_parameters_return_422(client, resource, params):
    assert client.get(f'/v2/{resource}', params=params).status_code == 422


@pytest.mark.parametrize(
    ('resource', 'parameter', 'value'),
    [
        ('eid_effect', 'args_num', 0),
        ('element_type', 'name_en', 'fire'),
        ('gem_gen1', 'inlay_rate', 0.5),
        ('gem_gen2', 'upgrade_cost', 0),
        ('pet', 'has_resistance', False),
        ('skill_effect_type', 'args_num', 0),
        ('skill_effect_type', 'param_id', 0),
    ],
)
def test_removed_business_parameters_are_rejected(client, resource, parameter, value):
    response = client.get(f'/v2/{resource}', params={parameter: value})
    assert response.status_code == 422
    assert any(
        error['type'] == 'extra_forbidden' and error['loc'] == ['query', parameter]
        for error in response.json()['detail']
    )


def test_business_fields_are_documented_in_openapi(client):
    paths = client.get('/docs/v2/openapi.json').json()['paths']
    for binding in resolve_resources():
        operation = paths[f'/v2/{binding.name}']['get']
        parameters = {
            parameter['name']: parameter for parameter in operation['parameters']
        }
        assert set(parameters) == set(binding.query.params_model.model_fields)
        assert all(parameter['in'] == 'query' for parameter in parameters.values())
        assert all(parameter['description'] for parameter in parameters.values())
        assert 'requestBody' not in operation


@pytest.mark.parametrize('resource', ['achievement_type', 'achievement_branch'])
def test_published_achievement_groups_preserve_references(client, resource):
    response = client.get(f'/v2/{resource}/0')
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['point_total'] == 30
    assert sorted(ref['id'] for ref in data['achievements']) == [1, 2, 3]
    for ref in data['achievements']:
        assert ref['url'].endswith(f'/achievement/{ref["id"]}')
        assert client.get(f'/v2/achievement/{ref["id"]}').status_code == 200
    if resource == 'achievement_type':
        assert [ref['id'] for ref in data['branches']] == [0]
    else:
        assert data['type']['id'] == 0
        assert data['is_series'] is False
    empty = client.get(f'/v2/{resource}/1')
    assert empty.status_code == 200
    assert empty.json()['achievements'] == []
    assert client.get(f'/v2/{resource}/999').status_code == 404


def test_published_story_book_links_to_concrete_entry_resources(client):
    response = client.get('/v2/pet_archive_story_book/0')
    assert response.status_code == 200, response.text
    book = response.json()
    assert book['name'] == '故事%册'
    assert sorted(ref['id'] for ref in book['entries']) == [1, 2]
    for ref in book['entries']:
        assert ref['url'].endswith(f'/pet_archive_story_entry/{ref["id"]}')
        entry = client.get(f'/v2/pet_archive_story_entry/{ref["id"]}')
        assert entry.status_code == 200, entry.text
        assert entry.json()['book']['id'] == book['id']
    assert client.get('/v2/pet_archive_story_book/1').json()['entries'] == []
    assert client.get('/v2/pet_archive_story_book/999').status_code == 404
