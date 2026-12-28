from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaFilterInfo(TypedDict):
    category: int
    entrys: str
    icon: str
    id: int
    mutual: str
    name: str


class SomuaFilterConfig(TypedDict):
    data: list[SomuaFilterInfo]


class SomuaFilterParser(BaseParser[SomuaFilterConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaFilterConfig.bytes'

    def parse(self, data: bytes) -> SomuaFilterConfig:
        reader = BytesReader(data)
        result: SomuaFilterConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaFilterConfig row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaFilterInfo = {
                'category': reader.ReadSignedInt(),
                'entrys': reader.ReadUTFBytesWithLength(),
                'icon': reader.ReadUTFBytesWithLength(),
                'id': reader.ReadSignedInt(),
                'mutual': reader.ReadUTFBytesWithLength(),
                'name': reader.ReadUTFBytesWithLength(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaFilterConfig ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaFilterConfig bytes')
        return result
