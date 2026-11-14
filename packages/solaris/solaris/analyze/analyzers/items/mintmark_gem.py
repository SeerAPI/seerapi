from functools import cached_property
from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.common import SkillEffectInUseORM
from seerapi_models.items.mintmark_gem import (
    GemCategoryORM,
    GemGen1PartORM,
    GemGen2PartORM,
    GemGenCategoryORM,
    GemORM,
)
from solaris.analyze.analyzers.skill import BaseSkillEffectAnalyzer
from solaris.analyze.base import DataImportConfig

if TYPE_CHECKING:
    from seer_config_parser.parsers.gems import GemItem as UnityGemItem
    from seer_config_parser.parsers.gems import GemsConfig


def _get_generation_id_from_category(category_id: int) -> int:
    """根据宝石类别ID获取宝石世代"""
    if category_id < 100:
        return 1
    elif category_id > 100:
        return 2
    else:
        raise ValueError(f'Invalid category id: {category_id}')


if TYPE_CHECKING:

    class GemItem(UnityGemItem):
        fail_compensate_start: int
        fail_compensate_end: int
        equit_lv1_cnt1: int
        inlay_prob: int


class GemAnalyzer(BaseSkillEffectAnalyzer):
    """刻印宝石数据解析器"""

    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return super().get_data_import_config() + DataImportConfig(
            unity_paths=('gems.json',), flash_paths=('config.xml.GemsXMLInfo.xml',)
        )

    @cached_property
    def gem_data(self) -> dict[int, 'GemItem']:
        gems_config: 'GemsConfig' = self._get_data('unity', 'gems.json')
        unity_data: list['UnityGemItem'] = gems_config['gems']['gem']
        flash_data = self._get_data('flash', 'config.xml.GemsXMLInfo.xml')['Gems'][
            'Gem'
        ]
        flash_data_map = {i['ID']: i for i in flash_data}
        result = {}
        for gem in unity_data:
            id_ = gem['id']
            result[id_] = {
                **gem,
                'fail_compensate_start': flash_data_map[id_]['FailCompensateStart'],
                'fail_compensate_end': flash_data_map[id_]['FailCompensateEnd'],
                'equit_lv1_cnt1': flash_data_map[id_]['EquitLv1Cnt1'],
                'inlay_prob': flash_data_map[id_]['InlayProb'],
            }

        return result

    def _create_gem_effect(self, data: 'GemItem') -> list[SkillEffectInUseORM]:
        effect = data['skill_effects'][0]['effect']
        if not effect:
            return []
        id_ = effect['effect_id']
        args = effect['param']
        effect_in_use_list = self.create_skill_effect(type_ids=[id_], args=args)
        if not effect_in_use_list:
            raise ValueError(f'宝石效果创建失败: {id_} {args}')

        return effect_in_use_list

    def analyze(self, session: Session) -> None:
        generations: dict[int, GemGenCategoryORM] = {}
        categories: dict[int, GemCategoryORM] = {}
        # 先按分类和等级排序，再连接升级链，避免依赖客户端文件的排列顺序。
        for gem_id, item in sorted(
            self.gem_data.items(),
            key=lambda pair: (pair[1]['category'], pair[1]['lv'], pair[0]),
        ):
            category_id = item['category']
            generation_id = _get_generation_id_from_category(category_id)
            if generation_id not in generations:
                generations[generation_id] = GemGenCategoryORM(id=generation_id)
            if category_id not in categories:
                categories[category_id] = GemCategoryORM(
                    id=category_id,
                    generation_id=generation_id,
                    name=item['name'][: -3 if generation_id == 1 else -1],
                    generation=generations[generation_id],
                )
            category = categories[category_id]
            previous = category.gems[-1] if category.gems else None
            gem = GemORM(
                id=gem_id,
                name=item['name'],
                level=item['lv'],
                category_id=category_id,
                category=category,
                skill_effects_in_use=self._create_gem_effect(item),
            )
            if previous is not None:
                previous.next_level_gem_id = gem_id
            # 两代宝石复用基础资源，镶嵌补偿和升级消耗分别存入各自的扩展表。
            if generation_id == 1:
                gem.gen1_part = GemGen1PartORM(
                    id=gem_id,
                    inlay_rate=item['inlay_prob'] / 100,
                    equivalent_level1_count=item['equit_lv1_cnt1'],
                    fail_compensate_level_start=item['fail_compensate_start'],
                    fail_compensate_level_end=item['fail_compensate_end'],
                )
            else:
                gem.gen2_part = GemGen2PartORM(
                    id=gem_id, upgrade_cost=item['equit_lv1_cnt1']
                )
            session.add(gem)
