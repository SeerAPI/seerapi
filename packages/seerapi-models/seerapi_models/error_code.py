from sqlmodel import Field

from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource


class BaseErrorCode(BaseResModel):
    name: str = Field(description='名称')
    message: str = Field(description='错误消息')

    @classmethod
    def resource_name(cls) -> str:
        return 'error_code'


class ErrorCode(BaseErrorCode, BaseAPIResource, summary='错误码'):
    pass


class ErrorCodeORM(BaseErrorCode, table=True):
    pass
