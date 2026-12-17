"""声明二进制资源路径，分别生成可持久化的路径和部署环境下的 URL。"""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from functools import cache
from string import Formatter
from types import MappingProxyType
from typing import Any, Literal, TypeAlias, TypeVar, get_args
from urllib.parse import quote, urlsplit

from pydantic import BaseModel
from sqlalchemy import inspect
from sqlmodel import JSON, Field

TModel = TypeVar('TModel', bound=BaseModel)
AssetPlatform = Literal['unity', 'flash', 'html5']
# Mapping 的键类型不变，需要分别接受整数键、字符串键及混合键。
AssetValueMap: TypeAlias = (
    Mapping[int, str] | Mapping[str, str] | Mapping[int | str, str]
)
_ASSET_PATH_KEY = 'x-asset-path'


def _validate_platform(platform: str) -> None:
    if platform not in get_args(AssetPlatform):
        raise ValueError(
            f'不支持的资源平台：{platform!r}，请选择 unity、flash 或 html5'
        )


@dataclass(frozen=True)
class _AssetPath:
    template: str
    platform: AssetPlatform = 'unity'
    url_field: str | None = None
    multiple: bool = False
    fallback_template: str | None = None
    value_maps: dict[str, dict[str, str]] = dataclass_field(default_factory=dict)


def _empty_list() -> list[str]:
    # 避免使用内置 list 作为 default_factory：Pydantic 对内置类型调用 inspect.signature 会触发词法分析与编译。
    return []


@cache
def _template_fields(template: str) -> tuple[str, ...]:
    names = []
    for _, name, format_spec, conversion in Formatter().parse(template):
        if name is not None:
            if not name.isidentifier() or format_spec or conversion:
                raise ValueError('资源路径模板只支持 {字段名} 占位符')
            names.append(name)
    return tuple(dict.fromkeys(names))


def AssetPathField(
    *,
    description: str,
    template: str,
    platform: AssetPlatform = 'unity',
    url_field: str | None = None,
    multiple: bool = False,
    fallback_template: str | None = None,
    value_maps: Mapping[str, AssetValueMap] | None = None,
) -> Any:
    """声明可持久化的路径模板；路径列表使用 JSON 存储。

    单值路径默认为 None，路径列表默认为空列表。URL 字段可按 API 需要声明，
    不影响路径本身的持久化。模板只接受同一模型的简单字段名；列表模板须引用
    一个列表字段，按其元素顺序展开。value_maps 将编号映射到路径片段；单值
    模板依赖字段为 None 时可使用 fallback_template。
    platform 指定资源所属平台，默认 unity，用于选择生成 URL 的基础地址。
    """
    _validate_platform(platform)
    names = set(_template_fields(template))
    if fallback_template is not None:
        if multiple:
            raise ValueError('路径列表不支持回退模板')
        names.update(_template_fields(fallback_template))
    if value_maps is not None and not value_maps.keys() <= names:
        raise ValueError('路径值映射必须对应模板中的字段')
    if url_field is not None and not url_field.isidentifier():
        raise ValueError('资源 URL 字段名无效')
    declaration: dict[str, Any] = {
        'template': template,
        'platform': platform,
        'url_field': url_field,
    }
    if multiple:
        declaration['multiple'] = True
    if fallback_template is not None:
        declaration['fallback_template'] = fallback_template
    if value_maps is not None:
        # JSON Schema 的对象键是字符串；运行时与序列化后的声明使用相同格式。
        declaration['value_maps'] = {
            name: {str(key): value for key, value in mapping.items()}
            for name, mapping in value_maps.items()
        }
    return Field(
        **(
            {'default_factory': _empty_list, 'sa_type': JSON}
            if multiple
            else {'default': None}
        ),
        description=description,
        schema_extra={
            'json_schema_extra': {_ASSET_PATH_KEY: declaration},
        },
    )


@cache
def _asset_field_names(model_cls: type[BaseModel]) -> tuple[str, ...]:
    """按模型类缓存声明了资源路径的字段名，避免对无资源字段的模型重复遍历。"""
    return tuple(
        name
        for name, field in model_cls.model_fields.items()
        if isinstance(field.json_schema_extra, dict)
        and _ASSET_PATH_KEY in field.json_schema_extra
    )


def _asset_fields_for_type(
    model_cls: type[BaseModel],
) -> tuple[tuple[str, _AssetPath], ...]:
    names = _asset_field_names(model_cls)
    if not names:
        return ()
    # 实时读取 json_schema_extra 字典，允许测试在运行时 monkeypatch 声明属性。
    model_fields = model_cls.model_fields
    return tuple(
        (name, _AssetPath(**model_fields[name].json_schema_extra[_ASSET_PATH_KEY]))  # type: ignore[index]
        for name in names
    )


def _asset_fields(model: BaseModel) -> Iterator[tuple[str, _AssetPath]]:
    yield from _asset_fields_for_type(type(model))


def _validate_path(path: str) -> None:
    if (
        not isinstance(path, str)
        or not path
        or any(character in path for character in '\\:?#')
        or any(ord(character) < 32 or ord(character) == 127 for character in path)
        or any(part in ('', '.', '..') for part in path.split('/'))
    ):
        raise ValueError(f'资源路径必须是使用 / 分隔的相对路径：{path!r}')


def _format_path(
    template: str, values: dict[str, Any], declaration: _AssetPath
) -> str | None:
    mapped: dict[str, str | int] = {}
    for name, value in values.items():
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, (str, int)):
            raise ValueError(f'路径模板字段 {name} 必须是字符串或整数')
        if name in declaration.value_maps:
            mapping = declaration.value_maps[name]
            if str(value) not in mapping:
                raise ValueError(f'路径模板字段 {name} 没有对应的值映射：{value!r}')
            value = mapping[str(value)]
        mapped[name] = value
    return template.format_map(mapped)


def _render_path(
    model: BaseModel, template: str, declaration: _AssetPath
) -> str | list[str] | None:
    values: dict[str, Any] = {}
    for name in _template_fields(template):
        if name not in type(model).model_fields:
            raise ValueError(f'路径模板引用未知字段：{name}')
        values[name] = getattr(model, name)
    if not declaration.multiple:
        return _format_path(template, values, declaration)

    list_fields = [name for name, value in values.items() if isinstance(value, list)]
    if len(list_fields) != 1:
        raise ValueError('路径列表模板必须引用且仅引用一个列表字段')
    item_field = list_fields[0]
    paths = []
    for item in values[item_field]:
        path = _format_path(template, values | {item_field: item}, declaration)
        if path is None:
            raise ValueError('路径列表模板字段不能为空')
        paths.append(path)
    return paths


def populate_asset_paths(model: BaseModel) -> None:
    """在入库前填充未显式赋值的路径；保留显式路径和表示无资源的 None。

    此函数修改传入对象。模板依赖字段变化后，调用方需要显式更新路径，
    不会在读取 ORM 对象时重新计算或覆盖已保存的资源位置。
    """
    asset_fields = _asset_fields_for_type(type(model))
    if not asset_fields:
        return
    state = inspect(model, raiseerr=False)
    can_generate = state is None or state.transient or state.pending
    for name, declaration in asset_fields:
        path = getattr(model, name)
        if (
            can_generate
            and (path is None or (declaration.multiple and path == []))
            and name not in model.model_fields_set
        ):
            path = _render_path(model, declaration.template, declaration)
            if path is None and declaration.fallback_template is not None:
                path = _render_path(model, declaration.fallback_template, declaration)
        if declaration.multiple:
            if not isinstance(path, list):
                raise ValueError(f'{name} 必须是相对路径列表')
            for item in path:
                _validate_path(item)
        elif path is not None:
            _validate_path(path)
        setattr(model, name, path)


@dataclass(frozen=True)
class AssetURLGenerator:
    """按平台生成 URL。"""

    asset_base_urls: Mapping[AssetPlatform, str] = dataclass_field(default_factory=dict)

    def __post_init__(self) -> None:
        base_urls: dict[AssetPlatform, str] = {}
        for platform, base_url in self.asset_base_urls.items():
            _validate_platform(platform)
            self._validate_base_url(base_url)
            base_urls[platform] = base_url
        object.__setattr__(self, 'asset_base_urls', MappingProxyType(base_urls))

    @staticmethod
    def _validate_base_url(base_url: str) -> None:
        parsed = urlsplit(base_url)
        if (
            parsed.scheme not in ('http', 'https')
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or any(character in base_url for character in '\\?#')
            or any(
                character.isspace() or ord(character) < 32 or ord(character) == 127
                for character in base_url
            )
        ):
            raise ValueError(
                'asset_base_urls 中的地址必须是无认证信息、查询参数和片段的 HTTP(S) URL'
            )
        # 访问 port 可同时验证端口格式和范围。
        parsed.port

    def url(self, path: str | None, *, platform: AssetPlatform = 'unity') -> str | None:
        _validate_platform(platform)
        if path is None:
            return None
        _validate_path(path)
        base_url = self.asset_base_urls.get(platform)
        if base_url is None:
            raise ValueError(
                f'生成 {platform} 资源 URL 时必须提供对应的 asset_base_urls 配置'
            )
        # 路径按未转义文本保存；保留分隔符，对空格、Unicode、百分号等统一编码。
        return base_url.rstrip('/') + '/' + quote(path, safe='/')

    def generate(self, model: TModel) -> TModel:
        """复制 API 模型并填充声明的 URL，递归处理内嵌模型，不修改原对象。"""
        if type(model).model_config.get('table'):
            raise TypeError('请先将 ORM 转换为 API 模型，再生成资源 URL')
        updates = {
            name: self._generate_value(getattr(model, name))
            for name in type(model).model_fields
        }
        for path_field, declaration in _asset_fields(model):
            url_field = declaration.url_field
            if url_field is None:
                continue
            if url_field not in type(model).model_fields:
                raise ValueError(
                    f'{type(model).__name__} 缺少资源 URL 字段：{url_field}'
                )
            path = getattr(model, path_field)
            updates[url_field] = (
                [self.url(item, platform=declaration.platform) for item in path]
                if declaration.multiple
                else self.url(path, platform=declaration.platform)
            )
        return model.model_copy(update=updates)

    def _generate_value(self, value: Any) -> Any:
        if isinstance(value, BaseModel):
            return self.generate(value)
        if isinstance(value, list):
            return [self._generate_value(item) for item in value]
        if isinstance(value, tuple):
            return tuple(self._generate_value(item) for item in value)
        if isinstance(value, dict):
            return {key: self._generate_value(item) for key, item in value.items()}
        return value
