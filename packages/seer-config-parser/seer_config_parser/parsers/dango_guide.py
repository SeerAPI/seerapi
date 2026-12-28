from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class DangoGuideInfo(TypedDict):
    dango_movie: str
    describe: str
    id: int
    reward: str
    titile: str
    type: int


class DangoGuideConfig(TypedDict):
    data: list[DangoGuideInfo]


class DangoGuideParser(BaseParser[DangoGuideConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'dangoGuide.bytes'

    def parse(self, data: bytes) -> DangoGuideConfig:
        reader = BytesReader(data)
        result: DangoGuideConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid dangoGuide row count')
        seen: set[int] = set()
        for _ in range(count):
            item: DangoGuideInfo = {
                'dango_movie': reader.ReadUTFBytesWithLength(),
                'describe': reader.ReadUTFBytesWithLength(),
                'id': reader.ReadSignedInt(),
                'reward': reader.ReadUTFBytesWithLength(),
                'titile': reader.ReadUTFBytesWithLength(),
                'type': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate dangoGuide ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing dangoGuide bytes')
        return result
