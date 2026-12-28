from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class DangoSlotInfo(TypedDict):
    id: int
    name: str
    pet_id: int
    value: int


class DangoSlotConfig(TypedDict):
    data: list[DangoSlotInfo]


class DangoSlotParser(BaseParser[DangoSlotConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'dangoSlot.bytes'

    def parse(self, data: bytes) -> DangoSlotConfig:
        reader = BytesReader(data)
        result: DangoSlotConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid dangoSlot row count')
        seen: set[int] = set()
        for _ in range(count):
            item: DangoSlotInfo = {
                'id': reader.ReadSignedInt(),
                'name': reader.ReadUTFBytesWithLength(),
                'pet_id': reader.ReadSignedInt(),
                'value': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate dangoSlot ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing dangoSlot bytes')
        return result
