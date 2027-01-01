"""由共享资源声明生成路由，校验和 OpenAPI 共用参数定义。"""

from collections.abc import Awaitable, Callable
from inspect import Parameter, Signature
import logging
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi import Path as PathParameter
from fastapi.staticfiles import StaticFiles
from scalar_fastapi import add_scalar_reference
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import Scope

from seerapi_assets import AssetRoute
from seerapi_assets.routes import ASSET_ROUTES

logger = logging.getLogger(__name__)

API_SUMMARY = 'SeerAPI 二进制图片资源访问接口（V2）'
API_DESCRIPTION = (
    '按公开资源路径返回赛尔号游戏静态 PNG 图片。\n\n'
    '- 支持 `GET` 与 `HEAD` 请求；\n'
    '- 支持 `ETag` / `Last-Modified` 条件请求（`304 Not Modified`）；\n'
    '- 支持 `Range` 字节范围请求（`206 Partial Content`）。'
)
API_LICENSE_INFO: dict[str, str] = {
    'name': 'MITNC-1.0',
    'url': 'https://github.com/the-shop/mitnc/blob/v1.0/LICENSE',
}

ASSET_TAG_METADATA: tuple[dict[str, str], ...] = (
    {
        'name': 'pet',
        'x-displayName': '精灵素材',
        'description': '精灵立绘、头像及性别图标 PNG 资源。',
    },
    {
        'name': 'type',
        'x-displayName': '属性素材',
        'description': '精灵属性图标 PNG 资源。',
    },
    {
        'name': 'effect',
        'x-displayName': '战斗效果',
        'description': '异常状态、战斗印记及通用战斗效果/Boss 特性图标 PNG 资源。',
    },
    {
        'name': 'soulmark',
        'x-displayName': '魂印',
        'description': '精灵魂印图标 PNG 资源。',
    },
    {
        'name': 'mintmark',
        'x-displayName': '刻印与宝石',
        'description': '刻印与刻印宝石图标 PNG 资源。',
    },
    {
        'name': 'item',
        'x-displayName': '物品与家具',
        'description': '各类游戏物品图标及家具/基地装扮预览图 PNG 资源。',
    },
    {
        'name': 'equip',
        'x-displayName': '装备部件',
        'description': '赛尔装备部件预览图与缩略图 PNG 资源。',
    },
    {
        'name': 'suit',
        'x-displayName': '套装',
        'description': '赛尔套装图标 PNG 资源。',
    },
    {
        'name': 'achievement',
        'x-displayName': '成就',
        'description': '成就图标与成就点数图标 PNG 资源。',
    },
    {
        'name': 'title',
        'x-displayName': '称号',
        'description': '成就称号图标 PNG 资源。',
    },
    {
        'name': 'autocard',
        'x-displayName': '群星牌',
        'description': '群星牌卡牌、小小精灵及角色图像 PNG 资源。',
    },
    {
        'name': 'somua',
        'x-displayName': '苏摩',
        'description': '苏摩图标、徽章、段位及乱斗战斗状态图标 PNG 资源。',
    },
    {
        'name': 'decoration',
        'x-displayName': '玩家装饰',
        'description': '玩家头像、头像框、信息页背景、名称栏背景及表情 PNG 资源。',
    },
)


def _build_asset_openapi_tags() -> list[dict[str, str]]:
    used_tags = {route.path.split('/')[0] for route in ASSET_ROUTES}
    tags = [dict(meta) for meta in ASSET_TAG_METADATA if meta['name'] in used_tags]
    known = {meta['name'] for meta in ASSET_TAG_METADATA}
    for extra in sorted(used_tags - known):
        tags.append({'name': extra})
    return tags


class _DynamicAssetFiles:
    """按 asset_root 当前真实路径缓存 StaticFiles，支持原子软链版本切换。"""

    def __init__(self, asset_root: str | Path) -> None:
        self._root = Path(asset_root)
        # 用单个不可变元组保存 (resolved_dir, StaticFiles)，避免多线程下读写撕裂。
        self._cache: tuple[Path, StaticFiles] | None = None

    def _current_files(self) -> StaticFiles:
        resolved = self._root.resolve()
        cache = self._cache
        if cache is None or cache[0] != resolved:
            files = StaticFiles(directory=resolved, check_dir=False)
            self._cache = (resolved, files)
            return files
        return cache[1]

    async def get_response(self, path: str, scope: Scope) -> Response:
        return await self._current_files().get_response(path, scope)


def _create_endpoint(
    route: AssetRoute, files: _DynamicAssetFiles
) -> Callable[..., Awaitable[Response]]:
    async def get_asset(request: Request, **parameters: str) -> Response:
        try:
            response = await files.get_response(
                route.source_path(**parameters), request.scope
            )
        except StarletteHTTPException as error:
            if error.status_code == 404:
                raise HTTPException(404, '资源不存在') from error
            # 文件权限错误属于服务端配置问题，不应向客户端要求身份认证。
            if error.status_code != 401:
                raise
            logger.exception('无法读取资源：%s', route.name)
            raise HTTPException(500, '无法读取资源') from error
        except OSError as error:
            logger.exception('无法读取资源：%s', route.name)
            raise HTTPException(500, '无法读取资源') from error
        response.headers['Cache-Control'] = 'public, max-age=0, must-revalidate'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        return response

    parameters = [
        Parameter('request', Parameter.POSITIONAL_OR_KEYWORD, annotation=Request)
    ]
    for parameter in route.parameters:
        # Literal 的枚举和 Path 的正则同时用于请求校验与 OpenAPI。
        annotation = Literal[parameter.values] if parameter.values else str
        parameters.append(
            Parameter(
                parameter.name,
                Parameter.KEYWORD_ONLY,
                annotation=annotation,
                default=PathParameter(
                    description=parameter.description,
                    examples=[parameter.example],
                    pattern=None if parameter.values else parameter.pattern,
                ),
            )
        )
    # FastAPI 在注册时读取签名；无需另外手写 parameters Schema 或绕过校验。
    get_asset.__signature__ = Signature(parameters, return_annotation=Response)  # type: ignore[attr-defined]
    return get_asset


def create_app(asset_root: str | Path) -> FastAPI:
    """asset_root 可指向普通资源目录或物化产出的 current 符号链接。

    允许同步容器稍后创建目录或原子切换版本软链；服务无需重启即可感知新版本。
    """
    files = _DynamicAssetFiles(asset_root)
    app = FastAPI(
        title='SeerAPI 二进制资源访问接口',
        summary=API_SUMMARY,
        version='2',
        description=API_DESCRIPTION,
        license_info=API_LICENSE_INFO,
        openapi_tags=_build_asset_openapi_tags(),
        openapi_url='/docs/v2/openapi.json',
        docs_url=None,
        redoc_url=None,
    )
    for route in ASSET_ROUTES:
        endpoint = _create_endpoint(route, files)
        app.add_api_route(
            '/' + route.path,
            endpoint,
            methods=['GET'],
            response_class=Response,
            response_model=None,
            summary=route.summary,
            description=(
                f'获取{route.summary}（`{route.media_type}`）。'
                '支持 `HEAD`、条件请求与 `Range` 字节范围请求。'
            ),
            tags=[route.path.split('/')[0]],
            operation_id=f'get_{route.name}',
            responses={
                200: {
                    'description': route.summary,
                    'content': {
                        route.media_type: {
                            'schema': {'type': 'string', 'format': 'binary'}
                        }
                    },
                },
                206: {
                    'description': '请求的字节范围',
                    'content': {
                        route.media_type: {
                            'schema': {'type': 'string', 'format': 'binary'}
                        }
                    },
                },
                304: {'description': '资源未修改'},
                400: {'description': 'Range 请求头格式无效'},
                404: {'description': '资源不存在'},
                416: {'description': '字节范围不可满足'},
                500: {'description': '无法读取资源'},
            },
        )
        app.add_api_route(
            '/' + route.path,
            endpoint,
            methods=['HEAD'],
            include_in_schema=False,
        )

    add_scalar_reference(app, route='/docs/v2')
    return app


def create_default_app() -> FastAPI:
    """供 Uvicorn --factory 使用；无需数据库或主 API 服务。"""
    return create_app(os.environ.get('SEERAPI_ASSET_ROOT', 'assets'))
