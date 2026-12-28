from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class DangoActionInfo(TypedDict):
    action: str
    action_team: int
    dango_id: list[int] | None
    describ: str
    id: int
    limit_dango: int
    limit_type: int
    value: int


class DangoActionConfig(TypedDict):
    data: list[DangoActionInfo]


class DangoActionParser(BaseParser[DangoActionConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'dangoAction.bytes'

    def parse(self, data: bytes) -> DangoActionConfig:
        reader = BytesReader(data)
        result: DangoActionConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid dangoAction row count')
        seen: set[int] = set()
        for _ in range(count):
            item: DangoActionInfo = {
                'action': reader.ReadUTFBytesWithLength(),
                'action_team': reader.ReadSignedInt(),
                'dango_id': _read_ids(reader),
                'describ': reader.ReadUTFBytesWithLength(),
                'id': reader.ReadSignedInt(),
                'limit_dango': reader.ReadSignedInt(),
                'limit_type': reader.ReadSignedInt(),
                'value': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate dangoAction ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing dangoAction bytes')
        return result


def _read_ids(reader: BytesReader) -> list[int] | None:
    if not reader.ReadBoolean():
        return None
    count = reader.ReadSignedInt()
    if count < 0 or count > reader.remaining() // 4:
        raise ValueError('Invalid array length')
    return [reader.ReadSignedInt() for _ in range(count)]
