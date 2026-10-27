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

from ...plans import REFERENCE, ConversionPlan, Relation
from ...registry import register
from ...state import loaded_id, required


@register(
    PetSkinSeriesSubTypeORM,
    ConversionPlan(fields=('series_id',), relations=(Relation('skins', REFERENCE),)),
)
def convert_pet_skin_series_sub_type(
    source: PetSkinSeriesSubTypeORM,
) -> 'PetSkinSeriesSubType':
    return PetSkinSeriesSubType(
        id=source.id,
        name=source.name,
        series=ResourceRef.from_model(
            PetSkinSeries, id=required(source.series_id, source, 'series_id')
        ),
        skins=[
            ResourceRef.from_model(PetSkin, id=loaded_id(item, source, 'skins', 'id'))
            for item in source.skins
        ],
    )


@register(
    PetSkinSeriesORM,
    ConversionPlan(
        relations=(
            Relation('skins', REFERENCE),
            Relation('sub_types', REFERENCE),
        ),
    ),
)
def convert_pet_skin_series(source: PetSkinSeriesORM) -> 'PetSkinSeries':
    return PetSkinSeries(
        id=source.id,
        name=source.name,
        skins=[
            ResourceRef.from_model(PetSkin, id=loaded_id(item, source, 'skins', 'id'))
            for item in source.skins
        ],
        sub_types=[
            ResourceRef.from_model(
                PetSkinSeriesSubType, id=loaded_id(item, source, 'sub_types', 'id')
            )
            for item in source.sub_types
        ],
    )


@register(
    PetSkinORM,
    ConversionPlan(
        fields=('pet_id', 'category_id', 'series_id', 'sub_type_id'),
    ),
)
def convert_pet_skin(source: PetSkinORM) -> 'PetSkin':

    return PetSkin(
        id=source.id,
        name=source.name,
        resource_id=source.resource_id,
        enemy_resource_id=source.enemy_resource_id,
        card_price=source.card_price,
        diamond_price=source.diamond_price,
        skinhouse_price=source.skinhouse_price,
        discounted_skinhouse_price=source.discounted_skinhouse_price,
        ticket_num=source.ticket_num,
        pet=ResourceRef.from_model(Pet, id=required(source.pet_id, source, 'pet_id')),
        category=ResourceRef.from_model(
            PetSkinCategory, id=required(source.category_id, source, 'category_id')
        ),
        series=ResourceRef.from_model(
            PetSkinSeries, id=required(source.series_id, source, 'series_id')
        )
        if source.series_id is not None
        else None,
        sub_type=ResourceRef.from_model(
            PetSkinSeriesSubType, id=required(source.sub_type_id, source, 'sub_type_id')
        )
        if source.sub_type_id is not None
        else None,
    )


@register(
    PetSkinCategoryORM,
    ConversionPlan(relations=(Relation('skins', REFERENCE),)),
)
def convert_pet_skin_category(source: PetSkinCategoryORM) -> 'PetSkinCategory':
    return PetSkinCategory(
        id=source.id,
        skins=[
            ResourceRef.from_model(PetSkin, id=loaded_id(item, source, 'skins', 'id'))
            for item in source.skins
        ],
    )
