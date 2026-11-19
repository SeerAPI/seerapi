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

register(ResistanceCategoryORM, ResistanceCategory)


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


register(
    AbnormalEffectORM,
    plan=ConversionPlan(relations=(Relation('types'), Relation('resistance'))),
    build=convert_abnormal_effect,
)


register(AbnormalEffectCategoryORM, AbnormalEffectCategory)
