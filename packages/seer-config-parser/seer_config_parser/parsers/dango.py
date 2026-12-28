from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class DangoInfo(TypedDict):
    describe: str
    gene: str
    grade: int
    id: int
    name: str
    pet_id: int
    skin: str
    value: int


class DangoConfig(TypedDict):
    data: list[DangoInfo]


class DangoParser(BaseParser[DangoConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'dango.bytes'

    def parse(self, data: bytes) -> DangoConfig:
        reader = BytesReader(data)
        result: DangoConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid dango row count')
        seen: set[int] = set()
        for _ in range(count):
            item: DangoInfo = {
                'describe': reader.ReadUTFBytesWithLength(),
                'gene': reader.ReadUTFBytesWithLength(),
                'grade': reader.ReadSignedInt(),
                'id': reader.ReadSignedInt(),
                'name': reader.ReadUTFBytesWithLength(),
                'pet_id': reader.ReadSignedInt(),
                'skin': reader.ReadUTFBytesWithLength(),
                'value': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate dango ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing dango bytes')
        return result
