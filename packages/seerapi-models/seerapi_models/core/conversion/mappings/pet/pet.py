"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef, SixAttributes
from seerapi_models.element_type import TypeCombination
from seerapi_models.items.factor import Factor
from seerapi_models.items.skill_activation_item import SkillActivationItem
from seerapi_models.peak.peak_cost import PeakCostPool
from seerapi_models.peak.peak_pool import PeakExpertPool, PeakPool
from seerapi_models.pet.pet import (
    DiyStatsRange,
    DiyStatsRangeORM,
    Pet,
    PetClass,
    PetClassORM,
    PetGender,
    PetGenderORM,
    PetMountType,
    PetMountTypeORM,
    PetORM,
    PetVipBuff,
    PetVipBuffORM,
    SkillInPet,
    SkillInPetORM,
)
from seerapi_models.pet.pet_advance import PetAdvance
from seerapi_models.pet.pet_partner import PetPartner
from seerapi_models.pet.petbook import PetArchiveStoryEntry, PetEncyclopediaEntry
from seerapi_models.pet.soulmark import Soulmark
from seerapi_models.skill import Skill

from ...plans import REFERENCE, ConversionPlan, Relation
from ...registry import register
from ...state import (
    convert_many,
    convert_model,
    loaded_id,
    ordered,
    required,
)

register(PetGenderORM, PetGender)
register(PetVipBuffORM, PetVipBuff)
register(PetMountTypeORM, PetMountType)


def convert_diy_stats_range(source: DiyStatsRangeORM) -> 'DiyStatsRange':
    return DiyStatsRange(
        min=SixAttributes(
            atk=source.atk_min,
            def_=source.def_min,
            sp_atk=source.sp_atk_min,
            sp_def=source.sp_def_min,
            spd=source.spd_min,
            hp=source.hp_min,
        ),
        max=SixAttributes(
            atk=source.atk_max,
            def_=source.def_max,
            sp_atk=source.sp_atk_max,
            sp_def=source.sp_def_max,
            spd=source.spd_max,
            hp=source.hp_max,
        ),
    )


register(
    DiyStatsRangeORM,
    plan=ConversionPlan(
        fields=(
            'atk_min',
            'def_min',
            'sp_atk_min',
            'sp_def_min',
            'spd_min',
            'hp_min',
            'atk_max',
            'def_max',
            'sp_atk_max',
            'sp_def_max',
            'spd_max',
            'hp_max',
        )
    ),
    build=convert_diy_stats_range,
)


def convert_skill_in_pet(source: SkillInPetORM) -> 'SkillInPet':

    return SkillInPet(
        learning_level=source.learning_level,
        is_special=source.is_special,
        is_advanced=source.is_advanced,
        is_fifth=source.is_fifth,
        skill=ResourceRef.from_model(
            Skill, id=required(source.skill_id, source, 'skill_id')
        ),
        skill_activation_item=ResourceRef.from_model(
            SkillActivationItem,
            id=required(
                source.skill_activation_item_id, source, 'skill_activation_item_id'
            ),
        )
        if source.skill_activation_item_id is not None
        else None,
    )


register(
    SkillInPetORM,
    plan=ConversionPlan(fields=('skill_id', 'skill_activation_item_id')),
    build=convert_skill_in_pet,
)


def convert_pet(source: PetORM) -> 'Pet':

    return Pet(
        head_path=source.head_path,
        body_path=source.body_path,
        swf_head_path=source.swf_head_path,
        swf_body_path=source.swf_body_path,
        swf_follow_path=source.swf_follow_path,
        id=source.id,
        name=source.name,
        yielding_exp=source.yielding_exp,
        catch_rate=source.catch_rate,
        evolving_lv=source.evolving_lv,
        evolution_chain_index=source.evolution_chain_index,
        releaseable=source.releaseable,
        fusion_master=source.fusion_master,
        fusion_sub=source.fusion_sub,
        has_resistance=source.has_resistance,
        resource_id=source.resource_id,
        enemy_resource_id=source.enemy_resource_id,
        type=ResourceRef.from_model(
            TypeCombination, id=required(source.type_id, source, 'type_id')
        ),
        base_stats=convert_model(source.base_stats, source, 'base_stats'),
        pet_class=ResourceRef.from_model(
            PetClass, id=required(source.pet_class_id, source, 'pet_class_id')
        )
        if source.pet_class_id is not None
        else None,
        yielding_ev=convert_model(source.yielding_ev, source, 'yielding_ev'),
        diy_stats=convert_model(source.diy_stats, source, 'diy_stats')
        if source.diy_stats_id is not None
        else None,
        skills=convert_many(source.skill_links, source, 'skills'),
        soulmarks=[
            ResourceRef.from_model(
                Soulmark, id=loaded_id(item, source, 'soulmarks', 'id')
            )
            for item in source.soulmarks
        ]
        or None,
        gender=convert_model(source.gender, source, 'gender'),
        vipbuff=convert_model(source.vipbuff, source, 'vipbuff')
        if source.vipbuff_id not in (None, 0)
        else None,
        mount_type=convert_model(source.mount_type, source, 'mount_type')
        if source.mount_type_id not in (None, 0)
        else None,
        factors=[
            ResourceRef.from_model(Factor, id=loaded_id(item, source, 'factors', 'id'))
            for item in source.factors
        ]
        or None,
        encyclopedia_entry=ResourceRef.from_model(
            PetEncyclopediaEntry,
            id=loaded_id(source.encyclopedia, source, 'encyclopedia'),
        )
        if source.encyclopedia is not None
        else None,
        archive_story_entry=ResourceRef.from_model(
            PetArchiveStoryEntry,
            id=loaded_id(source.archive_story, source, 'archive_story'),
        )
        if source.archive_story is not None
        else None,
        peak_pool=ResourceRef.from_model(
            PeakPool, id=required(source.peak_pool_id, source, 'peak_pool_id')
        )
        if source.peak_pool_id is not None
        else None,
        peak_expert_pool=ResourceRef.from_model(
            PeakExpertPool,
            id=required(source.peak_expert_pool_id, source, 'peak_expert_pool_id'),
        )
        if source.peak_expert_pool_id is not None
        else None,
        peak_pool_vote_id=source.peak_pool_vote_id,
        peak_cost_pool=ResourceRef.from_model(
            PeakCostPool,
            id=required(source.peak_cost_pool_id, source, 'peak_cost_pool_id'),
        )
        if source.peak_cost_pool_id is not None
        else None,
        advance=ResourceRef.from_model(
            PetAdvance, id=loaded_id(source.advance, source, 'advance')
        )
        if source.advance is not None
        else None,
        partner=ResourceRef.from_model(
            PetPartner,
            id=loaded_id(source.partner_member, source, 'partner_member', 'partner_id'),
        )
        if source.partner_member is not None
        else None,
        main_form=ResourceRef.from_model(
            Pet, id=required(source.main_form_id, source, 'main_form_id')
        )
        if source.main_form_id is not None
        else None,
        forms=[
            ResourceRef.from_model(
                Pet, id=loaded_id(item, source, 'main_form.form_members', 'id')
            )
            for item in ordered(
                required(source.main_form, source, 'main_form').form_members,
                'form_index',
                source,
                'main_form.form_members',
            )
        ]
        if source.main_form_id is not None
        else [],
    )


register(
    PetORM,
    plan=ConversionPlan(
        fields=(
            'type_id',
            'pet_class_id',
            'peak_pool_id',
            'peak_expert_pool_id',
            'peak_cost_pool_id',
            'main_form_id',
        ),
        relations=(
            Relation('skill_links'),
            Relation('soulmarks', REFERENCE),
            Relation('factors', REFERENCE),
            Relation('encyclopedia', REFERENCE),
            Relation('archive_story', REFERENCE),
            Relation('advance', REFERENCE),
            Relation('partner_member', ConversionPlan(fields=('partner_id',))),
            Relation(
                'main_form',
                ConversionPlan(
                    fields=('id',),
                    relations=(
                        Relation(
                            'form_members', ConversionPlan(fields=('id', 'form_index'))
                        ),
                    ),
                ),
                when=lambda source: source.main_form_id is not None,
            ),
            Relation('base_stats'),
            Relation('yielding_ev'),
            Relation('diy_stats'),
            Relation('gender'),
            Relation('vipbuff', when=lambda source: source.vipbuff_id not in (None, 0)),
            Relation(
                'mount_type', when=lambda source: source.mount_type_id not in (None, 0)
            ),
        ),
    ),
    build=convert_pet,
)


def convert_pet_class(source: PetClassORM) -> 'PetClass':
    return PetClass(
        id=source.id,
        is_variant_pet=source.is_variant_pet,
        is_dark_pet=source.is_dark_pet,
        is_shine_pet=source.is_shine_pet,
        is_rare_pet=source.is_rare_pet,
        is_breeding_pet=source.is_breeding_pet,
        is_fusion_pet=source.is_fusion_pet,
        evolution_chain=[
            ResourceRef.from_model(
                Pet, id=loaded_id(item, source, 'evolution_chain', 'id')
            )
            for item in ordered(
                source.evolution_chain,
                'evolution_chain_index',
                source,
                'evolution_chain',
            )
        ],
    )


register(
    PetClassORM,
    plan=ConversionPlan(
        relations=(
            Relation(
                'evolution_chain',
                ConversionPlan(fields=('id', 'evolution_chain_index')),
            ),
        )
    ),
    build=convert_pet_class,
)
