from datetime import datetime
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource

if TYPE_CHECKING:
    from seerapi_models.pet import Pet, PetORM


class BasePeakPool(BaseResModel):
    count: int = Field(description='该池内精灵最大可携带数量')
    start_time: datetime = Field(description='该池的开始时间')
    end_time: datetime = Field(
        description='该池的结束时间，由 `start_time` 加上固定时长计算得出'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'peak_pool'


class PeakPool(BasePeakPool, BaseAPIResource, summary='巅峰竞技/狂野模式限制池'):
    pet: list[ResourceRef['Pet']] = Field(
        default_factory=list, description='该池内的精灵'
    )


class PeakPoolORM(BasePeakPool, table=True):
    pet: list['PetORM'] = Relationship(
        back_populates='peak_pool',
        sa_relationship_kwargs={'order_by': 'PetORM.id'},
    )


class BasePeakExpertPool(BaseResModel):
    count: int = Field(description='该池内精灵最大可携带数量')
    start_time: datetime = Field(description='该池的开始时间')
    end_time: datetime = Field(
        description='该池的结束时间，由 `start_time` 加上固定时长计算得出'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'peak_expert_pool'


class PeakExpertPool(BasePeakExpertPool, BaseAPIResource, summary='巅峰专家模式限制池'):
    pet: list[ResourceRef['Pet']] = Field(
        default_factory=list, description='该池内的精灵'
    )


class PeakExpertPoolORM(BasePeakExpertPool, table=True):
    pet: list['PetORM'] = Relationship(
        back_populates='peak_expert_pool',
        sa_relationship_kwargs={'order_by': 'PetORM.id'},
    )


class BasePeakPoolVote(BaseResModel):
    start_time: datetime = Field(description='本轮票选的开始时间')
    end_time: datetime = Field(description='本轮票选的截至时间')
    count: int = Field(description='票选的精灵的限制数量')
    subkey: int = Field(description='票选数据子键，用于其他工具获取投票结果')

    @classmethod
    def resource_name(cls) -> str:
        return 'peak_pool_vote'


class PeakPoolVote(BasePeakPoolVote, BaseAPIResource, summary='巅峰竞技模式票选池'):
    pet: list[ResourceRef['Pet']] = Field(
        default_factory=list, description='参与投票的精灵'
    )


class PeakPoolVoteORM(BasePeakPoolVote, table=True):
    pet: list['PetORM'] = Relationship(
        back_populates='peak_pool_vote',
        sa_relationship_kwargs={'order_by': 'PetORM.id'},
    )
