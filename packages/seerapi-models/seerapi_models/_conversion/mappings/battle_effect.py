"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.effect.abnormal import (
    AbnormalEffect,
    AbnormalEffectCategory,
    AbnormalEffectCategoryORM,
    AbnormalEffectORM,
    ResistanceCategory,
    ResistanceCategoryORM,
)

from ..plans import REFERENCE, ConversionPlan, Relation
from ..registry import register
from ..state import convert_model, loaded_id


@register(ResistanceCategoryORM)
def convert_resistance_category(source: ResistanceCategoryORM) -> 'ResistanceCategory':
    return ResistanceCategory(
        id=source.id,
        name=source.name,
    )


@register(
    AbnormalEffectORM,
    ConversionPlan(
        relations=(
            Relation('type', REFERENCE),
            Relation('resistance'),
        ),
    ),
)
def convert_abnormal_effect(source: AbnormalEffectORM) -> 'AbnormalEffect':
    return AbnormalEffect(
        id=source.id,
        name=source.name,
        desc=source.desc,
        resistance=convert_model(source.resistance, source, 'resistance'),
        type=[
            ResourceRef.from_model(
                AbnormalEffectCategory, id=loaded_id(item, source, 'type', 'id')
            )
            for item in source.type
        ],
    )


@register(
    AbnormalEffectCategoryORM,
    ConversionPlan(relations=(Relation('effect', REFERENCE),)),
)
def convert_abnormal_effect_category(
    source: AbnormalEffectCategoryORM,
) -> 'AbnormalEffectCategory':
    return AbnormalEffectCategory(
        id=source.id,
        name=source.name,
        effect=[
            ResourceRef.from_model(
                AbnormalEffect, id=loaded_id(item, source, 'effect', 'id')
            )
            for item in source.effect
        ],
    )
