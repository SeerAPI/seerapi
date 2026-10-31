"""API 映射与转换契约。"""

from seerapi_models.autocard.role import AutocardRole, AutocardRoleORM

from ...plans import ConversionPlan, Relation
from ...registry import register
from ...state import convert_model


@register(
    AutocardRoleORM,
    ConversionPlan(
        relations=(Relation('element_type'),),
    ),
)
def convert_autocard_role(source: AutocardRoleORM) -> 'AutocardRole':

    return AutocardRole(
        id=source.id,
        name=source.name,
        description=source.description,
        health=source.health,
        skill_desc=source.skill_desc,
        is_passive_skill=source.is_passive_skill,
        skill_cost=source.skill_cost,
        skill_game_limit=source.skill_game_limit,
        skill_round_limit=source.skill_round_limit,
        element_type=convert_model(source.element_type, source, 'element_type'),
    )
