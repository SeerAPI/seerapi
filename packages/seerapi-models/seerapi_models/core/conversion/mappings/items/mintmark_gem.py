"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.items._common import Item
from seerapi_models.items.mintmark_gem import (
    Gem,
    GemCategory,
    GemCategoryORM,
    GemGen1,
    GemGen1PartORM,
    GemGen2,
    GemGen2PartORM,
    GemORM,
)

from ...plans import REFERENCE, Branch, ConversionPlan, Relation
from ...registry import register
from ...state import (
    APIConversionError,
    convert_many,
    loaded_id,
    required,
)

GEM_PLAN = ConversionPlan(
    fields=('next_level_gem_id',),
    relations=(
        Relation('category', ConversionPlan(fields=('id', 'generation_id'))),
        Relation('prev_level_gem', REFERENCE),
        Relation('skill_effects_in_use'),
    ),
    branches=(
        Branch(
            lambda source: (
                source.category is not None and source.category.generation_id == 1
            ),
            ConversionPlan(
                relations=(
                    Relation(
                        'gen1_part',
                        ConversionPlan(
                            fields=(
                                'id',
                                'inlay_rate',
                                'equivalent_level1_count',
                                'fail_compensate_level_start',
                                'fail_compensate_level_end',
                            )
                        ),
                        required=True,
                    ),
                )
            ),
        ),
        Branch(
            lambda source: (
                source.category is not None and source.category.generation_id == 2
            ),
            ConversionPlan(
                relations=(
                    Relation(
                        'gen2_part',
                        ConversionPlan(fields=('id', 'upgrade_cost')),
                        required=True,
                    ),
                )
            ),
        ),
    ),
)


def convert_gem(source: GemORM) -> Gem:
    generation_id = source.category.generation_id
    previous = (
        ResourceRef.from_model(
            Gem, id=loaded_id(source.prev_level_gem, source, 'prev_level_gem')
        )
        if source.prev_level_gem is not None
        else None
    )
    following = (
        ResourceRef.from_model(
            Gem, id=required(source.next_level_gem_id, source, 'next_level_gem_id')
        )
        if source.next_level_gem_id is not None
        else None
    )
    effects = convert_many(source.skill_effects_in_use, source, 'skill_effects_in_use')
    if generation_id == 1:
        part = required(source.gen1_part, source, 'gen1_part')
        return Gem(
            icon_path=source.icon_path,
            swf_icon_path=source.swf_icon_path,
            category_id=source.category_id,
            id=source.id,
            name=source.name,
            level=source.level,
            generation_id=generation_id,
            category=ResourceRef.from_model(
                GemCategory, id=required(source.category_id, source, 'category_id')
            ),
            item=ResourceRef.from_model(Item, id=required(source.id, source, 'id')),
            effects=effects,
            prev_level_gem=previous,
            next_level_gem=following,
            inlay_rate=part.inlay_rate,
            equivalent_level1_count=part.equivalent_level1_count,
            fail_compensate_range=(
                part.fail_compensate_level_start,
                part.fail_compensate_level_end,
            ),
        )
    if generation_id == 2:
        second = required(source.gen2_part, source, 'gen2_part')
        return Gem(
            icon_path=source.icon_path,
            swf_icon_path=source.swf_icon_path,
            category_id=source.category_id,
            id=source.id,
            name=source.name,
            level=source.level,
            generation_id=generation_id,
            category=ResourceRef.from_model(
                GemCategory, id=required(source.category_id, source, 'category_id')
            ),
            item=ResourceRef.from_model(Item, id=required(source.id, source, 'id')),
            effects=effects,
            prev_level_gem=previous,
            next_level_gem=following,
            upgrade_cost=second.upgrade_cost,
        )
    raise APIConversionError(
        source,
        'category.generation_id',
        f'不支持的宝石世代：{generation_id}',
    )


register(GemORM, plan=GEM_PLAN, build=convert_gem)


GEM_COMMON_PLAN = ConversionPlan(
    fields=(
        'id',
        'name',
        'level',
        'category_id',
        'next_level_gem_id',
        'icon_path',
        'swf_icon_path',
    ),
    relations=GEM_PLAN.relations,
)


def gem_parent(source: GemGen1PartORM | GemGen2PartORM, generation: int) -> GemORM:
    parent = required(source.gem, source, 'gem')
    if parent.category.generation_id != generation:
        raise APIConversionError(
            source, 'gem.category.generation_id', '宝石世代与分表不匹配'
        )
    return parent


def convert_gem_gen1(source: GemGen1PartORM) -> GemGen1:
    parent = gem_parent(source, 1)
    return GemGen1(
        icon_path=parent.icon_path,
        swf_icon_path=parent.swf_icon_path,
        category_id=parent.category_id,
        id=source.id,
        name=parent.name,
        level=parent.level,
        generation_id=parent.category.generation_id,
        category=ResourceRef.from_model(GemCategory, id=parent.category_id),
        item=ResourceRef.from_model(Item, id=parent.id),
        effects=convert_many(
            parent.skill_effects_in_use, source, 'gem.skill_effects_in_use'
        ),
        prev_level_gem=ResourceRef.from_model(Gem, id=parent.prev_level_gem.id)
        if parent.prev_level_gem is not None
        else None,
        next_level_gem=ResourceRef.from_model(Gem, id=parent.next_level_gem_id)
        if parent.next_level_gem_id is not None
        else None,
        inlay_rate=source.inlay_rate,
        equivalent_level1_count=source.equivalent_level1_count,
        fail_compensate_range=(
            source.fail_compensate_level_start,
            source.fail_compensate_level_end,
        ),
    )


register(
    GemGen1PartORM,
    plan=ConversionPlan(
        fields=('fail_compensate_level_start', 'fail_compensate_level_end'),
        relations=(Relation('gem', GEM_COMMON_PLAN, required=True),),
    ),
    build=convert_gem_gen1,
)


def convert_gem_gen2(source: GemGen2PartORM) -> GemGen2:
    parent = gem_parent(source, 2)
    return GemGen2(
        icon_path=parent.icon_path,
        swf_icon_path=parent.swf_icon_path,
        category_id=parent.category_id,
        id=source.id,
        name=parent.name,
        level=parent.level,
        generation_id=parent.category.generation_id,
        category=ResourceRef.from_model(GemCategory, id=parent.category_id),
        item=ResourceRef.from_model(Item, id=parent.id),
        effects=convert_many(
            parent.skill_effects_in_use, source, 'gem.skill_effects_in_use'
        ),
        prev_level_gem=ResourceRef.from_model(Gem, id=parent.prev_level_gem.id)
        if parent.prev_level_gem is not None
        else None,
        next_level_gem=ResourceRef.from_model(Gem, id=parent.next_level_gem_id)
        if parent.next_level_gem_id is not None
        else None,
        upgrade_cost=source.upgrade_cost,
    )


register(
    GemGen2PartORM,
    plan=ConversionPlan(relations=(Relation('gem', GEM_COMMON_PLAN, required=True),)),
    build=convert_gem_gen2,
)


def convert_gem_category(source: GemCategoryORM) -> 'GemCategory':
    return GemCategory(
        id=source.id,
        name=source.name,
        generation_id=source.generation_id,
        gems=[
            ResourceRef.from_model(Gem, id=loaded_id(item, source, 'gems', 'id'))
            for item in source.gems
        ],
    )


register(
    GemCategoryORM,
    plan=ConversionPlan(relations=(Relation('gems', REFERENCE),)),
    build=convert_gem_category,
)
