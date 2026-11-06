"""公开路径、参数及源文件位置的声明。"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AssetParameter:
    name: str
    description: str
    pattern: str = r'^[0-9]+$'
    values: tuple[str, ...] = ()
    example: str = '123'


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
