"""API 映射与转换契约。"""

from copy import deepcopy

from seerapi_models.common import ResourceRef
from seerapi_models.element_type import TypeCombination
from seerapi_models.pet.pet import Pet
from seerapi_models.pet.pet_advance import PetAdvance
from seerapi_models.pet.pet_partner import PetPartner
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


def convert_skill_effect_param(source: SkillEffectParamORM) -> 'SkillEffectParam':
    return SkillEffectParam(
        id=source.id,
        infos=deepcopy(source.infos),
    )


register(SkillEffectParamORM, build=convert_skill_effect_param)


def convert_skill_effect_param_in_type(
    source: SkillEffectParamInTypeORM,
) -> 'SkillEffectParamInType':
    return SkillEffectParamInType(
        position=source.position,
        param=convert_model(source.param, source, 'param'),
    )


register(
    SkillEffectParamInTypeORM,
    plan=ConversionPlan(relations=(Relation('param'),)),
    build=convert_skill_effect_param_in_type,
)


def convert_skill_effect_type(source: SkillEffectTypeORM) -> SkillEffectType:
    skills: dict[int, ResourceRef[Skill]] = {}
    for index, usage in enumerate(source.usages):
        for skill in [*usage.skills, *usage.friend_skills]:
            skill_id = loaded_id(skill, source, f'usages[{index}].skills')
            skills.setdefault(skill_id, ResourceRef.from_model(Skill, id=skill_id))
    return SkillEffectType(
        id=source.id,
        args_num=source.args_num,
        info=source.info,
        info_formatting_adjustment=source.info_formatting_adjustment,
        analyze_info=source.analyze_info,
        pve_effective=source.pve_effective,
        params=convert_many(
            ordered(source.params, 'position', source, 'params'), source, 'params'
        )
        or None,
        tags=convert_many(source.tags, source, 'tags'),
        skills=[skills[skill_id] for skill_id in sorted(skills)],
    )


register(
    SkillEffectTypeORM,
    plan=ConversionPlan(
        relations=(
            Relation('params'),
            Relation('tags'),
            Relation(
                'usages',
                ConversionPlan(
                    relations=(
                        Relation('skills', REFERENCE),
                        Relation('friend_skills', REFERENCE),
                    )
                ),
            ),
        )
    ),
    build=convert_skill_effect_type,
)


register(SkillCategoryORM, SkillCategory)
register(SkillHideEffectORM, SkillHideEffect)
register(SkillEffectTypeTagORM, SkillEffectTypeTag)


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
        learned_by_pets=[
            ResourceRef.from_model(
                Pet, id=loaded_id(link, source, 'pet_links', 'pet_id')
            )
            for link in source.pet_links
        ],
        skill_effects=convert_many(source.skill_effects, source, 'skill_effects'),
        friend_skill_effects=convert_many(
            source.friend_skill_effects, source, 'friend_skill_effects'
        ),
        advance=ResourceRef.from_model(
            PetAdvance, id=required(source.advance_id, source, 'advance_id')
        )
        if source.advance_id is not None
        else None,
        partner=ResourceRef.from_model(
            PetPartner,
            id=loaded_id(source.partner_member, source, 'partner_member', 'partner_id'),
        )
        if source.partner_member is not None
        else None,
    )


register(
    SkillORM,
    plan=ConversionPlan(
        fields=('type_id', 'advance_id'),
        relations=(
            Relation('pet_links', ConversionPlan(fields=('pet_id',))),
            Relation('skill_effects'),
            Relation('friend_skill_effects'),
            Relation('hide_effect'),
            Relation('category'),
            Relation('partner_member', ConversionPlan(fields=('partner_id',))),
        ),
    ),
    build=convert_skill,
)
