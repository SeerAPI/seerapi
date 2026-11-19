"""API 映射与转换契约。"""

from seerapi_models.decoration import (
    AvatarFrame,
    AvatarFrameORM,
    AvatarHead,
    AvatarHeadORM,
    Emoji,
    EmojiORM,
    HomepageBackground,
    HomepageBackgroundORM,
    NamecardBackground,
    NamecardBackgroundORM,
    NicknameBackground,
    NicknameBackgroundORM,
)

from ..registry import register

register(AvatarHeadORM, AvatarHead)
register(AvatarFrameORM, AvatarFrame)
register(NamecardBackgroundORM, NamecardBackground)
register(NicknameBackgroundORM, NicknameBackground)
register(HomepageBackgroundORM, HomepageBackground)
register(EmojiORM, Emoji)
