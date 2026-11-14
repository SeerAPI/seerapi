from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.effect.abnormal import (
    AbnormalEffectCategoryLink,
    AbnormalEffectCategoryORM,
    AbnormalEffectORM,
    ResistanceCategoryORM,
)
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig

if TYPE_CHECKING:
    from seer_config_parser.parsers.battle_effects import BattleEffectsConfig
    from seer_config_parser.parsers.effect_des import EffectDesConfig


class BattleEffectAnalyzer(BaseDataSourceAnalyzer):
    """持久化异常状态、抗性字典及状态分类关系。"""

    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(
            unity_paths=('battle_effects.json', 'effectDes.json'),
            patch_paths=(
                'battle_effect_type.json',
                'battle_effects_custom.json',
                'resistance_category.json',
            ),
        )

    def analyze(self, session: Session) -> None:
        patches = self._get_data('patch', 'battle_effects_custom.json')
        effect_des_config: 'EffectDesConfig' = self._get_data('unity', 'effectDes.json')
        descriptions = {
            item['kinddes']: item['desc'] for item in effect_des_config['root']['item']
        }
        for item in self._get_data('patch', 'battle_effect_type.json').values():
            session.add(AbnormalEffectCategoryORM(id=item['id'], name=item['name']))
        for item in self._get_data('patch', 'resistance_category.json').values():
            session.add(ResistanceCategoryORM(id=item['id'], name=item['name']))
        battle_effects_config: 'BattleEffectsConfig' = self._get_data(
            'unity', 'battle_effects.json'
        )
        effects = battle_effects_config['battle_effects']['battle_effect'][0][
            'sub_effect'
        ]
        for effect in effects:
            effect_id = effect['id']
            description = descriptions.get(effect['name'])
            # 补丁仅补足客户端缺失的说明，不覆盖已发布的客户端文本。
            if description is None and effect_id in patches:
                description = patches[effect_id]['desc']
            if effect['efftype'] is None or description is None:
                continue
            session.add(
                AbnormalEffectORM(
                    id=effect_id,
                    name=effect['name'],
                    desc=description,
                    resistance_id=effect['efftype'],
                )
            )
            for category_id, flag in enumerate(
                ('ctrl', 'weaken', 'dependent', 'restriction', 'derivation')
            ):
                # 标记位置就是分类 ID；一个异常状态可同时属于多个分类。
                if effect[flag]:
                    session.add(
                        AbnormalEffectCategoryLink(
                            abnormal_effect_id=effect_id, type_id=category_id
                        )
                    )
