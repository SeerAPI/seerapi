"""API 映射与转换契约。"""

from copy import deepcopy

from seerapi_models.effect.buff import Buff, BuffORM

from ..registry import register


def convert_buff(source: BuffORM) -> 'Buff':
    return Buff(
        icon_paths=list(source.icon_paths),
        id=source.id,
        desc=source.desc,
        tag=source.tag,
        desc_tag=source.desc_tag,
        buff_type=source.buff_type,
        icons=deepcopy(source.icons),
    )


register(BuffORM, build=convert_buff)
