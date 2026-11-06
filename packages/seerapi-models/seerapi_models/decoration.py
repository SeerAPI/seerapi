from sqlmodel import Field

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource
from seerapi_models.core.assets import AssetPathField


class BaseDecoration(BaseResModel):
    name: str = Field(description='资源名称')
    desc: str = Field(description='资源描述')
    icon_id: int = Field(description='资源ID（对应profilephoto配置中的icon字段）')


class AvatarHeadBase(BaseDecoration):
    icon_path: str | None = AssetPathField(
        template=asset_routes.AVATAR_HEAD.template(id='{icon_id}'),
        url_field='icon_url',
        description='相对于二进制资源根目录的头像路径',
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'avatar_head'


class AvatarHead(AvatarHeadBase, BaseAPIResource, summary='玩家头像'):
    icon_url: str | None = Field(
        default=None,
        description='头像图片的完整 URL；无资源时为 null',
        schema_extra={'json_schema_extra': {'format': 'uri'}},
    )


class AvatarHeadORM(AvatarHeadBase, table=True):
    pass


class AvatarFrameBase(BaseDecoration):
    icon_path: str | None = AssetPathField(
        template=asset_routes.AVATAR_FRAME.template(id='{icon_id}'),
        description='玩家头像框相对路径',
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'avatar_frame'


class AvatarFrame(AvatarFrameBase, BaseAPIResource, summary='玩家头像框'):
    pass


class AvatarFrameORM(AvatarFrameBase, table=True):
    pass


class NamecardBackgroundBase(BaseDecoration):
    icon_path: str | None = AssetPathField(
        template=asset_routes.NAMECARD_BACKGROUND.template(id='{icon_id}'),
        description='玩家信息页背景相对路径',
    )

    thumbnail_path: str | None = AssetPathField(
        template=asset_routes.NAMECARD_THUMBNAIL.template(id='{icon_id}'),
        description='玩家信息页背景缩略图相对路径',
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'namecard_background'


class NamecardBackground(
    NamecardBackgroundBase, BaseAPIResource, summary='玩家信息页背景'
):
    pass


class NamecardBackgroundORM(NamecardBackgroundBase, table=True):
    pass


class NicknameBackgroundBase(BaseDecoration):
    icon_path: str | None = AssetPathField(
        template=asset_routes.NICKNAME_BACKGROUND.template(id='{icon_id}'),
        description='名称栏背景相对路径；无昵称框时为 null',
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'nickname_background'


class NicknameBackground(NicknameBackgroundBase, BaseAPIResource, summary='名称栏背景'):
    pass


class NicknameBackgroundORM(NicknameBackgroundBase, table=True):
    pass


class HomepageBackgroundBase(BaseDecoration):
    @classmethod
    def resource_name(cls) -> str:
        return 'homepage_background'


class HomepageBackground(HomepageBackgroundBase, BaseAPIResource, summary='主页背景'):
    pass


class HomepageBackgroundORM(HomepageBackgroundBase, table=True):
    pass


class EmojiBase(BaseDecoration):
    icon_path: str | None = AssetPathField(
        template=asset_routes.EMOJI.template(id='{icon_id}'),
        description='玩家表情相对路径',
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'emoji'


class Emoji(EmojiBase, BaseAPIResource, summary='表情'):
    pass


class EmojiORM(EmojiBase, table=True):
    pass
