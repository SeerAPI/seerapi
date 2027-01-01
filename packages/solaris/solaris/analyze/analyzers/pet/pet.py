from collections import defaultdict
from enum import IntEnum
from typing import TYPE_CHECKING, Any

from sqlmodel import Session

from seerapi_models.common import SixAttributes
from seerapi_models.pet.pet import (
    BaseStatORM,
    DiyStatsRangeORM,
    PetClassORM,
    PetGenderORM,
    PetMountTypeORM,
    PetORM,
    PetVipBuffORM,
    SkillInPetORM,
    YieldingEvORM,
)
from solaris.analyze.base import DataImportConfig
from solaris.analyze.bulk_sqlite import build_record
from solaris.utils import get_nested_value, split_string_arg

from ._general import BasePetAnalyzer

if TYPE_CHECKING:
    from seer_config_parser.parsers.pet_compositio import PetCompositioConfig
    from seer_config_parser.parsers.pvp_ban import PvpBanConfig
    from seer_config_parser.parsers.pvp_ban_expert import PvpBanExpertConfig
    from seer_config_parser.parsers.pvp_cost_mode_cost import PvpCostModeCostConfig
    from seer_config_parser.parsers.pvp_vote import PvpVoteConfig


class PetGenderId(IntEnum):
    GENDERLESS = 0
    MALE = 1
    FEMALE = 2


PET_GENDERS: tuple[tuple[PetGenderId, str, str], ...] = (
    (PetGenderId.GENDERLESS, 'genderless', '无性别'),
    (PetGenderId.MALE, 'male', '雄性'),
    (PetGenderId.FEMALE, 'female', '雌性'),
)


class PetVipBuffId(IntEnum):
    NONE = 0
    SHINE = 1
    DARK = 2


PET_VIP_BUFFS: tuple[tuple[PetVipBuffId, str, str], ...] = (
    (PetVipBuffId.NONE, 'none', '无VIP加成'),
    (PetVipBuffId.SHINE, 'shine', '闪光加成'),
    (PetVipBuffId.DARK, 'dark', '暗黑加成'),
)


class PetMountTypeId(IntEnum):
    NONE = 0
    RIDE = 1
    FLY = 2


PET_MOUNT_TYPES: tuple[tuple[PetMountTypeId, str, str], ...] = (
    (PetMountTypeId.NONE, 'none', '不支持坐骑'),
    (PetMountTypeId.RIDE, 'ride', '骑乘'),
    (PetMountTypeId.FLY, 'fly', '飞行'),
)


def _parse_hp_first_six_attrs(value: str | int) -> tuple[int, int, int, int, int, int]:
    """解析以体力开头的六维数值，返回 (atk, def_, sp_atk, sp_def, spd, hp)。"""
    if isinstance(value, str):
        parts = (
            list(value) if len(value) <= 6 and ' ' not in value else value.split(' ')
        )
        if len(parts) < 6:
            raise ValueError('无效的属性字符串')
        hp, atk, def_, sp_atk, sp_def, spd = (int(p) for p in parts[:6])
        return atk, def_, sp_atk, sp_def, spd, hp
    digits = [int(s) for s in str(value).rjust(6, '0')]
    hp, atk, def_, sp_atk, sp_def, spd = digits[:6]
    return atk, def_, sp_atk, sp_def, spd, hp


def parse_yielding_ev(value: str | int) -> SixAttributes:
    atk, def_, sp_atk, sp_def, spd, hp = _parse_hp_first_six_attrs(value)
    return SixAttributes(
        atk=atk, def_=def_, sp_atk=sp_atk, sp_def=sp_def, spd=spd, hp=hp
    )


def _deduplicate_pet_skills_by_id(skills: list[SkillInPetORM]) -> list[SkillInPetORM]:
    # 同一技能出现在多个学习列表时，保留先解析的学习方式和附加标记。
    unique: dict[int, SkillInPetORM] = {}
    for skill in skills:
        unique.setdefault(skill.skill_id, skill)
    return list(unique.values())


class PetAnalyzer(BasePetAnalyzer):
    @classmethod
    def get_data_import_config(cls) -> DataImportConfig:
        return super().get_data_import_config() + DataImportConfig(
            unity_paths=(
                'pvpCostMode_cost.json',
                'pvp_vote.json',
                'petCompositio.json',
            ),
        )

    def analyze(self, session: Session) -> None:
        self._add_dictionaries(session)
        classes: dict[int, PetClassORM] = {}
        class_counts: dict[int, int] = defaultdict(int)
        memberships = self._collect_peak_memberships()
        forms = self._collect_pet_forms()
        for pet_id, item in self.pet_origin_data.items():
            pet = self._create_pet(
                session,
                pet_id,
                item,
                memberships.get(pet_id, {}),
                forms.get(pet_id),
            )
            if pet.pet_class_id is not None:
                if pet.pet_class_id not in classes:
                    classes[pet.pet_class_id] = self._create_pet_class(
                        session, pet.pet_class_id, item, pet.vipbuff_id
                    )
                # 同一族系的出场顺序就是进化顺序，不能按名称或资源 ID 重排。
                pet.evolution_chain_index = class_counts[pet.pet_class_id]
                class_counts[pet.pet_class_id] += 1
            session.add(pet)
        session.add_all(classes.values())

    def get_skill_activation_item(self, skill_id: int, pet_id: int) -> int | None:
        item = self.skill_activation_data.get((pet_id, skill_id))
        return item['item'] if item else None

    def extract_skills_from_list(
        self,
        pet_id: int,
        skills_data: list | dict | None,
        *,
        is_special: bool = False,
        is_advanced: bool = False,
        is_fifth: bool = False,
        session: Session | None = None,
    ) -> list[SkillInPetORM]:
        if not skills_data:
            return []
        if isinstance(skills_data, dict):
            skills_data = [skills_data]
        if session is not None:
            return [
                build_record(
                    session,
                    SkillInPetORM,
                    pet_id=pet_id,
                    skill_id=item['id'],
                    learning_level=item.get('learning_lv'),
                    is_special=is_special,
                    is_advanced=is_advanced,
                    is_fifth=is_fifth,
                    skill_activation_item_id=self.get_skill_activation_item(
                        item['id'], pet_id
                    ),
                )
                for item in skills_data
            ]
        return [
            SkillInPetORM(
                pet_id=pet_id,
                skill_id=item['id'],
                learning_level=item.get('learning_lv'),
                is_special=is_special,
                is_advanced=is_advanced,
                is_fifth=is_fifth,
                skill_activation_item_id=self.get_skill_activation_item(
                    item['id'], pet_id
                ),
            )
            for item in skills_data
        ]

    def _create_skill_links(
        self, session: Session, pet_id: int, item: dict[str, Any]
    ) -> list[SkillInPetORM]:
        skills: list[SkillInPetORM] = []
        moves = item.get('learnable_moves') or item.get('move') or {}
        for field, flags in (
            ('move', {}),
            ('sp_move', {'is_special': True}),
            ('adv_move', {'is_advanced': True}),
        ):
            skills.extend(
                self.extract_skills_from_list(
                    pet_id, moves.get(field), session=session, **flags
                )
            )
        skills.extend(
            self.extract_skills_from_list(
                pet_id,
                get_nested_value(item, 'extra_moves.move'),
                is_fifth=True,
                session=session,
            )
        )
        # 特训第五技能与神谕第五技能共用源字段，需要用觉醒配置区分。
        for move in get_nested_value(item, 'sp_extra_moves.move') or []:
            advanced = move['id'] in self.pet_advanced_skill_set
            skills.extend(
                self.extract_skills_from_list(
                    pet_id,
                    move,
                    is_fifth=True,
                    is_advanced=advanced,
                    is_special=not advanced,
                    session=session,
                )
            )
        skills.extend(
            self.extract_skills_from_list(
                pet_id,
                get_nested_value(item, 'show_extra_moves.move'),
                is_fifth=True,
                is_special=True,
                session=session,
            )
        )
        return _deduplicate_pet_skills_by_id(skills)

    def _collect_peak_memberships(self) -> dict[int, dict[str, int]]:
        memberships: dict[int, dict[str, int]] = defaultdict(dict)
        pvp_ban_config: 'PvpBanConfig' = self._get_data('unity', 'pvp_ban.json')
        pools = pvp_ban_config['data']
        # 源配置用内部编号关联投票表，数据库的分池 ID 则使用 quantity。
        counts = {item['id']: item['quantity'] for item in pools}
        for pool in pools:
            for pet_id in pool['name']:
                memberships[pet_id]['peak_pool_id'] = pool['quantity']
        pvp_ban_expert_config: 'PvpBanExpertConfig' = self._get_data(
            'unity', 'pvp_ban_expert.json'
        )
        for pool in pvp_ban_expert_config['data']:
            for pet_id in split_string_arg(
                pool['name'], split_char=';', handle_float=False
            ):
                memberships[pet_id]['peak_expert_pool_id'] = pool['quantity']
        pvp_vote_config: 'PvpVoteConfig' = self._get_data('unity', 'pvp_vote.json')
        for pool in pvp_vote_config['data']:
            if pool['id'] not in counts:
                continue
            for pet_id in split_string_arg(
                pool['name'], split_char=';', handle_float=False
            ):
                memberships[pet_id]['peak_pool_vote_id'] = counts[pool['id']]
        pvp_cost_config: 'PvpCostModeCostConfig' = self._get_data(
            'unity', 'pvpCostMode_cost.json'
        )
        for pool in pvp_cost_config['item']:
            if not pool['cost']:
                continue
            for pet_id in filter(None, pool['pet'].split(';')):
                memberships[int(pet_id)]['peak_cost_pool_id'] = pool['cost']
        return memberships

    def _collect_pet_forms(self) -> dict[int, tuple[int, int]]:
        """解析多形态归属表（Unity petCompositio.json），返回 {pet_id: (main_form_id, form_index)}。"""
        config: 'PetCompositioConfig' = self._get_data('unity', 'petCompositio.json')
        forms: dict[int, tuple[int, int]] = {}
        for item in sorted(config['data'], key=lambda entry: entry['id']):
            main_form_id = item['id']
            pet_ids = list(dict.fromkeys(item['allpet']))
            if not pet_ids:
                raise ValueError(f'多形态组 {main_form_id} 的 allpet 为空')
            if main_form_id not in pet_ids:
                raise ValueError(
                    f'多形态组 {main_form_id} 的 allpet={pet_ids} 不包含主形态自身'
                )
            for index, pet_id in enumerate(pet_ids):
                if pet_id in forms:
                    raise ValueError(
                        f'精灵 {pet_id} 同时出现在多个多形态组中：'
                        f'{forms[pet_id][0]} 与 {main_form_id}'
                    )
                forms[pet_id] = (main_form_id, index)
        return forms

    def _add_dictionaries(self, session: Session) -> None:
        for gender_id, name, description in PET_GENDERS:
            session.add(
                PetGenderORM(id=int(gender_id), name=name, description=description)
            )
        for vip_buff_id, name, description in PET_VIP_BUFFS:
            session.add(
                PetVipBuffORM(id=int(vip_buff_id), name=name, description=description)
            )
        for mount_type_id, name, description in PET_MOUNT_TYPES:
            session.add(
                PetMountTypeORM(
                    id=int(mount_type_id), name=name, description=description
                )
            )

    def _create_pet(
        self,
        session: Session,
        pet_id: int,
        item: dict[str, Any],
        membership: dict[str, int],
        form_info: tuple[int, int] | None,
    ) -> PetORM:
        atk, def_, sp_atk, sp_def, spd, hp = _parse_hp_first_six_attrs(
            item['YieldingEV']
        )
        return build_record(
            session,
            PetORM,
            id=pet_id,
            name=item['def_name'],
            type_id=item['type'],
            gender_id=self._resolve_gender_id(item),
            vipbuff_id=self._resolve_vip_buff_id(item),
            mount_type_id=self._resolve_mount_type_id(item),
            pet_class_id=item.get('pet_class') or None,
            evolution_chain_index=0,
            evolving_lv=item.get('evolving_lv'),
            yielding_exp=item['YieldingExp'],
            catch_rate=item['CatchRate'],
            releaseable=not bool(item.get('free_forbidden')),
            fusion_master=bool(item.get('FuseMaster')),
            fusion_sub=bool(item.get('FuseSub')),
            has_resistance=bool(item.get('Resist')),
            resource_id=item.get('real_id') or pet_id,
            enemy_resource_id=self.pet_left_and_right_data.get(pet_id),
            base_stats_id=pet_id,
            base_stats=self._create_base_stats(session, pet_id, item),
            yielding_ev_id=pet_id,
            yielding_ev=build_record(
                session,
                YieldingEvORM,
                id=pet_id,
                atk=atk,
                def_=def_,
                sp_atk=sp_atk,
                sp_def=sp_def,
                spd=spd,
                hp=hp,
                percent=False,
            ),
            diy_stats=self._create_diy_stats(session, pet_id, item),
            skill_links=self._create_skill_links(session, pet_id, item),
            peak_pool_id=membership.get('peak_pool_id'),
            peak_expert_pool_id=membership.get('peak_expert_pool_id'),
            peak_pool_vote_id=membership.get('peak_pool_vote_id'),
            peak_cost_pool_id=membership.get('peak_cost_pool_id'),
            main_form_id=form_info[0] if form_info is not None else None,
            form_index=form_info[1] if form_info is not None else None,
        )

    @staticmethod
    def _resolve_gender_id(item: dict[str, Any]) -> int:
        gender_id = item.get('gender', PetGenderId.GENDERLESS)
        # 客户端额外性别标记没有对应字典，沿用无性别分类。
        return (
            int(PetGenderId.GENDERLESS) if gender_id > PetGenderId.FEMALE else gender_id
        )

    @staticmethod
    def _resolve_vip_buff_id(item: dict[str, Any]) -> int:
        vip_buff_id = int(item.get('VipBtlAdj', PetVipBuffId.NONE))
        if vip_buff_id not in (
            PetVipBuffId.NONE,
            PetVipBuffId.SHINE,
            PetVipBuffId.DARK,
        ):
            raise ValueError(f'Unknown VIP buff ID: {vip_buff_id}')
        return vip_buff_id

    @staticmethod
    def _resolve_mount_type_id(item: dict[str, Any]) -> int:
        if item.get('is_ride_pet'):
            return int(PetMountTypeId.RIDE)
        if item.get('is_fly_pet'):
            return int(PetMountTypeId.FLY)
        return int(PetMountTypeId.NONE)

    @staticmethod
    def _create_pet_class(
        session: Session, class_id: int, item: dict[str, Any], vip_buff_id: int
    ) -> PetClassORM:
        return build_record(
            session,
            PetClassORM,
            id=class_id,
            is_rare_pet=bool(item.get('IsRareMon')),
            is_variant_pet=bool(item.get('IsAbilityMon')),
            is_breeding_pet=bool(item.get('BreedingMon')),
            is_fusion_pet=bool(item.get('IsFuseMon')),
            is_shine_pet=vip_buff_id == PetVipBuffId.SHINE,
            is_dark_pet=vip_buff_id == PetVipBuffId.DARK,
        )

    @staticmethod
    def _create_base_stats(
        session: Session, pet_id: int, item: dict[str, Any]
    ) -> BaseStatORM:
        return build_record(
            session,
            BaseStatORM,
            id=pet_id,
            hp=item['hp'],
            atk=item['atk'],
            def_=item['def'],
            sp_atk=item['sp_atk'],
            sp_def=item['sp_def'],
            spd=item['spd'],
        )

    @staticmethod
    def _create_diy_stats(
        session: Session, pet_id: int, item: dict[str, Any]
    ) -> DiyStatsRangeORM | None:
        if not item.get('DiyRaceMin') or not item.get('DiyRaceMax'):
            return None
        mn_atk, mn_def, mn_sp_atk, mn_sp_def, mn_spd, mn_hp = _parse_hp_first_six_attrs(
            item['DiyRaceMin']
        )
        mx_atk, mx_def, mx_sp_atk, mx_sp_def, mx_spd, mx_hp = _parse_hp_first_six_attrs(
            item['DiyRaceMax']
        )
        return build_record(
            session,
            DiyStatsRangeORM,
            id=pet_id,
            atk_min=mn_atk,
            def_min=mn_def,
            sp_atk_min=mn_sp_atk,
            sp_def_min=mn_sp_def,
            spd_min=mn_spd,
            hp_min=mn_hp,
            atk_max=mx_atk,
            def_max=mx_def,
            sp_atk_max=mx_sp_atk,
            sp_def_max=mx_sp_def,
            spd_max=mx_spd,
            hp_max=mx_hp,
        )
