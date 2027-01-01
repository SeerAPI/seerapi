import struct

import pytest

from seer_config_parser import import_parser_classes

PARSERS = {cls.source_config_filename(): cls for cls in import_parser_classes()}


def _pack_utf(text: str) -> bytes:
    encoded = text.encode('utf-8')
    return struct.pack('<H', len(encoded)) + encoded


def test_pet_compositio_boundaries():
    parser = PARSERS['petCompositio.bytes']()
    assert parser.parse(bytes([0])) == {'data': []}
    assert parser.parse(struct.pack('<?i', True, 0)) == {'data': []}
    with pytest.raises(ValueError, match='row count'):
        parser.parse(struct.pack('<?i', True, -1))
    with pytest.raises(ValueError, match='Trailing'):
        parser.parse(struct.pack('<?iB', True, 0, 1))
    bad_row = _pack_utf('') + struct.pack('<?i', True, -1)
    with pytest.raises(ValueError, match='allpet count'):
        parser.parse(struct.pack('<?i', True, 1) + bad_row)


def test_pet_compositio_parser_roundtrip():
    parser = PARSERS['petCompositio.bytes']()
    row1 = (
        _pack_utf('2611050900 2611050901')
        + struct.pack('<?iii', True, 2, 3311, 13311)
        + _pack_utf('2611050902 2611050903')
        + _pack_utf('圣光灵神')
        + struct.pack('<ii', 3311, 400230)
    )
    row2 = (
        _pack_utf('')
        + struct.pack('<?', False)
        + _pack_utf('')
        + _pack_utf('空组')
        + struct.pack('<ii', 1, 0)
    )
    payload = struct.pack('<?i', True, 2) + row1 + row2
    assert parser.parse(payload) == {
        'data': [
            {
                'activatestat': '2611050900 2611050901',
                'allpet': [3311, 13311],
                'changestat': '2611050902 2611050903',
                'desc': '圣光灵神',
                'id': 3311,
                'userinfo': 400230,
            },
            {
                'activatestat': '',
                'allpet': [],
                'changestat': '',
                'desc': '空组',
                'id': 1,
                'userinfo': 0,
            },
        ]
    }
    with pytest.raises(ValueError, match='Duplicate'):
        parser.parse(struct.pack('<?i', True, 2) + row1 + row1)
