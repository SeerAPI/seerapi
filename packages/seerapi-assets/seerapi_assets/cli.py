"""二进制资源补丁的命令行工具：生成视觉指纹、初始化补丁条目、审计与同步期物化。"""

import argparse
from collections.abc import Sequence
import json
from pathlib import Path
import sys
from typing import Any

from .declarations import validate_relative_path
from .fingerprint import (
    CorruptAssetError,
    MissingPatchDependencyError,
    VisualFingerprint,
    compute_visual_fingerprint,
)
from .patches import (
    AddMissingPatch,
    AliasPatch,
    AssetPatchError,
    AssetPatchReport,
    ReplacePatch,
    SwapPatch,
    audit_asset_patches,
    materialize_directory,
    materialize_release,
)
from .routes import resolve_public_path


def _write_json(payload: Any) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + '\n')


def _write_err(message: str) -> None:
    sys.stderr.write(message.rstrip('\n') + '\n')


def _format_report_text(report: AssetPatchReport) -> str:
    lines = [
        f'总计 {len(report.entries)} 条补丁：'
        f'生效 {report.applied_count} 条，跳过 {report.skipped_count} 条，'
        f'告警 {len(report.issues)} 条，写入文件 {len(report.actions)} 个。'
    ]
    for entry in report.entries:
        paths_label = ', '.join(entry.paths)
        lines.append(
            f'  [{entry.index}] {entry.status.upper():7s} {entry.op:11s} '
            f'{paths_label} — {entry.detail}'
        )
    if report.issues:
        lines.append('告警明细：')
        for issue in report.issues:
            lines.append(f'  - ({issue.kind}) {issue.message}')
    return '\n'.join(lines) + '\n'


def _validate_local_patch_file(patch_root: Path | None, file_rel: str) -> None:
    validate_relative_path(file_rel)
    if patch_root is None:
        return
    resolved_root = patch_root.resolve()
    patch_file = (resolved_root / file_rel).resolve()
    try:
        patch_file.relative_to(resolved_root)
    except ValueError as exc:
        raise AssetPatchError(f'补丁文件 {file_rel!r} 超出 patch_root 范围') from exc
    if not patch_file.is_file():
        raise AssetPatchError(f'补丁文件不存在：{patch_file}')
    compute_visual_fingerprint(patch_file)


def _cmd_fingerprint(args: argparse.Namespace) -> int:
    fp = compute_visual_fingerprint(Path(args.image))
    _write_json(fp.to_dict())
    return 0


def _cmd_init_swap(args: argparse.Namespace) -> int:
    if len(args.paths) < 2:
        raise AssetPatchError('init-swap 至少需要提供 2 个公开路径')
    upstream = Path(args.upstream).resolve()
    expect: dict[str, VisualFingerprint] = {}
    seen_sources: set[str] = set()
    for public_path in args.paths:
        resolved = resolve_public_path(public_path)
        if resolved.source_path in seen_sources:
            raise AssetPatchError(
                f'多个公开路径指向同一源文件：{resolved.source_path!r}'
            )
        seen_sources.add(resolved.source_path)
        src_file = upstream / resolved.source_path
        if not src_file.is_file():
            raise AssetPatchError(
                f'上游文件不存在：{src_file}（公开路径 {public_path!r}）'
            )
        expect[public_path] = compute_visual_fingerprint(src_file)

    entry = SwapPatch(
        paths=tuple(args.paths),
        expect=expect,
        reason=args.reason,
    )
    _write_json(entry.to_dict())
    return 0


def _cmd_init_replace(args: argparse.Namespace) -> int:
    resolved = resolve_public_path(args.public_path)
    patch_root = Path(args.patch_root) if args.patch_root else None
    _validate_local_patch_file(patch_root, args.file)

    upstream = Path(args.upstream).resolve()
    src_file = upstream / resolved.source_path
    if not src_file.is_file():
        raise AssetPatchError(
            f'上游文件不存在：{src_file}（若上游缺失请改用 init-add-missing）'
        )
    if args.corrupt:
        try:
            compute_visual_fingerprint(src_file)
        except CorruptAssetError:
            expect: VisualFingerprint | str = 'corrupt'
        else:
            raise AssetPatchError(
                f'上游文件 {src_file} 当前可正常解码，不能使用 --corrupt'
            )
    else:
        expect = compute_visual_fingerprint(src_file)

    entry = ReplacePatch(
        path=args.public_path,
        file=args.file,
        expect=expect,  # type: ignore[arg-type]
        reason=args.reason,
    )
    _write_json(entry.to_dict())
    return 0


def _cmd_init_add_missing(args: argparse.Namespace) -> int:
    resolved = resolve_public_path(args.public_path)
    patch_root = Path(args.patch_root) if args.patch_root else None
    _validate_local_patch_file(patch_root, args.file)

    if args.upstream:
        src_file = Path(args.upstream).resolve() / resolved.source_path
        if src_file.is_file():
            _write_err(
                f'警告：上游已存在 {src_file}，add_missing 在上游文件有效时会自动跳过。'
            )

    entry = AddMissingPatch(
        path=args.public_path,
        file=args.file,
        reason=args.reason,
    )
    _write_json(entry.to_dict())
    return 0


def _cmd_init_alias(args: argparse.Namespace) -> int:
    resolved_path = resolve_public_path(args.public_path)
    resolved_target = resolve_public_path(args.target_path)
    if resolved_path.source_path == resolved_target.source_path:
        raise AssetPatchError('path 与 target 指向同一底层源文件，无需创建 alias')

    upstream = Path(args.upstream).resolve()
    target_file = upstream / resolved_target.source_path
    if not target_file.is_file():
        raise AssetPatchError(f'引用目标上游文件不存在：{target_file}')
    target_fp = compute_visual_fingerprint(target_file)

    src_file = upstream / resolved_path.source_path
    if not src_file.is_file():
        expect: VisualFingerprint | str = 'missing'
    else:
        try:
            expect = compute_visual_fingerprint(src_file)
        except CorruptAssetError:
            expect = 'corrupt'

    entry = AliasPatch(
        path=args.public_path,
        target=args.target_path,
        expect=expect,  # type: ignore[arg-type]
        expect_target=target_fp if args.expect_target else None,
        reason=args.reason,
    )
    _write_json(entry.to_dict())
    return 0


def _cmd_audit(args: argparse.Namespace) -> int:
    report = audit_asset_patches(
        args.upstream,
        patch_root=args.patch_root,
        manifest_path=args.manifest,
        strict=False,
    )
    if args.json:
        _write_json(report.to_dict())
    else:
        sys.stdout.write(_format_report_text(report))
    if args.strict and report.has_issues:
        return 1
    return 0


def _cmd_materialize(args: argparse.Namespace) -> int:
    if args.release_id:
        result = materialize_release(
            args.upstream,
            args.output,
            release_id=args.release_id,
            patch_root=args.patch_root,
            manifest_path=args.manifest,
            report_path=args.report,
            keep_releases=args.keep_releases,
            strict=args.strict,
        )
        if args.json:
            payload = result.report.to_dict()
            payload['release'] = {
                'release_id': result.release_id,
                'release_dir': str(result.release_dir),
                'current_link': str(result.current_link),
                'linked_files': result.linked_files,
                'patched_files': result.patched_files,
                'pruned_releases': list(result.pruned_releases),
            }
            _write_json(payload)
        else:
            sys.stdout.write(
                f'已物化版本 {result.release_id} -> {result.release_dir} '
                f'（硬链接 {result.linked_files}，补丁覆写 {result.patched_files}）\n'
            )
            sys.stdout.write(_format_report_text(result.report))
        return 0

    report = materialize_directory(
        args.upstream,
        args.output,
        patch_root=args.patch_root,
        manifest_path=args.manifest,
        report_path=args.report,
        strict=args.strict,
    )
    if args.json:
        _write_json(report.to_dict())
    else:
        sys.stdout.write(_format_report_text(report))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='seerapi-assets',
        description='SeerAPI 二进制素材补丁校验、指纹生成与同步期物化工具',
    )
    sub = parser.add_subparsers(dest='command', required=True)

    p_fp = sub.add_parser('fingerprint', help='计算单张图片的视觉指纹 JSON')
    p_fp.add_argument('image', help='PNG 图片文件路径')
    p_fp.set_defaults(handler=_cmd_fingerprint)

    p_swap = sub.add_parser('init-swap', help='生成 swap 补丁条目 JSON')
    p_swap.add_argument('paths', nargs='+', help='参与互换的公开路径列表（至少 2 个）')
    p_swap.add_argument('--upstream', required=True, help='纯净上游素材仓库目录')
    p_swap.add_argument('--reason', default='', help='补丁说明')
    p_swap.set_defaults(handler=_cmd_init_swap)

    p_rep = sub.add_parser('init-replace', help='生成 replace 补丁条目 JSON')
    p_rep.add_argument('public_path', help='公开资源路径，例如 mintmark/40512.png')
    p_rep.add_argument(
        'file', help='补丁目录内的相对文件路径，例如 files/mintmark/40512.png'
    )
    p_rep.add_argument('--upstream', required=True, help='纯净上游素材仓库目录')
    p_rep.add_argument(
        '--patch-root', default=None, help='补丁根目录（提供时同时校验补丁 PNG）'
    )
    p_rep.add_argument(
        '--corrupt',
        action='store_true',
        help='将前置条件设为 corrupt（适用于上游文件损坏无法解码的场景）',
    )
    p_rep.add_argument('--reason', default='', help='补丁说明')
    p_rep.set_defaults(handler=_cmd_init_replace)

    p_add = sub.add_parser('init-add-missing', help='生成 add_missing 补丁条目 JSON')
    p_add.add_argument('public_path', help='公开资源路径，例如 pet/5432/head.png')
    p_add.add_argument(
        'file', help='补丁目录内的相对文件路径，例如 files/pet/head/5432.png'
    )
    p_add.add_argument(
        '--upstream', default=None, help='可选上游目录（检查目标是否已存在）'
    )
    p_add.add_argument(
        '--patch-root', default=None, help='补丁根目录（提供时同时校验补丁 PNG）'
    )
    p_add.add_argument('--reason', default='', help='补丁说明')
    p_add.set_defaults(handler=_cmd_init_add_missing)

    p_alias = sub.add_parser('init-alias', help='生成 alias 补丁条目 JSON')
    p_alias.add_argument('public_path', help='待覆写或补充的公开路径')
    p_alias.add_argument('target_path', help='要复用其上游源文件的公开路径')
    p_alias.add_argument('--upstream', required=True, help='纯净上游素材仓库目录')
    p_alias.add_argument(
        '--expect-target',
        action='store_true',
        help='同时记录引用目标的视觉指纹，防止目标变化后误复用',
    )
    p_alias.add_argument('--reason', default='', help='补丁说明')
    p_alias.set_defaults(handler=_cmd_init_alias)

    p_audit = sub.add_parser('audit', help='对上游目录执行只读补丁审计')
    p_audit.add_argument('--upstream', required=True, help='纯净上游素材仓库目录')
    p_audit.add_argument(
        '--patch-root', default=None, help='素材补丁根目录（默认读取其 manifest.json）'
    )
    p_audit.add_argument('--manifest', default=None, help='显式指定 manifest.json 路径')
    p_audit.add_argument('--json', action='store_true', help='以 JSON 格式输出审计报告')
    p_audit.add_argument(
        '--strict',
        action='store_true',
        help='存在任何告警（stale / mismatch / corrupt / missing）时返回非零退出码',
    )
    p_audit.set_defaults(handler=_cmd_audit)

    p_mat = sub.add_parser(
        'materialize', help='将上游资源与生效补丁物化为可服务的素材目录'
    )
    p_mat.add_argument('--upstream', required=True, help='纯净上游素材仓库目录')
    p_mat.add_argument(
        '--output',
        required=True,
        help='输出目录（指定 --release-id 时为 served 根目录）',
    )
    p_mat.add_argument(
        '--patch-root',
        default=None,
        help='素材补丁根目录（不存在 manifest.json 时视为 0 补丁）',
    )
    p_mat.add_argument('--manifest', default=None, help='显式指定 manifest.json 路径')
    p_mat.add_argument(
        '--release-id',
        default=None,
        help='启用原子版本目录模式，物化到 <output>/releases/<release-id> 并原子切换 current 相对软链',
    )
    p_mat.add_argument(
        '--keep-releases',
        type=int,
        default=2,
        help='原子版本模式下保留的历史版本目录数（默认 2）',
    )
    p_mat.add_argument('--report', default=None, help='将审计报告 JSON 写入指定路径')
    p_mat.add_argument('--json', action='store_true', help='以 JSON 格式输出结果')
    p_mat.add_argument(
        '--strict',
        action='store_true',
        help='存在任何补丁告警时中止物化并返回非零退出码',
    )
    p_mat.set_defaults(handler=_cmd_materialize)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.handler(args))
    except (
        AssetPatchError,
        CorruptAssetError,
        MissingPatchDependencyError,
        ValueError,
    ) as exc:
        _write_err(f'错误：{exc}')
        return 2


def run_cli() -> None:
    raise SystemExit(main())
