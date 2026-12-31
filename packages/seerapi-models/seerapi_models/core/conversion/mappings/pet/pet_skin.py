"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.pet.pet import Pet
from seerapi_models.pet.pet_skin import (
    PetSkin,
    PetSkinCategory,
    PetSkinCategoryORM,
    PetSkinORM,
    PetSkinSeries,
    PetSkinSeriesORM,
    PetSkinSeriesSubType,
    PetSkinSeriesSubTypeORM,
)

from ...plans import ConversionPlan, Relation
from ...registry import register
from ...state import convert_model, required

register(PetSkinSeriesSubTypeORM, PetSkinSeriesSubType)
register(PetSkinSeriesORM, PetSkinSeries)


def convert_pet_skin(source: PetSkinORM) -> 'PetSkin':

    return PetSkin(
        head_path=source.head_path,
        body_path=source.body_path,
        swf_head_path=source.swf_head_path,
        swf_body_path=source.swf_body_path,
        swf_follow_path=source.swf_follow_path,
        id=source.id,
        name=source.name,
        resource_id=source.resource_id,
        enemy_resource_id=source.enemy_resource_id,
        card_price=source.card_price,
        original_card_price=source.original_card_price,
        card_shop_status=source.card_shop_status,
        diamond_price=source.diamond_price,
        skinhouse_price=source.skinhouse_price,
        discounted_skinhouse_price=source.discounted_skinhouse_price,
        ticket_num=source.ticket_num,
        pet=ResourceRef.from_model(Pet, id=required(source.pet_id, source, 'pet_id')),
        category_id=source.category_id,
        series=convert_model(source.series, source, 'series')
        if source.series_id is not None
        else None,
        sub_type=convert_model(source.sub_type, source, 'sub_type')
        if source.sub_type_id is not None
        else None,
    )


register(
    PetSkinORM,
    plan=ConversionPlan(
        fields=('pet_id', 'category_id', 'series_id', 'sub_type_id'),
        relations=(Relation('series'), Relation('sub_type')),
    ),
    build=convert_pet_skin,
)


register(PetSkinCategoryORM, PetSkinCategory)
