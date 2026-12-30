from sqlmodel import Field

from seerapi_models.build_model import BaseResModel
from seerapi_models.core.api import BaseAPIResource, ResourceGroup

from .common import SomuaAttributeLevels, SomuaBattleStats, SomuaMainAttribute


class SomuaNatureBase(BaseResModel):
    id: int = Field(
        primary_key=True,
        description='苏摩性格 ID（20001 起，对应源配置 SomuaEntryConfig 中 type=4 的记录）',
    )
    name: str = Field(description='苏摩性格名称')
    desc: str = Field(description='苏摩性格描述，概括性格倾向与五维属性档位')
    primary_boost: SomuaMainAttribute = Field(
        description='该性格主提升的属性维度（对应源筛选配置 category=1 的 ++ 分组）'
    )
    secondary_boost: SomuaMainAttribute = Field(
        description='该性格副提升的属性维度（对应源筛选配置 category=2 的 + 分组）'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'somua_nature'


class SomuaNature(
    SomuaNatureBase,
    BaseAPIResource,
    summary='苏摩性格',
    group=ResourceGroup.SOMUA,
):
    """苏摩性格资源，定义五维属性档位及查表换算得到的八项乱斗战斗面板数值。

    已过滤源配置中仅供占位的默认条目（`id=20000`）。`battle_stats` 由 SeerAPI 根据 `attribute_levels` 查询 `SomuaAttributeTier` 计算得出。
    """

    attribute_levels: SomuaAttributeLevels = Field(
        description='该性格对应的五维属性档位（1~21 级）'
    )
    battle_stats: SomuaBattleStats = Field(
        description='由五维属性档位查表换算得到的八项乱斗战斗面板数值'
    )


class SomuaNatureORM(SomuaNatureBase, table=True):
    attack_level: int = Field(description='攻击力档位（1~21）')
    defense_level: int = Field(description='防御力档位（1~21）')
    health_level: int = Field(description='生命力档位（1~21）')
    critical_level: int = Field(description='暴击力档位（1~21）')
    speed_level: int = Field(description='速度力档位（1~21）')

    attack: int = Field(description='攻击力数值（ATK）')
    health: int = Field(description='最大生命值（HLP）')
    defense_ratio: int = Field(description='防御减伤百分比数值（DEF）')
    critical_chance: int = Field(description='暴击率数值（CRT）')
    speed: int = Field(description='移动速度数值（SPD）')
    knock_ratio: int = Field(description='击退/抗击退倍率百分比数值（KBF）')
    critical_damage_ratio: int = Field(description='暴击伤害倍率百分比数值（CTD）')
    attack_ratio: int = Field(description='攻击频率倍率百分比数值（ATR）')
