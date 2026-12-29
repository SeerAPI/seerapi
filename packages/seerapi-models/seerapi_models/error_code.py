from sqlmodel import Field

from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup


class BaseErrorCode(BaseResModel):
    name: str = Field(description='错误码名称（标识常量名）')
    message: str = Field(description='错误消息')

    @classmethod
    def resource_name(cls) -> str:
        return 'error_code'


class ErrorCode(
    BaseErrorCode,
    BaseAPIResource,
    summary='错误码',
    group=ResourceGroup.SYSTEM,
):
    """游戏 Socket 通信错误码资源，包含错误码名称与客户端提示消息。"""


class ErrorCodeORM(BaseErrorCode, table=True):
    pass
