"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.core.utils import effect_alias
from seerapi_models.pet.pet import Pet
from seerapi_models.pet.pet_advance import PetAdvance
from seerapi_models.pet.soulmark import (
    Soulmark,
    SoulmarkORM,
    SoulmarkTagCategory,
    SoulmarkTagORM,
)

from ...plans import REFERENCE, ConversionPlan, Relation
from ...registry import register
from ...state import convert_many, convert_model, loaded_id, required


@register(
    SoulmarkORM,
    ConversionPlan(
        fields=('intensified_to_id',),
        relations=(
            Relation('pet', REFERENCE),
            Relation('tag'),
            Relation('from_', REFERENCE),
            Relation('advance', REFERENCE),
            Relation('effect_in_use'),
        ),
    ),
)
def convert_soulmark(source: SoulmarkORM) -> 'Soulmark':

    effect = (
        convert_model(source.effect_in_use, source, 'effect')
        if source.effect_in_use_id is not None
        else None
    )
    return Soulmark(
        icon_id=source.icon_id,
        icon_path=source.icon_path,
        swf_icon_path=source.swf_icon_path,
        id=source.id,
        desc=source.desc,
        desc_formatting_adjustment=source.desc_formatting_adjustment,
        analyze_desc=source.analyze_desc,
        pve_effective=source.pve_effective,
        intensified=source.intensified,
        is_adv=source.is_adv,
        pet=[
            ResourceRef.from_model(Pet, id=loaded_id(item, source, 'pet', 'id'))
            for item in source.pet
        ],
        effect=effect,
        effect_alias=effect_alias(effect, prefix='alias_')
        if effect is not None
        else None,
        tag=convert_many(source.tag, source, 'tag'),
        intensified_to=ResourceRef.from_model(
            Soulmark, id=required(source.intensified_to_id, source, 'intensified_to_id')
        )
        if source.intensified_to_id is not None
        else None,
        from_=ResourceRef.from_model(
            Soulmark, id=loaded_id(source.from_, source, 'from_')
        )
        if source.from_ is not None
        else None,
        advance=ResourceRef.from_model(
            PetAdvance, id=loaded_id(source.advance, source, 'advance')
        )
        if source.advance is not None
        else None,
    )


@register(SoulmarkTagORM)
def convert_soulmark_tag(source: SoulmarkTagORM) -> SoulmarkTagCategory:
    return SoulmarkTagCategory(
        id=source.id,
        name=source.name,
    )
