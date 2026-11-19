"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.items._common import Item
from seerapi_models.items.enegry_bead import EnergyBead, EnergyBeadORM

from ...plans import ConversionPlan, Relation
from ...registry import register
from ...state import (
    convert_model,
    convert_optional,
    required,
)


def convert_energy_bead(source: EnergyBeadORM) -> 'EnergyBead':
    return EnergyBead(
        icon_path=source.icon_path,
        swf_icon_path=source.swf_icon_path,
        id=source.id,
        name=source.name,
        desc=source.desc,
        idx=source.idx,
        use_count=source.use_count,
        item=ResourceRef.from_model(Item, id=required(source.id, source, 'id')),
        effect=convert_model(source.effect_in_use, source, 'effect'),
        ability_buff=convert_optional(source.ability_buff, source, 'ability_buff'),
    )


register(
    EnergyBeadORM,
    plan=ConversionPlan(
        relations=(Relation('ability_buff'), Relation('effect_in_use', required=True))
    ),
    build=convert_energy_bead,
)
