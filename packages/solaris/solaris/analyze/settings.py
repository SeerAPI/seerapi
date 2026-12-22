from pathlib import Path
from typing import Self

from pydantic import model_validator

from seerapi_models.metadata import ApiMetadataBase
from solaris.settings import ENV_PREFIX, SETTINGS_CONFIG, BaseSettings


# BaseSettings 必须排在 ApiMetadataBase (SQLModel) 之前，否则 SQLModel.__init__
# 会覆盖 pydantic_settings.BaseSettings.__init__，导致 SOLARIS_* 环境变量无法生效。
class ApiMetadataSettings(BaseSettings, ApiMetadataBase): ...  # pyright: ignore[reportIncompatibleMethodOverride]


class DataSourceDirSettings(BaseSettings):
    model_config = SETTINGS_CONFIG | {'env_prefix': f'{ENV_PREFIX}DATA_'}
    BASE_DIR: Path = Path('./source')
    PATCH_DIR: Path = Path(BASE_DIR, 'patch')
    HTML5_DIR: Path = Path(BASE_DIR, 'html5')
    UNITY_DIR: Path = Path(BASE_DIR, 'unity')
    FLASH_DIR: Path = Path(BASE_DIR, 'flash')

    @model_validator(mode='after')
    def combine_dirs(self) -> Self:
        # 分类目录未显式指定（环境变量或构造参数）时，一律从当前 BASE_DIR 派生，
        # 保证 BASE_DIR 来自 -w/--source-dir 或环境变量时子目录跟随变化
        for field_name, sub_dir in (
            ('PATCH_DIR', 'patch'),
            ('HTML5_DIR', 'html5'),
            ('UNITY_DIR', 'unity'),
            ('FLASH_DIR', 'flash'),
        ):
            if field_name not in self.model_fields_set:
                setattr(self, field_name, self.BASE_DIR / sub_dir)
        return self
