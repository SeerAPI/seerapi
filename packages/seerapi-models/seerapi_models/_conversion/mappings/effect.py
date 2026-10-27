"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef, effect_alias
from seerapi_models.pet.pet_effect import (
    PetEffect,
    PetEffectGroup,
    PetEffectGroupORM,
    PetEffectORM,
    VariationEffect,
    VariationEffectORM,
)

from ..plans import REFERENCE, ConversionPlan, Relation
from ..registry import register
from ..state import convert_model, loaded_id, required


@register(
    VariationEffectORM,
    ConversionPlan(
        relations=(Relation('effect_in_use', required=True),),
    ),
)
def convert_variation_effect(source: VariationEffectORM) -> 'VariationEffect':
    effect = convert_model(source.effect_in_use, source, 'effect')
    return VariationEffect(
        id=source.id,
        name=source.name,
        desc=source.desc,
        effect=effect,
        effect_alias=effect_alias(effect),
    )


@register(
    PetEffectORM,
    ConversionPlan(
        fields=('effect_group_id',),
        relations=(Relation('effect_in_use', required=True),),
    ),
)
def convert_pet_effect(source: PetEffectORM) -> 'PetEffect':
    effect = convert_model(source.effect_in_use, source, 'effect')
    return PetEffect(
        id=source.id,
        name=source.name,
        desc=source.desc,
        effect=effect,
        effect_alias=effect_alias(effect),
        star_level=source.star_level,
        effect_group=ResourceRef.from_model(
            PetEffectGroup,
            id=required(source.effect_group_id, source, 'effect_group_id'),
        ),
    )


@register(
    PetEffectGroupORM,
    ConversionPlan(relations=(Relation('effect', REFERENCE),)),
)
def convert_pet_effect_group(source: PetEffectGroupORM) -> 'PetEffectGroup':
    return PetEffectGroup(
        id=source.id,
        name=source.name,
        effect=[
            ResourceRef.from_model(
                PetEffect, id=loaded_id(item, source, 'effect', 'id')
            )
            for item in source.effect
        ],
    )
