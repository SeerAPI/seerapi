"""API 映射与转换契约。"""

from copy import deepcopy

from seerapi_models.effect.buff import Buff, BuffORM

from ..registry import register


@register(BuffORM)
def convert_buff(source: BuffORM) -> 'Buff':
    return Buff(
        id=source.id,
        desc=source.desc,
        tag=source.tag,
        desc_tag=source.desc_tag,
        buff_type=source.buff_type,
        icon=deepcopy(source.icon),
    )
