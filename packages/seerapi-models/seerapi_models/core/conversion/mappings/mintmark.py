"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.mintmark import (
    AbilityMintmark,
    AbilityPartORM,
    Mintmark,
    MintmarkClassCategory,
    MintmarkClassCategoryORM,
    MintmarkORM,
    MintmarkType,
    MintmarkTypeORM,
    SkillMintmark,
    SkillMintmarkEffect,
    SkillPartORM,
    UniversalMintmark,
    UniversalPartORM,
)
from seerapi_models.pet.pet import Pet
from seerapi_models.skill import Skill

from ..plans import REFERENCE, Branch, ConversionPlan, Relation
from ..registry import register
from ..state import (
    APIConversionError,
    convert_model,
    convert_optional,
    loaded_id,
    required,
)

MINTMARK_PLAN = ConversionPlan(
    relations=(Relation('type'), Relation('pet', REFERENCE)),
    branches=(
        Branch(
            lambda source: source.type_id == 0,
            ConversionPlan(
                relations=(
                    Relation(
                        'ability_part',
                        ConversionPlan(
                            fields=('id',),
                            relations=(Relation('max_attr_value', required=True),),
                        ),
                        required=True,
                    ),
                )
            ),
        ),
        Branch(
            lambda source: source.type_id == 1,
            ConversionPlan(
                relations=(
                    Relation(
                        'skill_part',
                        ConversionPlan(fields=('id', 'effect', 'arg')),
                        required=True,
                    ),
                    Relation('skill', REFERENCE),
                )
            ),
        ),
        Branch(
            lambda source: source.type_id == 3,
            ConversionPlan(
                relations=(
                    Relation(
                        'universal_part',
                        ConversionPlan(
                            fields=(
                                'id',
                                'connect_id',
                                'is_hidden',
                            ),
                            relations=(
                                Relation('mintmark_class'),
                                Relation('base_attr_value', required=True),
                                Relation('max_attr_value', required=True),
                                Relation('extra_attr_value'),
                            ),
                        ),
                        required=True,
                    ),
                )
            ),
        ),
    ),
)


@register(MintmarkTypeORM)
def convert_mintmark_type(source: MintmarkTypeORM) -> 'MintmarkType':
    return MintmarkType(
        id=source.id,
        name=source.name,
        description=source.description,
    )


def build_skill_effect(source: SkillPartORM) -> SkillMintmarkEffect:
    return SkillMintmarkEffect(
        effect=source.effect,
        arg=source.arg,
    )


@register(MintmarkORM, MINTMARK_PLAN)
def convert_mintmark(source: MintmarkORM) -> Mintmark:
    kind = convert_model(source.type, source, 'type')
    pets = [
        ResourceRef.from_model(Pet, id=loaded_id(pet, source, 'pet'))
        for pet in source.pet
    ] or None
    if source.type_id == 0:
        part = required(source.ability_part, source, 'ability_part')
        return Mintmark(
            icon_path=source.icon_path,
            swf_icon_path=source.swf_icon_path,
            id=source.id,
            name=source.name,
            desc=source.desc,
            rarity=source.rarity,
            type=kind,
            pet=pets,
            max_attr_value=convert_model(
                part.max_attr_value, source, 'ability_part.max_attr_value'
            ),
        )
    if source.type_id == 1:
        return Mintmark(
            icon_path=source.icon_path,
            swf_icon_path=source.swf_icon_path,
            id=source.id,
            name=source.name,
            desc=source.desc,
            rarity=source.rarity,
            type=kind,
            pet=pets,
            effect=build_skill_effect(
                required(source.skill_part, source, 'skill_part')
            ),
            skill=[
                ResourceRef.from_model(Skill, id=loaded_id(skill, source, 'skill'))
                for skill in source.skill
            ],
        )
    if source.type_id == 3:
        universal = required(source.universal_part, source, 'universal_part')
        return Mintmark(
            icon_path=source.icon_path,
            swf_icon_path=source.swf_icon_path,
            id=source.id,
            name=source.name,
            desc=source.desc,
            rarity=source.rarity,
            type=kind,
            pet=pets,
            mintmark_class=convert_model(
                universal.mintmark_class, source, 'universal_part.mintmark_class'
            )
            if universal.mintmark_class_id is not None
            else None,
            base_attr_value=convert_model(
                universal.base_attr_value, source, 'universal_part.base_attr_value'
            ),
            max_attr_value=convert_model(
                universal.max_attr_value, source, 'universal_part.max_attr_value'
            ),
            extra_attr_value=convert_optional(
                universal.extra_attr_value, source, 'universal_part.extra_attr_value'
            ),
            connect=ResourceRef.from_model(Mintmark, id=universal.connect_id)
            if universal.connect_id is not None
            else None,
            is_hidden=universal.is_hidden,
        )
    raise APIConversionError(source, 'type_id', f'不支持的刻印类型：{source.type_id}')


MINTMARK_COMMON_PLAN = ConversionPlan(
    fields=('id', 'name', 'desc', 'rarity', 'type_id', 'icon_path', 'swf_icon_path'),
    relations=(Relation('type'), Relation('pet', REFERENCE)),
)


def mintmark_parent(
    source: AbilityPartORM | SkillPartORM | UniversalPartORM, type_id: int
) -> MintmarkORM:
    parent = required(source.mintmark, source, 'mintmark')
    if parent.type_id != type_id:
        raise APIConversionError(source, 'mintmark.type_id', '刻印类型与分表不匹配')
    return parent


@register(
    AbilityPartORM,
    ConversionPlan(
        relations=(
            Relation('mintmark', MINTMARK_COMMON_PLAN, required=True),
            Relation('max_attr_value', required=True),
        ),
    ),
)
def convert_ability_mintmark(source: AbilityPartORM) -> AbilityMintmark:
    parent = mintmark_parent(source, 0)
    return AbilityMintmark(
        icon_path=parent.icon_path,
        swf_icon_path=parent.swf_icon_path,
        id=parent.id,
        name=parent.name,
        desc=parent.desc,
        rarity=parent.rarity,
        type=convert_model(parent.type, source, 'mintmark.type'),
        pet=[ResourceRef.from_model(Pet, id=pet.id) for pet in parent.pet] or None,
        max_attr_value=convert_model(source.max_attr_value, source, 'max_attr_value'),
    )


@register(
    SkillPartORM,
    ConversionPlan(
        fields=('arg',),
        relations=(
            Relation(
                'mintmark',
                ConversionPlan(
                    fields=MINTMARK_COMMON_PLAN.fields,
                    relations=(
                        *MINTMARK_COMMON_PLAN.relations,
                        Relation('skill', REFERENCE),
                    ),
                ),
                required=True,
            ),
        ),
    ),
)
def convert_skill_mintmark(source: SkillPartORM) -> SkillMintmark:
    parent = mintmark_parent(source, 1)
    return SkillMintmark(
        icon_path=parent.icon_path,
        swf_icon_path=parent.swf_icon_path,
        id=parent.id,
        name=parent.name,
        desc=parent.desc,
        rarity=parent.rarity,
        type=convert_model(parent.type, source, 'mintmark.type'),
        pet=[ResourceRef.from_model(Pet, id=pet.id) for pet in parent.pet] or None,
        effect=build_skill_effect(source),
        skill=[ResourceRef.from_model(Skill, id=skill.id) for skill in parent.skill],
    )


@register(
    UniversalPartORM,
    ConversionPlan(
        fields=('connect_id',),
        relations=(
            Relation('mintmark_class'),
            Relation('mintmark', MINTMARK_COMMON_PLAN, required=True),
            Relation('base_attr_value', required=True),
            Relation('max_attr_value', required=True),
            Relation('extra_attr_value'),
        ),
    ),
)
def convert_universal_mintmark(source: UniversalPartORM) -> UniversalMintmark:
    parent = mintmark_parent(source, 3)
    return UniversalMintmark(
        icon_path=parent.icon_path,
        swf_icon_path=parent.swf_icon_path,
        id=parent.id,
        name=parent.name,
        desc=parent.desc,
        rarity=parent.rarity,
        type=convert_model(parent.type, source, 'mintmark.type'),
        pet=[ResourceRef.from_model(Pet, id=pet.id) for pet in parent.pet] or None,
        mintmark_class=convert_model(source.mintmark_class, source, 'mintmark_class')
        if source.mintmark_class_id is not None
        else None,
        base_attr_value=convert_model(
            source.base_attr_value, source, 'base_attr_value'
        ),
        max_attr_value=convert_model(source.max_attr_value, source, 'max_attr_value'),
        extra_attr_value=convert_optional(
            source.extra_attr_value, source, 'extra_attr_value'
        ),
        connect=ResourceRef.from_model(Mintmark, id=source.connect_id)
        if source.connect_id is not None
        else None,
        is_hidden=source.is_hidden,
    )


@register(MintmarkClassCategoryORM)
def convert_mintmark_class_category(
    source: MintmarkClassCategoryORM,
) -> MintmarkClassCategory:
    return MintmarkClassCategory(
        id=source.id,
        name=source.name,
    )
