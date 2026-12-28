from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class DangoGoldInfo(TypedDict):
    dango_gold: int
    dango_num_max: int
    dango_num_mix: int
    id: int


class DangoGoldConfig(TypedDict):
    data: list[DangoGoldInfo]


class DangoGoldParser(BaseParser[DangoGoldConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'dangoGold.bytes'

    def parse(self, data: bytes) -> DangoGoldConfig:
        reader = BytesReader(data)
        result: DangoGoldConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid dangoGold row count')
        seen: set[int] = set()
        for _ in range(count):
            item: DangoGoldInfo = {
                'dango_gold': reader.ReadSignedInt(),
                'dango_num_max': reader.ReadSignedInt(),
                'dango_num_mix': reader.ReadSignedInt(),
                'id': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate dangoGold ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing dangoGold bytes')
        return result
