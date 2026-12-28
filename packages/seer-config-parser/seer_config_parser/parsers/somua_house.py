from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaHouseInfo(TypedDict):
    id: int
    limit_cost: int
    name: str
    room_id: int


class SomuaHouseConfig(TypedDict):
    data: list[SomuaHouseInfo]


class SomuaHouseParser(BaseParser[SomuaHouseConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaHouseConfig.bytes'

    def parse(self, data: bytes) -> SomuaHouseConfig:
        reader = BytesReader(data)
        result: SomuaHouseConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaHouseConfig row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaHouseInfo = {
                'id': reader.ReadSignedInt(),
                'limit_cost': reader.ReadSignedInt(),
                'name': reader.ReadUTFBytesWithLength(),
                'room_id': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaHouseConfig ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaHouseConfig bytes')
        return result
