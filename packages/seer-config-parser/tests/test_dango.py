import struct

import pytest

from seer_config_parser import import_parser_classes

PARSERS = {cls.source_config_filename(): cls for cls in import_parser_classes()}


@pytest.mark.parametrize(
    'name',
    [
        'dango',
        'dangoAction',
        'dangoGene',
        'dangoGold',
        'dangoGuide',
        'dangoHouse',
        'dangoLv',
        'dangoShop',
        'dangoSlot',
        'dangoStory',
        'dangoTask',
        'dangochess',
        'dangochessstage',
    ],
)
def test_table_boundaries(name: str):
    parser = PARSERS[name + '.bytes']()
    assert parser.parse(bytes([0])) == {'data': []}
    assert parser.parse(struct.pack('<?i', True, 0)) == {'data': []}
    with pytest.raises(ValueError, match='row count'):
        parser.parse(struct.pack('<?i', True, -1))
    with pytest.raises(ValueError, match='Trailing'):
        parser.parse(struct.pack('<?iB', True, 0, 1))


@pytest.mark.parametrize('ids', [None, [], [7, 8]])
def test_action_array(ids: list[int] | None):
    parser = PARSERS['dangoAction.bytes']()
    header = struct.pack('<?iHi?', True, 1, 0, 3, ids is not None)
    array = b'' if ids is None else struct.pack(f'<i{len(ids)}i', len(ids), *ids)
    data = header + array + struct.pack('<Hiiii', 0, 7, 0, 1, 30)
    assert parser.parse(data)['data'][0]['dango_id'] == ids
