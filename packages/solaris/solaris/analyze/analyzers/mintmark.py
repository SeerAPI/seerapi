from typing import TYPE_CHECKING

from sqlmodel import Session

from seerapi_models.common import SixAttributes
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

if TYPE_CHECKING:
    from seer_config_parser.parsers.mintmark import MintmarkConfig, MintMarkItem

MAX_EQUIPPABLE_MINTMARK_ID = 49999
HURRICANE_SKILL_MINTMARK_ID = 20187


def _attribute_values(values: list[int]) -> dict:
    return SixAttributes.from_list(values).model_dump(exclude={'total'})


class MintmarkAnalyzer(BaseDataSourceAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return DataImportConfig(
            unity_paths=('mintmark.json',),
            flash_paths=('config.xml.CountermarkXMLInfo.xml',),
            patch_paths=('mintmark_type.json',),
        )

    def analyze(self, session: Session) -> None:
        mintmark_config: 'MintmarkConfig' = self._get_data('unity', 'mintmark.json')
        data = mintmark_config['mint_marks']
        for item in self._get_data('patch', 'mintmark_type.json').values():
            session.add(MintmarkTypeORM.model_validate(item))
        for item in data['mintmark_class']:
            session.add(
                MintmarkClassCategoryORM(id=item['id'], name=item['class_name'])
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
            session.add(self._create_mintmark(item, effects))
            self._add_resource_links(session, item)

    def _create_mintmark(
        self, item: 'MintMarkItem', effects: dict[int, int]
    ) -> MintmarkORM:
        mintmark_id = item['id']
        record = MintmarkORM(
            id=mintmark_id,
            name=item['des'],
            desc=item['effect_des'],
            type_id=item['type'],
            rarity=item['rare'],
        )
        # 三种刻印的专属字段分别持久化，避免把不适用字段填成零或空对象。
        if item['type'] == 0:
            record.ability_part = AbilityPartORM(
                mintmark_id=mintmark_id,
                max_attr_value=MintmarkMaxAttrORM(**_attribute_values(item['arg'])),
            )
        elif item['type'] == 1:
            # 飓风利袭的客户端 Arg 配置错误，该刻印不带增幅参数。
            arg = (
                item['arg'][0]
                if item['arg'] and mintmark_id != HURRICANE_SKILL_MINTMARK_ID
                else None
            )
            record.skill_part = SkillPartORM(
                mintmark_id=mintmark_id, effect=effects[mintmark_id], arg=arg
            )
        elif item['type'] == 3:
            record.universal_part = self._create_universal_part(item)
        else:
            raise ValueError(f'刻印 {mintmark_id} 的类型无效: {item["type"]}')
        return record

    @staticmethod
    def _create_universal_part(item: 'MintMarkItem') -> UniversalPartORM:
        return UniversalPartORM(
            mintmark_id=item['id'],
            mintmark_class_id=item['mintmark_class'] or None,
            connect_id=item['connect'] or None,
            is_hidden=item['hide'] == 1,
            base_attr_value=MintmarkBaseAttrORM(
                **_attribute_values(item['base_attri_value'])
            ),
            max_attr_value=MintmarkMaxAttrORM(
                **_attribute_values(item['max_attri_value'])
            ),
            extra_attr_value=MintmarkExtraAttrORM(
                **_attribute_values(item['extra_attri_value'])
            )
            if item['extra_attri_value']
            else None,
        )

    @staticmethod
    def _add_resource_links(session: Session, item: 'MintMarkItem') -> None:
        for pet_id in dict.fromkeys(item['monster_id'] or []):
            session.add(PetMintmarkLink(pet_id=pet_id, mintmark_id=item['id']))
        for skill_id in dict.fromkeys(item['move_id'] or []):
            session.add(SkillMintmarkLink(skill_id=skill_id, mintmark_id=item['id']))
