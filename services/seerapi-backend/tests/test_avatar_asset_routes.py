"""头像生成路由的列表、详情和 OpenAPI 使用同一份路径及 URL 契约。"""

import asyncio

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import Session, create_engine

from seerapi_backend.app import create_app
from seerapi_models.core.api import get_api_resource
from seerapi_models.core.assets import populate_asset_paths
from seerapi_models.decoration import AvatarHead, AvatarHeadORM


@pytest.mark.parametrize('platform', ['unity', 'flash', 'html5'])
def test_avatar_routes_generate_urls_without_changing_database(
    tmp_path, monkeypatch, platform
):
    declaration = AvatarHead.model_fields['icon_path'].json_schema_extra['x-asset-path']
    monkeypatch.setitem(declaration, 'platform', platform)
    database = (tmp_path / 'avatar.db').as_posix()
    engine = create_engine(f'sqlite:///{database}')
    AvatarHeadORM.__table__.create(engine)
    with Session(engine) as session:
        source = AvatarHeadORM(id=42, name='头像', desc='', icon_id=123)
        populate_asset_paths(source)
        session.add(source)
        session.commit()
    engine.dispose()
    async_engine = create_async_engine(f'sqlite+aiosqlite:///{database}')
    try:
        app = create_app(
            async_sessionmaker(async_engine),
            resources=[get_api_resource(AvatarHead)],
            asset_base_urls={platform: f'https://{platform}.example.test/assets/'},
        )
        with TestClient(app) as client:
            detail = client.get('/v2/avatar_head/42')
            assert detail.status_code == 200
            assert detail.json()['icon_path'] == 'decoration/head/123.png'
            assert (
                detail.json()['icon_url']
                == f'https://{platform}.example.test/assets/decoration/head/123.png'
            )
            assert client.get('/v2/avatar_head').json() == {
                'total': 1,
                'offset': 0,
                'limit': 20,
                'items': [detail.json()],
            }
            assert client.get('/v2/avatar_head/999').status_code == 404
            properties = client.get('/docs/v2/openapi.json').json()['components'][
                'schemas'
            ]['AvatarHead']['properties']
            assert properties['icon_url']['format'] == 'uri'
            assert 'x-asset-path' in properties['icon_path']
    finally:
        asyncio.run(async_engine.dispose())
