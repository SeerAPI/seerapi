import logging
from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.glossary import (
    GlossaryEntryLink,
    GlossaryEntryORM,
    PetGlossaryEntryLink,
)
from solaris.analyze.analyzers.pet._general import MAX_PET_ID
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig
from solaris.utils import split_string_arg

if TYPE_CHECKING:
    from seer_config_parser.parsers.effect_des import EffectDesConfig
    from seer_config_parser.parsers.monsters import MonstersConfig

logger = logging.getLogger(__name__)


class GlossaryAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(unity_paths=('effectDes.json', 'monsters.json'))

    def analyze(self, session: Session) -> None:
        monsters_config: 'MonstersConfig' = self._get_data('unity', 'monsters.json')
        pet_ids = {
            item['id']
            for item in monsters_config['monsters']['monster']
            if item['id'] <= MAX_PET_ID
        }
        effect_des_config: 'EffectDesConfig' = self._get_data('unity', 'effectDes.json')
        for item in effect_des_config['root']['item']:
            entry_id = item['id']
            session.add(
                GlossaryEntryORM(
                    id=entry_id,
                    name=item['kinddes'],
                    desc=item['desc'],
                    kind=item['kind'],
                )
            )
            for target_id in dict.fromkeys(
                split_string_arg(item['link'], handle_float=False)
            ):
                session.add(GlossaryEntryLink(source_id=entry_id, target_id=target_id))
            if item['monster'] and item['monster'] != '0':
                for pet_id in dict.fromkeys(
                    split_string_arg(
                        item['monster'], split_char=',', handle_float=False
                    )
                ):
                    if pet_id not in pet_ids:
                        logger.warning(
                            '术语 %s 引用未定义的精灵 %s，忽略该关联', entry_id, pet_id
                        )
                        continue
                    session.add(
                        PetGlossaryEntryLink(pet_id=pet_id, glossary_entry_id=entry_id)
                    )
