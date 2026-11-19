"""API 映射与转换契约。"""

from seerapi_models.common import ResourceRef
from seerapi_models.glossary import GlossaryEntry, GlossaryEntryORM
from seerapi_models.pet.pet import Pet

from ..plans import REFERENCE, ConversionPlan, Relation
from ..registry import register
from ..state import loaded_id


def convert_glossary_entry(source: GlossaryEntryORM) -> 'GlossaryEntry':

    return GlossaryEntry(
        id=source.id,
        name=source.name,
        desc=source.desc,
        kind=source.kind,
        link=[
            ResourceRef.from_model(
                GlossaryEntry, id=loaded_id(item, source, 'link', 'id')
            )
            for item in source.link
        ],
        pet=[
            ResourceRef.from_model(Pet, id=loaded_id(item, source, 'pet', 'id'))
            for item in source.pet
        ]
        or None,
    )


register(
    GlossaryEntryORM,
    plan=ConversionPlan(
        relations=(Relation('link', REFERENCE), Relation('pet', REFERENCE))
    ),
    build=convert_glossary_entry,
)
