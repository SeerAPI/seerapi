"""SeerAPI SDK 分层异常定义。"""

from typing import Any

import httpx2


class SeerAPIError(Exception):
    """SeerAPI SDK 所有异常的基类。"""


class APIConnectionError(SeerAPIError):
    """网络连接或传输层异常。"""

    def __init__(self, message: str, *, cause: Exception | None = None) -> None:
        super().__init__(message)
        self.cause = cause


class APITimeoutError(APIConnectionError):
    """请求超时异常。"""


class APIStatusError(SeerAPIError):
    """服务端返回非 2xx 状态码时抛出。"""

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        url: str,
        response: httpx2.Response,
        detail: Any = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.url = url
        self.response = response
        self.detail = detail


class NotFoundError(APIStatusError):
    """目标资源或二进制文件不存在（404）。"""


class ValidationError(APIStatusError):
    """请求参数校验失败（422）。"""


class ServerError(APIStatusError):
    """服务端内部错误（5xx）。"""


def _extract_error_detail(response: httpx2.Response) -> Any:
    try:
        payload = response.json()
    except ValueError:
        text = response.text.strip()
        return text or None
    if isinstance(payload, dict) and 'detail' in payload:
        return payload['detail']
    return payload


def raise_for_status(response: httpx2.Response) -> None:
    """将非 2xx HTTP 响应映射为 SDK 分层异常。"""
    if response.is_success:
        return

    status = response.status_code
    url = str(response.request.url)
    detail = _extract_error_detail(response)
    message = f'HTTP {status} {url}'
    if detail is not None:
        message = f'{message}: {detail}'

    error_cls: type[APIStatusError]
    if status == 404:
        error_cls = NotFoundError
    elif status == 422:
        error_cls = ValidationError
    elif status >= 500:
        error_cls = ServerError
    else:
        error_cls = APIStatusError

    raise error_cls(
        message,
        status_code=status,
        url=url,
        response=response,
        detail=detail,
    )
