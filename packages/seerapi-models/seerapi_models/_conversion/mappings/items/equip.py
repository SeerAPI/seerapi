"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.items._common import Item
from seerapi_models.items.equip import (
    Equip,
    EquipBonus,
    EquipBonusORM,
    EquipEffectiveOccasion,
    EquipEffectiveOccasionORM,
    EquipORM,
    EquipType,
    EquipTypeORM,
    OtherAttribute,
    PkAttribute,
    Suit,
    SuitBonus,
    SuitBonusORM,
    SuitORM,
)
from seerapi_models.pet.pet import Pet

from ...plans import REFERENCE, ConversionPlan, Relation
from ...registry import register
from ...state import (
    convert_model,
    convert_optional,
    loaded_id,
    required,
)


@register(
    EquipBonusORM,
    ConversionPlan(
        fields=('hit_rate', 'dodge_rate', 'crit_rate'),
        relations=(
            Relation('attribute'),
            Relation('effect_in_use'),
        ),
    ),
)
def convert_equip_bonus(source: EquipBonusORM) -> 'EquipBonus':
    return EquipBonus(
        newse_id=source.newse_id,
        eid_effect=convert_model(source.effect_in_use, source, 'eid_effect')
        if source.effect_in_use_id is not None
        else None,
        desc=source.desc,
        attribute=convert_optional(source.attribute, source, 'attribute'),
        other_attribute=convert_equip_bonus_other_attribute(source),
    )


def convert_equip_bonus_other_attribute(source: EquipBonusORM) -> OtherAttribute | None:
    if not any(
        value is not None and value != 0
        for value in (source.hit_rate, source.dodge_rate, source.crit_rate)
    ):
        return None
    return OtherAttribute(
        hit_rate=required(source.hit_rate, source, 'other_attribute.hit_rate'),
        dodge_rate=required(source.dodge_rate, source, 'other_attribute.dodge_rate'),
        crit_rate=required(source.crit_rate, source, 'other_attribute.crit_rate'),
    )


@register(
    SuitBonusORM,
    ConversionPlan(
        relations=(
            Relation('effective_pets', REFERENCE),
            Relation('attribute'),
            Relation('effect_in_use'),
        ),
    ),
)
def convert_suit_bonus(source: SuitBonusORM) -> 'SuitBonus':

    return SuitBonus(
        newse_id=source.newse_id,
        eid_effect=convert_model(source.effect_in_use, source, 'eid_effect')
        if source.effect_in_use_id is not None
        else None,
        id=source.id,
        desc=source.desc,
        effective_pets=[
            ResourceRef.from_model(
                Pet, id=loaded_id(item, source, 'effective_pets', 'id')
            )
            for item in source.effective_pets
        ]
        or None,
        attribute=convert_optional(source.attribute, source, 'attribute'),
    )


@register(
    SuitORM,
    ConversionPlan(
        relations=(
            Relation('equips', REFERENCE),
            Relation('bonus'),
        ),
    ),
)
def convert_suit(source: SuitORM) -> 'Suit':
    return Suit(
        id=source.id,
        name=source.name,
        transform=source.transform,
        tran_speed=source.tran_speed,
        suit_desc=source.suit_desc,
        equips=[
            ResourceRef.from_model(Equip, id=loaded_id(item, source, 'equips', 'id'))
            for item in source.equips
        ],
        bonus=convert_optional(source.bonus, source, 'bonus'),
    )


@register(
    EquipORM,
    ConversionPlan(
        fields=(
            'occasion_id',
            'suit_id',
            'part_type_id',
            'pk_hp',
            'pk_atk',
            'pk_fire_range',
        ),
        relations=(Relation('bonus'),),
    ),
)
def convert_equip(source: EquipORM) -> 'Equip':
    return Equip(
        id=source.id,
        name=source.name,
        speed=source.speed,
        x_position=source.x_position,
        y_position=source.y_position,
        item=ResourceRef.from_model(Item, id=required(source.id, source, 'id')),
        bonus=convert_model(source.bonus, source, 'bonus')
        if source.bonus_id is not None
        else None,
        occasion=ResourceRef.from_model(
            EquipEffectiveOccasion,
            id=required(source.occasion_id, source, 'occasion_id'),
        )
        if source.occasion_id is not None
        else None,
        suit=ResourceRef.from_model(
            Suit, id=required(source.suit_id, source, 'suit_id')
        )
        if source.suit_id is not None
        else None,
        part_type=ResourceRef.from_model(
            EquipType, id=required(source.part_type_id, source, 'part_type_id')
        ),
        pk_attribute=convert_equip_pk_attribute(source),
    )


def convert_equip_pk_attribute(source: EquipORM) -> PkAttribute | None:
    if not any(
        value is not None and value != 0
        for value in (source.pk_hp, source.pk_atk, source.pk_fire_range)
    ):
        return None
    return PkAttribute(
        pk_hp=required(source.pk_hp, source, 'pk_attribute.pk_hp'),
        pk_atk=required(source.pk_atk, source, 'pk_attribute.pk_atk'),
        pk_fire_range=required(
            source.pk_fire_range, source, 'pk_attribute.pk_fire_range'
        ),
    )


@register(
    EquipTypeORM,
    ConversionPlan(relations=(Relation('equip', REFERENCE),)),
)
def convert_equip_type(source: EquipTypeORM) -> 'EquipType':
    return EquipType(
        id=source.id,
        name=source.name,
        equip=[
            ResourceRef.from_model(Equip, id=loaded_id(item, source, 'equip', 'id'))
            for item in source.equip
        ],
    )


@register(
    EquipEffectiveOccasionORM,
    ConversionPlan(relations=(Relation('equip', REFERENCE),)),
)
def convert_equip_effective_occasion(
    source: EquipEffectiveOccasionORM,
) -> 'EquipEffectiveOccasion':
    return EquipEffectiveOccasion(
        id=source.id,
        description=source.description,
        equip=[
            ResourceRef.from_model(Equip, id=loaded_id(item, source, 'equip', 'id'))
            for item in source.equip
        ],
    )
