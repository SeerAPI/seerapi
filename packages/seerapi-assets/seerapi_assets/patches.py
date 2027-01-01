"""二进制资源声明式补丁清单、视觉校验审计与同步期物化引擎。"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
import errno
import json
import os
from pathlib import Path
import re
import shutil
import time
from typing import Any, Literal, TypeAlias
import uuid

from .declarations import AssetRoute, validate_relative_path
from .fingerprint import (
    DEFAULT_TOLERANCE,
    CorruptAssetError,
    FingerprintComparison,
    FingerprintTolerance,
    VisualFingerprint,
    compare_fingerprints,
    compute_visual_fingerprint,
)
from .routes import ASSET_ROUTES, resolve_public_path

ASSET_PATCH_SCHEMA = 'seerapi-asset-patch/v1'
ASSET_PATCH_REPORT_SCHEMA = 'seerapi-asset-patch-report/v1'
DEFAULT_MANIFEST_FILENAME = 'manifest.json'

_RELEASE_ID_RE = re.compile(r'\A[A-Za-z0-9._-]+\Z')
_IGNORED_UPSTREAM_TOP_DIRS = frozenset({'.git', '.github'})

AssetPatchOpName: TypeAlias = Literal['add_missing', 'replace', 'swap', 'alias']
AssetPatchIssueKind: TypeAlias = Literal[
    'stale',
    'expect_mismatch',
    'missing_upstream',
    'missing_target',
    'upstream_corrupt',
]
FingerprintProvider: TypeAlias = Callable[[Path], VisualFingerprint]


class AssetPatchError(ValueError):
    """补丁清单格式无效、路径冲突、补丁文件缺失/损坏或严格校验失败。"""


@dataclass(frozen=True, slots=True)
class AddMissingPatch:
    """上游资源缺失时使用人工提供的 PNG 补充；上游新增有效资源后自动跳过。"""

    path: str
    file: str
    reason: str = ''
    op: Literal['add_missing'] = 'add_missing'

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            'op': self.op,
            'path': self.path,
            'file': self.file,
        }
        if self.reason:
            payload['reason'] = self.reason
        return payload


@dataclass(frozen=True, slots=True)
class ReplacePatch:
    """上游资源存在但内容错误/损坏时，使用人工 PNG 覆写；上游变化后自动跳过。"""

    path: str
    file: str
    expect: VisualFingerprint | Literal['corrupt']
    reason: str = ''
    op: Literal['replace'] = 'replace'

    def to_dict(self) -> dict[str, Any]:
        expect_val: Any = (
            self.expect if isinstance(self.expect, str) else self.expect.to_dict()
        )
        payload: dict[str, Any] = {
            'op': self.op,
            'path': self.path,
            'file': self.file,
            'expect': expect_val,
        }
        if self.reason:
            payload['reason'] = self.reason
        return payload


@dataclass(frozen=True, slots=True)
class SwapPatch:
    """互换两个（或循环轮换多个）上游资源；任一图片视觉变化则整组自动跳过。"""

    paths: tuple[str, ...]
    expect: dict[str, VisualFingerprint]
    reason: str = ''
    op: Literal['swap'] = 'swap'

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            'op': self.op,
            'paths': list(self.paths),
            'expect': {path: fp.to_dict() for path, fp in self.expect.items()},
        }
        if self.reason:
            payload['reason'] = self.reason
        return payload


@dataclass(frozen=True, slots=True)
class AliasPatch:
    """让公开路径 ``path`` 复用另一公开路径 ``target`` 的上游源文件。"""

    path: str
    target: str
    expect: VisualFingerprint | Literal['missing', 'corrupt']
    expect_target: VisualFingerprint | None = None
    reason: str = ''
    op: Literal['alias'] = 'alias'

    def to_dict(self) -> dict[str, Any]:
        expect_val: Any = (
            self.expect if isinstance(self.expect, str) else self.expect.to_dict()
        )
        payload: dict[str, Any] = {
            'op': self.op,
            'path': self.path,
            'target': self.target,
            'expect': expect_val,
        }
        if self.expect_target is not None:
            payload['expect_target'] = self.expect_target.to_dict()
        if self.reason:
            payload['reason'] = self.reason
        return payload


AssetPatchEntry: TypeAlias = AddMissingPatch | ReplacePatch | SwapPatch | AliasPatch


@dataclass(frozen=True, slots=True)
class AssetPatchManifest:
    """已通过静态路由与写冲突校验的二进制素材补丁清单。"""

    schema: str = ASSET_PATCH_SCHEMA
    patches: tuple[AssetPatchEntry, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            'schema': self.schema,
            'patches': [entry.to_dict() for entry in self.patches],
        }


@dataclass(frozen=True, slots=True)
class AssetPatchIssue:
    kind: AssetPatchIssueKind
    index: int
    op: AssetPatchOpName
    paths: tuple[str, ...]
    message: str

    def to_dict(self) -> dict[str, Any]:
        return {
            'kind': self.kind,
            'index': self.index,
            'op': self.op,
            'paths': list(self.paths),
            'message': self.message,
        }


@dataclass(frozen=True, slots=True)
class AssetPatchEntryResult:
    index: int
    op: AssetPatchOpName
    paths: tuple[str, ...]
    status: Literal['applied', 'skipped']
    detail: str
    comparisons: dict[str, FingerprintComparison] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            'index': self.index,
            'op': self.op,
            'paths': list(self.paths),
            'status': self.status,
            'detail': self.detail,
        }
        if self.comparisons:
            payload['comparisons'] = {
                path: cmp.to_dict() for path, cmp in self.comparisons.items()
            }
        return payload


@dataclass(frozen=True, slots=True)
class MaterializeAction:
    """物化阶段需要写入目标目录的单条文件覆写/补充动作。"""

    source_path: str
    origin_kind: Literal['upstream', 'patch']
    origin_path: Path
    op: AssetPatchOpName
    public_path: str


@dataclass(slots=True)
class AssetPatchReport:
    """单次补丁审计或物化执行的完整结果与告警报告。"""

    entries: list[AssetPatchEntryResult] = field(default_factory=list)
    issues: list[AssetPatchIssue] = field(default_factory=list)
    actions: list[MaterializeAction] = field(default_factory=list)

    @property
    def applied_count(self) -> int:
        return sum(1 for entry in self.entries if entry.status == 'applied')

    @property
    def skipped_count(self) -> int:
        return sum(1 for entry in self.entries if entry.status == 'skipped')

    @property
    def has_issues(self) -> bool:
        return bool(self.issues)

    def to_dict(self) -> dict[str, Any]:
        return {
            'schema': ASSET_PATCH_REPORT_SCHEMA,
            'summary': {
                'total': len(self.entries),
                'applied': self.applied_count,
                'skipped': self.skipped_count,
                'issues': len(self.issues),
                'written_files': len(self.actions),
            },
            'entries': [entry.to_dict() for entry in self.entries],
            'issues': [issue.to_dict() for issue in self.issues],
        }


@dataclass(frozen=True, slots=True)
class ReleaseMaterializationResult:
    """原子版本目录物化的输出结果。"""

    release_id: str
    release_dir: Path
    current_link: Path
    report: AssetPatchReport
    linked_files: int
    patched_files: int
    pruned_releases: tuple[str, ...] = ()


def _require_str(mapping: Mapping[str, Any], key: str, *, context: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value:
        raise AssetPatchError(f'{context} 缺少非空字符串字段 {key!r}')
    return value


def _optional_reason(mapping: Mapping[str, Any], *, context: str) -> str:
    value = mapping.get('reason', '')
    if not isinstance(value, str):
        raise AssetPatchError(f'{context} 的 reason 字段必须是字符串')
    return value


def _check_allowed_keys(
    mapping: Mapping[str, Any], allowed: set[str], *, context: str
) -> None:
    unknown = set(mapping) - allowed
    if unknown:
        raise AssetPatchError(f'{context} 包含未知字段：{sorted(unknown)}')


def _parse_expect_value(
    raw: Any,
    *,
    allowed_literals: tuple[str, ...],
    context: str,
) -> VisualFingerprint | str:
    if isinstance(raw, str):
        if raw in allowed_literals:
            return raw
        raise AssetPatchError(
            f'{context} 的 expect 字符串仅支持 {allowed_literals}，实际为 {raw!r}'
        )
    try:
        return VisualFingerprint.from_dict(raw)
    except ValueError as exc:
        raise AssetPatchError(f'{context} 的 expect 无效：{exc}') from exc


def parse_asset_patch_manifest(
    raw: Any,
    *,
    asset_routes: Sequence[AssetRoute] = ASSET_ROUTES,
) -> AssetPatchManifest:
    """解析并静态校验素材补丁清单（路由合法性、路径规范与写目标冲突检测）。"""
    if not isinstance(raw, dict):
        raise AssetPatchError('补丁清单顶层必须是 JSON 对象')
    _check_allowed_keys(raw, {'schema', 'patches'}, context='补丁清单')

    schema = raw.get('schema')
    if schema != ASSET_PATCH_SCHEMA:
        raise AssetPatchError(
            f'不支持的补丁清单 schema：{schema!r}，期望 {ASSET_PATCH_SCHEMA!r}'
        )
    raw_patches = raw.get('patches')
    if not isinstance(raw_patches, list):
        raise AssetPatchError('补丁清单的 patches 必须是数组')

    entries: list[AssetPatchEntry] = []
    # 记录每个底层 source_path 被哪条规则写入，防止多条规则竞争同一目标文件。
    write_owners: dict[str, tuple[int, str]] = {}

    def _claim_write(source_path: str, index: int, public_path: str) -> None:
        if source_path in write_owners:
            prev_idx, prev_public = write_owners[source_path]
            raise AssetPatchError(
                f'补丁写冲突：第 {prev_idx} 条（{prev_public!r}）与第 {index} 条'
                f'（{public_path!r}）均指向同一源文件 {source_path!r}'
            )
        write_owners[source_path] = (index, public_path)

    for index, item in enumerate(raw_patches):
        context = f'patches[{index}]'
        if not isinstance(item, dict):
            raise AssetPatchError(f'{context} 必须是 JSON 对象')
        op = item.get('op')
        if op == 'add_missing':
            _check_allowed_keys(item, {'op', 'path', 'file', 'reason'}, context=context)
            path = _require_str(item, 'path', context=context)
            file_rel = _require_str(item, 'file', context=context)
            reason = _optional_reason(item, context=context)
            try:
                resolved = resolve_public_path(path, asset_routes=asset_routes)
                validate_relative_path(file_rel)
            except ValueError as exc:
                raise AssetPatchError(f'{context} 路径无效：{exc}') from exc
            _claim_write(resolved.source_path, index, path)
            entries.append(AddMissingPatch(path=path, file=file_rel, reason=reason))

        elif op == 'replace':
            _check_allowed_keys(
                item, {'op', 'path', 'file', 'expect', 'reason'}, context=context
            )
            path = _require_str(item, 'path', context=context)
            file_rel = _require_str(item, 'file', context=context)
            reason = _optional_reason(item, context=context)
            if 'expect' not in item:
                raise AssetPatchError(f'{context} (replace) 必须提供 expect 前置条件')
            expect = _parse_expect_value(
                item['expect'], allowed_literals=('corrupt',), context=context
            )
            try:
                resolved = resolve_public_path(path, asset_routes=asset_routes)
                validate_relative_path(file_rel)
            except ValueError as exc:
                raise AssetPatchError(f'{context} 路径无效：{exc}') from exc
            _claim_write(resolved.source_path, index, path)
            entries.append(
                ReplacePatch(
                    path=path,
                    file=file_rel,
                    expect=expect,  # type: ignore[arg-type]
                    reason=reason,
                )
            )

        elif op == 'swap':
            _check_allowed_keys(
                item, {'op', 'paths', 'expect', 'reason'}, context=context
            )
            raw_paths = item.get('paths')
            if not isinstance(raw_paths, list) or len(raw_paths) < 2:
                raise AssetPatchError(
                    f'{context} (swap) 的 paths 必须是至少包含 2 个路径的数组'
                )
            paths: list[str] = []
            seen_public: set[str] = set()
            seen_sources: set[str] = set()
            for raw_path in raw_paths:
                if not isinstance(raw_path, str) or not raw_path:
                    raise AssetPatchError(
                        f'{context} (swap) 包含无效路径：{raw_path!r}'
                    )
                if raw_path in seen_public:
                    raise AssetPatchError(
                        f'{context} (swap) 包含重复公开路径：{raw_path!r}'
                    )
                try:
                    resolved = resolve_public_path(raw_path, asset_routes=asset_routes)
                except ValueError as exc:
                    raise AssetPatchError(f'{context} 路径无效：{exc}') from exc
                if resolved.source_path in seen_sources:
                    raise AssetPatchError(
                        f'{context} (swap) 中多个公开路径指向同一源文件 '
                        f'{resolved.source_path!r}'
                    )
                seen_public.add(raw_path)
                seen_sources.add(resolved.source_path)
                _claim_write(resolved.source_path, index, raw_path)
                paths.append(raw_path)

            raw_expect = item.get('expect')
            if not isinstance(raw_expect, dict):
                raise AssetPatchError(
                    f'{context} (swap) 必须为每个参与交换的路径提供 expect 视觉指纹映射'
                )
            if set(raw_expect) != set(paths):
                missing = sorted(set(paths) - set(raw_expect))
                extra = sorted(set(raw_expect) - set(paths))
                raise AssetPatchError(
                    f'{context} (swap) 的 expect 键必须与 paths 一一对应'
                    f'（缺失：{missing}，多余：{extra}）'
                )
            expect_map: dict[str, VisualFingerprint] = {}
            for path in paths:
                try:
                    expect_map[path] = VisualFingerprint.from_dict(raw_expect[path])
                except ValueError as exc:
                    raise AssetPatchError(
                        f'{context} (swap) 路径 {path!r} 的 expect 无效：{exc}'
                    ) from exc
            reason = _optional_reason(item, context=context)
            entries.append(
                SwapPatch(paths=tuple(paths), expect=expect_map, reason=reason)
            )

        elif op == 'alias':
            _check_allowed_keys(
                item,
                {'op', 'path', 'target', 'expect', 'expect_target', 'reason'},
                context=context,
            )
            path = _require_str(item, 'path', context=context)
            target = _require_str(item, 'target', context=context)
            reason = _optional_reason(item, context=context)
            if 'expect' not in item:
                raise AssetPatchError(f'{context} (alias) 必须提供 expect 前置条件')
            expect = _parse_expect_value(
                item['expect'],
                allowed_literals=('missing', 'corrupt'),
                context=context,
            )
            expect_target: VisualFingerprint | None = None
            if 'expect_target' in item and item['expect_target'] is not None:
                try:
                    expect_target = VisualFingerprint.from_dict(item['expect_target'])
                except ValueError as exc:
                    raise AssetPatchError(
                        f'{context} (alias) 的 expect_target 无效：{exc}'
                    ) from exc
            try:
                resolved_path = resolve_public_path(path, asset_routes=asset_routes)
                resolved_target = resolve_public_path(target, asset_routes=asset_routes)
            except ValueError as exc:
                raise AssetPatchError(f'{context} 路径无效：{exc}') from exc
            if resolved_path.source_path == resolved_target.source_path:
                raise AssetPatchError(
                    f'{context} (alias) 的 path ({path!r}) 与 target ({target!r}) '
                    f'指向同一源文件 {resolved_path.source_path!r}'
                )
            _claim_write(resolved_path.source_path, index, path)
            entries.append(
                AliasPatch(
                    path=path,
                    target=target,
                    expect=expect,  # type: ignore[arg-type]
                    expect_target=expect_target,
                    reason=reason,
                )
            )
        else:
            raise AssetPatchError(f'{context} 包含不支持的操作类型：{op!r}')

    return AssetPatchManifest(schema=ASSET_PATCH_SCHEMA, patches=tuple(entries))


def load_asset_patch_manifest(
    manifest_path: str | Path,
    *,
    asset_routes: Sequence[AssetRoute] = ASSET_ROUTES,
) -> AssetPatchManifest:
    """从磁盘加载并校验素材补丁清单 JSON。"""
    path = Path(manifest_path)
    try:
        raw = json.loads(path.read_text(encoding='utf-8'))
    except OSError as exc:
        raise AssetPatchError(f'无法读取补丁清单 {path}：{exc}') from exc
    except json.JSONDecodeError as exc:
        raise AssetPatchError(f'补丁清单 {path} 不是合法的 JSON：{exc}') from exc
    return parse_asset_patch_manifest(raw, asset_routes=asset_routes)


def _resolve_within_root(root: Path, rel_path: str, *, label: str) -> Path:
    validate_relative_path(rel_path)
    root_resolved = root.resolve()
    candidate = (root_resolved / rel_path).resolve()
    try:
        candidate.relative_to(root_resolved)
    except ValueError as exc:
        raise AssetPatchError(
            f'{label} {rel_path!r} 解析后超出根目录 {root_resolved}'
        ) from exc
    return candidate


def _validate_patch_file(
    patch_root: Path,
    file_rel: str,
    *,
    fingerprint_fn: FingerprintProvider,
    context: str,
) -> Path:
    patch_file = _resolve_within_root(patch_root, file_rel, label=f'{context} 补丁文件')
    if not patch_file.is_file():
        raise AssetPatchError(f'{context} 引用的补丁文件不存在：{file_rel!r}')
    try:
        fingerprint_fn(patch_file)
    except CorruptAssetError as exc:
        raise AssetPatchError(
            f'{context} 引用的补丁文件 {file_rel!r} 无法严格解码：{exc}'
        ) from exc
    return patch_file


def _inspect_upstream(
    upstream_root: Path,
    source_path: str,
    cache: dict[
        str,
        tuple[Literal['missing', 'ok', 'corrupt'], Path, VisualFingerprint | None, str],
    ],
    *,
    fingerprint_fn: FingerprintProvider,
) -> tuple[Literal['missing', 'ok', 'corrupt'], Path, VisualFingerprint | None, str]:
    cached = cache.get(source_path)
    if cached is not None:
        return cached
    file_path = _resolve_within_root(upstream_root, source_path, label='上游资源')
    if not file_path.is_file():
        result: tuple[
            Literal['missing', 'ok', 'corrupt'], Path, VisualFingerprint | None, str
        ] = ('missing', file_path, None, '')
        cache[source_path] = result
        return result
    try:
        fp = fingerprint_fn(file_path)
    except CorruptAssetError as exc:
        result = ('corrupt', file_path, None, str(exc))
        cache[source_path] = result
        return result
    result = ('ok', file_path, fp, '')
    cache[source_path] = result
    return result


def plan_asset_patches(
    upstream_root: str | Path,
    manifest: AssetPatchManifest,
    *,
    patch_root: str | Path | None = None,
    asset_routes: Sequence[AssetRoute] = ASSET_ROUTES,
    tolerance: FingerprintTolerance = DEFAULT_TOLERANCE,
    fingerprint_fn: FingerprintProvider = compute_visual_fingerprint,
) -> AssetPatchReport:
    """只读审计并规划待执行的素材补丁动作（不修改任何磁盘文件）。"""
    upstream_dir = Path(upstream_root).resolve()
    patch_dir = Path(patch_root).resolve() if patch_root is not None else None
    report = AssetPatchReport()
    upstream_cache: dict[
        str,
        tuple[Literal['missing', 'ok', 'corrupt'], Path, VisualFingerprint | None, str],
    ] = {}

    for index, entry in enumerate(manifest.patches):
        context = f'patches[{index}]'

        if isinstance(entry, AddMissingPatch):
            if patch_dir is None:
                raise AssetPatchError(
                    f'{context} (add_missing) 需要提供 patch_root 目录'
                )
            patch_file = _validate_patch_file(
                patch_dir, entry.file, fingerprint_fn=fingerprint_fn, context=context
            )
            resolved = resolve_public_path(entry.path, asset_routes=asset_routes)
            state, _, _, err_msg = _inspect_upstream(
                upstream_dir,
                resolved.source_path,
                upstream_cache,
                fingerprint_fn=fingerprint_fn,
            )
            if state == 'missing':
                report.actions.append(
                    MaterializeAction(
                        source_path=resolved.source_path,
                        origin_kind='patch',
                        origin_path=patch_file,
                        op=entry.op,
                        public_path=entry.path,
                    )
                )
                report.entries.append(
                    AssetPatchEntryResult(
                        index=index,
                        op=entry.op,
                        paths=(entry.path,),
                        status='applied',
                        detail='上游资源缺失，已使用人工补充文件',
                    )
                )
            elif state == 'corrupt':
                report.actions.append(
                    MaterializeAction(
                        source_path=resolved.source_path,
                        origin_kind='patch',
                        origin_path=patch_file,
                        op=entry.op,
                        public_path=entry.path,
                    )
                )
                report.issues.append(
                    AssetPatchIssue(
                        kind='upstream_corrupt',
                        index=index,
                        op=entry.op,
                        paths=(entry.path,),
                        message=(
                            f'{context} ({entry.path}) 上游文件已存在但解码失败'
                            f'（{err_msg}），继续保留人工补充文件'
                        ),
                    )
                )
                report.entries.append(
                    AssetPatchEntryResult(
                        index=index,
                        op=entry.op,
                        paths=(entry.path,),
                        status='applied',
                        detail='上游文件损坏，保留人工补充文件',
                    )
                )
            else:
                report.issues.append(
                    AssetPatchIssue(
                        kind='stale',
                        index=index,
                        op=entry.op,
                        paths=(entry.path,),
                        message=(
                            f'{context} ({entry.path}) 上游已存在可正常解码的资源，'
                            '已自动跳过 add_missing 补丁（可清理）'
                        ),
                    )
                )
                report.entries.append(
                    AssetPatchEntryResult(
                        index=index,
                        op=entry.op,
                        paths=(entry.path,),
                        status='skipped',
                        detail='上游已存在有效资源，自动跳过',
                    )
                )

        elif isinstance(entry, ReplacePatch):
            if patch_dir is None:
                raise AssetPatchError(f'{context} (replace) 需要提供 patch_root 目录')
            patch_file = _validate_patch_file(
                patch_dir, entry.file, fingerprint_fn=fingerprint_fn, context=context
            )
            resolved = resolve_public_path(entry.path, asset_routes=asset_routes)
            state, _, actual_fp, err_msg = _inspect_upstream(
                upstream_dir,
                resolved.source_path,
                upstream_cache,
                fingerprint_fn=fingerprint_fn,
            )
            if state == 'missing':
                report.issues.append(
                    AssetPatchIssue(
                        kind='missing_upstream',
                        index=index,
                        op=entry.op,
                        paths=(entry.path,),
                        message=f'{context} ({entry.path}) 上游目标文件不存在，已自动跳过',
                    )
                )
                report.entries.append(
                    AssetPatchEntryResult(
                        index=index,
                        op=entry.op,
                        paths=(entry.path,),
                        status='skipped',
                        detail='上游目标文件不存在，自动跳过',
                    )
                )
            elif entry.expect == 'corrupt':
                if state == 'corrupt':
                    report.actions.append(
                        MaterializeAction(
                            source_path=resolved.source_path,
                            origin_kind='patch',
                            origin_path=patch_file,
                            op=entry.op,
                            public_path=entry.path,
                        )
                    )
                    report.entries.append(
                        AssetPatchEntryResult(
                            index=index,
                            op=entry.op,
                            paths=(entry.path,),
                            status='applied',
                            detail='上游文件符合损坏断言，已使用修复文件覆盖',
                        )
                    )
                else:
                    report.issues.append(
                        AssetPatchIssue(
                            kind='stale',
                            index=index,
                            op=entry.op,
                            paths=(entry.path,),
                            message=(
                                f'{context} ({entry.path}) 上游文件已可正常解码，'
                                '已自动跳过 corrupt 覆写补丁（可清理）'
                            ),
                        )
                    )
                    report.entries.append(
                        AssetPatchEntryResult(
                            index=index,
                            op=entry.op,
                            paths=(entry.path,),
                            status='skipped',
                            detail='上游文件已恢复正常解码，自动跳过',
                        )
                    )
            else:
                if state == 'corrupt':
                    report.actions.append(
                        MaterializeAction(
                            source_path=resolved.source_path,
                            origin_kind='patch',
                            origin_path=patch_file,
                            op=entry.op,
                            public_path=entry.path,
                        )
                    )
                    report.issues.append(
                        AssetPatchIssue(
                            kind='upstream_corrupt',
                            index=index,
                            op=entry.op,
                            paths=(entry.path,),
                            message=(
                                f'{context} ({entry.path}) 上游文件解码失败（{err_msg}），'
                                '不视为已修复，继续应用覆写补丁'
                            ),
                        )
                    )
                    report.entries.append(
                        AssetPatchEntryResult(
                            index=index,
                            op=entry.op,
                            paths=(entry.path,),
                            status='applied',
                            detail='上游文件损坏，继续应用覆写补丁',
                        )
                    )
                else:
                    assert actual_fp is not None
                    comparison = compare_fingerprints(
                        entry.expect, actual_fp, tolerance=tolerance
                    )
                    if comparison.matched:
                        report.actions.append(
                            MaterializeAction(
                                source_path=resolved.source_path,
                                origin_kind='patch',
                                origin_path=patch_file,
                                op=entry.op,
                                public_path=entry.path,
                            )
                        )
                        report.entries.append(
                            AssetPatchEntryResult(
                                index=index,
                                op=entry.op,
                                paths=(entry.path,),
                                status='applied',
                                detail=f'视觉指纹匹配（{comparison.reason}），已应用覆写补丁',
                                comparisons={entry.path: comparison},
                            )
                        )
                    else:
                        report.issues.append(
                            AssetPatchIssue(
                                kind='expect_mismatch',
                                index=index,
                                op=entry.op,
                                paths=(entry.path,),
                                message=(
                                    f'{context} ({entry.path}) 上游图像已发生视觉变更'
                                    f'（{comparison.reason}, MAE={comparison.mae:.2f}, '
                                    f'MaxCell={comparison.max_cell_diff}），已自动跳过（可清理）'
                                ),
                            )
                        )
                        report.entries.append(
                            AssetPatchEntryResult(
                                index=index,
                                op=entry.op,
                                paths=(entry.path,),
                                status='skipped',
                                detail=f'视觉指纹失配（{comparison.reason}），自动跳过',
                                comparisons={entry.path: comparison},
                            )
                        )

        elif isinstance(entry, SwapPatch):
            resolved_items = [
                resolve_public_path(path, asset_routes=asset_routes)
                for path in entry.paths
            ]
            comparisons: dict[str, FingerprintComparison] = {}
            group_issues: list[AssetPatchIssue] = []
            origin_files: list[Path] = []

            for resolved in resolved_items:
                state, file_path, actual_fp, err_msg = _inspect_upstream(
                    upstream_dir,
                    resolved.source_path,
                    upstream_cache,
                    fingerprint_fn=fingerprint_fn,
                )
                origin_files.append(file_path)
                if state == 'missing':
                    group_issues.append(
                        AssetPatchIssue(
                            kind='missing_upstream',
                            index=index,
                            op=entry.op,
                            paths=entry.paths,
                            message=(
                                f'{context} (swap) 路径 {resolved.public_path!r} '
                                '对应的上游文件不存在，整组自动跳过'
                            ),
                        )
                    )
                elif state == 'corrupt':
                    group_issues.append(
                        AssetPatchIssue(
                            kind='upstream_corrupt',
                            index=index,
                            op=entry.op,
                            paths=entry.paths,
                            message=(
                                f'{context} (swap) 路径 {resolved.public_path!r} '
                                f'对应的上游文件解码失败（{err_msg}），整组自动跳过'
                            ),
                        )
                    )
                else:
                    assert actual_fp is not None
                    cmp_result = compare_fingerprints(
                        entry.expect[resolved.public_path],
                        actual_fp,
                        tolerance=tolerance,
                    )
                    comparisons[resolved.public_path] = cmp_result
                    if not cmp_result.matched:
                        group_issues.append(
                            AssetPatchIssue(
                                kind='expect_mismatch',
                                index=index,
                                op=entry.op,
                                paths=entry.paths,
                                message=(
                                    f'{context} (swap) 路径 {resolved.public_path!r} '
                                    f'上游图像已发生视觉变更（{cmp_result.reason}, '
                                    f'MAE={cmp_result.mae:.2f}, '
                                    f'MaxCell={cmp_result.max_cell_diff}），整组自动跳过（可清理）'
                                ),
                            )
                        )

            if group_issues:
                report.issues.extend(group_issues)
                report.entries.append(
                    AssetPatchEntryResult(
                        index=index,
                        op=entry.op,
                        paths=entry.paths,
                        status='skipped',
                        detail=f'交换组前置校验未全部通过（{group_issues[0].kind}），整组自动跳过',
                        comparisons=comparisons,
                    )
                )
            else:
                count = len(resolved_items)
                for pos, resolved in enumerate(resolved_items):
                    donor_file = origin_files[(pos + 1) % count]
                    report.actions.append(
                        MaterializeAction(
                            source_path=resolved.source_path,
                            origin_kind='upstream',
                            origin_path=donor_file,
                            op=entry.op,
                            public_path=resolved.public_path,
                        )
                    )
                report.entries.append(
                    AssetPatchEntryResult(
                        index=index,
                        op=entry.op,
                        paths=entry.paths,
                        status='applied',
                        detail='交换组全部视觉指纹匹配，已整组应用交换',
                        comparisons=comparisons,
                    )
                )

        elif isinstance(entry, AliasPatch):
            resolved_path = resolve_public_path(entry.path, asset_routes=asset_routes)
            resolved_target = resolve_public_path(
                entry.target, asset_routes=asset_routes
            )
            comparisons = {}

            target_state, target_file, target_fp, target_err = _inspect_upstream(
                upstream_dir,
                resolved_target.source_path,
                upstream_cache,
                fingerprint_fn=fingerprint_fn,
            )
            if target_state == 'missing':
                report.issues.append(
                    AssetPatchIssue(
                        kind='missing_target',
                        index=index,
                        op=entry.op,
                        paths=(entry.path, entry.target),
                        message=(
                            f'{context} (alias) 引用目标 {entry.target!r} '
                            '对应的上游文件不存在，已自动跳过'
                        ),
                    )
                )
                report.entries.append(
                    AssetPatchEntryResult(
                        index=index,
                        op=entry.op,
                        paths=(entry.path, entry.target),
                        status='skipped',
                        detail='引用目标上游文件不存在，自动跳过',
                    )
                )
                continue
            if target_state == 'corrupt':
                report.issues.append(
                    AssetPatchIssue(
                        kind='upstream_corrupt',
                        index=index,
                        op=entry.op,
                        paths=(entry.path, entry.target),
                        message=(
                            f'{context} (alias) 引用目标 {entry.target!r} '
                            f'上游文件解码失败（{target_err}），已自动跳过'
                        ),
                    )
                )
                report.entries.append(
                    AssetPatchEntryResult(
                        index=index,
                        op=entry.op,
                        paths=(entry.path, entry.target),
                        status='skipped',
                        detail='引用目标上游文件损坏，自动跳过',
                    )
                )
                continue
            if entry.expect_target is not None:
                assert target_fp is not None
                target_cmp = compare_fingerprints(
                    entry.expect_target, target_fp, tolerance=tolerance
                )
                comparisons[entry.target] = target_cmp
                if not target_cmp.matched:
                    report.issues.append(
                        AssetPatchIssue(
                            kind='expect_mismatch',
                            index=index,
                            op=entry.op,
                            paths=(entry.path, entry.target),
                            message=(
                                f'{context} (alias) 引用目标 {entry.target!r} '
                                f'视觉指纹失配（{target_cmp.reason}），已自动跳过'
                            ),
                        )
                    )
                    report.entries.append(
                        AssetPatchEntryResult(
                            index=index,
                            op=entry.op,
                            paths=(entry.path, entry.target),
                            status='skipped',
                            detail='引用目标视觉指纹失配，自动跳过',
                            comparisons=comparisons,
                        )
                    )
                    continue

            path_state, _, path_fp, path_err = _inspect_upstream(
                upstream_dir,
                resolved_path.source_path,
                upstream_cache,
                fingerprint_fn=fingerprint_fn,
            )

            should_apply = False
            detail = ''
            if entry.expect == 'missing':
                if path_state == 'missing':
                    should_apply = True
                    detail = f'上游资源缺失，已复用 {entry.target}'
                elif path_state == 'corrupt':
                    should_apply = True
                    detail = f'上游资源损坏，继续复用 {entry.target}'
                    report.issues.append(
                        AssetPatchIssue(
                            kind='upstream_corrupt',
                            index=index,
                            op=entry.op,
                            paths=(entry.path, entry.target),
                            message=(
                                f'{context} (alias) {entry.path!r} 上游文件损坏'
                                f'（{path_err}），继续复用 {entry.target!r}'
                            ),
                        )
                    )
                else:
                    detail = '上游已存在有效资源，自动跳过'
                    report.issues.append(
                        AssetPatchIssue(
                            kind='stale',
                            index=index,
                            op=entry.op,
                            paths=(entry.path, entry.target),
                            message=(
                                f'{context} (alias) {entry.path!r} 上游已存在有效资源，'
                                '已自动跳过（可清理）'
                            ),
                        )
                    )
            elif entry.expect == 'corrupt':
                if path_state == 'corrupt':
                    should_apply = True
                    detail = f'上游资源符合损坏断言，已复用 {entry.target}'
                elif path_state == 'missing':
                    detail = '上游目标文件不存在，自动跳过'
                    report.issues.append(
                        AssetPatchIssue(
                            kind='missing_upstream',
                            index=index,
                            op=entry.op,
                            paths=(entry.path, entry.target),
                            message=(
                                f'{context} (alias) {entry.path!r} 上游文件不存在，已自动跳过'
                            ),
                        )
                    )
                else:
                    detail = '上游文件已恢复正常解码，自动跳过'
                    report.issues.append(
                        AssetPatchIssue(
                            kind='stale',
                            index=index,
                            op=entry.op,
                            paths=(entry.path, entry.target),
                            message=(
                                f'{context} (alias) {entry.path!r} 上游文件已恢复正常，'
                                '已自动跳过（可清理）'
                            ),
                        )
                    )
            else:
                if path_state == 'missing':
                    detail = '上游目标文件不存在，自动跳过'
                    report.issues.append(
                        AssetPatchIssue(
                            kind='missing_upstream',
                            index=index,
                            op=entry.op,
                            paths=(entry.path, entry.target),
                            message=(
                                f'{context} (alias) {entry.path!r} 上游文件不存在，已自动跳过'
                            ),
                        )
                    )
                elif path_state == 'corrupt':
                    should_apply = True
                    detail = f'上游资源损坏，继续复用 {entry.target}'
                    report.issues.append(
                        AssetPatchIssue(
                            kind='upstream_corrupt',
                            index=index,
                            op=entry.op,
                            paths=(entry.path, entry.target),
                            message=(
                                f'{context} (alias) {entry.path!r} 上游文件损坏'
                                f'（{path_err}），继续复用 {entry.target!r}'
                            ),
                        )
                    )
                else:
                    assert path_fp is not None
                    path_cmp = compare_fingerprints(
                        entry.expect, path_fp, tolerance=tolerance
                    )
                    comparisons[entry.path] = path_cmp
                    if path_cmp.matched:
                        should_apply = True
                        detail = (
                            f'视觉指纹匹配（{path_cmp.reason}），已复用 {entry.target}'
                        )
                    else:
                        detail = f'视觉指纹失配（{path_cmp.reason}），自动跳过'
                        report.issues.append(
                            AssetPatchIssue(
                                kind='expect_mismatch',
                                index=index,
                                op=entry.op,
                                paths=(entry.path, entry.target),
                                message=(
                                    f'{context} (alias) {entry.path!r} 上游图像已发生视觉变更'
                                    f'（{path_cmp.reason}, MAE={path_cmp.mae:.2f}），'
                                    '已自动跳过（可清理）'
                                ),
                            )
                        )

            if should_apply:
                report.actions.append(
                    MaterializeAction(
                        source_path=resolved_path.source_path,
                        origin_kind='upstream',
                        origin_path=target_file,
                        op=entry.op,
                        public_path=entry.path,
                    )
                )
            report.entries.append(
                AssetPatchEntryResult(
                    index=index,
                    op=entry.op,
                    paths=(entry.path, entry.target),
                    status='applied' if should_apply else 'skipped',
                    detail=detail,
                    comparisons=comparisons,
                )
            )

    return report


def _load_optional_manifest(
    *,
    patch_root: Path | None,
    manifest_path: Path | None,
    asset_routes: Sequence[AssetRoute],
) -> tuple[AssetPatchManifest, Path | None]:
    if manifest_path is not None:
        resolved_manifest = manifest_path.resolve()
        resolved_patch_root = (
            patch_root.resolve() if patch_root is not None else resolved_manifest.parent
        )
        return (
            load_asset_patch_manifest(resolved_manifest, asset_routes=asset_routes),
            resolved_patch_root,
        )
    if patch_root is None:
        return AssetPatchManifest(), None
    resolved_patch_root = patch_root.resolve()
    default_manifest = resolved_patch_root / DEFAULT_MANIFEST_FILENAME
    if not default_manifest.is_file():
        return AssetPatchManifest(), resolved_patch_root
    return (
        load_asset_patch_manifest(default_manifest, asset_routes=asset_routes),
        resolved_patch_root,
    )


def audit_asset_patches(
    upstream_root: str | Path,
    *,
    patch_root: str | Path | None = None,
    manifest_path: str | Path | None = None,
    asset_routes: Sequence[AssetRoute] = ASSET_ROUTES,
    tolerance: FingerprintTolerance = DEFAULT_TOLERANCE,
    fingerprint_fn: FingerprintProvider = compute_visual_fingerprint,
    strict: bool = False,
) -> AssetPatchReport:
    """加载补丁清单并对上游素材目录执行只读审计。"""
    manifest, resolved_patch_root = _load_optional_manifest(
        patch_root=Path(patch_root) if patch_root is not None else None,
        manifest_path=Path(manifest_path) if manifest_path is not None else None,
        asset_routes=asset_routes,
    )
    report = plan_asset_patches(
        upstream_root,
        manifest,
        patch_root=resolved_patch_root,
        asset_routes=asset_routes,
        tolerance=tolerance,
        fingerprint_fn=fingerprint_fn,
    )
    if strict and report.has_issues:
        summary = '; '.join(issue.message for issue in report.issues)
        raise AssetPatchError(f'素材补丁严格校验失败：{summary}')
    return report


def _link_or_copy(src: Path, dst: Path) -> None:
    try:
        os.link(src, dst)
    except OSError as exc:
        if exc.errno not in (
            errno.EXDEV,
            errno.EPERM,
            errno.EOPNOTSUPP,
            errno.EMLINK,
            errno.EACCES,
        ):
            raise
        shutil.copy2(src, dst)


def _copy_with_fresh_mtime(src: Path, dst: Path, mtime_ns: int) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    os.utime(dst, ns=(mtime_ns, mtime_ns))


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.parent / f'.{path.name}.tmp-{os.getpid()}-{uuid.uuid4().hex[:8]}'
    try:
        tmp_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + '\n',
            encoding='utf-8',
        )
        os.replace(tmp_path, path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def _materialize_into_dir(
    upstream_root: Path,
    target_dir: Path,
    actions: Sequence[MaterializeAction],
) -> tuple[int, int]:
    """将纯净上游目录（硬链接）与生效补丁（全新副本）物化到空目标目录。"""
    override_paths = {action.source_path for action in actions}
    linked_files = 0
    target_dir.mkdir(parents=True, exist_ok=True)

    for dirpath, dirnames, filenames in os.walk(upstream_root):
        rel_dir = Path(dirpath).relative_to(upstream_root)
        if rel_dir == Path('.'):
            dirnames[:] = [
                name for name in dirnames if name not in _IGNORED_UPSTREAM_TOP_DIRS
            ]
        dst_dir = target_dir / rel_dir
        if filenames:
            dst_dir.mkdir(parents=True, exist_ok=True)
        for filename in filenames:
            src_file = Path(dirpath) / filename
            if src_file.is_symlink():
                # 忽略上游可能存在的符号链接，防止逃逸服务根目录。
                continue
            rel_posix = (rel_dir / filename).as_posix()
            if rel_posix in override_paths:
                continue
            _link_or_copy(src_file, dst_dir / filename)
            linked_files += 1

    # 对实际命中的补丁文件使用独立复制并刷新 mtime，避免与旧文件或互换对产生 ETag 碰撞。
    fresh_ns = time.time_ns()
    patched_files = 0
    for action in actions:
        dst_file = _resolve_within_root(
            target_dir, action.source_path, label='物化目标文件'
        )
        _copy_with_fresh_mtime(action.origin_path, dst_file, fresh_ns)
        patched_files += 1

    return linked_files, patched_files


def materialize_directory(
    upstream_root: str | Path,
    output_dir: str | Path,
    *,
    patch_root: str | Path | None = None,
    manifest_path: str | Path | None = None,
    report_path: str | Path | None = None,
    asset_routes: Sequence[AssetRoute] = ASSET_ROUTES,
    tolerance: FingerprintTolerance = DEFAULT_TOLERANCE,
    fingerprint_fn: FingerprintProvider = compute_visual_fingerprint,
    strict: bool = False,
) -> AssetPatchReport:
    """将上游目录与生效补丁物化到指定输出目录（先构建临时目录再原子替换）。"""
    upstream_dir = Path(upstream_root).resolve()
    if not upstream_dir.is_dir():
        raise AssetPatchError(f'上游素材目录不存在：{upstream_dir}')

    report = audit_asset_patches(
        upstream_dir,
        patch_root=patch_root,
        manifest_path=manifest_path,
        asset_routes=asset_routes,
        tolerance=tolerance,
        fingerprint_fn=fingerprint_fn,
        strict=strict,
    )

    out_dir = Path(output_dir).resolve()
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    staging = (
        out_dir.parent / f'.{out_dir.name}.tmp-{os.getpid()}-{uuid.uuid4().hex[:8]}'
    )
    backup: Path | None = None
    try:
        _materialize_into_dir(upstream_dir, staging, report.actions)
        if out_dir.exists() or out_dir.is_symlink():
            backup = (
                out_dir.parent
                / f'.{out_dir.name}.old-{os.getpid()}-{uuid.uuid4().hex[:8]}'
            )
            os.replace(out_dir, backup)
        os.replace(staging, out_dir)
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        if backup is not None and not out_dir.exists():
            os.replace(backup, out_dir)
        raise
    else:
        if backup is not None:
            if backup.is_symlink() or backup.is_file():
                backup.unlink(missing_ok=True)
            else:
                shutil.rmtree(backup, ignore_errors=True)

    if report_path is not None:
        _write_json_atomic(Path(report_path), report.to_dict())
    return report


def _validate_release_id(release_id: str) -> str:
    if (
        not isinstance(release_id, str)
        or not release_id
        or release_id in ('.', '..')
        or _RELEASE_ID_RE.fullmatch(release_id) is None
    ):
        raise AssetPatchError(f'无效的 release_id：{release_id!r}')
    return release_id


def _atomic_switch_symlink(link_path: Path, relative_target: Path) -> None:
    tmp_link = (
        link_path.parent / f'.{link_path.name}.tmp-{os.getpid()}-{uuid.uuid4().hex[:8]}'
    )
    try:
        os.symlink(relative_target, tmp_link)
        os.replace(tmp_link, link_path)
    except Exception:
        tmp_link.unlink(missing_ok=True)
        raise


def _prune_old_releases(
    releases_dir: Path, *, active_name: str, keep_releases: int
) -> tuple[str, ...]:
    if keep_releases < 1:
        keep_releases = 1
    candidates = [
        entry
        for entry in releases_dir.iterdir()
        if entry.is_dir() and not entry.name.startswith('.')
    ]
    # 按修改时间倒序，始终保留当前活跃版本目录。
    candidates.sort(key=lambda p: (p.stat().st_mtime_ns, p.name), reverse=True)
    kept: set[str] = {active_name}
    for entry in candidates:
        if len(kept) >= keep_releases:
            break
        kept.add(entry.name)

    pruned: list[str] = []
    for entry in candidates:
        if entry.name not in kept:
            shutil.rmtree(entry, ignore_errors=True)
            pruned.append(entry.name)
    return tuple(pruned)


def materialize_release(
    upstream_root: str | Path,
    served_root: str | Path,
    *,
    release_id: str,
    patch_root: str | Path | None = None,
    manifest_path: str | Path | None = None,
    report_path: str | Path | None = None,
    keep_releases: int = 2,
    asset_routes: Sequence[AssetRoute] = ASSET_ROUTES,
    tolerance: FingerprintTolerance = DEFAULT_TOLERANCE,
    fingerprint_fn: FingerprintProvider = compute_visual_fingerprint,
    strict: bool = False,
) -> ReleaseMaterializationResult:
    """同步期物化：在 ``served_root/releases/<id>`` 构建快照并原子切换 ``current`` 相对软链。"""
    _validate_release_id(release_id)
    if keep_releases < 1:
        raise AssetPatchError('keep_releases 必须大于等于 1')

    upstream_dir = Path(upstream_root).resolve()
    if not upstream_dir.is_dir():
        raise AssetPatchError(f'上游素材目录不存在：{upstream_dir}')

    report = audit_asset_patches(
        upstream_dir,
        patch_root=patch_root,
        manifest_path=manifest_path,
        asset_routes=asset_routes,
        tolerance=tolerance,
        fingerprint_fn=fingerprint_fn,
        strict=strict,
    )

    served_dir = Path(served_root).resolve()
    releases_dir = served_dir / 'releases'
    releases_dir.mkdir(parents=True, exist_ok=True)
    current_link = served_dir / 'current'

    # 若同名 release 目录已存在（例如同提交强制重建物化），分配不冲突后缀以避免破坏正在服务的目录。
    final_id = release_id
    if (releases_dir / final_id).exists():
        suffix = f'{int(time.time())}-{uuid.uuid4().hex[:6]}'
        final_id = f'{release_id}-{suffix}'

    staging_dir = releases_dir / f'.tmp-{final_id}-{os.getpid()}-{uuid.uuid4().hex[:8]}'
    final_dir = releases_dir / final_id
    try:
        linked_files, patched_files = _materialize_into_dir(
            upstream_dir, staging_dir, report.actions
        )
        os.replace(staging_dir, final_dir)
        # 必须使用相对路径软链，确保在容器不同挂载前缀下（如 /data 与 /app/assets）均可正确解析。
        _atomic_switch_symlink(current_link, Path('releases') / final_id)
    except Exception:
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise

    pruned = _prune_old_releases(
        releases_dir, active_name=final_id, keep_releases=keep_releases
    )

    resolved_report = (
        Path(report_path)
        if report_path is not None
        else served_dir / 'patch-report.json'
    )
    _write_json_atomic(resolved_report, report.to_dict())

    return ReleaseMaterializationResult(
        release_id=final_id,
        release_dir=final_dir,
        current_link=current_link,
        report=report,
        linked_files=linked_files,
        patched_files=patched_files,
        pruned_releases=pruned,
    )
