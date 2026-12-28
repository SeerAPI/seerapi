from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class DangoHouseInfo(TypedDict):
    id: int
    limit_cost: int
    name: str
    room_id: int


class DangoHouseConfig(TypedDict):
    data: list[DangoHouseInfo]


class DangoHouseParser(BaseParser[DangoHouseConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'dangoHouse.bytes'

    def parse(self, data: bytes) -> DangoHouseConfig:
        reader = BytesReader(data)
        result: DangoHouseConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid dangoHouse row count')
        seen: set[int] = set()
        for _ in range(count):
            item: DangoHouseInfo = {
                'id': reader.ReadSignedInt(),
                'limit_cost': reader.ReadSignedInt(),
                'name': reader.ReadUTFBytesWithLength(),
                'room_id': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate dangoHouse ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing dangoHouse bytes')
        return result
