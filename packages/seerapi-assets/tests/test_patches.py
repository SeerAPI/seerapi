"""验证二进制素材补丁清单校验、视觉指纹抗噪声比对、同步期物化与 CLI。"""

from io import BytesIO
import json
import os
from pathlib import Path
from typing import Any

import pytest

from seerapi_assets import (
    ASSET_PATCH_SCHEMA,
    AssetPatchError,
    CorruptAssetError,
    VisualFingerprint,
    audit_asset_patches,
    compare_fingerprints,
    compute_visual_fingerprint,
    materialize_directory,
    materialize_release,
    parse_asset_patch_manifest,
    resolve_public_path,
)
from seerapi_assets.cli import main as cli_main
from seerapi_assets.fingerprint import BOX16_BYTE_LEN, encode_box16

try:
    from PIL import Image, PngImagePlugin
except ImportError:  # pragma: no cover - 无 Pillow 环境下仅运行纯契约测试
    Image = None  # type: ignore[assignment]
    PngImagePlugin = None  # type: ignore[assignment]

requires_pillow = pytest.mark.skipif(
    Image is None, reason='需要安装可选依赖 seerapi-assets[patch] (Pillow)'
)


def _make_pattern_image(
    size: tuple[int, int] = (128, 128),
    *,
    palette: str = 'red_diag',
    transparent_rgb: tuple[int, int, int] = (0, 0, 0),
) -> Any:
    """生成带透明背景与鲜明前景几何图案的测试图像。"""
    assert Image is not None
    w, h = size
    img = Image.new('RGBA', (w, h), (*transparent_rgb, 0))
    px = img.load()
    assert px is not None
    for y in range(h):
        for x in range(w):
            in_border = x < w // 8 or x >= w - w // 8 or y < h // 8 or y >= h - h // 8
            if in_border:
                px[x, y] = (*transparent_rgb, 0)
                continue
            if palette == 'red_diag':
                if x + y < (w + h) // 2:
                    px[x, y] = (220, 40, 40, 255)
                else:
                    px[x, y] = (240, 180, 60, 255)
            elif palette == 'blue_circle':
                cx, cy = w / 2, h / 2
                dist2 = (x - cx) ** 2 + (y - cy) ** 2
                if dist2 < (min(w, h) * 0.3) ** 2:
                    px[x, y] = (30, 110, 230, 255)
                else:
                    px[x, y] = (180, 220, 250, 255)
            elif palette == 'green_stripe':
                if (y // 16) % 2 == 0:
                    px[x, y] = (30, 190, 80, 255)
                else:
                    px[x, y] = (20, 80, 40, 255)
            else:
                px[x, y] = (140, 50, 210, 255)
    return img


def _save_png_bytes(
    img: Any,
    *,
    compress_level: int = 6,
    text_chunk: tuple[str, str] | None = None,
) -> bytes:
    assert PngImagePlugin is not None
    buf = BytesIO()
    pnginfo = None
    if text_chunk is not None:
        pnginfo = PngImagePlugin.PngInfo()
        pnginfo.add_text(text_chunk[0], text_chunk[1])
    img.save(buf, format='PNG', compress_level=compress_level, pnginfo=pnginfo)
    return buf.getvalue()


def _write_upstream_public(upstream: Path, public_path: str, data: bytes) -> Path:
    resolved = resolve_public_path(public_path)
    target = upstream / resolved.source_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return target


def _write_manifest(patch_root: Path, patches: list[dict]) -> Path:
    patch_root.mkdir(parents=True, exist_ok=True)
    manifest_file = patch_root / 'manifest.json'
    manifest_file.write_text(
        json.dumps(
            {'schema': ASSET_PATCH_SCHEMA, 'patches': patches},
            ensure_ascii=False,
            indent=2,
        ),
        encoding='utf-8',
    )
    return manifest_file


def _dummy_fp(fill: int = 10) -> dict:
    return {
        'size': [64, 64],
        'box16': encode_box16(bytes([fill]) * BOX16_BYTE_LEN),
    }


class TestManifestValidation:
    """静态清单 Schema、路由反查与底层写冲突校验。"""

    def test_valid_manifest_all_ops(self):
        manifest = parse_asset_patch_manifest(
            {
                'schema': ASSET_PATCH_SCHEMA,
                'patches': [
                    {
                        'op': 'add_missing',
                        'path': 'pet/5432/head.png',
                        'file': 'files/pet/head/5432.png',
                        'reason': '漏打包补充',
                    },
                    {
                        'op': 'replace',
                        'path': 'mintmark/40512.png',
                        'file': 'files/mintmark/40512.png',
                        'expect': _dummy_fp(20),
                    },
                    {
                        'op': 'swap',
                        'paths': ['pet/101/head.png', 'pet/102/head.png'],
                        'expect': {
                            'pet/101/head.png': _dummy_fp(30),
                            'pet/102/head.png': _dummy_fp(40),
                        },
                    },
                    {
                        'op': 'alias',
                        'path': 'effect/abnormal/9.png',
                        'target': 'effect/abnormal/10.png',
                        'expect': 'missing',
                        'expect_target': _dummy_fp(50),
                    },
                ],
            }
        )
        assert len(manifest.patches) == 4
        # 序列化往返等价
        reparsed = parse_asset_patch_manifest(manifest.to_dict())
        assert reparsed == manifest

    def test_rejects_cross_route_same_source_write_conflict(self):
        # equip/100/icon.png 与 item/1/100.png 均映射到 item/cloth/icon/100.png。
        with pytest.raises(AssetPatchError, match='补丁写冲突'):
            parse_asset_patch_manifest(
                {
                    'schema': ASSET_PATCH_SCHEMA,
                    'patches': [
                        {
                            'op': 'add_missing',
                            'path': 'equip/100/icon.png',
                            'file': 'files/a.png',
                        },
                        {
                            'op': 'add_missing',
                            'path': 'item/1/100.png',
                            'file': 'files/b.png',
                        },
                    ],
                }
            )

    def test_rejects_self_alias_across_aliased_routes(self):
        with pytest.raises(AssetPatchError, match='同一源文件'):
            parse_asset_patch_manifest(
                {
                    'schema': ASSET_PATCH_SCHEMA,
                    'patches': [
                        {
                            'op': 'alias',
                            'path': 'equip/100/icon.png',
                            'target': 'item/1/100.png',
                            'expect': 'missing',
                        }
                    ],
                }
            )

    def test_rejects_swap_mismatched_expect_keys_and_invalid_schema(self):
        with pytest.raises(AssetPatchError, match='schema'):
            parse_asset_patch_manifest({'schema': 'wrong/v0', 'patches': []})

        with pytest.raises(AssetPatchError, match='一一对应'):
            parse_asset_patch_manifest(
                {
                    'schema': ASSET_PATCH_SCHEMA,
                    'patches': [
                        {
                            'op': 'swap',
                            'paths': ['pet/1/head.png', 'pet/2/head.png'],
                            'expect': {'pet/1/head.png': _dummy_fp(1)},
                        }
                    ],
                }
            )

    def test_rejects_path_traversal_and_unknown_route(self):
        with pytest.raises(AssetPatchError, match='路径无效'):
            parse_asset_patch_manifest(
                {
                    'schema': ASSET_PATCH_SCHEMA,
                    'patches': [
                        {
                            'op': 'add_missing',
                            'path': 'pet/1/head.png',
                            'file': '../outside.png',
                        }
                    ],
                }
            )

        with pytest.raises(AssetPatchError, match='路径无效'):
            parse_asset_patch_manifest(
                {
                    'schema': ASSET_PATCH_SCHEMA,
                    'patches': [
                        {
                            'op': 'add_missing',
                            'path': 'unknown/1.png',
                            'file': 'files/1.png',
                        }
                    ],
                }
            )


@requires_pillow
class TestVisualFingerprint:
    """验证视觉指纹对纯重压缩、透明区噪点、Atlas 漂移、4px 补边、真实修图与坏图的区分度。"""

    def test_pure_reencode_and_transparent_rgb_noise_exact_match(self):
        img1 = _make_pattern_image(
            (128, 128), palette='red_diag', transparent_rgb=(0, 0, 0)
        )
        img2 = _make_pattern_image(
            (128, 128), palette='red_diag', transparent_rgb=(255, 12, 200)
        )
        png1 = _save_png_bytes(img1, compress_level=1)
        png2 = _save_png_bytes(
            img2, compress_level=9, text_chunk=('Software', 'repacked')
        )
        assert png1 != png2

        fp1 = compute_visual_fingerprint(png1)
        fp2 = compute_visual_fingerprint(png2)
        cmp_res = compare_fingerprints(fp1, fp2)
        assert cmp_res.matched is True
        assert cmp_res.exact_pixel_match is True
        assert cmp_res.mae == 0.0
        assert cmp_res.max_cell_diff == 0

    def test_atlas_block_compression_drift_matches_within_tolerance(self):
        base = _make_pattern_image((128, 128), palette='red_diag')
        drifted = base.copy()
        px = drifted.load()
        assert px is not None
        for y in range(128):
            for x in range(128):
                r, g, b, a = px[x, y]
                if a == 0:
                    # 模拟透明区隐形 RGB 噪点。
                    px[x, y] = ((x * 37) % 256, (y * 53) % 256, 199, 0)
                else:
                    # 模拟 4×4 压缩块 ±2 级别的微弱色彩漂移。
                    delta = ((x // 4 + y // 4) % 5) - 2
                    px[x, y] = (
                        max(0, min(255, r + delta)),
                        max(0, min(255, g - delta)),
                        max(0, min(255, b + delta)),
                        a,
                    )

        fp_base = compute_visual_fingerprint(_save_png_bytes(base))
        fp_drift = compute_visual_fingerprint(_save_png_bytes(drifted))
        cmp_res = compare_fingerprints(fp_base, fp_drift)
        assert cmp_res.matched is True
        assert cmp_res.exact_pixel_match is False
        assert cmp_res.reason == 'within_visual_tolerance'
        assert cmp_res.mae <= 1.75

    def test_4px_alignment_padding_matches_within_tolerance(self):
        base = _make_pattern_image((510, 510), palette='blue_circle')
        padded = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
        padded.paste(base, (0, 0))

        fp_base = compute_visual_fingerprint(_save_png_bytes(base))
        fp_padded = compute_visual_fingerprint(_save_png_bytes(padded))
        cmp_res = compare_fingerprints(fp_base, fp_padded)
        assert cmp_res.matched is True
        assert cmp_res.size_delta == (2, 2)

    def test_local_visual_edit_and_art_replacement_do_not_match(self):
        base = _make_pattern_image((128, 128), palette='red_diag')
        # 模拟局部修图：在左上有效区域重绘一块高对比徽章。
        edited = base.copy()
        px = edited.load()
        assert px is not None
        for y in range(24, 56):
            for x in range(24, 56):
                px[x, y] = (15, 220, 240, 255)

        different = _make_pattern_image((128, 128), palette='blue_circle')
        resized = _make_pattern_image((200, 200), palette='red_diag')

        fp_base = compute_visual_fingerprint(_save_png_bytes(base))
        cmp_edit = compare_fingerprints(
            fp_base, compute_visual_fingerprint(_save_png_bytes(edited))
        )
        cmp_diff = compare_fingerprints(
            fp_base, compute_visual_fingerprint(_save_png_bytes(different))
        )
        cmp_resize = compare_fingerprints(
            fp_base, compute_visual_fingerprint(_save_png_bytes(resized))
        )

        assert cmp_edit.matched is False
        assert cmp_diff.matched is False
        assert cmp_diff.mae > 20.0
        assert cmp_resize.matched is False
        assert cmp_resize.reason == 'size_changed'

    def test_strict_decode_rejects_corrupted_png(self):
        valid = _save_png_bytes(_make_pattern_image((64, 64), palette='green_stripe'))
        # 截断后半段模拟损坏 IDAT 流。
        truncated = valid[: len(valid) // 2]
        # 翻转 IDAT 中间字节模拟等长损坏流（如历史提交 593e4eb238）。
        mutated = bytearray(valid)
        mid = len(mutated) // 2
        mutated[mid] ^= 0xFF
        mutated[mid + 1] ^= 0xAA

        for bad in (b'', b'not a png', truncated, bytes(mutated)):
            with pytest.raises(CorruptAssetError):
                compute_visual_fingerprint(bad)


@requires_pillow
class TestPatchOperationsAndMaterialization:
    """验证 4 类补丁语义、失配自动跳过、坏图防护与原子版本物化。"""

    def test_add_missing_applies_skips_when_upstream_adds_and_protects_corrupt(
        self, tmp_path: Path
    ):
        upstream = tmp_path / 'upstream'
        patch_root = tmp_path / 'patch' / 'assets'
        upstream.mkdir()
        (patch_root / 'files').mkdir(parents=True)

        supplement_png = _save_png_bytes(_make_pattern_image(palette='green_stripe'))
        official_png = _save_png_bytes(_make_pattern_image(palette='blue_circle'))
        (patch_root / 'files' / '5432.png').write_bytes(supplement_png)
        _write_manifest(
            patch_root,
            [
                {
                    'op': 'add_missing',
                    'path': 'pet/5432/head.png',
                    'file': 'files/5432.png',
                }
            ],
        )

        # 1. 上游缺失 -> 应用补充图
        out1 = tmp_path / 'out1'
        report1 = materialize_directory(upstream, out1, patch_root=patch_root)
        assert report1.applied_count == 1
        assert report1.issues == []
        rel_src = resolve_public_path('pet/5432/head.png').source_path
        assert (out1 / rel_src).read_bytes() == supplement_png

        # 2. 上游新增损坏 PNG -> 继续保留补充图并上报 upstream_corrupt
        _write_upstream_public(upstream, 'pet/5432/head.png', official_png[:24])
        out2 = tmp_path / 'out2'
        report2 = materialize_directory(upstream, out2, patch_root=patch_root)
        assert report2.applied_count == 1
        assert [i.kind for i in report2.issues] == ['upstream_corrupt']
        assert (out2 / rel_src).read_bytes() == supplement_png

        # 3. 上游新增有效 PNG -> 自动跳过并标记 stale，输出官方图
        _write_upstream_public(upstream, 'pet/5432/head.png', official_png)
        out3 = tmp_path / 'out3'
        report3 = materialize_directory(upstream, out3, patch_root=patch_root)
        assert report3.applied_count == 0
        assert report3.skipped_count == 1
        assert [i.kind for i in report3.issues] == ['stale']
        assert (out3 / rel_src).read_bytes() == official_png

        with pytest.raises(AssetPatchError, match='严格校验失败'):
            audit_asset_patches(upstream, patch_root=patch_root, strict=True)

    def test_swap_atomic_group_and_auto_skip_on_partial_upstream_fix(
        self, tmp_path: Path
    ):
        upstream = tmp_path / 'upstream'
        patch_root = tmp_path / 'patch' / 'assets'

        img_a = _save_png_bytes(_make_pattern_image(palette='red_diag'))
        img_b = _save_png_bytes(_make_pattern_image(palette='blue_circle'))
        img_c = _save_png_bytes(_make_pattern_image(palette='green_stripe'))
        _write_upstream_public(upstream, 'pet/101/head.png', img_a)
        _write_upstream_public(upstream, 'pet/102/head.png', img_b)

        fp_a = compute_visual_fingerprint(img_a)
        fp_b = compute_visual_fingerprint(img_b)
        _write_manifest(
            patch_root,
            [
                {
                    'op': 'swap',
                    'paths': ['pet/101/head.png', 'pet/102/head.png'],
                    'expect': {
                        'pet/101/head.png': fp_a.to_dict(),
                        'pet/102/head.png': fp_b.to_dict(),
                    },
                }
            ],
        )

        # 1. 两侧均匹配 -> 成功互换
        out1 = tmp_path / 'out1'
        report1 = materialize_directory(upstream, out1, patch_root=patch_root)
        assert report1.applied_count == 1
        src_101 = resolve_public_path('pet/101/head.png').source_path
        src_102 = resolve_public_path('pet/102/head.png').source_path
        assert (out1 / src_101).read_bytes() == img_b
        assert (out1 / src_102).read_bytes() == img_a

        # 2. 仅一侧视觉变化 -> 整组原子跳过，避免只换一半
        _write_upstream_public(upstream, 'pet/102/head.png', img_c)
        out2 = tmp_path / 'out2'
        report2 = materialize_directory(upstream, out2, patch_root=patch_root)
        assert report2.applied_count == 0
        assert report2.skipped_count == 1
        assert [i.kind for i in report2.issues] == ['expect_mismatch']
        assert (out2 / src_101).read_bytes() == img_a
        assert (out2 / src_102).read_bytes() == img_c

    def test_replace_and_alias_cover_corrupt_and_target_guards(self, tmp_path: Path):
        upstream = tmp_path / 'upstream'
        patch_root = tmp_path / 'patch' / 'assets'
        (patch_root / 'files').mkdir(parents=True)

        bad_icon = _save_png_bytes(_make_pattern_image(palette='red_diag'))
        fixed_icon = _save_png_bytes(_make_pattern_image(palette='green_stripe'))
        donor_icon = _save_png_bytes(_make_pattern_image(palette='blue_circle'))
        corrupt_bytes = bad_icon[:20]

        (patch_root / 'files' / 'fixed.png').write_bytes(fixed_icon)
        _write_upstream_public(upstream, 'mintmark/40512.png', corrupt_bytes)
        _write_upstream_public(upstream, 'effect/abnormal/10.png', donor_icon)

        donor_fp = compute_visual_fingerprint(donor_icon)
        _write_manifest(
            patch_root,
            [
                {
                    'op': 'replace',
                    'path': 'mintmark/40512.png',
                    'file': 'files/fixed.png',
                    'expect': 'corrupt',
                },
                {
                    'op': 'alias',
                    'path': 'effect/abnormal/9.png',
                    'target': 'effect/abnormal/10.png',
                    'expect': 'missing',
                    'expect_target': donor_fp.to_dict(),
                },
            ],
        )

        out1 = tmp_path / 'out1'
        report1 = materialize_directory(upstream, out1, patch_root=patch_root)
        assert report1.applied_count == 2
        assert report1.issues == []
        assert (
            out1 / resolve_public_path('mintmark/40512.png').source_path
        ).read_bytes() == fixed_icon
        assert (
            out1 / resolve_public_path('effect/abnormal/9.png').source_path
        ).read_bytes() == donor_icon

        # 当上游修复了损坏图标且 alias 引用目标发生变化时，两条补丁均自动跳过。
        _write_upstream_public(upstream, 'mintmark/40512.png', bad_icon)
        _write_upstream_public(upstream, 'effect/abnormal/10.png', fixed_icon)
        out2 = tmp_path / 'out2'
        report2 = materialize_directory(upstream, out2, patch_root=patch_root)
        assert report2.applied_count == 0
        assert report2.skipped_count == 2
        assert {i.kind for i in report2.issues} == {'stale', 'expect_mismatch'}

    def test_materialize_release_uses_hardlinks_relative_symlink_and_prunes(
        self, tmp_path: Path
    ):
        upstream = tmp_path / 'upstream'
        patch_root = tmp_path / 'patch' / 'assets'
        served = tmp_path / 'served'

        # 放入 .git 目录，验证不会被暴露到物化目录中。
        (upstream / '.git').mkdir(parents=True)
        (upstream / '.git' / 'config').write_text('[core]\n', encoding='utf-8')

        img_a = _save_png_bytes(_make_pattern_image(palette='red_diag'))
        img_b = _save_png_bytes(_make_pattern_image(palette='blue_circle'))
        img_untouched = _save_png_bytes(_make_pattern_image(palette='green_stripe'))

        src_a = _write_upstream_public(upstream, 'pet/101/head.png', img_a)
        src_b = _write_upstream_public(upstream, 'pet/102/head.png', img_b)
        src_ok = _write_upstream_public(upstream, 'pet/103/head.png', img_untouched)

        _write_manifest(
            patch_root,
            [
                {
                    'op': 'swap',
                    'paths': ['pet/101/head.png', 'pet/102/head.png'],
                    'expect': {
                        'pet/101/head.png': compute_visual_fingerprint(img_a).to_dict(),
                        'pet/102/head.png': compute_visual_fingerprint(img_b).to_dict(),
                    },
                }
            ],
        )

        r1 = materialize_release(
            upstream, served, release_id='rev1', patch_root=patch_root, keep_releases=2
        )
        assert r1.linked_files == 1
        assert r1.patched_files == 2
        assert os.readlink(r1.current_link) == 'releases/rev1'
        assert not (r1.release_dir / '.git').exists()
        assert (served / 'patch-report.json').is_file()

        # 未命中的文件应通过硬链接共享 inode；命中的补丁文件应为全新副本（独立 inode）。
        rel_a = resolve_public_path('pet/101/head.png').source_path
        rel_b = resolve_public_path('pet/102/head.png').source_path
        rel_ok = resolve_public_path('pet/103/head.png').source_path
        assert os.stat(r1.release_dir / rel_ok).st_ino == os.stat(src_ok).st_ino
        assert os.stat(r1.release_dir / rel_a).st_ino != os.stat(src_b).st_ino
        assert os.stat(r1.release_dir / rel_b).st_ino != os.stat(src_a).st_ino

        # 连续发布 rev2、rev3（keep_releases=2），验证自动清理 rev1 且不删除活跃版本。
        r2 = materialize_release(
            upstream, served, release_id='rev2', patch_root=patch_root, keep_releases=2
        )
        r3 = materialize_release(
            upstream, served, release_id='rev3', patch_root=patch_root, keep_releases=2
        )
        assert os.readlink(served / 'current') == 'releases/rev3'
        assert r1.release_dir.exists() is False
        assert r2.release_dir.exists() is True
        assert r3.release_dir.exists() is True
        assert 'rev1' in r3.pruned_releases

        # 同名 release_id 重复物化时分配新后缀，不破坏当前活跃目录。
        r3_dup = materialize_release(
            upstream, served, release_id='rev3', patch_root=patch_root, keep_releases=2
        )
        assert r3_dup.release_id.startswith('rev3-')
        assert os.readlink(served / 'current') == f'releases/{r3_dup.release_id}'


@requires_pillow
class TestCliWorkflow:
    """验证 seerapi-assets CLI 的指纹、初始化、审计与物化子命令。"""

    def test_cli_init_audit_and_materialize_end_to_end(self, tmp_path: Path, capsys):
        upstream = tmp_path / 'upstream'
        patch_root = tmp_path / 'patch' / 'assets'
        (patch_root / 'files').mkdir(parents=True)

        img_a = _save_png_bytes(_make_pattern_image(palette='red_diag'))
        img_b = _save_png_bytes(_make_pattern_image(palette='blue_circle'))
        img_sup = _save_png_bytes(_make_pattern_image(palette='green_stripe'))
        _write_upstream_public(upstream, 'pet/101/head.png', img_a)
        _write_upstream_public(upstream, 'pet/102/head.png', img_b)
        sup_file = patch_root / 'files' / '5432.png'
        sup_file.write_bytes(img_sup)

        # 1. fingerprint
        assert cli_main(['fingerprint', str(sup_file)]) == 0
        fp_out = json.loads(capsys.readouterr().out)
        assert VisualFingerprint.from_dict(fp_out).size == (128, 128)

        # 2. init-swap
        assert (
            cli_main(
                [
                    'init-swap',
                    'pet/101/head.png',
                    'pet/102/head.png',
                    '--upstream',
                    str(upstream),
                    '--reason',
                    '头像互换',
                ]
            )
            == 0
        )
        swap_entry = json.loads(capsys.readouterr().out)
        assert swap_entry['op'] == 'swap'

        # 3. init-add-missing
        assert (
            cli_main(
                [
                    'init-add-missing',
                    'pet/5432/head.png',
                    'files/5432.png',
                    '--upstream',
                    str(upstream),
                    '--patch-root',
                    str(patch_root),
                ]
            )
            == 0
        )
        add_entry = json.loads(capsys.readouterr().out)
        assert add_entry['op'] == 'add_missing'

        # 4. init-alias（自动识别缺失）
        assert (
            cli_main(
                [
                    'init-alias',
                    'pet/999/head.png',
                    'pet/102/head.png',
                    '--upstream',
                    str(upstream),
                    '--expect-target',
                ]
            )
            == 0
        )
        alias_entry = json.loads(capsys.readouterr().out)
        assert alias_entry['expect'] == 'missing'
        assert 'expect_target' in alias_entry

        _write_manifest(patch_root, [swap_entry, add_entry, alias_entry])

        # 5. audit --strict --json
        assert (
            cli_main(
                [
                    'audit',
                    '--upstream',
                    str(upstream),
                    '--patch-root',
                    str(patch_root),
                    '--strict',
                    '--json',
                ]
            )
            == 0
        )
        audit_json = json.loads(capsys.readouterr().out)
        assert audit_json['summary']['applied'] == 3
        assert audit_json['summary']['issues'] == 0

        # 6. materialize --release-id
        served = tmp_path / 'served'
        assert (
            cli_main(
                [
                    'materialize',
                    '--upstream',
                    str(upstream),
                    '--patch-root',
                    str(patch_root),
                    '--output',
                    str(served),
                    '--release-id',
                    'v1',
                    '--json',
                ]
            )
            == 0
        )
        mat_json = json.loads(capsys.readouterr().out)
        assert mat_json['release']['release_id'] == 'v1'
        assert mat_json['summary']['applied'] == 3
