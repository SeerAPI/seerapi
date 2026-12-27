from abc import ABC, abstractmethod
from dataclasses import KW_ONLY, dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, ClassVar

from sqlmodel import Session

from solaris.analyze.settings import DataSourceDirSettings
from solaris.typing import Paths

from .store import SourceStore
from .typing_ import DataSourceType


def _normalize_declared_paths(paths: Paths) -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            PurePosixPath(str(p).replace('\\', '/')).as_posix() for p in paths
        )
    )


@dataclass
class DataImportConfig:
    SOURCE_DIR_SETTINGS: ClassVar[DataSourceDirSettings] = DataSourceDirSettings()
    _: KW_ONLY
    patch_paths: tuple[str, ...] = field(default_factory=tuple)
    html5_paths: tuple[str, ...] = field(default_factory=tuple)
    unity_paths: tuple[str, ...] = field(default_factory=tuple)
    flash_paths: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        self.patch_paths = _normalize_declared_paths(self.patch_paths)
        self.html5_paths = _normalize_declared_paths(self.html5_paths)
        self.unity_paths = _normalize_declared_paths(self.unity_paths)
        self.flash_paths = _normalize_declared_paths(self.flash_paths)

    def __add__(self, other: 'DataImportConfig') -> 'DataImportConfig':
        if not isinstance(other, DataImportConfig):
            raise ValueError(f'other must be DataImportConfig, but got {type(other)}')
        return DataImportConfig(
            patch_paths=tuple(dict.fromkeys((*self.patch_paths, *other.patch_paths))),
            html5_paths=tuple(dict.fromkeys((*self.html5_paths, *other.html5_paths))),
            unity_paths=tuple(dict.fromkeys((*self.unity_paths, *other.unity_paths))),
            flash_paths=tuple(dict.fromkeys((*self.flash_paths, *other.flash_paths))),
        )

    @classmethod
    def set_source_dir(cls, settings: DataSourceDirSettings) -> None:
        cls.SOURCE_DIR_SETTINGS = settings


class DataLoader(ABC):
    """基于 SourceStore 的数据加载器抽象基类。"""

    def __init__(self, source_store: SourceStore | None = None) -> None:
        super().__init__()
        self._store = (
            source_store
            if source_store is not None
            else SourceStore(DataImportConfig.SOURCE_DIR_SETTINGS)
        )

    @property
    def source_store(self) -> SourceStore:
        return self._store

    @classmethod
    @abstractmethod
    def get_data_import_config(cls) -> DataImportConfig:
        pass

    def _get_data(self, source: DataSourceType, key: str) -> Any:
        return self._store.get(source, key)


class BaseAnalyzer(ABC):
    """分析器抽象基类"""

    @abstractmethod
    def analyze(self, session: Session) -> None:
        """解析源数据并添加 ORM 记录；事务由调用方统一管理。"""
        ...

    @classmethod
    def get_list_info(cls, settings: DataSourceDirSettings | None = None) -> str:
        """获取在列表选项中显示的信息字符串。"""
        class_name = cls.__name__
        class_path = cls.__module__
        return f'分析器: {class_name} | {class_path}'


def _format_display_path(base_dir: Path, category_dir: Path, rel_path: str) -> str:
    full_path = category_dir / rel_path
    try:
        return str(full_path.relative_to(base_dir))
    except ValueError:
        return str(full_path)


class BaseDataSourceAnalyzer(DataLoader, BaseAnalyzer, ABC):
    """数据源分析器抽象基类"""

    @classmethod
    def get_list_info(cls, settings: DataSourceDirSettings | None = None) -> str:
        """获取在列表选项中显示的信息字符串，包括类名、模块路径与声明的数据文件。"""
        config = cls.get_data_import_config()
        dir_settings = settings or config.SOURCE_DIR_SETTINGS
        base_dir = dir_settings.BASE_DIR
        info_parts = [super().get_list_info(dir_settings)]
        for paths, category_dir, label in (
            (config.patch_paths, dir_settings.PATCH_DIR, '补丁文件'),
            (config.html5_paths, dir_settings.HTML5_DIR, 'HTML5文件'),
            (config.unity_paths, dir_settings.UNITY_DIR, 'Unity文件'),
            (config.flash_paths, dir_settings.FLASH_DIR, 'Flash文件'),
        ):
            if not paths:
                continue
            paths_str = '\n'.join(
                f'    {_format_display_path(base_dir, category_dir, path)}'
                for path in paths
            )
            info_parts.append(f'{label}: \n{paths_str}')
        return '\n  '.join(info_parts)
