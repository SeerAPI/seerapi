from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaDispatchInfo(TypedDict):
    award: str
    bonus1: str
    bonus2: str
    bonus3: str
    id: int
    name: str
    tasktype: int
    value: int


class SomuaDispatchConfig(TypedDict):
    data: list[SomuaDispatchInfo]


class SomuaDispatchParser(BaseParser[SomuaDispatchConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaDispatchConfig.bytes'

    def parse(self, data: bytes) -> SomuaDispatchConfig:
        reader = BytesReader(data)
        result: SomuaDispatchConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaDispatchConfig row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaDispatchInfo = {
                'award': reader.ReadUTFBytesWithLength(),
                'bonus1': reader.ReadUTFBytesWithLength(),
                'bonus2': reader.ReadUTFBytesWithLength(),
                'bonus3': reader.ReadUTFBytesWithLength(),
                'id': reader.ReadSignedInt(),
                'name': reader.ReadUTFBytesWithLength(),
                'tasktype': reader.ReadSignedInt(),
                'value': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaDispatchConfig ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaDispatchConfig bytes')
        return result
