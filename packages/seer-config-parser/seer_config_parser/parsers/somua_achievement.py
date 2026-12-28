from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaAchievementInfo(TypedDict):
    condition: int
    desc: str
    icon: int
    id: int
    name: str
    type: int


class SomuaAchievementConfig(TypedDict):
    data: list[SomuaAchievementInfo]


class SomuaAchievementParser(BaseParser[SomuaAchievementConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaAchievementConfig.bytes'

    def parse(self, data: bytes) -> SomuaAchievementConfig:
        reader = BytesReader(data)
        result: SomuaAchievementConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaAchievementConfig row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaAchievementInfo = {
                'condition': reader.ReadSignedInt(),
                'desc': reader.ReadUTFBytesWithLength(),
                'icon': reader.ReadSignedInt(),
                'id': reader.ReadSignedInt(),
                'name': reader.ReadUTFBytesWithLength(),
                'type': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaAchievementConfig ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaAchievementConfig bytes')
        return result
