"""Bind one portrait manifest to a verified SeerAPI database publication."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import urlsplit

from build import LIMIT, digest, verified_png

INDEX_NAME = 'portrait-corrections-index.json'
MANIFEST_NAME = 'portrait-corrections-manifest.json'
SHA256 = re.compile(r'[a-f0-9]{64}')
PACKAGE_VERSION = re.compile(r'[0-9]{14}')


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def file_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open('rb') as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b''):
            hasher.update(data)
    return hasher.hexdigest()


def database_version(database: Path, published_sha256: str) -> str:
    require(
        SHA256.fullmatch(published_sha256) is not None
        and file_sha256(database) == published_sha256,
        'Database is not the verified publication',
    )
    with sqlite3.connect(f'{database.resolve().as_uri()}?mode=ro', uri=True) as conn:
        metadata = dict(
            conn.execute(
                'SELECT key, value FROM seerapi_metadata '
                "WHERE key IN ('config_package_version', 'seerapi_schema_contract_version')"
            )
        )
    version = metadata.get('config_package_version', '')
    require(
        PACKAGE_VERSION.fullmatch(version) is not None
        and metadata.get('seerapi_schema_contract_version') == '5',
        'Expected a v5 database with an official ConfigPackage version',
    )
    return version


def manifest_identity(manifest: Path) -> tuple[str, str]:
    require(manifest.stat().st_size <= LIMIT, 'Portrait manifest exceeds size limit')
    content = manifest.read_bytes()
    data = json.loads(content)
    require(
        data['format'] == 'seer-portrait-corrections'
        and type(data['version']) is int
        and data['version'] == 1,
        'Unsupported portrait manifest format',
    )
    version = data['patch_version']
    require(
        re.fullmatch(r'[0-9]{8}-v[1-9][0-9]*', version) is not None,
        'Invalid portrait manifest revision',
    )
    seen: set[int] = set()
    size = len(content)
    for row in data['corrections']:
        ident = row['id']
        require(
            type(ident) is int and ident > 0 and ident not in seen,
            'Invalid or duplicate portrait display ID',
        )
        seen.add(ident)
        replacement = row['replacement']
        require(
            replacement['path'] == f'portrait-{ident}.png',
            f'Unexpected replacement path for display ID {ident}',
        )
        size += len(verified_png(manifest.resolve().parent, replacement))
        require(size <= LIMIT, 'Portrait publication exceeds size limit')
    return version, digest(content)


def build_index(
    database: Path, published_sha256: str, manifest: Path, manifest_url: str
) -> bytes:
    url = urlsplit(manifest_url)
    require(
        url.scheme == 'https'
        and bool(url.hostname)
        and url.username is None
        and url.password is None
        and not url.query
        and not url.fragment
        and url.path.endswith('/' + MANIFEST_NAME),
        'Expected an HTTPS URL for the named Release manifest asset',
    )
    db_version = database_version(database, published_sha256)
    version, manifest_sha256 = manifest_identity(manifest)
    result = {
        'format': 'seer-portrait-corrections-index',
        'version': 1,
        'publication': {
            'database_sha256': published_sha256,
            'config_package_version': db_version,
        },
        'manifest': {
            'revision': version,
            'sha256': manifest_sha256,
            'url': manifest_url,
        },
    }
    return (json.dumps(result, indent=2) + '\n').encode('ascii')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, required=True)
    parser.add_argument('--database-sha256', required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--manifest-url', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = build_index(
        args.database, args.database_sha256, args.manifest, args.manifest_url
    )
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / INDEX_NAME).write_bytes(data)


if __name__ == '__main__':
    main()
