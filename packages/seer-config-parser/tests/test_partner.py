import struct

import pytest

from seer_config_parser import import_parser_classes

PARSERS = {cls.source_config_filename(): cls for cls in import_parser_classes()}


def _pack_utf(text: str) -> bytes:
    encoded = text.encode('utf-8')
    return struct.pack('<H', len(encoded)) + encoded


@pytest.mark.parametrize('filename', ['partner.bytes', 'partnerEffectUpgrade.bytes'])
def test_partner_table_boundaries(filename: str):
    parser = PARSERS[filename]()
    assert parser.parse(bytes([0])) == {'data': []}
    assert parser.parse(struct.pack('<?i', True, 0)) == {'data': []}
    with pytest.raises(ValueError, match='row count'):
        parser.parse(struct.pack('<?i', True, -1))
    with pytest.raises(ValueError, match='Trailing'):
        parser.parse(struct.pack('<?iB', True, 0, 1))


def test_partner_parser_roundtrip():
    parser = PARSERS['partner.bytes']()
    row1 = (
        struct.pack('<iiii?iii', 4364, 1, 3, 1, True, 2, 3142, 3150)
        + _pack_utf('雷电传承')
        + struct.pack('<i', 2)
        + _pack_utf('1')
    )
    row2 = (
        struct.pack('<iiii?', 11018, 32, 6, 6, False)
        + _pack_utf('沐焰莲华')
        + struct.pack('<i', 0)
        + _pack_utf('2')
    )
    payload = struct.pack('<?i', True, 2) + row1 + row2
    assert parser.parse(payload) == {
        'data': [
            {
                'bitbuf': 4364,
                'choice': 1,
                'cost': 3,
                'id': 1,
                'partnerMonsterId': [3142, 3150],
                'partnerName': '雷电传承',
                'partnerNumber': 2,
                'type': '1',
            },
            {
                'bitbuf': 11018,
                'choice': 32,
                'cost': 6,
                'id': 6,
                'partnerMonsterId': [],
                'partnerName': '沐焰莲华',
                'partnerNumber': 0,
                'type': '2',
            },
        ]
    }
    with pytest.raises(ValueError, match='Duplicate'):
        parser.parse(struct.pack('<?i', True, 2) + row1 + row1)


def test_partner_effect_upgrade_parser_roundtrip():
    parser = PARSERS['partnerEffectUpgrade.bytes']()
    row1 = (
        _pack_utf('强化后描述')
        + _pack_utf('强化前描述')
        + struct.pack('<ii?i', 75, 4329, True, 1)
        + _pack_utf('36696')
    )
    row2 = _pack_utf('后') + _pack_utf('前') + struct.pack('<ii?', 1, 3142, False)
    payload = struct.pack('<?i', True, 2) + row1 + row2
    assert parser.parse(payload) == {
        'data': [
            {
                'descAfter': '强化后描述',
                'descBefore': '强化前描述',
                'id': 75,
                'monID': 4329,
                'skill': ['36696'],
            },
            {
                'descAfter': '后',
                'descBefore': '前',
                'id': 1,
                'monID': 3142,
                'skill': [],
            },
        ]
    }
    with pytest.raises(ValueError, match='Duplicate'):
        parser.parse(struct.pack('<?i', True, 2) + row1 + row1)
