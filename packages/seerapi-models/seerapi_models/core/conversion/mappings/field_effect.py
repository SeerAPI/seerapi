"""API 映射与转换契约。"""

from seerapi_models.effect.field_effect import FieldEffect, FieldEffectORM

from ..registry import register

register(FieldEffectORM, FieldEffect)
