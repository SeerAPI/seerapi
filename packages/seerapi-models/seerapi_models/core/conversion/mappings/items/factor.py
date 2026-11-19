"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.factor_design import FactorDesign
from seerapi_models.items._common import Item
from seerapi_models.items.factor import Factor, FactorORM
from seerapi_models.pet.pet import Pet
from seerapi_models.pet.soulmark import Soulmark
from seerapi_models.skill import Skill

from ...plans import REFERENCE, ConversionPlan, Relation
from ...registry import register
from ...state import loaded_id, required


def convert_factor(source: FactorORM) -> 'Factor':

    return Factor(
        id=source.id,
        name=source.name,
        pet_limit=source.pet_limit,
        pet_consume=source.pet_consume,
        skill_consume=source.skill_consume,
        soulmark_consume=source.soulmark_consume,
        item=ResourceRef.from_model(Item, id=required(source.id, source, 'id')),
        design=ResourceRef.from_model(
            FactorDesign, id=loaded_id(source.design, source, 'design')
        )
        if source.design is not None
        else None,
        need_pet=ResourceRef.from_model(
            Pet, id=required(source.need_pet_id, source, 'need_pet_id')
        )
        if source.need_pet_id is not None
        else None,
        pet=ResourceRef.from_model(Pet, id=required(source.pet_id, source, 'pet_id')),
        skill=ResourceRef.from_model(
            Skill, id=required(source.skill_id, source, 'skill_id')
        )
        if source.skill_id is not None
        else None,
        soulmark=ResourceRef.from_model(
            Soulmark, id=required(source.soulmark_id, source, 'soulmark_id')
        )
        if source.soulmark_id is not None
        else None,
    )


register(
    FactorORM,
    plan=ConversionPlan(
        fields=('need_pet_id', 'pet_id', 'skill_id', 'soulmark_id'),
        relations=(Relation('design', REFERENCE),),
    ),
    build=convert_factor,
)
