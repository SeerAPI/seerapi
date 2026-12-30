from sqlmodel import Field

from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup


class SomuaAttributeTierBase(BaseResModel):
    id: int = Field(
        primary_key=True,
        description='属性档位等级（1~21），苏摩性格的五维档位通过该编号查表换算具体战斗数值',
    )
    attack_value: int = Field(description='该档位对应的攻击力数值（ATK）')
    health_value: int = Field(description='该档位对应的最大生命值（HLP）')
    speed_value: int = Field(description='该档位对应的移动速度数值（SPD）')
    attack_ratio: int = Field(
        description='该档位对应的攻击频率倍率百分比数值（ATR），如 100 表示 100%（1.0 倍）'
    )
    defense_ratio: int = Field(
        description='该档位对应的防御减伤百分比数值（DEF），如 42 表示 42%'
    )
    body_ratio: int = Field(
        description='该档位对应的体型缩放倍率（千分比，如 1000 表示 1.0 倍）'
    )
    knock_ratio: int = Field(
        description='该档位对应的击退/抗击退倍率百分比数值（KBF），如 135 表示 135%'
    )
    critical_chance: int = Field(description='该档位对应的暴击率数值（CRT）')
    critical_damage_ratio: int = Field(
        description='该档位对应的暴击伤害倍率百分比数值（CTD），如 460 表示 460%'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'somua_attribute_tier'


class SomuaAttributeTier(
    SomuaAttributeTierBase,
    BaseAPIResource,
    summary='苏摩属性档位',
    group=ResourceGroup.SOMUA,
):
    """苏摩乱斗竞技场 1~21 级属性档位数值对照表。

    `id` 即属性档位等级（1~21）。苏摩性格（`SomuaNature`）给出攻击、防御、生命、暴击、速度五项档位，
    客户端按各维档位分别查本表换算为实际战斗数值。
    """


class SomuaAttributeTierORM(SomuaAttributeTierBase, table=True):
    pass
