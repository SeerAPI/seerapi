import re
from typing import Any

from sqlmodel import Session

from seerapi_models.pet.petbook import (
    PetArchiveStoryBookORM,
    PetArchiveStoryEntryORM,
    PetEncyclopediaEntryORM,
)
from solaris.analyze.base import DataImportConfig

from ._general import BasePetAnalyzer


def get_height_or_weight(text: Any) -> float | None:
    if not text:
        return None
    if isinstance(text, (int, float)):
        return text

    match = re.findall(r'-?\d+\.\d+|-?\d+', text)
    if not match:
        return None

    return float(match[0])


class PetEncyclopediaAnalyzer(BasePetAnalyzer):
    def analyze(self, session: Session) -> None:
        for pet_id, item in self.pet_encyclopedia_data.items():
            food = item.get('Food', '未知')
            foundin = item.get('Foundin', '--')
            session.add(
                PetEncyclopediaEntryORM(
                    id=pet_id,
                    name=item['DefName'],
                    has_sound=bool(item.get('hasSound')),
                    height=get_height_or_weight(item.get('Height')),
                    weight=get_height_or_weight(item.get('Weight')),
                    foundin=None if foundin == '--' else foundin,
                    food=None if food == '未知' else food,
                    introduction=item.get('Features', ''),
                )
            )


class PetArchiveStoryAnalyzer(BasePetAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return super().get_data_import_config() + DataImportConfig(
            patch_paths=('pet_archive_story_book.json',),
        )

    def analyze(self, session: Session) -> None:
        for item in self._get_data('patch', 'pet_archive_story_book.json').values():
            session.add(PetArchiveStoryBookORM.model_validate(item))
        for entry_id, item in self.pet_archive_story_book_data.items():
            if item.get('txt'):
                session.add(
                    PetArchiveStoryEntryORM(
                        id=entry_id,
                        content=item['txt'],
                        pet_id=item['monid'],
                        book_id=item['storyid'],
                    )
                )
