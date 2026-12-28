from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class DangoStoryInfo(TypedDict):
    dango_id: int
    dango_task: int
    describe: str
    id: int


class DangoStoryConfig(TypedDict):
    data: list[DangoStoryInfo]


class DangoStoryParser(BaseParser[DangoStoryConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'dangoStory.bytes'

    def parse(self, data: bytes) -> DangoStoryConfig:
        reader = BytesReader(data)
        result: DangoStoryConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid dangoStory row count')
        seen: set[int] = set()
        for _ in range(count):
            item: DangoStoryInfo = {
                'dango_id': reader.ReadSignedInt(),
                'dango_task': reader.ReadSignedInt(),
                'describe': reader.ReadUTFBytesWithLength(),
                'id': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate dangoStory ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing dangoStory bytes')
        return result
