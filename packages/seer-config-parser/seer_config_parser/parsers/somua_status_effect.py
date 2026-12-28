from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaStatusEffectInfo(TypedDict):
    fx_on_get: str
    fx_on_load: str
    fx_on_trig: str
    icon: int
    id: int
    max_stack: int
    stack_rule: str
    status_desc: str
    status_name: str
    type: int
    value_rule: str


class SomuaStatusEffectConfig(TypedDict):
    data: list[SomuaStatusEffectInfo]


class SomuaStatusEffectParser(BaseParser[SomuaStatusEffectConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaStatusEffectConfig.bytes'

    def parse(self, data: bytes) -> SomuaStatusEffectConfig:
        reader = BytesReader(data)
        result: SomuaStatusEffectConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaStatusEffectConfig row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaStatusEffectInfo = {
                'fx_on_get': reader.ReadUTFBytesWithLength(),
                'fx_on_load': reader.ReadUTFBytesWithLength(),
                'fx_on_trig': reader.ReadUTFBytesWithLength(),
                'icon': reader.ReadSignedInt(),
                'id': reader.ReadSignedInt(),
                'max_stack': reader.ReadSignedInt(),
                'stack_rule': reader.ReadUTFBytesWithLength(),
                'status_desc': reader.ReadUTFBytesWithLength(),
                'status_name': reader.ReadUTFBytesWithLength(),
                'type': reader.ReadSignedInt(),
                'value_rule': reader.ReadUTFBytesWithLength(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaStatusEffectConfig ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaStatusEffectConfig bytes')
        return result
