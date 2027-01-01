"""公开图片路径与真实目录映射的回归测试，不用路由声明生成期望路径。"""

import base64
import os

from fastapi.testclient import TestClient
import pytest

from seerapi_assets_backend import create_app, create_default_app

PNG = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a1WQAAAAASUVORK5CYII='
)
UI = 'newseer/assets/art/ui'
ART = 'newseer/assets/art/autocard/texture'

# 每种旧服务公开路径均有独立对照；额外覆盖 0、前导零和组合编号。
ASSET_CASES = [
    ('/item/11/1100105.png', f'{UI}/assets/item/skillstone/icon/1100105.png'),
    ('/item/fitment/12/preview.png', f'{UI}/assets/fitment/item/12.png'),
    ('/achievement/icon/23.png', f'{UI}/assets/achieve/icon/23.png'),
    ('/achievement/point/5.png', f'{UI}/assets/achieve/point/5.png'),
    ('/pet/gender/0.png', f'{UI}/common/sex_sexless.png'),
    ('/pet/gender/1.png', f'{UI}/common/sex_male.png'),
    ('/pet/gender/2.png', f'{UI}/common/sex_female.png'),
    ('/autocard/card/12.png', f'{ART}/cards/card_12.png'),
    ('/autocard/minipet/12.png', f'{ART}/minipet/minPet_item_12.png'),
    ('/autocard/role/card/8.png', f'{ART}/roles/card/role_8.png'),
    ('/autocard/role/head/8.png', f'{ART}/roles/head/head_8.png'),
    ('/autocard/role/skill/15.png', f'{ART}/roles/skill/skill15.png'),
    ('/pet/99/body.png', f'{UI}/assets/pet/body/99.png'),
    ('/pet/99/head.png', f'{UI}/assets/pet/head/99.png'),
    ('/pet/001/head.png', f'{UI}/assets/pet/head/001.png'),
    ('/type/12/icon.png', f'{UI}/assets/pettype/12.png'),
    ('/equip/12/preview.png', f'{UI}/assets/item/cloth/prev/12.png'),
    ('/equip/12/icon.png', f'{UI}/assets/item/cloth/icon/12.png'),
    ('/suit/12/icon.png', f'{UI}/assets/item/cloth/suiticon/12.png'),
    ('/title/12/icon.png', f'{UI}/assets/achieve/title/12.png'),
    ('/mintmark/12.png', f'{UI}/assets/countermark/icon/12.png'),
    ('/mintmark/gem/12.png', f'{UI}/assets/countermark/gem/12.png'),
    ('/decoration/head/123.png', f'{UI}/assets/avatar/head/123.png'),
    ('/decoration/head_frame/0.png', f'{UI}/assets/avatar/frame/0.png'),
    ('/decoration/namecard_background/62.png', f'{UI}/assets/namecard/cardbg/62.png'),
    (
        '/decoration/namecard_background/thumbnail/62.png',
        f'{UI}/assets/namecard/smallcard/62.png',
    ),
    ('/decoration/nickname_background/3.png', f'{UI}/assets/titlebg/3.png'),
    ('/decoration/emoji/158.png', f'{UI}/assets/expression/158.png'),
    ('/effect/abnormal/12.png', f'{UI}/assets/battleeffect/abnormal/12.png'),
    ('/effect/buff/7.png', f'{UI}/assets/battleeffect/buff/7.png'),
    ('/effect/bossbuff/18.png', f'{UI}/assets/battleeffect/bosseffect/18.png'),
    ('/effect/sign/107.png', f'{UI}/assets/battleeffect/signbuff/107.png'),
    ('/effect/sign/107_9.png', f'{UI}/assets/battleeffect/signbuff/107_9.png'),
    ('/soulmark/42.png', f'{UI}/assets/effecticon/42.png'),
]


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path)) as client:
        yield client


@pytest.mark.parametrize(('url', 'source'), ASSET_CASES)
def test_every_public_route_serves_the_expected_file(client, tmp_path, url, source):
    file = tmp_path / source
    file.parent.mkdir(parents=True)
    file.write_bytes(PNG)
    response = client.get(url)
    assert response.status_code == 200
    assert response.content == PNG
    assert response.headers['content-type'] == 'image/png'
    assert response.headers['content-length'] == str(len(PNG))
    assert response.headers['x-content-type-options'] == 'nosniff'
    file.unlink()
    assert client.get(url).status_code == 404


@pytest.mark.parametrize(
    ('category', 'directory'),
    [
        *[
            (category, 'item/doodle/icon')
            for category in (0, 4, 12, 14, 15, 17, 23, 24, 25, 26, 27)
        ],
        (1, 'item/cloth/icon'),
        (13, 'item/cloth/icon'),
        (2, 'item/doodle/doodleicon'),
        (3, 'item/petitem/icon'),
        (5, 'fitment/icon'),
        (6, 'item/throw/icon'),
        (10, 'soulbead/icon'),
        (11, 'item/skillstone/icon'),
        (18, 'countermark/gem'),
    ],
)
def test_item_category_directories(client, tmp_path, category, directory):
    file = tmp_path / UI / 'assets' / directory / '123.png'
    file.parent.mkdir(parents=True)
    file.write_bytes(PNG)
    assert client.get(f'/item/{category}/123.png').content == PNG


@pytest.mark.parametrize(
    'url',
    [
        '/pet/-1/head.png',
        '/pet/abc/head.png',
        '/pet/1.0/head.png',
        '/pet/１/head.png',
        '/pet/1%00/head.png',
        '/pet/1%0A/head.png',
        '/pet/%5Csecret/head.png',
        '/pet/gender/3.png',
        '/pet/gender/00.png',
        '/item/7/123.png',
        '/item/999/123.png',
        '/effect/unknown/123.png',
        '/effect/sign/1_2_3.png',
        '/effect/sign/_1.png',
        '/effect/sign/1_.png',
        '/mintmark/1.png.png',
    ],
)
def test_invalid_parameters_are_rejected(client, url):
    response = client.get(url)
    assert response.status_code == 422
    assert response.json()['detail'][0]['loc'][0] == 'path'


@pytest.mark.parametrize(
    'url',
    [
        '/pet/1/head.jpg',
        '/pet/1/head',
        '/mintmark/1',
        '/pet/%2Fsecret/head.png',
        '/pet/%2e%2e%2fsecret/head.png',
        '/item/../123.png',
        '/newseer/assets/art/ui/common/sex_male.png',
        '/.git/config',
    ],
)
def test_unregistered_paths_are_not_exposed(client, url):
    assert client.get(url).status_code == 404


def test_repeatedly_encoded_separator_is_rejected(client):
    # 不同 HTTP/ASGI 客户端对重复编码的解码次数不同；两种结果都不能发送文件。
    assert client.get('/pet/%252Fsecret/head.png').status_code in (404, 422)


def test_file_headers_conditional_requests_ranges_and_updates(client, tmp_path):
    file = tmp_path / UI / 'assets/pet/head/1.png'
    file.parent.mkdir(parents=True)
    file.write_bytes(PNG)
    url = '/pet/1/head.png'
    response = client.get(url)
    etag = response.headers['etag']
    modified = response.headers['last-modified']
    assert response.headers['cache-control'] == 'public, max-age=0, must-revalidate'

    head = client.head(url)
    assert head.status_code == 200
    assert head.content == b''
    for header in ('etag', 'last-modified', 'content-length', 'content-type'):
        assert head.headers[header] == response.headers[header]
    for headers in (
        {'If-None-Match': etag},
        {'If-None-Match': f'W/{etag}'},
        {'If-Modified-Since': modified},
    ):
        cached = client.get(url, headers=headers)
        assert cached.status_code == 304
        assert cached.content == b''
        assert 'must-revalidate' in cached.headers['cache-control']
    # If-None-Match 的优先级高于时间条件。
    assert (
        client.get(
            url, headers={'If-None-Match': '"other"', 'If-Modified-Since': modified}
        ).status_code
        == 200
    )

    partial = client.get(url, headers={'Range': 'bytes=0-7'})
    assert partial.status_code == 206
    assert partial.content == PNG[:8]
    assert partial.headers['content-range'] == f'bytes 0-7/{len(PNG)}'
    assert client.get(url, headers={'Range': 'bytes=10000-'}).status_code == 416
    assert client.get(url, headers={'Range': 'bytes=invalid'}).status_code == 400
    assert client.post(url).status_code == 405

    file.write_bytes(PNG + b'updated')
    updated = client.get(url, headers={'If-None-Match': etag})
    assert updated.status_code == 200
    assert updated.content == PNG + b'updated'
    assert updated.headers['etag'] != etag


def test_root_can_arrive_after_startup_and_configuration_is_per_app(
    tmp_path, monkeypatch
):
    root = tmp_path / 'later'
    monkeypatch.setenv('SEERAPI_ASSET_ROOT', str(root))
    with (
        TestClient(create_default_app()) as first,
        TestClient(create_app(tmp_path / 'other')) as second,
    ):
        assert first.get('/pet/1/head.png').status_code == 404
        file = root / UI / 'assets/pet/head/1.png'
        file.parent.mkdir(parents=True)
        file.write_bytes(PNG)
        assert first.get('/pet/1/head.png').content == PNG
        assert second.get('/pet/1/head.png').status_code == 404


def test_symlink_cannot_escape_asset_root(client, tmp_path):
    outside = tmp_path.parent / f'{tmp_path.name}-outside.png'
    outside.write_bytes(b'private')
    link = tmp_path / UI / 'assets/pet/head/1.png'
    link.parent.mkdir(parents=True)
    try:
        try:
            link.symlink_to(outside)
        except OSError as error:
            if os.name == 'nt' and error.winerror == 1314:
                pytest.skip('Windows 未授予创建符号链接权限')
            raise
        assert client.get('/pet/1/head.png').status_code == 404
    finally:
        outside.unlink()


def test_openapi_uses_runtime_constraints_and_binary_responses(client):
    schema = client.get('/docs/v2/openapi.json').json()
    assert schema['info']['version'] == '2'
    assert schema['info']['summary']
    assert schema['info']['description']
    assert schema['info']['license']['name'] == 'MITNC-1.0'
    paths = schema['paths']
    assert len(paths) == 33  # buff / bossbuff 共用一个枚举路径。
    operations = [path['get'] for path in paths.values()]
    assert len({operation['operationId'] for operation in operations}) == len(
        operations
    )
    tags_by_name = {tag['name']: tag for tag in schema['tags']}
    used_tags = {operation['tags'][0] for operation in operations}
    assert set(tags_by_name) == used_tags
    for tag_name, tag in tags_by_name.items():
        assert tag.get('x-displayName'), f'{tag_name} 缺少 x-displayName'
        assert tag.get('description'), f'{tag_name} 缺少 description'
    for operation in operations:
        assert operation.get('description')
        assert operation['responses']['200']['content'] == {
            'image/png': {'schema': {'type': 'string', 'format': 'binary'}}
        }
        assert {'206', '304', '404', '416', '422', '500'} <= operation[
            'responses'
        ].keys()
        assert all(
            parameter['required'] and parameter['in'] == 'path'
            for parameter in operation['parameters']
        )
        assert 'newseer/' not in operation.get('description', '')
    gender = paths['/pet/gender/{id}.png']['get']['parameters'][0]
    assert gender['schema']['enum'] == ['0', '1', '2']
    identifier = paths['/pet/{id}/head.png']['get']['parameters'][0]
    assert identifier['schema']['pattern'] == r'^[0-9]+$'
    sign = paths['/effect/sign/{id}.png']['get']['parameters'][0]
    assert sign['schema']['pattern'] == r'^[0-9]+(?:_[0-9]+)?$'
    assert sign['schema']['examples'] == ['107_9']
    docs_response = client.get('/docs/v2')
    assert docs_response.status_code == 200
    assert 'Scalar.createApiReference' in docs_response.text
    assert '/docs/v2/openapi.json' in docs_response.text
    for legacy_path in ('/docs', '/doc', '/openapi', '/openapi.json', '/redoc'):
        assert client.get(legacy_path).status_code == 404


def test_dynamic_root_tracks_atomic_release_symlink_switch(tmp_path):
    """验证 assets-server 无需重启即可感知原子版本软链切换且不触发错误 304。"""
    PIL = pytest.importorskip('PIL')
    from io import BytesIO
    import json

    from PIL import Image

    from seerapi_assets import (
        ASSET_PATCH_SCHEMA,
        compute_visual_fingerprint,
        materialize_release,
        resolve_public_path,
    )

    def _solid_png(color: tuple[int, int, int, int]) -> bytes:
        buf = BytesIO()
        Image.new('RGBA', (32, 32), color).save(buf, format='PNG')
        return buf.getvalue()

    assert PIL is not None
    upstream = tmp_path / 'upstream'
    patch_root = tmp_path / 'patch' / 'assets'
    served = tmp_path / 'served'
    (patch_root / 'files').mkdir(parents=True)

    img_101_wrong = _solid_png((220, 20, 20, 255))
    img_102_wrong = _solid_png((20, 80, 220, 255))
    img_sup = _solid_png((20, 200, 80, 255))
    img_official_sup = _solid_png((230, 200, 30, 255))

    src_101 = upstream / resolve_public_path('pet/101/head.png').source_path
    src_102 = upstream / resolve_public_path('pet/102/head.png').source_path
    src_sup = upstream / resolve_public_path('pet/5432/head.png').source_path
    src_101.parent.mkdir(parents=True)
    src_101.write_bytes(img_101_wrong)
    src_102.write_bytes(img_102_wrong)
    (patch_root / 'files' / '5432.png').write_bytes(img_sup)

    (patch_root / 'manifest.json').write_text(
        json.dumps(
            {
                'schema': ASSET_PATCH_SCHEMA,
                'patches': [
                    {
                        'op': 'swap',
                        'paths': ['pet/101/head.png', 'pet/102/head.png'],
                        'expect': {
                            'pet/101/head.png': compute_visual_fingerprint(
                                img_101_wrong
                            ).to_dict(),
                            'pet/102/head.png': compute_visual_fingerprint(
                                img_102_wrong
                            ).to_dict(),
                        },
                    },
                    {
                        'op': 'add_missing',
                        'path': 'pet/5432/head.png',
                        'file': 'files/5432.png',
                    },
                ],
            }
        ),
        encoding='utf-8',
    )

    r1 = materialize_release(
        upstream, served, release_id='rev1', patch_root=patch_root, keep_releases=1
    )
    with TestClient(create_app(served / 'current')) as client:
        resp_101 = client.get('/pet/101/head.png')
        assert resp_101.status_code == 200
        assert resp_101.content == img_102_wrong
        etag_101_v1 = resp_101.headers['etag']

        assert client.get('/pet/102/head.png').content == img_101_wrong
        resp_sup_v1 = client.get('/pet/5432/head.png')
        assert resp_sup_v1.content == img_sup
        etag_sup_v1 = resp_sup_v1.headers['etag']

        # 模拟上游官方修复互换并补齐 5432，切换至 rev2 并立即清理 rev1。
        src_101.write_bytes(img_102_wrong)
        src_102.write_bytes(img_101_wrong)
        src_sup.write_bytes(img_official_sup)

        r2 = materialize_release(
            upstream, served, release_id='rev2', patch_root=patch_root, keep_releases=1
        )
        assert not r1.release_dir.exists()
        assert r2.report.applied_count == 0
        assert r2.report.skipped_count == 2

        # 无需重启应用即可读到 rev2 内容，且 5432 自动切换为官方资源而不误命中旧 ETag。
        resp_101_v2 = client.get('/pet/101/head.png')
        assert resp_101_v2.status_code == 200
        assert resp_101_v2.content == img_102_wrong
        assert client.get('/pet/102/head.png').content == img_101_wrong
        resp_sup_v2 = client.get(
            '/pet/5432/head.png', headers={'If-None-Match': etag_sup_v1}
        )
        assert resp_sup_v2.status_code == 200
        assert resp_sup_v2.content == img_official_sup
        assert resp_sup_v2.headers['etag'] != etag_sup_v1
        assert etag_101_v1 != etag_sup_v1
