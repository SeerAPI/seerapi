"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.peak.peak_pool import (
    PeakExpertPool,
    PeakExpertPoolORM,
    PeakPool,
    PeakPoolORM,
    PeakPoolVote,
    PeakPoolVoteORM,
)
from seerapi_models.pet.pet import Pet

from ..plans import REFERENCE, ConversionPlan, Relation
from ..registry import register
from ..state import loaded_id


def convert_peak_pool(source: PeakPoolORM) -> 'PeakPool':

    return PeakPool(
        id=source.id,
        count=source.count,
        start_time=source.start_time,
        end_time=source.end_time,
        pets=[
            ResourceRef.from_model(Pet, id=loaded_id(item, source, 'pets', 'id'))
            for item in source.pets
        ],
    )


register(
    PeakPoolORM,
    plan=ConversionPlan(relations=(Relation('pets', REFERENCE),)),
    build=convert_peak_pool,
)


def convert_peak_expert_pool(source: PeakExpertPoolORM) -> 'PeakExpertPool':

    return PeakExpertPool(
        id=source.id,
        count=source.count,
        start_time=source.start_time,
        end_time=source.end_time,
        pets=[
            ResourceRef.from_model(Pet, id=loaded_id(item, source, 'pets', 'id'))
            for item in source.pets
        ],
    )


register(
    PeakExpertPoolORM,
    plan=ConversionPlan(relations=(Relation('pets', REFERENCE),)),
    build=convert_peak_expert_pool,
)


def convert_peak_pool_vote(source: PeakPoolVoteORM) -> 'PeakPoolVote':

    return PeakPoolVote(
        id=source.id,
        start_time=source.start_time,
        end_time=source.end_time,
        count=source.count,
        subkey=source.subkey,
        pets=[
            ResourceRef.from_model(Pet, id=loaded_id(item, source, 'pets', 'id'))
            for item in source.pets
        ],
    )


register(
    PeakPoolVoteORM,
    plan=ConversionPlan(relations=(Relation('pets', REFERENCE),)),
    build=convert_peak_pool_vote,
)
