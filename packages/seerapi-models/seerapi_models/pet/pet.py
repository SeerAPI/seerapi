from typing import TYPE_CHECKING, ClassVar, Optional

from sqlmodel import Field, Relationship, SQLModel

from seerapi_assets import routes as asset_routes
from seerapi_models.build_model import BaseResModel
from seerapi_models.common import ResourceRef, SixAttributes, SixAttributesORMBase
from seerapi_models.core.api import BaseAPIResource, ResourceGroup
from seerapi_models.core.assets import AssetPathField

if TYPE_CHECKING:
    from seerapi_models.element_type import TypeCombination, TypeCombinationORM
    from seerapi_models.glossary import GlossaryEntryORM
    from seerapi_models.items import (
        Factor,
        FactorORM,
        SkillActivationItem,
        SkillActivationItemORM,
        SuitBonusORM,
    )
    from seerapi_models.mintmark import MintmarkORM
    from seerapi_models.peak.peak_cost import PeakCostPool, PeakCostPoolORM
    from seerapi_models.peak.peak_pool import (
        PeakExpertPool,
        PeakExpertPoolORM,
        PeakPool,
        PeakPoolORM,
        PeakPoolVoteORM,
    )
    from seerapi_models.skill import Skill, SkillORM

    from . import (
        PetAdvance,
        PetAdvanceORM,
        PetArchiveStoryEntry,
        PetArchiveStoryEntryORM,
        PetEncyclopediaEntry,
        PetEncyclopediaEntryORM,
        PetPartner,
        PetPartnerMemberORM,
        PetSkinORM,
        Soulmark,
        SoulmarkORM,
    )


class PetGender(BaseResModel):
    """精灵 API 中内嵌的性别信息。"""

    id: int = Field(primary_key=True, description='性别编号：0=无性别，1=雄性，2=雌性')
    icon_path: str | None = AssetPathField(
        template=asset_routes.PET_GENDER.template(),
        description='精灵性别图标相对路径',
    )

    name: str = Field(description='性别名称')
    description: str = Field(description='性别说明')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_gender'


class PetGenderORM(PetGender, table=True):
    pass


class PetVipBuff(BaseResModel):
    """精灵 API 中内嵌的 VIP 加成类型。"""

    id: int = Field(
        primary_key=True,
        description='VIP 加成类型编号：0=无加成，1=闪光加成，2=暗黑加成',
    )
    name: str = Field(description='VIP加成类型名称')
    description: str = Field(description='VIP加成类型说明')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_vipbuff'


class PetVipBuffORM(PetVipBuff, table=True):
    pass


class PetMountType(BaseResModel):
    """精灵 API 中内嵌的骑乘类型。"""

    id: int = Field(
        primary_key=True,
        description='骑乘类型编号，由 SeerAPI 合并源配置标记生成（游戏内不存在）：0=不支持坐骑，1=骑乘，2=飞行',
    )
    name: str = Field(description='骑乘类型名称')
    description: str = Field(description='骑乘类型说明')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_mount_type'


class PetMountTypeORM(PetMountType, table=True):
    pass


class BaseStatORM(SixAttributesORMBase, table=True):
    __tablename__: ClassVar[str] = 'pet_base_stats'  # pyright: ignore

    id: int | None = Field(
        default=None,
        primary_key=True,
        foreign_key='pet.id',
    )
    pet: 'PetORM' = Relationship(
        back_populates='base_stats',
        sa_relationship_kwargs={
            'foreign_keys': '[PetORM.base_stats_id]',
            'uselist': False,
        },
    )


class YieldingEvORM(SixAttributesORMBase, table=True):
    __tablename__: ClassVar[str] = 'pet_yielding_ev'  # pyright: ignore

    id: int | None = Field(default=None, primary_key=True, foreign_key='pet.id')
    pet: 'PetORM' = Relationship(
        back_populates='yielding_ev',
        sa_relationship_kwargs={
            'foreign_keys': '[PetORM.yielding_ev_id]',
            'uselist': False,
        },
    )


class DiyStatsRangeORM(BaseResModel, table=True):
    id: int = Field(default=None, primary_key=True, foreign_key='pet.id')
    pet: 'PetORM' = Relationship(
        back_populates='diy_stats',
        sa_relationship_kwargs={
            'foreign_keys': '[PetORM.diy_stats_id]',
            'uselist': False,
        },
    )
    atk_min: int = Field(description='精灵自定义种族值攻击最小值')
    def_min: int = Field(description='精灵自定义种族值防御最小值')
    sp_atk_min: int = Field(description='精灵自定义种族值特攻最小值')
    sp_def_min: int = Field(description='精灵自定义种族值特防最小值')
    spd_min: int = Field(description='精灵自定义种族值速度最小值')
    hp_min: int = Field(description='精灵自定义种族值体力最小值')
    atk_max: int = Field(description='精灵自定义种族值攻击最大值')
    def_max: int = Field(description='精灵自定义种族值防御最大值')
    sp_atk_max: int = Field(description='精灵自定义种族值特攻最大值')
    sp_def_max: int = Field(description='精灵自定义种族值特防最大值')
    spd_max: int = Field(description='精灵自定义种族值速度最大值')
    hp_max: int = Field(description='精灵自定义种族值体力最大值')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_diy_stats_range'


class DiyStatsRange(SQLModel):
    """圣光精灵王等精灵可自定义种族值的最小值与最大值范围。（该模型所属系统已经废弃）"""

    min: SixAttributes = Field(description='精灵自定义种族值最小值')
    max: SixAttributes = Field(description='精灵自定义种族值最大值')


class SkillInPetBase(SQLModel):
    __tablename__: ClassVar[str] = 'skill_in_pet'  # pyright: ignore

    learning_level: int | None = Field(
        default=None,
        description='技能的学习等级，当该技能无法通过升级获得时，该字段为null',
    )
    is_special: bool = Field(default=False, description='是否是特训技能')
    is_advanced: bool = Field(default=False, description='是否是神谕觉醒技能')
    is_fifth: bool = Field(default=False, description='是否是第五技能')


class SkillInPet(SkillInPetBase):
    """精灵技能表中的单条可学习技能记录，包含学习等级、技能类型标记及激活道具信息。"""

    skill: ResourceRef['Skill'] = Field(description='技能资源')
    skill_activation_item: ResourceRef['SkillActivationItem'] | None = Field(
        default=None, description='学习该技能需要的激活道具，无需道具激活时为 null'
    )


class SkillInPetORM(SkillInPetBase, table=True):
    skill_id: int = Field(primary_key=True, foreign_key='skill.id')
    skill: 'SkillORM' = Relationship(back_populates='pet_links')
    pet_id: int = Field(primary_key=True, foreign_key='pet.id')
    pet: 'PetORM' = Relationship(back_populates='skill_links')
    skill_activation_item_id: int | None = Field(
        default=None,
        foreign_key='skill_activation_item.id',
    )
    skill_activation_item: Optional['SkillActivationItemORM'] = Relationship(
        back_populates='skill_links',
        sa_relationship_kwargs={
            'primaryjoin': 'SkillInPetORM.skill_activation_item_id == SkillActivationItemORM.id',
        },
    )


class PetBase(BaseResModel):
    id: int = Field(
        primary_key=True,
        description='精灵ID（游戏内精灵编号）；注意该字段不等同于素材资源编号，拼接头像/立绘路径请使用 resource_id',
    )
    head_path: str | None = AssetPathField(
        template=asset_routes.PET_HEAD.template(id='{resource_id}'),
        description='精灵头像相对路径',
    )

    body_path: str | None = AssetPathField(
        template=asset_routes.PET_BODY.template(id='{resource_id}'),
        description='精灵立绘相对路径',
    )

    swf_head_path: str | None = AssetPathField(
        template='resource/pet/head/{resource_id}.swf',
        platform='flash',
        description='精灵头像 SWF 相对路径',
    )

    swf_body_path: str | None = AssetPathField(
        template='resource/fightResource/pet/swf/{resource_id}.swf',
        platform='flash',
        description='精灵立绘 SWF 相对路径',
    )

    swf_follow_path: str | None = AssetPathField(
        template='resource/groupFightResource/pet/swf/{resource_id}.swf',
        platform='flash',
        description='精灵跟随动画 SWF 相对路径',
    )

    name: str = Field(description='精灵名称')
    # 精灵基础信息
    yielding_exp: int = Field(description='击败精灵可获得的经验值')
    catch_rate: int = Field(
        description='精灵基础捕捉率数值（源配置 CatchRate，数值越高越容易捕捉）'
    )
    evolving_lv: int | None = Field(
        default=None, description='精灵进化等级，当精灵无法再通过等级进化时为 null'
    )
    evolution_chain_index: int = Field(
        description='该精灵在进化链中的位置，由 SeerAPI 按同族精灵顺序推算得出，从 0 开始；无进化链时为 0'
    )
    # 其他
    releaseable: bool = Field(description='精灵是否可放生')
    fusion_master: bool = Field(description='精灵是否可作为融合精灵的主宠')
    fusion_sub: bool = Field(description='精灵是否可作为融合精灵的副宠')
    has_resistance: bool = Field(description='精灵是否可获得抗性')

    resource_id: int = Field(description='精灵资源ID')
    enemy_resource_id: int | None = Field(
        default=None,
        description='该精灵在对手侧时使用的素材资源编号，仅少数精灵存在，无独立对手侧素材时为 null',
    )

    @classmethod
    def resource_name(cls) -> str:
        return 'pet'


class Pet(
    PetBase,
    BaseAPIResource,
    summary='精灵',
    group=ResourceGroup.PET,
):
    """精灵基础数据资源，包含种族值、属性、学习力、技能表、魂印、觉醒、巅峰池、多形态关联及立绘/头像相对路径。

    如需按资源编号自行拼接图像或 SWF 素材路径，请使用 `resource_id`（而非 `id`）。
    """

    type: ResourceRef['TypeCombination'] = Field(description='精灵属性')
    base_stats: SixAttributes = Field(description='精灵种族值')
    pet_class: ResourceRef['PetClass'] | None = Field(
        default=None,
        description='精灵进化链类别，同一进化链中的精灵属于同一类；未归入任何进化链时为 null',
    )
    yielding_ev: SixAttributes = Field(description='击败精灵可获得的学习力')
    diy_stats: DiyStatsRange | None = Field(
        default=None,
        description='精灵自定义种族值范围，仅在合体精灵王等支持自定义的精灵上有效，否则为 null',
    )
    skills: list['SkillInPet'] = Field(description='精灵可学习的技能')
    soulmarks: list[ResourceRef['Soulmark']] | None = Field(
        default=None, description='精灵可持有的魂印列表，无可用魂印时为 null'
    )
    gender: PetGender = Field(description='精灵性别')
    vipbuff: PetVipBuff | None = Field(
        description='精灵 VIP 加成类型，无 VIP 加成时为 null'
    )
    mount_type: PetMountType | None = Field(
        description='精灵骑乘类型，不能骑乘时为 null'
    )
    # 其他数据
    factors: list[ResourceRef['Factor']] | None = Field(
        default=None, description='精灵对应的因子列表，无对应因子时为 null'
    )
    encyclopedia_entry: ResourceRef['PetEncyclopediaEntry'] | None = Field(
        default=None, description='精灵图鉴条目，无图鉴记录时为 null'
    )
    archive_story_entry: ResourceRef['PetArchiveStoryEntry'] | None = Field(
        default=None, description='精灵档案故事条目，无故事记录时为 null'
    )
    peak_pool: ResourceRef['PeakPool'] | None = Field(
        default=None,
        description='精灵所属巅峰竞技/狂野模式限制池，未进入限制池时为 null',
    )
    peak_expert_pool: ResourceRef['PeakExpertPool'] | None = Field(
        default=None,
        description='精灵所属巅峰专家模式限制池，未进入专家限制池时为 null',
    )
    peak_pool_vote_id: int | None = Field(
        default=None, description='精灵所属巅峰池票选ID', exclude=True
    )
    peak_cost_pool: ResourceRef['PeakCostPool'] | None = Field(
        default=None,
        description='精灵所属巅峰大师模式 Cost 池，未进入任何 Cost 池时为 null',
    )
    advance: ResourceRef['PetAdvance'] | None = Field(
        default=None, description='精灵神谕觉醒信息，未开放神谕觉醒时为 null'
    )
    partner: ResourceRef['PetPartner'] | None = Field(
        default=None,
        description='精灵所属契约/王联伙伴组合，未加入伙伴系统时为 null',
    )
    main_form: ResourceRef['Pet'] | None = Field(
        default=None,
        description='所属多形态组的主形态精灵，多形态精灵的主形态自身也指向自己；单形态精灵为 null',
    )
    forms: list[ResourceRef['Pet']] = Field(
        description='所属多形态组内的全部精灵列表；单形态精灵为空列表',
    )


class PetORM(PetBase, table=True):
    gender_id: int = Field(foreign_key='pet_gender.id', index=True)
    gender: PetGenderORM = Relationship(sa_relationship_kwargs={'lazy': 'joined'})
    vipbuff_id: int = Field(
        default=0,
        foreign_key='pet_vipbuff.id',
        index=True,
        description='VIP加成类型编号，0表示无加成',
    )
    vipbuff: PetVipBuffORM = Relationship(sa_relationship_kwargs={'lazy': 'joined'})
    mount_type_id: int = Field(
        default=0,
        foreign_key='pet_mount_type.id',
        index=True,
        description='骑乘类型编号，0表示不能骑乘',
    )
    mount_type: PetMountTypeORM = Relationship(
        sa_relationship_kwargs={'lazy': 'joined'},
    )

    type_id: int = Field(foreign_key='element_type_combination.id')
    type: 'TypeCombinationORM' = Relationship(
        back_populates='pets',
    )
    pet_class_id: int | None = Field(default=None, foreign_key='pet_class.id')
    pet_class: Optional['PetClassORM'] = Relationship(
        back_populates='evolution_chain',
    )
    base_stats_id: int = Field(foreign_key='pet_base_stats.id')
    base_stats: BaseStatORM = Relationship(
        back_populates='pet',
        sa_relationship_kwargs={
            'foreign_keys': '[PetORM.base_stats_id]',
        },
    )
    yielding_ev_id: int = Field(foreign_key='pet_yielding_ev.id')
    yielding_ev: YieldingEvORM = Relationship(
        back_populates='pet',
        sa_relationship_kwargs={
            'foreign_keys': '[PetORM.yielding_ev_id]',
        },
    )
    # 技能，魂印
    skill_links: list['SkillInPetORM'] = Relationship(
        back_populates='pet',
        sa_relationship_kwargs={
            'order_by': '[SkillInPetORM.skill_id, SkillInPetORM.pet_id]',
        },
    )
    soulmarks: list['SoulmarkORM'] = Relationship(
        back_populates='pets',
        sa_relationship_kwargs={
            'secondary': 'petsoulmarklink',
            'order_by': 'SoulmarkORM.id',
        },
    )
    # 因子相关
    factors: list['FactorORM'] = Relationship(
        back_populates='pet',
        sa_relationship_kwargs={
            'foreign_keys': '[FactorORM.pet_id]',
            'order_by': 'FactorORM.id',
        },
    )
    required_by_factors: list['FactorORM'] = Relationship(
        back_populates='need_pet',
        sa_relationship_kwargs={
            'foreign_keys': '[FactorORM.need_pet_id]',
        },
    )
    diy_stats_id: int | None = Field(default=None, foreign_key='pet_diy_stats_range.id')
    diy_stats: Optional['DiyStatsRangeORM'] = Relationship(
        back_populates='pet',
        sa_relationship_kwargs={
            'foreign_keys': '[PetORM.diy_stats_id]',
        },
    )
    exclusive_mintmarks: list['MintmarkORM'] = Relationship(
        back_populates='pets',
        sa_relationship_kwargs={
            'secondary': 'petmintmarklink',
        },
    )
    exclusive_suit_bonuses: list['SuitBonusORM'] = Relationship(
        back_populates='effective_pets',
        sa_relationship_kwargs={
            'secondary': 'petsuitlink',
        },
    )
    skins: list['PetSkinORM'] = Relationship(
        back_populates='pet',
        sa_relationship_kwargs={
            'primaryjoin': 'PetORM.id == PetSkinORM.pet_id',
        },
    )
    encyclopedia: Optional['PetEncyclopediaEntryORM'] = Relationship(
        back_populates='pet',
        sa_relationship_kwargs={
            'primaryjoin': 'PetORM.id == PetEncyclopediaEntryORM.id',
        },
    )
    archive_story: Optional['PetArchiveStoryEntryORM'] = Relationship(
        back_populates='pet',
        sa_relationship_kwargs={
            'primaryjoin': 'PetORM.id == PetArchiveStoryEntryORM.pet_id',
        },
    )
    peak_pool_id: int | None = Field(default=None, foreign_key='peak_pool.id')
    peak_pool: Optional['PeakPoolORM'] = Relationship(back_populates='pets')
    peak_expert_pool_id: int | None = Field(
        default=None, foreign_key='peak_expert_pool.id'
    )
    peak_expert_pool: Optional['PeakExpertPoolORM'] = Relationship(
        back_populates='pets'
    )
    peak_pool_vote_id: int | None = Field(default=None, foreign_key='peak_pool_vote.id')
    peak_pool_vote: Optional['PeakPoolVoteORM'] = Relationship(back_populates='pets')
    peak_cost_pool_id: int | None = Field(default=None, foreign_key='peak_cost_pool.id')
    peak_cost_pool: Optional['PeakCostPoolORM'] = Relationship(back_populates='pets')
    advance: Optional['PetAdvanceORM'] = Relationship(
        back_populates='pet',
        sa_relationship_kwargs={
            'uselist': False,
        },
    )
    partner_member: Optional['PetPartnerMemberORM'] = Relationship(
        back_populates='pet',
        sa_relationship_kwargs={
            'uselist': False,
        },
    )
    glossary_entries: list['GlossaryEntryORM'] = Relationship(
        back_populates='pets',
        sa_relationship_kwargs={
            'secondary': 'petglossaryentrylink',
        },
    )
    main_form_id: int | None = Field(
        default=None,
        foreign_key='pet.id',
        index=True,
        description='多形态组主形态精灵ID，仅多形态精灵有效',
    )
    form_index: int | None = Field(
        default=None,
        description='在多形态组内的顺序索引（从 0 开始），仅多形态精灵有效',
    )
    main_form: Optional['PetORM'] = Relationship(
        back_populates='form_members',
        sa_relationship_kwargs={
            'foreign_keys': '[PetORM.main_form_id]',
            'primaryjoin': 'PetORM.main_form_id == PetORM.id',
            'remote_side': 'PetORM.id',
            'uselist': False,
        },
    )
    form_members: list['PetORM'] = Relationship(
        back_populates='main_form',
        sa_relationship_kwargs={
            'foreign_keys': '[PetORM.main_form_id]',
            'order_by': '[PetORM.form_index, PetORM.id]',
        },
    )


class PetClassBase(BaseResModel):
    is_variant_pet: bool = Field(default=False, description='是否是异能精灵')
    is_dark_pet: bool = Field(default=False, description='是否是暗黑精灵')
    is_shine_pet: bool = Field(default=False, description='是否是闪光精灵')
    is_rare_pet: bool = Field(default=False, description='是否是稀有精灵')
    is_breeding_pet: bool = Field(default=False, description='是否是繁殖二代精灵')
    is_fusion_pet: bool = Field(default=False, description='是否是融合二代精灵')

    @classmethod
    def resource_name(cls) -> str:
        return 'pet_class'


class PetClass(
    PetClassBase,
    BaseAPIResource,
    summary='精灵进化链',
    group=ResourceGroup.PET,
):
    """精灵进化链分类，将第一形态相同的精灵归为一类，并标注异能、暗黑、闪光、稀有、繁殖、融合等特性。

    注意：该进化链对应游戏官方数据中一个已停止维护的历史字段（例如索拉、赫拉斯、阿克希亚、阿克妮丝属于同一进化链，但女皇阿克希亚与冰之契约阿克希亚不在其中）。
    """

    evolution_chain: list[ResourceRef['Pet']] = Field(
        description='精灵进化链，从第一形态到最终形态的精灵列表'
    )


class PetClassORM(PetClassBase, table=True):
    evolution_chain: list['PetORM'] = Relationship(
        back_populates='pet_class',
        sa_relationship_kwargs={'order_by': 'PetORM.evolution_chain_index'},
    )
