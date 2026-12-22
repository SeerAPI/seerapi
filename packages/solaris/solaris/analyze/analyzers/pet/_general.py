from abc import ABC
from collections import defaultdict
from functools import cached_property
from typing import TYPE_CHECKING, Any

from solaris.analyze.base import (
    BaseDataSourceAnalyzer,
    DataImportConfig,
)

if TYPE_CHECKING:
    from seer_config_parser.parsers.awakendetail import AwakenDetailConfig
    from seer_config_parser.parsers.awakendetail import TaskItem as AwakenDetailTaskItem
    from seer_config_parser.parsers.effect_icon import EffectIconConfig, EffectIconItem
    from seer_config_parser.parsers.monsters import MonsterItem, MonstersConfig
    from seer_config_parser.parsers.pet_skin import PetSkinConfig, _SkinItem
    from seer_config_parser.parsers.pet_skin_rewardtype import (
        PetSkinRewardtypeConfig,
        PetSkinRewardtypeInfo,
    )
    from seer_config_parser.parsers.petbook import (
        ArchivesStoryConfig,
        ArchivesStoryInfo,
    )
    from seer_config_parser.parsers.skin_shop import SkinShopConfig, SkinShopItem
    from seer_config_parser.parsers.skin_store import (
        SkinStoreGachaConfig,
        SkinStoreGachaItem,
        SkinStorePoolConfig,
        SkinStorePoolItem,
    )
    from seer_config_parser.parsers.sp_hide_moves import SpHideMovesConfig, SpMovesItem

from collections.abc import Hashable, Mapping, MutableMapping
from typing import TypeVar

T = TypeVar('T', bound=Hashable)

# monsters 混有皮肤资源，精灵 ID 上限为 20000。
MAX_PET_ID = 20000


def merge_dict_item(
    target: MutableMapping[T, Any], source: Mapping[T, Any], key: T
) -> None:
    """将 source 字典中的key对应的值合并到 target 中，
    若 source 中不存在key，则不进行合并
    """
    if source.get(key) is not None:
        target[key] = source[key]


class BasePetAnalyzer(BaseDataSourceAnalyzer, ABC):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(
            unity_paths=(
                'monsters.json',
                'sp_hide_moves.json',
                'petbook.json',
                'archivesStory.json',
                'pet_skin.json',
                'effectag.json',
                'petEffectIcon.json',
                'effectIcon.json',
                'pvp_ban.json',
                'pvp_ban_expert.json',
                'awakendetail.json',
                'pet_skin_rewardtype.json',
                'skin_shop.json',
                'skinStorePool.json',
                'skinStoregacha.json',
            ),
            flash_paths=(
                'config.xml.PetXMLInfo.xml',
                'config.xml.PetBookXMLInfo.xml',
                'config.xml.PetLeftAndRightXmlInfo_petClass.xml',
            ),
            patch_paths=(
                'pet_gender.json',
                'pet_mount_type.json',
                'pet_vipbuff.json',
                'pet_archive_story_book.json',
            ),
        )

    @cached_property
    def pet_origin_data(self) -> dict[int, dict[str, Any]]:
        flash_data = self._get_data('flash', 'config.xml.PetXMLInfo.xml')['Monsters'][
            'Monster'
        ]
        monsters_config: 'MonstersConfig' = self._get_data('unity', 'monsters.json')
        unity_data: list['MonsterItem'] = monsters_config['monsters']['monster']
        keys = (
            'YieldingExp',
            'YieldingEV',
            'CatchRate',
            'DiyRaceMin',
            'DiyRaceMax',
            'FuseMaster',
            'FuseSub',
            'Resist',
            'IsRareMon',
            'IsAbilityMon',
            'IsFuseMon',
            'BreedingMon',
            'VipBtlAdj',
        )
        flash_map = {pet['ID']: pet for pet in flash_data}
        result = {}
        for pet in unity_data:
            pet_id = pet['id']
            # monsters 混有皮肤资源且未按 ID 排序，过滤单条记录后仍须继续遍历。
            if pet_id > MAX_PET_ID:
                continue

            # Flash 补齐 Unity 未提供的字段；复制后合并，避免污染共享源数据。
            merged_pet = dict(pet)
            for key in keys:
                merge_dict_item(merged_pet, flash_map.get(pet_id, {}), key)

            result[pet_id] = merged_pet

        return result

    @cached_property
    def pet_skin_data(self) -> dict[int, '_SkinItem']:
        data: PetSkinConfig = self._get_data('unity', 'pet_skin.json')
        return {skin['id']: skin for skin in data['pet_skins']['skin']}

    @cached_property
    def pet_skin_reward_data(self) -> dict[int, 'PetSkinRewardtypeInfo']:
        data: 'PetSkinRewardtypeConfig' = self._get_data(
            'unity', 'pet_skin_rewardtype.json'
        )
        return {reward['id']: reward for reward in data['data']}

    @cached_property
    def skin_shop_data(self) -> dict[int, list['SkinShopItem']]:
        skin_shop_config: 'SkinShopConfig' = self._get_data('unity', 'skin_shop.json')
        skins = skin_shop_config['skins']
        if skins is None:
            raise ValueError('skin_shop.json 缺少 skins 配置')
        grouped: dict[int, list['SkinShopItem']] = defaultdict(list)
        for skin in skins['skin']:
            grouped[skin['id']].append(skin)
        return dict(grouped)

    @cached_property
    def skin_store_pool_data(self) -> dict[int, 'SkinStorePoolItem']:
        data: 'SkinStorePoolConfig' = self._get_data('unity', 'skinStorePool.json')
        # 同一皮肤可能出现在多个奖池，按时间与编号取最新一期，避免受数组顺序影响。
        return {
            pool['skinid']: pool
            for pool in sorted(
                data['item'],
                key=lambda item: (
                    item['endtime'],
                    item['starttime'],
                    item['poolid'],
                    item['id'],
                ),
            )
        }

    @cached_property
    def skin_store_gacha_data(self) -> dict[int, list['SkinStoreGachaItem']]:
        data: 'SkinStoreGachaConfig' = self._get_data('unity', 'skinStoregacha.json')
        grouped: dict[int, list['SkinStoreGachaItem']] = defaultdict(list)
        for gacha in data['item']:
            grouped[gacha['skinid']].append(gacha)
        return dict(grouped)

    @cached_property
    def skill_activation_data(self) -> dict[tuple[int, int], 'SpMovesItem']:
        data: SpHideMovesConfig = self._get_data('unity', 'sp_hide_moves.json')
        # 未来同一技能可能由多只精灵通过激活道具学习，按 (精灵 ID, 技能 ID) 复合键索引，
        # 并按源记录 id 升序写入，确保同对重复时结果与输入顺序无关。
        return {
            (item['monster'], item['moves']): item
            for item in sorted(
                data['config']['sp_moves'], key=lambda entry: entry['id']
            )
        }

    @cached_property
    def pet_encyclopedia_data(self) -> dict[int, dict[str, Any]]:
        return {
            book['ID']: book
            for book in self._get_data('flash', 'config.xml.PetBookXMLInfo.xml')[
                'root'
            ]['Monster']
        }

    @cached_property
    def pet_archive_story_book_data(self) -> dict[int, 'ArchivesStoryInfo']:
        data: ArchivesStoryConfig = self._get_data('unity', 'archivesStory.json')
        return {book['id']: book for book in data['data']}

    @cached_property
    def eid_to_soulmark_id_map(self) -> dict[int, list[int]]:
        effect_icon_config: 'EffectIconConfig' = self._get_data(
            'unity', 'effectIcon.json'
        )
        data: list['EffectIconItem'] = effect_icon_config['root']['effect']
        result = defaultdict(list)
        for item in data:
            result[item['effect_id']].append(item['id'])

        return dict(result)

    @cached_property
    def pet_left_and_right_data(self) -> dict[int, int]:
        data = self._get_data('flash', 'config.xml.PetLeftAndRightXmlInfo_petClass.xml')
        return {int(key): value for key, value in data.items() if key.isdigit()}

    @cached_property
    def pet_advance_data(self) -> dict[int, 'AwakenDetailTaskItem']:
        awaken_detail_config: 'AwakenDetailConfig' = self._get_data(
            'unity', 'awakendetail.json'
        )
        data: list['AwakenDetailTaskItem'] = awaken_detail_config['root']['task']

        result = {}
        for task in data:
            if not (advances := task['advances']):
                continue

            result[advances['monster_id']] = task

        return result

    @cached_property
    def pet_advanced_skill_set(self) -> set[int]:
        data = self.pet_advance_data.values()
        result: set[int] = set()
        for task in data:
            if not (advances := task['advances']):
                continue

            if advances['ex_move']:
                result.add(advances['ex_move']['extra_moves'])

            if advances['sp_move']:
                result.update(advances['sp_move']['sp_moves'])

        return result
