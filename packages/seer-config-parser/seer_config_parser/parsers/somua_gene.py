from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaGeneInfo(TypedDict):
    foodid: int
    gene: str
    id: int
    rarity: int
    shop_id: int
    skinbaby: str
    skinteen: str
    sort: int


class SomuaGeneConfig(TypedDict):
    data: list[SomuaGeneInfo]


class SomuaGeneParser(BaseParser[SomuaGeneConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaGeneConfig.bytes'

    def parse(self, data: bytes) -> SomuaGeneConfig:
        reader = BytesReader(data)
        result: SomuaGeneConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaGeneConfig row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaGeneInfo = {
                'foodid': reader.ReadSignedInt(),
                'gene': reader.ReadUTFBytesWithLength(),
                'id': reader.ReadSignedInt(),
                'rarity': reader.ReadSignedInt(),
                'shop_id': reader.ReadSignedInt(),
                'skinbaby': reader.ReadUTFBytesWithLength(),
                'skinteen': reader.ReadUTFBytesWithLength(),
                'sort': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaGeneConfig ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaGeneConfig bytes')
        return result
