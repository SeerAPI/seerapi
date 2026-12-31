from functools import cached_property
from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.pet.pet_skin import (
    PetSkinCardShopStatus,
    PetSkinCategoryORM,
    PetSkinORM,
    PetSkinSeriesORM,
    PetSkinSeriesSubTypeORM,
)

from ._general import BasePetAnalyzer

if TYPE_CHECKING:
    from seer_config_parser.parsers.monsters import MonstersConfig
    from seer_config_parser.parsers.pet_skin import _SkinItem
    from seer_config_parser.parsers.skin_shop import SkinShopItem

SKIN_RESOURCE_ID_OFFSET = 1400000
SUBTYPE_ID_STRIDE = 1000
_PERMANENT_SHOP_TABS = (1, 2, 7)
_LIMITED_RETURN_SHOP_TAB = 3
_CARD_SHOP_STATUS_PRIORITY = {
    PetSkinCardShopStatus.permanent: 0,
    PetSkinCardShopStatus.limited_return: 1,
    PetSkinCardShopStatus.unlisted: 2,
}


def _resolve_card_shop_status(shop: 'SkinShopItem') -> PetSkinCardShopStatus:
    show = shop.get('show') or ()
    show_tab = show[0] if show else 0
    # 有钻石直售价的记录归属直售页签而非礼卡页签。
    if show_tab in _PERMANENT_SHOP_TABS and not shop.get('diamond_price'):
        return PetSkinCardShopStatus.permanent
    if show_tab == _LIMITED_RETURN_SHOP_TAB:
        return PetSkinCardShopStatus.limited_return
    return PetSkinCardShopStatus.unlisted


class PetSkinAnalyzer(BasePetAnalyzer):
    def analyze(self, session: Session) -> None:
        self._add_series(session)
        categories: set[int] = set()
        for skin_id, item in self.pet_skin_data.items():
            category_id = item.get('type', 0)
            if category_id not in categories:
                session.add(PetSkinCategoryORM(id=category_id))
                categories.add(category_id)
            skin = self._create_skin(skin_id, item)
            self._apply_shop_prices(skin)
            self._apply_skinhouse_prices(skin)
            session.add(skin)

    def _add_series(self, session: Session) -> None:
        for series_id, item in self.pet_skin_reward_data.items():
            session.add(PetSkinSeriesORM(id=series_id, name=item['name']))
            if item['subtypename']:
                for index, name in enumerate(item['subtypename'].split('_'), start=1):
                    session.add(
                        PetSkinSeriesSubTypeORM(
                            id=series_id * SUBTYPE_ID_STRIDE + index,
                            name=name,
                            series_id=series_id,
                        )
                    )

    @cached_property
    def subtype_ids(self) -> dict[tuple[int, str], int]:
        # 年份等子类型名称可跨系列重复，查询和生成 ID 都必须包含系列身份。
        return {
            (series_id, name): series_id * SUBTYPE_ID_STRIDE + index
            for series_id, item in self.pet_skin_reward_data.items()
            if item['subtypename']
            for index, name in enumerate(item['subtypename'].split('_'), start=1)
        }

    @cached_property
    def resource_ids(self) -> dict[int, int]:
        # 皮肤美术资源也存于 monsters；精灵专用的 pet_origin_data 已过滤这些记录。
        monsters_config: 'MonstersConfig' = self._get_data('unity', 'monsters.json')
        return {
            item['id']: item['real_id']
            for item in monsters_config['monsters']['monster']
            if item['id'] >= SKIN_RESOURCE_ID_OFFSET and item['real_id']
        }

    def _create_skin(self, skin_id: int, item: '_SkinItem') -> PetSkinORM:
        series_id = item['skin_kind'][0]['skin_type'] or None
        subtype_name = str(item['skin_kind'][0]['year'])
        default_resource_id = SKIN_RESOURCE_ID_OFFSET + skin_id
        resource_id = self.resource_ids.get(default_resource_id, default_resource_id)
        return PetSkinORM(
            id=skin_id,
            name=item['name'],
            pet_id=item['mon_id'],
            category_id=item.get('type', 0),
            resource_id=resource_id,
            enemy_resource_id=self.pet_left_and_right_data.get(resource_id),
            series_id=series_id,
            sub_type_id=self.subtype_ids.get((series_id, subtype_name))
            if series_id is not None
            else None,
        )

    def _apply_shop_prices(self, skin: PetSkinORM) -> None:
        shops = self.skin_shop_data.get(skin.id, ())
        gachas = self.skin_store_gacha_data.get(skin.id, ())
        # 商城和抽取渠道（含同渠道多条配置）统一采用较低的有效价格；商城的 0 表示未配置售价。
        card_offers = [
            (
                card_price,
                _resolve_card_shop_status(shop),
                original_price if original_price > card_price else None,
            )
            for shop in shops
            if (card_price := shop.get('card_price'))
            for original_price in (shop.get('original_price') or 0,)
        ]
        if card_offers:
            card_price, card_shop_status, original_card_price = min(
                card_offers,
                key=lambda offer: (
                    offer[0],
                    _CARD_SHOP_STATUS_PRIORITY[offer[1]],
                    offer[2] is None,
                    offer[2] or 0,
                ),
            )
            skin.card_price = card_price
            skin.card_shop_status = card_shop_status
            skin.original_card_price = original_card_price
        else:
            skin.card_price = None
            skin.card_shop_status = None
            skin.original_card_price = None
        diamond_prices = [
            *(price for shop in shops if (price := shop.get('diamond_price'))),
            *(
                price
                for gacha in gachas
                if (price := gacha.get('diamondprice')) is not None
            ),
        ]
        skin.diamond_price = min(diamond_prices, default=None)

    def _apply_skinhouse_prices(self, skin: PetSkinORM) -> None:
        pool = self.skin_store_pool_data.get(skin.id)
        if pool is None:
            return
        skin.skinhouse_price = pool['dis_num']
        if pool['cos_num'] < pool['dis_num']:
            skin.discounted_skinhouse_price = pool['cos_num']
        skin.ticket_num = pool['ticket_num']
