from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.error_code import ErrorCodeORM

from ..base import BaseDataSourceAnalyzer, DataImportConfig

if TYPE_CHECKING:
    from seer_config_parser.parsers.language import LanguageConfig


def _extract_key(key: str) -> str:
    return key.split('_')[-1]


class ErrorCodeAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(unity_paths=('language.json',))

    def analyze(self, session: Session) -> None:
        language_config: LanguageConfig = self._get_data('unity', 'language.json')
        error_code_map: dict[int, ErrorCodeORM] = {}
        for item in language_config['root']['item']:
            if not item['key'].startswith('Error'):
                continue

            error_code = ErrorCodeORM(
                id=int(_extract_key(item['key'])),
                name=item['key'],
                message=item['content'],
            )
            error_code_map[error_code.id] = error_code

        session.add_all(error_code_map.values())
