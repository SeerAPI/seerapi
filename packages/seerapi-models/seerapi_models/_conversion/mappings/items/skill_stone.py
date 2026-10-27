"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.element_type import TypeCombination
from seerapi_models.items._common import Item
from seerapi_models.items.skill_stone import (
    SkillStone,
    SkillStoneCategory,
    SkillStoneCategoryORM,
    SkillStoneEffect,
    SkillStoneEffectORM,
    SkillStoneORM,
)

from ...plans import REFERENCE, ConversionPlan, Relation
from ...registry import register
from ...state import convert_many, loaded_id, required


@register(
    SkillStoneEffectORM,
    ConversionPlan(relations=(Relation('effect'),)),
)
def convert_skill_stone_effect(source: SkillStoneEffectORM) -> 'SkillStoneEffect':
    return SkillStoneEffect(
        inner_id=source.inner_id,
        prob=source.prob,
        effect=convert_many(source.effect, source, 'effect'),
    )


@register(
    SkillStoneORM,
    ConversionPlan(
        fields=('category_id', 'item_id'),
        relations=(Relation('effect'),),
    ),
)
def convert_skill_stone(source: SkillStoneORM) -> 'SkillStone':
    return SkillStone(
        id=source.id,
        name=source.name,
        rank=source.rank,
        power=source.power,
        max_pp=source.max_pp,
        accuracy=source.accuracy,
        category=ResourceRef.from_model(
            SkillStoneCategory, id=required(source.category_id, source, 'category_id')
        ),
        item=ResourceRef.from_model(
            Item, id=required(source.item_id, source, 'item_id')
        ),
        effect=convert_many(source.effect, source, 'effect'),
    )


@register(
    SkillStoneCategoryORM,
    ConversionPlan(
        fields=('type_id',),
        relations=(Relation('skill_stone', REFERENCE),),
    ),
)
def convert_skill_stone_category(source: SkillStoneCategoryORM) -> 'SkillStoneCategory':

    return SkillStoneCategory(
        id=source.id,
        name=source.name,
        skill_stone=[
            ResourceRef.from_model(
                SkillStone, id=loaded_id(item, source, 'skill_stone', 'id')
            )
            for item in source.skill_stone
        ],
        type=ResourceRef.from_model(
            TypeCombination, id=required(source.type_id, source, 'type_id')
        ),
    )
