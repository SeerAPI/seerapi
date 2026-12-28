from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaShopInfo(TypedDict):
    new_msglog_id: int
    price: int
    describe1: str
    describe2: str
    forever: int
    id: int
    limit: int
    limit_type: int
    quantity: int
    rewardinfo: str
    shop_type1: int
    title: str
    userinfo: int
    value: int


class SomuaShopConfig(TypedDict):
    data: list[SomuaShopInfo]


class SomuaShopParser(BaseParser[SomuaShopConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaShopConfig.bytes'

    def parse(self, data: bytes) -> SomuaShopConfig:
        reader = BytesReader(data)
        result: SomuaShopConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaShopConfig row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaShopInfo = {
                'new_msglog_id': reader.ReadSignedInt(),
                'price': reader.ReadSignedInt(),
                'describe1': reader.ReadUTFBytesWithLength(),
                'describe2': reader.ReadUTFBytesWithLength(),
                'forever': reader.ReadSignedInt(),
                'id': reader.ReadSignedInt(),
                'limit': reader.ReadSignedInt(),
                'limit_type': reader.ReadSignedInt(),
                'quantity': reader.ReadSignedInt(),
                'rewardinfo': reader.ReadUTFBytesWithLength(),
                'shop_type1': reader.ReadSignedInt(),
                'title': reader.ReadUTFBytesWithLength(),
                'userinfo': reader.ReadSignedInt(),
                'value': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaShopConfig ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaShopConfig bytes')
        return result
