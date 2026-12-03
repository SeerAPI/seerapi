"""二进制资源 URL 解析、句柄视图与并发下载客户端。"""

import asyncio
from collections.abc import AsyncIterator, Iterable, Iterator, Mapping
from contextlib import suppress
from dataclasses import dataclass, field
import os
from pathlib import Path
import tempfile
from typing import Any, ClassVar, Literal, TypeVar, overload

from hishel import AsyncBaseStorage
from hishel.httpx2 import AsyncCacheClient, AsyncCacheTransport
import httpx2
from pydantic import BaseModel

from seerapi_models.core.assets import AssetPlatform, AssetURLGenerator

from .config import merge_asset_base_urls
from .exceptions import (
    APIConnectionError,
    APITimeoutError,
    NotFoundError,
    raise_for_status,
)

TModel = TypeVar('TModel', bound=BaseModel)


def _atomic_write_bytes(dest: Path, data: bytes) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=dest.parent, prefix='.seerapi-tmp-')
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, 'wb') as file_obj:
            file_obj.write(data)
        os.replace(tmp_path, dest)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
    return dest


@dataclass(frozen=True, slots=True)
class AssetContent:
    """下载后的二进制资源内容及其 HTTP 元信息。"""

    content: bytes
    url: str
    path: str
    platform: AssetPlatform
    content_type: str | None = None
    etag: str | None = None

    def save(self, dest: Path | str) -> Path:
        """将二进制内容原子写入目标文件路径（自动创建父目录）。"""
        return _atomic_write_bytes(Path(dest), self.content)


@dataclass(frozen=True, slots=True)
class AssetHandle:
    """单个二进制资源字段句柄，绑定路径、所属平台与下载客户端。"""

    path: str | None
    platform: AssetPlatform
    _client: 'AssetClient' = field(repr=False, compare=False)

    def __bool__(self) -> bool:
        return self.path is not None

    @property
    def url(self) -> str | None:
        """返回完整资源 URL；路径为 None 时返回 None。"""
        return self._client.url(self.path, platform=self.platform)

    async def fetch(self) -> AssetContent | None:
        """拉取二进制内容；字段路径为 None 时直接返回 None。"""
        if self.path is None:
            return None
        return await self._client.fetch(self.path, platform=self.platform)

    async def exists(self) -> bool:
        """发送 HEAD 请求检查资源是否存在；路径为 None 或 404 时返回 False。"""
        if self.path is None:
            return False
        return await self._client.exists(self.path, platform=self.platform)

    async def download(
        self,
        dest: Path | str,
        *,
        chunk_size: int = 65536,
    ) -> Path | None:
        """流式下载并原子写入目标路径；字段路径为 None 时返回 None。"""
        if self.path is None:
            return None
        return await self._client.download(
            self.path,
            dest,
            platform=self.platform,
            chunk_size=chunk_size,
        )

    def stream(self, *, chunk_size: int = 65536) -> AsyncIterator[bytes]:
        """流式迭代读取二进制字节块；路径为 None 时抛出 ValueError。"""
        if self.path is None:
            raise ValueError('该资源字段路径为 None，无法流式读取')
        return self._client.stream(
            self.path,
            platform=self.platform,
            chunk_size=chunk_size,
        )


@dataclass(frozen=True, slots=True)
class AssetHandleList:
    """多值二进制资源字段句柄集合（如 Buff.icon_paths）。"""

    paths: tuple[str, ...]
    platform: AssetPlatform
    _client: 'AssetClient' = field(repr=False, compare=False)

    def __len__(self) -> int:
        return len(self.paths)

    def __bool__(self) -> bool:
        return bool(self.paths)

    def __iter__(self) -> Iterator[AssetHandle]:
        for path in self.paths:
            yield AssetHandle(path=path, platform=self.platform, _client=self._client)

    @overload
    def __getitem__(self, index: int) -> AssetHandle: ...

    @overload
    def __getitem__(self, index: slice) -> list[AssetHandle]: ...

    def __getitem__(self, index: int | slice) -> AssetHandle | list[AssetHandle]:
        if isinstance(index, slice):
            return [
                AssetHandle(path=p, platform=self.platform, _client=self._client)
                for p in self.paths[index]
            ]
        return AssetHandle(
            path=self.paths[index], platform=self.platform, _client=self._client
        )

    @property
    def urls(self) -> list[str]:
        """返回全部资源的完整 URL 列表。"""
        result: list[str] = []
        for path in self.paths:
            url = self._client.url(path, platform=self.platform)
            if url is not None:
                result.append(url)
        return result

    @overload
    async def fetch_all(
        self,
        *,
        concurrency: int = 8,
        ignore_missing: Literal[False] = False,
    ) -> list[AssetContent]: ...

    @overload
    async def fetch_all(
        self,
        *,
        concurrency: int = 8,
        ignore_missing: Literal[True],
    ) -> list[AssetContent | None]: ...

    async def fetch_all(
        self,
        *,
        concurrency: int = 8,
        ignore_missing: bool = False,
    ) -> Any:
        """按顺序并发拉取全部二进制资源。"""
        return await self._client.fetch_many(
            list(self),
            concurrency=concurrency,
            ignore_missing=ignore_missing,
        )

    @overload
    async def download_all(
        self,
        dest_dir: Path | str,
        *,
        concurrency: int = 8,
        ignore_missing: Literal[False] = False,
    ) -> list[Path]: ...

    @overload
    async def download_all(
        self,
        dest_dir: Path | str,
        *,
        concurrency: int = 8,
        ignore_missing: Literal[True],
    ) -> list[Path | None]: ...

    async def download_all(
        self,
        dest_dir: Path | str,
        *,
        concurrency: int = 8,
        ignore_missing: bool = False,
    ) -> Any:
        """按相对路径结构并发下载全部资源到 dest_dir。"""
        return await self._client.download_many(
            list(self),
            dest_dir,
            concurrency=concurrency,
            ignore_missing=ignore_missing,
        )


class AssetsView:
    """绑定到单个数据模型实例的二进制资源视图基类。"""

    # 子类覆写：(属性名, 模型字段名, 平台, 是否多值)
    _ASSET_FIELDS: ClassVar[tuple[tuple[str, str, AssetPlatform, bool], ...]] = ()

    __slots__ = ('_client', '_model')

    def __init__(self, model: BaseModel, client: 'AssetClient') -> None:
        self._model = model
        self._client = client

    def _handle(self, path: str | None, *, platform: AssetPlatform) -> AssetHandle:
        return AssetHandle(path=path, platform=platform, _client=self._client)

    def _handle_list(
        self, paths: Iterable[str], *, platform: AssetPlatform
    ) -> AssetHandleList:
        return AssetHandleList(
            paths=tuple(paths), platform=platform, _client=self._client
        )

    def urls(
        self,
        *,
        platform: AssetPlatform | None = None,
    ) -> dict[str, str | list[str] | None]:
        """返回该模型全部二进制资源字段的完整 URL 映射（键为视图属性名）。"""
        result: dict[str, str | list[str] | None] = {}
        for attr_name, field_name, field_platform, multiple in self._ASSET_FIELDS:
            if platform is not None and field_platform != platform:
                continue
            raw_value = getattr(self._model, field_name)
            if multiple:
                result[attr_name] = [
                    url
                    for p in raw_value
                    if (url := self._client.url(p, platform=field_platform)) is not None
                ]
            else:
                result[attr_name] = self._client.url(raw_value, platform=field_platform)
        return result

    def handles(self, *, platform: AssetPlatform | None = None) -> list[AssetHandle]:
        """展开该模型上全部非空资源句柄列表。"""
        result: list[AssetHandle] = []
        for _, field_name, field_platform, multiple in self._ASSET_FIELDS:
            if platform is not None and field_platform != platform:
                continue
            raw_value = getattr(self._model, field_name)
            if multiple:
                result.extend(
                    AssetHandle(path=p, platform=field_platform, _client=self._client)
                    for p in raw_value
                )
            elif raw_value is not None:
                result.append(
                    AssetHandle(
                        path=raw_value, platform=field_platform, _client=self._client
                    )
                )
        return result

    async def fetch_all(
        self,
        *,
        platform: AssetPlatform | None = None,
        concurrency: int = 8,
        ignore_missing: bool = False,
    ) -> dict[str, AssetContent | list[AssetContent | None] | None]:
        """并发拉取该模型上的全部二进制资源（按视图属性名组织返回）。"""
        selected = [
            spec
            for spec in self._ASSET_FIELDS
            if platform is None or spec[2] == platform
        ]
        tasks: list[tuple[str, bool, AssetHandle | AssetHandleList]] = []
        flat_handles: list[AssetHandle] = []
        slices: list[tuple[str, bool, int, int]] = []

        for attr_name, field_name, field_platform, multiple in selected:
            raw_value = getattr(self._model, field_name)
            if multiple:
                hl = self._handle_list(raw_value, platform=field_platform)
                tasks.append((attr_name, True, hl))
                start = len(flat_handles)
                flat_handles.extend(hl)
                slices.append((attr_name, True, start, len(flat_handles)))
            else:
                h = self._handle(raw_value, platform=field_platform)
                tasks.append((attr_name, False, h))
                start = len(flat_handles)
                flat_handles.append(h)
                slices.append((attr_name, False, start, len(flat_handles)))

        fetched = await self._client.fetch_many(
            flat_handles,
            concurrency=concurrency,
            ignore_missing=ignore_missing,
        )
        result: dict[str, AssetContent | list[AssetContent | None] | None] = {}
        for attr_name, multiple, start, end in slices:
            if multiple:
                result[attr_name] = list(fetched[start:end])
            else:
                result[attr_name] = fetched[start]
        return result

    async def download_all(
        self,
        dest_dir: Path | str,
        *,
        platform: AssetPlatform | None = None,
        concurrency: int = 8,
        ignore_missing: bool = False,
    ) -> dict[str, Path | list[Path | None] | None]:
        """并发下载该模型上的全部二进制资源到 dest_dir（保留相对路径结构）。"""
        selected = [
            spec
            for spec in self._ASSET_FIELDS
            if platform is None or spec[2] == platform
        ]
        flat_handles: list[AssetHandle] = []
        slices: list[tuple[str, bool, int, int]] = []

        for attr_name, field_name, field_platform, multiple in selected:
            raw_value = getattr(self._model, field_name)
            if multiple:
                hl = self._handle_list(raw_value, platform=field_platform)
                start = len(flat_handles)
                flat_handles.extend(hl)
                slices.append((attr_name, True, start, len(flat_handles)))
            else:
                h = self._handle(raw_value, platform=field_platform)
                start = len(flat_handles)
                flat_handles.append(h)
                slices.append((attr_name, False, start, len(flat_handles)))

        downloaded = await self._client.download_many(
            flat_handles,
            dest_dir,
            concurrency=concurrency,
            ignore_missing=ignore_missing,
        )
        result: dict[str, Path | list[Path | None] | None] = {}
        for attr_name, multiple, start, end in slices:
            if multiple:
                result[attr_name] = list(downloaded[start:end])
            else:
                result[attr_name] = downloaded[start]
        return result


class AssetClient:
    """二进制资源 URL 解析与异步下载客户端。"""

    def __init__(
        self,
        *,
        asset_base_urls: Mapping[AssetPlatform, str] | None = None,
        cache: bool = True,
        cache_storage: AsyncBaseStorage | None = None,
        timeout: float | httpx2.Timeout = 30.0,
        transport: httpx2.AsyncBaseTransport | None = None,
        http_client: httpx2.AsyncClient | None = None,
    ) -> None:
        merged = merge_asset_base_urls(asset_base_urls)
        self._url_generator = AssetURLGenerator(asset_base_urls=merged)
        if http_client is not None:
            self._http = http_client
            self._owns_client = False
        elif cache:
            effective_transport: httpx2.AsyncBaseTransport | None = transport
            if transport is not None and not isinstance(transport, AsyncCacheTransport):
                effective_transport = AsyncCacheTransport(
                    next_transport=transport,
                    storage=cache_storage,
                    rfc=True,
                )
            self._http = AsyncCacheClient(
                timeout=timeout,
                transport=effective_transport,
                storage=cache_storage,
                rfc=True,
            )
            self._owns_client = True
        else:
            self._http = httpx2.AsyncClient(timeout=timeout, transport=transport)
            self._owns_client = True

    @property
    def base_urls(self) -> Mapping[AssetPlatform, str]:
        """当前各平台资源根地址映射（只读）。"""
        return self._url_generator.asset_base_urls

    async def aclose(self) -> None:
        """关闭内部 HTTP 客户端（若由外部注入则不关闭）。"""
        if self._owns_client:
            await self._http.aclose()

    def url(
        self,
        path: str | None,
        *,
        platform: AssetPlatform = 'unity',
    ) -> str | None:
        """根据相对路径与平台拼接并转义完整资源 URL。"""
        return self._url_generator.url(path, platform=platform)

    def populate_urls(self, model: TModel) -> TModel:
        """使用当前 asset_base_urls 重新填充模型中声明的 url_field。"""
        return self._url_generator.generate(model)

    def _require_url(self, path: str, platform: AssetPlatform) -> str:
        resolved = self.url(path, platform=platform)
        if resolved is None:
            raise ValueError('资源路径不能为空')
        return resolved

    async def _send(self, method: str, url: str) -> httpx2.Response:
        try:
            response = await self._http.request(method, url)
        except httpx2.TimeoutException as exc:
            raise APITimeoutError(f'请求资源超时: {url}', cause=exc) from exc
        except httpx2.HTTPError as exc:
            raise APIConnectionError(f'请求资源失败: {url}: {exc}', cause=exc) from exc
        return response

    async def fetch(
        self,
        path: str,
        *,
        platform: AssetPlatform = 'unity',
    ) -> AssetContent:
        """拉取二进制资源内容（复用 HTTP 缓存与 ETag/304 条件请求）。"""
        resolved_url = self._require_url(path, platform)
        response = await self._send('GET', resolved_url)
        raise_for_status(response)
        return AssetContent(
            content=response.content,
            url=resolved_url,
            path=path,
            platform=platform,
            content_type=response.headers.get('content-type'),
            etag=response.headers.get('etag'),
        )

    async def exists(
        self,
        path: str,
        *,
        platform: AssetPlatform = 'unity',
    ) -> bool:
        """通过 HEAD 请求检查资源是否存在；404 返回 False。"""
        resolved_url = self._require_url(path, platform)
        response = await self._send('HEAD', resolved_url)
        if response.status_code == 404:
            return False
        raise_for_status(response)
        return True

    async def stream(
        self,
        path: str,
        *,
        platform: AssetPlatform = 'unity',
        chunk_size: int = 65536,
    ) -> AsyncIterator[bytes]:
        """流式迭代读取二进制资源字节块。"""
        resolved_url = self._require_url(path, platform)
        try:
            async with self._http.stream('GET', resolved_url) as response:
                if not response.is_success:
                    await response.aread()
                    raise_for_status(response)
                async for chunk in response.aiter_bytes(chunk_size=chunk_size):
                    yield chunk
        except httpx2.TimeoutException as exc:
            raise APITimeoutError(
                f'流式读取资源超时: {resolved_url}', cause=exc
            ) from exc
        except httpx2.HTTPError as exc:
            raise APIConnectionError(
                f'流式读取资源失败: {resolved_url}: {exc}', cause=exc
            ) from exc

    async def download(
        self,
        path: str,
        dest: Path | str,
        *,
        platform: AssetPlatform = 'unity',
        chunk_size: int = 65536,
    ) -> Path:
        """流式下载二进制资源并原子写入目标文件（自动创建父目录）。"""
        dest_path = Path(dest)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(dir=dest_path.parent, prefix='.seerapi-tmp-')
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(fd, 'wb') as file_obj:
                async for chunk in self.stream(
                    path, platform=platform, chunk_size=chunk_size
                ):
                    file_obj.write(chunk)
            os.replace(tmp_path, dest_path)
        except BaseException:
            with suppress(FileNotFoundError):
                os.unlink(tmp_path)
            raise
        return dest_path

    async def fetch_many(
        self,
        items: Iterable[AssetHandle | str],
        *,
        platform: AssetPlatform = 'unity',
        concurrency: int = 8,
        ignore_missing: bool = False,
    ) -> list[AssetContent | None]:
        """按输入顺序限流并发拉取一批资源（支持直接传入 AssetHandle 或相对路径）。"""
        if concurrency < 1:
            raise ValueError('concurrency 必须大于等于 1')

        item_list = list(items)
        if not item_list:
            return []

        semaphore = asyncio.Semaphore(concurrency)

        async def _one(item: AssetHandle | str) -> AssetContent | None:
            if isinstance(item, AssetHandle):
                if item.path is None:
                    return None
                target_path, target_platform = item.path, item.platform
            else:
                target_path, target_platform = item, platform

            async with semaphore:
                try:
                    return await self.fetch(target_path, platform=target_platform)
                except NotFoundError:
                    if ignore_missing:
                        return None
                    raise

        return list(await asyncio.gather(*(_one(item) for item in item_list)))

    async def download_many(
        self,
        items: Iterable[AssetHandle | str],
        dest_dir: Path | str,
        *,
        platform: AssetPlatform = 'unity',
        concurrency: int = 8,
        ignore_missing: bool = False,
        chunk_size: int = 65536,
    ) -> list[Path | None]:
        """按相对路径结构限流并发下载一批资源到 dest_dir。"""
        if concurrency < 1:
            raise ValueError('concurrency 必须大于等于 1')

        item_list = list(items)
        if not item_list:
            return []

        root = Path(dest_dir)
        semaphore = asyncio.Semaphore(concurrency)

        async def _one(item: AssetHandle | str) -> Path | None:
            if isinstance(item, AssetHandle):
                if item.path is None:
                    return None
                target_path, target_platform = item.path, item.platform
            else:
                target_path, target_platform = item, platform

            # 先经 AssetURLGenerator 校验相对路径，杜绝路径穿越
            self._require_url(target_path, target_platform)
            dest_path = root / Path(*target_path.split('/'))

            async with semaphore:
                try:
                    return await self.download(
                        target_path,
                        dest_path,
                        platform=target_platform,
                        chunk_size=chunk_size,
                    )
                except NotFoundError:
                    if ignore_missing:
                        return None
                    raise

        return list(await asyncio.gather(*(_one(item) for item in item_list)))
