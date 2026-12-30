"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.items import Item
from seerapi_models.pet.pet import Pet
from seerapi_models.pet.pet_partner import (
    PetPartner,
    PetPartnerCategory,
    PetPartnerCategoryORM,
    PetPartnerMember,
    PetPartnerMemberORM,
    PetPartnerORM,
)
from seerapi_models.pet.soulmark import Soulmark
from seerapi_models.skill import Skill

from ...plans import REFERENCE, ConversionPlan, Relation
from ...registry import register
from ...state import convert_many, convert_model, loaded_id, ordered, required

register(PetPartnerCategoryORM, PetPartnerCategory)


def convert_pet_partner_member(source: PetPartnerMemberORM) -> 'PetPartnerMember':
    return PetPartnerMember(
        pet=ResourceRef.from_model(Pet, id=required(source.pet_id, source, 'pet_id')),
        before_soulmark=ResourceRef.from_model(
            Soulmark,
            id=required(source.before_soulmark_id, source, 'before_soulmark_id'),
        ),
        after_soulmark=ResourceRef.from_model(
            Soulmark,
            id=required(source.after_soulmark_id, source, 'after_soulmark_id'),
        ),
        skills=[
            ResourceRef.from_model(Skill, id=loaded_id(item, source, 'skills', 'id'))
            for item in source.skills
        ],
    )


register(
    PetPartnerMemberORM,
    plan=ConversionPlan(
        fields=('position', 'pet_id', 'before_soulmark_id', 'after_soulmark_id'),
        relations=(Relation('skills', REFERENCE),),
    ),
    build=convert_pet_partner_member,
)


def convert_pet_partner(source: PetPartnerORM) -> 'PetPartner':
    return PetPartner(
        id=source.id,
        name=source.name,
        cost_count=source.cost_count,
        diamond_cost=source.diamond_cost,
        bitbuf=source.bitbuf,
        choice=source.choice,
        category=convert_model(source.category, source, 'category'),
        cost_item=ResourceRef.from_model(
            Item, id=required(source.cost_item_id, source, 'cost_item_id')
        ),
        members=convert_many(
            ordered(source.members, 'position', source, 'members'),
            source,
            'members',
        ),
    )


register(
    PetPartnerORM,
    plan=ConversionPlan(
        fields=('cost_item_id',),
        relations=(
            Relation('category'),
            Relation('members'),
        ),
    ),
    build=convert_pet_partner,
)
