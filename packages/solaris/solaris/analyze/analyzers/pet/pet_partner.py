from collections import defaultdict
from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.pet.pet_partner import (
    PetPartnerCategoryORM,
    PetPartnerMemberORM,
    PetPartnerMemberSkillLink,
    PetPartnerORM,
)
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig
from solaris.analyze.bulk_sqlite import build_record

if TYPE_CHECKING:
    from seer_config_parser.parsers.awakendetail import AwakenDetailConfig
    from seer_config_parser.parsers.effect_icon import EffectIconConfig, EffectIconItem
    from seer_config_parser.parsers.partner import PartnerConfig
    from seer_config_parser.parsers.partner_effect_upgrade import (
        PartnerEffectUpgradeConfig,
        PartnerEffectUpgradeInfo,
    )

_PARTNER_CATEGORIES: tuple[tuple[int, str, str, bool], ...] = (
    (
        1,
        '王联伙伴',
        '精灵王传承系列伙伴组合，消耗精灵王徽章或钻石按单只精灵分别开启强化效果',
        False,
    ),
    (
        2,
        '契约伙伴',
        '契约召唤系列伙伴组合，消耗契约徽章一次性为整组全部精灵开启强化效果',
        True,
    ),
)

# 对应游戏客户端 ContractFriendPop / OpenPop 中的固定消耗规则：
# 王联伙伴（type=1）消耗精灵王徽章（1710459）或 68 钻石；
# 契约伙伴（type=2）消耗契约徽章（1722827），不支持钻石直开。
_CATEGORY_COST_ITEM_ID: dict[int, int] = {
    1: 1710459,
    2: 1722827,
}
_CATEGORY_DIAMOND_COST: dict[int, int | None] = {
    1: 68,
    2: None,
}


def _parse_upgrade_skills(raw_skills: list[str]) -> list[int]:
    skill_ids: list[int] = []
    for token in raw_skills:
        text = token.strip()
        if not text:
            continue
        head = text.split('|', 1)[0].strip()
        if head:
            skill_ids.append(int(head))
    return list(dict.fromkeys(skill_ids))


def _resolve_soulmark_pair(
    pet_id: int,
    candidates: list['EffectIconItem'],
    advance_effect_ids: set[int],
) -> tuple[int, int]:
    """解析精灵伙伴强化前后的魂印 ID 对 (before_id, after_id)。

    优先按 effectIcon 的 ``to`` 链匹配；若官方漏填 ``to``（如 4219、4407）
    且该精灵恰好只有两条非觉醒魂印，则按魂印 ID 升序配对。
    """
    non_adv = sorted(
        (
            item
            for item in candidates
            if not item.get('is_adv')
            and item.get('effect_id') not in advance_effect_ids
        ),
        key=lambda item: item['id'],
    )
    by_id = {item['id']: item for item in non_adv}

    chains = [
        (item['id'], target_id)
        for item in non_adv
        if (target_id := item.get('to') or 0) and target_id in by_id
    ]
    if len(chains) == 1:
        return chains[0]

    if not chains and len(non_adv) == 2:
        return non_adv[0]['id'], non_adv[1]['id']

    raise ValueError(
        f'无法唯一确定精灵 {pet_id} 的伙伴强化前后魂印（候选魂印: {sorted(by_id)}）'
    )


class PetPartnerAnalyzer(BaseDataSourceAnalyzer):
    """解析精灵契约伙伴与王联伙伴配置（partner.json + partnerEffectUpgrade.json）。"""

    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(
            unity_paths=(
                'partner.json',
                'partnerEffectUpgrade.json',
                'effectIcon.json',
                'awakendetail.json',
            )
        )

    def analyze(self, session: Session) -> None:
        self._add_categories(session)

        partner_config: 'PartnerConfig' = self._get_data('unity', 'partner.json')
        upgrade_config: 'PartnerEffectUpgradeConfig' = self._get_data(
            'unity', 'partnerEffectUpgrade.json'
        )
        effect_icon_config: 'EffectIconConfig' = self._get_data(
            'unity', 'effectIcon.json'
        )
        awaken_detail_config: 'AwakenDetailConfig' = self._get_data(
            'unity', 'awakendetail.json'
        )

        upgrade_by_pet: dict[int, 'PartnerEffectUpgradeInfo'] = {}
        for upgrade in upgrade_config['data']:
            mon_id = upgrade['monID']
            if mon_id in upgrade_by_pet:
                raise ValueError(f'partnerEffectUpgrade.json 存在重复精灵 {mon_id}')
            upgrade_by_pet[mon_id] = upgrade

        soulmarks_by_pet: dict[int, list['EffectIconItem']] = defaultdict(list)
        for item in effect_icon_config['root']['effect']:
            for pet_id in dict.fromkeys(item.get('pet_id') or []):
                soulmarks_by_pet[pet_id].append(item)

        advance_eff_ids_by_pet: dict[int, set[int]] = defaultdict(set)
        for task in awaken_detail_config['root']['task']:
            advances = task.get('advances')
            if advances:
                advance_eff_ids_by_pet[advances['monster_id']].add(task['new_eff_id'])

        seen_partner_pets: set[int] = set()
        for entry in partner_config['data']:
            category_id = int(entry['type'])
            if category_id not in _CATEGORY_COST_ITEM_ID:
                raise ValueError(
                    f'伙伴组合 {entry["id"]} 存在未知分类 type={entry["type"]!r}'
                )

            session.add(
                build_record(
                    session,
                    PetPartnerORM,
                    id=entry['id'],
                    name=entry['partnerName'],
                    category_id=category_id,
                    cost_item_id=_CATEGORY_COST_ITEM_ID[category_id],
                    cost_count=entry['cost'],
                    diamond_cost=_CATEGORY_DIAMOND_COST[category_id],
                    bitbuf=entry['bitbuf'],
                    choice=entry['choice'],
                )
            )

            for position, pet_id in enumerate(entry['partnerMonsterId']):
                if pet_id in seen_partner_pets:
                    raise ValueError(f'精灵 {pet_id} 重复出现在多个伙伴组合中')
                seen_partner_pets.add(pet_id)

                upgrade = upgrade_by_pet.get(pet_id)
                if upgrade is None:
                    raise ValueError(
                        f'伙伴组合 {entry["id"]} 的精灵 {pet_id} '
                        '在 partnerEffectUpgrade.json 中缺少强化配置'
                    )

                before_soulmark_id, after_soulmark_id = _resolve_soulmark_pair(
                    pet_id,
                    soulmarks_by_pet.get(pet_id, []),
                    advance_eff_ids_by_pet.get(pet_id, set()),
                )

                member_id = upgrade['id']
                session.add(
                    build_record(
                        session,
                        PetPartnerMemberORM,
                        id=member_id,
                        partner_id=entry['id'],
                        position=position,
                        pet_id=pet_id,
                        before_soulmark_id=before_soulmark_id,
                        after_soulmark_id=after_soulmark_id,
                    )
                )

                for skill_pos, skill_id in enumerate(
                    _parse_upgrade_skills(upgrade['skill'])
                ):
                    session.add(
                        build_record(
                            session,
                            PetPartnerMemberSkillLink,
                            member_id=member_id,
                            skill_id=skill_id,
                            position=skill_pos,
                        )
                    )

    def _add_categories(self, session: Session) -> None:
        for category_id, name, description, is_group_unlock in _PARTNER_CATEGORIES:
            session.add(
                build_record(
                    session,
                    PetPartnerCategoryORM,
                    id=category_id,
                    name=name,
                    description=description,
                    is_group_unlock=is_group_unlock,
                )
            )
