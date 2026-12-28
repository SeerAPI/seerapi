from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaKeeperInfo(TypedDict):
    benefit1: int
    benefit2: int
    benefit3: int
    benefit4: int
    benefit5: int
    benefit6: int
    benefit7: int
    dango_gold: int
    dango_task: str
    describe1: str
    describe2: str
    describe3: str
    id: int
    minor_num: int
    reward: str
    store_max: int
    task_num: int


class SomuaKeeperConfig(TypedDict):
    data: list[SomuaKeeperInfo]


class SomuaKeeperParser(BaseParser[SomuaKeeperConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaKeeperConfig.bytes'

    def parse(self, data: bytes) -> SomuaKeeperConfig:
        reader = BytesReader(data)
        result: SomuaKeeperConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaKeeperConfig row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaKeeperInfo = {
                'benefit1': reader.ReadSignedInt(),
                'benefit2': reader.ReadSignedInt(),
                'benefit3': reader.ReadSignedInt(),
                'benefit4': reader.ReadSignedInt(),
                'benefit5': reader.ReadSignedInt(),
                'benefit6': reader.ReadSignedInt(),
                'benefit7': reader.ReadSignedInt(),
                'dango_gold': reader.ReadSignedInt(),
                'dango_task': reader.ReadUTFBytesWithLength(),
                'describe1': reader.ReadUTFBytesWithLength(),
                'describe2': reader.ReadUTFBytesWithLength(),
                'describe3': reader.ReadUTFBytesWithLength(),
                'id': reader.ReadSignedInt(),
                'minor_num': reader.ReadSignedInt(),
                'reward': reader.ReadUTFBytesWithLength(),
                'store_max': reader.ReadSignedInt(),
                'task_num': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaKeeperConfig ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaKeeperConfig bytes')
        return result
