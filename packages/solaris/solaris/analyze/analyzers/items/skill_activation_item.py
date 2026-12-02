import logging
from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.items import SkillActivationItemORM
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig

if TYPE_CHECKING:
    from seer_config_parser.parsers.sp_hide_moves import SpHideMovesConfig, SpMovesItem

logger = logging.getLogger(__name__)


def _activation_item_priority_key(item: 'SpMovesItem') -> tuple[bool, int, int, int]:
    """按非空名称与源记录 ID 确定性排序，避免同道具多条记录受输入顺序影响。"""
    return (bool(item['itemname']), item['id'], item['monster'], item['moves'])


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
        items: dict[int, 'SpMovesItem'] = {}
        for item in sorted(
            sp_hide_moves_config['config']['sp_moves'],
            key=_activation_item_priority_key,
        ):
            item_id = item['item']
            previous = items.get(item_id)
            if previous is not None and (
                previous['itemname'] != item['itemname']
                or previous['itemnumber'] != item['itemnumber']
            ):
                logger.warning(
                    '技能激活道具 %s 存在多条属性不一致的配置（%s/%s -> %s/%s），'
                    '按源记录优先级采用后者',
                    item_id,
                    previous['itemname'],
                    previous['itemnumber'],
                    item['itemname'],
                    item['itemnumber'],
                )
            items[item_id] = item
        for item_id, item in items.items():
            session.add(
                SkillActivationItemORM(
                    id=item_id,
                    name=item['itemname'],
                    item_number=item['itemnumber'],
                )
            )
