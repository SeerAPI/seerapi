from enum import StrEnum
from typing import TYPE_CHECKING, ClassVar, Optional

from sqlalchemy import UniqueConstraint
from sqlmodel import JSON, Field, Relationship, SQLModel

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup

if TYPE_CHECKING:
    from .achievement import Achievement, AchievementORM
    from .items import Factor, FactorORM
    from .mintmark import Mintmark, MintmarkORM
    from .pet import Pet, PetORM


class FactorDesignLevel(StrEnum):
    easy = 'easy'
    normal = 'normal'
    hard = 'hard'


class BaseFactorDesignRule(SQLModel):
    tips: str = Field(description='规则提示')
    fail_tips: str = Field(description='规则验证失败时的提示')
    args: list[int] = Field(description='规则参数列表', sa_type=JSON)
    user_infos: list[int] = Field(
        description='服务端玩家状态位查询 ID 列表（对应源配置 user_info）',
        sa_type=JSON,
    )


class FactorDesignRule(BaseFactorDesignRule):
    """因子关卡挑战中的单条限制或判定规则。"""

    id: int = Field(description='关卡内的规则ID（仅在当前因子关卡内唯一）')


class BaseFactorDesignTask(SQLModel):
    __tablename__: ClassVar[str] = 'factor_design_task'  # pyright: ignore

    id: int | None = Field(default=None, primary_key=True, exclude=True)

    desc: str = Field(description='BOSS描述')
    is_single_pet: bool = Field(description='该BOSS是否为单精灵对战')


class FactorDesignTask(BaseFactorDesignTask):
    """因子关卡某一难度下的单个 BOSS 挑战节点。"""

    boss_pet: ResourceRef['Pet'] = Field(description='BOSS精灵')


class BaseFactorDesignDifficulty(SQLModel):
    __tablename__: ClassVar[str] = 'factor_design_difficulty'  # pyright: ignore

    id: int | None = Field(default=None, primary_key=True, exclude=True)

    level: FactorDesignLevel = Field(description='难度标识')
    reward_count: int = Field(description='通关全部关卡后奖励的道具数量')


class FactorDesignDifficulty(BaseFactorDesignDifficulty):
    """因子关卡的单个难度配置，包含通关奖励数量、有序 BOSS 列表、禁用精灵与挑战规则。"""

    tasks: list[FactorDesignTask] = Field(description='BOSS列表')
    banned_pets: list[ResourceRef['Pet']] = Field(description='该难度禁用的精灵')
    rules: list[FactorDesignRule] = Field(description='当前难度使用的规则')


class BaseFactorDesign(BaseResModel):
    @classmethod
    def resource_name(cls) -> str:
        return 'factor_design'


class FactorDesign(
    BaseFactorDesign,
    BaseAPIResource,
    summary='因子关卡',
    group=ResourceGroup.ITEM,
):
    """因子关卡资源，包含通关奖励、可兑换刻印、关联成就及各难度的挑战信息。

    `difficulties` 按简单、普通、困难排列，每个难度内嵌有序的 BOSS 列表、禁用精灵与挑战规则；规则 `id` 仅在当前关卡内有效。
    """

    achievement: ResourceRef['Achievement'] | None = Field(
        default=None, description='可通过该因子关卡获得的成就，无关联成就时为 null'
    )
    difficulties: list[FactorDesignDifficulty] = Field(description='难度列表')
    reward: ResourceRef['Factor'] = Field(description='通关关卡后获得的奖励')
    mintmark_reward: ResourceRef['Mintmark'] | None = Field(
        default=None,
        description='可在该关卡页面兑换的刻印，当该关卡不支持兑换刻印时为 null',
    )


class FactorDesignORM(BaseFactorDesign, table=True):
    achievement_id: int | None = Field(default=None, foreign_key='achievement.id')
    achievement: Optional['AchievementORM'] = Relationship()
    reward_id: int = Field(foreign_key='factor.id', unique=True)
    reward: 'FactorORM' = Relationship(back_populates='design')
    mintmark_reward_id: int | None = Field(default=None, foreign_key='mintmark.id')
    mintmark_reward: Optional['MintmarkORM'] = Relationship()
    difficulties: list['FactorDesignDifficultyORM'] = Relationship(
        back_populates='design',
        sa_relationship_kwargs={'order_by': 'FactorDesignDifficultyORM.position'},
    )
    rule_definitions: list['FactorDesignRuleORM'] = Relationship(
        back_populates='design'
    )


class FactorDesignDifficultyORM(BaseFactorDesignDifficulty, table=True):
    design_id: int = Field(foreign_key='factor_design.id')
    design: 'FactorDesignORM' = Relationship(back_populates='difficulties')
    position: int = Field(description='难度在列表中的位置，从0开始')
    tasks: list['FactorDesignTaskORM'] = Relationship(
        back_populates='difficulty',
        sa_relationship_kwargs={'order_by': 'FactorDesignTaskORM.position'},
    )
    rule_links: list['FactorDesignDifficultyRuleLink'] = Relationship(
        back_populates='difficulty',
        sa_relationship_kwargs={
            'order_by': 'FactorDesignDifficultyRuleLink.position',
        },
    )
    banned_pet_links: list['FactorDesignDifficultyBannedPetLink'] = Relationship(
        back_populates='difficulty',
        sa_relationship_kwargs={
            'order_by': 'FactorDesignDifficultyBannedPetLink.position',
        },
    )


class FactorDesignTaskORM(BaseFactorDesignTask, table=True):
    id: int | None = Field(default=None, primary_key=True, exclude=True)
    difficulty_id: int = Field(foreign_key='factor_design_difficulty.id')
    difficulty: 'FactorDesignDifficultyORM' = Relationship(back_populates='tasks')
    position: int = Field(description='BOSS在挑战列表中的位置，从0开始')
    boss_pet_id: int = Field(foreign_key='pet.id')
    boss_pet: 'PetORM' = Relationship()


class FactorDesignRuleORM(BaseFactorDesignRule, table=True):
    __tablename__: ClassVar[str] = 'factor_design_rule'  # pyright: ignore

    __table_args__ = (UniqueConstraint('design_id', 'rule_id'),)
    id: int | None = Field(default=None, primary_key=True, exclude=True)

    design_id: int = Field(foreign_key='factor_design.id')
    design: 'FactorDesignORM' = Relationship(back_populates='rule_definitions')
    rule_id: int = Field(description='关卡内的原始规则ID')
    difficulty_links: list['FactorDesignDifficultyRuleLink'] = Relationship(
        back_populates='rule'
    )


class FactorDesignDifficultyRuleLink(SQLModel, table=True):
    difficulty_id: int | None = Field(
        default=None, foreign_key='factor_design_difficulty.id', primary_key=True
    )
    rule_id: int | None = Field(
        default=None, foreign_key='factor_design_rule.id', primary_key=True
    )
    position: int = Field(description='规则在当前难度列表中的位置，从0开始')
    difficulty: 'FactorDesignDifficultyORM' = Relationship(back_populates='rule_links')
    rule: 'FactorDesignRuleORM' = Relationship(back_populates='difficulty_links')


class FactorDesignDifficultyBannedPetLink(SQLModel, table=True):
    difficulty_id: int | None = Field(
        default=None, foreign_key='factor_design_difficulty.id', primary_key=True
    )
    pet_id: int = Field(foreign_key='pet.id', primary_key=True)
    position: int = Field(description='精灵在禁用列表中的位置，从0开始')
    difficulty: 'FactorDesignDifficultyORM' = Relationship(
        back_populates='banned_pet_links'
    )
    pet: 'PetORM' = Relationship()
