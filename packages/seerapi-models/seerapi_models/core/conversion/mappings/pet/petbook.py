"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.pet.pet import Pet
from seerapi_models.pet.petbook import (
    PetArchiveStoryBook,
    PetArchiveStoryBookORM,
    PetArchiveStoryEntry,
    PetArchiveStoryEntryORM,
    PetEncyclopediaEntry,
    PetEncyclopediaEntryORM,
)

from ...plans import REFERENCE, ConversionPlan, Relation
from ...registry import register
from ...state import loaded_id, required


def convert_pet_encyclopedia_entry(
    source: PetEncyclopediaEntryORM,
) -> 'PetEncyclopediaEntry':

    return PetEncyclopediaEntry(
        id=source.id,
        name=source.name,
        has_sound=source.has_sound,
        height=source.height,
        weight=source.weight,
        foundin=source.foundin,
        food=source.food,
        introduction=source.introduction,
        pet=ResourceRef.from_model(Pet, id=required(source.id, source, 'id')),
    )


register(PetEncyclopediaEntryORM, build=convert_pet_encyclopedia_entry)


def convert_pet_archive_story_entry(
    source: PetArchiveStoryEntryORM,
) -> 'PetArchiveStoryEntry':

    return PetArchiveStoryEntry(
        id=source.id,
        content=source.content,
        pet=ResourceRef.from_model(Pet, id=required(source.pet_id, source, 'pet_id')),
        book=ResourceRef.from_model(
            PetArchiveStoryBook, id=required(source.book_id, source, 'book_id')
        ),
    )


register(
    PetArchiveStoryEntryORM,
    plan=ConversionPlan(fields=('pet_id', 'book_id')),
    build=convert_pet_archive_story_entry,
)


def convert_pet_archive_story_book(
    source: PetArchiveStoryBookORM,
) -> 'PetArchiveStoryBook':
    return PetArchiveStoryBook(
        id=source.id,
        name=source.name,
        entries=[
            ResourceRef.from_model(
                PetArchiveStoryEntry, id=loaded_id(item, source, 'entries', 'id')
            )
            for item in source.entries
        ],
    )


register(
    PetArchiveStoryBookORM,
    plan=ConversionPlan(relations=(Relation('entries', REFERENCE),)),
    build=convert_pet_archive_story_book,
)
