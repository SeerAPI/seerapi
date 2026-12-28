from typing import TypedDict

from ..base import BaseParser
from ..bytes_reader import BytesReader


class DangoGeneInfo(TypedDict):
    gene_id: int
    id: int
    name: str
    skinbaby: str
    skinteen: str
    value: int


class DangoGeneConfig(TypedDict):
    data: list[DangoGeneInfo]


class DangoGeneParser(BaseParser[DangoGeneConfig]):
    @classmethod
    def source_config_filename(cls) -> str:
        return 'dangoGene.bytes'

    def parse(self, data: bytes) -> DangoGeneConfig:
        reader = BytesReader(data)
        result: DangoGeneConfig = {'data': []}
        if not reader.ReadBoolean():
            return result

        count = reader.ReadSignedInt()
        if count < 0 or count > reader.remaining() // 4:
            raise ValueError('Invalid dangoGene row count')
        seen: set[int] = set()
        for _ in range(count):
            item: DangoGeneInfo = {
                'gene_id': reader.ReadSignedInt(),
                'id': reader.ReadSignedInt(),
                'name': reader.ReadUTFBytesWithLength(),
                'skinbaby': reader.ReadUTFBytesWithLength(),
                'skinteen': reader.ReadUTFBytesWithLength(),
                'value': reader.ReadSignedInt(),
            }
            if item['id'] in seen:
                raise ValueError('Duplicate dangoGene ID')
            seen.add(item['id'])
            result['data'].append(item)
        if not reader.eof():
            raise ValueError('Trailing dangoGene bytes')
        return result
