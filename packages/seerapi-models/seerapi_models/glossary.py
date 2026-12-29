from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef
from seerapi_models.core.api import BaseAPIResource, ResourceGroup

if TYPE_CHECKING:
    from seerapi_models.pet import Pet, PetORM


class GlossaryEntryLink(SQLModel, table=True):
    """术语自引用链接表"""

    source_id: int | None = Field(
        default=None, foreign_key='glossary_entry.id', primary_key=True
    )
    target_id: int | None = Field(
        default=None, foreign_key='glossary_entry.id', primary_key=True
    )


class PetGlossaryEntryLink(SQLModel, table=True):
    pet_id: int | None = Field(default=None, foreign_key='pet.id', primary_key=True)
    glossary_entry_id: int | None = Field(
        default=None, foreign_key='glossary_entry.id', primary_key=True
    )


class GlossaryEntryBase(BaseResModel):
    name: str = Field(description='术语名称')
    desc: str = Field(description='术语描述')
    kind: int = Field(
        description='术语类型，数值对应的类型尚不明确，这里暂时保留原始值'
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'glossary_entry'


class GlossaryEntry(
    GlossaryEntryBase,
    BaseAPIResource,
    summary='描述术语',
    group=ResourceGroup.SYSTEM,
):
    """Unity 端新版魂印/技能面板中展示的描述术语词条，包含关联术语链接与专属精灵引用。"""

    links: list[ResourceRef['GlossaryEntry']] = Field(
        description='术语链接，用于指示显示该术语时应同时显示的其他术语',
    )
    pets: list[ResourceRef['Pet']] | None = Field(
        default=None,
        description='该术语专属的精灵列表，为 null 表示通用术语（不限于特定精灵）',
    )


class GlossaryEntryORM(GlossaryEntryBase, table=True):
    links: list['GlossaryEntryORM'] = Relationship(
        link_model=GlossaryEntryLink,
        sa_relationship_kwargs={
            'primaryjoin': 'GlossaryEntryORM.id == GlossaryEntryLink.source_id',
            'secondaryjoin': 'GlossaryEntryORM.id == GlossaryEntryLink.target_id',
            'order_by': 'GlossaryEntryORM.id',
        },
    )
    pets: list['PetORM'] = Relationship(
        back_populates='glossary_entries',
        link_model=PetGlossaryEntryLink,
        sa_relationship_kwargs={'order_by': 'PetORM.id'},
    )
