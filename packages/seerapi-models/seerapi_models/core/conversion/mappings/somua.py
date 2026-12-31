"""苏摩系统 API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.items import Item
from seerapi_models.pet.pet import Pet
from seerapi_models.somua import (
    Somua,
    SomuaAbility,
    SomuaAbilityORM,
    SomuaAbilityTag,
    SomuaAbilityTagORM,
    SomuaAchievement,
    SomuaAchievementORM,
    SomuaAchievementType,
    SomuaAchievementTypeORM,
    SomuaAction,
    SomuaActionORM,
    SomuaAttributeLevels,
    SomuaAttributeTier,
    SomuaAttributeTierORM,
    SomuaBattleStats,
    SomuaCombatStyle,
    SomuaCombatStyleORM,
    SomuaGene,
    SomuaGeneORM,
    SomuaNature,
    SomuaNatureORM,
    SomuaORM,
    SomuaPartSlot,
    SomuaRanking,
    SomuaRankingORM,
    SomuaSoulmark,
    SomuaSoulmarkORM,
    SomuaStatusEffect,
    SomuaStatusEffectORM,
)

from ..plans import ConversionPlan, Relation
from ..registry import register
from ..state import APIConversionError, convert_model, loaded_id, ordered, required

register(SomuaAttributeTierORM, SomuaAttributeTier)
register(SomuaStatusEffectORM, SomuaStatusEffect)
register(SomuaRankingORM, SomuaRanking)
register(SomuaCombatStyleORM, SomuaCombatStyle)
register(SomuaAbilityTagORM, SomuaAbilityTag)
register(SomuaAchievementTypeORM, SomuaAchievementType)


def convert_somua_achievement(source: SomuaAchievementORM) -> SomuaAchievement:
    return SomuaAchievement(
        id=source.id,
        name=source.name,
        desc=source.desc,
        condition=source.condition,
        icon_path=source.icon_path,
        type=convert_model(source.type, source, 'type'),
    )


register(
    SomuaAchievementORM,
    plan=ConversionPlan(relations=(Relation('type'),)),
    build=convert_somua_achievement,
)


def convert_somua_gene(source: SomuaGeneORM) -> SomuaGene:
    return SomuaGene(
        id=source.id,
        name=source.name,
        rarity=source.rarity,
        sort=source.sort,
        food_item=ResourceRef.from_model(
            Item, id=required(source.food_item_id, source, 'food_item_id')
        )
        if source.food_item_id is not None
        else None,
    )


register(
    SomuaGeneORM,
    plan=ConversionPlan(fields=('food_item_id',)),
    build=convert_somua_gene,
)


def convert_somua_nature(source: SomuaNatureORM) -> SomuaNature:
    return SomuaNature(
        id=source.id,
        name=source.name,
        desc=source.desc,
        primary_boost=source.primary_boost,
        secondary_boost=source.secondary_boost,
        attribute_levels=SomuaAttributeLevels(
            attack=source.attack_level,
            defense=source.defense_level,
            health=source.health_level,
            critical=source.critical_level,
            speed=source.speed_level,
        ),
        battle_stats=SomuaBattleStats(
            attack=source.attack,
            health=source.health,
            defense_ratio=source.defense_ratio,
            critical_chance=source.critical_chance,
            speed=source.speed,
            knock_ratio=source.knock_ratio,
            critical_damage_ratio=source.critical_damage_ratio,
            attack_ratio=source.attack_ratio,
        ),
    )


register(
    SomuaNatureORM,
    plan=ConversionPlan(
        fields=(
            'attack_level',
            'defense_level',
            'health_level',
            'critical_level',
            'speed_level',
            'attack',
            'health',
            'defense_ratio',
            'critical_chance',
            'speed',
            'knock_ratio',
            'critical_damage_ratio',
            'attack_ratio',
        )
    ),
    build=convert_somua_nature,
)


def convert_somua_soulmark(source: SomuaSoulmarkORM) -> SomuaSoulmark:
    return SomuaSoulmark(
        id=source.id,
        name=source.name,
        desc=source.desc,
        is_sp=source.is_sp,
        params=list(source.params),
        combat_style=convert_model(source.combat_style, source, 'combat_style')
        if source.combat_style_id is not None
        else None,
        somua=ResourceRef.from_model(
            Somua, id=required(source.somua_id, source, 'somua_id')
        ),
    )


register(
    SomuaSoulmarkORM,
    plan=ConversionPlan(
        fields=('somua_id', 'combat_style_id'),
        relations=(Relation('combat_style'),),
    ),
    build=convert_somua_soulmark,
)


def convert_somua_ability(source: SomuaAbilityORM) -> SomuaAbility:
    tags = [
        convert_model(link.tag, source, f'tag_links[{index}].tag')
        for index, link in enumerate(
            ordered(source.tag_links, 'tag_id', source, 'tag_links')
        )
    ]
    return SomuaAbility(
        id=source.id,
        name=source.name,
        desc=source.desc,
        kind=source.kind,
        rarity=source.rarity,
        params=list(source.params),
        tags=tags,
    )


register(
    SomuaAbilityORM,
    plan=ConversionPlan(
        relations=(
            Relation(
                'tag_links',
                ConversionPlan(fields=('tag_id',), relations=(Relation('tag'),)),
            ),
        )
    ),
    build=convert_somua_ability,
)


def convert_somua(source: SomuaORM) -> Somua:
    normal_soulmark_id: int | None = None
    sp_soulmark_id: int | None = None
    for sm in source.soulmarks:
        if sm.is_sp:
            sp_soulmark_id = sm.id
        else:
            normal_soulmark_id = sm.id
    if normal_soulmark_id is None:
        raise APIConversionError(source, 'soulmarks', '缺少普通魂印关联')
    if sp_soulmark_id is None:
        raise APIConversionError(source, 'soulmarks', '缺少真·魂印关联')

    return Somua(
        id=source.id,
        name=source.name,
        desc=source.desc,
        resource_id=source.resource_id,
        icon_path=source.icon_path,
        season=source.season,
        main_attribute=source.main_attribute,
        available_parts=[SomuaPartSlot(part) for part in source.available_parts],
        pet=ResourceRef.from_model(Pet, id=required(source.pet_id, source, 'pet_id'))
        if source.pet_id is not None
        else None,
        soulmark=ResourceRef.from_model(SomuaSoulmark, id=normal_soulmark_id),
        sp_soulmark=ResourceRef.from_model(SomuaSoulmark, id=sp_soulmark_id),
        nature_pool=[
            ResourceRef.from_model(
                SomuaNature,
                id=loaded_id(link, source, 'nature_links', 'nature_id'),
            )
            for link in ordered(source.nature_links, 'position', source, 'nature_links')
        ],
        ability_pool=[
            ResourceRef.from_model(
                SomuaAbility,
                id=loaded_id(link, source, 'ability_links', 'ability_id'),
            )
            for link in ordered(
                source.ability_links, 'position', source, 'ability_links'
            )
        ],
        sp_ability_pool=[
            ResourceRef.from_model(
                SomuaAbility,
                id=loaded_id(link, source, 'sp_ability_links', 'ability_id'),
            )
            for link in ordered(
                source.sp_ability_links, 'position', source, 'sp_ability_links'
            )
        ],
    )


register(
    SomuaORM,
    plan=ConversionPlan(
        fields=('pet_id',),
        relations=(
            Relation('soulmarks', ConversionPlan(fields=('id', 'is_sp'))),
            Relation('nature_links', ConversionPlan(fields=('position', 'nature_id'))),
            Relation(
                'ability_links', ConversionPlan(fields=('position', 'ability_id'))
            ),
            Relation(
                'sp_ability_links', ConversionPlan(fields=('position', 'ability_id'))
            ),
        ),
    ),
    build=convert_somua,
)


def convert_somua_action(source: SomuaActionORM) -> SomuaAction:
    somuas = [
        ResourceRef.from_model(
            Somua,
            id=loaded_id(link, source, 'somua_links', 'somua_id'),
        )
        for link in ordered(source.somua_links, 'position', source, 'somua_links')
    ]
    return SomuaAction(
        id=source.id,
        trigger_type=source.trigger_type,
        expression=source.expression,
        text=source.text,
        somuas=somuas or None,
        target_somua=ResourceRef.from_model(
            Somua,
            id=required(source.target_somua_id, source, 'target_somua_id'),
        )
        if source.target_somua_id is not None
        else None,
    )


register(
    SomuaActionORM,
    plan=ConversionPlan(
        fields=('target_somua_id',),
        relations=(
            Relation('somua_links', ConversionPlan(fields=('position', 'somua_id'))),
        ),
    ),
    build=convert_somua_action,
)
