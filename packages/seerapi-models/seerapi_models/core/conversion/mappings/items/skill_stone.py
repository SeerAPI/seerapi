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

from ...plans import ConversionPlan, Relation
from ...registry import register
from ...state import convert_many, convert_model, required


def convert_skill_stone_effect(source: SkillStoneEffectORM) -> 'SkillStoneEffect':
    return SkillStoneEffect(
        inner_id=source.inner_id,
        prob=source.prob,
        effects=convert_many(source.effects, source, 'effects'),
    )


register(
    SkillStoneEffectORM,
    plan=ConversionPlan(relations=(Relation('effects'),)),
    build=convert_skill_stone_effect,
)


def convert_skill_stone(source: SkillStoneORM) -> 'SkillStone':
    return SkillStone(
        item_id=source.item_id,
        icon_path=source.icon_path,
        swf_icon_path=source.swf_icon_path,
        id=source.id,
        name=source.name,
        rank=source.rank,
        power=source.power,
        max_pp=source.max_pp,
        accuracy=source.accuracy,
        category=convert_model(source.category, source, 'category'),
        item=ResourceRef.from_model(
            Item, id=required(source.item_id, source, 'item_id')
        ),
        effects=convert_many(source.effects, source, 'effects'),
    )


register(
    SkillStoneORM,
    plan=ConversionPlan(
        fields=('category_id', 'item_id'),
        relations=(Relation('category'), Relation('effects')),
    ),
    build=convert_skill_stone,
)


def convert_skill_stone_category(source: SkillStoneCategoryORM) -> 'SkillStoneCategory':

    return SkillStoneCategory(
        id=source.id,
        name=source.name,
        type=ResourceRef.from_model(
            TypeCombination, id=required(source.type_id, source, 'type_id')
        ),
    )


register(
    SkillStoneCategoryORM,
    plan=ConversionPlan(fields=('type_id',)),
    build=convert_skill_stone_category,
)
