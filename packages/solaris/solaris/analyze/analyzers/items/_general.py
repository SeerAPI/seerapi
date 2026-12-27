from abc import ABC
from collections.abc import Iterable
from functools import cached_property
from typing import TYPE_CHECKING, TypeAlias, cast

from sqlmodel import Session

from seerapi_models.items import ItemCategoryORM, ItemORM
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig
from solaris.analyze.bulk_sqlite import build_record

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
    items = item_data['root']['items']
    needs_update = any('max' not in item or item['max'] == 0 for item in items)
    if not needs_update:
        return item_data
    merged_items = [
        {**item, 'max': max_value} if ('max' not in item or item['max'] == 0) else item
        for item in items
    ]
    return cast(
        _ItemConfigType,
        {**item_data, 'root': {**item_data['root'], 'items': merged_items}},
    )


def _item_priority_key(
    category_id: int, item: 'BaseItemData'
) -> tuple[bool, int, int, str, int]:
    """跨分类或同分类出现重复物品 ID 时，优先保留与所在分类一致的权威条目。"""
    return (
        item['cat_id'] == category_id,
        item['cat_id'],
        category_id,
        item['name'],
        item['max'],
    )


class BaseItemAnalyzer(BaseDataSourceAnalyzer, ABC):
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
    def _category_max_map(self) -> dict[int, int]:
        return {
            cat['id']: cat['max']
            for cat in sorted(
                self.item_category_data['root']['cats'],
                key=lambda item: item['id'],
            )
            if cat['id'] in _range()
        }

    @cached_property
    def _merged_category_items(self) -> dict[int, _ItemConfigType]:
        return {}

    @cached_property
    def item_tip_data(self) -> dict[int, 'ItemTipItem']:
        items_tip_config: 'ItemsTipConfig' = self._get_data('unity', 'itemsTip.json')
        return {data['id']: data for data in items_tip_config['root']['item']}

    def get_category_items(self, category_id: int) -> _ItemConfigType:
        if category_id in self._merged_category_items:
            return self._merged_category_items[category_id]
        config: '_ItemConfigType' = self._get_data(
            'unity', f'itemsOptimizeCatItems{category_id}.json'
        )
        max_value = self._category_max_map.get(category_id)
        if max_value is not None:
            config = _merge_max_value(max_value, config)
        self._merged_category_items[category_id] = config
        return config

    def collect_items(
        self, category_ids: Iterable[int] | None = None
    ) -> dict[int, 'BaseItemData']:
        """按统一且与输入顺序无关的优先级合并指定分类的物品数据。"""
        if category_ids is None:
            target_ids = sorted(
                {
                    cat['id']
                    for cat in self.item_category_data['root']['cats']
                    if cat['id'] in _range()
                }
            )
        else:
            target_ids = sorted(set(category_ids))

        selected: dict[int, tuple[int, 'BaseItemData']] = {}
        for category_id in target_ids:
            for item in self.get_category_items(category_id)['root']['items']:
                item_id = item['id']
                current = selected.get(item_id)
                if current is None or _item_priority_key(
                    category_id, item
                ) > _item_priority_key(*current):
                    selected[item_id] = (category_id, item)
        return {item_id: item for item_id, (_, item) in selected.items()}


class ItemAnalyzer(BaseItemAnalyzer):
    def analyze(self, session: Session) -> None:
        for category in sorted(
            self.item_category_data['root']['cats'],
            key=lambda item: item['id'],
        ):
            session.add(
                build_record(
                    session,
                    ItemCategoryORM,
                    id=category['id'],
                    name=category['name'],
                    max=category['max'],
                )
            )
        for item_id, item in self.collect_items().items():
            tip = self.item_tip_data.get(item_id)
            record = build_record(
                session,
                ItemORM,
                id=item_id,
                name=item['name'],
                max=item['max'],
                desc=tip['des'] if tip else None,
                category_id=item['cat_id'],
            )
            if item['cat_id'] not in ITEM_ICON_CATEGORY_IDS:
                record.icon_path = None
            session.add(record)
