"""API 映射与转换契约。"""

from seerapi_models.core.utils import effect_alias
from seerapi_models.pet.pet_effect import (
    PetEffect,
    PetEffectGroup,
    PetEffectGroupORM,
    PetEffectORM,
    VariationEffect,
    VariationEffectORM,
)

from ..plans import ConversionPlan, Relation
from ..registry import register
from ..state import convert_model


def convert_variation_effect(source: VariationEffectORM) -> 'VariationEffect':
    effect = convert_model(source.effect_in_use, source, 'effect')
    return VariationEffect(
        id=source.id,
        name=source.name,
        desc=source.desc,
        effect=effect,
        effect_alias=effect_alias(effect),
    )


register(
    VariationEffectORM,
    plan=ConversionPlan(relations=(Relation('effect_in_use', required=True),)),
    build=convert_variation_effect,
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
        effect_group=convert_model(source.effect_group, source, 'effect_group'),
    )


register(
    PetEffectORM,
    plan=ConversionPlan(
        relations=(Relation('effect_in_use', required=True), Relation('effect_group'))
    ),
    build=convert_pet_effect,
)


register(PetEffectGroupORM, PetEffectGroup)
