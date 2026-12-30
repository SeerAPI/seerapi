"""验证模型的路径声明与独立图片服务使用同一公开契约。"""

import asyncio

from fastapi.testclient import TestClient
import pytest
from seerapi_backend.app import create_app as create_api_app
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import Session, create_engine

from seerapi_assets_backend import create_app as create_assets_app
import seerapi_models as models
from seerapi_models.core.api import get_api_resource
from seerapi_models.core.assets import populate_asset_paths


@pytest.mark.parametrize(
    ('model', 'values', 'field', 'source_paths'),
    [
        (
            models.AvatarHeadORM,
            {'id': 42, 'icon_id': 123},
            'icon_path',
            ['ui/assets/avatar/head/123.png'],
        ),
        (
            models.AvatarFrameORM,
            {'id': 14, 'icon_id': 0},
            'icon_path',
            ['ui/assets/avatar/frame/0.png'],
        ),
        (
            models.PetORM,
            {'id': 12, 'resource_id': 99},
            'head_path',
            ['ui/assets/pet/head/99.png'],
        ),
        (
            models.PetSkinORM,
            {'id': 12, 'resource_id': 1400012},
            'body_path',
            ['ui/assets/pet/body/1400012.png'],
        ),
        (
            models.AchievementORM,
            {'id': 100, 'proicon': 23, 'point': 5},
            'icon_path',
            ['ui/assets/achieve/icon/23.png'],
        ),
        (
            models.AutocardRoleORM,
            {'id': 1, 'pic_id': 8, 'skill_id': 15},
            'card_path',
            ['autocard/texture/roles/card/role_8.png'],
        ),
        (
            models.AutocardRoleORM,
            {'id': 1, 'pic_id': 8, 'skill_id': 15},
            'skill_icon_path',
            ['autocard/texture/roles/skill/skill15.png'],
        ),
        (
            models.ItemORM,
            {'id': 100, 'category_id': 5},
            'icon_path',
            ['ui/assets/fitment/icon/100.png'],
        ),
        (
            models.SkillStoneORM,
            {'id': 105, 'item_id': 1100105},
            'icon_path',
            ['ui/assets/item/skillstone/icon/1100105.png'],
        ),
        (models.PetGenderORM, {'id': 2}, 'icon_path', ['ui/common/sex_female.png']),
        (
            models.SoulmarkORM,
            {'id': 12, 'icon_id': 42},
            'icon_path',
            ['ui/assets/effecticon/42.png'],
        ),
        (
            models.SignSubitemORM,
            {'sign_id': 107, 'icon_subid': 9},
            'icon_path',
            ['ui/assets/battleeffect/signbuff/107_9.png'],
        ),
        (
            models.SignSubitemORM,
            {'sign_id': 107, 'icon_subid': None},
            'icon_path',
            ['ui/assets/battleeffect/signbuff/107.png'],
        ),
        (
            models.BuffORM,
            {'id': 1, 'buff_type': 1, 'icons': [18, 2, 18]},
            'icon_paths',
            [
                'ui/assets/battleeffect/bosseffect/18.png',
                'ui/assets/battleeffect/bosseffect/2.png',
                'ui/assets/battleeffect/bosseffect/18.png',
            ],
        ),
        (
            models.SomuaORM,
            {'id': 67, 'resource_id': 93311},
            'icon_path',
            ['ui/assets/dangoactivity/somua/93311.png'],
        ),
        (
            models.SomuaAchievementORM,
            {'id': 1},
            'icon_path',
            ['ui/assets/dangoactivity/achievements/icon_achieve_1.png'],
        ),
        (
            models.SomuaRankingORM,
            {'id': 16},
            'icon_path',
            ['ui/assets/dangoactivity/ranks/icon_rank_16.png'],
        ),
        (
            models.SomuaStatusEffectORM,
            {'id': 7001},
            'icon_path',
            ['ui/assets/dangoactivity/buffs/icon_buff_7001.png'],
        ),
    ],
)
def test_model_paths_reach_expected_source_files(
    tmp_path, model, values, field, source_paths
):
    record = model(**values)
    populate_asset_paths(record)
    paths = getattr(record, field)
    paths = paths if isinstance(paths, list) else [paths]
    assert len(paths) == len(source_paths)
    for source in source_paths:
        file = tmp_path / 'newseer/assets/art' / source
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(source.encode())
    with TestClient(create_assets_app(tmp_path)) as client:
        for path, source in zip(paths, source_paths):
            response = client.get('/' + path)
            assert response.status_code == 200
            assert response.content == source.encode()


def test_persisted_model_api_url_and_independent_asset_service(tmp_path):
    database = (tmp_path / 'models.db').as_posix()
    engine = create_engine(f'sqlite:///{database}')
    models.AvatarHeadORM.__table__.create(engine)
    with Session(engine) as session:
        record = models.AvatarHeadORM(id=42, name='头像', desc='', icon_id=123)
        populate_asset_paths(record)
        session.add(record)
        session.commit()
    engine.dispose()

    root = tmp_path / 'assets'
    file = root / 'newseer/assets/art/ui/assets/avatar/head/123.png'
    file.parent.mkdir(parents=True)
    file.write_bytes(b'avatar image')
    async_engine = create_async_engine(f'sqlite+aiosqlite:///{database}')
    try:
        api = create_api_app(
            async_sessionmaker(async_engine),
            resources=[get_api_resource(models.AvatarHead)],
            asset_base_urls={'unity': 'http://images.test'},
        )
        with (
            TestClient(api) as api_client,
            TestClient(
                create_assets_app(root), base_url='http://images.test'
            ) as images,
        ):
            detail = api_client.get('/v2/avatar_head/42')
            assert detail.status_code == 200
            assert detail.json()['icon_path'] == 'decoration/head/123.png'
            response = images.get(detail.json()['icon_url'])
            assert response.status_code == 200
            assert response.content == b'avatar image'
            assert response.headers['content-type'] == 'image/png'
    finally:
        asyncio.run(async_engine.dispose())
