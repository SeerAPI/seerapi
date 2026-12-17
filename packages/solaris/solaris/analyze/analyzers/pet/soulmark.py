from functools import cached_property
import logging
from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.common import EidEffectInUseORM
from seerapi_models.pet.soulmark import (
    PetSoulmarkLink,
    SoulmarkORM,
    SoulmarkTagLink,
    SoulmarkTagORM,
)
from solaris.analyze.bulk_sqlite import build_record
from solaris.analyze.effects import build_eid_effect
from solaris.utils import split_string_arg

from ._general import BasePetAnalyzer

if TYPE_CHECKING:
    from seer_config_parser.parsers.effect_icon import EffectIconConfig, EffectIconItem
    from seer_config_parser.parsers.effect_tag import EffectTagConfig
    from seer_config_parser.parsers.pet_effect_icon import (
        PetEffectIconConfig,
        PetEffectIconInfo,
    )

logger = logging.getLogger(__name__)


class SoulmarkAnalyzer(BasePetAnalyzer):
    def analyze(self, session: Session) -> None:
        effect_tag_config: 'EffectTagConfig' = self._get_data('unity', 'effectag.json')
        for item in effect_tag_config['data']:
            session.add(
                build_record(session, SoulmarkTagORM, id=item['id'], name=item['tag'])
            )
        effect_icon_config: 'EffectIconConfig' = self._get_data(
            'unity', 'effectIcon.json'
        )
        soulmarks: list['EffectIconItem'] = effect_icon_config['root']['effect']
        for item in soulmarks:
            # 无归属精灵的魂印仍可能被因子兑换等资源引用，必须保留定义。
            session.add(self._create_soulmark(session, item))
            self._add_pet_links(session, item)
            for tag_id in dict.fromkeys(item.get('kind') or []):
                # effectIcon 的 kind 从 0 起，而 effectag 字典 ID 从 1 起。
                session.add(
                    build_record(
                        session,
                        SoulmarkTagLink,
                        soulmark_id=item['id'],
                        tag_id=tag_id + 1,
                    )
                )

    @cached_property
    def descriptions(self) -> dict[int, 'PetEffectIconInfo']:
        pet_effect_icon_config: 'PetEffectIconConfig' = self._get_data(
            'unity', 'petEffectIcon.json'
        )
        return {item['effecticonid']: item for item in pet_effect_icon_config['data']}

    def _create_soulmark(self, session: Session, item: 'EffectIconItem') -> SoulmarkORM:
        tags = item.get('kind') or []
        pve_effective = 1 in tags if tags else None
        description_adjustment = None
        # 单独的展示配置提供更明确的 PVE 标记，优先于从魂印标签推断的结果。
        if description := self.descriptions.get(item['id']):
            description_adjustment = description['Desc']
            pve_effective = bool(description['affectedBoss'])
        return build_record(
            session,
            SoulmarkORM,
            id=item['id'],
            icon_id=item['icon_id'],
            desc=item['tips'],
            effect_in_use=self._create_effect(session, item),
            intensified_to_id=item.get('to') or None,
            intensified=bool(item['intensify']),
            is_adv=self._is_advanced_soulmark(item),
            desc_formatting_adjustment=description_adjustment,
            pve_effective=pve_effective,
            analyze_desc=item['analyze'],
        )

    @staticmethod
    def _create_effect(
        session: Session, item: 'EffectIconItem'
    ) -> EidEffectInUseORM | None:
        eid = item.get('effect_id')
        if not eid:
            return None
        args = (
            split_string_arg(item['args'], handle_float=False)
            if item.get('args')
            else None
        )
        return build_eid_effect(session, eid, args)

    def _is_advanced_soulmark(self, item: 'EffectIconItem') -> bool:
        return any(
            task['new_eff_id'] == item.get('effect_id')
            for pet_id in item.get('pet_id') or []
            if (task := self.pet_advance_data.get(pet_id))
        )

    def _add_pet_links(self, session: Session, item: 'EffectIconItem') -> None:
        for pet_id in dict.fromkeys(item.get('pet_id') or []):
            # 客户端偶有悬空精灵引用；保留魂印本身，只跳过无法建立的关联。
            if pet_id not in self.pet_origin_data:
                logger.warning(
                    '魂印 %s 引用未定义的精灵 %s，忽略该关联', item['id'], pet_id
                )
                continue
            session.add(
                build_record(
                    session, PetSoulmarkLink, pet_id=pet_id, soulmark_id=item['id']
                )
            )
