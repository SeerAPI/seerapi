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


ABNORMAL_EFFECT_CATEGORIES: tuple[tuple[int, str, str], ...] = (
    (0, 'ctrl', '控制类'),
    (1, 'weaken', '弱化类'),
    (2, 'dependent', '附属类'),
    (3, 'restriction', '限制类'),
    (4, 'derivation', '衍化类'),
)

RESISTANCE_CATEGORIES: tuple[tuple[int, str], ...] = (
    (0, '控制类'),
    (1, '弱化类'),
    (2, '无'),
)


class BattleEffectAnalyzer(BaseDataSourceAnalyzer):
    """持久化异常状态、抗性字典及状态分类关系。"""

    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(
            unity_paths=('battle_effects.json', 'effectDes.json'),
            patch_paths=('battle_effects_custom.json',),
        )

    def analyze(self, session: Session) -> None:
        patches = self._get_data('patch', 'battle_effects_custom.json')
        effect_des_config: 'EffectDesConfig' = self._get_data('unity', 'effectDes.json')
        descriptions = {
            item['kinddes']: item['desc'] for item in effect_des_config['root']['item']
        }
        for category_id, _, name in ABNORMAL_EFFECT_CATEGORIES:
            session.add(AbnormalEffectCategoryORM(id=category_id, name=name))
        for resistance_id, name in RESISTANCE_CATEGORIES:
            session.add(ResistanceCategoryORM(id=resistance_id, name=name))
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
            for category_id, flag, _ in ABNORMAL_EFFECT_CATEGORIES:
                # 标记位与分类 ID 一一对应；一个异常状态可同时属于多个分类。
                if effect[flag]:
                    session.add(
                        AbnormalEffectCategoryLink(
                            abnormal_effect_id=effect_id, type_id=category_id
                        )
                    )
