"""API 映射与转换契约。"""

from seerapi_models.effect.abnormal import (
    AbnormalEffect,
    AbnormalEffectCategory,
    AbnormalEffectCategoryORM,
    AbnormalEffectORM,
    ResistanceCategory,
    ResistanceCategoryORM,
)

from ..plans import ConversionPlan, Relation
from ..registry import register
from ..state import convert_many, convert_model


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
            Relation('types'),
            Relation('resistance'),
        ),
    ),
)
def convert_abnormal_effect(source: AbnormalEffectORM) -> 'AbnormalEffect':
    return AbnormalEffect(
        icon_path=source.icon_path,
        swf_icon_path=source.swf_icon_path,
        id=source.id,
        name=source.name,
        desc=source.desc,
        resistance=convert_model(source.resistance, source, 'resistance'),
        types=convert_many(source.types, source, 'types'),
    )


@register(AbnormalEffectCategoryORM)
def convert_abnormal_effect_category(
    source: AbnormalEffectCategoryORM,
) -> AbnormalEffectCategory:
    return AbnormalEffectCategory(
        id=source.id,
        name=source.name,
    )
