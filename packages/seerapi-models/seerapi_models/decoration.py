from sqlmodel import Field

from seerapi_models.build_model import BaseResModel


class BaseDecoration(BaseResModel):
    name: str = Field(description='资源名称')
    desc: str = Field(description='资源描述')
    icon_id: int = Field(
        description='资源ID（对应profilephoto配置中的icon字段）', primary_key=True
    )


class AvatarHead(BaseDecoration):
    @classmethod
    def resource_name(cls) -> str:
        return 'avatar_head'


class AvatarHeadORM(AvatarHead, table=True):
    pass


class AvatarFrame(BaseDecoration):
    @classmethod
    def resource_name(cls) -> str:
        return 'avatar_frame'


class AvatarFrameORM(AvatarFrame, table=True):
    pass


class NamecardBackground(BaseDecoration):
    @classmethod
    def resource_name(cls) -> str:
        return 'namecard_background'


class NamecardBackgroundORM(NamecardBackground, table=True):
    pass


class NicknameBackground(BaseDecoration):
    @classmethod
    def resource_name(cls) -> str:
        return 'nickname_background'


class NicknameBackgroundORM(NicknameBackground, table=True):
    pass


class HomepageBackground(BaseDecoration):
    @classmethod
    def resource_name(cls) -> str:
        return 'homepage_background'


class HomepageBackgroundORM(HomepageBackground, table=True):
    pass


class Emoji(BaseDecoration):
    @classmethod
    def resource_name(cls) -> str:
        return 'emoji'


class EmojiORM(Emoji, table=True):
    pass
