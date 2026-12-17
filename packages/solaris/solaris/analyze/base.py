from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import KW_ONLY, dataclass, field
import math
from pathlib import Path
from typing import Any, ClassVar, cast
import xml.etree.ElementTree as ET

from pydantic_core import from_json as _pydantic_from_json
from sqlmodel import Session

from solaris.analyze.settings import DataSourceDirSettings
from solaris.typing import JSON, Paths
from solaris.utils import get_nested_value

from .typing_ import (
    AnalyzeData,
    DataSourceType,
    JSONObject,
    Patch,
)

_NUM_START_CHARS = frozenset('0123456789-+.')
# 单次 run_all_analyzer 执行期间共享已解析的只读源文件，避免跨分析器重复读盘和反序列化。
_SOURCE_CACHE: ContextVar[dict[Path, JSONObject] | None] = ContextVar(
    'solaris_source_cache', default=None
)


@contextmanager
def source_cache_scope() -> Iterator[dict[Path, JSONObject]]:
    """在当前上下文中启用源文件解析缓存，退出时自动释放。"""
    cache: dict[Path, JSONObject] = {}
    token = _SOURCE_CACHE.set(cache)
    try:
        yield cache
    finally:
        _SOURCE_CACHE.reset(token)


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


def _clone_path_for_mutation(data: Any, path: str | list[str]) -> Any:
    """仅沿 patch['path'] 浅拷贝目标路径上的容器，避免修改共享源文件缓存。"""
    parts = path.split('.') if isinstance(path, str) else list(path)
    if not parts or not isinstance(data, dict):
        return data
    new_root = dict(data)
    current: dict[str, Any] = new_root
    for key in parts[:-1]:
        nxt = current.get(key)
        if not isinstance(nxt, dict):
            return new_root
        nxt_copy = dict(nxt)
        current[key] = nxt_copy
        current = nxt_copy
    leaf_key = parts[-1]
    if leaf_key in current:
        leaf = current[leaf_key]
        if isinstance(leaf, list):
            current[leaf_key] = list(leaf)
        elif isinstance(leaf, dict):
            current[leaf_key] = dict(leaf)
    return new_root


@dataclass
class DataImportConfig:
    SOURCE_DIR_SETTINGS: ClassVar[DataSourceDirSettings] = DataSourceDirSettings()
    _: KW_ONLY
    patch_paths: Paths = field(default_factory=tuple)
    html5_paths: Paths = field(default_factory=tuple)
    unity_paths: Paths = field(default_factory=tuple)
    flash_paths: Paths = field(default_factory=tuple)

    def __post_init__(self):
        self.patch_paths = self._resolve_paths(
            self.SOURCE_DIR_SETTINGS.PATCH_DIR, self.patch_paths
        )
        self.html5_paths = self._resolve_paths(
            self.SOURCE_DIR_SETTINGS.HTML5_DIR, self.html5_paths
        )
        self.unity_paths = self._resolve_paths(
            self.SOURCE_DIR_SETTINGS.UNITY_DIR, self.unity_paths
        )
        self.flash_paths = self._resolve_paths(
            self.SOURCE_DIR_SETTINGS.FLASH_DIR, self.flash_paths
        )

    def _resolve_paths(self, base_dir: Path, paths: Paths) -> tuple[Path, ...]:
        """将字符串路径解析为完整的Path对象"""
        return tuple(base_dir.joinpath(path) for path in paths)

    def __add__(self, other: 'DataImportConfig') -> 'DataImportConfig':
        if not isinstance(other, DataImportConfig):
            raise ValueError(f'other must be DataImportConfig, but got {type(other)}')
        obj = DataImportConfig()
        obj.patch_paths = tuple(dict.fromkeys((*self.patch_paths, *other.patch_paths)))
        obj.html5_paths = tuple(dict.fromkeys((*self.html5_paths, *other.html5_paths)))
        obj.unity_paths = tuple(dict.fromkeys((*self.unity_paths, *other.unity_paths)))
        obj.flash_paths = tuple(dict.fromkeys((*self.flash_paths, *other.flash_paths)))
        return obj

    @classmethod
    def set_source_dir(cls, settings: DataSourceDirSettings) -> None:
        cls.SOURCE_DIR_SETTINGS = settings


class DataLoader(ABC):
    """数据加载器抽象基类"""

    def __init__(self) -> None:
        super().__init__()
        self.data = self._load_sources(self.get_data_import_config())
        for patch in self.data.get('patch', {}).values():
            self._apply_patch(patch)

    def _load_sources(self, import_config: DataImportConfig) -> AnalyzeData:
        base_dirs: DataSourceDirSettings = import_config.SOURCE_DIR_SETTINGS
        return {
            'html5': self._load_data_by_category(
                import_config.html5_paths, base_dirs.HTML5_DIR, self._load_html5_data
            ),
            'unity': self._load_data_by_category(
                import_config.unity_paths, base_dirs.UNITY_DIR, self._load_unity_data
            ),
            'flash': self._load_data_by_category(
                import_config.flash_paths, base_dirs.FLASH_DIR, self._load_flash_data
            ),
            'patch': self._load_data_by_category(
                import_config.patch_paths, base_dirs.PATCH_DIR, self._load_patch
            ),
        }

    def _apply_patch(self, patch: Patch) -> None:
        target = patch['target']
        source = patch['type']
        content = patch['content']
        source_data = self.data.get(source)
        if source_data is None:
            raise ValueError(f'data.{source} is required')
        if patch['mode'] == 'create':
            # create 补丁以业务 ID 重建整份数据，也用于提供客户端缺失的字典。
            content = self._process_create_patch_content(content)
            source_data[target] = content  # type: ignore[assignment]
            return

        for path, original_data in list(source_data.items()):
            if path != target:
                continue
            # 沿补丁路径浅拷贝后再就地合并，避免污染跨分析器共享的源文件缓存。
            cloned = _clone_path_for_mutation(original_data, patch['path'])
            source_data[path] = cloned
            origin = get_nested_value(cast(dict, cloned), patch['path'])
            if origin is None:
                continue
            if not isinstance(origin, type(content)):
                raise ValueError(f'patch {path} content type mismatch')
            # append 只覆盖已声明的数据位置，保留未命中补丁的源配置。
            if isinstance(origin, list) and isinstance(content, list):
                origin.extend(content)
            elif isinstance(origin, dict) and isinstance(content, dict):
                origin.update(content)

    @staticmethod
    def _load_data_by_category(
        paths: Paths, base_dir: Path, loader_func: Callable[[str | Path], Any]
    ) -> dict[str, Any]:
        """根据路径列表和加载函数加载数据"""
        return {
            Path(path).relative_to(base_dir).as_posix(): loader_func(path)
            for path in paths
        }

    @classmethod
    def _load_patch(cls, path: str | Path) -> Patch:
        return cast(Patch, cls._load_data(path))

    @classmethod
    def _load_data(cls, path: str | Path) -> JSONObject:
        """加载数据，按内容首字节分流 JSON / XML，并在导入作用域内复用只读缓存。"""
        resolved = Path(path).resolve()
        cache = _SOURCE_CACHE.get()
        if cache is not None and resolved in cache:
            return cache[resolved]

        raw = resolved.read_bytes()
        # 部分 .xml 后缀文件实际内容为 JSON（如 PetLeftAndRightXmlInfo_petClass.xml），
        # 因此按去除空白与 UTF-8 BOM 后的首字节区分格式。
        stripped = raw.lstrip(b' \t\r\n\xef\xbb\xbf')
        if stripped.startswith(b'<'):
            parsed = _parse_xml_bytes(raw)
        else:
            try:
                parsed = cast(JSONObject, _loads_json_bytes(raw))
            except ValueError:
                parsed = _parse_xml_bytes(raw)

        if cache is not None:
            cache[resolved] = parsed
        return parsed

    @classmethod
    def _load_flash_data(cls, path: str | Path) -> JSONObject:
        return cls._load_data(path)

    @classmethod
    def _load_unity_data(cls, path: str | Path) -> JSONObject:
        return cls._load_data(path)

    @classmethod
    def _load_html5_data(cls, path: str | Path) -> JSONObject:
        return cls._load_data(path)

    @classmethod
    @abstractmethod
    def get_data_import_config(cls) -> 'DataImportConfig':
        pass

    def _get_data(self, source: DataSourceType, key: str) -> Any:
        source_data = self.data.get(source)
        if source_data is None:
            raise ValueError(f'data.{source} is required')
        if key not in source_data:
            raise ValueError(f'data.{source}.{key} is required')
        return source_data[key]

    @staticmethod
    def _process_create_patch_content(content: JSON) -> JSONObject:
        """处理补丁 content，将内容转换为以 ID 为键的字典格式

        Args:
                content: 输入的JSON内容，可以是字典或列表

        Returns:
                JSONObject: 以ID为键的字典，键为整数类型的ID，值为原始数据

        Raises:
                ValueError: 当ID不是有效的字符串、整数或浮点数类型时抛出异常
        """
        new_content = {}
        for index, value in enumerate(
            content.values() if isinstance(content, dict) else content
        ):
            if isinstance(value, dict):
                resource_id = value.get('id', value.get('ID', index))
            else:
                resource_id = index

            if not isinstance(resource_id, (str, int, float)):
                raise ValueError(f'invalid id: {resource_id}')

            new_content[int(resource_id)] = value

        return new_content


class BaseAnalyzer(ABC):
    """分析器抽象基类"""

    @abstractmethod
    def analyze(self, session: Session) -> None:
        """解析源数据并添加 ORM 记录；事务由调用方统一管理。"""
        ...

    @classmethod
    def get_list_info(cls) -> str:
        """获取在列表选项中显示的信息字符串

        Returns:
                str: 包含分析器信息的字符串，包括类名和数据导入配置
        """
        class_name = cls.__name__
        class_path = cls.__module__
        return f'分析器: {class_name} | {class_path}'


class BaseDataSourceAnalyzer(DataLoader, BaseAnalyzer, ABC):
    """数据源分析器抽象基类"""

    @classmethod
    def get_list_info(cls) -> str:
        """获取在列表选项中显示的信息字符串

        Returns:
                str: 包含分析器信息的字符串，包括类名、模块路径和数据导入配置
        """
        config = cls.get_data_import_config()
        base_dir = config.SOURCE_DIR_SETTINGS.BASE_DIR
        info_parts = [super().get_list_info()]
        for paths, label in (
            (config.patch_paths, '补丁文件'),
            (config.html5_paths, 'HTML5文件'),
            (config.unity_paths, 'Unity文件'),
            (config.flash_paths, 'Flash文件'),
        ):
            if not paths:
                continue
            paths_str = '\n'.join(
                f'    {Path(path).relative_to(base_dir)}' for path in paths
            )
            info_parts.append(f'{label}: \n{paths_str}')
        return '\n  '.join(info_parts)
