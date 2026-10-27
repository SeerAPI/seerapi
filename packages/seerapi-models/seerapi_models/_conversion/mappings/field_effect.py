"""API 映射与转换契约。"""

from seerapi_models.effect.field_effect import FieldEffect, FieldEffectORM

from ..registry import register


@register(FieldEffectORM)
def convert_field_effect(source: FieldEffectORM) -> 'FieldEffect':
    return FieldEffect(
        id=source.id,
        name=source.name,
        desc=source.desc,
        type=source.type,
    )
