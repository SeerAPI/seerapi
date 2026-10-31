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


@register(EidEffectORM)
def convert_eid_effect(source: EidEffectORM) -> 'EidEffect':
    return EidEffect(
        id=source.id,
        args_num=source.args_num,
    )


@register(
    EidEffectInUseORM,
    ConversionPlan(fields=('eid',)),
)
def convert_eid_effect_in_use(source: EidEffectInUseORM) -> 'EidEffectInUse':
    return EidEffectInUse(
        effect_args=deepcopy(source.effect_args),
        effect=ResourceRef.from_model(
            EidEffect, id=required(source.eid, source, 'eid')
        ),
    )


@register(SixAttributesORMBase)
def convert_six_attributes(source: SixAttributesORMBase) -> SixAttributes:
    return SixAttributes(
        atk=source.atk,
        def_=source.def_,
        sp_atk=source.sp_atk,
        sp_def=source.sp_def,
        spd=source.spd,
        hp=source.hp,
        percent=source.percent,
    )


@register(
    SkillEffectInUseORM,
    ConversionPlan(fields=('effect_id',)),
)
def convert_skill_effect_in_use(source: SkillEffectInUseORM) -> 'SkillEffectInUse':

    return SkillEffectInUse(
        info=source.info,
        analyze_info=source.analyze_info,
        args=source.args,
        effect=ResourceRef.from_model(
            SkillEffectType, id=required(source.effect_id, source, 'effect_id')
        ),
    )
