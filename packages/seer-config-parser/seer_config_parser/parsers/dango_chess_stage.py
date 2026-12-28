from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class DangoChessStageInfo(TypedDict):
    chapterid: int
    hangid: int
    id: int
    lieid1: int
    lieid2: int
    lieid3: int
    lieid4: int
    lieid5: int
    lieid6: int
    lieid7: int
    lieid8: int
    lieid9: int
    stageid: int


class DangoChessStageConfig(TypedDict):
    data: list[DangoChessStageInfo]


class DangoChessStageParser(BaseParser[DangoChessStageConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'dangochessstage.bytes'

    def parse(self, data: bytes) -> DangoChessStageConfig:
        reader = BytesReader(data)
        result: DangoChessStageConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid dangochessstage row count')
        seen: set[int] = set()
        for _ in range(count):
            item: DangoChessStageInfo = {
                'chapterid': reader.ReadSignedInt(),
                'hangid': reader.ReadSignedInt(),
                'id': reader.ReadSignedInt(),
                'lieid1': reader.ReadSignedInt(),
                'lieid2': reader.ReadSignedInt(),
                'lieid3': reader.ReadSignedInt(),
                'lieid4': reader.ReadSignedInt(),
                'lieid5': reader.ReadSignedInt(),
                'lieid6': reader.ReadSignedInt(),
                'lieid7': reader.ReadSignedInt(),
                'lieid8': reader.ReadSignedInt(),
                'lieid9': reader.ReadSignedInt(),
                'stageid': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate dangochessstage ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing dangochessstage bytes')
        return result
