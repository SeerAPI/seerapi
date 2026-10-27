"""API 映射与转换契约。"""

from seerapi_models.error_code import ErrorCode, ErrorCodeORM

from ..registry import register


@register(ErrorCodeORM)
def convert_error_code(source: ErrorCodeORM) -> 'ErrorCode':
    return ErrorCode(
        id=source.id,
        name=source.name,
        message=source.message,
    )
