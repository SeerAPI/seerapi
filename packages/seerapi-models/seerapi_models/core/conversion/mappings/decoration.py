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


@register(AvatarHeadORM)
def convert_avatar_head(source: AvatarHeadORM) -> 'AvatarHead':
    return AvatarHead(
        id=source.id,
        name=source.name,
        desc=source.desc,
        icon_id=source.icon_id,
        icon_path=source.icon_path,
    )


@register(AvatarFrameORM)
def convert_avatar_frame(source: AvatarFrameORM) -> 'AvatarFrame':
    return AvatarFrame(
        icon_path=source.icon_path,
        id=source.id,
        name=source.name,
        desc=source.desc,
        icon_id=source.icon_id,
    )


@register(NamecardBackgroundORM)
def convert_namecard_background(source: NamecardBackgroundORM) -> 'NamecardBackground':
    return NamecardBackground(
        icon_path=source.icon_path,
        thumbnail_path=source.thumbnail_path,
        id=source.id,
        name=source.name,
        desc=source.desc,
        icon_id=source.icon_id,
    )


@register(NicknameBackgroundORM)
def convert_nickname_background(source: NicknameBackgroundORM) -> 'NicknameBackground':
    return NicknameBackground(
        icon_path=source.icon_path,
        id=source.id,
        name=source.name,
        desc=source.desc,
        icon_id=source.icon_id,
    )


@register(HomepageBackgroundORM)
def convert_homepage_background(source: HomepageBackgroundORM) -> 'HomepageBackground':
    return HomepageBackground(
        id=source.id,
        name=source.name,
        desc=source.desc,
        icon_id=source.icon_id,
    )


@register(EmojiORM)
def convert_emoji(source: EmojiORM) -> 'Emoji':
    return Emoji(
        icon_path=source.icon_path,
        id=source.id,
        name=source.name,
        desc=source.desc,
        icon_id=source.icon_id,
    )
