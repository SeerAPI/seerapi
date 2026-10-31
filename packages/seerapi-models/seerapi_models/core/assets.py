"""声明二进制资源路径，分别生成可持久化的路径和部署环境下的 URL。"""

from collections.abc import Iterator
from dataclasses import dataclass
from string import Formatter
from typing import Any, TypeVar
from urllib.parse import quote, urlsplit

from pydantic import BaseModel
from sqlalchemy import inspect
from sqlmodel import Field

TModel = TypeVar('TModel', bound=BaseModel)
_ASSET_PATH_KEY = 'x-asset-path'


def AssetPathField(*, template: str, url_field: str, description: str) -> Any:
    """声明可空的相对路径字段；模板只接受同一模型的简单字段名。"""
    for _, name, format_spec, conversion in Formatter().parse(template):
        if name is not None and (not name.isidentifier() or format_spec or conversion):
            raise ValueError('资源路径模板只支持 {字段名} 占位符')
    if not url_field.isidentifier():
        raise ValueError('资源 URL 字段名无效')
    return Field(
        default=None,
        description=description,
        schema_extra={
            'json_schema_extra': {
                _ASSET_PATH_KEY: {'template': template, 'url_field': url_field},
            },
        },
    )


def _asset_fields(model: BaseModel) -> Iterator[tuple[str, str, str]]:
    for name, field in type(model).model_fields.items():
        extra = field.json_schema_extra
        if isinstance(extra, dict) and _ASSET_PATH_KEY in extra:
            declaration = extra[_ASSET_PATH_KEY]
            yield name, declaration['template'], declaration['url_field']


def _validate_path(path: str) -> None:
    if (
        not isinstance(path, str)
        or not path
        or any(character in path for character in '\\:?#')
        or any(ord(character) < 32 or ord(character) == 127 for character in path)
        or any(part in ('', '.', '..') for part in path.split('/'))
    ):
        raise ValueError(f'资源路径必须是使用 / 分隔的相对路径：{path!r}')


def populate_asset_paths(model: BaseModel) -> None:
    """在入库前填充未显式赋值的路径；保留显式路径和表示无资源的 None。

    此函数修改传入对象。模板依赖字段变化后，调用方需要显式更新路径，
    不会在读取 ORM 对象时重新计算或覆盖已保存的资源位置。
    """
    state = inspect(model, raiseerr=False)
    can_generate = state is None or state.transient or state.pending
    for name, template, _ in _asset_fields(model):
        path = getattr(model, name)
        if can_generate and path is None and name not in model.model_fields_set:
            values: dict[str, str | int] = {}
            for _, dependency, _, _ in Formatter().parse(template):
                if dependency is None:
                    continue
                if dependency not in type(model).model_fields:
                    raise ValueError(f'{name} 的路径模板引用未知字段：{dependency}')
                value = getattr(model, dependency)
                if isinstance(value, bool) or not isinstance(value, (str, int)):
                    raise ValueError(
                        f'{name} 的路径模板字段 {dependency} 必须是字符串或整数'
                    )
                values[dependency] = value
            path = template.format_map(values)
        if path is not None:
            _validate_path(path)
        setattr(model, name, path)


@dataclass(frozen=True)
class AssetURLGenerator:
    """为独立的 API 模型生成完整 URL；配置只属于当前生成器实例。"""

    base_url: str | None = None

    def __post_init__(self) -> None:
        if self.base_url is None:
            return
        parsed = urlsplit(self.base_url)
        if (
            parsed.scheme not in ('http', 'https')
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or any(character in self.base_url for character in '\\?#')
            or any(
                character.isspace() or ord(character) < 32 or ord(character) == 127
                for character in self.base_url
            )
        ):
            raise ValueError(
                'asset_base_url 必须是无认证信息、查询参数和片段的 HTTP(S) URL'
            )
        # 访问 port 可同时验证端口格式和范围。
        parsed.port

    def url(self, path: str | None) -> str | None:
        if path is None:
            return None
        _validate_path(path)
        if self.base_url is None:
            raise ValueError('生成二进制资源 URL 时必须提供 asset_base_url')
        # 路径按未转义文本保存；保留分隔符，对空格、Unicode、百分号等统一编码。
        return self.base_url.rstrip('/') + '/' + quote(path, safe='/')

    def generate(self, model: TModel) -> TModel:
        """复制 API 模型并填充声明的 URL，递归处理内嵌模型，不修改原对象。"""
        if type(model).model_config.get('table'):
            raise TypeError('请先将 ORM 转换为 API 模型，再生成资源 URL')
        updates = {
            name: self._generate_value(getattr(model, name))
            for name in type(model).model_fields
        }
        for path_field, _, url_field in _asset_fields(model):
            if url_field not in type(model).model_fields:
                raise ValueError(
                    f'{type(model).__name__} 缺少资源 URL 字段：{url_field}'
                )
            updates[url_field] = self.url(getattr(model, path_field))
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
