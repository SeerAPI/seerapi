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


@register(
    AutocardFieldORM,
    ConversionPlan(
        relations=(
            Relation(
                'buffs',
                ConversionPlan(fields=('stage', 'name', 'description', 'open_turn')),
            ),
        ),
    ),
)
def convert_autocard_field(source: AutocardFieldORM) -> AutocardField:
    stages: dict[int, list[Buff]] = {}
    for index, buff in enumerate(source.buffs):
        stages.setdefault(buff.stage, []).append(
            convert_model(buff, source, f'buffs[{index}]')
        )
    return AutocardField(id=source.id, name=source.name, buffs_by_stage=stages)


@register(AutocardFieldBuffORM)
def convert_autocard_field_buff(source: AutocardFieldBuffORM) -> 'Buff':
    return Buff(
        name=source.name,
        description=source.description,
        open_turn=source.open_turn,
    )
