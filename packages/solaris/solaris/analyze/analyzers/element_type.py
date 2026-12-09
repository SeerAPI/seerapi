from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.element_type import (
    ElementTypeORM,
    ElementTypeRelationORM,
    TypeCombinationORM,
)
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig
from solaris.utils import split_string_arg

if TYPE_CHECKING:
    from seer_config_parser.parsers.skilltype import SkillTypeConfig
    from seer_config_parser.parsers.types_relation import TypesRelationConfig


class ElementTypeAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(unity_paths=('skillTypes.json', 'typesRelation.json'))

    def analyze(self, session: Session) -> None:
        skill_type_config: 'SkillTypeConfig' = self._get_data(
            'unity', 'skillTypes.json'
        )
        items = skill_type_config['root']['item']
        name_to_id = {item['en'][0]: item['id'] for item in items if not item['is_dou']}
        for item in items:
            type_id = item['id']
            if item['is_dou']:
                primary_id, secondary_id = split_string_arg(
                    item['att'], handle_float=False
                )
            else:
                primary_id, secondary_id = type_id, None
                session.add(
                    ElementTypeORM(id=type_id, name=item['cn'], name_en=item['en'][0])
                )
            session.add(
                TypeCombinationORM(
                    id=type_id,
                    name=item['cn'],
                    name_en='_'.join(item['en']),
                    primary_id=primary_id,
                    secondary_id=secondary_id,
                )
            )
        types_relation_config: 'TypesRelationConfig' = self._get_data(
            'unity', 'typesRelation.json'
        )
        for relation in types_relation_config['root']['relation']:
            source_id = name_to_id.get(relation['type'])
            if source_id is None:
                continue
            for opponent in relation['opponent']:
                target_id = name_to_id.get(opponent['type'])
                if target_id is not None:
                    session.add(
                        ElementTypeRelationORM(
                            source_id=source_id,
                            target_id=target_id,
                            multiple=opponent['multiple'],
                        )
                    )
