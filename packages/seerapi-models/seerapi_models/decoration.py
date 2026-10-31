from sqlmodel import Field

from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import api_resource
from seerapi_models.core.assets import AssetPathField


class BaseDecoration(BaseResModel):
    name: str = Field(description='资源名称')
    desc: str = Field(description='资源描述')
    icon_id: int = Field(description='资源ID（对应profilephoto配置中的icon字段）')


class AvatarHeadBase(BaseDecoration):
    icon_path: str | None = AssetPathField(
        template='avatar/head/{icon_id}.png',
        url_field='icon_url',
        description='相对于二进制资源根目录的头像路径',
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'avatar_head'


@api_resource(summary='玩家头像')
class AvatarHead(AvatarHeadBase):
    icon_url: str | None = Field(
        default=None,
        description='头像图片的完整 URL；无资源时为 null',
        schema_extra={'json_schema_extra': {'format': 'uri'}},
    )


class AvatarHeadORM(AvatarHeadBase, table=True):
    pass


@api_resource(summary='玩家头像框')
class AvatarFrame(BaseDecoration):
    @classmethod
    def resource_name(cls) -> str:
        return 'avatar_frame'


class AvatarFrameORM(AvatarFrame, table=True):
    pass


@api_resource(summary='玩家信息页背景')
class NamecardBackground(BaseDecoration):
    @classmethod
    def resource_name(cls) -> str:
        return 'namecard_background'


class NamecardBackgroundORM(NamecardBackground, table=True):
    pass


@api_resource(summary='名称栏背景')
class NicknameBackground(BaseDecoration):
    @classmethod
    def resource_name(cls) -> str:
        return 'nickname_background'


class NicknameBackgroundORM(NicknameBackground, table=True):
    pass


@api_resource(summary='主页背景')
class HomepageBackground(BaseDecoration):
    @classmethod
    def resource_name(cls) -> str:
        return 'homepage_background'


class HomepageBackgroundORM(HomepageBackground, table=True):
    pass


@api_resource(summary='表情')
class Emoji(BaseDecoration):
    @classmethod
    def resource_name(cls) -> str:
        return 'emoji'


class EmojiORM(Emoji, table=True):
    pass
