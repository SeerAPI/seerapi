from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class SomuaModelInfo(TypedDict):
    addon_pool: str
    addon_pool_sp: str
    attack_mode: int
    attack_mode_sp: int
    describe: str
    id: int
    is_back: int
    is_body: int
    is_ear: int
    is_expression: int
    is_hand: int
    is_head: int
    is_surrounding: int
    is_tail: int
    is_topwear: int
    main_att: str
    name: str
    nature_pool: str
    pet_id: int
    season: str


class SomuaModelConfig(TypedDict):
    data: list[SomuaModelInfo]


class SomuaModelParser(BaseParser[SomuaModelConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'SomuaModelConfig.bytes'

    def parse(self, data: bytes) -> SomuaModelConfig:
        reader = BytesReader(data)
        result: SomuaModelConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid SomuaModelConfig row count')
        seen: set[int] = set()
        for _ in range(count):
            item: SomuaModelInfo = {
                'addon_pool': reader.ReadUTFBytesWithLength(),
                'addon_pool_sp': reader.ReadUTFBytesWithLength(),
                'attack_mode': reader.ReadSignedInt(),
                'attack_mode_sp': reader.ReadSignedInt(),
                'describe': reader.ReadUTFBytesWithLength(),
                'id': reader.ReadSignedInt(),
                'is_back': reader.ReadSignedInt(),
                'is_body': reader.ReadSignedInt(),
                'is_ear': reader.ReadSignedInt(),
                'is_expression': reader.ReadSignedInt(),
                'is_hand': reader.ReadSignedInt(),
                'is_head': reader.ReadSignedInt(),
                'is_surrounding': reader.ReadSignedInt(),
                'is_tail': reader.ReadSignedInt(),
                'is_topwear': reader.ReadSignedInt(),
                'main_att': reader.ReadUTFBytesWithLength(),
                'name': reader.ReadUTFBytesWithLength(),
                'nature_pool': reader.ReadUTFBytesWithLength(),
                'pet_id': reader.ReadSignedInt(),
                'season': reader.ReadUTFBytesWithLength(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate SomuaModelConfig ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing SomuaModelConfig bytes')
        return result
