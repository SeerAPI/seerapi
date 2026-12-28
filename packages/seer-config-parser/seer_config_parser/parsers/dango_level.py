from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class DangoLevelInfo(TypedDict):
    benefit1: int
    benefit2: int
    benefit3: int
    dango_task: list[int] | None
    describe1: str
    describe2: str
    describe3: str
    id: int
    minor_num: int
    reward: int
    task_num: int


class DangoLevelConfig(TypedDict):
    data: list[DangoLevelInfo]


class DangoLevelParser(BaseParser[DangoLevelConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'dangoLv.bytes'

    def parse(self, data: bytes) -> DangoLevelConfig:
        reader = BytesReader(data)
        result: DangoLevelConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid dangoLv row count')
        seen: set[int] = set()
        for _ in range(count):
            item: DangoLevelInfo = {
                'benefit1': reader.ReadSignedInt(),
                'benefit2': reader.ReadSignedInt(),
                'benefit3': reader.ReadSignedInt(),
                'dango_task': _read_ids(reader),
                'describe1': reader.ReadUTFBytesWithLength(),
                'describe2': reader.ReadUTFBytesWithLength(),
                'describe3': reader.ReadUTFBytesWithLength(),
                'id': reader.ReadSignedInt(),
                'minor_num': reader.ReadSignedInt(),
                'reward': reader.ReadSignedInt(),
                'task_num': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate dangoLv ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing dangoLv bytes')
        return result


def _read_ids(reader: BytesReader) -> list[int] | None:
    if not reader.ReadBoolean():
        return None
    count = reader.ReadSignedInt()
    if count < 0 or count > reader.remaining() // 4:
        raise ValueError('Invalid array length')
    return [reader.ReadSignedInt() for _ in range(count)]
