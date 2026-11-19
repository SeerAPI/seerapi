"""API 映射与转换契约。"""

from seerapi_models.autocard.field_buff import (
    AutocardField,
    AutocardFieldBuffORM,
    AutocardFieldORM,
    Buff,
)

from ...plans import ConversionPlan, Relation
from ...registry import register
from ...state import convert_model


def convert_autocard_field(source: AutocardFieldORM) -> AutocardField:
    stages: dict[int, list[Buff]] = {}
    for index, buff in enumerate(source.buffs):
        stages.setdefault(buff.stage, []).append(
            convert_model(buff, source, f'buffs[{index}]')
        )
    return AutocardField(id=source.id, name=source.name, buffs_by_stage=stages)


register(
    AutocardFieldORM,
    plan=ConversionPlan(
        relations=(
            Relation(
                'buffs',
                ConversionPlan(fields=('stage', 'name', 'description', 'open_turn')),
            ),
        )
    ),
    build=convert_autocard_field,
)


register(AutocardFieldBuffORM, Buff)
