"""API 映射与转换契约。"""

from copy import deepcopy

from seerapi_models.common import ResourceRef
from seerapi_models.element_type import TypeCombination
from seerapi_models.pet.pet import Pet
from seerapi_models.pet.pet_advance import PetAdvance
from seerapi_models.skill import (
    Skill,
    SkillCategory,
    SkillCategoryORM,
    SkillEffectParam,
    SkillEffectParamInType,
    SkillEffectParamInTypeORM,
    SkillEffectParamORM,
    SkillEffectType,
    SkillEffectTypeORM,
    SkillEffectTypeTag,
    SkillEffectTypeTagORM,
    SkillHideEffect,
    SkillHideEffectORM,
    SkillORM,
)

from ..plans import REFERENCE, ConversionPlan, Relation
from ..registry import register
from ..state import (
    convert_many,
    convert_model,
    loaded_id,
    ordered,
    required,
)


@register(SkillEffectParamORM)
def convert_skill_effect_param(source: SkillEffectParamORM) -> 'SkillEffectParam':
    return SkillEffectParam(
        id=source.id,
        infos=deepcopy(source.infos),
    )


@register(
    SkillEffectParamInTypeORM,
    ConversionPlan(fields=('param_id',)),
)
def convert_skill_effect_param_in_type(
    source: SkillEffectParamInTypeORM,
) -> 'SkillEffectParamInType':
    return SkillEffectParamInType(
        position=source.position,
        param=ResourceRef.from_model(
            SkillEffectParam, id=required(source.param_id, source, 'param_id')
        ),
    )


@register(
    SkillEffectTypeORM,
    ConversionPlan(
        relations=(
            Relation('param'),
            Relation('tag', REFERENCE),
            Relation(
                'in_use',
                ConversionPlan(
                    relations=(
                        Relation('skill', REFERENCE),
                        Relation('friend_skill', REFERENCE),
                    )
                ),
            ),
        ),
    ),
)
def convert_skill_effect_type(source: SkillEffectTypeORM) -> SkillEffectType:
    skills: dict[int, ResourceRef[Skill]] = {}
    for index, usage in enumerate(source.in_use):
        for skill in [*usage.skill, *usage.friend_skill]:
            skill_id = loaded_id(skill, source, f'in_use[{index}].skill')
            skills.setdefault(skill_id, ResourceRef.from_model(Skill, id=skill_id))
    return SkillEffectType(
        id=source.id,
        args_num=source.args_num,
        info=source.info,
        info_formatting_adjustment=source.info_formatting_adjustment,
        analyze_info=source.analyze_info,
        pve_effective=source.pve_effective,
        param=convert_many(
            ordered(source.param, 'position', source, 'param'), source, 'param'
        )
        or None,
        tag=[
            ResourceRef.from_model(SkillEffectTypeTag, id=loaded_id(tag, source, 'tag'))
            for tag in source.tag
        ],
        skill=list(skills.values()),
    )


@register(SkillCategoryORM)
def convert_skill_category(source: SkillCategoryORM) -> 'SkillCategory':
    return SkillCategory(
        id=source.id,
        name=source.name,
    )


@register(SkillHideEffectORM)
def convert_skill_hide_effect(source: SkillHideEffectORM) -> 'SkillHideEffect':
    return SkillHideEffect(
        id=source.id,
        name=source.name,
        description=source.description,
    )


@register(
    SkillEffectTypeTagORM,
    ConversionPlan(relations=(Relation('effect', REFERENCE),)),
)
def convert_skill_effect_type_tag(
    source: SkillEffectTypeTagORM,
) -> 'SkillEffectTypeTag':
    return SkillEffectTypeTag(
        id=source.id,
        name=source.name,
        effect=[
            ResourceRef.from_model(
                SkillEffectType, id=loaded_id(item, source, 'effect', 'id')
            )
            for item in source.effect
        ],
    )


@register(
    SkillORM,
    ConversionPlan(
        fields=('type_id', 'advance_id'),
        relations=(
            Relation('pet_links', ConversionPlan(fields=('pet_id',))),
            Relation('skill_effect'),
            Relation('friend_skill_effect'),
            Relation('hide_effect'),
            Relation('category'),
        ),
    ),
)
def convert_skill(source: SkillORM) -> 'Skill':

    return Skill(
        id=source.id,
        name=source.name,
        power=source.power,
        max_pp=source.max_pp,
        accuracy=source.accuracy,
        crit_rate=source.crit_rate,
        priority=source.priority,
        must_hit=source.must_hit,
        atk_num=source.atk_num,
        info=source.info,
        hide_effect=convert_model(source.hide_effect, source, 'hide_effect')
        if source.hide_effect_id is not None
        else None,
        category=convert_model(source.category, source, 'category'),
        type=ResourceRef.from_model(
            TypeCombination, id=required(source.type_id, source, 'type_id')
        ),
        learned_by_pet=[
            ResourceRef.from_model(
                Pet, id=loaded_id(link, source, 'pet_links', 'pet_id')
            )
            for link in source.pet_links
        ],
        skill_effect=convert_many(source.skill_effect, source, 'skill_effect'),
        friend_skill_effect=convert_many(
            source.friend_skill_effect, source, 'friend_skill_effect'
        ),
        advance=ResourceRef.from_model(
            PetAdvance, id=required(source.advance_id, source, 'advance_id')
        )
        if source.advance_id is not None
        else None,
    )
