"""API 映射与转换契约。"""

from seerapi_models.autocard.element_type import AutocardElementType
from seerapi_models.autocard.role import AutocardRole, AutocardRoleORM
from seerapi_models.common import ResourceRef

from ...plans import ConversionPlan
from ...registry import register
from ...state import required


@register(
    AutocardRoleORM,
    ConversionPlan(
        fields=('element_type_id',),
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
        element_type=ResourceRef.from_model(
            AutocardElementType,
            id=required(source.element_type_id, source, 'element_type_id'),
        ),
    )
