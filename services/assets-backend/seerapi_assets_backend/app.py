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

from seerapi_assets import AssetRoute
from seerapi_assets.routes import ASSET_ROUTES

logger = logging.getLogger(__name__)


def _create_endpoint(
    route: AssetRoute, files: StaticFiles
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
    """asset_root 指向资源仓库根目录；允许同步容器稍后创建该目录。"""
    files = StaticFiles(directory=Path(asset_root).resolve(), check_dir=False)
    app = FastAPI(
        title='SeerAPI 二进制资源访问接口',
        version='2',
        description='按公开资源路径返回 PNG 图片。支持 HEAD、条件请求和字节范围请求。',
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
