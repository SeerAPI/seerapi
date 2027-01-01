"""V2 异步客户端、参数序列化、分页、Reference 解引用与连贯二进制资源测试。"""

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx2
import pytest

from seerapi2 import (
    APITimeoutError,
    AssetContent,
    NotFoundError,
    Page,
    SeerAPI,
    ServerError,
    ValidationError,
    async_to_sync,
)
from seerapi2._generated import BOUND_MODEL_MAP, RESOURCE_REGISTRY
from seerapi2._generated import _bound_models as B
from seerapi2._runtime.params import encode_query_params
import seerapi_models as M
from seerapi_models.core.api import get_api_resources


def _pet_payload(
    pet_id: int, *, name: str = '布布种子', head_path: str | None = 'pet/1/head.png'
) -> dict[str, Any]:
    return {
        'id': pet_id,
        'name': name,
        'head_path': head_path,
        'body_path': f'pet/{pet_id}/body.png',
        'swf_head_path': f'resource/pet/head/{pet_id}.swf',
        'swf_body_path': f'resource/fightResource/pet/swf/{pet_id}.swf',
        'swf_follow_path': None,
        'yielding_exp': 60,
        'catch_rate': 45,
        'evolving_lv': 16,
        'evolution_chain_index': 0,
        'releaseable': True,
        'fusion_master': False,
        'fusion_sub': False,
        'has_resistance': True,
        'resource_id': pet_id,
        'enemy_resource_id': None,
        'type': {
            'id': 1,
            'url': 'you_should_set_this_url.example.com/element_type_combination/1',
        },
        'gender': {
            'id': 1,
            'name': '雄性',
            'description': '雄性',
            'icon_path': 'pet/gender/1.png',
        },
        'base_stats': {
            'atk': 50,
            'def': 50,
            'sp_atk': 50,
            'sp_def': 50,
            'spd': 50,
            'hp': 50,
            'percent': False,
        },
        'pet_class': None,
        'evolution_chain': [],
        'yielding_ev': {
            'atk': 0,
            'def': 0,
            'sp_atk': 1,
            'sp_def': 0,
            'spd': 0,
            'hp': 0,
            'percent': False,
        },
        'vipbuff': None,
        'mount_type': None,
        'diy_stats': None,
        'skills': [],
        'soulmarks': [],
        'encyclopedia_entry': None,
        'pet_advance': None,
        'factors': [],
        'skins': [],
        'main_form': None,
        'forms': [],
    }


def _type_combination_payload(combo_id: int = 1) -> dict[str, Any]:
    return {
        'id': combo_id,
        'name': '草',
        'name_en': 'grass',
        'icon_path': f'type/{combo_id}.png',
        'is_double': False,
        'primary': {
            'id': 1,
            'url': 'you_should_set_this_url.example.com/element_type/1',
        },
        'secondary': None,
    }


def _buff_payload(buff_id: int = 1) -> dict[str, Any]:
    return {
        'id': buff_id,
        'desc': '每回合恢复体力',
        'tag': 'heal',
        'desc_tag': None,
        'buff_type': 0,
        'icons': [10, 20],
        'icon_paths': ['effect/buff/10.png', 'effect/buff/20.png'],
    }


def _sign_payload(sign_id: int = 7) -> dict[str, Any]:
    return {
        'id': sign_id,
        'name': '测试印记',
        'desc': '主描述',
        'sort': 1,
        'is_show_num': True,
        'num_des': '层',
        'icon_path': f'effect/sign/{sign_id}.png',
        'subitems': {
            '1': {
                'sign_id': sign_id,
                'subitem_id': 1,
                'name': '子印记',
                'desc': None,
                'icon_subid': 1,
                'icon_path': f'effect/sign/{sign_id}_1.png',
                'swf_icon_path': f'resource/battleEffect/signBuff/{sign_id}_1.swf',
            }
        },
    }


def test_encode_query_params_semantics():
    aware_dt = datetime(2026, 10, 30, 8, 0, tzinfo=timezone(timedelta(hours=8)))
    encoded = encode_query_params(
        {
            'ids': [1, 2],
            'empty_ids': [],
            'offset': 0,
            'must_hit': False,
            'is_show': True,
            'name': None,
            'active_at': aware_dt,
            'difficulty': M.FactorDesignLevel.hard,
        }
    )
    assert encoded == [
        ('ids', '1'),
        ('ids', '2'),
        ('offset', '0'),
        ('must_hit', 'false'),
        ('is_show', 'true'),
        ('active_at', '2026-10-30T08:00:00+08:00'),
        ('difficulty', 'hard'),
    ]

    with pytest.raises(ValueError, match='时区'):
        encode_query_params({'active_at': datetime(2026, 10, 30, 0, 0)})


def test_bound_models_do_not_pollute_api_resource_registry():
    resources = get_api_resources()
    models = {spec.model for spec in resources}
    assert B.Pet not in models
    assert M.Pet in models


def test_client_get_list_iter_get_many_resolve_and_errors():
    recorded_urls: list[str] = []

    def api_handler(request: httpx2.Request) -> httpx2.Response:
        recorded_urls.append(str(request.url))
        path = request.url.path
        if path == '/v2/metadata':
            return httpx2.Response(
                200,
                json={
                    'api_url': 'https://api.example.com/v2',
                    'api_version': '2',
                    'generator_name': 'solaris',
                    'generator_version': '2.0.0',
                    'generate_time': '2026-10-30T00:00:00Z',
                    'resources': {},
                },
            )
        if path == '/v2/pet/1':
            return httpx2.Response(200, json=_pet_payload(1))
        if path == '/v2/pet/999':
            return httpx2.Response(404, json={'detail': '资源不存在'})
        if path == '/v2/pet':
            params = request.url.params
            order = params.get('order', 'asc')
            offset = int(params.get('offset', '0'))
            limit = int(params.get('limit', '20'))
            if 'ids' in params:
                req_ids = [int(v) for v in params.get_list('ids')]
                ordered_ids = sorted(set(req_ids), reverse=(order == 'desc'))
                page_ids = ordered_ids[offset : offset + limit]
                return httpx2.Response(
                    200,
                    json={
                        'total': len(ordered_ids),
                        'offset': offset,
                        'limit': limit,
                        'items': [_pet_payload(i, name=f'精灵{i}') for i in page_ids],
                    },
                )
            ids_seq = (4, 3, 2, 1) if order == 'desc' else (1, 2, 3, 4)
            all_pets = [_pet_payload(i, name=f'精灵{i}') for i in ids_seq]
            return httpx2.Response(
                200,
                json={
                    'total': len(all_pets),
                    'offset': offset,
                    'limit': limit,
                    'items': all_pets[offset : offset + limit],
                },
            )
        if path == '/v2/skill':
            if request.url.params.get('min_power') == '200':
                return httpx2.Response(
                    422, json={'detail': [{'msg': 'min_power 不能大于 max_power'}]}
                )
            offset = int(request.url.params.get('offset', '0'))
            limit = int(request.url.params.get('limit', '20'))
            return httpx2.Response(
                200,
                json={'total': 0, 'offset': offset, 'limit': limit, 'items': []},
            )
        if path == '/v2/element_type_combination/1':
            return httpx2.Response(200, json=_type_combination_payload(1))
        if path == '/v2/error_code/500':
            return httpx2.Response(500, json={'detail': 'internal error'})
        raise AssertionError(f'Unexpected API path: {request.url}')

    async def scenario():
        async with SeerAPI(
            base_url='https://api.example.com/v2',
            cache=False,
            transport=httpx2.MockTransport(api_handler),
        ) as client:
            meta = await client.metadata.get()
            assert isinstance(meta, M.ApiMetadata)
            assert meta.api_version == '2'

            pet = await client.pet.get(1)
            assert isinstance(pet, M.Pet)
            assert isinstance(pet, B.Pet)
            assert '_asset_client' not in pet.model_dump()

            # 验证 0 和 False 不会在参数编码中被吞掉
            await client.skill.list(
                type_id=0, must_hit=False, min_power=0, max_power=100
            )
            assert 'type_id=0' in recorded_urls[-1]
            assert 'must_hit=false' in recorded_urls[-1]
            assert 'min_power=0' in recorded_urls[-1]

            # 自动分页：4 条数据，page_size=2（总数恰好整除）→ 利用 total/has_next 恰好 2 次请求，不多发空页
            before_iter = len(recorded_urls)
            collected = [p.id async for p in client.pet.iter(page_size=2)]
            assert collected == [1, 2, 3, 4]
            assert len(recorded_urls) - before_iter == 2

            # 倒序列表与倒序自动分页
            desc_page = await client.pet.list(order='desc', limit=2)
            assert isinstance(desc_page, Page)
            assert desc_page.total == 4
            assert desc_page.offset == 0
            assert desc_page.limit == 2
            assert desc_page.has_next is True
            assert desc_page.has_prev is False
            assert [p.id for p in desc_page.items] == [4, 3]
            assert 'order=desc' in recorded_urls[-1]

            collected_desc = [
                p.id async for p in client.pet.iter(order='desc', page_size=2)
            ]
            assert collected_desc == [4, 3, 2, 1]

            # get_many：自动去重并按 chunk_size=2 分片
            before_many = len(recorded_urls)
            many = await client.pet.get_many([3, 1, 2, 1], chunk_size=2)
            assert [p.id for p in many] == [1, 2, 3]
            assert len(recorded_urls) - before_many == 2
            assert await client.pet.get_many([]) == []

            # resolve ResourceRef → 返回绑定子类 B.TypeCombination
            combo = await client.resolve(pet.type)
            assert isinstance(combo, M.TypeCombination)
            assert isinstance(combo, B.TypeCombination)
            assert combo.assets.icon.path == 'type/1.png'

            # 异常分层
            with pytest.raises(NotFoundError) as not_found:
                await client.pet.get(999)
            assert not_found.value.status_code == 404
            assert not_found.value.detail == '资源不存在'

            with pytest.raises(ValidationError) as validation_err:
                await client.skill.list(min_power=200, max_power=100)
            assert validation_err.value.status_code == 422

            with pytest.raises(ServerError) as server_err:
                await client.error_code.get(500)
            assert server_err.value.status_code == 500

    asyncio.run(scenario())


def test_bound_model_seamless_assets_and_batch_downloads(tmp_path: Path):
    asset_store: dict[str, tuple[bytes, str]] = {
        'https://unity.test/pet/1/head.png': (b'PNG-HEAD-1', 'image/png'),
        'https://unity.test/pet/1/body.png': (b'PNG-BODY-1', 'image/png'),
        'https://unity.test/pet/gender/1.png': (b'PNG-GENDER-1', 'image/png'),
        'https://flash.test/resource/pet/head/1.swf': (
            b'SWF-HEAD-1',
            'application/x-shockwave-flash',
        ),
        'https://unity.test/effect/buff/10.png': (b'PNG-BUFF-10', 'image/png'),
        'https://unity.test/effect/buff/20.png': (b'PNG-BUFF-20', 'image/png'),
        'https://unity.test/effect/sign/7.png': (b'PNG-SIGN-7', 'image/png'),
        'https://unity.test/effect/sign/7_1.png': (b'PNG-SIGN-7-1', 'image/png'),
    }

    def api_handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == '/v2/pet/1':
            return httpx2.Response(200, json=_pet_payload(1))
        if request.url.path == '/v2/pet/2':
            return httpx2.Response(200, json=_pet_payload(2, head_path=None))
        if request.url.path == '/v2/buff/1':
            return httpx2.Response(200, json=_buff_payload(1))
        if request.url.path == '/v2/sign/7':
            return httpx2.Response(200, json=_sign_payload(7))
        return httpx2.Response(404)

    def asset_handler(request: httpx2.Request) -> httpx2.Response:
        url = str(request.url)
        if url not in asset_store:
            return httpx2.Response(404, json={'detail': 'missing'})
        body, ctype = asset_store[url]
        headers = {'content-type': ctype, 'etag': '"abc123"'}
        if request.method == 'HEAD':
            return httpx2.Response(200, headers=headers)
        return httpx2.Response(200, content=body, headers=headers)

    async def scenario():
        async with SeerAPI(
            base_url='https://api.example.com/v2',
            asset_base_urls={
                'unity': 'https://unity.test',
                'flash': 'https://flash.test',
            },
            cache=False,
            transport=httpx2.MockTransport(api_handler),
            asset_transport=httpx2.MockTransport(asset_handler),
        ) as client:
            pet = await client.pet.get(1)
            pet_no_head = await client.pet.get(2)
            buff = await client.buff.get(1)
            sign = await client.sign.get(7)

            # 1. 顺着 pet 直接访问单值资产（unity & flash）
            assert pet.assets.head.url == 'https://unity.test/pet/1/head.png'
            assert (
                pet.assets.swf_head.url == 'https://flash.test/resource/pet/head/1.swf'
            )
            head = await pet.assets.head.fetch()
            assert isinstance(head, AssetContent)
            assert head.content == b'PNG-HEAD-1'
            assert head.content_type == 'image/png'
            assert head.etag == '"abc123"'
            saved_via_content = head.save(tmp_path / 'saved' / 'head.png')
            assert saved_via_content.read_bytes() == b'PNG-HEAD-1'

            swf = await pet.assets.swf_head.fetch()
            assert swf is not None
            assert swf.content == b'SWF-HEAD-1'

            # 2. 流式下载与 HEAD 判存
            dl_path = await pet.assets.body.download(tmp_path / 'dl' / 'body.png')
            assert dl_path is not None
            assert dl_path.read_bytes() == b'PNG-BODY-1'
            assert await pet.assets.head.exists() is True
            assert await pet.assets.swf_body.exists() is False  # 404 → False

            # 3. 字段为 None 的安全语义
            assert bool(pet.assets.swf_follow) is False
            assert pet.assets.swf_follow.url is None
            assert await pet.assets.swf_follow.fetch() is None
            assert await pet.assets.swf_follow.download(tmp_path / 'none.swf') is None
            assert await pet.assets.swf_follow.exists() is False

            # 4. 内嵌模型同样自动绑定
            gender_icon = await pet.gender.assets.icon.fetch()
            assert gender_icon is not None
            assert gender_icon.content == b'PNG-GENDER-1'
            sub_icon = await sign.subitems[1].assets.icon.fetch()
            assert sub_icon is not None
            assert sub_icon.content == b'PNG-SIGN-7-1'

            # 5. 多值资源（Buff.icon_paths）
            assert len(buff.assets.icons) == 2
            assert buff.assets.icons.urls == [
                'https://unity.test/effect/buff/10.png',
                'https://unity.test/effect/buff/20.png',
            ]
            buff_contents = await buff.assets.icons.fetch_all()
            assert [c.content for c in buff_contents] == [
                b'PNG-BUFF-10',
                b'PNG-BUFF-20',
            ]
            first_buf = await buff.assets.icons[0].fetch()
            assert first_buf is not None
            assert first_buf.content == b'PNG-BUFF-10'

            # 6. 对象级 fetch_all / download_all
            unity_urls = pet.assets.urls(platform='unity')
            assert unity_urls == {
                'head': 'https://unity.test/pet/1/head.png',
                'body': 'https://unity.test/pet/1/body.png',
            }
            unity_fetched = await pet.assets.fetch_all(platform='unity')
            assert isinstance(unity_fetched['head'], AssetContent)
            assert unity_fetched['head'].content == b'PNG-HEAD-1'
            dl_all = await pet.assets.download_all(tmp_path / 'all', platform='unity')
            assert isinstance(dl_all['head'], Path)
            assert dl_all['head'] == tmp_path / 'all' / 'pet' / '1' / 'head.png'
            assert dl_all['head'].read_bytes() == b'PNG-HEAD-1'

            # 7. 跨对象批量并发拉取（混传 unity + flash + 缺图 + None 句柄）
            batch = await client.assets.fetch_many(
                [
                    pet.assets.head,
                    pet.assets.swf_head,
                    pet.assets.swf_body,  # 404
                    pet_no_head.assets.head,  # path=None
                ],
                concurrency=2,
                ignore_missing=True,
            )
            assert batch[0] is not None
            assert batch[0].content == b'PNG-HEAD-1'
            assert batch[1] is not None
            assert batch[1].content == b'SWF-HEAD-1'
            assert batch[2] is None
            assert batch[3] is None

            # 流式字节读取
            chunks = [c async for c in pet.assets.head.stream(chunk_size=4)]
            assert b''.join(chunks) == b'PNG-HEAD-1'

    asyncio.run(scenario())


def test_unbound_model_and_timeout_and_async_to_sync():
    unbound = B.PetGender.model_validate(
        {'id': 1, 'name': '雄性', 'description': '雄', 'icon_path': 'pet/gender/1.png'}
    )
    with pytest.raises(RuntimeError, match='未绑定'):
        _ = unbound.assets

    def timeout_handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ReadTimeout('boom')

    @async_to_sync
    async def fetch_with_timeout() -> None:
        async with SeerAPI(
            base_url='https://api.example.com/v2',
            cache=False,
            transport=httpx2.MockTransport(timeout_handler),
        ) as client:
            await client.metadata.get()

    with pytest.raises(APITimeoutError):
        fetch_with_timeout()

    # 在已运行的事件循环内部调用 async_to_sync 也能安全工作
    @async_to_sync
    async def double(x: int) -> int:
        return x * 2

    async def inside_loop() -> int:
        return double(21)

    assert asyncio.run(inside_loop()) == 42


def test_all_generated_bound_models_and_resources_build_type_adapters():
    from pydantic import TypeAdapter

    for bound_cls in BOUND_MODEL_MAP.values():
        TypeAdapter(bound_cls)
        TypeAdapter(list[bound_cls])
        TypeAdapter(M.Page[bound_cls])

    client = SeerAPI(cache=False)
    for name, meta in RESOURCE_REGISTRY.items():
        sub = client.get_resource(name)
        assert sub is not None
        if meta.bound_model is not None:
            TypeAdapter(meta.bound_model)
            TypeAdapter(list[meta.bound_model])
            TypeAdapter(M.Page[meta.bound_model])


def test_hishel_cache_reuses_cached_responses(tmp_path: Path):
    from hishel import AsyncSqliteStorage

    hits = 0

    def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal hits
        hits += 1
        return httpx2.Response(
            200,
            json={
                'api_url': 'https://api.example.com/v2',
                'api_version': '2',
                'generator_name': 'solaris',
                'generator_version': '2.0.0',
                'generate_time': '2026-10-30T00:00:00Z',
                'resources': {},
            },
            headers={'Cache-Control': 'public, max-age=60'},
        )

    async def scenario():
        storage = AsyncSqliteStorage(database_path=str(tmp_path / 'cache.db'))
        async with SeerAPI(
            base_url='https://api.example.com/v2',
            cache=True,
            cache_storage=storage,
            transport=httpx2.MockTransport(handler),
        ) as client:
            m1 = await client.metadata.get()
            m2 = await client.metadata.get()
            assert m1.api_version == m2.api_version == '2'
        assert hits == 1

    asyncio.run(scenario())


def test_hishel_cache_follows_rfc9111_etag_revalidation(tmp_path: Path):
    from hishel import AsyncSqliteStorage

    calls: list[str | None] = []

    def asset_handler(request: httpx2.Request) -> httpx2.Response:
        inm = request.headers.get('if-none-match')
        calls.append(inm)
        if inm == '"v1"':
            return httpx2.Response(
                304,
                headers={
                    'ETag': '"v1"',
                    'Cache-Control': 'public, max-age=0, must-revalidate',
                },
            )
        return httpx2.Response(
            200,
            content=b'PNG-CACHED-V1',
            headers={
                'Content-Type': 'image/png',
                'ETag': '"v1"',
                'Cache-Control': 'public, max-age=0, must-revalidate',
            },
        )

    async def scenario():
        storage = AsyncSqliteStorage(database_path=str(tmp_path / 'assets_cache.db'))
        async with SeerAPI(
            base_url='https://api.example.com/v2',
            asset_base_urls={'unity': 'https://unity.test'},
            cache=True,
            cache_storage=storage,
            asset_transport=httpx2.MockTransport(asset_handler),
        ) as client:
            first = await client.assets.fetch('pet/1/head.png')
            second = await client.assets.fetch('pet/1/head.png')
            assert first.content == b'PNG-CACHED-V1'
            assert second.content == b'PNG-CACHED-V1'
        assert calls == [None, '"v1"']

    asyncio.run(scenario())
