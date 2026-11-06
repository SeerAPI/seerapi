"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.element_type import (
    ElementType,
    ElementTypeORM,
    ElementTypeRelation,
    ElementTypeRelationORM,
    TypeCombination,
    TypeCombinationORM,
)

from ..plans import ConversionPlan, Relation
from ..registry import register
from ..state import convert_many, required


@register(
    ElementTypeRelationORM,
    ConversionPlan(fields=('target_id',)),
)
def convert_element_type_relation(
    source: ElementTypeRelationORM,
) -> 'ElementTypeRelation':
    return ElementTypeRelation(
        target_type=ResourceRef.from_model(
            ElementType, id=required(source.target_id, source, 'target_id')
        ),
        multiple=source.multiple,
    )


@register(
    ElementTypeORM,
    ConversionPlan(relations=(Relation('attack_relations'),)),
)
def convert_element_type(source: ElementTypeORM) -> 'ElementType':
    return ElementType(
        icon_path=source.icon_path,
        id=source.id,
        name=source.name,
        name_en=source.name_en,
        relations=convert_many(source.attack_relations, source, 'relations'),
    )


@register(
    TypeCombinationORM,
    ConversionPlan(fields=('primary_id', 'secondary_id')),
)
def convert_type_combination(source: TypeCombinationORM) -> 'TypeCombination':
    return TypeCombination(
        icon_path=source.icon_path,
        id=source.id,
        name=source.name,
        name_en=source.name_en,
        primary=ResourceRef.from_model(
            ElementType, id=required(source.primary_id, source, 'primary_id')
        ),
        secondary=ResourceRef.from_model(
            ElementType, id=required(source.secondary_id, source, 'secondary_id')
        )
        if source.secondary_id is not None
        else None,
    )
