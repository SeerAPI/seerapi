"""从后端内存、本地文件或远端 URL 加载 OpenAPI 3.1 契约。"""

import json
from pathlib import Path
from typing import Any

import httpx2

from .openapi import OpenAPIDocument


def load_openapi(source: str | None = None) -> OpenAPIDocument:
    """加载并校验 OpenAPI 3.1 契约文档。

    Args:
        source: OpenAPI 输入源。为 None 时直接从 seerapi_backend 在内存中导出，
            不依赖数据库也不生成中间契约文件；传入 http(s) URL 时通过 HTTP 拉取；
            其余情况按本地 JSON 文件路径读取。
    """
    data: Any
    if source is None:
        from seerapi_backend.app import create_app

        app = create_app(lambda: None)  # type: ignore[arg-type]
        data = app.openapi()
    elif source.startswith(('http://', 'https://')):
        response = httpx2.get(source, timeout=30.0)
        response.raise_for_status()
        data = response.json()
    else:
        data = json.loads(Path(source).read_text('utf-8'))

    if not isinstance(data, dict) or 'paths' not in data:
        raise ValueError(f'无效的 OpenAPI 文档: {source}')
    return OpenAPIDocument.model_validate(data)
