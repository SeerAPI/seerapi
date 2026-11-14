from collections.abc import Sequence
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import warnings

from seer_config_parser._utils import change_workdir, import_all_classes
from seer_config_parser.base import BaseParser, parsed_config_filename

__package_name__ = 'seer-config-parser'
try:
    __version__ = version(__package_name__)
except PackageNotFoundError:
    __version__ = None

PARSER_DEFAULT_PACKAGE_NAME = 'seer_config_parser.parsers'


def _format_parser_error(parser_cls: type[BaseParser], exc: Exception) -> str:
    """格式化 parser 解析错误信息，包含 parser 内部的报错位置"""
    import inspect
    import traceback

    tb = traceback.extract_tb(exc.__traceback__)
    if not tb:
        return f'{parser_cls.__name__} 解析失败: {exc.__class__.__name__}: {exc}'

    try:
        parser_file = Path(inspect.getfile(parser_cls)).resolve()
    except (TypeError, OSError):
        parser_file = None

    target_frame = None
    if parser_file:
        for frame in reversed(tb):
            if Path(frame.filename).resolve() == parser_file:
                target_frame = frame
                break

    if target_frame is None:
        target_frame = tb[-1]

    location = f'{target_frame.filename}:{target_frame.lineno} in {target_frame.name}'
    return (
        f'{parser_cls.__name__} 解析失败 ({location}): {exc.__class__.__name__}: {exc}'
    )


class ParserExecutionError(Exception):
    """解析器执行异常

    当解析器执行过程中发生异常时抛出，包含解析器内部的报错位置
    """

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message

    def __str__(self) -> str:
        return self.message

    def __repr__(self) -> str:
        return f'ParserExecutionError([{self.message}])'


def import_parser_classes(
    package_name: str = PARSER_DEFAULT_PACKAGE_NAME,
) -> list[type[BaseParser]]:
    """导入包下的所有解析器类

    Args:
            package_name: 包名，默认为 "seer_config_parser.parsers"

    Returns:
            解析器类列表
    """
    parsers = import_all_classes(
        package_name,
        BaseParser,
    )
    parsed_files = {}
    for parser in parsers:
        filename = parsed_config_filename(parser.source_config_filename())
        if filename in parsed_files:
            warnings.warn(
                f'解析器的输出文件名重复: "{filename}"，'
                f'冲突的解析器: {parsed_files[filename].__name__} 和 {parser.__name__}，'
                f'输出文件名由 source_config_filename 推导，'
                f'请检查这些解析器的源文件名',
                UserWarning,
            )
        parsed_files[filename] = parser
    return parsers


def filter_parser_classes(
    parser_classes: list[type[BaseParser]],
    names: Sequence[str],
) -> tuple[list[type[BaseParser]], set[str]]:
    """按源文件名筛选解析器类

    支持带扩展名（如 "monsters.bytes"）或不带扩展名（如 "monsters"）的匹配。
    不带扩展名时会去掉 source_config_filename 的扩展名后进行比较。

    Args:
            parser_classes: 解析器类列表
            names: 要匹配的源文件名列表

    Returns:
            (匹配的解析器类列表, 未匹配到的名称集合)
    """
    name_set = set(names)

    def _matches(cls: type[BaseParser]) -> bool:
        source = cls.source_config_filename()
        stem = source.rsplit('.', 1)[0] if '.' in source else source
        return source in name_set or stem in name_set

    filtered = [cls for cls in parser_classes if _matches(cls)]
    matched_names: set[str] = set()
    for cls in filtered:
        source = cls.source_config_filename()
        stem = source.rsplit('.', 1)[0] if '.' in source else source
        matched_names.update(name_set & {source, stem})
    not_found = name_set - matched_names
    return filtered, not_found


def run_all_parser(
    parser_classes: list[type[BaseParser]],
    source_dir: Path,
    output_dir: Path,
) -> None:
    """运行所有解析器
    Args:
            parser_classes: 解析器类列表
            source_dir: 源配置文件目录
            output_dir: 解析结果输出目录
    """

    exceptions: list[tuple[type[BaseParser], Exception]] = []
    parsed_data = {}
    with change_workdir(source_dir):
        for parser_cls in parser_classes:
            parser = parser_cls()
            try:
                data = parser.load_source_config()
            except FileNotFoundError:
                warnings.warn(
                    f'配置文件不存在: {parser_cls.source_config_filename()}',
                    UserWarning,
                )
                continue
            try:
                parsed_data[parser_cls] = parser.parse(data)
            except Exception as e:
                exceptions.append((parser_cls, e))

    if exceptions:
        raise ParserExecutionError(
            f'解析器执行异常，共发生 {len(exceptions)} 个异常:\n'
            + '\n'.join(
                _format_parser_error(parser_cls, e) for parser_cls, e in exceptions
            )
        )
    output_dir.mkdir(parents=True, exist_ok=True)
    with change_workdir(output_dir):
        for parser_cls, data in parsed_data.items():
            parser = parser_cls()
            parser.save_parsed_config(data)


__all__ = [
    'BaseParser',
    'filter_parser_classes',
    'import_parser_classes',
    'run_all_parser',
]
