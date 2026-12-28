from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaTaskInfo(TypedDict):
    describe: str
    group: int
    id: int
    period: int
    rewardinfo: str
    season: int
    tasktype: int
    value: int


class SomuaTaskConfig(TypedDict):
    data: list[SomuaTaskInfo]


class SomuaTaskParser(BaseParser[SomuaTaskConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaTaskConfig.bytes'

    def parse(self, data: bytes) -> SomuaTaskConfig:
        reader = BytesReader(data)
        result: SomuaTaskConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaTaskConfig row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaTaskInfo = {
                'describe': reader.ReadUTFBytesWithLength(),
                'group': reader.ReadSignedInt(),
                'id': reader.ReadSignedInt(),
                'period': reader.ReadSignedInt(),
                'rewardinfo': reader.ReadUTFBytesWithLength(),
                'season': reader.ReadSignedInt(),
                'tasktype': reader.ReadSignedInt(),
                'value': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaTaskConfig ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaTaskConfig bytes')
        return result
