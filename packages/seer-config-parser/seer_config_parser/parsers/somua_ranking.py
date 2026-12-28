from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaRankingInfo(TypedDict):
    icon: int
    id: int
    is_falling: int
    level: str
    minscore: str
    name: str
    phase: int


class SomuaRankingConfig(TypedDict):
    data: list[SomuaRankingInfo]


class SomuaRankingParser(BaseParser[SomuaRankingConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaRankingConfig.bytes'

    def parse(self, data: bytes) -> SomuaRankingConfig:
        reader = BytesReader(data)
        result: SomuaRankingConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaRankingConfig row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaRankingInfo = {
                'icon': reader.ReadSignedInt(),
                'id': reader.ReadSignedInt(),
                'is_falling': reader.ReadSignedInt(),
                'level': reader.ReadUTFBytesWithLength(),
                'minscore': reader.ReadUTFBytesWithLength(),
                'name': reader.ReadUTFBytesWithLength(),
                'phase': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaRankingConfig ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaRankingConfig bytes')
        return result
