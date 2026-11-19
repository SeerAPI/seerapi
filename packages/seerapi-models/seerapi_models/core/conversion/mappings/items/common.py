"""API 映射与转换契约。"""

from seerapi_models.items._common import Item, ItemCategory, ItemCategoryORM, ItemORM

from ...plans import ConversionPlan, Relation
from ...registry import register
from ...state import convert_model


def convert_item(source: ItemORM) -> 'Item':
    return Item(
        category_id=source.category_id,
        icon_path=source.icon_path,
        id=source.id,
        name=source.name,
        desc=source.desc,
        max=source.max,
        category=convert_model(source.category, source, 'category'),
    )


register(
    ItemORM, plan=ConversionPlan(relations=(Relation('category'),)), build=convert_item
)


register(ItemCategoryORM, ItemCategory)
