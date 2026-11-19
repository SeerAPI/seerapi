"""API 映射与转换契约。"""

from seerapi_models.autocard.role import AutocardRole, AutocardRoleORM

from ...plans import ConversionPlan, Relation
from ...registry import register
from ...state import convert_model


def convert_autocard_role(source: AutocardRoleORM) -> 'AutocardRole':

    return AutocardRole(
        pic_id=source.pic_id,
        skill_id=source.skill_id,
        card_path=source.card_path,
        head_path=source.head_path,
        skill_icon_path=source.skill_icon_path,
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


register(
    AutocardRoleORM,
    plan=ConversionPlan(relations=(Relation('element_type'),)),
    build=convert_autocard_role,
)
