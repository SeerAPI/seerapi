"""统一的数据源仓储与透明补丁引擎。

``SourceStore`` 负责从磁盘（或内存夹具）加载客户端配置（Unity / Flash / HTML5）
与人工补充表（``patch``），并在数据源层自动发现、校验并应用针对源文件的热修补丁。
分析器只需按平台与文件名读取数据，无需感知热修补丁的存在。
"""

from collections import defaultdict
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass, field
import logging
import math
from pathlib import Path, PurePosixPath
from typing import Annotated, Any, Literal, TypeAlias, cast
import xml.etree.ElementTree as ET

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from pydantic_core import from_json as _pydantic_from_json

from solaris.analyze.settings import DataSourceDirSettings
from solaris.typing import JSON, ClientPlatform, JSONObject
from solaris.utils import get_nested_value

from .typing_ import DataSourceType

logger = logging.getLogger(__name__)

_CLIENT_PLATFORMS: frozenset[str] = frozenset(('unity', 'flash', 'html5'))
_NON_DATA_PATCH_DIRS: frozenset[str] = frozenset(('assets',))
_NUM_START_CHARS = frozenset('0123456789-+.')

PatchIssueKind: TypeAlias = Literal[
    'missing_target',
    'missing_path',
    'stale',
    'conflict',
    'expect_mismatch',
    'unmatched_id',
]

_STRICT_ISSUE_KINDS: frozenset[PatchIssueKind] = frozenset(
    ('missing_target', 'missing_path', 'expect_mismatch', 'unmatched_id')
)


class SourcePatchError(ValueError):
    """补丁格式无效、目标缺失或应用失败。"""


class PatchTarget(BaseModel):
    model_config = ConfigDict(extra='forbid')

    source: ClientPlatform
    file: str


class AddMissingOp(BaseModel):
    """仅当主键在源数组中不存在时补入记录；不会覆盖上游已有记录。"""

    model_config = ConfigDict(extra='forbid')

    op: Literal['add_missing']
    path: str = ''
    key: str = 'id'
    items: list[dict[str, Any]]


class ReplaceOp(BaseModel):
    """按主键就地替换上游记录；若主键不存在则追加。"""

    model_config = ConfigDict(extra='forbid')

    op: Literal['replace']
    path: str = ''
    key: str = 'id'
    items: list[dict[str, Any]]


class MergeOp(BaseModel):
    """按主键对单条记录执行局部字段覆盖，支持可选的前置断言。"""

    model_config = ConfigDict(extra='forbid')

    op: Literal['merge']
    path: str = ''
    key: str = 'id'
    id: Any
    set: dict[str, Any]
    expect: dict[str, Any] | None = None


class RemoveOp(BaseModel):
    """按主键删除上游记录。"""

    model_config = ConfigDict(extra='forbid')

    op: Literal['remove']
    path: str = ''
    key: str = 'id'
    ids: list[Any]


PatchOp: TypeAlias = Annotated[
    AddMissingOp | ReplaceOp | MergeOp | RemoveOp,
    Field(discriminator='op'),
]


class StructuredPatch(BaseModel):
    """面向业务主键的结构化源文件补丁定义。"""

    model_config = ConfigDict(extra='forbid')

    target: PatchTarget
    ops: list[PatchOp]
    reason: str = ''


@dataclass(frozen=True, slots=True)
class _LegacySourcePatch:
    patch_file: str
    source: ClientPlatform
    target: str
    mode: Literal['append', 'create']
    path: str
    content: JSON


@dataclass(frozen=True, slots=True)
class _StructuredSourcePatch:
    patch_file: str
    spec: StructuredPatch


_IndexedPatch: TypeAlias = _LegacySourcePatch | _StructuredSourcePatch


@dataclass(frozen=True, slots=True)
class PatchIssue:
    kind: PatchIssueKind
    patch_file: str
    target: str
    message: str
    record_id: Any = None


@dataclass(frozen=True, slots=True)
class PatchApplication:
    patch_file: str
    target: str
    applied_count: int
    skipped_count: int


@dataclass(slots=True)
class PatchReport:
    """单次数据源生命周期内的补丁应用与审计报告。"""

    applications: list[PatchApplication] = field(default_factory=list)
    issues: list[PatchIssue] = field(default_factory=list)

    @property
    def has_errors(self) -> bool:
        return any(issue.kind in _STRICT_ISSUE_KINDS for issue in self.issues)


def _normalize_rel_path(path: str | Path) -> str:
    raw = str(path).replace('\\', '/')
    return PurePosixPath(raw).as_posix()


def _loads_json_bytes(raw: bytes) -> Any:
    return _pydantic_from_json(raw)


def _fast_convert_xml_value(value: str) -> Any:
    """将 XML 属性或文本尽可能转为 int/float（保留 3 位小数），非数值原样返回。"""
    if not value:
        return value
    stripped = value.strip()
    if not stripped or stripped[0] not in _NUM_START_CHARS:
        return value
    if stripped.isdigit():
        return int(stripped)
    try:
        float_value = float(stripped)
    except ValueError:
        return value
    if not math.isfinite(float_value):
        return value
    return int(float_value) if float_value.is_integer() else round(float_value, 3)


def _xml_element_to_dict(elem: ET.Element) -> Any:
    """将 ElementTree 节点转为与 xmltodict 兼容的嵌套字典结构。"""
    result: dict[str, Any] = {}
    if elem.attrib:
        for key, value in elem.attrib.items():
            result[key] = _fast_convert_xml_value(value)
    for child in elem:
        tag = child.tag
        child_val = _xml_element_to_dict(child)
        existing = result.get(tag)
        if existing is None:
            result[tag] = child_val
        elif isinstance(existing, list):
            existing.append(child_val)
        else:
            result[tag] = [existing, child_val]
    if elem.text and (stripped := elem.text.strip()):
        converted = _fast_convert_xml_value(stripped)
        if result:
            result['#text'] = converted
        else:
            return converted
    return result if result else None


def _parse_xml_bytes(raw: bytes) -> JSONObject:
    root = ET.fromstring(raw)
    return {root.tag: _xml_element_to_dict(root)}


def load_source_file(path: str | Path) -> Any:
    """读取单个配置文件，按去除空白与 UTF-8 BOM 后的首字节自动区分 XML / JSON。"""
    raw = Path(path).read_bytes()
    # 部分 .xml 后缀文件实际内容为 JSON（如 PetLeftAndRightXmlInfo_petClass.xml），
    # 因此按首字节区分格式而非仅依赖扩展名。
    stripped = raw.lstrip(b' \t\r\n\xef\xbb\xbf')
    if stripped.startswith(b'<'):
        return _parse_xml_bytes(raw)
    try:
        return _loads_json_bytes(raw)
    except ValueError:
        return _parse_xml_bytes(raw)


def normalize_table_content(content: Any) -> dict[int, Any]:
    """将补充表内容转换为以整数 ID 为键的字典。

    兼容两类格式：
    - 遗留自反外壳 ``{"type": "patch", "mode": "create", "content": ...}``；
    - 去掉外壳后的纯 JSON 字典或记录数组。
    """
    if (
        isinstance(content, dict)
        and content.get('type') == 'patch'
        and content.get('mode') == 'create'
        and 'content' in content
    ):
        content = content['content']

    if not isinstance(content, (dict, list)):
        raise SourcePatchError(f'无效的补充表内容类型: {type(content).__name__}')

    normalized: dict[int, Any] = {}
    values = content.values() if isinstance(content, dict) else content
    for index, value in enumerate(values):
        if isinstance(value, dict):
            resource_id = value.get('id', value.get('ID', index))
        else:
            resource_id = index

        if not isinstance(resource_id, (str, int, float)):
            raise ValueError(f'invalid id: {resource_id}')

        normalized[int(resource_id)] = value
    return normalized


def _parse_hotfix_patch(patch_file: str, raw: Any) -> _IndexedPatch | None:
    """识别并校验源文件热修补丁；非源文件热修（如补充字典表）返回 None。"""
    if not isinstance(raw, dict):
        return None

    # 1. 结构化补丁格式：{target: {source, file}, ops: [...]}
    if 'ops' in raw and 'target' in raw:
        try:
            spec = StructuredPatch.model_validate(raw)
        except ValidationError as exc:
            raise SourcePatchError(f'结构化补丁 {patch_file} 校验失败: {exc}') from exc
        normalized_spec = spec.model_copy(
            update={
                'target': PatchTarget(
                    source=spec.target.source,
                    file=_normalize_rel_path(spec.target.file),
                )
            }
        )
        return _StructuredSourcePatch(patch_file=patch_file, spec=normalized_spec)

    # 2. 遗留源文件补丁格式：{type: 'unity'|'flash'|'html5', target, mode, path, content}
    patch_type = raw.get('type')
    if patch_type in _CLIENT_PLATFORMS and 'target' in raw and 'mode' in raw:
        mode = raw['mode']
        if mode not in ('append', 'create'):
            raise SourcePatchError(f'补丁 {patch_file} 不支持的 mode: {mode}')
        target = raw['target']
        if not isinstance(target, str) or not target:
            raise SourcePatchError(f'补丁 {patch_file} 缺少有效的 target')
        path = raw.get('path', '')
        if not isinstance(path, str):
            raise SourcePatchError(f'补丁 {patch_file} 的 path 必须为字符串')
        if 'content' not in raw:
            raise SourcePatchError(f'补丁 {patch_file} 缺少 content')
        return _LegacySourcePatch(
            patch_file=patch_file,
            source=cast(ClientPlatform, patch_type),
            target=_normalize_rel_path(target),
            mode=mode,
            path=path,
            content=raw['content'],
        )

    # 3. 补充字典表（遗留 type='patch' 外壳或纯数据 JSON），不作为源文件热修索引。
    return None


def _detect_record_key(record: Mapping[str, Any]) -> str | None:
    if 'id' in record:
        return 'id'
    if 'ID' in record:
        return 'ID'
    return None


def _build_record_index(
    items: list[Any], key: str | None = None
) -> dict[Any, tuple[int, dict[str, Any]]]:
    index: dict[Any, tuple[int, dict[str, Any]]] = {}
    for pos, item in enumerate(items):
        if not isinstance(item, dict):
            continue
        field_name = key if key is not None else _detect_record_key(item)
        if field_name is not None and field_name in item:
            index[item[field_name]] = (pos, item)
    return index


class SourceStore:
    """数据源统一仓储：集中处理源文件读取、缓存、热修补丁应用与校验。"""

    def __init__(
        self,
        settings: DataSourceDirSettings | None = None,
        *,
        strict_patches: bool = False,
        _memory_sources: Mapping[DataSourceType, Mapping[str, Any]] | None = None,
        _memory_patches: Mapping[str, Any] | None = None,
    ) -> None:
        self._settings = settings or DataSourceDirSettings()
        self._strict_patches = strict_patches
        self._memory_mode = _memory_sources is not None
        self._memory_sources: dict[DataSourceType, dict[str, Any]] = {
            'unity': {},
            'flash': {},
            'html5': {},
            'patch': {},
        }
        if _memory_sources is not None:
            for source_type, mapping in _memory_sources.items():
                self._memory_sources[source_type] = {
                    _normalize_rel_path(key): value for key, value in mapping.items()
                }

        self._cache: dict[tuple[DataSourceType, str], Any] = {}
        self._hotfix_index: dict[tuple[ClientPlatform, str], list[_IndexedPatch]] = (
            defaultdict(list)
        )
        self._report = PatchReport()

        if self._memory_mode:
            if _memory_patches:
                self._index_memory_patches(_memory_patches)
        else:
            self._scan_patch_dir()

        self._check_missing_targets()

    @classmethod
    def from_memory(
        cls,
        *,
        unity: Mapping[str, Any] | None = None,
        flash: Mapping[str, Any] | None = None,
        html5: Mapping[str, Any] | None = None,
        patch: Mapping[str, Any] | None = None,
        patches: Mapping[str, Any] | None = None,
        strict_patches: bool = False,
    ) -> 'SourceStore':
        """构造内存数据源仓储，便于单元测试注入夹具而无需读写磁盘。

        Args:
            unity: Unity 源配置映射（相对路径 -> 已解析对象）。
            flash: Flash 源配置映射。
            html5: HTML5 源配置映射。
            patch: 人工补充表映射（如 ``battle_effects_custom.json``）。
            patches: 源文件热修补丁映射（补丁文件名 -> 补丁字典）。
            strict_patches: 为 True 时，遇到缺失目标/路径/断言不匹配直接抛错。
        """
        return cls(
            strict_patches=strict_patches,
            _memory_sources={
                'unity': unity or {},
                'flash': flash or {},
                'html5': html5 or {},
                'patch': patch or {},
            },
            _memory_patches=patches,
        )

    @property
    def settings(self) -> DataSourceDirSettings:
        return self._settings

    @property
    def patch_report(self) -> PatchReport:
        return self._report

    def _dir_for_source(self, source: DataSourceType) -> Path:
        return {
            'unity': self._settings.UNITY_DIR,
            'flash': self._settings.FLASH_DIR,
            'html5': self._settings.HTML5_DIR,
            'patch': self._settings.PATCH_DIR,
        }[source]

    def has_source(self, source: DataSourceType, key: str) -> bool:
        normalized = _normalize_rel_path(key)
        if self._memory_mode:
            return normalized in self._memory_sources[source]
        return (self._dir_for_source(source) / normalized).is_file()

    def _scan_patch_dir(self) -> None:
        patch_dir = self._settings.PATCH_DIR
        if not patch_dir.is_dir():
            return

        patch_files = sorted(
            (
                file_path
                for file_path in patch_dir.rglob('*.json')
                if file_path.is_file()
                and not any(
                    part.startswith('.')
                    for part in file_path.relative_to(patch_dir).parts
                )
                and file_path.relative_to(patch_dir).parts[0]
                not in _NON_DATA_PATCH_DIRS
            ),
            key=lambda p: p.relative_to(patch_dir).as_posix(),
        )
        for file_path in patch_files:
            rel_name = file_path.relative_to(patch_dir).as_posix()
            raw = load_source_file(file_path)
            indexed = _parse_hotfix_patch(rel_name, raw)
            if indexed is not None:
                self._register_hotfix(indexed)

    def _index_memory_patches(self, patches: Mapping[str, Any]) -> None:
        for name in sorted(patches):
            rel_name = _normalize_rel_path(name)
            indexed = _parse_hotfix_patch(rel_name, patches[name])
            if indexed is not None:
                self._register_hotfix(indexed)

    def _register_hotfix(self, indexed: _IndexedPatch) -> None:
        if isinstance(indexed, _StructuredSourcePatch):
            key = (indexed.spec.target.source, indexed.spec.target.file)
        else:
            key = (indexed.source, indexed.target)
        self._hotfix_index[key].append(indexed)

    def _record_issue(self, issue: PatchIssue) -> None:
        self._report.issues.append(issue)
        logger.warning(issue.message)
        if self._strict_patches and issue.kind in _STRICT_ISSUE_KINDS:
            raise SourcePatchError(issue.message)

    def _check_missing_targets(self) -> None:
        for (source, target), patches in sorted(self._hotfix_index.items()):
            # 遗留 create 补丁本身用于创建目标文件，无需目标预先存在。
            if all(
                isinstance(p, _LegacySourcePatch) and p.mode == 'create'
                for p in patches
            ):
                continue
            if self.has_source(source, target):
                continue
            for patch in patches:
                if isinstance(patch, _LegacySourcePatch) and patch.mode == 'create':
                    continue
                target_label = f'{source}/{target}'
                self._record_issue(
                    PatchIssue(
                        kind='missing_target',
                        patch_file=patch.patch_file,
                        target=target_label,
                        message=(
                            f'补丁 {patch.patch_file} 的目标文件 '
                            f'{target_label} 不存在，已跳过'
                        ),
                    )
                )

    def get(self, source: DataSourceType, key: str) -> Any:
        """读取指定平台与相对路径的数据；热修补丁在首次加载时自动应用并缓存。"""
        normalized = _normalize_rel_path(key)
        cache_key = (source, normalized)
        if cache_key in self._cache:
            return self._cache[cache_key]

        if source == 'patch':
            data = self._load_table(normalized)
            self._cache[cache_key] = data
            return data

        hotfixes = self._hotfix_index.get((source, normalized), ())
        data = self._load_client_source(source, normalized, has_hotfix=bool(hotfixes))
        for patch in hotfixes:
            data = self._apply_hotfix(data, patch)
        self._cache[cache_key] = data
        return data

    def validate_patches(self) -> PatchReport:
        """主动验证所有已索引的热修补丁，返回包含应用统计与告警的审计报告。"""
        for source, target in sorted(self._hotfix_index):
            if self.has_source(source, target) or any(
                isinstance(p, _LegacySourcePatch) and p.mode == 'create'
                for p in self._hotfix_index[(source, target)]
            ):
                self.get(source, target)
        if self._strict_patches and self._report.has_errors:
            errors = '; '.join(
                issue.message
                for issue in self._report.issues
                if issue.kind in _STRICT_ISSUE_KINDS
            )
            raise SourcePatchError(f'补丁校验失败: {errors}')
        return self._report

    def _load_table(self, key: str) -> dict[int, Any]:
        if self._memory_mode:
            table_map = self._memory_sources['patch']
            if key not in table_map:
                raise ValueError(f'data.patch.{key} is required')
            raw = table_map[key]
        else:
            file_path = self._settings.PATCH_DIR / key
            raw = load_source_file(file_path)
        return normalize_table_content(raw)

    def _load_client_source(
        self, source: ClientPlatform, key: str, *, has_hotfix: bool
    ) -> Any:
        if self._memory_mode:
            source_map = self._memory_sources[source]
            if key not in source_map:
                # 若存在遗留 create 补丁，允许空底表进入补丁创建流程。
                if any(
                    isinstance(p, _LegacySourcePatch) and p.mode == 'create'
                    for p in self._hotfix_index.get((source, key), ())
                ):
                    return {}
                raise ValueError(f'data.{source}.{key} is required')
            raw = source_map[key]
            # 有热修时深拷贝内存夹具，避免污染测试调用方持有的原始字典。
            return deepcopy(raw) if has_hotfix else raw

        file_path = self._dir_for_source(source) / key
        if not file_path.is_file() and any(
            isinstance(p, _LegacySourcePatch) and p.mode == 'create'
            for p in self._hotfix_index.get((source, key), ())
        ):
            return {}
        return load_source_file(file_path)

    def _apply_hotfix(self, data: Any, patch: _IndexedPatch) -> Any:
        if isinstance(patch, _StructuredSourcePatch):
            return self._apply_structured_patch(data, patch)
        return self._apply_legacy_patch(data, patch)

    def _apply_legacy_patch(self, data: Any, patch: _LegacySourcePatch) -> Any:
        target_label = f'{patch.source}/{patch.target}'
        if patch.mode == 'create':
            result = normalize_table_content(deepcopy(patch.content))
            self._report.applications.append(
                PatchApplication(
                    patch_file=patch.patch_file,
                    target=target_label,
                    applied_count=len(result),
                    skipped_count=0,
                )
            )
            return result

        origin = (
            get_nested_value(cast(dict[str, Any], data), patch.path)
            if isinstance(data, dict)
            else None
        )
        if origin is None:
            self._record_issue(
                PatchIssue(
                    kind='missing_path',
                    patch_file=patch.patch_file,
                    target=target_label,
                    message=(
                        f'补丁 {patch.patch_file} 路径 {patch.path!r} '
                        f'在 {target_label} 中不存在，已跳过'
                    ),
                )
            )
            return data

        content = patch.content
        if not isinstance(origin, type(content)):
            raise SourcePatchError(
                f'补丁 {patch.patch_file} 内容类型不匹配: '
                f'目标 {target_label}:{patch.path} 为 {type(origin).__name__}，'
                f'补丁为 {type(content).__name__}'
            )

        applied = 0
        skipped = 0
        if isinstance(origin, list) and isinstance(content, list):
            existing_index = _build_record_index(origin)
            for item in content:
                if isinstance(item, dict):
                    key_field = _detect_record_key(item)
                    if key_field is not None and item[key_field] in existing_index:
                        record_id = item[key_field]
                        _, existing_item = existing_index[record_id]
                        if existing_item == item:
                            skipped += 1
                            self._record_issue(
                                PatchIssue(
                                    kind='stale',
                                    patch_file=patch.patch_file,
                                    target=target_label,
                                    record_id=record_id,
                                    message=(
                                        f'补丁 {patch.patch_file} 条目 {key_field}={record_id} '
                                        f'已存在于 {target_label} 且内容一致，已跳过（可清理）'
                                    ),
                                )
                            )
                            continue
                        self._record_issue(
                            PatchIssue(
                                kind='conflict',
                                patch_file=patch.patch_file,
                                target=target_label,
                                record_id=record_id,
                                message=(
                                    f'补丁 {patch.patch_file} 追加了上游已存在的 '
                                    f'{key_field}={record_id}（与 {target_label} 内容不同），'
                                    f'可能覆盖上游数据；建议改用 add_missing/replace 或清理过期补丁'
                                ),
                            )
                        )
                origin.append(deepcopy(item))
                applied += 1
        elif isinstance(origin, dict) and isinstance(content, dict):
            for key, value in content.items():
                if key in origin:
                    if origin[key] == value:
                        skipped += 1
                        self._record_issue(
                            PatchIssue(
                                kind='stale',
                                patch_file=patch.patch_file,
                                target=target_label,
                                record_id=key,
                                message=(
                                    f'补丁 {patch.patch_file} 键 {key!r} 已存在于 '
                                    f'{target_label} 且值一致，已跳过（可清理）'
                                ),
                            )
                        )
                        continue
                    self._record_issue(
                        PatchIssue(
                            kind='conflict',
                            patch_file=patch.patch_file,
                            target=target_label,
                            record_id=key,
                            message=(
                                f'补丁 {patch.patch_file} 覆盖了 {target_label} '
                                f'已存在的键 {key!r}'
                            ),
                        )
                    )
                origin[key] = deepcopy(value)
                applied += 1

        self._report.applications.append(
            PatchApplication(
                patch_file=patch.patch_file,
                target=target_label,
                applied_count=applied,
                skipped_count=skipped,
            )
        )
        return data

    def _apply_structured_patch(self, data: Any, patch: _StructuredSourcePatch) -> Any:
        spec = patch.spec
        target_label = f'{spec.target.source}/{spec.target.file}'
        applied = 0
        skipped = 0

        for op in spec.ops:
            origin = (
                get_nested_value(cast(dict[str, Any], data), op.path)
                if isinstance(data, dict)
                else None
            )
            if origin is None:
                self._record_issue(
                    PatchIssue(
                        kind='missing_path',
                        patch_file=patch.patch_file,
                        target=target_label,
                        message=(
                            f'补丁 {patch.patch_file} ({op.op}) 路径 {op.path!r} '
                            f'在 {target_label} 中不存在，已跳过'
                        ),
                    )
                )
                continue
            if not isinstance(origin, list):
                raise SourcePatchError(
                    f'补丁 {patch.patch_file} ({op.op}) 要求目标 {target_label}:{op.path} '
                    f'为列表，实际为 {type(origin).__name__}'
                )

            op_applied, op_skipped = self._apply_structured_op(
                origin, op, patch.patch_file, target_label
            )
            applied += op_applied
            skipped += op_skipped

        self._report.applications.append(
            PatchApplication(
                patch_file=patch.patch_file,
                target=target_label,
                applied_count=applied,
                skipped_count=skipped,
            )
        )
        return data

    def _apply_structured_op(
        self,
        origin: list[Any],
        op: PatchOp,
        patch_file: str,
        target_label: str,
    ) -> tuple[int, int]:
        applied = 0
        skipped = 0
        index = _build_record_index(origin, key=op.key)

        if isinstance(op, AddMissingOp):
            for item in op.items:
                if op.key not in item:
                    raise SourcePatchError(
                        f'补丁 {patch_file} (add_missing) 记录缺少主键字段 {op.key!r}'
                    )
                record_id = item[op.key]
                if record_id in index:
                    skipped += 1
                    _, existing = index[record_id]
                    kind: PatchIssueKind = 'stale' if existing == item else 'conflict'
                    detail = (
                        '且内容一致（可清理）'
                        if kind == 'stale'
                        else '且内容不同，已保留上游数据'
                    )
                    self._record_issue(
                        PatchIssue(
                            kind=kind,
                            patch_file=patch_file,
                            target=target_label,
                            record_id=record_id,
                            message=(
                                f'补丁 {patch_file} (add_missing) 条目 '
                                f'{op.key}={record_id} 已存在于 {target_label} {detail}'
                            ),
                        )
                    )
                    continue
                new_item = deepcopy(item)
                index[record_id] = (len(origin), new_item)
                origin.append(new_item)
                applied += 1

        elif isinstance(op, ReplaceOp):
            for item in op.items:
                if op.key not in item:
                    raise SourcePatchError(
                        f'补丁 {patch_file} (replace) 记录缺少主键字段 {op.key!r}'
                    )
                record_id = item[op.key]
                new_item = deepcopy(item)
                if record_id in index:
                    pos, existing = index[record_id]
                    if existing == new_item:
                        skipped += 1
                        self._record_issue(
                            PatchIssue(
                                kind='stale',
                                patch_file=patch_file,
                                target=target_label,
                                record_id=record_id,
                                message=(
                                    f'补丁 {patch_file} (replace) 条目 '
                                    f'{op.key}={record_id} 与 {target_label} 现状一致，已跳过（可清理）'
                                ),
                            )
                        )
                        continue
                    origin[pos] = new_item
                    index[record_id] = (pos, new_item)
                else:
                    index[record_id] = (len(origin), new_item)
                    origin.append(new_item)
                applied += 1

        elif isinstance(op, MergeOp):
            entry = index.get(op.id)
            if entry is None:
                skipped += 1
                self._record_issue(
                    PatchIssue(
                        kind='unmatched_id',
                        patch_file=patch_file,
                        target=target_label,
                        record_id=op.id,
                        message=(
                            f'补丁 {patch_file} (merge) 在 {target_label}:{op.path} '
                            f'中未找到 {op.key}={op.id}'
                        ),
                    )
                )
                return applied, skipped

            _, record = entry
            if op.expect is not None:
                mismatches = {
                    field_name: (expected, record.get(field_name))
                    for field_name, expected in op.expect.items()
                    if record.get(field_name) != expected
                }
                if mismatches:
                    skipped += 1
                    self._record_issue(
                        PatchIssue(
                            kind='expect_mismatch',
                            patch_file=patch_file,
                            target=target_label,
                            record_id=op.id,
                            message=(
                                f'补丁 {patch_file} (merge) 前置断言不匹配 '
                                f'({target_label} {op.key}={op.id}): {mismatches}'
                            ),
                        )
                    )
                    return applied, skipped

            if all(record.get(k) == v for k, v in op.set.items()):
                skipped += 1
                self._record_issue(
                    PatchIssue(
                        kind='stale',
                        patch_file=patch_file,
                        target=target_label,
                        record_id=op.id,
                        message=(
                            f'补丁 {patch_file} (merge) 目标字段已与 {target_label} '
                            f'{op.key}={op.id} 一致，已跳过（可清理）'
                        ),
                    )
                )
                return applied, skipped

            for field_name, value in op.set.items():
                record[field_name] = deepcopy(value)
            applied += 1

        elif isinstance(op, RemoveOp):
            to_remove: set[Any] = set()
            for record_id in op.ids:
                if record_id not in index:
                    skipped += 1
                    self._record_issue(
                        PatchIssue(
                            kind='unmatched_id',
                            patch_file=patch_file,
                            target=target_label,
                            record_id=record_id,
                            message=(
                                f'补丁 {patch_file} (remove) 在 {target_label}:{op.path} '
                                f'中未找到 {op.key}={record_id}'
                            ),
                        )
                    )
                    continue
                to_remove.add(record_id)
                applied += 1
            if to_remove:
                origin[:] = [
                    item
                    for item in origin
                    if not (isinstance(item, dict) and item.get(op.key) in to_remove)
                ]

        return applied, skipped
