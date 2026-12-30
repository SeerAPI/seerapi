from enum import StrEnum

from sqlmodel import Field, SQLModel


class SomuaMainAttribute(StrEnum):
    """苏摩五维主属性枚举。"""

    atk = 'atk'
    def_ = 'def'
    hp = 'hp'
    crt = 'crt'
    spd = 'spd'


class SomuaPartSlot(StrEnum):
    """苏摩成年体可装配或遗传的外观部位枚举。"""

    body = 'body'
    expression = 'expression'
    hand = 'hand'
    ear = 'ear'
    tail = 'tail'
    head = 'head'
    topwear = 'topwear'
    back = 'back'
    surrounding = 'surrounding'


class SomuaAttributeLevels(SQLModel):
    """苏摩性格决定的五维属性档位（每项取值范围 1~21）。"""

    attack: int = Field(description='攻击力档位（1~21），对应属性档位表的攻击力数值')
    defense: int = Field(description='防御力档位（1~21），对应属性档位表的防御减伤比例')
    health: int = Field(
        description='生命力档位（1~21），对应属性档位表的最大生命值与击退倍率'
    )
    critical: int = Field(
        description='暴击力档位（1~21），对应属性档位表的暴击率与暴击伤害倍率'
    )
    speed: int = Field(
        description='速度力档位（1~21），对应属性档位表的移动速度与攻速倍率'
    )


class SomuaBattleStats(SQLModel):
    """由五维属性档位查表换算得到的八项乱斗战斗面板数值。"""

    attack: int = Field(description='攻击力数值，对应魂印公式中的 ATK')
    health: int = Field(description='最大生命值，对应魂印公式中的 HLP')
    defense_ratio: int = Field(
        description='防御减伤百分比数值，对应魂印公式中的 DEF（如 42 表示 42%，公式求值时除以 100）'
    )
    critical_chance: int = Field(
        description='暴击率数值，对应魂印公式中的 CRT（公式求值时直接使用原始数值）'
    )
    speed: int = Field(description='移动速度数值，对应魂印公式中的 SPD')
    knock_ratio: int = Field(
        description='击退/抗击退倍率百分比数值，对应魂印公式中的 KBF（如 135 表示 135%，公式求值时除以 100）'
    )
    critical_damage_ratio: int = Field(
        description='暴击伤害倍率百分比数值，对应魂印公式中的 CTD（如 460 表示 460%，公式求值时除以 100）'
    )
    attack_ratio: int = Field(
        description='攻击频率倍率百分比数值，对应魂印公式中的 ATR（如 100 表示 100% 即 1.0 倍，公式求值时除以 100）'
    )
