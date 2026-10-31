from sqlmodel import Field

from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import api_resource


class BaseErrorCode(BaseResModel):
    name: str = Field(description='名称')
    message: str = Field(description='错误消息')

    @classmethod
    def resource_name(cls) -> str:
        return 'error_code'


@api_resource(summary='错误码')
class ErrorCode(BaseErrorCode):
    pass


class ErrorCodeORM(BaseErrorCode, table=True):
    pass
