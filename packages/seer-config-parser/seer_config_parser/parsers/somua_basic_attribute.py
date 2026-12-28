from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaBasicAttributeInfo(TypedDict):
    attack_ratio: int
    attack_value: int
    body_ratio: int
    critical_chance: int
    critical_damage_ratio: int
    defense_ratio: int
    health_value: int
    id: int
    knock_ratio: int
    speed_value: int


class SomuaBasicAttributeConfig(TypedDict):
    data: list[SomuaBasicAttributeInfo]


class SomuaBasicAttributeParser(BaseParser[SomuaBasicAttributeConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaBasicAttritube.bytes'

    def parse(self, data: bytes) -> SomuaBasicAttributeConfig:
        reader = BytesReader(data)
        result: SomuaBasicAttributeConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaBasicAttritube row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaBasicAttributeInfo = {
                'attack_ratio': reader.ReadSignedInt(),
                'attack_value': reader.ReadSignedInt(),
                'body_ratio': reader.ReadSignedInt(),
                'critical_chance': reader.ReadSignedInt(),
                'critical_damage_ratio': reader.ReadSignedInt(),
                'defense_ratio': reader.ReadSignedInt(),
                'health_value': reader.ReadSignedInt(),
                'id': reader.ReadSignedInt(),
                'knock_ratio': reader.ReadSignedInt(),
                'speed_value': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaBasicAttritube ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaBasicAttritube bytes')
        return result
