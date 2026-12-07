"""Build a provider-neutral portrait directory from verified official inputs."""

from __future__ import annotations

import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path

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


def build(assets: Path, selected: set[int]) -> dict[str, bytes]:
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
        path = f'portrait-{ident}.png'
        if (
            original['pixels_sha256'] != expected['official_portrait_pixels_sha256']
            or original['bundle_hash'] != expected['official_portrait_bundle_hash']
            or row['official_model']['hashes'] != expected['model_bundle_hashes']
            or replacement['path'] != f'portraits/{ident}.png'
            or row['projection']['pixels_sha256'] != replacement['pixels_sha256']
        ):
            msg = f'Inconsistent evidence for display ID {ident}'
            raise ValueError(msg)
        verified_png(assets, original)
        images[path] = verified_png(
            assets, {**replacement, 'path': proof['replacement']['input_path']}
        )
        replacement['path'] = path
    manifest['format'] = 'seer-portrait-corrections'
    manifest['version'] = 1
    manifest['corrections'] = [rows[ident] for ident in sorted(selected)]
    encoded = (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode(
        'utf-8'
    )
    if len(encoded) + sum(map(len, images.values())) > LIMIT:
        msg = 'Package exceeds the calculator uncompressed size limit'
        raise ValueError(msg)
    files = {'manifest.json': encoded, **images}
    files['SHA256SUMS'] = ''.join(
        f'{digest(payload)}  {name}\n' for name, payload in sorted(files.items())
    ).encode('ascii')
    return files


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--id', type=int, action='append', default=[])
    args = parser.parse_args()
    files = build(args.assets.resolve(), set(args.id))
    args.output.mkdir(parents=True, exist_ok=True)
    if any(args.output.iterdir()):
        parser.error('--output must be an empty directory')
    for name, data in files.items():
        (args.output / name).write_bytes(data)


if __name__ == '__main__':
    main()
