"""
集中式 API 注释配置

本文件包含所有模型的 OpenAPI 注释，作为统一的配置管理。
键为模型类名，值为 APIComment 对象。
"""

from pydantic import BaseModel, Field

import seerapi_models as M
from seerapi_models.build_model import BaseResModel


class APIComment(BaseModel):
    """模型的 OpenAPI 说明注释"""

    name_en: str = Field(description='模型英文名称')
    name_cn: str = Field(description='模型中文名称，用于生成 summary 字段')
    examples: list = Field(
        description='模型对象示例，将被写入到 OpenAPI 模型中的 examples 字段中'
    )
    tags: list[str] = Field(
        description='模型所属的标签，将被写入到该模型相关请求操作 的 tags 字段中'
    )
    description: str = Field(
        description='模型描述，将被写入到该模型相关请求操作的 description 字段中'
    )


# API 注释字典：键为模型类名（字符串），值为 APIComment 对象
API_COMMENTS: dict[type[BaseResModel], APIComment] = {
    # 成就相关
    M.Achievement: APIComment(
        name_en='achievement',
        name_cn='成就',
        examples=[
            {
                'is_ability_bonus': False,
                'ability_desc': None,
                'type': {
                    'id': 0,
                    'url': 'https://api.seerapi.com/v1/achievement_type/0',
                },
                'branch': {
                    'id': 79,
                    'url': 'https://api.seerapi.com/v1/achievement_branch/79',
                },
                'next_level_achievement': {
                    'id': 1079003,
                    'url': 'https://api.seerapi.com/v1/achievement/1079003',
                },
                'prev_level_achievement': {
                    'id': 1079001,
                    'url': 'https://api.seerapi.com/v1/achievement/1079001',
                },
                'attr_bonus': None,
                'id': 1079002,
                'name': '派对乐不停（二）',
                'point': 10,
                'desc': '举办10场派对',
                'is_hide': False,
                'title_id': None,
                'title': None,
                'original_title': None,
                'hash': '7952fd41',
            }
        ],
        tags=['成就'],
        description='成就资源。该模型同时集成了具有能力加成的成就称号数据，通过is_ability_bonus字段区分。<br>'
        '**注意**：该资源的ID字段是通过计算得出的，因为游戏内数据中没有提供ID。<br>'
        '计算公式为：`(类型ID + 1) * 1000000 + 分支ID * 1000 + 成就ID`',
    ),
    M.Title: APIComment(
        name_en='title',
        name_cn='成就称号',
        examples=[
            {
                'is_ability_bonus': True,
                'ability_desc': '体力+100，防御+25，特防+25',
                'type': {
                    'id': 5,
                    'url': 'https://api.seerapi.com/v1/achievement_type/5',
                },
                'branch': {
                    'id': 129,
                    'url': 'https://api.seerapi.com/v1/achievement_branch/129',
                },
                'next_level_achievement': None,
                'prev_level_achievement': None,
                'attr_bonus': {
                    'atk': 0,
                    'def': 25,
                    'sp_atk': 0,
                    'sp_def': 25,
                    'spd': 0,
                    'hp': 100,
                    'percent': False,
                    'total': 150,
                },
                'id': 6129032,
                'name': '神话',
                'point': 10,
                'desc': '成为2018年年费VIP',
                'is_hide': False,
                'title_id': 300,
                'title': '神话',
                'original_title': '神话',
            }
        ],
        tags=['成就', '称号'],
        description='成就称号资源，包含具有能力加成的成就称号数据。',
    ),
    M.AchievementType: APIComment(
        name_en='achievement_type',
        name_cn='成就类型',
        examples=[
            {
                'id': 1,
                'name': '精灵类',
                'point_total': 795,
                'achievement': [],
                'branch': [
                    {'id': 1, 'url': 'https://api.seerapi.com/v1/achievement_branch/1'},
                    {
                        'id': 49,
                        'url': 'https://api.seerapi.com/v1/achievement_branch/49',
                    },
                    {
                        'id': 62,
                        'url': 'https://api.seerapi.com/v1/achievement_branch/62',
                    },
                    {
                        'id': 100,
                        'url': 'https://api.seerapi.com/v1/achievement_branch/100',
                    },
                    {
                        'id': 101,
                        'url': 'https://api.seerapi.com/v1/achievement_branch/101',
                    },
                    {
                        'id': 102,
                        'url': 'https://api.seerapi.com/v1/achievement_branch/102',
                    },
                    {'id': 9, 'url': 'https://api.seerapi.com/v1/achievement_branch/9'},
                    {
                        'id': 55,
                        'url': 'https://api.seerapi.com/v1/achievement_branch/55',
                    },
                    {
                        'id': 108,
                        'url': 'https://api.seerapi.com/v1/achievement_branch/108',
                    },
                    {
                        'id': 121,
                        'url': 'https://api.seerapi.com/v1/achievement_branch/121',
                    },
                    {
                        'id': 167,
                        'url': 'https://api.seerapi.com/v1/achievement_branch/167',
                    },
                ],
                'hash': '6da999fa',
            }
        ],
        tags=['成就', '分类'],
        description='成就类型分类。',
    ),
    M.AchievementBranch: APIComment(
        name_en='achievement_branch',
        name_cn='成就分支',
        examples=[
            {
                'id': 62,
                'name': '特殊精灵收集',
                'point_total': 200,
                'is_series': False,
                'achievement': [
                    {
                        'id': 2062001,
                        'url': 'https://api.seerapi.com/v1/achievement/2062001',
                    },
                    {
                        'id': 2062002,
                        'url': 'https://api.seerapi.com/v1/achievement/2062002',
                    },
                    {
                        'id': 2062003,
                        'url': 'https://api.seerapi.com/v1/achievement/2062003',
                    },
                    {
                        'id': 2062004,
                        'url': 'https://api.seerapi.com/v1/achievement/2062004',
                    },
                    {
                        'id': 2062005,
                        'url': 'https://api.seerapi.com/v1/achievement/2062005',
                    },
                    {
                        'id': 2062006,
                        'url': 'https://api.seerapi.com/v1/achievement/2062006',
                    },
                    {
                        'id': 2062007,
                        'url': 'https://api.seerapi.com/v1/achievement/2062007',
                    },
                    {
                        'id': 2062008,
                        'url': 'https://api.seerapi.com/v1/achievement/2062008',
                    },
                    {
                        'id': 2062009,
                        'url': 'https://api.seerapi.com/v1/achievement/2062009',
                    },
                    {
                        'id': 2062010,
                        'url': 'https://api.seerapi.com/v1/achievement/2062010',
                    },
                ],
                'type': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/achievement_type/1',
                },
                'hash': '82c26263',
            }
        ],
        tags=['成就'],
        description='成就嵌套结构的中间层，没什么实际意义，仅用于还原游戏内数据结构。',
    ),
    M.AchievementCategory: APIComment(
        name_en='achievement_category',
        name_cn='成就分类',
        examples=[
            {
                'id': 1,
                'name': 'hide_achievement',
                'achievement': [
                    {
                        'id': 3103019,
                        'url': 'https://api.seerapi.com/v1/achievement/3103019',
                    },
                    {
                        'id': 3103025,
                        'url': 'https://api.seerapi.com/v1/achievement/3103025',
                    },
                    {
                        'id': 3103027,
                        'url': 'https://api.seerapi.com/v1/achievement/3103027',
                    },
                ],
                'hash': '3e9da18f',
            }
        ],
        tags=['成就', '分类'],
        description='成就分类，目前只有一个隐藏成就的分类。',
    ),
    M.Autocard: APIComment(
        name_en='autocard',
        name_cn='群星牌卡牌',
        examples=[
            {
                'type': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/autocard_cardtype/1',
                },
                'element_type': {
                    'id': 4,
                    'url': 'https://api.seerapi.com/v1/autocard_element_type/4',
                },
                'id': 105,
                'name': '灵翼蜂',
                'description': '战斗开始时立刻发动1次攻击，攻击时获得+2攻击值，攻击后排精灵时额外获得+2生命值',
                'level': 2,
                'cost': 3,
                'is_token': False,
                'attack': 3,
                'health': 2,
                'is_awakened': False,
                'awaken_card': {
                    'id': 10105,
                    'url': 'https://api.seerapi.com/v1/autocard/10105',
                },
                'non_awaken_card': None,
                'hash': '146bdb1d',
            }
        ],
        tags=['群星牌'],
        description='群星牌卡牌资源，包含所有群星牌卡牌数据，当然也包括衍生卡。',
    ),
    M.AutocardCardType: APIComment(
        name_en='autocard_cardtype',
        name_cn='群星牌卡牌类型',
        examples=[
            {
                'id': 4,
                'name': '衍生魔法卡',
                'autocard': [
                    {'id': 20006, 'url': 'https://api.seerapi.com/v1/autocard/20006'},
                    {'id': 20015, 'url': 'https://api.seerapi.com/v1/autocard/20015'},
                    {'id': 20016, 'url': 'https://api.seerapi.com/v1/autocard/20016'},
                    {'id': 20017, 'url': 'https://api.seerapi.com/v1/autocard/20017'},
                    {'id': 20021, 'url': 'https://api.seerapi.com/v1/autocard/20021'},
                    {'id': 20022, 'url': 'https://api.seerapi.com/v1/autocard/20022'},
                    {'id': 20023, 'url': 'https://api.seerapi.com/v1/autocard/20023'},
                    {'id': 20024, 'url': 'https://api.seerapi.com/v1/autocard/20024'},
                    {'id': 20025, 'url': 'https://api.seerapi.com/v1/autocard/20025'},
                    {'id': 20031, 'url': 'https://api.seerapi.com/v1/autocard/20031'},
                    {'id': 20032, 'url': 'https://api.seerapi.com/v1/autocard/20032'},
                ],
                'hash': '9154c6ce',
            }
        ],
        tags=['群星牌', '分类'],
        description='群星牌卡牌类型资源。',
    ),
    M.AutocardElementType: APIComment(
        name_en='autocard_element_type',
        name_cn='卡牌元素类型',
        examples=[
            {
                'id': 6,
                'name': '机械',
                'autocard': [
                    {'id': 121, 'url': 'https://api.seerapi.com/v1/autocard/121'},
                    {'id': 122, 'url': 'https://api.seerapi.com/v1/autocard/122'},
                    {'id': 123, 'url': 'https://api.seerapi.com/v1/autocard/123'},
                    {'id': 124, 'url': 'https://api.seerapi.com/v1/autocard/124'},
                    {'id': 125, 'url': 'https://api.seerapi.com/v1/autocard/125'},
                    {'id': 126, 'url': 'https://api.seerapi.com/v1/autocard/126'},
                    {'id': 127, 'url': 'https://api.seerapi.com/v1/autocard/127'},
                    {'id': 128, 'url': 'https://api.seerapi.com/v1/autocard/128'},
                    {'id': 129, 'url': 'https://api.seerapi.com/v1/autocard/129'},
                    {'id': 130, 'url': 'https://api.seerapi.com/v1/autocard/130'},
                    {'id': 131, 'url': 'https://api.seerapi.com/v1/autocard/131'},
                    {'id': 132, 'url': 'https://api.seerapi.com/v1/autocard/132'},
                    {'id': 133, 'url': 'https://api.seerapi.com/v1/autocard/133'},
                    {'id': 134, 'url': 'https://api.seerapi.com/v1/autocard/134'},
                    {'id': 135, 'url': 'https://api.seerapi.com/v1/autocard/135'},
                    {'id': 136, 'url': 'https://api.seerapi.com/v1/autocard/136'},
                    {'id': 137, 'url': 'https://api.seerapi.com/v1/autocard/137'},
                    {'id': 138, 'url': 'https://api.seerapi.com/v1/autocard/138'},
                    {'id': 139, 'url': 'https://api.seerapi.com/v1/autocard/139'},
                    {'id': 140, 'url': 'https://api.seerapi.com/v1/autocard/140'},
                    {'id': 10121, 'url': 'https://api.seerapi.com/v1/autocard/10121'},
                    {'id': 10122, 'url': 'https://api.seerapi.com/v1/autocard/10122'},
                    {'id': 10123, 'url': 'https://api.seerapi.com/v1/autocard/10123'},
                    {'id': 10124, 'url': 'https://api.seerapi.com/v1/autocard/10124'},
                    {'id': 10125, 'url': 'https://api.seerapi.com/v1/autocard/10125'},
                    {'id': 10126, 'url': 'https://api.seerapi.com/v1/autocard/10126'},
                    {'id': 10127, 'url': 'https://api.seerapi.com/v1/autocard/10127'},
                    {'id': 10128, 'url': 'https://api.seerapi.com/v1/autocard/10128'},
                    {'id': 10129, 'url': 'https://api.seerapi.com/v1/autocard/10129'},
                    {'id': 10130, 'url': 'https://api.seerapi.com/v1/autocard/10130'},
                    {'id': 10131, 'url': 'https://api.seerapi.com/v1/autocard/10131'},
                    {'id': 10132, 'url': 'https://api.seerapi.com/v1/autocard/10132'},
                    {'id': 10133, 'url': 'https://api.seerapi.com/v1/autocard/10133'},
                    {'id': 10134, 'url': 'https://api.seerapi.com/v1/autocard/10134'},
                    {'id': 10135, 'url': 'https://api.seerapi.com/v1/autocard/10135'},
                    {'id': 10136, 'url': 'https://api.seerapi.com/v1/autocard/10136'},
                    {'id': 10137, 'url': 'https://api.seerapi.com/v1/autocard/10137'},
                    {'id': 10138, 'url': 'https://api.seerapi.com/v1/autocard/10138'},
                    {'id': 10139, 'url': 'https://api.seerapi.com/v1/autocard/10139'},
                    {'id': 10140, 'url': 'https://api.seerapi.com/v1/autocard/10140'},
                    {'id': 20016, 'url': 'https://api.seerapi.com/v1/autocard/20016'},
                    {'id': 20017, 'url': 'https://api.seerapi.com/v1/autocard/20017'},
                    {'id': 30005, 'url': 'https://api.seerapi.com/v1/autocard/30005'},
                    {'id': 40005, 'url': 'https://api.seerapi.com/v1/autocard/40005'},
                ],
                'role': [],
                'hash': '3973130b',
            }
        ],
        tags=['群星牌', '分类'],
        description='群星牌卡牌元素类型资源。',
    ),
    M.SpellAutocard: APIComment(
        name_en='autocard_spellcard',
        name_cn='群星牌魔法卡',
        examples=[
            {
                'type': {
                    'id': 4,
                    'url': 'https://api.seerapi.com/v1/autocard_cardtype/4',
                },
                'element_type': {
                    'id': 0,
                    'url': 'https://api.seerapi.com/v1/autocard_element_type/0',
                },
                'id': 20024,
                'name': '觉醒奖励',
                'description': '招募一张等级5的精灵牌',
                'level': 0,
                'cost': 0,
                'is_token': True,
                'hash': '24941800',
            }
        ],
        tags=['群星牌'],
        description='群星牌魔法卡资源，包含所有群星牌魔法卡数据，包括衍生卡。',
    ),
    M.PetAutocard: APIComment(
        name_en='autocard_petcard',
        name_cn='群星牌精灵卡',
        examples=[
            {
                'type': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/autocard_cardtype/1',
                },
                'element_type': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/autocard_element_type/1',
                },
                'id': 19,
                'name': '魔灵仙女',
                'description': '自身属性提升时，使己方其他草系精灵获得+1/+1',
                'level': 5,
                'cost': 3,
                'is_token': False,
                'attack': 3,
                'health': 6,
                'is_awakened': False,
                'awaken_card': {
                    'id': 10019,
                    'url': 'https://api.seerapi.com/v1/autocard/10019',
                },
                'non_awaken_card': None,
                'hash': 'adb5439f',
            }
        ],
        tags=['群星牌'],
        description='群星牌精灵卡资源，包含所有群星牌精灵卡数据，包括衍生卡。',
    ),
    M.AutocardRole: APIComment(
        name_en='autocard_role',
        name_cn='群星牌角色',
        examples=[
            {
                'id': 19,
                'name': '卫兵·雅各布',
                'description': '常年驻守于精灵太空站的卫兵雅各布，在枯燥的环境下磨练出了强大的牌技！呃…玩忽职守什么的绝对是没有的！',
                'health': 50,
                'skill_desc': '招募一张精灵牌，其中存在一张上一次对战的对手阵容精灵牌的普通原始复制，选择正确则获得该精灵牌，选择错误则无法获得，每回合限1次（游戏开始2回合后可使用）',
                'is_passive_skill': False,
                'skill_cost': 0,
                'skill_game_limit': 0,
                'skill_round_limit': 1,
                'element_type': {
                    'id': 999,
                    'url': 'https://api.seerapi.com/v1/autocard_element_type/999',
                },
                'hash': 'ad378aef',
            }
        ],
        tags=['群星牌'],
        description='群星牌角色资源，包含所有可以选择的群星牌角色数据。',
    ),
    M.AutocardField: APIComment(
        name_en='autocard_field',
        name_cn='群星牌场地',
        examples=[
            {
                'id': 8,
                'name': '乔特鲁德',
                'buff_stage': {
                    '0': [
                        {
                            'name': '乔特鲁德',
                            'description': '游戏开始时，所有玩家开局时拥有“龙蛋”（无法攻击；无法出售、觉醒、偷取、复制或移回手牌，无法成为卡牌和技能的目标）\r\n升级商店时，龙蛋获得+3/+3',
                            'open_turn': 0,
                        }
                    ],
                    '1': [
                        {
                            'name': '潜龙勿用',
                            'description': '商店阶段结束时，龙蛋额外获得+4/+4',
                            'open_turn': 5,
                        },
                        {
                            'name': '暗龙出世',
                            'description': '立刻移除龙蛋，并召唤1只索兰特；索兰特的属性值为龙蛋的两倍，并获得【护盾】、【强毒】，无法觉醒、偷取、复制或移回手牌，无法成为卡牌和技能的目标',
                            'open_turn': 5,
                        },
                        {
                            'name': '龙脉滋养',
                            'description': '商店阶段开始时，若龙蛋存活，获得2枚金币',
                            'open_turn': 5,
                        },
                    ],
                    '2': [
                        {
                            'name': '龙啸九天',
                            'description': '若龙蛋存活，立刻移除龙蛋，并召唤1只索西斯；索西斯的属性为龙蛋的两倍，被视为拥有所有系别，并获得【连击】、【护盾】、【强毒】，无法觉醒、偷取、复制或移回手牌，无法成为卡牌和技能的目标，龙蛋不存在时无法选择',
                            'open_turn': 10,
                        },
                        {
                            'name': '龙魂庇佑',
                            'description': '若己方没有龙蛋存活，商店阶段结束时，己方随机3只精灵获得+5/+5',
                            'open_turn': 10,
                        },
                        {
                            'name': '金玉龙祥',
                            'description': '若龙蛋存活，立刻移除龙蛋，并召唤1只黄金圣龙；黄金圣龙的属性与龙蛋相同，且在商店阶段开始时，若黄金圣龙在场，己方获得3枚金币，无法觉醒、偷取、复制或移回手牌，无法成为卡牌和技能的目标，龙蛋不存在时无法选择',
                            'open_turn': 10,
                        },
                    ],
                },
                'hash': '44204d3a',
            }
        ],
        tags=['群星牌'],
        description='群星牌场地资源，包含所有群星牌场地数据。',
    ),
    # 战斗效果相关
    M.AbnormalEffect: APIComment(
        name_en='battle_effect',
        name_cn='异常状态',
        examples=[
            {
                'id': 20,
                'name': '失明',
                'desc': '弱化类异常状态，该状态下精灵使用攻击技能50%miss，若为必中技能则50%命中效果失效且无法造成攻击伤害',
                'type': [
                    {
                        'id': 1,
                        'url': 'https://api.seerapi.com/v1/battle_effect_type/1',
                    }
                ],
                'resistance': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/resistance_category/1',
                },
                'hash': 'fa7cf7b',
            }
        ],
        tags=['战斗状态', '异常状态'],
        description='异常状态资源，包含所有异常状态数据。',
    ),
    M.AbnormalEffectCategory: APIComment(
        name_en='battle_effect_type',
        name_cn='异常状态类型',
        examples=[
            {
                'id': 3,
                'name': '限制类',
                'effect': [
                    {
                        'id': 19,
                        'url': 'https://api.seerapi.com/v1/battle_effect/19',
                    },
                    {
                        'id': 32,
                        'url': 'https://api.seerapi.com/v1/battle_effect/32',
                    },
                    {
                        'id': 38,
                        'url': 'https://api.seerapi.com/v1/battle_effect/38',
                    },
                ],
                'hash': 'ad1a9de2',
            }
        ],
        tags=['战斗状态', '异常状态', '分类'],
        description='异常状态类型，用于分类不同类型的异常状态。',
    ),
    M.FieldEffect: APIComment(
        name_en='field_effect',
        name_cn='场地效果',
        examples=[
            {
                'id': 2,
                'name': '星璨舞台',
                'desc': '精灵战斗时造成的攻击伤害提升130%且每回合结束时会恢复自身所有技能1点PP值',
                'type': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/field_effect_type/1',
                },
                'hash': 'a81e39ee',
            },
        ],
        tags=['战斗状态', '场地效果'],
        description='场地效果资源，包含所有场地效果数据。',
    ),
    M.FieldEffectType: APIComment(
        name_en='field_effect_type',
        name_cn='场地效果类型',
        examples=[
            {
                'id': 1,
                'effect': [
                    {'id': 1, 'url': 'https://api.seerapi.com/v1/field_effect/1'},
                    {'id': 2, 'url': 'https://api.seerapi.com/v1/field_effect/2'},
                ],
                'hash': '4c42fb5',
            }
        ],
        tags=['战斗状态', '场地效果', '分类'],
        description='场地效果类型，用于分类不同类型的场地效果，分类逻辑尚不明确，该资源仅反应游戏内数据。',
    ),
    M.Buff: APIComment(
        name_en='buff',
        name_cn='Buff',
        examples=[
            {
                'id': 264,
                'desc': '自身{roundnext[0]}攻击有{1}%使对手{abst[2]}',
                'tag': '施加异常',
                'tag_description': 'roundnext, abst',
                'icon': [14],
                'type': {
                    'id': 0,
                    'url': 'https://api.seerapi.com/v1/buff_type/0',
                },
                'desc_tag': 'roundnext, abst',
                'hash': 'f3a2c1d0',
            },
            {
                'id': 3503,
                'desc': '每回合开始时为自身附加200点护罩',
                'tag': '护罩',
                'tag_description': None,
                'icon': [32],
                'type': {
                    'id': 0,
                    'url': 'https://api.seerapi.com/v1/buff_type/0',
                },
                'desc_tag': None,
                'hash': 'b8e7f6a5',
            },
        ],
        tags=['战斗状态', 'Buff'],
        description='Buff 配置资源，描述战斗中精灵身上显示的增益/减益效果图标及其描述。',
    ),
    M.BuffType: APIComment(
        name_en='buff_type',
        name_cn='Buff 图标类型',
        examples=[
            {
                'id': 0,
                'buff': [
                    {'id': 264, 'url': 'https://api.seerapi.com/v1/buff/264'},
                    {'id': 3503, 'url': 'https://api.seerapi.com/v1/buff/3503'},
                ],
                'hash': 'c1d2e3f4',
            }
        ],
        tags=['战斗状态', 'Buff', '分类'],
        description='Buff 图标类型，对应游戏内配置的 icontype 字段，用于区分 Buff 图标的展示方式。',
    ),
    M.Sign: APIComment(
        name_en='sign',
        name_cn='印记',
        examples=[
            {
                'id': 151,
                'name': '态',
                'desc': None,
                'sort': 1,
                'is_show_num': False,
                'num_des': '当前形态',
                'subitem': {
                    '2': {
                        'subitem_id': 2,
                        'name': '怀生菩怜态',
                        'desc': '自身使用技能后随机附加1种弱化类异常状态，未触发则己方场下所有精灵恢复99点体力；自身的技能以光系结算攻击伤害',
                        'icon_subid': 2,
                    },
                    '3': {
                        'subitem_id': 3,
                        'name': '拒赦怒威态',
                        'desc': '自身所有技能先制+1；所有攻击必定打出致命一击且造成伤害提升100%；自身的技能以混沌系结算攻击伤害',
                        'icon_subid': 3,
                    },
                },
            }
        ],
        tags=['战斗状态', '印记'],
        description='印记资源，包含印记类战斗状态数据。',
    ),
    # EID 效果
    M.EidEffect: APIComment(
        name_en='eid_effect',
        name_cn='eid效果',
        examples=[{'id': 400, 'args_num': 6, 'hash': '6a210819'}],
        tags=['eid效果'],
        description='该资源描述并整理了赛尔号内部实现的一种通用效果，'
        '魂印，特性，装备，能量珠效果在内部都通过 eid 描述，'
        '同一 eid 效果可视作判定完全相同的效果，即使它们的类型不同。',
    ),
    # 元素类型
    M.ElementType: APIComment(
        name_en='element_type',
        name_cn='属性',
        examples=[
            {
                'id': 16,
                'name': '圣灵',
                'name_en': 'saint',
                'relations': [
                    {
                        'target_type': {
                            'id': 1,
                            'url': 'https://api.seerapi.com/v1/element_type/1',
                        },
                        'multiple': 2.0,
                    },
                    {
                        'target_type': {
                            'id': 2,
                            'url': 'https://api.seerapi.com/v1/element_type/2',
                        },
                        'multiple': 2.0,
                    },
                    {
                        'target_type': {
                            'id': 3,
                            'url': 'https://api.seerapi.com/v1/element_type/3',
                        },
                        'multiple': 2.0,
                    },
                    {
                        'target_type': {
                            'id': 4,
                            'url': 'https://api.seerapi.com/v1/element_type/4',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 5,
                            'url': 'https://api.seerapi.com/v1/element_type/5',
                        },
                        'multiple': 2.0,
                    },
                    {
                        'target_type': {
                            'id': 6,
                            'url': 'https://api.seerapi.com/v1/element_type/6',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 7,
                            'url': 'https://api.seerapi.com/v1/element_type/7',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 8,
                            'url': 'https://api.seerapi.com/v1/element_type/8',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 9,
                            'url': 'https://api.seerapi.com/v1/element_type/9',
                        },
                        'multiple': 2.0,
                    },
                    {
                        'target_type': {
                            'id': 10,
                            'url': 'https://api.seerapi.com/v1/element_type/10',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 11,
                            'url': 'https://api.seerapi.com/v1/element_type/11',
                        },
                        'multiple': 0.5,
                    },
                    {
                        'target_type': {
                            'id': 12,
                            'url': 'https://api.seerapi.com/v1/element_type/12',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 13,
                            'url': 'https://api.seerapi.com/v1/element_type/13',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 14,
                            'url': 'https://api.seerapi.com/v1/element_type/14',
                        },
                        'multiple': 0.5,
                    },
                    {
                        'target_type': {
                            'id': 15,
                            'url': 'https://api.seerapi.com/v1/element_type/15',
                        },
                        'multiple': 0.5,
                    },
                    {
                        'target_type': {
                            'id': 16,
                            'url': 'https://api.seerapi.com/v1/element_type/16',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 17,
                            'url': 'https://api.seerapi.com/v1/element_type/17',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 18,
                            'url': 'https://api.seerapi.com/v1/element_type/18',
                        },
                        'multiple': 2.0,
                    },
                    {
                        'target_type': {
                            'id': 19,
                            'url': 'https://api.seerapi.com/v1/element_type/19',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 20,
                            'url': 'https://api.seerapi.com/v1/element_type/20',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 221,
                            'url': 'https://api.seerapi.com/v1/element_type/221',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 222,
                            'url': 'https://api.seerapi.com/v1/element_type/222',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 223,
                            'url': 'https://api.seerapi.com/v1/element_type/223',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 224,
                            'url': 'https://api.seerapi.com/v1/element_type/224',
                        },
                        'multiple': 0.5,
                    },
                    {
                        'target_type': {
                            'id': 225,
                            'url': 'https://api.seerapi.com/v1/element_type/225',
                        },
                        'multiple': 1.0,
                    },
                    {
                        'target_type': {
                            'id': 226,
                            'url': 'https://api.seerapi.com/v1/element_type/226',
                        },
                        'multiple': 2.0,
                    },
                ],
                'hash': 'd6e790aa',
            }
        ],
        tags=['属性'],
        description='属性资源，该资源仅作为基础资源，保存属性克制关系等数据。'
        '本资源仅包含单属性数据，推荐仅用于属性关系计算，如需获取完整属性信息（包括双属性），请优先使用 TypeCombination 资源。',
    ),
    M.TypeCombination: APIComment(
        name_en='element_type_combination',
        name_cn='属性组合',
        examples=[
            {
                'id': 100,
                'name': '圣灵 地面',
                'name_en': 'saint_ground',
                'primary': {
                    'id': 16,
                    'url': 'https://api.seerapi.com/v1/element_type/16',
                },
                'secondary': {
                    'id': 7,
                    'url': 'https://api.seerapi.com/v1/element_type/7',
                },
                'is_double': True,
                'hash': '637da042',
            }
        ],
        tags=['属性', '组合'],
        description='属性组合资源，所有包含所有的单属性和双属性数据。'
        '注意"第一属性"和"第二属性"仅为了区分两个属性，游戏内并无主次之分。',
    ),
    # 特性和效果
    M.VariationEffect: APIComment(
        name_en='variation_effect',
        name_cn='特质效果',
        examples=[
            {
                'id': 1075,
                'name': '守护',
                'desc': '3%几率受到攻击伤害减半',
                'effect': {
                    'effect_args': [3, 0],
                    'effect': {
                        'id': 404,
                        'url': 'https://api.seerapi.com/v1/eid_effect/404',
                    },
                },
                'effect_alias': '404_3_0',
                'hash': 'fd1200eb',
            }
        ],
        tags=['精灵', '特质', '特性'],
        description='异能精灵特质效果，该资源的ID字段是一段为特质分配的特性ID区段，从1072开始。',
    ),
    M.PetEffect: APIComment(
        name_en='pet_effect',
        name_cn='特性',
        examples=[
            {
                'id': 1009,
                'name': '飞空',
                'desc': '飞行属性技能威力增加5%',
                'effect': {
                    'effect_args': [4, 5],
                    'effect': {
                        'id': 28,
                        'url': 'https://api.seerapi.com/v1/eid_effect/28',
                    },
                },
                'star_level': 0,
                'effect_group': {
                    'id': 4,
                    'url': 'https://api.seerapi.com/v1/pet_effect_group/4',
                },
                'effect_alias': '28_4_5',
                'hash': 'd7952756',
            }
        ],
        tags=['精灵', '特性'],
        description='精灵特性，该资源的ID字段不一定连续。',
    ),
    M.PetEffectGroup: APIComment(
        name_en='pet_effect_group',
        name_cn='特性组',
        examples=[
            {
                'id': 4,
                'name': '飞空',
                'effect': [
                    {
                        'id': 1009,
                        'url': 'https://api.seerapi.com/v1/pet_effect/1009',
                    },
                    {
                        'id': 1344,
                        'url': 'https://api.seerapi.com/v1/pet_effect/1344',
                    },
                    {
                        'id': 1345,
                        'url': 'https://api.seerapi.com/v1/pet_effect/1345',
                    },
                    {
                        'id': 1346,
                        'url': 'https://api.seerapi.com/v1/pet_effect/1346',
                    },
                    {
                        'id': 2075,
                        'url': 'https://api.seerapi.com/v1/pet_effect/2075',
                    },
                    {
                        'id': 2076,
                        'url': 'https://api.seerapi.com/v1/pet_effect/2076',
                    },
                ],
                'hash': '67yh89pk',
            }
        ],
        tags=['精灵', '特性', '分类'],
        description='特性组，用于分组同名特性（0~5星）。',
    ),
    # 刻印相关
    M.AbilityMintmark: APIComment(
        name_en='ability_mintmark',
        name_cn='能力刻印',
        examples=[
            {
                'type': {
                    'id': 0,
                    'url': 'https://api.seerapi.com/v1/mintmark_type/0',
                },
                'rarity': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/mintmark_rarity/1',
                },
                'pet': None,
                'id': 10393,
                'name': '2016全国线下赛冠军刻印',
                'desc': '特攻+50 特防+30 速度+25 体力+60',
                'max_attr_value': {
                    'atk': 0,
                    'def': 0,
                    'sp_atk': 50,
                    'sp_def': 30,
                    'spd': 25,
                    'hp': 60,
                    'percent': False,
                    'total': 165,
                },
                'hash': '152efd24',
            }
        ],
        tags=['刻印', '能力'],
        description='能力刻印资源。',
    ),
    M.SkillMintmark: APIComment(
        name_en='skill_mintmark',
        name_cn='技能刻印',
        examples=[
            {
                'type': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/mintmark_type/1',
                },
                'rarity': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/mintmark_rarity/1',
                },
                'pet': [
                    {'id': 70, 'url': 'https://api.seerapi.com/v1/pet/70'},
                    {'id': 2394, 'url': 'https://api.seerapi.com/v1/pet/2394'},
                ],
                'id': 20006,
                'name': '雷祭刻印',
                'desc': '命中率+10%',
                'effect': {'effect': 104, 'arg': 10},
                'skill': [
                    {'id': 20085, 'url': 'https://api.seerapi.com/v1/skill/20085'}
                ],
                'hash': '8d04328d',
            }
        ],
        tags=['刻印', '技能'],
        description='技能刻印资源。',
    ),
    M.UniversalMintmark: APIComment(
        name_en='universal_mintmark',
        name_cn='全能刻印',
        examples=[
            {
                'type': {
                    'id': 3,
                    'url': 'https://api.seerapi.com/v1/mintmark_type/3',
                },
                'rarity': {
                    'id': 5,
                    'url': 'https://api.seerapi.com/v1/mintmark_rarity/5',
                },
                'pet': None,
                'id': 42595,
                'name': '和平星-双鱼座',
                'desc': '攻击5/54,防御3/34,特防3/34,速度4/43,体力9/95',
                'mintmark_class': {
                    'id': 91,
                    'url': 'https://api.seerapi.com/v1/mintmark_class/91',
                },
                'base_attr_value': {
                    'atk': 5,
                    'def': 3,
                    'sp_atk': 0,
                    'sp_def': 3,
                    'spd': 4,
                    'hp': 9,
                    'percent': False,
                    'total': 24,
                },
                'max_attr_value': {
                    'atk': 54,
                    'def': 34,
                    'sp_atk': 0,
                    'sp_def': 34,
                    'spd': 43,
                    'hp': 95,
                    'percent': False,
                    'total': 260,
                },
                'is_hidden': False,
                'connect': None,
                'extra_attr_value': None,
                'hash': '84g9d7ak',
            }
        ],
        tags=['刻印', '全能'],
        description='全能刻印资源。',
    ),
    M.Mintmark: APIComment(
        name_en='mintmark',
        name_cn='刻印',
        examples=[
            {
                'type': {
                    'id': 0,
                    'url': 'https://api.seerapi.com/v1/mintmark_type/0',
                },
                'rarity': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/mintmark_rarity/1',
                },
                'pet': None,
                'id': 10017,
                'name': '中型速度刻印',
                'desc': '速度+10',
                'effect': None,
                'mintmark_class': None,
                'base_attr_value': None,
                'max_attr_value': {
                    'atk': 0,
                    'def': 0,
                    'sp_atk': 0,
                    'sp_def': 0,
                    'spd': 10,
                    'hp': 0,
                    'percent': False,
                    'total': 10,
                },
                'skill': [],
                'is_hidden': False,
                'connect': None,
                'extra_attr_value': None,
                'hash': '7d5f8c9e',
            }
        ],
        tags=['刻印'],
        description='刻印资源。该模型同时集成了能力刻印、技能刻印和全能刻印三种类型的刻印数据，'
        '通过type字段区分，使用时请参考对应的细分模型。',
    ),
    M.MintmarkRarityCategory: APIComment(
        name_en='mintmark_rarity',
        name_cn='刻印稀有度分类',
        examples=[
            {
                'id': 5,
                'mintmark': [
                    {
                        'id': 41700,
                        'url': 'https://api.seerapi.com/v1/mintmark/41700',
                    },
                    {
                        'id': 41701,
                        'url': 'https://api.seerapi.com/v1/mintmark/41701',
                    },
                    {
                        'id': 41702,
                        'url': 'https://api.seerapi.com/v1/mintmark/41702',
                    },
                    {
                        'id': 41703,
                        'url': 'https://api.seerapi.com/v1/mintmark/41703',
                    },
                    {
                        'id': 41704,
                        'url': 'https://api.seerapi.com/v1/mintmark/41704',
                    },
                ],
                'hash': '8d04328d',
            }
        ],
        tags=['刻印', '分类'],
        description='刻印稀有度分类，分为1~5星。',
    ),
    M.MintmarkTypeCategory: APIComment(
        name_en='mintmark_type',
        name_cn='刻印类型分类',
        examples=[
            {
                'id': 3,
                'name': 'universal',
                'mintmark': [
                    {
                        'id': 40001,
                        'url': 'https://api.seerapi.com/v1/mintmark/40001',
                    },
                    {
                        'id': 40002,
                        'url': 'https://api.seerapi.com/v1/mintmark/40002',
                    },
                    {
                        'id': 40003,
                        'url': 'https://api.seerapi.com/v1/mintmark/40003',
                    },
                ],
                'hash': '8opg02d2',
            }
        ],
        tags=['刻印', '分类'],
        description='刻印类型分类，分类能力/技能/全能刻印。',
    ),
    M.MintmarkClassCategory: APIComment(
        name_en='mintmark_class',
        name_cn='刻印系列分类',
        examples=[
            {
                'id': 91,
                'name': '和平星系列',
                'mintmark': [
                    {
                        'id': 42595,
                        'url': 'https://api.seerapi.com/v1/mintmark/42595',
                    },
                    {
                        'id': 42596,
                        'url': 'https://api.seerapi.com/v1/mintmark/42596',
                    },
                    {
                        'id': 42597,
                        'url': 'https://api.seerapi.com/v1/mintmark/42597',
                    },
                    {
                        'id': 42598,
                        'url': 'https://api.seerapi.com/v1/mintmark/42598',
                    },
                    {
                        'id': 42599,
                        'url': 'https://api.seerapi.com/v1/mintmark/42599',
                    },
                    {
                        'id': 42600,
                        'url': 'https://api.seerapi.com/v1/mintmark/42600',
                    },
                ],
                'hash': '6d34ib2k',
            }
        ],
        tags=['刻印', '系列', '分类'],
        description='刻印系列分类，用于分类全能刻印系列，例如和平星系列、创世兵魂系列等。',
    ),
    # 性格
    M.Nature: APIComment(
        name_en='nature',
        name_cn='性格',
        examples=[
            {
                'id': 2,
                'name': '调皮',
                'des': '提升攻击 降低特防',
                'des2': '攻击+10% ,特防-10%',
                'attributes': {
                    'atk': 0,
                    'def': -10,
                    'sp_atk': 10,
                    'sp_def': 0,
                    'spd': 0,
                    'hp': 0,
                    'percent': True,
                    'total': 0,
                },
                'hash': 'c99d35ae',
            }
        ],
        tags=['性格'],
        description='精灵性格，包含性格对属性的影响。',
    ),
    # 精灵相关
    M.Pet: APIComment(
        name_en='pet',
        name_cn='精灵',
        examples=[
            {
                'id': 4186,
                'name': '镇世·乔特鲁德',
                'yielding_exp': 140,
                'catch_rate': 0,
                'evolving_lv': 0,
                'releaseable': False,
                'fusion_master': False,
                'fusion_sub': False,
                'has_resistance': True,
                'resource_id': 4186,
                'enemy_resource_id': None,
                'type': {
                    'id': 15,
                    'url': 'https://api.seerapi.com/v1/element_type_combination/15',
                },
                'gender': {'id': 1, 'url': 'https://api.seerapi.com/v1/pet_gender/1'},
                'base_stats': {
                    'atk': 70,
                    'def': 116,
                    'sp_atk': 138,
                    'sp_def': 116,
                    'spd': 135,
                    'hp': 175,
                    'percent': False,
                    'total': 750,
                },
                'pet_class': {
                    'id': 2846,
                    'url': 'https://api.seerapi.com/v1/pet_class/2846',
                },
                'evolution_chain_index': 0,
                'yielding_ev': {
                    'atk': 0,
                    'def': 0,
                    'sp_atk': 0,
                    'sp_def': 0,
                    'spd': 0,
                    'hp': 0,
                    'percent': False,
                    'total': 0,
                },
                'vipbuff': None,
                'mount_type': None,
                'diy_stats': None,
                'skill': [
                    {
                        'learning_level': 1,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 10004,
                            'url': 'https://api.seerapi.com/v1/skill/10004',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 5,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 20065,
                            'url': 'https://api.seerapi.com/v1/skill/20065',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 9,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 10614,
                            'url': 'https://api.seerapi.com/v1/skill/10614',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 13,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 20041,
                            'url': 'https://api.seerapi.com/v1/skill/20041',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 17,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 10302,
                            'url': 'https://api.seerapi.com/v1/skill/10302',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 21,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 19287,
                            'url': 'https://api.seerapi.com/v1/skill/19287',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 25,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 20660,
                            'url': 'https://api.seerapi.com/v1/skill/20660',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 29,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 10761,
                            'url': 'https://api.seerapi.com/v1/skill/10761',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 33,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 24738,
                            'url': 'https://api.seerapi.com/v1/skill/24738',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 37,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 10977,
                            'url': 'https://api.seerapi.com/v1/skill/10977',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 41,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 24739,
                            'url': 'https://api.seerapi.com/v1/skill/24739',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 45,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 19288,
                            'url': 'https://api.seerapi.com/v1/skill/19288',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 49,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 19289,
                            'url': 'https://api.seerapi.com/v1/skill/19289',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 53,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 24740,
                            'url': 'https://api.seerapi.com/v1/skill/24740',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 57,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 19290,
                            'url': 'https://api.seerapi.com/v1/skill/19290',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 61,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 19291,
                            'url': 'https://api.seerapi.com/v1/skill/19291',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 71,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 34897,
                            'url': 'https://api.seerapi.com/v1/skill/34897',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 72,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 27496,
                            'url': 'https://api.seerapi.com/v1/skill/27496',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 73,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 34898,
                            'url': 'https://api.seerapi.com/v1/skill/34898',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 74,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 27497,
                            'url': 'https://api.seerapi.com/v1/skill/27497',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 75,
                        'is_special': False,
                        'is_advanced': False,
                        'is_fifth': False,
                        'skill': {
                            'id': 34899,
                            'url': 'https://api.seerapi.com/v1/skill/34899',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': None,
                        'is_special': False,
                        'is_advanced': True,
                        'is_fifth': False,
                        'skill': {
                            'id': 29187,
                            'url': 'https://api.seerapi.com/v1/skill/29187',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': None,
                        'is_special': False,
                        'is_advanced': True,
                        'is_fifth': False,
                        'skill': {
                            'id': 29188,
                            'url': 'https://api.seerapi.com/v1/skill/29188',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': None,
                        'is_special': False,
                        'is_advanced': True,
                        'is_fifth': False,
                        'skill': {
                            'id': 38147,
                            'url': 'https://api.seerapi.com/v1/skill/38147',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': None,
                        'is_special': False,
                        'is_advanced': True,
                        'is_fifth': False,
                        'skill': {
                            'id': 38148,
                            'url': 'https://api.seerapi.com/v1/skill/38148',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 76,
                        'is_special': True,
                        'is_advanced': False,
                        'is_fifth': True,
                        'skill': {
                            'id': 34900,
                            'url': 'https://api.seerapi.com/v1/skill/34900',
                        },
                        'skill_activation_item': None,
                    },
                    {
                        'learning_level': 76,
                        'is_special': True,
                        'is_advanced': False,
                        'is_fifth': True,
                        'skill': {
                            'id': 37295,
                            'url': 'https://api.seerapi.com/v1/skill/37295',
                        },
                        'skill_activation_item': {
                            'id': 1725959,
                            'url': 'https://api.seerapi.com/v1/skill_activation_item/1725959',
                        },
                    },
                ],
                'soulmark': [
                    {'id': 1409, 'url': 'https://api.seerapi.com/v1/soulmark/1409'},
                    {'id': 2028, 'url': 'https://api.seerapi.com/v1/soulmark/2028'},
                ],
                'encyclopedia_entry': {
                    'id': 4186,
                    'url': 'https://api.seerapi.com/v1/pet_encyclopedia_entry/4186',
                },
                'archive_story_entry': {
                    'id': 371,
                    'url': 'https://api.seerapi.com/v1/pet_archive_story_entry/371',
                },
                'peak_pool': {'id': 0, 'url': 'https://api.seerapi.com/v1/peak_pool/0'},
                'peak_expert_pool': {
                    'id': 0,
                    'url': 'https://api.seerapi.com/v1/peak_expert_pool/0',
                },
                'peak_cost_pool': {
                    'id': 35,
                    'url': 'https://api.seerapi.com/v1/peak_cost_pool/35',
                },
                'advance': {
                    'id': 20,
                    'url': 'https://api.seerapi.com/v1/pet_advance/20',
                },
                'factor': [],
                'hash': '367a7cde',
            }
        ],
        tags=['精灵'],
        description='精灵资源，如果要通过该资源获取立绘/头像等，请使用 resource_id 字段作为资源ID。',
    ),
    M.PetClass: APIComment(
        name_en='pet_class',
        name_cn='精灵类别',
        examples=[
            {
                'id': 18,
                'is_variant_pet': False,
                'is_dark_pet': False,
                'is_shine_pet': False,
                'is_rare_pet': False,
                'is_breeding_pet': False,
                'is_fusion_pet': False,
                'evolution_chain': [
                    {'id': 48, 'url': 'https://api.seerapi.com/v1/pet/48'},
                    {'id': 49, 'url': 'https://api.seerapi.com/v1/pet/49'},
                    {'id': 50, 'url': 'https://api.seerapi.com/v1/pet/50'},
                    {'id': 1361, 'url': 'https://api.seerapi.com/v1/pet/1361'},
                ],
                'hash': '69bd7249',
            }
        ],
        tags=['精灵', '进化链', '分类'],
        description='精灵类别，这个资源用于分类同一"进化链"的精灵。'
        '（这里的进化链是指官方数据定义中一个已经停止维护的特殊字段，'
        '例如[索拉，赫拉斯，阿克希亚，阿克妮丝]属于同一个进化链，但女皇阿克希亚与冰之契约阿克希亚不在该进化链中）',
    ),
    M.PetGenderCategory: APIComment(
        name_en='pet_gender',
        name_cn='精灵性别分类',
        examples=[
            {
                'id': 1,
                'name': '雄性',
                'pet': [
                    {'id': 4, 'url': 'https://api.seerapi.com/v1/pet/4'},
                    {'id': 5, 'url': 'https://api.seerapi.com/v1/pet/5'},
                    {'id': 6, 'url': 'https://api.seerapi.com/v1/pet/6'},
                ],
                'description': '雄性',
                'hash': '69bd7249',
            }
        ],
        tags=['精灵', '性别', '分类'],
        description='精灵性别分类。',
    ),
    M.PetVipBuffCategory: APIComment(
        name_en='pet_vipbuff',
        name_cn='精灵VIP加成分类',
        examples=[
            {
                'pet': [
                    {'id': 164, 'url': 'https://api.seerapi.com/v1/pet/164'},
                    {'id': 165, 'url': 'https://api.seerapi.com/v1/pet/165'},
                    {'id': 166, 'url': 'https://api.seerapi.com/v1/pet/166'},
                    {'id': 284, 'url': 'https://api.seerapi.com/v1/pet/284'},
                ],
                'id': 1,
                'name': '闪光加成',
                'description': '闪光加成',
                'hash': '69bd7249',
            }
        ],
        tags=['精灵', '分类'],
        description='精灵VIP加成分类，用于分类闪光/暗黑加成。',
    ),
    M.PetMountTypeCategory: APIComment(
        name_en='pet_mount_type',
        name_cn='精灵坐骑类型分类',
        examples=[
            {
                'pet': [
                    {'id': 483, 'url': 'https://api.seerapi.com/v1/pet/483'},
                    {'id': 527, 'url': 'https://api.seerapi.com/v1/pet/527'},
                    {'id': 504, 'url': 'https://api.seerapi.com/v1/pet/504'},
                    {'id': 898, 'url': 'https://api.seerapi.com/v1/pet/898'},
                    {'id': 1055, 'url': 'https://api.seerapi.com/v1/pet/1055'},
                    {'id': 1115, 'url': 'https://api.seerapi.com/v1/pet/1115'},
                    {'id': 1156, 'url': 'https://api.seerapi.com/v1/pet/1156'},
                    {'id': 1482, 'url': 'https://api.seerapi.com/v1/pet/1482'},
                    {'id': 1635, 'url': 'https://api.seerapi.com/v1/pet/1635'},
                    {'id': 1763, 'url': 'https://api.seerapi.com/v1/pet/1763'},
                    {'id': 1833, 'url': 'https://api.seerapi.com/v1/pet/1833'},
                    {'id': 1956, 'url': 'https://api.seerapi.com/v1/pet/1956'},
                    {'id': 2128, 'url': 'https://api.seerapi.com/v1/pet/2128'},
                    {'id': 2284, 'url': 'https://api.seerapi.com/v1/pet/2284'},
                    {'id': 3853, 'url': 'https://api.seerapi.com/v1/pet/3853'},
                ],
                'id': 2,
                'name': '飞行',
                'description': '飞行坐骑精灵',
                'hash': 'cdfe6b83',
            }
        ],
        tags=['精灵', '坐骑类型', '分类'],
        description='精灵坐骑类型分类。',
    ),
    M.PetSkin: APIComment(
        name_en='pet_skin',
        name_cn='精灵皮肤',
        examples=[
            {
                'id': 774,
                'name': '世界之脉·圣灵谱尼',
                'resource_id': 1400774,
                'enemy_resource_id': None,
                'card_price': None,
                'diamond_price': None,
                'pet': {'id': 5000, 'url': 'https://api.seerapi.com/v1/pet/5000'},
                'category': {
                    'id': 19,
                    'url': 'https://api.seerapi.com/v1/pet_skin_category/19',
                },
                'series': {
                    'id': 13,
                    'url': 'https://api.seerapi.com/v1/pet_skin_series/13',
                },
                'skinhouse_price': None,
                'discounted_skinhouse_price': None,
                'ticket_num': None,
                'sub_type': None,
                'hash': '1dca20ae',
            }
        ],
        tags=['皮肤', '精灵'],
        description='精灵皮肤资源，如果要通过该资源获取立绘/头像等，'
        '请使用 resource_id 字段作为资源ID。',
    ),
    M.PetSkinCategory: APIComment(
        name_en='pet_skin_category',
        name_cn='精灵皮肤类型',
        examples=[
            {
                'id': 19,
                'skins': [
                    {'id': 774, 'url': 'https://api.seerapi.com/v1/pet_skin/774'},
                    {'id': 775, 'url': 'https://api.seerapi.com/v1/pet_skin/775'},
                ],
                'hash': '50d67dd4',
            }
        ],
        tags=['皮肤', '精灵', '分类'],
        description='精灵皮肤类型，由于皮肤类型的名称在游戏内是硬编码的，暂不支持获取。',
    ),
    M.PetSkinSeries: APIComment(
        name_en='pet_skin_series',
        name_cn='精灵皮肤系列',
        examples=[
            {
                'id': 1,
                'name': '巅峰时装',
                'skins': [
                    {'id': 3, 'url': 'https://api.seerapi.com/v1/pet_skin/3'},
                    {'id': 151, 'url': 'https://api.seerapi.com/v1/pet_skin/151'},
                    {'id': 159, 'url': 'https://api.seerapi.com/v1/pet_skin/159'},
                    {'id': 163, 'url': 'https://api.seerapi.com/v1/pet_skin/163'},
                    {'id': 172, 'url': 'https://api.seerapi.com/v1/pet_skin/172'},
                    {'id': 182, 'url': 'https://api.seerapi.com/v1/pet_skin/182'},
                    {'id': 193, 'url': 'https://api.seerapi.com/v1/pet_skin/193'},
                    {'id': 198, 'url': 'https://api.seerapi.com/v1/pet_skin/198'},
                    {'id': 201, 'url': 'https://api.seerapi.com/v1/pet_skin/201'},
                    {'id': 205, 'url': 'https://api.seerapi.com/v1/pet_skin/205'},
                    {'id': 206, 'url': 'https://api.seerapi.com/v1/pet_skin/206'},
                    {'id': 208, 'url': 'https://api.seerapi.com/v1/pet_skin/208'},
                    {'id': 210, 'url': 'https://api.seerapi.com/v1/pet_skin/210'},
                    {'id': 215, 'url': 'https://api.seerapi.com/v1/pet_skin/215'},
                    {'id': 218, 'url': 'https://api.seerapi.com/v1/pet_skin/218'},
                    {'id': 219, 'url': 'https://api.seerapi.com/v1/pet_skin/219'},
                    {'id': 221, 'url': 'https://api.seerapi.com/v1/pet_skin/221'},
                    {'id': 225, 'url': 'https://api.seerapi.com/v1/pet_skin/225'},
                    {'id': 231, 'url': 'https://api.seerapi.com/v1/pet_skin/231'},
                    {'id': 233, 'url': 'https://api.seerapi.com/v1/pet_skin/233'},
                    {'id': 235, 'url': 'https://api.seerapi.com/v1/pet_skin/235'},
                    {'id': 237, 'url': 'https://api.seerapi.com/v1/pet_skin/237'},
                    {'id': 248, 'url': 'https://api.seerapi.com/v1/pet_skin/248'},
                    {'id': 251, 'url': 'https://api.seerapi.com/v1/pet_skin/251'},
                    {'id': 254, 'url': 'https://api.seerapi.com/v1/pet_skin/254'},
                    {'id': 257, 'url': 'https://api.seerapi.com/v1/pet_skin/257'},
                    {'id': 269, 'url': 'https://api.seerapi.com/v1/pet_skin/269'},
                    {'id': 277, 'url': 'https://api.seerapi.com/v1/pet_skin/277'},
                    {'id': 278, 'url': 'https://api.seerapi.com/v1/pet_skin/278'},
                    {'id': 284, 'url': 'https://api.seerapi.com/v1/pet_skin/284'},
                    {'id': 287, 'url': 'https://api.seerapi.com/v1/pet_skin/287'},
                    {'id': 289, 'url': 'https://api.seerapi.com/v1/pet_skin/289'},
                    {'id': 292, 'url': 'https://api.seerapi.com/v1/pet_skin/292'},
                    {'id': 296, 'url': 'https://api.seerapi.com/v1/pet_skin/296'},
                    {'id': 298, 'url': 'https://api.seerapi.com/v1/pet_skin/298'},
                    {'id': 300, 'url': 'https://api.seerapi.com/v1/pet_skin/300'},
                    {'id': 312, 'url': 'https://api.seerapi.com/v1/pet_skin/312'},
                    {'id': 318, 'url': 'https://api.seerapi.com/v1/pet_skin/318'},
                    {'id': 325, 'url': 'https://api.seerapi.com/v1/pet_skin/325'},
                    {'id': 327, 'url': 'https://api.seerapi.com/v1/pet_skin/327'},
                    {'id': 329, 'url': 'https://api.seerapi.com/v1/pet_skin/329'},
                    {'id': 330, 'url': 'https://api.seerapi.com/v1/pet_skin/330'},
                    {'id': 340, 'url': 'https://api.seerapi.com/v1/pet_skin/340'},
                    {'id': 342, 'url': 'https://api.seerapi.com/v1/pet_skin/342'},
                    {'id': 346, 'url': 'https://api.seerapi.com/v1/pet_skin/346'},
                    {'id': 350, 'url': 'https://api.seerapi.com/v1/pet_skin/350'},
                    {'id': 352, 'url': 'https://api.seerapi.com/v1/pet_skin/352'},
                    {'id': 356, 'url': 'https://api.seerapi.com/v1/pet_skin/356'},
                    {'id': 360, 'url': 'https://api.seerapi.com/v1/pet_skin/360'},
                    {'id': 362, 'url': 'https://api.seerapi.com/v1/pet_skin/362'},
                    {'id': 366, 'url': 'https://api.seerapi.com/v1/pet_skin/366'},
                    {'id': 370, 'url': 'https://api.seerapi.com/v1/pet_skin/370'},
                    {'id': 373, 'url': 'https://api.seerapi.com/v1/pet_skin/373'},
                    {'id': 375, 'url': 'https://api.seerapi.com/v1/pet_skin/375'},
                    {'id': 377, 'url': 'https://api.seerapi.com/v1/pet_skin/377'},
                    {'id': 382, 'url': 'https://api.seerapi.com/v1/pet_skin/382'},
                    {'id': 385, 'url': 'https://api.seerapi.com/v1/pet_skin/385'},
                    {'id': 389, 'url': 'https://api.seerapi.com/v1/pet_skin/389'},
                    {'id': 391, 'url': 'https://api.seerapi.com/v1/pet_skin/391'},
                    {'id': 397, 'url': 'https://api.seerapi.com/v1/pet_skin/397'},
                    {'id': 400, 'url': 'https://api.seerapi.com/v1/pet_skin/400'},
                    {'id': 414, 'url': 'https://api.seerapi.com/v1/pet_skin/414'},
                    {'id': 419, 'url': 'https://api.seerapi.com/v1/pet_skin/419'},
                    {'id': 421, 'url': 'https://api.seerapi.com/v1/pet_skin/421'},
                    {'id': 430, 'url': 'https://api.seerapi.com/v1/pet_skin/430'},
                    {'id': 437, 'url': 'https://api.seerapi.com/v1/pet_skin/437'},
                    {'id': 445, 'url': 'https://api.seerapi.com/v1/pet_skin/445'},
                    {'id': 450, 'url': 'https://api.seerapi.com/v1/pet_skin/450'},
                    {'id': 454, 'url': 'https://api.seerapi.com/v1/pet_skin/454'},
                    {'id': 457, 'url': 'https://api.seerapi.com/v1/pet_skin/457'},
                    {'id': 460, 'url': 'https://api.seerapi.com/v1/pet_skin/460'},
                    {'id': 477, 'url': 'https://api.seerapi.com/v1/pet_skin/477'},
                    {'id': 482, 'url': 'https://api.seerapi.com/v1/pet_skin/482'},
                    {'id': 490, 'url': 'https://api.seerapi.com/v1/pet_skin/490'},
                    {'id': 496, 'url': 'https://api.seerapi.com/v1/pet_skin/496'},
                    {'id': 500, 'url': 'https://api.seerapi.com/v1/pet_skin/500'},
                    {'id': 505, 'url': 'https://api.seerapi.com/v1/pet_skin/505'},
                    {'id': 514, 'url': 'https://api.seerapi.com/v1/pet_skin/514'},
                    {'id': 522, 'url': 'https://api.seerapi.com/v1/pet_skin/522'},
                    {'id': 527, 'url': 'https://api.seerapi.com/v1/pet_skin/527'},
                    {'id': 532, 'url': 'https://api.seerapi.com/v1/pet_skin/532'},
                    {'id': 537, 'url': 'https://api.seerapi.com/v1/pet_skin/537'},
                    {'id': 543, 'url': 'https://api.seerapi.com/v1/pet_skin/543'},
                    {'id': 554, 'url': 'https://api.seerapi.com/v1/pet_skin/554'},
                    {'id': 559, 'url': 'https://api.seerapi.com/v1/pet_skin/559'},
                    {'id': 571, 'url': 'https://api.seerapi.com/v1/pet_skin/571'},
                    {'id': 572, 'url': 'https://api.seerapi.com/v1/pet_skin/572'},
                    {'id': 578, 'url': 'https://api.seerapi.com/v1/pet_skin/578'},
                    {'id': 583, 'url': 'https://api.seerapi.com/v1/pet_skin/583'},
                    {'id': 587, 'url': 'https://api.seerapi.com/v1/pet_skin/587'},
                    {'id': 606, 'url': 'https://api.seerapi.com/v1/pet_skin/606'},
                    {'id': 635, 'url': 'https://api.seerapi.com/v1/pet_skin/635'},
                    {'id': 661, 'url': 'https://api.seerapi.com/v1/pet_skin/661'},
                    {'id': 685, 'url': 'https://api.seerapi.com/v1/pet_skin/685'},
                    {'id': 711, 'url': 'https://api.seerapi.com/v1/pet_skin/711'},
                    {'id': 741, 'url': 'https://api.seerapi.com/v1/pet_skin/741'},
                    {'id': 763, 'url': 'https://api.seerapi.com/v1/pet_skin/763'},
                    {'id': 789, 'url': 'https://api.seerapi.com/v1/pet_skin/789'},
                    {'id': 824, 'url': 'https://api.seerapi.com/v1/pet_skin/824'},
                ],
                'sub_types': [
                    {
                        'id': 1001,
                        'url': 'https://api.seerapi.com/v1/pet_skin_series_sub_type/1001',
                    },
                    {
                        'id': 1002,
                        'url': 'https://api.seerapi.com/v1/pet_skin_series_sub_type/1002',
                    },
                    {
                        'id': 1003,
                        'url': 'https://api.seerapi.com/v1/pet_skin_series_sub_type/1003',
                    },
                    {
                        'id': 1004,
                        'url': 'https://api.seerapi.com/v1/pet_skin_series_sub_type/1004',
                    },
                    {
                        'id': 1005,
                        'url': 'https://api.seerapi.com/v1/pet_skin_series_sub_type/1005',
                    },
                    {
                        'id': 1006,
                        'url': 'https://api.seerapi.com/v1/pet_skin_series_sub_type/1006',
                    },
                    {
                        'id': 1007,
                        'url': 'https://api.seerapi.com/v1/pet_skin_series_sub_type/1007',
                    },
                    {
                        'id': 1008,
                        'url': 'https://api.seerapi.com/v1/pet_skin_series_sub_type/1008',
                    },
                    {
                        'id': 1009,
                        'url': 'https://api.seerapi.com/v1/pet_skin_series_sub_type/1009',
                    },
                    {
                        'id': 1010,
                        'url': 'https://api.seerapi.com/v1/pet_skin_series_sub_type/1010',
                    },
                    {
                        'id': 1011,
                        'url': 'https://api.seerapi.com/v1/pet_skin_series_sub_type/1011',
                    },
                ],
                'hash': 'c2b3a350',
            }
        ],
        tags=['皮肤', '精灵', '分类'],
        description='精灵皮肤系列，该资源对应Unity端皮肤图鉴中的系列信息。',
    ),
    M.PetSkinSeriesSubType: APIComment(
        name_en='pet_skin_series_sub_type',
        name_cn='精灵皮肤系列子类型',
        examples=[
            {
                'id': 1001,
                'name': '2016',
                'series': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/pet_skin_series/1',
                },
                'skins': [
                    {'id': 3, 'url': 'https://api.seerapi.com/v1/pet_skin/3'},
                    {'id': 151, 'url': 'https://api.seerapi.com/v1/pet_skin/151'},
                    {'id': 159, 'url': 'https://api.seerapi.com/v1/pet_skin/159'},
                    {'id': 163, 'url': 'https://api.seerapi.com/v1/pet_skin/163'},
                    {'id': 172, 'url': 'https://api.seerapi.com/v1/pet_skin/172'},
                ],
                'hash': 'ef9e1137',
            }
        ],
        tags=['皮肤', '精灵', '分类'],
        description='精灵皮肤系列子类型，该资源对应Unity端皮肤图鉴中的系列子类型信息（例如巅峰战姬-2016）。',
    ),
    M.Soulmark: APIComment(
        name_en='soulmark',
        name_cn='魂印',
        examples=[
            {
                'id': 2001,
                'desc': '自身登场之后首次受到攻击伤害时，记录此伤害；自身使用攻击技能后附加上述记录50%的百分比伤害，自身每携带一个攻击技能效果提升10%；自身使用属性技能后恢复上述记录50%的体力，自身每携带一个属性技能效果提升10%（boss无效）',
                'desc_formatting_adjustment': '<indent=0><sprite=0><indent=16>登场效果：\r\n<indent=16><sprite=3><indent=32>自身登场之后首次受到攻击伤害时，记录此伤害\r\n\r\n<indent=0><sprite=0><indent=16>技能额外效果：\r\n<indent=16><sprite=3><indent=32>自身使用攻击技能后<color=#64F9FA>附加</color>上述记录50%的<b>百分比伤害</b>，自身每携带一个攻击技能效果提升10%\r\n<indent=16><sprite=3><indent=32>自身使用属性技能后<color=#64F9FA>恢复</color>上述记录50%的<b>体力</b>，自身每携带一个属性技能效果提升10%',
                'pve_effective': False,
                'intensified': False,
                'is_adv': False,
                'pet': [{'id': 4810, 'url': 'https://api.seerapi.com/v1/pet/4810'}],
                'effect': {
                    'effect_args': [1, 0],
                    'effect': {
                        'id': 2426,
                        'url': 'https://api.seerapi.com/v1/eid_effect/2426',
                    },
                },
                'effect_alias': 'alias_2426_1_0',
                'tag': [
                    {'id': 6, 'url': 'https://api.seerapi.com/v1/soulmark_tag/6'},
                    {'id': 15, 'url': 'https://api.seerapi.com/v1/soulmark_tag/15'},
                ],
                'intensified_to': None,
                'from': None,
                'advance': None,
                'analyze_desc': '',
                'from_': None,
                'hash': '17abd989',
            }
        ],
        tags=['精灵', '魂印'],
        description='魂印资源，该资源还整理了魂印的强化关系。',
    ),
    M.SoulmarkTagCategory: APIComment(
        name_en='soulmark_tag',
        name_cn='魂印标签',
        examples=[
            {
                'id': 6,
                'name': '恢复',
                'soulmark': [
                    {'id': 6, 'url': 'https://api.seerapi.com/v1/soulmark/6'},
                    {'id': 7, 'url': 'https://api.seerapi.com/v1/soulmark/7'},
                ],
                'hash': '67yh89pk',
            },
        ],
        tags=['精灵', '魂印', '分类'],
        description='魂印标签，例如强攻，断回合等。',
    ),
    M.PetEncyclopediaEntry: APIComment(
        name_en='pet_encyclopedia_entry',
        name_cn='精灵图鉴条目',
        examples=[
            {
                'id': 70,
                'name': '雷伊',
                'has_sound': True,
                'height': 129,
                'weight': 35.8,
                'foundin': '赫尔卡星荒地',
                'food': '闪电能量',
                'introduction': '雷伊是赫尔卡星的神秘精灵，只有当雷雨天才会出现，全身被电流所包围，尽显王者风范。',
                'pet': {'id': 70, 'url': 'https://api.seerapi.com/v1/pet/70'},
                'hash': '6b2af886',
            }
        ],
        tags=['精灵', '图鉴'],
        description='精灵图鉴条目，该资源部分字段来源于旧版图鉴。',
    ),
    M.PetArchiveStoryEntry: APIComment(
        name_en='pet_archive_story_entry',
        name_cn='精灵故事条目',
        examples=[
            {
                'id': 650,
                'content': '我失去了我的厄孽提亚……',
                'pet': {'id': 4793, 'url': 'https://api.seerapi.com/v1/pet/4793'},
                'book': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/pet_archive_story_book/1',
                },
                'hash': '3249a54e',
            }
        ],
        tags=['精灵', '故事', '图鉴'],
        description='精灵故事条目（永夜纪年/莱达物语）。',
    ),
    M.PetArchiveStoryBook: APIComment(
        name_en='pet_archive_story_book',
        name_cn='精灵故事系列',
        examples=[
            {
                'id': 2,
                'name': '莱达物语',
                'entries': [
                    {
                        'id': 306,
                        'url': 'https://api.seerapi.com/v1/pet_archive_story_entry/306',
                    },
                    {
                        'id': 315,
                        'url': 'https://api.seerapi.com/v1/pet_archive_story_entry/315',
                    },
                    {
                        'id': 316,
                        'url': 'https://api.seerapi.com/v1/pet_archive_story_entry/316',
                    },
                ],
                'hash': '726fd01',
            }
        ],
        tags=['精灵', '故事', '图鉴', '分类'],
        description='精灵故事系列（永夜纪年/莱达物语）。',
    ),
    M.PeakPool: APIComment(
        name_en='peak_pool',
        name_cn='巅峰禁限池',
        examples=[
            {
                'id': 2,
                'count': 2,
                'start_time': '2025-12-12T10:00:00+08:00',
                'end_time': '2026-01-09T10:00:00+08:00',
                'pet': [
                    {'id': 4622, 'url': 'https://api.seerapi.com/v1/pet/4622'},
                    {'id': 4762, 'url': 'https://api.seerapi.com/v1/pet/4762'},
                    {'id': 4677, 'url': 'https://api.seerapi.com/v1/pet/4677'},
                    {'id': 5000, 'url': 'https://api.seerapi.com/v1/pet/5000'},
                    {'id': 3577, 'url': 'https://api.seerapi.com/v1/pet/3577'},
                    {'id': 4586, 'url': 'https://api.seerapi.com/v1/pet/4586'},
                    {'id': 4515, 'url': 'https://api.seerapi.com/v1/pet/4515'},
                    {'id': 4644, 'url': 'https://api.seerapi.com/v1/pet/4644'},
                    {'id': 4732, 'url': 'https://api.seerapi.com/v1/pet/4732'},
                    {'id': 4661, 'url': 'https://api.seerapi.com/v1/pet/4661'},
                    {'id': 4468, 'url': 'https://api.seerapi.com/v1/pet/4468'},
                    {'id': 4717, 'url': 'https://api.seerapi.com/v1/pet/4717'},
                ],
                'hash': '4ab021f8',
            }
        ],
        tags=['巅峰圣战', '禁限池'],
        description='巅峰禁限池资源，该资源用于提供当前版本巅峰禁限池，该值的id等同于限制数量',
    ),
    M.PeakExpertPool: APIComment(
        name_en='peak_expert_pool',
        name_cn='巅峰专家模式禁限池',
        examples=[
            {
                'id': 0,
                'count': 0,
                'start_time': '2025-12-12T10:00:00+08:00',
                'end_time': '2026-01-09T10:00:00+08:00',
                'pet': [
                    {'id': 5000, 'url': 'https://api.seerapi.com/v1/pet/5000'},
                    {'id': 4808, 'url': 'https://api.seerapi.com/v1/pet/4808'},
                    {'id': 4762, 'url': 'https://api.seerapi.com/v1/pet/4762'},
                    {'id': 4732, 'url': 'https://api.seerapi.com/v1/pet/4732'},
                    {'id': 4717, 'url': 'https://api.seerapi.com/v1/pet/4717'},
                    {'id': 4706, 'url': 'https://api.seerapi.com/v1/pet/4706'},
                    {'id': 4697, 'url': 'https://api.seerapi.com/v1/pet/4697'},
                    {'id': 4677, 'url': 'https://api.seerapi.com/v1/pet/4677'},
                    {'id': 4661, 'url': 'https://api.seerapi.com/v1/pet/4661'},
                    {'id': 4644, 'url': 'https://api.seerapi.com/v1/pet/4644'},
                    {'id': 4622, 'url': 'https://api.seerapi.com/v1/pet/4622'},
                    {'id': 4600, 'url': 'https://api.seerapi.com/v1/pet/4600'},
                    {'id': 4586, 'url': 'https://api.seerapi.com/v1/pet/4586'},
                    {'id': 4554, 'url': 'https://api.seerapi.com/v1/pet/4554'},
                    {'id': 4515, 'url': 'https://api.seerapi.com/v1/pet/4515'},
                    {'id': 4510, 'url': 'https://api.seerapi.com/v1/pet/4510'},
                    {'id': 4468, 'url': 'https://api.seerapi.com/v1/pet/4468'},
                    {'id': 4163, 'url': 'https://api.seerapi.com/v1/pet/4163'},
                    {'id': 4126, 'url': 'https://api.seerapi.com/v1/pet/4126'},
                    {'id': 3896, 'url': 'https://api.seerapi.com/v1/pet/3896'},
                    {'id': 3788, 'url': 'https://api.seerapi.com/v1/pet/3788'},
                    {'id': 3577, 'url': 'https://api.seerapi.com/v1/pet/3577'},
                    {'id': 3550, 'url': 'https://api.seerapi.com/v1/pet/3550'},
                    {'id': 3516, 'url': 'https://api.seerapi.com/v1/pet/3516'},
                    {'id': 3291, 'url': 'https://api.seerapi.com/v1/pet/3291'},
                    {'id': 3056, 'url': 'https://api.seerapi.com/v1/pet/3056'},
                ],
                'hash': '961ee40e',
            }
        ],
        tags=['巅峰圣战', '禁限池'],
        description='巅峰专家模式禁限池资源，该资源用于提供当前版本专家模式禁限池，该值的id等同于限制数量',
    ),
    M.PeakCostPool: APIComment(
        name_en='peak_cost_pool',
        name_cn='巅峰大师模式cost池',
        examples=[
            {
                'id': 35,
                'cost': 35,
                'name': '35点',
                'start_time': '2026-09-04T10:00:00+08:00',
                'end_time': '2026-11-27T10:00:00+08:00',
                'pet': [
                    {'id': 5000, 'url': 'https://api.seerapi.com/v1/pet/5000'},
                    {'id': 4800, 'url': 'https://api.seerapi.com/v1/pet/4800'},
                    {'id': 4186, 'url': 'https://api.seerapi.com/v1/pet/4186'},
                    {'id': 3550, 'url': 'https://api.seerapi.com/v1/pet/3550'},
                    {'id': 4677, 'url': 'https://api.seerapi.com/v1/pet/4677'},
                    {'id': 4554, 'url': 'https://api.seerapi.com/v1/pet/4554'},
                ],
                'hash': 'acd345e',
            },
        ],
        tags=['巅峰圣战', 'cost池'],
        description='该资源用于提供当前版本大师模式cost池，该值的id等同于竞技点点数',
    ),
    # 技能相关
    M.SkillEffectParam: APIComment(
        name_en='skill_effect_param',
        name_cn='技能效果参数',
        examples=[
            {
                'id': 1,
                'infos': [
                    '麻痹',
                    '中毒',
                    '烧伤',
                    '',
                    '寄生',
                    '冻伤',
                    '害怕',
                    '疲惫',
                    '睡眠',
                    '石化',
                    '混乱',
                    '衰弱',
                    '山神守护',
                    '致命',
                    '冰冻',
                    '诅咒',
                    '灼烧',
                    '失明',
                    '束缚',
                    '虚弱',
                    '血誓',
                ],
                'hash': '9ad7c3f4',
            }
        ],
        tags=['技能', '技能效果'],
        description='技能效果参数资源，该资源用于解析技能效果参数。',
    ),
    M.SkillEffectType: APIComment(
        name_en='skill_effect_type',
        name_cn='技能效果',
        examples=[
            {
                'id': 1000,
                'args_num': 3,
                'info': '命中则{0}%使对手{1}，未触发则附加{2}点固定伤害',
                'info_formatting_adjustment': '命中则{0}%使对手{1}\r\n--><condition>未触发</condition>则附加{2}点固定伤害',
                'pve_effective': False,
                'param': [
                    {
                        'position': 1,
                        'param': {
                            'id': 1,
                            'url': 'https://api.seerapi.com/v1/skill_effect_param/1',
                        },
                    }
                ],
                'skill': [],
                'tag': [],
                'analyze_info': '[sprite '
                'name=iconHit]命中则{0}%使对手[color=#57c975]{1}[/color]，[color=#52a5f2]未触发[/color]则附加{2}点[color=#52a5f2]固定伤害[/color]',
                'hash': 'e73d9b1e',
            }
        ],
        tags=['技能', '技能效果'],
        description='技能效果资源，描述技能的额外效果。',
    ),
    M.SkillCategory: APIComment(
        name_en='skill_category',
        name_cn='技能分类',
        examples=[
            {
                'id': 1,
                'name': '物理攻击',
                'skill': [
                    {'id': 10001, 'url': 'https://api.seerapi.com/v1/skill/10001'},
                    {'id': 10003, 'url': 'https://api.seerapi.com/v1/skill/10003'},
                    {'id': 10004, 'url': 'https://api.seerapi.com/v1/skill/10004'},
                ],
                'hash': '67in0p9v',
            },
        ],
        tags=['技能', '分类'],
        description='技能分类，用于分类物理/特殊/属性技能。',
    ),
    M.SkillHideEffect: APIComment(
        name_en='skill_hide_effect',
        name_cn='技能隐藏效果',
        examples=[
            {
                'id': 1,
                'name': 'crit_atk_first',
                'description': '先出手时必定暴击',
                'skill': [
                    {'id': 10367, 'url': 'https://api.seerapi.com/v1/skill/10367'},
                    {'id': 15478, 'url': 'https://api.seerapi.com/v1/skill/15478'},
                    {'id': 15913, 'url': 'https://api.seerapi.com/v1/skill/15913'},
                    {'id': 16040, 'url': 'https://api.seerapi.com/v1/skill/16040'},
                ],
                'hash': '32045f52',
            }
        ],
        tags=['技能', '技能效果'],
        description='技能隐藏效果，该资源描述了技能的特殊隐藏效果，'
        '例如精灵"速度史莱姆"的技能"迅捷撞击"，效果为"若先出手则必定打出致命一击（CritAtkFirst）"。',
    ),
    M.SkillEffectTypeTag: APIComment(
        name_en='skill_effect_type_tag',
        name_cn='技能效果类型标签',
        examples=[
            {
                'id': 5734,
                'name': '消除护罩',
                'effect': [
                    {
                        'id': 1828,
                        'url': 'https://api.seerapi.com/v1/skill_effect_type/1828',
                    },
                    {
                        'id': 1989,
                        'url': 'https://api.seerapi.com/v1/skill_effect_type/1989',
                    },
                    {
                        'id': 2311,
                        'url': 'https://api.seerapi.com/v1/skill_effect_type/2311',
                    },
                ],
                'hash': 'c8a9b0d3',
            }
        ],
        tags=['技能', '技能效果', '标签'],
        description='技能效果类型标签，用于标记技能效果的类型，<br>'
        '**注意**：该资源的ID字段是标签名称的CRC16 Hash值，因为游戏内数据中没有提供ID。',
    ),
    M.Skill: APIComment(
        name_en='skill',
        name_cn='技能',
        examples=[
            {
                'id': 38088,
                'name': '圣武·虚极拓世',
                'power': 160,
                'max_pp': 5,
                'accuracy': 95,
                'crit_rate': 6.25,
                'priority': 0,
                'must_hit': True,
                'atk_num': 1,
                'info': None,
                'category': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/skill_category/1',
                },
                'type': {
                    'id': 129,
                    'url': 'https://api.seerapi.com/v1/element_type_combination/129',
                },
                'learned_by_pet': [],
                'skill_effect': [
                    {
                        'info': '若先出手则必定打出致命一击',
                        'args': [],
                        'effect': {
                            'id': 1395,
                            'url': 'https://api.seerapi.com/v1/skill_effect_type/1395',
                        },
                    },
                    {
                        'info': '对手每处于1回合的威怯1回合内令对手技能无效',
                        'args': [],
                        'effect': {
                            'id': 2343,
                            'url': 'https://api.seerapi.com/v1/skill_effect_type/2343',
                        },
                    },
                    {
                        'info': '下1回合自身造成的攻击伤害翻倍',
                        'args': [1],
                        'effect': {
                            'id': 776,
                            'url': 'https://api.seerapi.com/v1/skill_effect_type/776',
                        },
                    },
                    {
                        'info': '附加对手最大体力1/3的百分比伤害，未击败对手则恢复自身等量体力值',
                        'args': [3],
                        'effect': {
                            'id': 1709,
                            'url': 'https://api.seerapi.com/v1/skill_effect_type/1709',
                        },
                    },
                    {
                        'info': '击败对手后自身免疫下2次受到的异常状态',
                        'args': [2],
                        'effect': {
                            'id': 2252,
                            'url': 'https://api.seerapi.com/v1/skill_effect_type/2252',
                        },
                    },
                ],
                'friend_skill_effect': [],
                'hide_effect': None,
                'advance': None,
                'hash': '5254529c',
            }
        ],
        tags=['技能'],
        description='技能资源。',
    ),
    # 道具相关
    M.Factor: APIComment(
        name_en='factor',
        name_cn='因子道具',
        examples=[
            {
                'id': 2400021,
                'name': '墨纪拉因子',
                'pet_limit': True,
                'pet_consume': 540,
                'skill_consume': 108,
                'soulmark_consume': 270,
                'item': {
                    'id': 2400021,
                    'url': 'https://api.seerapi.com/v1/item/2400021',
                },
                'design': {
                    'id': 5,
                    'url': 'https://api.seerapi.com/v1/factor_design/5',
                },
                'need_pet': None,
                'pet': {'id': 4246, 'url': 'https://api.seerapi.com/v1/pet/4246'},
                'skill': {'id': 35220, 'url': 'https://api.seerapi.com/v1/skill/35220'},
                'soulmark': {
                    'id': 1466,
                    'url': 'https://api.seerapi.com/v1/soulmark/1466',
                },
                'hash': '358d3b0',
            },
            {
                'id': 2400317,
                'name': '鲁迪诺斯因子',
                'pet_limit': False,
                'pet_consume': 200,
                'skill_consume': None,
                'soulmark_consume': None,
                'item': {
                    'id': 2400317,
                    'url': 'https://api.seerapi.com/v1/item/2400317',
                },
                'design': None,
                'need_pet': {'id': 55, 'url': 'https://api.seerapi.com/v1/pet/55'},
                'pet': {'id': 1143, 'url': 'https://api.seerapi.com/v1/pet/1143'},
                'skill': None,
                'soulmark': None,
                'hash': '929f85a0',
            },
        ],
        tags=['因子', '道具', '精灵'],
        description='因子道具资源，包含兑换精灵、第五技能和魂印所需的数量及关联资源。pet_limit 表示兑换的精灵是否具有唯一性；need_pet 表示兑换所需的前置精灵。不可兑换的技能、魂印及其消耗数量为 null，未关联因子关卡时 design 为 null。',
    ),
    M.FactorDesign: APIComment(
        name_en='factor_design',
        name_cn='因子关卡',
        examples=[
            {
                'id': 5,
                'achievement': {
                    'id': 3145004,
                    'url': 'https://api.seerapi.com/v1/achievement/3145004',
                },
                'difficulties': [
                    {
                        'level': 'easy',
                        'reward_count': 12,
                        'tasks': [
                            {
                                'desc': '【简单的敌人，伤害提升100%】',
                                'is_single_pet': False,
                                'boss_pet': {
                                    'id': 4189,
                                    'url': 'https://api.seerapi.com/v1/pet/4189',
                                },
                            },
                            {
                                'desc': '【简单的敌人，先制+1，伤害提升100%】',
                                'is_single_pet': False,
                                'boss_pet': {
                                    'id': 4078,
                                    'url': 'https://api.seerapi.com/v1/pet/4078',
                                },
                            },
                            {
                                'desc': '【有点难度的敌人，先制+2，伤害提升200%，每回合使对手随机2项属性-1且吸取对手一定体力】',
                                'is_single_pet': True,
                                'boss_pet': {
                                    'id': 4163,
                                    'url': 'https://api.seerapi.com/v1/pet/4163',
                                },
                            },
                            {
                                'desc': '【有点难度的敌人，先制+3，伤害提升200%，攻击有概率使对手害怕，每回合使对手随机3项属性-1且吸取对手一定体力】',
                                'is_single_pet': False,
                                'boss_pet': {
                                    'id': 4200,
                                    'url': 'https://api.seerapi.com/v1/pet/4200',
                                },
                            },
                            {
                                'desc': '【有点难度的敌人，无法探知能力】',
                                'is_single_pet': False,
                                'boss_pet': {
                                    'id': 4208,
                                    'url': 'https://api.seerapi.com/v1/pet/4208',
                                },
                            },
                        ],
                        'banned_pets': [],
                        'rules': [],
                    },
                    {
                        'level': 'normal',
                        'reward_count': 18,
                        'tasks': [
                            {
                                'desc': '【比较简单的敌人，先制+2，伤害提升200%，每回合附带一定固伤，受到伤害超出一定程度时恢复自身全部体力】',
                                'is_single_pet': False,
                                'boss_pet': {
                                    'id': 4189,
                                    'url': 'https://api.seerapi.com/v1/pet/4189',
                                },
                            },
                            {
                                'desc': '【比较简单的敌人，先制+2，伤害提升200%，每回合附带一定固伤，受到伤害超出一定程度时恢复自身全部体力，有概率使对手1个技能PP值归零】',
                                'is_single_pet': False,
                                'boss_pet': {
                                    'id': 4078,
                                    'url': 'https://api.seerapi.com/v1/pet/4078',
                                },
                            },
                            {
                                'desc': '【有点强的敌人，先制+3，伤害提升300%，可以消除对手能力提升状态，每回合使对手随机2项属性-1，免疫过低的伤害】',
                                'is_single_pet': True,
                                'boss_pet': {
                                    'id': 4163,
                                    'url': 'https://api.seerapi.com/v1/pet/4163',
                                },
                            },
                            {
                                'desc': '【较强的敌人，伤害提升300%，对手无法强化自己，无法探知其他能力】',
                                'is_single_pet': False,
                                'boss_pet': {
                                    'id': 4200,
                                    'url': 'https://api.seerapi.com/v1/pet/4200',
                                },
                            },
                            {
                                'desc': '【有点强的敌人，无法探知能力】',
                                'is_single_pet': False,
                                'boss_pet': {
                                    'id': 4208,
                                    'url': 'https://api.seerapi.com/v1/pet/4208',
                                },
                            },
                        ],
                        'banned_pets': [],
                        'rules': [
                            {
                                'tips': '每场battle都需要在6回合内击败BOSS，否则battle按失败结算',
                                'fail_tips': '战斗未在6回合内结束，结算为失败',
                                'args': [6],
                                'user_info': [],
                                'id': 2,
                            },
                            {
                                'tips': '本关卡在挑战中，不可重复上阵（出战背包派出过的）精灵',
                                'fail_tips': '',
                                'args': [],
                                'user_info': [
                                    200699,
                                    200700,
                                    200701,
                                    200702,
                                    200703,
                                    200704,
                                    200705,
                                    200706,
                                    200707,
                                    200708,
                                    200709,
                                    200710,
                                    200711,
                                    200712,
                                    200713,
                                    200714,
                                    200715,
                                    200716,
                                    200717,
                                    200718,
                                    200719,
                                    200728,
                                    200729,
                                    200730,
                                ],
                                'id': 1,
                            },
                        ],
                    },
                    {
                        'level': 'hard',
                        'reward_count': 36,
                        'tasks': [
                            {
                                'desc': '【有点强的敌人，先制+3，伤害提升300%，对手无法强化自己，可以消除对手能力提升状态，每回合有概率免疫所有伤害且附带一定固伤】',
                                'is_single_pet': False,
                                'boss_pet': {
                                    'id': 4189,
                                    'url': 'https://api.seerapi.com/v1/pet/4189',
                                },
                            },
                            {
                                'desc': '【较强的敌人，每回合有概率免疫所有伤害，无法探知其他能力】',
                                'is_single_pet': False,
                                'boss_pet': {
                                    'id': 4078,
                                    'url': 'https://api.seerapi.com/v1/pet/4078',
                                },
                            },
                            {
                                'desc': '【较强的敌人，无法探知能力】',
                                'is_single_pet': False,
                                'boss_pet': {
                                    'id': 4163,
                                    'url': 'https://api.seerapi.com/v1/pet/4163',
                                },
                            },
                            {
                                'desc': '【较强的敌人，无法探知能力】',
                                'is_single_pet': False,
                                'boss_pet': {
                                    'id': 4200,
                                    'url': 'https://api.seerapi.com/v1/pet/4200',
                                },
                            },
                            {
                                'desc': '【强的敌人，无法探知能力】',
                                'is_single_pet': False,
                                'boss_pet': {
                                    'id': 4208,
                                    'url': 'https://api.seerapi.com/v1/pet/4208',
                                },
                            },
                        ],
                        'banned_pets': [
                            {'id': 3022, 'url': 'https://api.seerapi.com/v1/pet/3022'},
                            {'id': 3460, 'url': 'https://api.seerapi.com/v1/pet/3460'},
                            {'id': 3437, 'url': 'https://api.seerapi.com/v1/pet/3437'},
                        ],
                        'rules': [
                            {
                                'tips': '本关卡在挑战中，不可重复上阵（出战背包派出过的）精灵',
                                'fail_tips': '',
                                'args': [],
                                'user_info': [
                                    200699,
                                    200700,
                                    200701,
                                    200702,
                                    200703,
                                    200704,
                                    200705,
                                    200706,
                                    200707,
                                    200708,
                                    200709,
                                    200710,
                                    200711,
                                    200712,
                                    200713,
                                    200714,
                                    200715,
                                    200716,
                                    200717,
                                    200718,
                                    200719,
                                    200728,
                                    200729,
                                    200730,
                                ],
                                'id': 1,
                            },
                            {
                                'tips': '本关卡不可使用精灵：王之哈莫、幻境界皇、艾欧丽娅',
                                'fail_tips': '',
                                'args': [3022, 3460, 3437],
                                'user_info': [],
                                'id': 3,
                            },
                            {
                                'tips': '出战精灵需等于100级',
                                'fail_tips': '',
                                'args': [100],
                                'user_info': [],
                                'id': 4,
                            },
                            {
                                'tips': '关卡挑战中的对战累计失败次数＞3次，则本轮关卡挑战自动放弃',
                                'fail_tips': '本关卡中对战累计失败次数已大于3次，挑战失败',
                                'args': [3],
                                'user_info': [200720],
                                'id': 5,
                            },
                        ],
                    },
                ],
                'reward': {
                    'id': 2400021,
                    'url': 'https://api.seerapi.com/v1/factor/2400021',
                },
                'mintmark_reward': {
                    'id': 42055,
                    'url': 'https://api.seerapi.com/v1/mintmark/42055',
                },
                'hash': '31ea0fd5',
            }
        ],
        tags=['因子', '关卡', '精灵'],
        description='因子关卡资源，包含通关奖励、可兑换刻印、关联成就和各难度的挑战信息。difficulties 按简单、普通、困难排列，每个难度内嵌有序的 BOSS 列表、禁用精灵和规则。规则 ID 仅在当前关卡内有效。',
    ),
    M.Item: APIComment(
        name_en='item',
        name_cn='道具',
        examples=[
            {
                'id': 100274,
                'name': '血色头盔',
                'desc': None,
                'max': 1,
                'category': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/item_category/1',
                },
                'hash': '22019666',
            }
        ],
        tags=['道具'],
        description='道具资源。',
    ),
    M.ItemCategory: APIComment(
        name_en='item_category',
        name_cn='道具分类',
        examples=[
            {
                'id': 10,
                'name': '元神珠',
                'max': 20,
                'item': [
                    {'id': 1000022, 'url': 'https://api.seerapi.com/v1/item/1000022'},
                    {'id': 1000021, 'url': 'https://api.seerapi.com/v1/item/1000021'},
                    {'id': 1000020, 'url': 'https://api.seerapi.com/v1/item/1000020'},
                    {'id': 1000019, 'url': 'https://api.seerapi.com/v1/item/1000019'},
                    {'id': 1000018, 'url': 'https://api.seerapi.com/v1/item/1000018'},
                    {'id': 1000017, 'url': 'https://api.seerapi.com/v1/item/1000017'},
                    {'id': 1000016, 'url': 'https://api.seerapi.com/v1/item/1000016'},
                    {'id': 1000015, 'url': 'https://api.seerapi.com/v1/item/1000015'},
                    {'id': 1000014, 'url': 'https://api.seerapi.com/v1/item/1000014'},
                    {'id': 1000013, 'url': 'https://api.seerapi.com/v1/item/1000013'},
                    {'id': 1000012, 'url': 'https://api.seerapi.com/v1/item/1000012'},
                    {'id': 1000011, 'url': 'https://api.seerapi.com/v1/item/1000011'},
                    {'id': 1000010, 'url': 'https://api.seerapi.com/v1/item/1000010'},
                    {'id': 1000009, 'url': 'https://api.seerapi.com/v1/item/1000009'},
                    {'id': 1000008, 'url': 'https://api.seerapi.com/v1/item/1000008'},
                    {'id': 1000007, 'url': 'https://api.seerapi.com/v1/item/1000007'},
                    {'id': 1000006, 'url': 'https://api.seerapi.com/v1/item/1000006'},
                    {'id': 1000005, 'url': 'https://api.seerapi.com/v1/item/1000005'},
                    {'id': 1000004, 'url': 'https://api.seerapi.com/v1/item/1000004'},
                    {'id': 1000003, 'url': 'https://api.seerapi.com/v1/item/1000003'},
                    {'id': 1000002, 'url': 'https://api.seerapi.com/v1/item/1000002'},
                    {'id': 1000001, 'url': 'https://api.seerapi.com/v1/item/1000001'},
                ],
                'hash': '8388bf5b',
            }
        ],
        tags=['道具', '分类'],
        description='道具分类资源。',
    ),
    M.EnergyBead: APIComment(
        name_en='energy_bead',
        name_cn='能量珠',
        examples=[
            {
                'id': 300030,
                'name': '防御能量珠',
                'desc': '增加精灵防御能力20点（赛尔间对战无效）',
                'idx': 1001,
                'use_times': 20,
                'item': {
                    'id': 300030,
                    'url': 'https://api.seerapi.com/v1/item/300030',
                },
                'effect': {
                    'effect_args': [1, 20],
                    'effect': {
                        'id': 26,
                        'url': 'https://api.seerapi.com/v1/eid_effect/26',
                    },
                },
                'ability_buff': {
                    'atk': 0,
                    'def': 20,
                    'sp_atk': 0,
                    'sp_def': 0,
                    'spd': 0,
                    'hp': 0,
                    'percent': False,
                    'total': 20,
                },
                'hash': 'f8d9c3eb',
            }
        ],
        tags=['能量珠', '道具'],
        description='能量珠资源。',
    ),
    M.Suit: APIComment(
        name_en='suit',
        name_cn='套装',
        examples=[
            {
                'id': 393,
                'name': '笑傲巅峰套装',
                'transform': False,
                'tran_speed': 0,
                'suit_desc': '赛尔们在冒险中获得的套装，能够改变外观或者增强力量',
                'equips': [
                    {
                        'id': 1300794,
                        'url': 'https://api.seerapi.com/v1/equip/1300794',
                    },
                    {
                        'id': 1300795,
                        'url': 'https://api.seerapi.com/v1/equip/1300795',
                    },
                    {
                        'id': 1300796,
                        'url': 'https://api.seerapi.com/v1/equip/1300796',
                    },
                    {
                        'id': 1300797,
                        'url': 'https://api.seerapi.com/v1/equip/1300797',
                    },
                ],
                'bonus': {
                    'newse_id': 7745,
                    'eid_effect': None,
                    'desc': '战斗力+2000',
                    'attribute': {
                        'atk': 0,
                        'def': 0,
                        'sp_atk': 0,
                        'sp_def': 0,
                        'spd': 0,
                        'hp': 0,
                        'percent': False,
                        'total': 0,
                    },
                    'other_attribute': {
                        'hit_rate': 0,
                        'dodge_rate': 0,
                        'crit_rate': 0,
                        'resistance': 0,
                        'remark': '',
                    },
                },
                'hash': 'c73f4be8',
            }
        ],
        tags=['装备', '套装'],
        description='赛尔套装资源。',
    ),
    M.Equip: APIComment(
        name_en='equip',
        name_cn='部件',
        examples=[
            {
                'id': 1300694,
                'name': '典狱长头盔',
                'speed': 0,
                'x_position': 76,
                'y_position': 90,
                'item': {
                    'id': 1300694,
                    'url': 'https://api.seerapi.com/v1/item/1300694',
                },
                'bonus': {
                    'newse_id': None,
                    'eid_effect': None,
                    'desc': '背包内精灵命中+4%',
                    'attribute': {
                        'atk': 0,
                        'def': 0,
                        'sp_atk': 0,
                        'sp_def': 0,
                        'spd': 0,
                        'hp': 0,
                        'percent': True,
                        'total': 0,
                    },
                    'other_attribute': {
                        'hit_rate': 4,
                        'dodge_rate': 0,
                        'crit_rate': 0,
                        'resistance': 0,
                        'remark': '',
                    },
                },
                'type': {'id': 0, 'url': 'https://api.seerapi.com/v1/equip_type/0'},
                'effective_occasion': {
                    'id': 0,
                    'url': 'https://api.seerapi.com/v1/equip_effective_occasion/0',
                },
                'suit': [{'id': 208, 'url': 'https://api.seerapi.com/v1/suit/208'}],
                'occasion': {
                    'id': 0,
                    'url': 'https://api.seerapi.com/v1/equip_effective_occasion/0',
                },
                'part_type': {
                    'id': 0,
                    'url': 'https://api.seerapi.com/v1/equip_type/0',
                },
                'pk_attribute': {'pk_hp': 60, 'pk_atk': 25, 'pk_fire_range': 0},
                'hash': 'd6e0c3f9',
            }
        ],
        tags=['装备', '部件'],
        description='赛尔装备部件资源。',
    ),
    M.EquipType: APIComment(
        name_en='equip_type',
        name_cn='部件类型',
        examples=[
            {
                'id': 4,
                'name': 'foot',
                'equip': [
                    {
                        'id': 100829,
                        'url': 'https://api.seerapi.com/v1/equip/100829',
                    },
                    {
                        'id': 100826,
                        'url': 'https://api.seerapi.com/v1/equip/100826',
                    },
                ],
                'hash': '557fce0f',
            }
        ],
        tags=['装备', '部件', '分类'],
        description='赛尔装备部件类型，分为头部，手部，腰部，脚部，背景，星际座驾。',
    ),
    M.EquipEffectiveOccasion: APIComment(
        name_en='equip_effective_occasion',
        name_cn='部件能力加成生效场合',
        examples=[
            {
                'id': 0,
                'description': '全部战斗有效',
                'equip': [
                    {
                        'id': 100526,
                        'url': 'https://api.seerapi.com/v1/equip/100526',
                    },
                    {
                        'id': 100525,
                        'url': 'https://api.seerapi.com/v1/equip/100525',
                    },
                ],
                'hash': '557fce0f',
            }
        ],
        tags=['装备', '部件', '分类'],
        description='赛尔能力加成装备生效场合，分为全部，仅赛尔间对战（PVP），仅对Boss有效（PVE）。',
    ),
    M.SkillStone: APIComment(
        name_en='skill_stone',
        name_cn='技能石',
        examples=[
            {
                'id': 102,
                'name': 'C级虫系技能石',
                'rank': 2,
                'power': 60,
                'max_pp': 25,
                'accuracy': 100,
                'category': {
                    'id': 225,
                    'url': 'https://api.seerapi.com/v1/skill_stone_category/225',
                },
                'item': {
                    'id': 1100102,
                    'url': 'https://api.seerapi.com/v1/item/1100102',
                },
                'effect': [
                    {
                        'inner_id': 1,
                        'prob': 0.15,
                        'effect': [
                            {
                                'info': '10%降低对手所有技能1点PP值，然后若对手所选择的技能PP值为0则当回合对手无法行动',
                                'args': [10, 1],
                                'effect': {
                                    'id': 39,
                                    'url': 'https://api.seerapi.com/v1/skill_effect_type/39',
                                },
                            }
                        ],
                    }
                ],
                'hash': 'f9ea0bc4',
            }
        ],
        tags=['技能石', '道具'],
        description='技能石资源。',
    ),
    M.SkillStoneCategory: APIComment(
        name_en='skill_stone_category',
        name_cn='技能石分类',
        examples=[
            {
                'id': 225,
                'name': '虫系技能石',
                'skill_stone': [
                    {
                        'id': 105,
                        'url': 'https://api.seerapi.com/v1/skill_stone/105',
                    },
                    {
                        'id': 104,
                        'url': 'https://api.seerapi.com/v1/skill_stone/104',
                    },
                    {
                        'id': 103,
                        'url': 'https://api.seerapi.com/v1/skill_stone/103',
                    },
                    {
                        'id': 102,
                        'url': 'https://api.seerapi.com/v1/skill_stone/102',
                    },
                    {
                        'id': 101,
                        'url': 'https://api.seerapi.com/v1/skill_stone/101',
                    },
                ],
                'type': {
                    'id': 12,
                    'url': 'https://api.seerapi.com/v1/element_type_combination/12',
                },
                'hash': 'e7b9c0d4',
            }
        ],
        tags=['技能石', '道具', '分类'],
        description='技能石分类，按属性分类。',
    ),
    M.Gem: APIComment(
        name_en='gem',
        name_cn='宝石',
        examples=[
            {
                'prev_level_gem': {
                    'id': 1800201,
                    'url': 'https://api.seerapi.com/v1/gem/1800201',
                },
                'next_level_gem': {
                    'id': 1800203,
                    'url': 'https://api.seerapi.com/v1/gem/1800203',
                },
                'category': {
                    'id': 101,
                    'url': 'https://api.seerapi.com/v1/gem_category/101',
                },
                'effect': [
                    {
                        'info': '使用技能10%不消耗PP值',
                        'args': [10],
                        'effect': {
                            'id': 1703,
                            'url': 'https://api.seerapi.com/v1/skill_effect_type/1703',
                        },
                    }
                ],
                'item': {
                    'id': 1800202,
                    'url': 'https://api.seerapi.com/v1/item/1800202',
                },
                'id': 1800202,
                'name': '活力维持宝石Ⅱ',
                'level': 2,
                'generation_id': 2,
                'inlay_rate': 100,
                'equivalent_level1_count': None,
                'fail_compensate_range': None,
                'upgrade_cost': 10000,
                'hash': 'fd6c4a6a',
            }
        ],
        tags=['刻印宝石', '刻印', '道具'],
        description='刻印宝石，返回的模型中同时包含一代和二代宝石的相关字段，可通过generation_id字段区分。',
    ),
    M.GemGen1: APIComment(
        name_en='gem_gen1',
        name_cn='一代刻印宝石',
        examples=[
            {
                'prev_level_gem': None,
                'next_level_gem': {
                    'id': 1800002,
                    'url': 'https://api.seerapi.com/v1/gem/1800002',
                },
                'category': {
                    'id': 1,
                    'url': 'https://api.seerapi.com/v1/gem_category/1',
                },
                'effect': [
                    {
                        'info': '命中后3%令对方冻伤',
                        'args': [3],
                        'effect': {
                            'id': 14,
                            'url': 'https://api.seerapi.com/v1/skill_effect_type/14',
                        },
                    }
                ],
                'item': {
                    'id': 1800001,
                    'url': 'https://api.seerapi.com/v1/item/1800001',
                },
                'id': 1800001,
                'name': '冻伤宝石Lv1',
                'level': 1,
                'inlay_rate': 0.85,
                'equivalent_level1_count': 1,
                'fail_compensate_range': [1, 1],
                'generation_id': 1,
                'hash': 'c9a7b3ed',
            }
        ],
        tags=['刻印宝石', '刻印', '道具'],
        description='一代刻印宝石资源。',
    ),
    M.GemGen2: APIComment(
        name_en='gem_gen2',
        name_cn='二代刻印宝石',
        examples=[
            {
                'prev_level_gem': {
                    'id': 1800201,
                    'url': 'https://api.seerapi.com/v1/gem/1800201',
                },
                'next_level_gem': {
                    'id': 1800203,
                    'url': 'https://api.seerapi.com/v1/gem/1800203',
                },
                'category': {
                    'id': 101,
                    'url': 'https://api.seerapi.com/v1/gem_category/101',
                },
                'effect': [
                    {
                        'info': '使用技能10%不消耗PP值',
                        'args': [10],
                        'effect': {
                            'id': 1703,
                            'url': 'https://api.seerapi.com/v1/skill_effect_type/1703',
                        },
                    }
                ],
                'item': {
                    'id': 1800202,
                    'url': 'https://api.seerapi.com/v1/item/1800202',
                },
                'id': 1800202,
                'name': '活力维持宝石Ⅱ',
                'level': 2,
                'generation_id': 2,
                'upgrade_cost': 10000,
                'hash': '51a1a1',
            }
        ],
        tags=['刻印宝石', '刻印', '道具'],
        description='二代刻印宝石资源。',
    ),
    M.GemCategory: APIComment(
        name_en='gem_category',
        name_cn='宝石类别',
        examples=[
            {
                'id': 1,
                'name': '冻伤宝石',
                'generation_id': 1,
                'gem': [
                    {
                        'id': 1800001,
                        'url': 'https://api.seerapi.com/v1/gem/1800001',
                    },
                    {
                        'id': 1800002,
                        'url': 'https://api.seerapi.com/v1/gem/1800002',
                    },
                    {
                        'id': 1800003,
                        'url': 'https://api.seerapi.com/v1/gem/1800003',
                    },
                    {
                        'id': 1800004,
                        'url': 'https://api.seerapi.com/v1/gem/1800004',
                    },
                    {
                        'id': 1800005,
                        'url': 'https://api.seerapi.com/v1/gem/1800005',
                    },
                ],
                'hash': 'e9c0d3f7',
            }
        ],
        tags=['刻印宝石', '刻印', '道具', '分类'],
        description='宝石类别，用于分类同一效果的不同等级宝石。',
    ),
    M.GemGenCategory: APIComment(
        name_en='gem_generation',
        name_cn='宝石世代类别',
        examples=[
            {
                'id': 2,
                'gem_category': [
                    {
                        'id': 1800201,
                        'url': 'https://api.seerapi.com/v1/gem/1800201',
                    },
                    {
                        'id': 1800202,
                        'url': 'https://api.seerapi.com/v1/gem/1800202',
                    },
                    {
                        'id': 1800203,
                        'url': 'https://api.seerapi.com/v1/gem/1800203',
                    },
                ],
                'hash': 'b194c178',
            }
        ],
        tags=['刻印宝石', '刻印', '道具', '分类'],
        description='宝石世代类别，用于分类不同世代的宝石。',
    ),
    M.SkillActivationItem: APIComment(
        name_en='skill_activation_item',
        name_cn='精灵技能激活道具',
        examples=[
            {
                'id': 1725369,
                'name': '龙吟咖啡',
                'item_number': 3,
                'item': {
                    'id': 1725369,
                    'url': 'https://api.seerapi.com/v1/item/1725369',
                },
                'skill': {
                    'id': 28355,
                    'url': 'https://api.seerapi.com/v1/skill/28355',
                },
                'pet': {'id': 4401, 'url': 'https://api.seerapi.com/v1/pet/4401'},
                'hash': 'b7c9c4ef',
            }
        ],
        tags=['技能激活道具', '道具', '技能', '精灵'],
        description='精灵技能激活道具，返回的模型中包含技能和精灵相关的引用，以及激活该技能所需的道具数量。',
    ),
    M.PetAdvance: APIComment(
        name_en='pet_advance',
        name_cn='精灵神谕觉醒信息',
        examples=[
            {
                'id': 1,
                'pet': {'id': 3729, 'url': 'https://api.seerapi.com/v1/pet/3729'},
                'skill': [
                    {'id': 28910, 'url': 'https://api.seerapi.com/v1/skill/28910'},
                    {'id': 37691, 'url': 'https://api.seerapi.com/v1/skill/37691'},
                    {'id': 37692, 'url': 'https://api.seerapi.com/v1/skill/37692'},
                    {'id': 37693, 'url': 'https://api.seerapi.com/v1/skill/37693'},
                ],
                'soulmark': {
                    'id': 1900,
                    'url': 'https://api.seerapi.com/v1/soulmark/1900',
                },
                'base_stats': {
                    'atk': 142,
                    'def': 112,
                    'sp_atk': 70,
                    'sp_def': 112,
                    'spd': 138,
                    'hp': 166,
                    'percent': False,
                    'total': 740,
                },
                'hash': '34b8c94b',
            }
        ],
        tags=['精灵', '神谕觉醒', '技能', '魂印'],
        description='精灵神谕觉醒信息，返回的模型中包含该神谕觉醒条目对应的精灵、技能、魂印和种族值信息。',
    ),
    M.GlossaryEntry: APIComment(
        name_en='glossary_entry',
        name_cn='术语条目',
        examples=[
            {
                'id': 458,
                'name': '时空交错',
                'desc': '对手受到1000点固定伤害且自身恢复等量体力，然后若对手因此受到的伤害高于400则自身受到1000点固定伤害且对手主动恢复等量体力，若低于200则令对手2回合内无法主动切换精灵，若均不满足则己方下回合受到的攻击伤害减少60%',
                'kind': 1,
                'link': None,
                'pet': [{'id': 4865, 'url': 'https://api.seerapi.com/v1/pet/4865'}],
                'hash': '86a07081',
            }
        ],
        tags=['术语', '术语条目'],
        description='术语条目，用于表示一个术语的详细信息。在Unity端的新版魂印/技能面板中显示。',
    ),
    M.ErrorCode: APIComment(
        name_en='error_code',
        name_cn='错误码',
        examples=[
            {
                'id': 1000,
                'name': 'Error_1000',
                'message': '错误信息',
            }
        ],
        tags=['错误码'],
        description='Socket通信中返回的错误码，用于表示一个错误码的详细信息。',
    ),
    M.AvatarHead: APIComment(
        name_en='avatar_head',
        name_cn='头像',
        examples=[
            {
                'id': 2,
                'name': '白色赛尔',
                'desc': 'SPT奖励商城兑换获得',
                'icon_id': 2,
                'hash': '5d75d6f8',
            }
        ],
        tags=['头像', '装饰品'],
        description='头像资源，用于表示玩家头像信息。',
    ),
    M.AvatarFrame: APIComment(
        name_en='avatar_frame',
        name_cn='头像框',
        examples=[
            {
                'id': 124,
                'name': '2025新春限定头像框',
                'desc': '参与“奥菲利娅的新春试炼”活动获得',
                'icon_id': 46,
                'hash': '9e0fa68d',
            }
        ],
        tags=['头像框', '装饰品'],
        description='头像框资源，用于表示玩家头像框信息。',
    ),
    M.NamecardBackground: APIComment(
        name_en='namecard_background',
        name_cn='名片背景',
        examples=[
            {
                'id': 27,
                'name': '时空怪盗',
                'desc': '参与“新春回馈”活动获得',
                'icon_id': 2,
                'hash': '898a793c',
            }
        ],
        tags=['名片背景', '装饰品'],
        description='名片背景资源，用于表示用于Unity端玩家信息页面的背景资源。',
    ),
    M.NicknameBackground: APIComment(
        name_en='nickname_background',
        name_cn='昵称背景',
        examples=[
            {
                'id': 196,
                'name': '2026年费专属昵称框',
                'desc': '成为2026年费VIP后即可获得',
                'icon_id': 5,
                'hash': 'c5e5d119',
            }
        ],
        tags=['昵称背景', '装饰品'],
        description='昵称背景资源，用于表示玩家昵称背景信息。',
    ),
    M.HomepageBackground: APIComment(
        name_en='homepage_background',
        name_cn='主页背景',
        examples=[
            {
                'id': 43,
                'name': '悦动星辰_diduozhuchangjing',
                'desc': '参与“2023年国庆蒂朵回归”活动获得',
                'icon_id': 1,
                'hash': '30844c95',
            }
        ],
        tags=['主页背景', '装饰品'],
        description='主页背景资源，用于表示用于Unity端主页的背景资源。',
    ),
    M.Emoji: APIComment(
        name_en='emoji',
        name_cn='表情',
        examples=[
            {
                'id': 159,
                'name': '为什么',
                'desc': '参与浪浪山小妖怪联动活动“穿越浪浪山”获得',
                'icon_id': 159,
                'hash': '8d3fc830',
            }
        ],
        tags=['表情', '装饰品'],
        description='表情资源，用于表示表情资源。',
    ),
    M.PeakPoolVote: APIComment(
        name_en='peak_pool_vote',
        name_cn='巅峰圣战禁限池票选',
        examples=[
            {
                'id': 2,
                'start_time': '2026-04-03T12:00:00+08:00',
                'end_time': '2026-04-09T00:00:00+08:00',
                'count': 2,
                'subkey': 20260403,
                'pet': [
                    {'id': 5000, 'url': 'https://api.seerapi.com/v1/pet/5000'},
                    {'id': 3577, 'url': 'https://api.seerapi.com/v1/pet/3577'},
                    {'id': 4677, 'url': 'https://api.seerapi.com/v1/pet/4677'},
                    {'id': 4125, 'url': 'https://api.seerapi.com/v1/pet/4125'},
                    {'id': 3291, 'url': 'https://api.seerapi.com/v1/pet/3291'},
                    {'id': 4762, 'url': 'https://api.seerapi.com/v1/pet/4762'},
                    {'id': 4554, 'url': 'https://api.seerapi.com/v1/pet/4554'},
                    {'id': 4766, 'url': 'https://api.seerapi.com/v1/pet/4766'},
                    {'id': 4586, 'url': 'https://api.seerapi.com/v1/pet/4586'},
                    {'id': 4510, 'url': 'https://api.seerapi.com/v1/pet/4510'},
                    {'id': 3788, 'url': 'https://api.seerapi.com/v1/pet/3788'},
                    {'id': 4808, 'url': 'https://api.seerapi.com/v1/pet/4808'},
                    {'id': 4126, 'url': 'https://api.seerapi.com/v1/pet/4126'},
                    {'id': 3613, 'url': 'https://api.seerapi.com/v1/pet/3613'},
                    {'id': 3886, 'url': 'https://api.seerapi.com/v1/pet/3886'},
                    {'id': 3056, 'url': 'https://api.seerapi.com/v1/pet/3056'},
                    {'id': 4622, 'url': 'https://api.seerapi.com/v1/pet/4622'},
                    {'id': 4644, 'url': 'https://api.seerapi.com/v1/pet/4644'},
                    {'id': 4605, 'url': 'https://api.seerapi.com/v1/pet/4605'},
                    {'id': 3586, 'url': 'https://api.seerapi.com/v1/pet/3586'},
                    {'id': 3741, 'url': 'https://api.seerapi.com/v1/pet/3741'},
                    {'id': 3516, 'url': 'https://api.seerapi.com/v1/pet/3516'},
                    {'id': 4732, 'url': 'https://api.seerapi.com/v1/pet/4732'},
                    {'id': 4661, 'url': 'https://api.seerapi.com/v1/pet/4661'},
                    {'id': 3739, 'url': 'https://api.seerapi.com/v1/pet/3739'},
                    {'id': 4717, 'url': 'https://api.seerapi.com/v1/pet/4717'},
                    {'id': 4468, 'url': 'https://api.seerapi.com/v1/pet/4468'},
                ],
                'hash': '2042bac7',
            }
        ],
        tags=['巅峰圣战', '禁限池'],
        description='巅峰圣战禁限池票选资源，用于表示一轮巅峰圣战禁限池票选信息。',
    ),
    M.PeakSeason: APIComment(
        name_en='peak_season',
        name_cn='巅峰圣战赛季',
        examples=[
            {
                'id': 1,
                'start_time': '2026-04-17T10:00:00+08:00',
                'end_time': '2026-07-17T10:00:00+08:00',
                'hash': '6ca2aef1',
            }
        ],
        tags=['巅峰圣战'],
        description='巅峰圣战赛季资源，用于表示当前的巅峰赛季，该端口仅有一个资源且id固定为1。',
    ),
    M.ResistanceCategory: APIComment(
        name_en='resistance_category',
        name_cn='抗性类型',
        examples=[
            {
                'id': 1,
                'name': '弱化类',
                'effect': [
                    {'id': 1, 'url': 'https://api.seerapi.com/v1/battle_effect/1'},
                    {'id': 2, 'url': 'https://api.seerapi.com/v1/battle_effect/2'},
                    {'id': 4, 'url': 'https://api.seerapi.com/v1/battle_effect/4'},
                    {'id': 5, 'url': 'https://api.seerapi.com/v1/battle_effect/5'},
                    {'id': 10, 'url': 'https://api.seerapi.com/v1/battle_effect/10'},
                    {'id': 11, 'url': 'https://api.seerapi.com/v1/battle_effect/11'},
                    {'id': 13, 'url': 'https://api.seerapi.com/v1/battle_effect/13'},
                    {'id': 16, 'url': 'https://api.seerapi.com/v1/battle_effect/16'},
                    {'id': 20, 'url': 'https://api.seerapi.com/v1/battle_effect/20'},
                    {'id': 28, 'url': 'https://api.seerapi.com/v1/battle_effect/28'},
                    {'id': 29, 'url': 'https://api.seerapi.com/v1/battle_effect/29'},
                    {'id': 30, 'url': 'https://api.seerapi.com/v1/battle_effect/30'},
                    {'id': 31, 'url': 'https://api.seerapi.com/v1/battle_effect/31'},
                    {'id': 32, 'url': 'https://api.seerapi.com/v1/battle_effect/32'},
                    {'id': 36, 'url': 'https://api.seerapi.com/v1/battle_effect/36'},
                ],
                'hash': 'e70cd10d',
            }
        ],
        tags=['抗性', '异常状态', '战斗状态', '分类'],
        description='用于分类异常状态所属的抗性类型。',
    ),
    M.Activity: APIComment(
        name_en='activity',
        name_cn='活动',
        examples=[
            {
                'id': 140,
                'name': '临渊羡画',
                'start_time': '2025-08-08T10:00:00',
                'end_time': '2025-09-05T10:00:00',
                'is_show': True,
                'sort_order': 3,
                'type': {'id': 6, 'url': 'https://api.seerapi.com/v1/activity_type/6'},
                'hash': '7cf87114',
            }
        ],
        tags=['活动'],
        description='活动资源，用于表示活动中心里的一个活动条目。该端点包含已经下架的活动信息。',
    ),
    M.ActivityType: APIComment(
        name_en='activity_type',
        name_cn='活动类型',
        examples=[
            {
                'id': 9,
                'activity': [
                    {'id': 265, 'url': 'https://api.seerapi.com/v1/activity/265'},
                    {'id': 298, 'url': 'https://api.seerapi.com/v1/activity/298'},
                    {'id': 319, 'url': 'https://api.seerapi.com/v1/activity/319'},
                    {'id': 348, 'url': 'https://api.seerapi.com/v1/activity/348'},
                    {'id': 349, 'url': 'https://api.seerapi.com/v1/activity/349'},
                    {'id': 369, 'url': 'https://api.seerapi.com/v1/activity/369'},
                    {'id': 371, 'url': 'https://api.seerapi.com/v1/activity/371'},
                    {'id': 386, 'url': 'https://api.seerapi.com/v1/activity/386'},
                    {'id': 388, 'url': 'https://api.seerapi.com/v1/activity/388'},
                    {'id': 409, 'url': 'https://api.seerapi.com/v1/activity/409'},
                    {'id': 411, 'url': 'https://api.seerapi.com/v1/activity/411'},
                ],
                'hash': 'c25b68ff',
            }
        ],
        tags=['活动', '分类'],
        description='活动类型资源，用于表示活动中心侧边栏的活动类型。',
    ),
}


def get_api_comment(model_class: type[BaseResModel]) -> APIComment:
    """
    根据模型类获取对应的 API 注释

    Args:
        model_class: 模型类

    Returns:
        APIComment 对象，如果未找到则返回 None
    """
    if model_class not in API_COMMENTS:
        raise ValueError(f'模型 {model_class} 未配置 API 注释')

    return API_COMMENTS[model_class]


__all__ = ['get_api_comment']
