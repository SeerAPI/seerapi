"""API 映射与转换契约。"""

from copy import deepcopy

from seerapi_models.common import (
    EidEffect,
    EidEffectInUse,
    EidEffectInUseORM,
    EidEffectORM,
    ResourceRef,
    SixAttributes,
    SixAttributesORMBase,
    SkillEffectInUse,
    SkillEffectInUseORM,
)
from seerapi_models.skill import SkillEffectType

from ..plans import ConversionPlan
from ..registry import register
from ..state import required

register(EidEffectORM, EidEffect)


def convert_eid_effect_in_use(source: EidEffectInUseORM) -> 'EidEffectInUse':
    return EidEffectInUse(
        effect_args=deepcopy(source.effect_args),
        effect=ResourceRef.from_model(
            EidEffect, id=required(source.eid, source, 'eid')
        ),
    )


register(
    EidEffectInUseORM,
    plan=ConversionPlan(fields=('eid',)),
    build=convert_eid_effect_in_use,
)


register(SixAttributesORMBase, SixAttributes)


def convert_skill_effect_in_use(source: SkillEffectInUseORM) -> 'SkillEffectInUse':

    return SkillEffectInUse(
        info=source.info,
        analyze_info=source.analyze_info,
        args=source.args,
        effect=ResourceRef.from_model(
            SkillEffectType, id=required(source.effect_id, source, 'effect_id')
        ),
    )


register(
    SkillEffectInUseORM,
    plan=ConversionPlan(fields=('effect_id',)),
    build=convert_skill_effect_in_use,
)
