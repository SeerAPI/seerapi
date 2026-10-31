from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import api_resource

if TYPE_CHECKING:
    from .pet import Pet, PetORM


class PetEncyclopediaEntryBase(BaseResModel):
    id: int = Field(primary_key=True, description='精灵图鉴ID', foreign_key='pet.id')
    name: str = Field(description='精灵名称')
    has_sound: bool = Field(description='精灵是否存在叫声')
    height: float | None = Field(
        default=None,
        description="精灵身高，当这个值在图鉴中为'未知'时，这个值为null",
    )
    weight: float | None = Field(
        default=None,
        description="精灵重量，当这个值在图鉴中为'未知'时，这个值为null",
    )
    foundin: str | None = Field(default=None, description='精灵发现地点')
    food: str | None = Field(default=None, description='精灵喜爱的食物')
    introduction: str = Field(description='精灵介绍')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_encyclopedia_entry'


@api_resource(summary='精灵图鉴信息')
class PetEncyclopediaEntry(PetEncyclopediaEntryBase):
    pet: ResourceRef['Pet'] = Field(description='精灵')


class PetEncyclopediaEntryORM(PetEncyclopediaEntryBase, table=True):
    pet: 'PetORM' = Relationship(back_populates='encyclopedia')


class PetArchiveStoryEntryBase(BaseResModel):
    id: int = Field(primary_key=True, description='故事条目ID')
    content: str = Field(description='故事条目内容')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_archive_story_entry'


@api_resource(summary='精灵故事条目')
class PetArchiveStoryEntry(PetArchiveStoryEntryBase):
    pet: ResourceRef['Pet'] = Field(description='精灵')
    book: ResourceRef['PetArchiveStoryBook'] = Field(description='故事系列')


class PetArchiveStoryEntryORM(PetArchiveStoryEntryBase, table=True):
    pet_id: int = Field(description='精灵ID', foreign_key='pet.id')
    pet: 'PetORM' = Relationship(back_populates='archive_story')
    book_id: int = Field(
        foreign_key='pet_archive_story_book.id',
    )
    book: 'PetArchiveStoryBookORM' = Relationship(back_populates='entries')


class PetArchiveStoryBookBase(BaseResModel):
    name: str = Field(description='故事名称')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_archive_story_book'


class PetArchiveStoryBook(PetArchiveStoryBookBase):
    entries: list[ResourceRef[PetArchiveStoryEntryBase]] = Field(
        default_factory=list, description='故事条目'
    )


class PetArchiveStoryBookORM(PetArchiveStoryBookBase, table=True):
    entries: list[PetArchiveStoryEntryORM] = Relationship(back_populates='book')
