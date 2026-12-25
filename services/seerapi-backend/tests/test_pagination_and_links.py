"""验证 V2 列表分页切片信息、筛选总数统计与 RFC 8288 Link 头行为。"""

import asyncio
from datetime import UTC, datetime
import re

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import Session, SQLModel

from seerapi_backend.app import create_app
from seerapi_backend.routes import build_pagination_link_header
from seerapi_models import (
    ApiMetadataORM,
    ErrorCode,
    ErrorCodeORM,
    ResourceHashORM,
    get_api_resource,
    write_resource_hashes,
)

_LINK_RE = re.compile(r'<([^>]+)>;\s*rel="([^"]+)"')


def _parse_link_header(header: str) -> dict[str, str]:
    pairs = _LINK_RE.findall(header)
    assert len(pairs) == len(header.split(','))
    return {rel: href for href, rel in pairs}


@pytest.mark.parametrize(
    ('total', 'offset', 'limit', 'expected_offsets'),
    [
        # 空结果（无论 offset 是否为 0）均不下发 Link 头
        (0, 0, 20, None),
        (0, 20, 20, None),
        # 单页且位于首页时不下发 Link 头
        (10, 0, 20, None),
        (20, 0, 20, None),
        # 首页且有后续页：仅 next / last
        (21, 0, 20, {'next': 20, 'last': 20}),
        (55, 0, 20, {'next': 20, 'last': 40}),
        # 中间页：完整 first / prev / next / last
        (55, 20, 20, {'first': 0, 'prev': 0, 'next': 40, 'last': 40}),
        # 末页（非整除 & 整除）：仅 first / prev
        (55, 40, 20, {'first': 0, 'prev': 20}),
        (40, 20, 20, {'first': 0, 'prev': 0}),
        # 越界页（offset >= total > 0）：first / prev（钳制至有效末页）/ last
        (55, 100, 20, {'first': 0, 'prev': 40, 'last': 40}),
        (40, 40, 20, {'first': 0, 'prev': 20, 'last': 20}),
        (15, 20, 20, {'first': 0, 'prev': 0, 'last': 0}),
        # 非对齐偏移量
        (55, 5, 20, {'first': 0, 'prev': 0, 'next': 25, 'last': 40}),
        (55, 45, 20, {'first': 0, 'prev': 25}),
        (15, 5, 20, {'first': 0, 'prev': 0}),
    ],
)
def test_build_pagination_link_header_boundaries(
    total: int,
    offset: int,
    limit: int,
    expected_offsets: dict[str, int] | None,
):
    header = build_pagination_link_header(
        '/v2/pet',
        [('offset', str(offset)), ('limit', str(limit))],
        total=total,
        offset=offset,
        limit=limit,
    )
    if expected_offsets is None:
        assert header is None
        return

    assert header is not None
    parsed = _parse_link_header(header)
    expected = {
        rel: f'/v2/pet?offset={target}&limit={limit}'
        for rel, target in expected_offsets.items()
    }
    assert parsed == expected


def test_build_pagination_link_header_preserves_repeated_and_encoded_params():
    header = build_pagination_link_header(
        '/v2/skill',
        [
            ('ids', '1'),
            ('ids', '2'),
            ('name', '布布 种子'),
            ('order', 'desc'),
            ('offset', '0'),
        ],
        total=30,
        offset=0,
        limit=10,
    )
    assert header is not None
    parsed = _parse_link_header(header)
    assert parsed == {
        'next': (
            '/v2/skill?ids=1&ids=2&name=%E5%B8%83%E5%B8%83%20%E7%A7%8D%E5%AD%90'
            '&order=desc&offset=10&limit=10'
        ),
        'last': (
            '/v2/skill?ids=1&ids=2&name=%E5%B8%83%E5%B8%83%20%E7%A7%8D%E5%AD%90'
            '&order=desc&offset=20&limit=10'
        ),
    }


@pytest.fixture
def paged_client(tmp_path, builtin_queries):
    db_path = tmp_path / 'paged.db'
    engine = create_engine(f'sqlite:///{db_path.as_posix()}')
    SQLModel.metadata.create_all(
        engine,
        tables=[
            ErrorCodeORM.__table__,
            ApiMetadataORM.__table__,
            ResourceHashORM.__table__,
        ],
    )
    with Session(engine) as session:
        session.add_all(
            [
                ErrorCodeORM(
                    id=idx,
                    name=f'错误 {idx}' if idx <= 5 else f'其他 {idx}',
                    message=f'说明 {idx}',
                )
                for idx in range(1, 8)
            ]
        )
        session.add(
            ApiMetadataORM(
                api_url='https://api.example.com',
                api_version='v2',
                generator_name='solaris',
                generator_version='2.0.0',
                generate_time=datetime(2026, 11, 30, tzinfo=UTC),
            )
        )
        session.commit()
    engine.dispose()

    async def write_hashes() -> None:
        async_engine = create_async_engine(f'sqlite+aiosqlite:///{db_path.as_posix()}')
        factory = async_sessionmaker(async_engine, expire_on_commit=False)
        async with factory() as session, session.begin():
            await write_resource_hashes(
                session,
                resources=[get_api_resource(ErrorCode)],
            )
        await async_engine.dispose()

    asyncio.run(write_hashes())

    async_engine = create_async_engine(f'sqlite+aiosqlite:///{db_path.as_posix()}')
    app = create_app(
        async_sessionmaker(async_engine, expire_on_commit=False),
        resources=[get_api_resource(ErrorCode)],
    )
    try:
        with TestClient(app) as client:
            yield client
    finally:
        asyncio.run(async_engine.dispose())


def test_follow_rfc8288_link_headers_end_to_end(paged_client):
    # 1. 无筛选全量查询：total=7（可命中 resource_hash 计数），limit=3 → 3 页
    first_resp = paged_client.get('/v2/error_code?limit=3')
    assert first_resp.status_code == 200
    assert first_resp.json()['total'] == 7
    assert first_resp.json()['offset'] == 0
    assert first_resp.json()['limit'] == 3
    assert [row['id'] for row in first_resp.json()['items']] == [1, 2, 3]
    links = _parse_link_header(first_resp.headers['Link'])
    assert set(links) == {'next', 'last'}
    assert links['next'] == '/v2/error_code?offset=3&limit=3'
    assert links['last'] == '/v2/error_code?offset=6&limit=3'

    # 2. 直接跟随 next 进入中间页
    mid_resp = paged_client.get(links['next'])
    assert mid_resp.status_code == 200
    assert [row['id'] for row in mid_resp.json()['items']] == [4, 5, 6]
    mid_links = _parse_link_header(mid_resp.headers['Link'])
    assert set(mid_links) == {'first', 'prev', 'next', 'last'}

    # 3. 跟随 next 进入末页
    last_resp = paged_client.get(mid_links['next'])
    assert last_resp.status_code == 200
    assert [row['id'] for row in last_resp.json()['items']] == [7]
    last_links = _parse_link_header(last_resp.headers['Link'])
    assert set(last_links) == {'first', 'prev'}
    assert last_links['prev'] == '/v2/error_code?offset=3&limit=3'

    # 4. 越界页（offset >= total）钳制 prev 与 last 至有效末页
    oob_resp = paged_client.get('/v2/error_code?offset=20&limit=3')
    assert oob_resp.status_code == 200
    assert oob_resp.json() == {'total': 7, 'offset': 20, 'limit': 3, 'items': []}
    oob_links = _parse_link_header(oob_resp.headers['Link'])
    assert oob_links == {
        'first': '/v2/error_code?offset=0&limit=3',
        'prev': '/v2/error_code?offset=6&limit=3',
        'last': '/v2/error_code?offset=6&limit=3',
    }
    assert [
        row['id'] for row in paged_client.get(oob_links['prev']).json()['items']
    ] == [7]


def test_filtered_list_counts_matching_rows_and_preserves_query_in_link(paged_client):
    # 名称含“错误”的共 5 条（id 1..5），倒序每页 2 条
    resp = paged_client.get(
        '/v2/error_code', params={'name': '错误', 'order': 'desc', 'limit': 2}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body['total'] == 5
    assert body['offset'] == 0
    assert body['limit'] == 2
    assert [row['id'] for row in body['items']] == [5, 4]
    links = _parse_link_header(resp.headers['Link'])
    assert set(links) == {'next', 'last'}

    # 跟随 next 与 last，筛选条件和倒序均完整保留
    page2 = paged_client.get(links['next'])
    assert [row['id'] for row in page2.json()['items']] == [3, 2]
    page3 = paged_client.get(links['last'])
    assert [row['id'] for row in page3.json()['items']] == [1]

    # 重复 ids 参数也完整保留且 total 为去重命中数
    ids_resp = paged_client.get('/v2/error_code?ids=1&ids=3&ids=5&limit=2')
    assert ids_resp.json()['total'] == 3
    ids_links = _parse_link_header(ids_resp.headers['Link'])
    ids_page2 = paged_client.get(ids_links['next'])
    assert ids_page2.json()['total'] == 3
    assert [row['id'] for row in ids_page2.json()['items']] == [5]


def test_single_page_empty_and_304_omit_link_header(paged_client):
    # 单页首页（total=7 <= limit=20）不下发 Link 头
    full = paged_client.get('/v2/error_code')
    assert full.status_code == 200
    assert full.json()['total'] == 7
    assert 'Link' not in full.headers

    # 空结果不下发 Link 头
    empty = paged_client.get('/v2/error_code?name=不存在')
    assert empty.status_code == 200
    assert empty.json() == {'total': 0, 'offset': 0, 'limit': 20, 'items': []}
    assert 'Link' not in empty.headers

    # 304 Not Modified 快速路径不查库也不下发 Link 头
    paged = paged_client.get('/v2/error_code?limit=2')
    assert 'Link' in paged.headers
    etag = paged.headers['ETag']
    not_modified = paged_client.get(
        '/v2/error_code?limit=2',
        headers={'If-None-Match': etag},
    )
    assert not_modified.status_code == 304
    assert not_modified.headers['ETag'] == etag
    assert 'Link' not in not_modified.headers
