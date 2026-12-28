from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class DangoTaskInfo(TypedDict):
    new_msglog_id: int
    describe: str
    id: int
    limit: int
    planet: str
    rewardinfo: int
    task_skin: str
    task_team: int
    tasktype: int
    time: int
    title: str
    value: int


class DangoTaskConfig(TypedDict):
    data: list[DangoTaskInfo]


class DangoTaskParser(BaseParser[DangoTaskConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'dangoTask.bytes'

    def parse(self, data: bytes) -> DangoTaskConfig:
        reader = BytesReader(data)
        result: DangoTaskConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid dangoTask row count')
        seen: set[int] = set()
        for _ in range(count):
            item: DangoTaskInfo = {
                'new_msglog_id': reader.ReadSignedInt(),
                'describe': reader.ReadUTFBytesWithLength(),
                'id': reader.ReadSignedInt(),
                'limit': reader.ReadSignedInt(),
                'planet': reader.ReadUTFBytesWithLength(),
                'rewardinfo': reader.ReadSignedInt(),
                'task_skin': reader.ReadUTFBytesWithLength(),
                'task_team': reader.ReadSignedInt(),
                'tasktype': reader.ReadSignedInt(),
                'time': reader.ReadSignedInt(),
                'title': reader.ReadUTFBytesWithLength(),
                'value': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate dangoTask ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing dangoTask bytes')
        return result
