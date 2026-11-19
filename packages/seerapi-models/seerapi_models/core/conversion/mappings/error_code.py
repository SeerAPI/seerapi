"""API 映射与转换契约。"""

from seerapi_models.error_code import ErrorCode, ErrorCodeORM

from ..registry import register

register(ErrorCodeORM, ErrorCode)
