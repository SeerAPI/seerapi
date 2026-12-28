from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class DangoChessInfo(TypedDict):
    guide_card: str
    cardid: str
    chapterid: int
    dango_id: int
    firstreward: str
    id: int
    stageid: int
    starttime: str


class DangoChessConfig(TypedDict):
    data: list[DangoChessInfo]


class DangoChessParser(BaseParser[DangoChessConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'dangochess.bytes'

    def parse(self, data: bytes) -> DangoChessConfig:
        reader = BytesReader(data)
        result: DangoChessConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid dangochess row count')
        seen: set[int] = set()
        for _ in range(count):
            item: DangoChessInfo = {
                'guide_card': reader.ReadUTFBytesWithLength(),
                'cardid': reader.ReadUTFBytesWithLength(),
                'chapterid': reader.ReadSignedInt(),
                'dango_id': reader.ReadSignedInt(),
                'firstreward': reader.ReadUTFBytesWithLength(),
                'id': reader.ReadSignedInt(),
                'stageid': reader.ReadSignedInt(),
                'starttime': reader.ReadUTFBytesWithLength(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate dangochess ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing dangochess bytes')
        return result
