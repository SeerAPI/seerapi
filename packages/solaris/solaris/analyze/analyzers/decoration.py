from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.core.assets import populate_asset_paths
from seerapi_models.decoration import (
    AvatarFrameORM,
    AvatarHeadORM,
    EmojiORM,
    HomepageBackgroundORM,
    NamecardBackgroundORM,
    NicknameBackgroundORM,
)
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig

if TYPE_CHECKING:
    from seer_config_parser.parsers.profilephoto import ProfilephotoConfig


class DecorationAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(unity_paths=('profilephoto.json',))

    def analyze(self, session: Session) -> None:
        models = {
            1: AvatarHeadORM,
            2: AvatarFrameORM,
            3: NamecardBackgroundORM,
            4: HomepageBackgroundORM,
            5: NicknameBackgroundORM,
            6: EmojiORM,
        }
        profilephoto_config: 'ProfilephotoConfig' = self._get_data(
            'unity', 'profilephoto.json'
        )
        for item in profilephoto_config['root']['item']:
            model = models.get(item['type'])
            if model is not None:
                decoration = model(
                    id=item['id'],
                    name=item['name'],
                    desc=item['desc'],
                    icon_id=item['icon'],
                )
                if isinstance(decoration, NicknameBackgroundORM) and item['icon'] == 0:
                    decoration.icon_path = None
                populate_asset_paths(decoration)
                session.add(decoration)
