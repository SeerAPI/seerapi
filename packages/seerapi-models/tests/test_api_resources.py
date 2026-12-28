"""验证 API 资源声明、ResourceSpec 元数据与文档约束。"""

import pytest

import seerapi_models  # noqa: F401
from seerapi_models.core.api import (
    BaseAPIResource,
    ResourceGroup,
    ResourceSpec,
    get_api_resource,
    get_api_resources,
)


def test_all_published_api_resources_have_complete_metadata():
    specs = get_api_resources()
    assert specs

    for spec in specs:
        name = spec.model.resource_name()
        assert isinstance(spec.summary, str), f'{name} 缺少 summary'
        assert spec.summary.strip(), f'{name} 的 summary 不能为空'
        assert isinstance(spec.description, str), f'{name} 缺少类 docstring 描述'
        assert spec.description.strip(), f'{name} 的类 docstring 描述不能为空'
        assert '<br' not in spec.description.lower(), (
            f'{name} 的描述不应包含 HTML <br> 标签，请改用纯 Markdown 换行'
        )
        assert isinstance(spec.group, ResourceGroup), f'{name} 缺少合法的 ResourceGroup'
        assert spec.model.model_json_schema().get('description') == spec.description


def test_resource_spec_reads_own_docstring_and_validates_group():
    with pytest.raises(TypeError, match='group'):

        class _InvalidGroup(
            BaseAPIResource,
            summary='测试',
            group='invalid',  # type: ignore[arg-type]
        ):
            @classmethod
            def resource_name(cls) -> str:
                return '_invalid_group_test'

    class _BaseWithDoc(BaseAPIResource, summary='基类', group=ResourceGroup.SYSTEM):
        """基类文档，不应被未写 docstring 的子类继承为自身描述。"""

        @classmethod
        def resource_name(cls) -> str:
            return '_base_with_doc_test'

    class _SubWithoutDoc(_BaseWithDoc, summary='子类', group=ResourceGroup.SYSTEM):
        @classmethod
        def resource_name(cls) -> str:
            return '_sub_without_doc_test'

    try:
        base_spec = get_api_resource(_BaseWithDoc)
        sub_spec = get_api_resource(_SubWithoutDoc)
        assert base_spec.description == (
            '基类文档，不应被未写 docstring 的子类继承为自身描述。'
        )
        assert base_spec.group is ResourceGroup.SYSTEM
        assert sub_spec.description is None
        assert ResourceSpec(_SubWithoutDoc) == ResourceSpec(
            model=_SubWithoutDoc,
            summary=None,
            description=None,
            group=None,
        )
    finally:
        from seerapi_models.core import api as api_module

        api_module._resources.pop(_BaseWithDoc, None)
        api_module._resources.pop(_SubWithoutDoc, None)
