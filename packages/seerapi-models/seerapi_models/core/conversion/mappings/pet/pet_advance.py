"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.pet.pet import Pet
from seerapi_models.pet.pet_advance import PetAdvance, PetAdvanceORM
from seerapi_models.pet.soulmark import Soulmark
from seerapi_models.skill import Skill

from ...plans import REFERENCE, ConversionPlan, Relation
from ...registry import register
from ...state import convert_model, loaded_id, required


def convert_pet_advance(source: PetAdvanceORM) -> 'PetAdvance':

    return PetAdvance(
        id=source.id,
        pet=ResourceRef.from_model(Pet, id=required(source.pet_id, source, 'pet_id')),
        skills=[
            ResourceRef.from_model(Skill, id=loaded_id(item, source, 'skills', 'id'))
            for item in source.skills
        ],
        soulmark=ResourceRef.from_model(
            Soulmark, id=required(source.soulmark_id, source, 'soulmark_id')
        ),
        base_stats=convert_model(source.base_stats, source, 'base_stats'),
    )


register(
    PetAdvanceORM,
    plan=ConversionPlan(
        fields=('pet_id', 'soulmark_id'),
        relations=(Relation('skills', REFERENCE), Relation('base_stats')),
    ),
    build=convert_pet_advance,
)
