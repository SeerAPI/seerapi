from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaEntryInfo(TypedDict):
    desc: str
    id: int
    name: str
    rarity: int
    type: int
    value1: int
    value2: int
    value3: int
    value4: int
    value5: int
    value6: int


class SomuaEntryConfig(TypedDict):
    data: list[SomuaEntryInfo]


class SomuaEntryParser(BaseParser[SomuaEntryConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaEntryConfig.bytes'

    def parse(self, data: bytes) -> SomuaEntryConfig:
        reader = BytesReader(data)
        result: SomuaEntryConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaEntryConfig row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaEntryInfo = {
                'desc': reader.ReadUTFBytesWithLength(),
                'id': reader.ReadSignedInt(),
                'name': reader.ReadUTFBytesWithLength(),
                'rarity': reader.ReadSignedInt(),
                'type': reader.ReadSignedInt(),
                'value1': reader.ReadSignedInt(),
                'value2': reader.ReadSignedInt(),
                'value3': reader.ReadSignedInt(),
                'value4': reader.ReadSignedInt(),
                'value5': reader.ReadSignedInt(),
                'value6': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaEntryConfig ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaEntryConfig bytes')
        return result
