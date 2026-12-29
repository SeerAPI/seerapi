from sqlmodel import Field

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField


class BaseDecoration(BaseResModel):
    name: str = Field(description='装饰品名称')
    desc: str = Field(description='装饰品描述')
    icon_id: int = Field(
        description='装饰品图像素材编号（对应源配置 profilephoto 的 icon 字段，非记录主键 id）'
    )


class AvatarHeadBase(BaseDecoration):
    icon_path: str | None = AssetPathField(
        template=asset_routes.AVATAR_HEAD.template(id='{icon_id}'),
        url_field='icon_url',
        description='玩家头像图片相对路径',
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'avatar_head'


class AvatarHead(
    AvatarHeadBase,
    BaseAPIResource,
    summary='玩家头像',
    group=ResourceGroup.DECORATION,
):
    """玩家头像装饰品资源，包含头像描述与图片相对路径。"""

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


class AvatarFrame(
    AvatarFrameBase,
    BaseAPIResource,
    summary='玩家头像框',
    group=ResourceGroup.DECORATION,
):
    """玩家头像框装饰品资源，包含头像框描述与图片相对路径。"""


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
    NamecardBackgroundBase,
    BaseAPIResource,
    summary='玩家信息页背景',
    group=ResourceGroup.DECORATION,
):
    """玩家信息页（名片）背景装饰品资源，适用于 Unity 端个人主页名片展示。"""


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


class NicknameBackground(
    NicknameBackgroundBase,
    BaseAPIResource,
    summary='名称栏背景',
    group=ResourceGroup.DECORATION,
):
    """玩家名称栏背景（昵称框）装饰品资源。"""


class NicknameBackgroundORM(NicknameBackgroundBase, table=True):
    pass


class HomepageBackgroundBase(BaseDecoration):
    @classmethod
    def resource_name(cls) -> str:
        return 'homepage_background'


class HomepageBackground(
    HomepageBackgroundBase,
    BaseAPIResource,
    summary='主页背景',
    group=ResourceGroup.DECORATION,
):
    """玩家主页背景装饰品资源，适用于 Unity 端个人主页展示。"""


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


class Emoji(
    EmojiBase,
    BaseAPIResource,
    summary='表情',
    group=ResourceGroup.DECORATION,
):
    """玩家聊天与互动表情装饰品资源。"""


class EmojiORM(EmojiBase, table=True):
    pass
