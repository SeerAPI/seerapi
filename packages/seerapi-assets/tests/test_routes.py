"""验证资源路径路由声明的完整性、映射规则与相对路径契约。"""

from itertools import product
import re
from string import Formatter

import pytest

from seerapi_assets import (
    AssetParameter,
    AssetRoute,
    resolve_public_path,
    routes,
    validate_relative_path,
)


def _extract_placeholders(template: str) -> tuple[str, ...]:
    names = []
    for _, name, format_spec, conversion in Formatter().parse(template):
        if name is not None:
            assert name.isidentifier(), f'无效的占位符名称：{name!r}'
            assert not format_spec, f'模板不允许格式说明符：{template!r}'
            assert not conversion, f'模板不允许转换标记：{template!r}'
            names.append(name)
    return tuple(dict.fromkeys(names))


def _assert_valid_relative_path(path: str) -> None:
    assert isinstance(path, str)
    assert path
    assert not any(ch in path for ch in '\\:?#'), f'路径包含非法字符：{path!r}'
    assert not any(ord(ch) < 32 or ord(ch) == 127 for ch in path), (
        f'路径包含控制字符：{path!r}'
    )
    assert not any(part in ('', '.', '..') for part in path.split('/')), (
        f'路径包含非法分段：{path!r}'
    )


def test_asset_routes_non_empty_and_names_unique():
    assert routes.ASSET_ROUTES
    names = [route.name for route in routes.ASSET_ROUTES]
    assert len(names) == len(set(names))


@pytest.mark.parametrize('route', routes.ASSET_ROUTES, ids=lambda r: r.name)
def test_route_placeholders_match_parameters(route: AssetRoute):
    declared = tuple(param.name for param in route.parameters)
    assert len(declared) == len(set(declared))

    path_fields = _extract_placeholders(route.path)
    source_fields = _extract_placeholders(route.source)
    assert set(path_fields) == set(declared)
    assert set(source_fields) == set(declared)
    assert set(route.value_maps) <= set(declared)


@pytest.mark.parametrize('route', routes.ASSET_ROUTES, ids=lambda r: r.name)
def test_route_examples_and_value_maps_produce_valid_paths(route: AssetRoute):
    examples = {param.name: param.example for param in route.parameters}
    for param in route.parameters:
        if param.values:
            assert param.example in param.values
        else:
            assert re.fullmatch(param.pattern, param.example), (
                f'{route.name}.{param.name} 示例 {param.example!r} 不匹配 {param.pattern!r}'
            )
        if param.name in route.value_maps:
            mapping = route.value_maps[param.name]
            assert set(param.values) <= set(mapping), (
                f'{route.name}.{param.name} 的 value_maps 未覆盖全部枚举取值'
            )

    # 默认模板保留全部占位符
    assert route.template() == route.path

    # 用示例值渲染公开路径与源文件路径，均需通过相对路径校验
    rendered_public = route.template(**examples)
    rendered_source = route.source_path(**examples)
    _assert_valid_relative_path(rendered_public)
    _assert_valid_relative_path(rendered_source)

    # 覆盖全部枚举取值组合的源路径解析
    enumerated_params = [param for param in route.parameters if param.values]
    if enumerated_params:
        value_lists = [param.values for param in enumerated_params]
        for combo in product(*value_lists):
            params = dict(examples)
            for param, value in zip(enumerated_params, combo, strict=True):
                params[param.name] = value
            _assert_valid_relative_path(route.template(**params))
            _assert_valid_relative_path(route.source_path(**params))


def test_template_binding_and_unknown_parameter_error():
    assert routes.PET_HEAD.template() == 'pet/{id}/head.png'
    assert routes.PET_HEAD.template(id='{resource_id}') == 'pet/{resource_id}/head.png'
    assert (
        routes.ITEM_ICON.template(category_id=11, id='{item_id}')
        == 'item/11/{item_id}.png'
    )
    assert routes.ITEM_ICON.template(category_id='5') == 'item/5/{id}.png'

    with pytest.raises(ValueError, match='未知的路径参数'):
        routes.PET_HEAD.template(unknown='1')


def test_source_path_value_mapping():
    assert (
        routes.ITEM_ICON.source_path(category_id='11', id='1100105')
        == 'newseer/assets/art/ui/assets/item/skillstone/icon/1100105.png'
    )
    assert (
        routes.PET_GENDER.source_path(id='0')
        == 'newseer/assets/art/ui/common/sex_sexless.png'
    )
    assert (
        routes.BUFF_ICON.source_path(buff_type='bossbuff', id='18')
        == 'newseer/assets/art/ui/assets/battleeffect/bosseffect/18.png'
    )
    with pytest.raises(KeyError):
        routes.ITEM_ICON.source_path(category_id='999', id='1')


def test_specific_effect_routes_precede_generic_buff_route():
    route_list = list(routes.ASSET_ROUTES)
    buff_index = route_list.index(routes.BUFF_ICON)
    assert route_list.index(routes.ABNORMAL_ICON) < buff_index
    assert route_list.index(routes.SIGN_ICON) < buff_index


def test_custom_route_without_value_maps():
    route = AssetRoute(
        name='custom_icon',
        path='custom/{id}.png',
        source='assets/custom/{id}.png',
        summary='自定义图标',
        parameters=(AssetParameter('id', '资源编号'),),
    )
    assert route.template(id='{icon_id}') == 'custom/{icon_id}.png'
    assert route.source_path(id='42') == 'assets/custom/42.png'


@pytest.mark.parametrize('route', routes.ASSET_ROUTES, ids=lambda r: r.name)
def test_resolve_public_path_round_trips_every_route(route: AssetRoute):
    examples = {param.name: param.example for param in route.parameters}
    enumerated_params = [param for param in route.parameters if param.values]
    combos = (
        list(product(*(param.values for param in enumerated_params)))
        if enumerated_params
        else [()]
    )
    for combo in combos:
        params = dict(examples)
        for param, value in zip(enumerated_params, combo, strict=True):
            params[param.name] = value
        public_path = route.template(**params)
        resolved = resolve_public_path(public_path)
        assert resolved.route == route
        assert resolved.public_path == public_path
        assert resolved.parameters == params
        assert resolved.source_path == route.source_path(**params)


def test_resolve_public_path_respects_effect_route_precedence():
    assert resolve_public_path('effect/abnormal/12.png').route == routes.ABNORMAL_ICON
    assert resolve_public_path('effect/sign/107_9.png').route == routes.SIGN_ICON
    assert resolve_public_path('effect/buff/7.png').route == routes.BUFF_ICON
    assert resolve_public_path('effect/bossbuff/18.png').route == routes.BUFF_ICON


@pytest.mark.parametrize(
    'bad_path',
    [
        '',
        '/pet/1/head.png',
        'pet/1/head.png/',
        'pet//head.png',
        'pet/../head.png',
        'pet/1/head.png\n',
        'pet/-1/head.png',
        'pet/abc/head.png',
        'pet/１/head.png',
        'pet/gender/3.png',
        'item/7/123.png',
        'effect/unknown/123.png',
        'effect/sign/1_2_3.png',
        'mintmark/1.png.png',
        'pet/1/head.jpg',
        'newseer/assets/art/ui/assets/pet/head/1.png',
    ],
)
def test_resolve_public_path_rejects_invalid_paths(bad_path: str):
    with pytest.raises(ValueError, match=r'相对路径|未匹配任何已注册资源路由'):
        resolve_public_path(bad_path)


def test_validate_relative_path_rejects_traversal_and_special_chars():
    assert validate_relative_path('files/pet/head/1.png') == 'files/pet/head/1.png'
    for invalid in (
        '',
        '/abs/path.png',
        '../escape.png',
        'a/./b.png',
        'a\\b.png',
        'a:b.png',
        'a?b.png',
        'a#b.png',
        'a\x00b.png',
    ):
        with pytest.raises(ValueError, match='相对路径'):
            validate_relative_path(invalid)
