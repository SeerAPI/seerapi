from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.items import SkillActivationItemORM
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig

if TYPE_CHECKING:
    from seer_config_parser.parsers.sp_hide_moves import SpHideMovesConfig


class SkillActivationItemAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(unity_paths=('sp_hide_moves.json',))

    def analyze(self, session: Session) -> None:
        # 同一道具可激活多个精灵的技能。这里只建立一份道具定义，
        # 完整的精灵—技能配对由 PetAnalyzer 写入 SkillInPetORM。
        sp_hide_moves_config: 'SpHideMovesConfig' = self._get_data(
            'unity', 'sp_hide_moves.json'
        )
        items = {
            item['item']: item for item in sp_hide_moves_config['config']['sp_moves']
        }
        for item_id, item in items.items():
            session.add(
                SkillActivationItemORM(
                    id=item_id,
                    name=item['itemname'],
                    item_number=item['itemnumber'],
                )
            )
