from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class PartnerInfo(TypedDict):
    bitbuf: int
    choice: int
    cost: int
    id: int
    partnerMonsterId: list[int]
    partnerName: str
    partnerNumber: int
    type: str


class PartnerConfig(TypedDict):
    data: list[PartnerInfo]


class PartnerParser(BaseParser[PartnerConfig]):
    """解析精灵契约伙伴组合配置（partner.bytes）。"""

    @classmethod
    def source_config_filename(cls) -> str:
        return 'partner.bytes'

    def parse(self, data: bytes) -> PartnerConfig:
        reader = BytesReader(data)
        result: PartnerConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid Partner row count')

        seen: set[int] = set()
        for _ in range(count):
            bitbuf = reader.ReadSignedInt()
            choice = reader.ReadSignedInt()
            cost = reader.ReadSignedInt()
            item_id = reader.ReadSignedInt()

            partner_monster_id: list[int] = []
            if reader.ReadBoolean():
                monster_count = reader.ReadSignedInt()
                if monster_count < 0 or monster_count > reader.remaining() // 4:
                    raise ValueError('Invalid Partner partnerMonsterId count')
                partner_monster_id = [
                    reader.ReadSignedInt() for _ in range(monster_count)
                ]

            partner_name = reader.ReadUTFBytesWithLength()
            partner_number = reader.ReadSignedInt()
            partner_type = reader.ReadUTFBytesWithLength()

            if item_id in seen:
                raise ValueError('Duplicate Partner ID')
            seen.add(item_id)

            item: PartnerInfo = {
                'bitbuf': bitbuf,
                'choice': choice,
                'cost': cost,
                'id': item_id,
                'partnerMonsterId': partner_monster_id,
                'partnerName': partner_name,
                'partnerNumber': partner_number,
                'type': partner_type,
            }
            result['data'].append(item)

        if not reader.eof():
            raise ValueError('Trailing Partner bytes')
        return result
