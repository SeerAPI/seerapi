"""通用分页迭代与按 ID 分片批量拉取。"""

from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from typing import TypeVar

T = TypeVar('T')

DEFAULT_MAX_PAGE_SIZE = 100


async def iter_offset_pages(
    fetch_page: Callable[[int, int], Awaitable[list[T]]],
    *,
    start_offset: int = 0,
    page_size: int = DEFAULT_MAX_PAGE_SIZE,
    max_page_size: int = DEFAULT_MAX_PAGE_SIZE,
) -> AsyncIterator[T]:
    """按 offset/limit 自动翻页遍历列表端点。

    当某页返回条数小于 page_size 时立即停止，避免额外空页请求。
    """
    if start_offset < 0:
        raise ValueError('start_offset 必须大于等于 0')
    if page_size < 1 or page_size > max_page_size:
        raise ValueError(f'page_size 必须在 1 到 {max_page_size} 之间')

    offset = start_offset
    while True:
        page = await fetch_page(offset, page_size)
        for item in page:
            yield item
        if len(page) < page_size:
            break
        offset += page_size


async def fetch_many_by_ids(
    fetch_chunk: Callable[[list[int]], Awaitable[list[T]]],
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
        results.extend(await fetch_chunk(chunk))
    return results
