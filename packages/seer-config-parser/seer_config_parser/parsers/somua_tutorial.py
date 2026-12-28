from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaTutorialInfo(TypedDict):
    id: int
    img: str
    module: str
    page: int
    txt: str


class SomuaTutorialConfig(TypedDict):
    data: list[SomuaTutorialInfo]


class SomuaTutorialParser(BaseParser[SomuaTutorialConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaToturialConfig.bytes'

    def parse(self, data: bytes) -> SomuaTutorialConfig:
        reader = BytesReader(data)
        result: SomuaTutorialConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaToturialConfig row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaTutorialInfo = {
                'id': reader.ReadSignedInt(),
                'img': reader.ReadUTFBytesWithLength(),
                'module': reader.ReadUTFBytesWithLength(),
                'page': reader.ReadSignedInt(),
                'txt': reader.ReadUTFBytesWithLength(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaToturialConfig ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaToturialConfig bytes')
        return result
