from enum import IntEnum
from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.mintmark import (
    AbilityPartORM,
    MintmarkBaseAttrORM,
    MintmarkClassCategoryORM,
    MintmarkExtraAttrORM,
    MintmarkMaxAttrORM,
    MintmarkORM,
    MintmarkTypeORM,
    PetMintmarkLink,
    SkillMintmarkLink,
    SkillPartORM,
    UniversalPartORM,
)
from solaris.analyze.base import BaseDataSourceAnalyzer, DataImportConfig
from solaris.analyze.bulk_sqlite import build_record

if TYPE_CHECKING:
    from seer_config_parser.parsers.mintmark import MintmarkConfig, MintMarkItem

MAX_EQUIPPABLE_MINTMARK_ID = 49999
HURRICANE_SKILL_MINTMARK_ID = 20187


class MintmarkTypeId(IntEnum):
    ABILITY = 0
    SKILL = 1
    UNIVERSAL = 3


MINTMARK_TYPES: tuple[tuple[MintmarkTypeId, str, str], ...] = (
    (MintmarkTypeId.ABILITY, 'ability', '能力刻印'),
    (MintmarkTypeId.SKILL, 'skill', '技能刻印'),
    (MintmarkTypeId.UNIVERSAL, 'universal', '全能刻印'),
)


def _attribute_values(values: list[int]) -> dict[str, int | bool]:
    if len(values) < 6:
        raise ValueError('无效的属性列表')
    return {
        'atk': values[0],
        'def_': values[1],
        'sp_atk': values[2],
        'sp_def': values[3],
        'spd': values[4],
        'hp': values[5],
        'percent': False,
    }


class MintmarkAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(
            unity_paths=('mintmark.json',),
            flash_paths=('config.xml.CountermarkXMLInfo.xml',),
        )

    def analyze(self, session: Session) -> None:
        mintmark_config: 'MintmarkConfig' = self._get_data('unity', 'mintmark.json')
        data = mintmark_config['mint_marks']
        for type_id, name, description in MINTMARK_TYPES:
            session.add(
                MintmarkTypeORM(id=int(type_id), name=name, description=description)
            )
        for item in data['mintmark_class']:
            session.add(
                build_record(
                    session,
                    MintmarkClassCategoryORM,
                    id=item['id'],
                    name=item['class_name'],
                )
            )
        effects = {
            item['ID']: item['Effect']
            for item in self._get_data('flash', 'config.xml.CountermarkXMLInfo.xml')[
                'MintMarks'
            ]['MintMark']
            if 'Effect' in item
        }
        for item in data['mint_mark']:
            # 大、中、小碎片属于道具资源，不生成可装备刻印。
            if item['id'] > MAX_EQUIPPABLE_MINTMARK_ID:
                continue
            session.add(self._create_mintmark(session, item, effects))
            self._add_resource_links(session, item)

    def _create_mintmark(
        self, session: Session, item: 'MintMarkItem', effects: dict[int, int]
    ) -> MintmarkORM:
        mintmark_id = item['id']
        record = build_record(
            session,
            MintmarkORM,
            id=mintmark_id,
            name=item['des'],
            desc=item['effect_des'],
            type_id=item['type'],
            rarity=item['rare'],
        )
        # 三种刻印的专属字段分别持久化，避免把不适用字段填成零或空对象。
        if item['type'] == MintmarkTypeId.ABILITY:
            record.ability_part = build_record(
                session,
                AbilityPartORM,
                id=mintmark_id,
                max_attr_value=build_record(
                    session, MintmarkMaxAttrORM, **_attribute_values(item['arg'])
                ),
            )
        elif item['type'] == MintmarkTypeId.SKILL:
            # 飓风利袭的客户端 Arg 配置错误，该刻印不带增幅参数。
            arg = (
                item['arg'][0]
                if item['arg'] and mintmark_id != HURRICANE_SKILL_MINTMARK_ID
                else None
            )
            record.skill_part = build_record(
                session,
                SkillPartORM,
                id=mintmark_id,
                effect=effects[mintmark_id],
                arg=arg,
            )
        elif item['type'] == MintmarkTypeId.UNIVERSAL:
            record.universal_part = self._create_universal_part(session, item)
        else:
            raise ValueError(f'刻印 {mintmark_id} 的类型无效: {item["type"]}')
        return record

    @staticmethod
    def _create_universal_part(
        session: Session, item: 'MintMarkItem'
    ) -> UniversalPartORM:
        return build_record(
            session,
            UniversalPartORM,
            id=item['id'],
            mintmark_class_id=item['mintmark_class'] or None,
            connect_id=item['connect'] or None,
            is_hidden=item['hide'] == 1,
            base_attr_value=build_record(
                session,
                MintmarkBaseAttrORM,
                **_attribute_values(item['base_attri_value']),
            ),
            max_attr_value=build_record(
                session,
                MintmarkMaxAttrORM,
                **_attribute_values(item['max_attri_value']),
            ),
            extra_attr_value=build_record(
                session,
                MintmarkExtraAttrORM,
                **_attribute_values(item['extra_attri_value']),
            )
            if item['extra_attri_value']
            else None,
        )

    @staticmethod
    def _add_resource_links(session: Session, item: 'MintMarkItem') -> None:
        for pet_id in dict.fromkeys(item['monster_id'] or []):
            session.add(
                build_record(
                    session, PetMintmarkLink, pet_id=pet_id, mintmark_id=item['id']
                )
            )
        for skill_id in dict.fromkeys(item['move_id'] or []):
            session.add(
                build_record(
                    session,
                    SkillMintmarkLink,
                    skill_id=skill_id,
                    mintmark_id=item['id'],
                )
            )
