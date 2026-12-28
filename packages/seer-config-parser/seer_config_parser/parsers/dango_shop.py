from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class DangoShopInfo(TypedDict):
    new_msglog_id: int
    price: int
    describe1: str
    describe2: str
    forever: int
    id: int
    limit: int
    quantity: int
    rewardinfo: str
    shop_type1: int
    shop_type2: int
    title: str
    userinfo: int
    value: int


class DangoShopConfig(TypedDict):
    data: list[DangoShopInfo]


class DangoShopParser(BaseParser[DangoShopConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'dangoShop.bytes'

    def parse(self, data: bytes) -> DangoShopConfig:
        reader = BytesReader(data)
        result: DangoShopConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid dangoShop row count')
        seen: set[int] = set()
        for _ in range(count):
            item: DangoShopInfo = {
                'new_msglog_id': reader.ReadSignedInt(),
                'price': reader.ReadSignedInt(),
                'describe1': reader.ReadUTFBytesWithLength(),
                'describe2': reader.ReadUTFBytesWithLength(),
                'forever': reader.ReadSignedInt(),
                'id': reader.ReadSignedInt(),
                'limit': reader.ReadSignedInt(),
                'quantity': reader.ReadSignedInt(),
                'rewardinfo': reader.ReadUTFBytesWithLength(),
                'shop_type1': reader.ReadSignedInt(),
                'shop_type2': reader.ReadSignedInt(),
                'title': reader.ReadUTFBytesWithLength(),
                'userinfo': reader.ReadSignedInt(),
                'value': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate dangoShop ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing dangoShop bytes')
        return result
