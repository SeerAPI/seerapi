from abc import ABC
from functools import cached_property
from typing import TYPE_CHECKING, TypeAlias, cast

from sqlmodel import Session

from seerapi_models.items import ItemCategoryORM, ItemORM
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig
from solaris.typing import JSONObject
from solaris.utils import get_nested_value

if TYPE_CHECKING:
    from seer_config_parser.parsers.items_optimize.base_item import (
        BaseItemData,
        DataRoot,
    )
    from seer_config_parser.parsers.items_optimize.items_optimize_cat import (
        ItemsOptimizeCatConfig,
    )
    from seer_config_parser.parsers.items_tip import ItemsTipConfig, ItemTipItem


_ItemConfigType: TypeAlias = 'DataRoot[BaseItemData]'

# 与 assets-backend 开放的分类一致；NONO 和没有资源路由的分类不生成路径。
ITEM_ICON_CATEGORY_IDS = frozenset(
    {0, 1, 2, 3, 4, 5, 6, 10, 11, 12, 13, 14, 15, 17, 18, 23, 24, 25, 26, 27}
)


def _range() -> range:
    return range(27)


def _merge_max_value(max_value: int, item_data: _ItemConfigType) -> _ItemConfigType:
    for item in item_data['root']['items']:
        if 'max' not in item or item['max'] == 0:
            item['max'] = max_value

    return item_data


class BaseItemAnalyzer(BaseDataSourceAnalyzer, ABC):
    def __init__(self) -> None:
        super().__init__()
        if 'unity' not in self.data:
            return
        _range_ = _range()
        for cat in self.item_category_data['root']['cats']:
            if cat['id'] not in _range_:
                continue

            key = f'itemsOptimizeCatItems{cat["id"]}.json'
            item_data = self.get_category_items(cat['id'])
            self.data['unity'][key] = cast(
                JSONObject, _merge_max_value(cat['max'], item_data)
            )

    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        unity_paths = [f'itemsOptimizeCatItems{i}.json' for i in _range()]
        return DataImportConfig(
            unity_paths=('itemsTip.json', 'itemsOptimizeCat.json', *unity_paths),
        )

    @cached_property
    def item_category_data(self) -> 'ItemsOptimizeCatConfig':
        items_optimize_cat_config: 'ItemsOptimizeCatConfig' = self._get_data(
            'unity', 'itemsOptimizeCat.json'
        )
        return items_optimize_cat_config

    @cached_property
    def item_tip_data(self) -> dict[int, 'ItemTipItem']:
        items_tip_config: 'ItemsTipConfig' = self._get_data('unity', 'itemsTip.json')
        return {data['id']: data for data in items_tip_config['root']['item']}

    def get_category_items(self, category_id: int) -> _ItemConfigType:
        config: '_ItemConfigType' = self._get_data(
            'unity', f'itemsOptimizeCatItems{category_id}.json'
        )
        return config


class ItemAnalyzer(BaseItemAnalyzer):
    def analyze(self, session: Session) -> None:
        items: dict[int, ItemORM] = {}
        for category in self.item_category_data['root']['cats']:
            category_id = category['id']
            session.add(
                ItemCategoryORM(
                    id=category_id, name=category['name'], max=category['max']
                )
            )
            if category_id not in _range():
                continue
            for item in self.get_category_items(category_id)['root']['items']:
                items[item['id']] = ItemORM(
                    id=item['id'],
                    name=item['name'],
                    max=item['max'],
                    desc=get_nested_value(self.item_tip_data, [item['id'], 'des']),
                    category_id=item['cat_id'],
                )
                if item['cat_id'] not in ITEM_ICON_CATEGORY_IDS:
                    items[item['id']].icon_path = None
        session.add_all(items.values())
