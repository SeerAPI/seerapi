"""测试转换注册与计划字段补齐。"""

import asyncio
from datetime import datetime

from pydantic import BaseModel
import pytest

from seerapi_models.activity import Activity, ActivityORM
from seerapi_models.core.conversion import APIConversionError, registry, to_api
from seerapi_models.core.conversion.plans import ConversionPlan
from seerapi_models.core.conversion.registry import Conversion
from seerapi_models.decoration import AvatarHead, AvatarHeadORM


class _Source(BaseModel):
    id: int
    name: str
    note: str | None = None


class _Target(BaseModel):
    id: int
    name: str
    note: str | None = None


def test_complete_plan_fields_copies_missing_shared_fields():
    """计划内、目标有、构造时未写入的同名字段从 ORM 补齐。"""
    source = _Source(id=1, name='样例', note='来自 ORM')
    partial = _Target(id=1, name='样例')
    result = registry._complete_plan_fields(
        source, ConversionPlan(fields=('id', 'name', 'note')), partial
    )
    assert result.note == '来自 ORM'
    assert result.model_fields_set == {'id', 'name', 'note'}


def test_complete_plan_fields_keeps_explicit_values():
    """显式写入的值优先，不重新构造对象。"""
    source = _Source(id=1, name='来源', note='来自 ORM')
    partial = _Target(id=1, name='接口', note='显式')
    result = registry._complete_plan_fields(
        source, ConversionPlan(fields=('id', 'name', 'note')), partial
    )
    assert result is partial
    assert result.name == '接口'
    assert result.note == '显式'


def test_complete_plan_fields_ignores_fields_outside_plan():
    """计划外的同名字段不补齐，保留目标默认值。"""
    source = _Source(id=1, name='来源', note='来自 ORM')
    partial = _Target(id=1, name='来源')
    result = registry._complete_plan_fields(
        source, ConversionPlan(fields=('id', 'name')), partial
    )
    assert result is partial
    assert result.note is None


def test_passthrough_conversion_roundtrip():
    """build 为空时逐字段复制同名字段。"""
    source = ActivityORM(
        id=1,
        name='活动',
        start_time=datetime(2026, 1, 1),
        end_time=datetime(2026, 2, 1),
        is_show=True,
        sort_order=2,
        type_id=3,
    )
    result = asyncio.run(to_api(source))
    assert isinstance(result, Activity)
    for name in Activity.model_fields:
        assert getattr(result, name) == getattr(source, name)


def test_get_conversions_contains_passthrough_registration():
    """生成器能读到直通转换的目标类型。"""
    info = next(
        item for item in registry.get_conversions() if item.source_type is ActivityORM
    )
    assert info.result_type is Activity


def test_register_derives_target_from_build_annotation(monkeypatch):
    """特殊映射的目标类型由 build 的返回注解派生，不重复声明。"""

    class Source(BaseModel):
        id: int

    class Target(BaseModel):
        id: int

    def build(source) -> Target:
        return Target(id=source.id)

    monkeypatch.setattr(registry, '_conversions', dict(registry._conversions))
    registry.register(Source, build=build)
    conversion = registry._conversions[Source]
    assert conversion.result_type is Target
    assert conversion.build.__annotations__['return'] is Target


def test_register_rejects_target_and_build_together(monkeypatch):
    """目标类型只能声明一次：传了 build 就不再传 result_type。"""

    class Source(BaseModel):
        id: int

    class Target(BaseModel):
        id: int

    def build(source) -> Target:
        return Target(id=source.id)

    monkeypatch.setattr(registry, '_conversions', dict(registry._conversions))
    with pytest.raises(TypeError, match='result_type'):
        registry.register(Source, Target, build=build)


def test_to_api_completes_missing_shared_field(monkeypatch):
    """构造时漏写可选共享字段，to_api 会从 ORM 补齐并继续生成资源 URL。"""
    registry.get_conversions()
    conversion = registry._conversions[AvatarHeadORM]

    def partial_build(source):
        return AvatarHead(
            id=source.id,
            name=source.name,
            desc=source.desc,
            icon_id=source.icon_id,
        )

    monkeypatch.setitem(
        registry._conversions,
        AvatarHeadORM,
        Conversion(
            AvatarHeadORM,
            conversion.plan,
            registry._wrap(AvatarHead, conversion.plan, partial_build),
        ),
    )
    source = AvatarHeadORM(
        id=1, name='头像', desc='样例', icon_id=2, icon_path='avatar/a.png'
    )
    result = asyncio.run(
        to_api(source, asset_base_urls={'unity': 'https://cdn.example.com'})
    )
    assert result.icon_path == 'avatar/a.png'
    assert result.icon_url == 'https://cdn.example.com/avatar/a.png'


def test_to_api_reports_missing_required_field(monkeypatch):
    """漏写必需字段时构造期就报错，错误路径指向该字段。"""
    registry.get_conversions()
    conversion = registry._conversions[AvatarHeadORM]

    def incomplete_build(source):
        return AvatarHead(id=source.id, name=source.name, icon_id=source.icon_id)

    monkeypatch.setitem(
        registry._conversions,
        AvatarHeadORM,
        Conversion(
            AvatarHeadORM,
            conversion.plan,
            registry._wrap(AvatarHead, conversion.plan, incomplete_build),
        ),
    )
    source = AvatarHeadORM(id=1, name='头像', desc='样例', icon_id=2)
    with pytest.raises(APIConversionError) as excinfo:
        asyncio.run(to_api(source))
    assert excinfo.value.path == 'desc'


def test_register_rejects_missing_required_fields(monkeypatch):
    """目标有源模型没有的必需字段时，直通注册立即失败。"""

    class Source(BaseModel):
        id: int

    class Target(BaseModel):
        id: int
        name: str

    monkeypatch.setattr(registry, '_conversions', dict(registry._conversions))
    with pytest.raises(TypeError, match='name'):
        registry.register(Source, Target)
    assert Source not in registry._conversions


def test_register_rejects_duplicate(monkeypatch):
    """同一个源类型不能重复登记。"""

    class Source(BaseModel):
        id: int

    class Target(BaseModel):
        id: int

    monkeypatch.setattr(registry, '_conversions', dict(registry._conversions))
    registry.register(Source, Target)
    with pytest.raises(ValueError, match='重复注册'):
        registry.register(Source, Target)


def test_register_excludes_fields(monkeypatch):
    """exclude_fields 的字段既不复制也不进入校验计划。"""

    class Source(BaseModel):
        id: int
        note: str | None = None

    class Target(BaseModel):
        id: int
        note: str | None = None

    monkeypatch.setattr(registry, '_conversions', dict(registry._conversions))
    registry.register(Source, Target, exclude_fields=('note',))
    assert registry._conversions[Source].plan.fields == ('id',)


def test_register_rejects_plan_for_passthrough(monkeypatch):
    """build 为空时不能再传 plan，避免直通与特殊映射混淆。"""

    class Source(BaseModel):
        id: int

    class Target(BaseModel):
        id: int

    monkeypatch.setattr(registry, '_conversions', dict(registry._conversions))
    with pytest.raises(TypeError, match='plan'):
        registry.register(Source, Target, plan=ConversionPlan(fields=('id',)))


def test_register_rejects_orm_target(monkeypatch):
    """转换目标必须是 API 模型，不能是 ORM 表模型。"""

    class Source(BaseModel):
        id: int

    monkeypatch.setattr(registry, '_conversions', dict(registry._conversions))
    with pytest.raises(TypeError, match='ORM'):
        registry.register(Source, ActivityORM)
