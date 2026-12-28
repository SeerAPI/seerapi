import struct

import pytest

from seer_config_parser import import_parser_classes

PARSERS = {cls.source_config_filename(): cls for cls in import_parser_classes()}


@pytest.mark.parametrize(
    'name',
    [
        'SomuaAchievementConfig',
        'SomuaBasicAttritube',
        'SomuaDispatchConfig',
        'SomuaEntryConfig',
        'SomuaGeneConfig',
        'SomuaHouseConfig',
        'SomuaKeeperConfig',
        'SomuaModelConfig',
        'SomuaRankingConfig',
        'SomuaShopConfig',
        'SomuaStatusEffectConfig',
        'SomuaTaskConfig',
        'SomuaToturialConfig',
        'SomuaWeaponConfig',
        'SomuaFilterConfig',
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


def test_weapon():
    parser = PARSERS['SomuaWeaponConfig.bytes']()
    row = struct.pack('<H1siH1sii', 1, b'a', 7, 1, b'b', 3, 5)
    assert parser.parse(struct.pack('<?i', True, 1) + row) == {
        'data': [{'fx_on_hit': 'a', 'id': 7, 'prefab': 'b', 'shape': 3, 'type': 5}]
    }
    with pytest.raises(ValueError, match='Duplicate'):
        parser.parse(struct.pack('<?i', True, 2) + row * 2)
