"""Contract tests for the shared API and Release discovery index."""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3

from PIL import Image
from publication import MANIFEST_NAME, build_index, digest, file_sha256
import pytest

MANIFEST_URL = f'https://example.test/v5/{MANIFEST_NAME}'


@pytest.fixture
def inputs(tmp_path: Path) -> tuple[Path, Path]:
    database = tmp_path / 'seerapi-data.sqlite'
    with sqlite3.connect(database) as conn:
        conn.execute('CREATE TABLE seerapi_metadata (key TEXT, value TEXT)')
        conn.executemany(
            'INSERT INTO seerapi_metadata VALUES (?, ?)',
            [
                ('config_package_version', '20261204165006'),
                ('seerapi_schema_contract_version', '5'),
            ],
        )
    pixels = Image.new('RGBA', (2, 2), (0, 0, 0, 255))
    png = tmp_path / 'portrait-823.png'
    pixels.save(png)
    manifest = tmp_path / MANIFEST_NAME
    manifest.write_text(
        json.dumps(
            {
                'format': 'seer-portrait-corrections',
                'version': 1,
                'patch_version': '20261207-v1',
                'corrections': [
                    {
                        'id': 823,
                        'replacement': {
                            'path': png.name,
                            'sha256': file_sha256(png),
                            'pixels_sha256': digest(pixels.tobytes()),
                        },
                    }
                ],
            }
        ),
        encoding='utf-8',
    )
    return database, manifest


def test_index_pins_the_exact_manifest_and_database(inputs: tuple[Path, Path]) -> None:
    database, manifest = inputs
    data = build_index(database, file_sha256(database), manifest, MANIFEST_URL)
    row = json.loads(data)
    assert row['manifest']['sha256'] == file_sha256(manifest)
    assert row['manifest']['url'] == MANIFEST_URL
    assert row['manifest']['revision'] == '20261207-v1'
    assert row['publication']['database_sha256'] == file_sha256(database)
    assert data == build_index(database, file_sha256(database), manifest, MANIFEST_URL)


def test_changed_assets_cannot_advance_index(inputs: tuple[Path, Path]) -> None:
    database, manifest = inputs
    with pytest.raises(ValueError, match='verified publication'):
        build_index(database, '0' * 64, manifest, MANIFEST_URL)
    (manifest.parent / 'portrait-823.png').write_bytes(b'wrong image')
    with pytest.raises(ValueError, match='File SHA256 mismatch'):
        build_index(database, file_sha256(database), manifest, MANIFEST_URL)


def test_empty_manifest_explicitly_retires_all_rows(inputs: tuple[Path, Path]) -> None:
    database, manifest = inputs
    source = json.loads(manifest.read_bytes())
    source['corrections'] = []
    manifest.write_text(json.dumps(source), encoding='utf-8')
    result = json.loads(
        build_index(database, file_sha256(database), manifest, MANIFEST_URL)
    )
    assert result['manifest']['sha256'] == file_sha256(manifest)
