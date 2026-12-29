"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.peak.peak_cost import PeakCostPool, PeakCostPoolORM
from seerapi_models.pet.pet import Pet

from ..plans import REFERENCE, ConversionPlan, Relation
from ..registry import register
from ..state import loaded_id


def convert_peak_cost_pool(source: PeakCostPoolORM) -> 'PeakCostPool':

    return PeakCostPool(
        id=source.id,
        cost=source.cost,
        name=source.name,
        start_time=source.start_time,
        end_time=source.end_time,
        pets=[
            ResourceRef.from_model(Pet, id=loaded_id(item, source, 'pets', 'id'))
            for item in source.pets
        ],
    )


register(
    PeakCostPoolORM,
    plan=ConversionPlan(relations=(Relation('pets', REFERENCE),)),
    build=convert_peak_cost_pool,
)
