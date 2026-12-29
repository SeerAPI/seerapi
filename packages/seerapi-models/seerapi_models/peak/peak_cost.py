from datetime import datetime
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup

if TYPE_CHECKING:
    from seerapi_models.pet import Pet, PetORM


class BasePeakCostPool(BaseResModel):
    cost: int = Field(description='该池的消耗')
    name: str = Field(description='该池的名称')
    start_time: datetime = Field(description='该池的开始时间')
    end_time: datetime = Field(description='该池的结束时间')

    @classmethod
    def resource_name(cls) -> str:
        return 'peak_cost_pool'


class PeakCostPool(
    BasePeakCostPool,
    BaseAPIResource,
    summary='巅峰大师模式精灵池',
    group=ResourceGroup.PEAK,
):
    """巅峰圣战大师模式 Cost 精灵池，记录各竞技点分档的时间区间与精灵列表，其中 `id` 与竞技点消耗 `cost` 对应。"""

    pets: list[ResourceRef['Pet']] = Field(description='该池内的精灵')


class PeakCostPoolORM(BasePeakCostPool, table=True):
    pets: list['PetORM'] = Relationship(
        back_populates='peak_cost_pool',
        sa_relationship_kwargs={'order_by': 'PetORM.id'},
    )
