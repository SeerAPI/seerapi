"""通用分页迭代与按 ID 分片批量拉取。"""

from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from typing import TypeVar

from seerapi_models.common import Page

T = TypeVar('T')

DEFAULT_MAX_PAGE_SIZE = 100


async def iter_offset_pages(
    fetch_page: Callable[[int, int], Awaitable[Page[T] | list[T]]],
    *,
    start_offset: int = 0,
    page_size: int = DEFAULT_MAX_PAGE_SIZE,
    max_page_size: int = DEFAULT_MAX_PAGE_SIZE,
) -> AsyncIterator[T]:
    """按 offset/limit 自动翻页遍历列表端点。

    对 ``Page[T]`` 响应利用 ``has_next`` / ``total`` 精确判断是否还有下一页，
    避免总数恰好为 ``page_size`` 整数倍时发出多余的空页请求；
    对裸数组响应在返回条数小于 ``page_size`` 时立即停止。
    """
    if start_offset < 0:
        raise ValueError('start_offset 必须大于等于 0')
    if page_size < 1 or page_size > max_page_size:
        raise ValueError(f'page_size 必须在 1 到 {max_page_size} 之间')

    offset = start_offset
    while True:
        page = await fetch_page(offset, page_size)
        if isinstance(page, Page):
            for item in page.items:
                yield item
            if not page.has_next or not page.items:
                break
            offset = page.offset + len(page.items)
        else:
            for item in page:
                yield item
            if len(page) < page_size:
                break
            offset += page_size


async def fetch_many_by_ids(
    fetch_chunk: Callable[[list[int]], Awaitable[Page[T] | list[T]]],
    ids: Sequence[int],
    *,
    chunk_size: int = DEFAULT_MAX_PAGE_SIZE,
    max_chunk_size: int = DEFAULT_MAX_PAGE_SIZE,
) -> list[T]:
    """按 ID 列表自动去重、排序并分片批量拉取资源。"""
    if chunk_size < 1 or chunk_size > max_chunk_size:
        raise ValueError(f'chunk_size 必须在 1 到 {max_chunk_size} 之间')

    unique_ids = sorted(set(ids))
    if not unique_ids:
        return []

    results: list[T] = []
    for start in range(0, len(unique_ids), chunk_size):
        chunk = unique_ids[start : start + chunk_size]
        batch = await fetch_chunk(chunk)
        results.extend(batch.items if isinstance(batch, Page) else batch)
    return results
