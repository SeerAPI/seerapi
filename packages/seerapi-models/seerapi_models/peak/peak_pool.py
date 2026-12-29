from datetime import datetime
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup

if TYPE_CHECKING:
    from seerapi_models.pet import Pet, PetORM


class BasePeakPool(BaseResModel):
    id: int = Field(
        primary_key=True,
        description='限制池ID，由 SeerAPI 取该池最大可携带数量 count 作为主键（游戏内非独立编号，不连续）',
    )
    count: int = Field(description='该池内精灵最大可携带数量')
    start_time: datetime = Field(description='该池的开始时间')
    end_time: datetime = Field(
        description='该池的结束时间，由 `start_time` 加上固定时长计算得出'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'peak_pool'


class PeakPool(
    BasePeakPool,
    BaseAPIResource,
    summary='巅峰竞技/狂野模式限制池',
    group=ResourceGroup.PEAK,
):
    """巅峰圣战竞技/狂野模式禁限池，记录当期各档位的可携带数量上限、时间区间与精灵列表，`id` 等同于最大可携带数量 `count`。"""

    pets: list[ResourceRef['Pet']] = Field(description='该池内的精灵')


class PeakPoolORM(BasePeakPool, table=True):
    pets: list['PetORM'] = Relationship(
        back_populates='peak_pool',
        sa_relationship_kwargs={'order_by': 'PetORM.id'},
    )


class BasePeakExpertPool(BaseResModel):
    id: int = Field(
        primary_key=True,
        description='专家模式限制池ID，由 SeerAPI 取该池最大可携带数量 count 作为主键（游戏内非独立编号，不连续）',
    )
    count: int = Field(description='该池内精灵最大可携带数量')
    start_time: datetime = Field(description='该池的开始时间')
    end_time: datetime = Field(
        description='该池的结束时间，由 `start_time` 加上固定时长计算得出'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'peak_expert_pool'


class PeakExpertPool(
    BasePeakExpertPool,
    BaseAPIResource,
    summary='巅峰专家模式限制池',
    group=ResourceGroup.PEAK,
):
    """巅峰圣战专家模式禁限池，记录当期专家模式的可携带数量上限、时间区间与精灵列表，`id` 等同于最大可携带数量 `count`。"""

    pets: list[ResourceRef['Pet']] = Field(description='该池内的精灵')


class PeakExpertPoolORM(BasePeakExpertPool, table=True):
    pets: list['PetORM'] = Relationship(
        back_populates='peak_expert_pool',
        sa_relationship_kwargs={'order_by': 'PetORM.id'},
    )


class BasePeakPoolVote(BaseResModel):
    id: int = Field(
        primary_key=True,
        description='票选池ID，由 SeerAPI 取该池限制数量 count 作为主键（与普通限制池对齐，不连续）',
    )
    start_time: datetime = Field(description='本轮票选的开始时间')
    end_time: datetime = Field(description='本轮票选的截止时间')
    count: int = Field(description='票选的精灵的限制数量')
    subkey: int = Field(description='票选数据子键，用于其他工具获取投票结果')

    @classmethod
    def resource_name(cls) -> str:
        return 'peak_pool_vote'


class PeakPoolVote(
    BasePeakPoolVote,
    BaseAPIResource,
    summary='巅峰竞技模式票选池',
    group=ResourceGroup.PEAK,
):
    """巅峰圣战竞技模式禁限池票选信息，记录每轮票选的时间区间、限制数量与候选精灵列表，`id` 等同于限制数量 `count`。"""

    pets: list[ResourceRef['Pet']] = Field(description='参与投票的精灵')


class PeakPoolVoteORM(BasePeakPoolVote, table=True):
    pets: list['PetORM'] = Relationship(
        back_populates='peak_pool_vote',
        sa_relationship_kwargs={'order_by': 'PetORM.id'},
    )
