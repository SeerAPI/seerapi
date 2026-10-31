from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.items import FactorORM
from solaris.analyze.base import DataImportConfig

from ._general import BaseItemAnalyzer, _range

if TYPE_CHECKING:
    from seer_config_parser.parsers.fragment import FragmentConfig


class FactorAnalyzer(BaseItemAnalyzer):
    """兑换关系直接写入外键，关卡和精灵通过 ORM 反向关系取得因子。"""

    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return super().get_data_import_config() + DataImportConfig(
            unity_paths=('fragment.json',)
        )

    def analyze(self, session: Session) -> None:
        fragment_config: 'FragmentConfig' = self._get_data('unity', 'fragment.json')
        root = fragment_config['root']
        if root is None:
            return
        names = {
            item['id']: item['name']
            for category_id in _range()
            for item in self.get_category_items(category_id)['root']['items']
        }
        for item in root['fragment']:
            session.add(
                FactorORM(
                    id=item['id'],
                    name=names[item['id']],
                    pet_limit=bool(item['pet_limit']),
                    pet_consume=item['pet_consume'],
                    skill_consume=item['moves_consume'] if item['move_id'] else None,
                    soulmark_consume=item['new_se_consume']
                    if item['effect_id']
                    else None,
                    need_pet_id=item['needmon_id'] or None,
                    pet_id=item['monster_id'],
                    skill_id=item['move_id'] or None,
                    soulmark_id=item['effect_id'] or None,
                )
            )
