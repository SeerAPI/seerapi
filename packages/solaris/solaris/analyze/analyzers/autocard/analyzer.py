from enum import IntEnum

from sqlmodel import Session

from seerapi_models.autocard.card import AutocardCardTypeORM, AutocardORM, card_is_spell
from seerapi_models.autocard.element_type import AutocardElementTypeORM
from seerapi_models.autocard.field_buff import AutocardFieldBuffORM, AutocardFieldORM
from seerapi_models.autocard.role import AutocardRoleORM

from ._general import BaseAutocardAnalyzer

NEUTRAL_ELEMENT_TYPE_ID = 999


class AutocardCardTypeId(IntEnum):
    PET = 1
    SPELL = 2
    TOKEN_PET = 3
    TOKEN_SPELL = 4


AUTOCARD_CARD_TYPES: tuple[tuple[AutocardCardTypeId, str], ...] = (
    (AutocardCardTypeId.PET, '精灵卡'),
    (AutocardCardTypeId.SPELL, '魔法卡'),
    (AutocardCardTypeId.TOKEN_PET, '衍生精灵卡'),
    (AutocardCardTypeId.TOKEN_SPELL, '衍生魔法卡'),
)
TOKEN_CARD_TYPE_IDS = (
    AutocardCardTypeId.TOKEN_PET,
    AutocardCardTypeId.TOKEN_SPELL,
)


class AutocardCardAnalyzer(BaseAutocardAnalyzer):
    def analyze(self, session: Session) -> None:
        self._add_dictionaries(session)
        self._add_cards(session)
        self._add_roles(session)
        self._add_fields(session)

    def _add_dictionaries(self, session: Session) -> None:
        for type_id, name in AUTOCARD_CARD_TYPES:
            session.add(AutocardCardTypeORM(id=int(type_id), name=name))
        for item in self.autocard_nature_data.values():
            session.add(AutocardElementTypeORM(id=item['id'], name=item['name']))

    def _add_cards(self, session: Session) -> None:
        # nature=0 的卡牌归入实际存在的中立字典；法术没有攻防或觉醒目标。
        for item in self.autocard_content_data.values():
            spell = card_is_spell(item['type'])
            session.add(
                AutocardORM(
                    id=item['id'],
                    name=item['name'],
                    description=item['card_txt'],
                    level=item['level'],
                    cost=item['cost'],
                    type_id=item['type'],
                    element_type_id=item['nature'] or NEUTRAL_ELEMENT_TYPE_ID,
                    attack=None if spell else item['attack'],
                    health=None if spell else item['health'],
                    is_awakened=bool(item['compose']),
                    awaken_card_id=None if spell else item['compose_to'] or None,
                    is_token=item['type'] in TOKEN_CARD_TYPE_IDS,
                )
            )

    def _add_roles(self, session: Session) -> None:
        for item in self.autocard_role_data.values():
            if item['id'] >= 10000:
                continue
            passive = not bool(item['skill_type'])
            session.add(
                AutocardRoleORM(
                    id=item['id'],
                    name=item['name'],
                    description=item['desc'],
                    health=item['health'],
                    skill_desc=item['skill_txt'],
                    pic_id=item['pic_id'],
                    skill_id=item['skill_id'],
                    is_passive_skill=passive,
                    skill_cost=None if passive else item['skill_cost_num'],
                    skill_game_limit=None if passive else item['skill_game_limit'],
                    skill_round_limit=None if passive else item['skill_round_limit'],
                    element_type_id=item['nature'] or NEUTRAL_ELEMENT_TYPE_ID,
                )
            )

    def _add_fields(self, session: Session) -> None:
        # 第 0 阶段提供场地定义，其余阶段沿用 effectGroup 形成有序效果集合。
        fields = {
            item['effectGroup']: AutocardFieldORM(
                id=item['effectGroup'], name=item['effectName']
            )
            for item in self.autocard_field_buff_data.values()
            if item['stageLevel'] == 0
        }
        for item in self.autocard_field_buff_data.values():
            if field := fields.get(item['effectGroup']):
                field.buffs.append(
                    AutocardFieldBuffORM(
                        field_id=field.id,
                        stage=item['stageLevel'],
                        name=item['effectName'],
                        description=item['effectTxt'],
                        open_turn=item['opTurn'],
                    )
                )
        session.add_all(fields.values())
