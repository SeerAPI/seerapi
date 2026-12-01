"""根据转换注册的类型注解生成精确重载。

在仓库根目录运行：
    uv run python packages/seerapi-models/scripts/generate_conversion_types.py
"""

from pathlib import Path
import types
from typing import get_args, get_origin

from seerapi_models.core.conversion import get_conversions


def render_stub() -> str:
    modules: dict[str, str] = {}

    def type_name(value: object) -> str:
        if value is type(None):
            return 'None'
        if get_origin(value) is types.UnionType:
            return ' | '.join(type_name(part) for part in get_args(value))
        if not isinstance(value, type):
            raise TypeError(f'不支持的转换返回注解：{value!r}')
        module = value.__module__
        alias = '_' + module.removeprefix('seerapi_models.').replace('.', '_')
        modules[module] = alias
        return f'{alias}.{value.__name__}'

    overloads = []
    for conversion in sorted(
        get_conversions(), key=lambda item: item.source_type.__name__
    ):
        source = type_name(conversion.source_type)
        result = type_name(conversion.result_type)
        for batch in (False, True):
            input_type = f'Sequence[{source}]' if batch else source
            output_type = f'list[{result}]' if batch else result
            overloads.append(
                '@overload\n'
                'async def to_api(\n'
                f'    source: {input_type},\n'
                '    *,\n'
                '    session: AsyncSession | None = None,\n'
                '    asset_base_urls: Mapping[AssetPlatform, str] | None = None,\n'
                '    include_asset_urls: bool = True,\n'
                f') -> {output_type}: ...\n'
            )
    imports = [
        'from collections.abc import Mapping, Sequence',
        'from typing import overload',
        '',
        'from sqlalchemy.ext.asyncio import AsyncSession',
        '',
    ]
    model_imports = ['from seerapi_models.core.assets import AssetPlatform']
    for module, alias in modules.items():
        parent, name = module.rsplit('.', 1)
        model_imports.append(f'from {parent} import {name} as {alias}')
    imports.extend(sorted(model_imports))
    imports.extend(
        [
            '',
            'from .registry import ConversionInfo as ConversionInfo',
            'from .registry import get_conversions as get_conversions',
            'from .state import APIConversionError as APIConversionError',
        ]
    )
    return (
        '# 由 scripts/generate_conversion_types.py 生成，请勿手动修改。\n\n'
        + '\n'.join(imports)
        + '\n\n'
        + '\n'.join(overloads)
    )


if __name__ == '__main__':
    destination = (
        Path(__file__).parents[1]
        / 'seerapi_models'
        / 'core'
        / 'conversion'
        / '__init__.pyi'
    )
    destination.write_text(render_stub(), encoding='utf-8')
