"""精灵多形态归属配置解析器（petCompositio.bytes）。"""

from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class PetCompositioInfo(TypedDict):
    activatestat: str
    allpet: list[int]
    changestat: str
    desc: str
    id: int
    userinfo: int


class PetCompositioConfig(TypedDict):
    data: list[PetCompositioInfo]


class PetCompositioParser(BaseParser[PetCompositioConfig]):
    """解析精灵多形态归属配置（petCompositio.bytes）。"""

    @classmethod
    def source_config_filename(cls) -> str:
        return 'petCompositio.bytes'

    def parse(self, data: bytes) -> PetCompositioConfig:
        reader = BytesReader(data)
        result: PetCompositioConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid PetCompositio row count')

        seen: set[int] = set()
        for _ in range(count):
            # 严格对应 C# IPetCompositioInfo.Parse 的字段读取顺序。
            activatestat = reader.ReadUTFBytesWithLength()

            allpet: list[int] = []
            if reader.ReadBoolean():
                pet_count = reader.ReadSignedInt()
                if pet_count < 0 or pet_count > reader.remaining() // 4:
                    raise ValueError('Invalid PetCompositio allpet count')
                allpet = [reader.ReadSignedInt() for _ in range(pet_count)]

            changestat = reader.ReadUTFBytesWithLength()
            desc = reader.ReadUTFBytesWithLength()
            item_id = reader.ReadSignedInt()
            userinfo = reader.ReadSignedInt()

            if item_id in seen:
                raise ValueError('Duplicate PetCompositio ID')
            seen.add(item_id)

            item: PetCompositioInfo = {
                'activatestat': activatestat,
                'allpet': allpet,
                'changestat': changestat,
                'desc': desc,
                'id': item_id,
                'userinfo': userinfo,
            }
            result['data'].append(item)

        if not reader.eof():
            raise ValueError('Trailing PetCompositio bytes')
        return result
