import json
from pathlib import Path
import struct
import subprocess
import sys

from click.testing import CliRunner

from seer_config_parser.cli import main


def test_parse_binary_config_into_new_directory(tmp_path: Path):
    source = tmp_path / 'bytes'
    source.mkdir()
    output = tmp_path / 'output' / 'unity'

    def encode_string(value: str) -> bytes:
        encoded = value.encode('utf-8')
        return struct.pack('<H', len(encoded)) + encoded

    data = b'\x01\x01' + struct.pack('<i', 1)
    data += encode_string('description') + encode_string('details')
    data += struct.pack('<i5f', 1, 1.1, 0.9, 1, 1, 1)
    data += encode_string('勇敢')
    (source / 'nature.bytes').write_bytes(data)
    original_dir = Path.cwd()

    result = CliRunner().invoke(
        main,
        ['--source-dir', str(source), '--output-dir', str(output), '-p', 'nature'],
        catch_exceptions=False,
    )

    assert result.exit_code == 0
    assert Path.cwd() == original_dir
    parsed = json.loads((output / 'nature.json').read_text(encoding='utf-8'))
    assert parsed == {
        'root': {
            'nature': [
                {
                    'id': 1,
                    'name': '勇敢',
                    'des': 'description',
                    'des2': 'details',
                    'sp_atk': 1.1,
                    'sp_def': 0.9,
                    'atk': 1.0,
                    'def': 1.0,
                    'spd': 1.0,
                }
            ]
        }
    }


def test_listing_overlapping_packages_deduplicates_parsers(tmp_path: Path):
    result = CliRunner().invoke(
        main,
        [
            '--source-dir',
            str(tmp_path),
            '--package-name',
            'seer_config_parser.parsers',
            '--package-name',
            'seer_config_parser.parsers.nature',
            '-p',
            'nature.bytes',
            '--list-parsers',
        ],
        catch_exceptions=False,
    )

    assert result.exit_code == 0
    assert result.output.count('nature.bytes') == 1
    assert 'seer_config_parser.parsers.nature' in result.output


def test_parser_discovery_without_solaris():
    result = subprocess.run(
        [
            sys.executable,
            '-c',
            """
import sys
from importlib.abc import MetaPathFinder

class BlockSolaris(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'solaris', 'seerapi_models'}:
            raise AssertionError(f'Unexpected runtime dependency: {fullname}')

sys.meta_path.insert(0, BlockSolaris())
from seer_config_parser import import_parser_classes
parsers = import_parser_classes()
assert len(parsers) > 200
assert any(parser.source_config_filename() == 'nature.bytes' for parser in parsers)
""",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
