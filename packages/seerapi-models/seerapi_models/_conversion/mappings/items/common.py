"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.items._common import Item, ItemCategory, ItemCategoryORM, ItemORM

from ...plans import REFERENCE, ConversionPlan, Relation
from ...registry import register
from ...state import loaded_id, required


@register(
    ItemORM,
    ConversionPlan(fields=('category_id',)),
)
def convert_item(source: ItemORM) -> 'Item':
    return Item(
        id=source.id,
        name=source.name,
        desc=source.desc,
        max=source.max,
        category=ResourceRef.from_model(
            ItemCategory, id=required(source.category_id, source, 'category_id')
        ),
    )


@register(
    ItemCategoryORM,
    ConversionPlan(relations=(Relation('item', REFERENCE),)),
)
def convert_item_category(source: ItemCategoryORM) -> 'ItemCategory':
    return ItemCategory(
        id=source.id,
        name=source.name,
        max=source.max,
        item=[
            ResourceRef.from_model(Item, id=loaded_id(item, source, 'item', 'id'))
            for item in source.item
        ],
    )
