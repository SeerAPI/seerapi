"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.items._common import Item
from seerapi_models.items.skill_activation_item import (
    SkillActivationItem,
    SkillActivationItemORM,
    SkillActivationTarget,
)
from seerapi_models.pet.pet import Pet
from seerapi_models.skill import Skill

from ...plans import ConversionPlan, Relation
from ...registry import register
from ...state import loaded_id, required


def convert_skill_activation_item(
    source: SkillActivationItemORM,
) -> SkillActivationItem:
    # 精灵与技能必须成对输出；拆成两个独立引用列表会丢失共享道具的使用关系。
    targets = [
        SkillActivationTarget(
            pet=ResourceRef.from_model(
                Pet, id=loaded_id(link, source, f'skill_links[{index}]', 'pet_id')
            ),
            skill=ResourceRef.from_model(
                Skill, id=loaded_id(link, source, f'skill_links[{index}]', 'skill_id')
            ),
        )
        for index, link in enumerate(source.skill_links)
    ]
    return SkillActivationItem(
        icon_path=source.icon_path,
        id=source.id,
        name=source.name,
        item_number=source.item_number,
        item=ResourceRef.from_model(Item, id=required(source.id, source, 'id')),
        targets=targets,
    )


register(
    SkillActivationItemORM,
    plan=ConversionPlan(
        relations=(
            Relation('skill_links', ConversionPlan(fields=('pet_id', 'skill_id'))),
        )
    ),
    build=convert_skill_activation_item,
)
