from sqlmodel import Session

from seerapi_models.dango import RESOURCES
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig


class DangoAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(unity_paths=tuple(RESOURCES))

    def analyze(self, session: Session) -> None:
        for filename, model in RESOURCES.items():
            data = self._get_data('unity', filename)
            if not isinstance(data, dict) or not isinstance(data.get('data'), list):
                raise ValueError(f'Invalid data: {filename}')
            seen: set[int] = set()
            for row in data['data']:
                if not isinstance(row, dict) or set(row) != set(model.model_fields):
                    raise ValueError(f'Field drift: {filename}')
                record = model.model_validate(row, strict=True)
                if record.id in seen:
                    raise ValueError(f'Duplicate ID: {filename}/{record.id}')
                seen.add(record.id)
                session.add(record)
