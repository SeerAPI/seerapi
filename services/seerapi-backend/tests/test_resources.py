import pytest

from seerapi_backend import resources as resource_module
from seerapi_backend.resources import resolve_resources
from seerapi_models import (
    ErrorCode,
    ErrorCodeORM,
    Pet,
    PetORM,
    Skill,
    SkillORM,
    Title,
    TitlePartORM,
)
from seerapi_models.core.api import ResourceSpec, get_api_resources
from seerapi_models.core.conversion import ConversionInfo


def test_real_bindings_are_inferred_without_manual_orm_map():
    bindings = resolve_resources()
    assert {item.resource.model for item in bindings} == {
        spec.model for spec in get_api_resources()
    }
    sources = {item.resource.model: item.conversion.source_type for item in bindings}
    assert sources[Pet] is PetORM
    assert sources[Skill] is SkillORM


def test_title_binding_uses_title_primary_key():
    (binding,) = resolve_resources([ResourceSpec(Title)])
    assert binding.conversion.source_type is TitlePartORM
    assert binding.conversion.result_type is Title


def test_missing_and_ambiguous_conversions(monkeypatch):
    monkeypatch.setattr(resource_module, 'get_conversions', lambda: ())
    with pytest.raises(ValueError, match='没有匹配'):
        resolve_resources([ResourceSpec(ErrorCode)])

    monkeypatch.setattr(
        resource_module,
        'get_conversions',
        lambda: (
            ConversionInfo(ErrorCodeORM, ErrorCode),
            ConversionInfo(PetORM, ErrorCode),
        ),
    )
    with pytest.raises(ValueError, match='不唯一'):
        resolve_resources([ResourceSpec(ErrorCode)])


def test_duplicate_paths_fail_before_routes_are_installed():
    with pytest.raises(ValueError, match='路径重复'):
        resolve_resources([ResourceSpec(Pet), ResourceSpec(Pet)])


def test_unmapped_source_is_rejected(monkeypatch):
    monkeypatch.setattr(
        resource_module,
        'get_conversions',
        lambda: (ConversionInfo(ErrorCode, ErrorCode),),
    )
    with pytest.raises(ValueError, match='ORM'):
        resolve_resources([ResourceSpec(ErrorCode)])
