"""资源根目录是 seer-unity-assets 仓库根目录，公开路径不含部署前缀。"""

from collections.abc import Sequence

from .declarations import (
    AssetParameter,
    AssetRoute,
    ResolvedAssetRoute,
    match_asset_routes,
)

UI = 'newseer/assets/art/ui'
ART = 'newseer/assets/art'

ITEM_ICON_DIRECTORIES = {
    '0': 'item/doodle/icon',
    '1': 'item/cloth/icon',
    '2': 'item/doodle/doodleicon',
    '3': 'item/petitem/icon',
    '4': 'item/doodle/icon',
    '5': 'fitment/icon',
    '6': 'item/throw/icon',
    '10': 'soulbead/icon',
    '11': 'item/skillstone/icon',
    '12': 'item/doodle/icon',
    '13': 'item/cloth/icon',
    '14': 'item/doodle/icon',
    '15': 'item/doodle/icon',
    '17': 'item/doodle/icon',
    '18': 'countermark/gem',
    '23': 'item/doodle/icon',
    '24': 'item/doodle/icon',
    '25': 'item/doodle/icon',
    '26': 'item/doodle/icon',
    '27': 'item/doodle/icon',
}
PET_GENDER_FILES = {'0': 'sex_sexless', '1': 'sex_male', '2': 'sex_female'}
BUFF_ICON_TYPES = {0: 'buff', 1: 'bossbuff'}


def _image(
    name: str,
    path: str,
    source: str,
    summary: str,
    identifier: str = '图像资源编号，不含 .png 后缀',
) -> AssetRoute:
    return AssetRoute(name, path, source, summary, (AssetParameter('id', identifier),))


ITEM_ICON = AssetRoute(
    'item_icon',
    'item/{category_id}/{id}.png',
    f'{UI}/assets/{{category_id}}/{{id}}.png',
    '物品图标',
    (
        AssetParameter(
            'category_id',
            '物品分类编号，对应 Item.category.id',
            values=tuple(ITEM_ICON_DIRECTORIES),
            example='11',
        ),
        AssetParameter('id', '物品 ID；技能石使用 item_id', example='1100105'),
    ),
    value_maps={'category_id': ITEM_ICON_DIRECTORIES},
)
FITMENT_PREVIEW = _image(
    'fitment_preview',
    'item/fitment/{id}/preview.png',
    f'{UI}/assets/fitment/item/{{id}}.png',
    '家具及基地装扮预览图',
)
ACHIEVEMENT_ICON = _image(
    'achievement_icon',
    'achievement/icon/{id}.png',
    f'{UI}/assets/achieve/icon/{{id}}.png',
    '成就图标',
    '源配置 proicon 编号，不是成就记录 ID',
)
ACHIEVEMENT_POINT = _image(
    'achievement_point',
    'achievement/point/{id}.png',
    f'{UI}/assets/achieve/point/{{id}}.png',
    '成就点数图标',
    '成就点数',
)
PET_GENDER = AssetRoute(
    'pet_gender',
    'pet/gender/{id}.png',
    f'{UI}/common/{{id}}.png',
    '精灵性别图标',
    (
        AssetParameter(
            'id',
            '0 无性别；1 雄性；2 雌性',
            values=tuple(PET_GENDER_FILES),
            example='0',
        ),
    ),
    value_maps={'id': PET_GENDER_FILES},
)
AUTOCARD_CARD = _image(
    'autocard_card',
    'autocard/card/{id}.png',
    f'{ART}/autocard/texture/cards/card_{{id}}.png',
    '群星牌卡牌图像',
)
AUTOCARD_MINIPET = _image(
    'autocard_minipet',
    'autocard/minipet/{id}.png',
    f'{ART}/autocard/texture/minipet/minPet_item_{{id}}.png',
    '群星牌小小精灵图像',
)
AUTOCARD_ROLE_CARD = _image(
    'autocard_role_card',
    'autocard/role/card/{id}.png',
    f'{ART}/autocard/texture/roles/card/role_{{id}}.png',
    '群星牌角色卡图像',
    '角色 pic_id，不是角色记录 ID',
)
AUTOCARD_ROLE_HEAD = _image(
    'autocard_role_head',
    'autocard/role/head/{id}.png',
    f'{ART}/autocard/texture/roles/head/head_{{id}}.png',
    '群星牌角色头像',
    '角色 pic_id，不是角色记录 ID',
)
AUTOCARD_ROLE_SKILL = _image(
    'autocard_role_skill',
    'autocard/role/skill/{id}.png',
    f'{ART}/autocard/texture/roles/skill/skill{{id}}.png',
    '群星牌角色技能图标',
    '角色 skill_id',
)
PET_BODY = _image(
    'pet_body',
    'pet/{id}/body.png',
    f'{UI}/assets/pet/body/{{id}}.png',
    '精灵立绘',
    '精灵或皮肤的 resource_id',
)
PET_HEAD = _image(
    'pet_head',
    'pet/{id}/head.png',
    f'{UI}/assets/pet/head/{{id}}.png',
    '精灵头像',
    '精灵或皮肤的 resource_id',
)
TYPE_ICON = _image(
    'type_icon', 'type/{id}/icon.png', f'{UI}/assets/pettype/{{id}}.png', '精灵属性图标'
)
EQUIP_PREVIEW = _image(
    'equip_preview',
    'equip/{id}/preview.png',
    f'{UI}/assets/item/cloth/prev/{{id}}.png',
    '装备图像',
)
EQUIP_ICON = _image(
    'equip_icon',
    'equip/{id}/icon.png',
    f'{UI}/assets/item/cloth/icon/{{id}}.png',
    '装备缩略图',
)
SUIT_ICON = _image(
    'suit_icon',
    'suit/{id}/icon.png',
    f'{UI}/assets/item/cloth/suiticon/{{id}}.png',
    '套装图标',
)
TITLE_ICON = _image(
    'title_icon',
    'title/{id}/icon.png',
    f'{UI}/assets/achieve/title/{{id}}.png',
    '称号图标',
)
MINTMARK_ICON = _image(
    'mintmark_icon',
    'mintmark/{id}.png',
    f'{UI}/assets/countermark/icon/{{id}}.png',
    '刻印图标',
)
MINTMARK_GEM = _image(
    'mintmark_gem',
    'mintmark/gem/{id}.png',
    f'{UI}/assets/countermark/gem/{{id}}.png',
    '刻印宝石图标',
)
AVATAR_HEAD = _image(
    'avatar_head',
    'decoration/head/{id}.png',
    f'{UI}/assets/avatar/head/{{id}}.png',
    '玩家头像',
    '装饰 icon_id，不是装饰记录 ID',
)
AVATAR_FRAME = _image(
    'avatar_frame',
    'decoration/head_frame/{id}.png',
    f'{UI}/assets/avatar/frame/{{id}}.png',
    '玩家头像框',
    '装饰 icon_id，可为 0',
)
NAMECARD_BACKGROUND = _image(
    'namecard_background',
    'decoration/namecard_background/{id}.png',
    f'{UI}/assets/namecard/cardbg/{{id}}.png',
    '玩家信息页背景',
    '装饰 icon_id',
)
NAMECARD_THUMBNAIL = _image(
    'namecard_thumbnail',
    'decoration/namecard_background/thumbnail/{id}.png',
    f'{UI}/assets/namecard/smallcard/{{id}}.png',
    '玩家信息页背景缩略图',
    '装饰 icon_id',
)
NICKNAME_BACKGROUND = _image(
    'nickname_background',
    'decoration/nickname_background/{id}.png',
    f'{UI}/assets/titlebg/{{id}}.png',
    '名称栏背景',
    '装饰 icon_id',
)
EMOJI = _image(
    'emoji',
    'decoration/emoji/{id}.png',
    f'{UI}/assets/expression/{{id}}.png',
    '玩家表情',
    '装饰 icon_id',
)
ABNORMAL_ICON = _image(
    'abnormal_icon',
    'effect/abnormal/{id}.png',
    f'{UI}/assets/battleeffect/abnormal/{{id}}.png',
    '异常状态图标',
)
SIGN_ICON = AssetRoute(
    'sign_icon',
    'effect/sign/{id}.png',
    f'{UI}/assets/battleeffect/signbuff/{{id}}.png',
    '战斗印记图标',
    (
        AssetParameter(
            'id',
            '印记编号，或「印记编号_图标子编号」',
            pattern=r'^[0-9]+(?:_[0-9]+)?$',
            example='107_9',
        ),
    ),
)
BUFF_ICON = AssetRoute(
    'buff_icon',
    'effect/{buff_type}/{id}.png',
    f'{UI}/assets/battleeffect/{{buff_type}}/{{id}}.png',
    '通用战斗效果或 Boss 特性图标',
    (
        AssetParameter(
            'buff_type',
            'buff 通用效果；bossbuff Boss 特性',
            values=tuple(BUFF_ICON_TYPES.values()),
            example='buff',
        ),
        AssetParameter('id', '效果图标编号'),
    ),
    value_maps={'buff_type': {'buff': 'buff', 'bossbuff': 'bosseffect'}},
)
SOULMARK_ICON = _image(
    'soulmark_icon',
    'soulmark/{id}.png',
    f'{UI}/assets/effecticon/{{id}}.png',
    '魂印图标',
    'effectIcon.icon_id，不是魂印记录 ID',
)
SOMUA_ACHIEVEMENT_ICON = _image(
    'somua_achievement_icon',
    'somua/achievement/{id}.png',
    f'{UI}/assets/dangoactivity/achievements/icon_achieve_{{id}}.png',
    '苏摩徽章图标',
)
SOMUA_RANK_ICON = _image(
    'somua_rank_icon',
    'somua/rank/{id}.png',
    f'{UI}/assets/dangoactivity/ranks/icon_rank_{{id}}.png',
    '苏摩段位图标',
)
SOMUA_STATUS_EFFECT_ICON = _image(
    'somua_status_effect_icon',
    'somua/status_effect/{id}.png',
    f'{UI}/assets/dangoactivity/buffs/icon_buff_{{id}}.png',
    '苏摩战斗状态图标',
)
SOMUA_ICON = _image(
    'somua_icon',
    'somua/{id}.png',
    f'{UI}/assets/dangoactivity/somua/{{id}}.png',
    '苏摩图标',
    '苏摩 resource_id（源配置 pet_id），不是苏摩记录 ID',
)

# 具体路径优先于 effect/{buff_type} 这样的分类参数路径。
ASSET_ROUTES = (
    ITEM_ICON,
    FITMENT_PREVIEW,
    ACHIEVEMENT_ICON,
    ACHIEVEMENT_POINT,
    PET_GENDER,
    AUTOCARD_CARD,
    AUTOCARD_MINIPET,
    AUTOCARD_ROLE_CARD,
    AUTOCARD_ROLE_HEAD,
    AUTOCARD_ROLE_SKILL,
    PET_BODY,
    PET_HEAD,
    TYPE_ICON,
    EQUIP_PREVIEW,
    EQUIP_ICON,
    SUIT_ICON,
    TITLE_ICON,
    MINTMARK_ICON,
    MINTMARK_GEM,
    AVATAR_HEAD,
    AVATAR_FRAME,
    NAMECARD_BACKGROUND,
    NAMECARD_THUMBNAIL,
    NICKNAME_BACKGROUND,
    EMOJI,
    ABNORMAL_ICON,
    SIGN_ICON,
    BUFF_ICON,
    SOULMARK_ICON,
    SOMUA_ACHIEVEMENT_ICON,
    SOMUA_RANK_ICON,
    SOMUA_STATUS_EFFECT_ICON,
    SOMUA_ICON,
)


def resolve_public_path(
    public_path: str,
    *,
    asset_routes: Sequence[AssetRoute] = ASSET_ROUTES,
) -> ResolvedAssetRoute:
    """将公开相对路径按注册优先级解析为对应路由与底层源文件路径。"""
    return match_asset_routes(public_path, asset_routes)
