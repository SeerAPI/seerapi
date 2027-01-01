"""公开路径、参数及源文件位置的声明。"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import cache
import re
from string import Formatter


def validate_relative_path(path: str) -> str:
    """校验使用 `/` 分隔的规范相对路径，禁止路径穿越、反斜杠及控制字符。"""
    if (
        not isinstance(path, str)
        or not path
        or any(character in path for character in '\\:?#')
        or any(ord(character) < 32 or ord(character) == 127 for character in path)
        or any(part in ('', '.', '..') for part in path.split('/'))
    ):
        raise ValueError(f'资源路径必须是使用 / 分隔的相对路径：{path!r}')
    return path


@cache
def _compile_path_pattern(path_template: str) -> re.Pattern[str]:
    parts: list[str] = [r'\A']
    for literal, field_name, format_spec, conversion in Formatter().parse(
        path_template
    ):
        if literal:
            parts.append(re.escape(literal))
        if field_name is not None:
            if not field_name.isidentifier() or format_spec or conversion:
                raise ValueError(f'资源路径模板包含无效占位符：{path_template!r}')
            parts.append(f'(?P<{field_name}>[^/]+)')
    parts.append(r'\Z')
    return re.compile(''.join(parts))


@cache
def _compile_param_pattern(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern)


@dataclass(frozen=True)
class AssetParameter:
    name: str
    description: str
    pattern: str = r'^[0-9]+$'
    values: tuple[str, ...] = ()
    example: str = '123'

    def matches(self, value: str) -> bool:
        """判断参数取值是否符合枚举或正则约束。"""
        if self.values:
            return value in self.values
        return _compile_param_pattern(self.pattern).fullmatch(value) is not None


@dataclass(frozen=True)
class AssetRoute:
    name: str
    path: str
    source: str
    summary: str
    parameters: tuple[AssetParameter, ...]
    value_maps: dict[str, dict[str, str]] = field(default_factory=dict)
    media_type: str = 'image/png'

    def template(self, **bindings: str | int) -> str:
        """将公开路径参数绑定到模型字段或常量，保留未绑定的占位符。

        例如 PET_HEAD.template(id='{resource_id}')，或
        ITEM_ICON.template(category_id=11, id='{item_id}')。
        返回相对路径，适合直接传给 AssetPathField。
        """
        values: dict[str, str | int] = {
            parameter.name: '{' + parameter.name + '}' for parameter in self.parameters
        }
        if bindings.keys() - values.keys():
            raise ValueError(f'{self.name} 包含未知的路径参数')
        return self.path.format_map(values | bindings)

    def source_path(self, **parameters: str) -> str:
        """将已校验的公开路径参数映射为资源根目录下的文件路径。"""
        values = dict(parameters)
        for name, mapping in self.value_maps.items():
            values[name] = mapping[values[name]]
        return self.source.format_map(values)

    def match_public_path(self, public_path: str) -> dict[str, str] | None:
        """反向匹配公开相对路径并校验参数；不匹配时返回 None。"""
        try:
            validate_relative_path(public_path)
        except ValueError:
            return None
        matched = _compile_path_pattern(self.path).fullmatch(public_path)
        if matched is None:
            return None
        groups = matched.groupdict()
        for parameter in self.parameters:
            value = groups.get(parameter.name)
            if value is None or not parameter.matches(value):
                return None
        return groups


@dataclass(frozen=True, slots=True)
class ResolvedAssetRoute:
    """公开路径反向解析后的路由、参数与源文件路径结果。"""

    route: AssetRoute
    public_path: str
    parameters: dict[str, str]
    source_path: str


def match_asset_routes(
    public_path: str,
    asset_routes: Sequence[AssetRoute],
) -> ResolvedAssetRoute:
    """按给定路由顺序解析公开路径到源文件路径；未命中时抛出 ValueError。"""
    validate_relative_path(public_path)
    for route in asset_routes:
        params = route.match_public_path(public_path)
        if params is not None:
            source = validate_relative_path(route.source_path(**params))
            return ResolvedAssetRoute(
                route=route,
                public_path=public_path,
                parameters=params,
                source_path=source,
            )
    raise ValueError(f'公开路径未匹配任何已注册资源路由：{public_path!r}')
