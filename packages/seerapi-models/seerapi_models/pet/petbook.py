from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup

if TYPE_CHECKING:
    from .pet import Pet, PetORM


class PetEncyclopediaEntryBase(BaseResModel):
    id: int = Field(primary_key=True, description='精灵图鉴ID', foreign_key='pet.id')
    name: str = Field(description='精灵名称')
    has_sound: bool = Field(description='精灵是否存在叫声')
    height: float | None = Field(
        default=None,
        description='精灵身高（单位：cm），图鉴中为「未知」或缺失时为 null',
    )
    weight: float | None = Field(
        default=None,
        description='精灵体重（单位：kg），图鉴中为「未知」或缺失时为 null',
    )
    foundin: str | None = Field(
        default=None, description='精灵发现地点，非野外捕捉（源数据为「--」）时为 null'
    )
    food: str | None = Field(
        default=None, description='精灵喜爱的食物，图鉴中为「未知」时为 null'
    )
    introduction: str = Field(description='精灵介绍')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_encyclopedia_entry'


class PetEncyclopediaEntry(
    PetEncyclopediaEntryBase,
    BaseAPIResource,
    summary='精灵图鉴信息',
    group=ResourceGroup.PET,
):
    """精灵图鉴条目，包含身高、体重、发现地点、喜爱食物与图鉴介绍；部分字段来源于旧版图鉴。"""

    pet: ResourceRef['Pet'] = Field(description='精灵')


class PetEncyclopediaEntryORM(PetEncyclopediaEntryBase, table=True):
    pet: 'PetORM' = Relationship(back_populates='encyclopedia')


class PetArchiveStoryEntryBase(BaseResModel):
    id: int = Field(primary_key=True, description='故事条目ID')
    content: str = Field(description='故事条目内容')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_archive_story_entry'


class PetArchiveStoryEntry(
    PetArchiveStoryEntryBase,
    BaseAPIResource,
    summary='精灵故事条目',
    group=ResourceGroup.PET,
):
    """精灵档案故事条目（如永夜纪年、莱达物语等），关联对应精灵与所属故事册。"""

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


class PetArchiveStoryBook(
    PetArchiveStoryBookBase,
    BaseAPIResource,
    summary='精灵故事册',
    group=ResourceGroup.PET,
):
    """精灵档案故事系列（如永夜纪年、莱达物语等），汇总该故事册下的全部故事条目。"""

    entries: list[ResourceRef[PetArchiveStoryEntry]] = Field(description='故事条目')


class PetArchiveStoryBookORM(PetArchiveStoryBookBase, table=True):
    entries: list[PetArchiveStoryEntryORM] = Relationship(
        back_populates='book',
        sa_relationship_kwargs={'order_by': 'PetArchiveStoryEntryORM.id'},
    )
