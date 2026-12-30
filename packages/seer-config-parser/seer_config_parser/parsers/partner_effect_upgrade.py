from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class PartnerEffectUpgradeInfo(TypedDict):
    descAfter: str
    descBefore: str
    id: int
    monID: int
    skill: list[str]


class PartnerEffectUpgradeConfig(TypedDict):
    data: list[PartnerEffectUpgradeInfo]


class PartnerEffectUpgradeParser(BaseParser[PartnerEffectUpgradeConfig]):
    """解析精灵契约伙伴效果升级配置（partnerEffectUpgrade.bytes）。"""

    @classmethod
    def source_config_filename(cls) -> str:
        return 'partnerEffectUpgrade.bytes'

    def parse(self, data: bytes) -> PartnerEffectUpgradeConfig:
        reader = BytesReader(data)
        result: PartnerEffectUpgradeConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid PartnerEffectUpgrade row count')

        seen: set[int] = set()
        for _ in range(count):
            desc_after = reader.ReadUTFBytesWithLength()
            desc_before = reader.ReadUTFBytesWithLength()
            item_id = reader.ReadSignedInt()
            mon_id = reader.ReadSignedInt()

            skills: list[str] = []
            if reader.ReadBoolean():
                skill_count = reader.ReadSignedInt()
                if skill_count < 0 or skill_count > reader.remaining() // 2:
                    raise ValueError('Invalid PartnerEffectUpgrade skill count')
                skills = [reader.ReadUTFBytesWithLength() for _ in range(skill_count)]

            if item_id in seen:
                raise ValueError('Duplicate PartnerEffectUpgrade ID')
            seen.add(item_id)

            item: PartnerEffectUpgradeInfo = {
                'descAfter': desc_after,
                'descBefore': desc_before,
                'id': item_id,
                'monID': mon_id,
                'skill': skills,
            }
            result['data'].append(item)

        if not reader.eof():
            raise ValueError('Trailing PartnerEffectUpgrade bytes')
        return result
