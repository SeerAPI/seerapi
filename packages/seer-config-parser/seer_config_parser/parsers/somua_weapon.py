from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaWeaponInfo(TypedDict):
    fx_on_hit: str
    id: int
    prefab: str
    shape: int
    type: int


class SomuaWeaponConfig(TypedDict):
    data: list[SomuaWeaponInfo]


class SomuaWeaponParser(BaseParser[SomuaWeaponConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaWeaponConfig.bytes'

    def parse(self, data: bytes) -> SomuaWeaponConfig:
        reader = BytesReader(data)
        result: SomuaWeaponConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaWeaponConfig row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaWeaponInfo = {
                'fx_on_hit': reader.ReadUTFBytesWithLength(),
                'id': reader.ReadSignedInt(),
                'prefab': reader.ReadUTFBytesWithLength(),
                'shape': reader.ReadSignedInt(),
                'type': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaWeaponConfig ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaWeaponConfig bytes')
        return result
