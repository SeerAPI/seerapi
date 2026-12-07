"""Build a deterministic calculator portrait supplement from verified local inputs."""

from __future__ import annotations

import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from PIL import Image

ROOT = Path(__file__).resolve().parent
LIMIT = 32 * 1024 * 1024


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verified_png(root: Path, record: dict) -> bytes:
    path = (root / record['path']).resolve()
    if not path.is_relative_to(root) or path.stat().st_size > LIMIT:
        msg = f'Invalid input path or size: {path}'
        raise ValueError(msg)
    data = path.read_bytes()
    if digest(data) != record['sha256']:
        msg = f'File SHA256 mismatch: {path}'
        raise ValueError(msg)
    with Image.open(BytesIO(data)) as image:
        if image.format != 'PNG' or image.width * image.height > 16_000_000:
            msg = f'Invalid PNG: {path}'
            raise ValueError(msg)
        pixels = digest(image.convert('RGBA').tobytes())
    if pixels != record['pixels_sha256']:
        msg = f'RGBA SHA256 mismatch: {path}'
        raise ValueError(msg)
    return data


def build(assets: Path, selected: set[int]) -> tuple[str, bytes]:
    manifest = json.loads((ROOT / 'manifest.json').read_bytes())
    evidence = json.loads((ROOT / 'evidence.json').read_bytes())
    sources = {row['id']: row for row in evidence['verified']}
    rows = {row['id']: row for row in manifest['corrections']}
    if len(rows) != len(manifest['corrections']) or rows.keys() != sources.keys():
        msg = 'Manifest and evidence have different or duplicate IDs'
        raise ValueError(msg)
    if selected - rows.keys():
        msg = f'Unknown display IDs: {sorted(selected - rows.keys())}'
        raise ValueError(msg)
    selected = selected or set(rows)
    images = {}
    for ident in sorted(selected):
        row = rows[ident]
        proof = sources[ident]
        expected = row['apply_if']
        original = proof['original']
        replacement = row['replacement']
        path = f'portraits/{ident}.png'
        if (
            original['pixels_sha256'] != expected['official_portrait_pixels_sha256']
            or original['bundle_hash'] != expected['official_portrait_bundle_hash']
            or row['official_model']['hashes'] != expected['model_bundle_hashes']
            or replacement['path'] != path
            or row['projection']['pixels_sha256'] != replacement['pixels_sha256']
        ):
            msg = f'Inconsistent evidence for display ID {ident}'
            raise ValueError(msg)
        verified_png(assets, original)
        images[path] = verified_png(
            assets, {**replacement, 'path': proof['replacement']['input_path']}
        )
    manifest['corrections'] = [rows[ident] for ident in sorted(selected)]
    encoded = json.dumps(manifest, ensure_ascii=False, indent=2).encode('utf-8')
    if len(encoded) + sum(map(len, images.values())) > LIMIT:
        msg = 'Package exceeds the calculator uncompressed size limit'
        raise ValueError(msg)
    data = BytesIO()
    with ZipFile(data, 'w') as archive:
        for name, payload in [('manifest.json', encoded), *images.items()]:
            archive.writestr(ZipInfo(name), payload, compress_type=ZIP_DEFLATED)
    version = manifest['patch_version']
    suffix = '' if selected == rows.keys() else '-' + digest(encoded)[:12]
    return f'seer-portrait-corrections-{version}{suffix}.zip', data.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--id', type=int, action='append', default=[])
    args = parser.parse_args()
    name, data = build(args.assets.resolve(), set(args.id))
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / name).write_bytes(data)
    (args.output / (name + '.sha256')).write_text(
        f'{digest(data)}  {name}\n', encoding='ascii'
    )


if __name__ == '__main__':
    main()
