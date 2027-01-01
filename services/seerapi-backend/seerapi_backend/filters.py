"""内置资源的业务筛选；公共 ID 筛选、排序和分页由路由执行。"""

from pydantic import AwareDatetime, Field, model_validator
from sqlmodel import col, or_
from sqlmodel.sql.expression import SelectOfScalar

from seerapi_models import (
    AbnormalEffect,
    AbnormalEffectORM,
    Autocard,
    AutocardORM,
    AutocardRole,
    AutocardRoleORM,
    Equip,
    EquipORM,
    Item,
    ItemORM,
    Mintmark,
    MintmarkORM,
    Pet,
    PetEffect,
    PetEffectORM,
    PetORM,
    PetSkin,
    PetSkinORM,
    Skill,
    SkillEffectType,
    SkillEffectTypeORM,
    SkillORM,
    Soulmark,
    SoulmarkORM,
    UniversalPartORM,
)
from seerapi_models.achievement import (
    Achievement,
    AchievementBranch,
    AchievementBranchORM,
    AchievementORM,
    AchievementType,
    AchievementTypeORM,
    Title,
    TitlePartORM,
)
from seerapi_models.activity import (
    Activity,
    ActivityORM,
)
from seerapi_models.autocard.field_buff import (
    AutocardField,
    AutocardFieldORM,
)
from seerapi_models.common import (
    EidEffect,
    EidEffectInUseORM,
    EidEffectORM,
)
from seerapi_models.decoration import (
    AvatarFrame,
    AvatarFrameORM,
    AvatarHead,
    AvatarHeadORM,
    Emoji,
    EmojiORM,
    HomepageBackground,
    HomepageBackgroundORM,
    NamecardBackground,
    NamecardBackgroundORM,
    NicknameBackground,
    NicknameBackgroundORM,
)
from seerapi_models.effect.buff import (
    Buff,
    BuffORM,
)
from seerapi_models.effect.field_effect import (
    FieldEffect,
    FieldEffectORM,
)
from seerapi_models.effect.sign import (
    Sign,
    SignORM,
)
from seerapi_models.element_type import (
    ElementType,
    ElementTypeORM,
    TypeCombination,
    TypeCombinationORM,
)
from seerapi_models.error_code import (
    ErrorCode,
    ErrorCodeORM,
)
from seerapi_models.factor_design import (
    FactorDesign,
    FactorDesignLevel,
    FactorDesignORM,
)
from seerapi_models.glossary import (
    GlossaryEntry,
    GlossaryEntryORM,
)
from seerapi_models.items.enegry_bead import (
    EnergyBead,
    EnergyBeadORM,
)
from seerapi_models.items.equip import (
    Suit,
    SuitORM,
)
from seerapi_models.items.factor import (
    Factor,
    FactorORM,
)
from seerapi_models.items.mintmark_gem import (
    Gem,
    GemCategory,
    GemCategoryORM,
    GemGen1,
    GemGen1PartORM,
    GemGen2,
    GemGen2PartORM,
    GemORM,
)
from seerapi_models.items.skill_activation_item import (
    SkillActivationItem,
    SkillActivationItemORM,
)
from seerapi_models.items.skill_stone import (
    SkillStone,
    SkillStoneCategoryORM,
    SkillStoneORM,
)
from seerapi_models.mintmark import (
    AbilityMintmark,
    AbilityPartORM,
    MintmarkClassCategory,
    MintmarkClassCategoryORM,
    SkillMintmark,
    SkillPartORM,
    UniversalMintmark,
)
from seerapi_models.peak.peak import (
    PeakSeason,
    PeakSeasonORM,
)
from seerapi_models.peak.peak_cost import (
    PeakCostPool,
    PeakCostPoolORM,
)
from seerapi_models.peak.peak_pool import (
    PeakExpertPool,
    PeakExpertPoolORM,
    PeakPool,
    PeakPoolORM,
    PeakPoolVote,
    PeakPoolVoteORM,
)
from seerapi_models.pet.nature import (
    Nature,
    NatureORM,
)
from seerapi_models.pet.pet import (
    PetClass,
    PetClassORM,
)
from seerapi_models.pet.pet_advance import (
    PetAdvance,
    PetAdvanceORM,
)
from seerapi_models.pet.pet_partner import (
    PetPartner,
    PetPartnerMemberORM,
    PetPartnerORM,
)
from seerapi_models.pet.petbook import (
    PetArchiveStoryBook,
    PetArchiveStoryBookORM,
    PetArchiveStoryEntry,
    PetArchiveStoryEntryORM,
    PetEncyclopediaEntry,
    PetEncyclopediaEntryORM,
)
from seerapi_models.somua import (
    Somua,
    SomuaAbility,
    SomuaAbilityKind,
    SomuaAbilityORM,
    SomuaAbilityTagLink,
    SomuaAchievement,
    SomuaAchievementORM,
    SomuaAction,
    SomuaActionORM,
    SomuaActionSomuaLink,
    SomuaActionTrigger,
    SomuaAttributeTier,
    SomuaAttributeTierORM,
    SomuaGene,
    SomuaGeneORM,
    SomuaMainAttribute,
    SomuaNature,
    SomuaNatureORM,
    SomuaORM,
    SomuaRanking,
    SomuaRankingORM,
    SomuaSoulmark,
    SomuaSoulmarkORM,
    SomuaStackRule,
    SomuaStatusEffect,
    SomuaStatusEffectORM,
)

from .queries import ListQuery, resource_query


class NamedQuery(ListQuery):
    """名称按字面子串匹配，SQL 通配符不具有特殊含义。"""

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description='名称包含的文本（% 和 _ 按普通字符匹配）',
    )


class PowerQuery(NamedQuery):
    """技能和技能石共用的闭区间威力筛选。"""

    min_power: int | None = Field(default=None, ge=0, description='最低威力（含）')
    max_power: int | None = Field(default=None, ge=0, description='最高威力（含）')

    @model_validator(mode='after')
    def validate_power_range(self) -> 'PowerQuery':
        if (
            self.min_power is not None
            and self.max_power is not None
            and self.min_power > self.max_power
        ):
            raise ValueError('min_power 不能大于 max_power')
        return self


class AbilityMintmarkQuery(NamedQuery):
    """能力刻印列表筛选。"""

    rarity: int | None = Field(default=None, ge=0, description='刻印稀有度')
    pet_id: int | None = Field(
        default=None, description='专属精灵 ID；只匹配明确关联该精灵的刻印'
    )


@resource_query(AbilityMintmark)
def filter_ability_mintmark(
    statement: SelectOfScalar[AbilityPartORM], query: AbilityMintmarkQuery
) -> SelectOfScalar[AbilityPartORM]:
    if query.name is not None or query.rarity is not None or query.pet_id is not None:
        statement = statement.join(MintmarkORM)
    if query.name is not None:
        statement = statement.where(
            col(MintmarkORM.name).contains(query.name, autoescape=True)
        )
    if query.rarity is not None:
        statement = statement.where(MintmarkORM.rarity == query.rarity)
    if query.pet_id is not None:
        statement = statement.where(col(MintmarkORM.pets).any(id=query.pet_id))
    return statement


class AbnormalEffectQuery(NamedQuery):
    """异常状态列表筛选。"""

    resistance_id: int | None = Field(default=None, description='抗性分类 ID')
    type_id: int | None = Field(default=None, description='异常状态类型 ID')


@resource_query(AbnormalEffect)
def filter_abnormal_effects(
    statement: SelectOfScalar[AbnormalEffectORM], query: AbnormalEffectQuery
) -> SelectOfScalar[AbnormalEffectORM]:
    if query.name is not None:
        statement = statement.where(
            col(AbnormalEffectORM.name).contains(query.name, autoescape=True)
        )
    if query.resistance_id is not None:
        statement = statement.where(
            AbnormalEffectORM.resistance_id == query.resistance_id
        )
    if query.type_id is not None:
        statement = statement.where(col(AbnormalEffectORM.types).any(id=query.type_id))
    return statement


class AchievementQuery(NamedQuery):
    """成就列表筛选，成就点数使用包含边界的范围。"""

    type_id: int | None = Field(default=None, description='成就类型 ID')
    branch_id: int | None = Field(default=None, description='成就分支 ID')
    is_hide: bool | None = Field(default=None, description='是否隐藏成就')
    is_ability_bonus: bool | None = Field(default=None, description='是否有能力加成')
    min_point: int | None = Field(default=None, ge=0, description='最低成就点数（含）')
    max_point: int | None = Field(default=None, ge=0, description='最高成就点数（含）')

    @model_validator(mode='after')
    def validate_point_range(self) -> 'AchievementQuery':
        if (
            self.min_point is not None
            and self.max_point is not None
            and self.min_point > self.max_point
        ):
            raise ValueError('min_point 不能大于 max_point')
        return self


@resource_query(Achievement)
def filter_achievement(
    statement: SelectOfScalar[AchievementORM], query: AchievementQuery
) -> SelectOfScalar[AchievementORM]:
    if query.name is not None:
        statement = statement.where(
            col(AchievementORM.name).contains(query.name, autoescape=True)
        )
    if query.type_id is not None:
        statement = statement.where(AchievementORM.type_id == query.type_id)
    if query.branch_id is not None:
        statement = statement.where(AchievementORM.branch_id == query.branch_id)
    if query.is_hide is not None:
        statement = statement.where(AchievementORM.is_hide == query.is_hide)
    if query.is_ability_bonus is not None:
        statement = statement.where(
            AchievementORM.is_ability_bonus == query.is_ability_bonus
        )
    if query.min_point is not None:
        statement = statement.where(AchievementORM.point >= query.min_point)
    if query.max_point is not None:
        statement = statement.where(AchievementORM.point <= query.max_point)
    return statement


class AchievementTypeQuery(NamedQuery):
    """成就类型列表筛选。"""


@resource_query(AchievementType)
def filter_achievement_type(
    statement: SelectOfScalar[AchievementTypeORM], query: AchievementTypeQuery
) -> SelectOfScalar[AchievementTypeORM]:
    if query.name is not None:
        statement = statement.where(
            col(AchievementTypeORM.name).contains(query.name, autoescape=True)
        )
    return statement


class AchievementBranchQuery(NamedQuery):
    """成就分支列表筛选。"""


@resource_query(AchievementBranch)
def filter_achievement_branch(
    statement: SelectOfScalar[AchievementBranchORM], query: AchievementBranchQuery
) -> SelectOfScalar[AchievementBranchORM]:
    if query.name is not None:
        statement = statement.where(
            col(AchievementBranchORM.name).contains(query.name, autoescape=True)
        )
    return statement


class ActivityQuery(NamedQuery):
    """活动列表筛选。"""

    type_id: int | None = Field(default=None, description='活动类型 ID')
    is_show: bool | None = Field(default=None, description='是否是隐藏的活动')
    active_at: AwareDatetime | None = Field(
        default=None,
        description='指定生效时间（须带时区）；包含开始时刻，不包含结束时刻',
    )


@resource_query(Activity)
def filter_activity(
    statement: SelectOfScalar[ActivityORM], query: ActivityQuery
) -> SelectOfScalar[ActivityORM]:
    if query.name is not None:
        statement = statement.where(
            col(ActivityORM.name).contains(query.name, autoescape=True)
        )
    if query.type_id is not None:
        statement = statement.where(ActivityORM.type_id == query.type_id)
    if query.is_show is not None:
        statement = statement.where(ActivityORM.is_show == query.is_show)
    if query.active_at is not None:
        statement = statement.where(
            or_(
                col(ActivityORM.start_time).is_(None),
                col(ActivityORM.start_time) <= query.active_at,
            ),
            or_(
                col(ActivityORM.end_time).is_(None),
                col(ActivityORM.end_time) > query.active_at,
            ),
        )
    return statement


class AutocardQuery(NamedQuery):
    """群星牌卡牌列表筛选。"""

    type_id: int | None = Field(default=None, description='卡牌类型 ID')
    element_type_id: int | None = Field(default=None, description='卡牌元素属性 ID')
    level: int | None = Field(default=None, ge=0, description='卡牌等级')
    cost: int | None = Field(default=None, ge=0, description='卡牌费用')
    is_token: bool | None = Field(default=None, description='是否为衍生卡')
    is_awakened: bool | None = Field(default=None, description='是否为觉醒卡')


@resource_query(Autocard)
def filter_autocards(
    statement: SelectOfScalar[AutocardORM], query: AutocardQuery
) -> SelectOfScalar[AutocardORM]:
    if query.name is not None:
        statement = statement.where(
            col(AutocardORM.name).contains(query.name, autoescape=True)
        )
    if query.type_id is not None:
        statement = statement.where(AutocardORM.type_id == query.type_id)
    if query.element_type_id is not None:
        statement = statement.where(
            AutocardORM.element_type_id == query.element_type_id
        )
    if query.level is not None:
        statement = statement.where(AutocardORM.level == query.level)
    if query.cost is not None:
        statement = statement.where(AutocardORM.cost == query.cost)
    if query.is_token is not None:
        statement = statement.where(AutocardORM.is_token == query.is_token)
    if query.is_awakened is not None:
        statement = statement.where(AutocardORM.is_awakened == query.is_awakened)
    return statement


class AutocardFieldQuery(NamedQuery):
    """群星牌圣域Buff列表筛选。"""

    buff_stage: int | None = Field(default=None, description='包含的 Buff 阶段')


@resource_query(AutocardField)
def filter_autocard_field(
    statement: SelectOfScalar[AutocardFieldORM], query: AutocardFieldQuery
) -> SelectOfScalar[AutocardFieldORM]:
    if query.name is not None:
        statement = statement.where(
            col(AutocardFieldORM.name).contains(query.name, autoescape=True)
        )
    if query.buff_stage is not None:
        statement = statement.where(
            col(AutocardFieldORM.buffs).any(stage=query.buff_stage)
        )
    return statement


class AutocardRoleQuery(NamedQuery):
    """群星牌角色列表筛选。"""

    element_type_id: int | None = Field(default=None, description='角色元素属性 ID')
    is_passive_skill: bool | None = Field(default=None, description='是否为被动技能')
    skill_cost: int | None = Field(default=None, ge=0, description='角色技能费用')


@resource_query(AutocardRole)
def filter_autocard_roles(
    statement: SelectOfScalar[AutocardRoleORM], query: AutocardRoleQuery
) -> SelectOfScalar[AutocardRoleORM]:
    if query.name is not None:
        statement = statement.where(
            col(AutocardRoleORM.name).contains(query.name, autoescape=True)
        )
    if query.element_type_id is not None:
        statement = statement.where(
            AutocardRoleORM.element_type_id == query.element_type_id
        )
    if query.is_passive_skill is not None:
        statement = statement.where(
            AutocardRoleORM.is_passive_skill == query.is_passive_skill
        )
    if query.skill_cost is not None:
        statement = statement.where(AutocardRoleORM.skill_cost == query.skill_cost)
    return statement


class AvatarFrameQuery(NamedQuery):
    """玩家头像框列表筛选。"""

    icon_id: int | None = Field(default=None, description='图标资源 ID')


@resource_query(AvatarFrame)
def filter_avatar_frame(
    statement: SelectOfScalar[AvatarFrameORM], query: AvatarFrameQuery
) -> SelectOfScalar[AvatarFrameORM]:
    if query.name is not None:
        statement = statement.where(
            col(AvatarFrameORM.name).contains(query.name, autoescape=True)
        )
    if query.icon_id is not None:
        statement = statement.where(AvatarFrameORM.icon_id == query.icon_id)
    return statement


class AvatarHeadQuery(NamedQuery):
    """玩家头像列表筛选。"""

    icon_id: int | None = Field(default=None, description='图标资源 ID')


@resource_query(AvatarHead)
def filter_avatar_head(
    statement: SelectOfScalar[AvatarHeadORM], query: AvatarHeadQuery
) -> SelectOfScalar[AvatarHeadORM]:
    if query.name is not None:
        statement = statement.where(
            col(AvatarHeadORM.name).contains(query.name, autoescape=True)
        )
    if query.icon_id is not None:
        statement = statement.where(AvatarHeadORM.icon_id == query.icon_id)
    return statement


class BuffQuery(ListQuery):
    """通用战斗效果列表筛选。"""

    description: str | None = Field(
        default=None, min_length=1, max_length=200, description='效果描述包含的文本'
    )
    tag: str | None = Field(
        default=None, min_length=1, max_length=200, description='效果标签，精确匹配'
    )
    buff_type: int | None = Field(default=None, description='图标类型编号')


@resource_query(Buff)
def filter_buff(
    statement: SelectOfScalar[BuffORM], query: BuffQuery
) -> SelectOfScalar[BuffORM]:
    if query.description is not None:
        statement = statement.where(
            col(BuffORM.desc).contains(query.description, autoescape=True)
        )
    if query.tag is not None:
        statement = statement.where(BuffORM.tag == query.tag)
    if query.buff_type is not None:
        statement = statement.where(BuffORM.buff_type == query.buff_type)
    return statement


class EidEffectQuery(ListQuery):
    """EID 资源列表筛选。"""


@resource_query(EidEffect)
def filter_eid_effect(
    statement: SelectOfScalar[EidEffectORM], query: EidEffectQuery
) -> SelectOfScalar[EidEffectORM]:
    return statement


class ElementTypeQuery(NamedQuery):
    """属性列表筛选。"""


@resource_query(ElementType)
def filter_element_type(
    statement: SelectOfScalar[ElementTypeORM], query: ElementTypeQuery
) -> SelectOfScalar[ElementTypeORM]:
    if query.name is not None:
        statement = statement.where(
            col(ElementTypeORM.name).contains(query.name, autoescape=True)
        )

    return statement


class TypeCombinationQuery(NamedQuery):
    """属性组合列表筛选。"""

    primary_id: int | None = Field(default=None, description='第一属性 ID')
    secondary_id: int | None = Field(default=None, description='第二属性 ID')
    is_double: bool | None = Field(default=None, description='是否双属性')
    element_id: int | None = Field(
        default=None, description='包含的单一属性 ID，匹配第一或第二属性'
    )


@resource_query(TypeCombination)
def filter_element_type_combination(
    statement: SelectOfScalar[TypeCombinationORM], query: TypeCombinationQuery
) -> SelectOfScalar[TypeCombinationORM]:
    if query.name is not None:
        statement = statement.where(
            col(TypeCombinationORM.name).contains(query.name, autoescape=True)
        )
    if query.primary_id is not None:
        statement = statement.where(TypeCombinationORM.primary_id == query.primary_id)
    if query.secondary_id is not None:
        statement = statement.where(
            TypeCombinationORM.secondary_id == query.secondary_id
        )
    if query.is_double is not None:
        statement = statement.where(TypeCombinationORM.is_double == query.is_double)
    if query.element_id is not None:
        statement = statement.where(
            or_(
                TypeCombinationORM.primary_id == query.element_id,
                TypeCombinationORM.secondary_id == query.element_id,
            )
        )
    return statement


class EmojiQuery(NamedQuery):
    """表情列表筛选。"""

    icon_id: int | None = Field(default=None, description='图标资源 ID')


@resource_query(Emoji)
def filter_emoji(
    statement: SelectOfScalar[EmojiORM], query: EmojiQuery
) -> SelectOfScalar[EmojiORM]:
    if query.name is not None:
        statement = statement.where(
            col(EmojiORM.name).contains(query.name, autoescape=True)
        )
    if query.icon_id is not None:
        statement = statement.where(EmojiORM.icon_id == query.icon_id)
    return statement


class EnergyBeadQuery(NamedQuery):
    """能量珠列表筛选，使用次数使用包含边界的范围。"""

    idx: int | None = Field(default=None, description='能量珠效果编号')
    min_use_count: int | None = Field(
        default=None, ge=0, description='最少使用次数（含）'
    )
    max_use_count: int | None = Field(
        default=None, ge=0, description='最多使用次数（含）'
    )
    effect_id: int | None = Field(default=None, description='EID 效果 ID')

    @model_validator(mode='after')
    def validate_use_count_range(self) -> 'EnergyBeadQuery':
        if (
            self.min_use_count is not None
            and self.max_use_count is not None
            and self.min_use_count > self.max_use_count
        ):
            raise ValueError('min_use_count 不能大于 max_use_count')
        return self


@resource_query(EnergyBead)
def filter_energy_bead(
    statement: SelectOfScalar[EnergyBeadORM], query: EnergyBeadQuery
) -> SelectOfScalar[EnergyBeadORM]:
    if query.name is not None:
        statement = statement.where(
            col(EnergyBeadORM.name).contains(query.name, autoescape=True)
        )
    if query.idx is not None:
        statement = statement.where(EnergyBeadORM.idx == query.idx)
    if query.min_use_count is not None:
        statement = statement.where(EnergyBeadORM.use_count >= query.min_use_count)
    if query.max_use_count is not None:
        statement = statement.where(EnergyBeadORM.use_count <= query.max_use_count)
    if query.effect_id is not None:
        statement = statement.join(EidEffectInUseORM).where(
            EidEffectInUseORM.eid == query.effect_id
        )
    return statement


class EquipQuery(NamedQuery):
    """装备部件列表筛选。"""

    part_type_id: int | None = Field(default=None, description='部件类型 ID')
    occasion_id: int | None = Field(default=None, description='部件生效场合 ID')
    suit_id: int | None = Field(default=None, description='所属套装 ID')


@resource_query(Equip)
def filter_equips(
    statement: SelectOfScalar[EquipORM], query: EquipQuery
) -> SelectOfScalar[EquipORM]:
    if query.name is not None:
        statement = statement.where(
            col(EquipORM.name).contains(query.name, autoescape=True)
        )
    if query.part_type_id is not None:
        statement = statement.where(EquipORM.part_type_id == query.part_type_id)
    if query.occasion_id is not None:
        statement = statement.where(EquipORM.occasion_id == query.occasion_id)
    if query.suit_id is not None:
        statement = statement.where(EquipORM.suit_id == query.suit_id)
    return statement


class ErrorCodeQuery(NamedQuery):
    """错误码列表筛选。"""

    message: str | None = Field(
        default=None, min_length=1, max_length=200, description='错误消息包含的文本'
    )


@resource_query(ErrorCode)
def filter_error_code(
    statement: SelectOfScalar[ErrorCodeORM], query: ErrorCodeQuery
) -> SelectOfScalar[ErrorCodeORM]:
    if query.name is not None:
        statement = statement.where(
            col(ErrorCodeORM.name).contains(query.name, autoescape=True)
        )
    if query.message is not None:
        statement = statement.where(
            col(ErrorCodeORM.message).contains(query.message, autoescape=True)
        )
    return statement


class FactorQuery(NamedQuery):
    """精灵因子列表筛选。"""

    pet_id: int | None = Field(default=None, description='可兑换的精灵 ID')
    skill_id: int | None = Field(default=None, description='可兑换的技能 ID')
    soulmark_id: int | None = Field(default=None, description='可兑换的魂印 ID')
    need_pet_id: int | None = Field(default=None, description='兑换要求的精灵 ID')
    pet_limit: bool | None = Field(default=None, description='是否限制精灵兑换数量')


@resource_query(Factor)
def filter_factor(
    statement: SelectOfScalar[FactorORM], query: FactorQuery
) -> SelectOfScalar[FactorORM]:
    if query.name is not None:
        statement = statement.where(
            col(FactorORM.name).contains(query.name, autoescape=True)
        )
    if query.pet_id is not None:
        statement = statement.where(FactorORM.pet_id == query.pet_id)
    if query.skill_id is not None:
        statement = statement.where(FactorORM.skill_id == query.skill_id)
    if query.soulmark_id is not None:
        statement = statement.where(FactorORM.soulmark_id == query.soulmark_id)
    if query.need_pet_id is not None:
        statement = statement.where(FactorORM.need_pet_id == query.need_pet_id)
    if query.pet_limit is not None:
        statement = statement.where(FactorORM.pet_limit == query.pet_limit)
    return statement


class FactorDesignQuery(ListQuery):
    """因子关卡列表筛选，精灵归属由奖励因子确定。"""

    achievement_id: int | None = Field(default=None, description='可获得的成就 ID')
    reward_id: int | None = Field(default=None, description='奖励因子 ID')
    mintmark_reward_id: int | None = Field(default=None, description='可兑换的刻印 ID')
    difficulty: FactorDesignLevel | None = Field(default=None, description='关卡难度')
    pet_id: int | None = Field(default=None, description='奖励因子可兑换的精灵 ID')


@resource_query(FactorDesign)
def filter_factor_design(
    statement: SelectOfScalar[FactorDesignORM], query: FactorDesignQuery
) -> SelectOfScalar[FactorDesignORM]:
    if query.achievement_id is not None:
        statement = statement.where(
            FactorDesignORM.achievement_id == query.achievement_id
        )
    if query.reward_id is not None:
        statement = statement.where(FactorDesignORM.reward_id == query.reward_id)
    if query.mintmark_reward_id is not None:
        statement = statement.where(
            FactorDesignORM.mintmark_reward_id == query.mintmark_reward_id
        )
    if query.difficulty is not None:
        statement = statement.where(
            col(FactorDesignORM.difficulties).any(level=query.difficulty)
        )
    if query.pet_id is not None:
        statement = statement.join(FactorORM).where(FactorORM.pet_id == query.pet_id)
    return statement


class FieldEffectQuery(NamedQuery):
    """场地效果列表筛选。"""

    type_id: int | None = Field(default=None, description='场地效果类型编号')


@resource_query(FieldEffect)
def filter_field_effect(
    statement: SelectOfScalar[FieldEffectORM], query: FieldEffectQuery
) -> SelectOfScalar[FieldEffectORM]:
    if query.name is not None:
        statement = statement.where(
            col(FieldEffectORM.name).contains(query.name, autoescape=True)
        )
    if query.type_id is not None:
        statement = statement.where(FieldEffectORM.type == query.type_id)
    return statement


class GemQuery(NamedQuery):
    """刻印宝石列表筛选。"""

    level: int | None = Field(default=None, ge=0, description='宝石等级')
    category_id: int | None = Field(default=None, description='宝石系列 ID')
    generation_id: int | None = Field(default=None, description='宝石世代编号')


@resource_query(Gem)
def filter_gem(
    statement: SelectOfScalar[GemORM], query: GemQuery
) -> SelectOfScalar[GemORM]:
    if query.name is not None:
        statement = statement.where(
            col(GemORM.name).contains(query.name, autoescape=True)
        )
    if query.level is not None:
        statement = statement.where(GemORM.level == query.level)
    if query.category_id is not None:
        statement = statement.where(GemORM.category_id == query.category_id)
    if query.generation_id is not None:
        statement = statement.join(GemCategoryORM).where(
            GemCategoryORM.generation_id == query.generation_id
        )
    return statement


class GemCategoryQuery(NamedQuery):
    """宝石系列列表筛选。"""

    generation_id: int | None = Field(default=None, description='宝石世代编号')


@resource_query(GemCategory)
def filter_gem_category(
    statement: SelectOfScalar[GemCategoryORM], query: GemCategoryQuery
) -> SelectOfScalar[GemCategoryORM]:
    if query.name is not None:
        statement = statement.where(
            col(GemCategoryORM.name).contains(query.name, autoescape=True)
        )
    if query.generation_id is not None:
        statement = statement.where(GemCategoryORM.generation_id == query.generation_id)
    return statement


class GemGen1Query(NamedQuery):
    """刻印宝石（一代）列表筛选。"""

    level: int | None = Field(default=None, ge=0, description='宝石等级')
    category_id: int | None = Field(default=None, description='宝石系列 ID')


@resource_query(GemGen1)
def filter_gem_gen1(
    statement: SelectOfScalar[GemGen1PartORM], query: GemGen1Query
) -> SelectOfScalar[GemGen1PartORM]:
    if (
        query.name is not None
        or query.level is not None
        or query.category_id is not None
    ):
        statement = statement.join(GemORM)
    if query.name is not None:
        statement = statement.where(
            col(GemORM.name).contains(query.name, autoescape=True)
        )
    if query.level is not None:
        statement = statement.where(GemORM.level == query.level)
    if query.category_id is not None:
        statement = statement.where(GemORM.category_id == query.category_id)
    return statement


class GemGen2Query(NamedQuery):
    """刻印宝石（二代）列表筛选。"""

    level: int | None = Field(default=None, ge=0, description='宝石等级')
    category_id: int | None = Field(default=None, description='宝石系列 ID')


@resource_query(GemGen2)
def filter_gem_gen2(
    statement: SelectOfScalar[GemGen2PartORM], query: GemGen2Query
) -> SelectOfScalar[GemGen2PartORM]:
    if (
        query.name is not None
        or query.level is not None
        or query.category_id is not None
    ):
        statement = statement.join(GemORM)
    if query.name is not None:
        statement = statement.where(
            col(GemORM.name).contains(query.name, autoescape=True)
        )
    if query.level is not None:
        statement = statement.where(GemORM.level == query.level)
    if query.category_id is not None:
        statement = statement.where(GemORM.category_id == query.category_id)
    return statement


class GlossaryEntryQuery(NamedQuery):
    """描述术语列表筛选。"""

    kind: int | None = Field(default=None, description='术语类型原始编号')
    pet_id: int | None = Field(default=None, description='关联的精灵 ID')


@resource_query(GlossaryEntry)
def filter_glossary_entry(
    statement: SelectOfScalar[GlossaryEntryORM], query: GlossaryEntryQuery
) -> SelectOfScalar[GlossaryEntryORM]:
    if query.name is not None:
        statement = statement.where(
            col(GlossaryEntryORM.name).contains(query.name, autoescape=True)
        )
    if query.kind is not None:
        statement = statement.where(GlossaryEntryORM.kind == query.kind)
    if query.pet_id is not None:
        statement = statement.where(col(GlossaryEntryORM.pets).any(id=query.pet_id))
    return statement


class HomepageBackgroundQuery(NamedQuery):
    """主页背景列表筛选。"""

    icon_id: int | None = Field(default=None, description='图标资源 ID')


@resource_query(HomepageBackground)
def filter_homepage_background(
    statement: SelectOfScalar[HomepageBackgroundORM], query: HomepageBackgroundQuery
) -> SelectOfScalar[HomepageBackgroundORM]:
    if query.name is not None:
        statement = statement.where(
            col(HomepageBackgroundORM.name).contains(query.name, autoescape=True)
        )
    if query.icon_id is not None:
        statement = statement.where(HomepageBackgroundORM.icon_id == query.icon_id)
    return statement


class ItemQuery(NamedQuery):
    """物品列表筛选。"""

    category_id: int | None = Field(default=None, description='物品分类 ID')


@resource_query(Item)
def filter_items(
    statement: SelectOfScalar[ItemORM], query: ItemQuery
) -> SelectOfScalar[ItemORM]:
    if query.name is not None:
        statement = statement.where(
            col(ItemORM.name).contains(query.name, autoescape=True)
        )
    if query.category_id is not None:
        statement = statement.where(ItemORM.category_id == query.category_id)
    return statement


class MintmarkQuery(NamedQuery):
    """刻印列表筛选。"""

    type_id: int | None = Field(
        default=None, description='刻印类型 ID：0=能力，1=技能，3=全能'
    )
    rarity: int | None = Field(default=None, ge=0, description='刻印稀有度')
    mintmark_class_id: int | None = Field(default=None, description='刻印系列 ID')
    pet_id: int | None = Field(
        default=None, description='专属精灵 ID；只匹配明确关联该精灵的刻印'
    )
    skill_id: int | None = Field(default=None, description='绑定的技能 ID')


@resource_query(Mintmark)
def filter_mintmarks(
    statement: SelectOfScalar[MintmarkORM], query: MintmarkQuery
) -> SelectOfScalar[MintmarkORM]:
    if query.name is not None:
        statement = statement.where(
            col(MintmarkORM.name).contains(query.name, autoescape=True)
        )
    if query.type_id is not None:
        statement = statement.where(MintmarkORM.type_id == query.type_id)
    if query.rarity is not None:
        statement = statement.where(MintmarkORM.rarity == query.rarity)
    if query.mintmark_class_id is not None:
        statement = statement.join(
            UniversalPartORM, col(MintmarkORM.id) == UniversalPartORM.id
        ).where(UniversalPartORM.mintmark_class_id == query.mintmark_class_id)
    if query.pet_id is not None:
        statement = statement.where(col(MintmarkORM.pets).any(id=query.pet_id))
    if query.skill_id is not None:
        statement = statement.where(col(MintmarkORM.skills).any(id=query.skill_id))
    return statement


class MintmarkClassCategoryQuery(NamedQuery):
    """刻印系列列表筛选。"""


@resource_query(MintmarkClassCategory)
def filter_mintmark_class(
    statement: SelectOfScalar[MintmarkClassCategoryORM],
    query: MintmarkClassCategoryQuery,
) -> SelectOfScalar[MintmarkClassCategoryORM]:
    if query.name is not None:
        statement = statement.where(
            col(MintmarkClassCategoryORM.name).contains(query.name, autoescape=True)
        )
    return statement


class NamecardBackgroundQuery(NamedQuery):
    """玩家信息页背景列表筛选。"""

    icon_id: int | None = Field(default=None, description='图标资源 ID')


@resource_query(NamecardBackground)
def filter_namecard_background(
    statement: SelectOfScalar[NamecardBackgroundORM], query: NamecardBackgroundQuery
) -> SelectOfScalar[NamecardBackgroundORM]:
    if query.name is not None:
        statement = statement.where(
            col(NamecardBackgroundORM.name).contains(query.name, autoescape=True)
        )
    if query.icon_id is not None:
        statement = statement.where(NamecardBackgroundORM.icon_id == query.icon_id)
    return statement


class NatureQuery(NamedQuery):
    """精灵性格修正列表筛选。"""


@resource_query(Nature)
def filter_nature(
    statement: SelectOfScalar[NatureORM], query: NatureQuery
) -> SelectOfScalar[NatureORM]:
    if query.name is not None:
        statement = statement.where(
            col(NatureORM.name).contains(query.name, autoescape=True)
        )
    return statement


class NicknameBackgroundQuery(NamedQuery):
    """名称栏背景列表筛选。"""

    icon_id: int | None = Field(default=None, description='图标资源 ID')


@resource_query(NicknameBackground)
def filter_nickname_background(
    statement: SelectOfScalar[NicknameBackgroundORM], query: NicknameBackgroundQuery
) -> SelectOfScalar[NicknameBackgroundORM]:
    if query.name is not None:
        statement = statement.where(
            col(NicknameBackgroundORM.name).contains(query.name, autoescape=True)
        )
    if query.icon_id is not None:
        statement = statement.where(NicknameBackgroundORM.icon_id == query.icon_id)
    return statement


class PeakCostPoolQuery(NamedQuery):
    """巅峰大师模式精灵池列表筛选。"""

    cost: int | None = Field(default=None, ge=0, description='精灵池费用')
    pet_id: int | None = Field(default=None, description='池内包含的精灵 ID')
    active_at: AwareDatetime | None = Field(
        default=None,
        description='指定生效时间（须带时区）；包含开始时刻，不包含结束时刻',
    )


@resource_query(PeakCostPool)
def filter_peak_cost_pool(
    statement: SelectOfScalar[PeakCostPoolORM], query: PeakCostPoolQuery
) -> SelectOfScalar[PeakCostPoolORM]:
    if query.name is not None:
        statement = statement.where(
            col(PeakCostPoolORM.name).contains(query.name, autoescape=True)
        )
    if query.cost is not None:
        statement = statement.where(PeakCostPoolORM.cost == query.cost)
    if query.pet_id is not None:
        statement = statement.where(col(PeakCostPoolORM.pets).any(id=query.pet_id))
    if query.active_at is not None:
        statement = statement.where(
            PeakCostPoolORM.start_time <= query.active_at,
            PeakCostPoolORM.end_time > query.active_at,
        )
    return statement


class PeakExpertPoolQuery(ListQuery):
    """巅峰专家模式限制池列表筛选。"""

    count: int | None = Field(default=None, ge=0, description='最大可携带或限制数量')
    pet_id: int | None = Field(default=None, description='池内包含的精灵 ID')
    active_at: AwareDatetime | None = Field(
        default=None,
        description='指定生效时间（须带时区）；包含开始时刻，不包含结束时刻',
    )


@resource_query(PeakExpertPool)
def filter_peak_expert_pool(
    statement: SelectOfScalar[PeakExpertPoolORM], query: PeakExpertPoolQuery
) -> SelectOfScalar[PeakExpertPoolORM]:
    if query.count is not None:
        statement = statement.where(PeakExpertPoolORM.count == query.count)
    if query.pet_id is not None:
        statement = statement.where(col(PeakExpertPoolORM.pets).any(id=query.pet_id))
    if query.active_at is not None:
        statement = statement.where(
            PeakExpertPoolORM.start_time <= query.active_at,
            PeakExpertPoolORM.end_time > query.active_at,
        )
    return statement


class PeakPoolQuery(ListQuery):
    """巅峰竞技/狂野模式限制池列表筛选。"""

    count: int | None = Field(default=None, ge=0, description='最大可携带或限制数量')
    pet_id: int | None = Field(default=None, description='池内包含的精灵 ID')
    active_at: AwareDatetime | None = Field(
        default=None,
        description='指定生效时间（须带时区）；包含开始时刻，不包含结束时刻',
    )


@resource_query(PeakPool)
def filter_peak_pool(
    statement: SelectOfScalar[PeakPoolORM], query: PeakPoolQuery
) -> SelectOfScalar[PeakPoolORM]:
    if query.count is not None:
        statement = statement.where(PeakPoolORM.count == query.count)
    if query.pet_id is not None:
        statement = statement.where(col(PeakPoolORM.pets).any(id=query.pet_id))
    if query.active_at is not None:
        statement = statement.where(
            PeakPoolORM.start_time <= query.active_at,
            PeakPoolORM.end_time > query.active_at,
        )
    return statement


class PeakPoolVoteQuery(ListQuery):
    """巅峰竞技模式票选池列表筛选。"""

    count: int | None = Field(default=None, ge=0, description='最大可携带或限制数量')
    pet_id: int | None = Field(default=None, description='池内包含的精灵 ID')
    active_at: AwareDatetime | None = Field(
        default=None,
        description='指定生效时间（须带时区）；包含开始时刻，不包含结束时刻',
    )


@resource_query(PeakPoolVote)
def filter_peak_pool_vote(
    statement: SelectOfScalar[PeakPoolVoteORM], query: PeakPoolVoteQuery
) -> SelectOfScalar[PeakPoolVoteORM]:
    if query.count is not None:
        statement = statement.where(PeakPoolVoteORM.count == query.count)
    if query.pet_id is not None:
        statement = statement.where(col(PeakPoolVoteORM.pets).any(id=query.pet_id))
    if query.active_at is not None:
        statement = statement.where(
            PeakPoolVoteORM.start_time <= query.active_at,
            PeakPoolVoteORM.end_time > query.active_at,
        )
    return statement


class PeakSeasonQuery(ListQuery):
    """巅峰赛季列表筛选。"""

    active_at: AwareDatetime | None = Field(
        default=None,
        description='指定生效时间（须带时区）；包含开始时刻，不包含结束时刻',
    )


@resource_query(PeakSeason)
def filter_peak_season(
    statement: SelectOfScalar[PeakSeasonORM], query: PeakSeasonQuery
) -> SelectOfScalar[PeakSeasonORM]:
    if query.active_at is not None:
        statement = statement.where(
            PeakSeasonORM.start_time <= query.active_at,
            PeakSeasonORM.end_time > query.active_at,
        )
    return statement


class PetQuery(NamedQuery):
    """精灵列表筛选。"""

    type_id: int | None = Field(
        default=None, description='属性组合 ID，精确匹配精灵属性组合；省略时不限制'
    )
    gender_id: int | None = Field(default=None, description='性别 ID')
    pet_class_id: int | None = Field(default=None, description='精灵族群 ID')
    mount_type_id: int | None = Field(default=None, description='坐骑类型 ID')
    releaseable: bool | None = Field(default=None, description='是否可放生')
    skill_id: int | None = Field(default=None, description='可学习的技能 ID')
    soulmark_id: int | None = Field(default=None, description='关联的魂印 ID')
    main_form_id: int | None = Field(
        default=None,
        description='多形态组主形态精灵 ID，匹配该组下的全部精灵（含主形态自身与 SP 等子形态）',
    )
    has_multi_form: bool | None = Field(
        default=None,
        description='是否属于多形态组；true 仅返回存在多形态配置的精灵，false 仅返回单形态精灵',
    )


@resource_query(Pet)
def filter_pets(
    statement: SelectOfScalar[PetORM], query: PetQuery
) -> SelectOfScalar[PetORM]:
    if query.name is not None:
        statement = statement.where(
            col(PetORM.name).contains(query.name, autoescape=True)
        )
    if query.type_id is not None:
        statement = statement.where(PetORM.type_id == query.type_id)
    if query.gender_id is not None:
        statement = statement.where(PetORM.gender_id == query.gender_id)
    if query.pet_class_id is not None:
        statement = statement.where(PetORM.pet_class_id == query.pet_class_id)
    if query.mount_type_id is not None:
        statement = statement.where(PetORM.mount_type_id == query.mount_type_id)
    if query.releaseable is not None:
        statement = statement.where(PetORM.releaseable == query.releaseable)
    if query.skill_id is not None:
        statement = statement.where(
            col(PetORM.skill_links).any(skill_id=query.skill_id)
        )
    if query.soulmark_id is not None:
        statement = statement.where(col(PetORM.soulmarks).any(id=query.soulmark_id))
    if query.main_form_id is not None:
        statement = statement.where(PetORM.main_form_id == query.main_form_id)
    if query.has_multi_form is not None:
        statement = statement.where(
            col(PetORM.main_form_id).is_not(None)
            if query.has_multi_form
            else col(PetORM.main_form_id).is_(None)
        )
    return statement


class PetAdvanceQuery(ListQuery):
    """精灵觉醒条目列表筛选。"""

    pet_id: int | None = Field(default=None, description='神谕觉醒精灵 ID')
    soulmark_id: int | None = Field(default=None, description='觉醒魂印 ID')
    skill_id: int | None = Field(default=None, description='觉醒技能 ID')


@resource_query(PetAdvance)
def filter_pet_advance(
    statement: SelectOfScalar[PetAdvanceORM], query: PetAdvanceQuery
) -> SelectOfScalar[PetAdvanceORM]:
    if query.pet_id is not None:
        statement = statement.where(PetAdvanceORM.pet_id == query.pet_id)
    if query.soulmark_id is not None:
        statement = statement.where(PetAdvanceORM.soulmark_id == query.soulmark_id)
    if query.skill_id is not None:
        statement = statement.where(col(PetAdvanceORM.skills).any(id=query.skill_id))
    return statement


class PetArchiveStoryBookQuery(NamedQuery):
    """精灵故事册列表筛选。"""


@resource_query(PetArchiveStoryBook)
def filter_pet_archive_story_book(
    statement: SelectOfScalar[PetArchiveStoryBookORM], query: PetArchiveStoryBookQuery
) -> SelectOfScalar[PetArchiveStoryBookORM]:
    if query.name is not None:
        statement = statement.where(
            col(PetArchiveStoryBookORM.name).contains(query.name, autoescape=True)
        )
    return statement


class PetArchiveStoryEntryQuery(ListQuery):
    """精灵故事条目列表筛选。"""

    pet_id: int | None = Field(default=None, description='精灵 ID')
    book_id: int | None = Field(default=None, description='故事册 ID')
    content: str | None = Field(
        default=None, min_length=1, max_length=200, description='故事内容包含的文本'
    )


@resource_query(PetArchiveStoryEntry)
def filter_pet_archive_story_entry(
    statement: SelectOfScalar[PetArchiveStoryEntryORM], query: PetArchiveStoryEntryQuery
) -> SelectOfScalar[PetArchiveStoryEntryORM]:
    if query.pet_id is not None:
        statement = statement.where(PetArchiveStoryEntryORM.pet_id == query.pet_id)
    if query.book_id is not None:
        statement = statement.where(PetArchiveStoryEntryORM.book_id == query.book_id)
    if query.content is not None:
        statement = statement.where(
            col(PetArchiveStoryEntryORM.content).contains(
                query.content, autoescape=True
            )
        )
    return statement


class PetClassQuery(ListQuery):
    """精灵进化链列表筛选。"""

    is_variant_pet: bool | None = Field(default=None, description='是否异能精灵')
    is_dark_pet: bool | None = Field(default=None, description='是否暗黑精灵')
    is_shine_pet: bool | None = Field(default=None, description='是否闪光精灵')
    is_rare_pet: bool | None = Field(default=None, description='是否稀有精灵')
    is_breeding_pet: bool | None = Field(default=None, description='是否繁殖精灵')
    is_fusion_pet: bool | None = Field(default=None, description='是否融合精灵')


@resource_query(PetClass)
def filter_pet_class(
    statement: SelectOfScalar[PetClassORM], query: PetClassQuery
) -> SelectOfScalar[PetClassORM]:
    if query.is_variant_pet is not None:
        statement = statement.where(PetClassORM.is_variant_pet == query.is_variant_pet)
    if query.is_dark_pet is not None:
        statement = statement.where(PetClassORM.is_dark_pet == query.is_dark_pet)
    if query.is_shine_pet is not None:
        statement = statement.where(PetClassORM.is_shine_pet == query.is_shine_pet)
    if query.is_rare_pet is not None:
        statement = statement.where(PetClassORM.is_rare_pet == query.is_rare_pet)
    if query.is_breeding_pet is not None:
        statement = statement.where(
            PetClassORM.is_breeding_pet == query.is_breeding_pet
        )
    if query.is_fusion_pet is not None:
        statement = statement.where(PetClassORM.is_fusion_pet == query.is_fusion_pet)
    return statement


class PetEffectQuery(NamedQuery):
    """精灵特性列表筛选。"""

    effect_group_id: int | None = Field(default=None, description='精灵特性组 ID')
    star_level: int | None = Field(default=None, ge=0, description='特性星级')
    effect_id: int | None = Field(default=None, description='EID 效果 ID')


@resource_query(PetEffect)
def filter_pet_effects(
    statement: SelectOfScalar[PetEffectORM], query: PetEffectQuery
) -> SelectOfScalar[PetEffectORM]:
    if query.name is not None:
        statement = statement.where(
            col(PetEffectORM.name).contains(query.name, autoescape=True)
        )
    if query.effect_group_id is not None:
        statement = statement.where(
            PetEffectORM.effect_group_id == query.effect_group_id
        )
    if query.star_level is not None:
        statement = statement.where(PetEffectORM.star_level == query.star_level)
    if query.effect_id is not None:
        statement = statement.join(EidEffectInUseORM).where(
            EidEffectInUseORM.eid == query.effect_id
        )
    return statement


class PetEncyclopediaEntryQuery(NamedQuery):
    """精灵图鉴信息列表筛选。"""

    has_sound: bool | None = Field(default=None, description='是否有叫声')
    foundin: str | None = Field(
        default=None, min_length=1, max_length=200, description='发现地点包含的文本'
    )


@resource_query(PetEncyclopediaEntry)
def filter_pet_encyclopedia_entry(
    statement: SelectOfScalar[PetEncyclopediaEntryORM], query: PetEncyclopediaEntryQuery
) -> SelectOfScalar[PetEncyclopediaEntryORM]:
    if query.name is not None:
        statement = statement.where(
            col(PetEncyclopediaEntryORM.name).contains(query.name, autoescape=True)
        )
    if query.has_sound is not None:
        statement = statement.where(
            PetEncyclopediaEntryORM.has_sound == query.has_sound
        )
    if query.foundin is not None:
        statement = statement.where(
            col(PetEncyclopediaEntryORM.foundin).contains(
                query.foundin, autoescape=True
            )
        )
    return statement


class PetPartnerQuery(NamedQuery):
    """精灵契约伙伴列表筛选。"""

    category_id: int | None = Field(
        default=None, description='伙伴分类 ID：1=王联伙伴，2=契约伙伴'
    )
    cost_item_id: int | None = Field(default=None, description='开启所需徽章道具 ID')
    pet_id: int | None = Field(default=None, description='组合包含的精灵 ID')
    soulmark_id: int | None = Field(
        default=None,
        description='关联的魂印 ID，匹配成员强化前或强化后的魂印',
    )
    skill_id: int | None = Field(
        default=None, description='成员通过伙伴效果解锁或强化的技能 ID'
    )


@resource_query(PetPartner)
def filter_pet_partner(
    statement: SelectOfScalar[PetPartnerORM], query: PetPartnerQuery
) -> SelectOfScalar[PetPartnerORM]:
    if query.name is not None:
        statement = statement.where(
            col(PetPartnerORM.name).contains(query.name, autoescape=True)
        )
    if query.category_id is not None:
        statement = statement.where(PetPartnerORM.category_id == query.category_id)
    if query.cost_item_id is not None:
        statement = statement.where(PetPartnerORM.cost_item_id == query.cost_item_id)
    if query.pet_id is not None:
        statement = statement.where(col(PetPartnerORM.members).any(pet_id=query.pet_id))
    if query.soulmark_id is not None:
        statement = statement.where(
            col(PetPartnerORM.members).any(
                or_(
                    PetPartnerMemberORM.before_soulmark_id == query.soulmark_id,
                    PetPartnerMemberORM.after_soulmark_id == query.soulmark_id,
                )
            )
        )
    if query.skill_id is not None:
        statement = statement.where(
            col(PetPartnerORM.members).any(
                col(PetPartnerMemberORM.skills).any(id=query.skill_id)
            )
        )
    return statement


class PetSkinQuery(NamedQuery):
    """精灵皮肤列表筛选。"""

    category_id: int | None = Field(default=None, description='皮肤稀有度编号')
    pet_id: int | None = Field(default=None, description='所属精灵 ID')
    series_id: int | None = Field(
        default=None, description='皮肤系列 ID，对应响应中的 series.id'
    )
    sub_type_id: int | None = Field(
        default=None,
        description='皮肤子类型完整 ID，对应响应中的 sub_type.id（系列 ID × 1000 + 系列内子类型 ID）',
    )


@resource_query(PetSkin)
def filter_pet_skins(
    statement: SelectOfScalar[PetSkinORM], query: PetSkinQuery
) -> SelectOfScalar[PetSkinORM]:
    if query.name is not None:
        statement = statement.where(
            col(PetSkinORM.name).contains(query.name, autoescape=True)
        )
    if query.category_id is not None:
        statement = statement.where(PetSkinORM.category_id == query.category_id)
    if query.pet_id is not None:
        statement = statement.where(PetSkinORM.pet_id == query.pet_id)
    if query.series_id is not None:
        statement = statement.where(PetSkinORM.series_id == query.series_id)
    if query.sub_type_id is not None:
        statement = statement.where(PetSkinORM.sub_type_id == query.sub_type_id)
    return statement


class SignQuery(NamedQuery):
    """特殊战斗印记列表筛选。"""

    is_show_num: bool | None = Field(default=None, description='是否显示层数')


@resource_query(Sign)
def filter_sign(
    statement: SelectOfScalar[SignORM], query: SignQuery
) -> SelectOfScalar[SignORM]:
    if query.name is not None:
        statement = statement.where(
            col(SignORM.name).contains(query.name, autoescape=True)
        )
    if query.is_show_num is not None:
        statement = statement.where(SignORM.is_show_num == query.is_show_num)
    return statement


class SkillQuery(PowerQuery):
    """技能列表筛选。"""

    type_id: int | None = Field(
        default=None, description='属性组合 ID，精确匹配技能属性组合；省略时不限制'
    )
    category_id: int | None = Field(default=None, description='技能分类 ID')
    must_hit: bool | None = Field(default=None, description='是否必中')
    priority: int | None = Field(default=None, description='技能先制等级')
    pet_id: int | None = Field(default=None, description='可学习该技能的精灵 ID')
    effect_id: int | None = Field(default=None, description='自身技能效果 ID')


@resource_query(Skill)
def filter_skills(
    statement: SelectOfScalar[SkillORM], query: SkillQuery
) -> SelectOfScalar[SkillORM]:
    if query.name is not None:
        statement = statement.where(
            col(SkillORM.name).contains(query.name, autoescape=True)
        )
    if query.min_power is not None:
        statement = statement.where(SkillORM.power >= query.min_power)
    if query.max_power is not None:
        statement = statement.where(SkillORM.power <= query.max_power)
    if query.type_id is not None:
        statement = statement.where(SkillORM.type_id == query.type_id)
    if query.category_id is not None:
        statement = statement.where(SkillORM.category_id == query.category_id)
    if query.must_hit is not None:
        statement = statement.where(SkillORM.must_hit == query.must_hit)
    if query.priority is not None:
        statement = statement.where(SkillORM.priority == query.priority)
    if query.pet_id is not None:
        statement = statement.where(col(SkillORM.pet_links).any(pet_id=query.pet_id))
    if query.effect_id is not None:
        statement = statement.where(
            col(SkillORM.skill_effects).any(effect_id=query.effect_id)
        )
    return statement


class SkillActivationItemQuery(NamedQuery):
    """技能激活道具列表筛选。"""

    pet_id: int | None = Field(
        default=None,
        description='激活目标精灵 ID；与 skill_id 同时提供时须匹配同一目标',
    )
    skill_id: int | None = Field(default=None, description='激活目标技能 ID')
    item_number: int | None = Field(default=None, ge=0, description='激活所需道具数量')


@resource_query(SkillActivationItem)
def filter_skill_activation_item(
    statement: SelectOfScalar[SkillActivationItemORM], query: SkillActivationItemQuery
) -> SelectOfScalar[SkillActivationItemORM]:
    if query.name is not None:
        statement = statement.where(
            col(SkillActivationItemORM.name).contains(query.name, autoescape=True)
        )
    if query.item_number is not None:
        statement = statement.where(
            SkillActivationItemORM.item_number == query.item_number
        )
    criteria: dict[str, int] = {}
    if query.pet_id is not None:
        criteria['pet_id'] = query.pet_id
    if query.skill_id is not None:
        criteria['skill_id'] = query.skill_id
    if criteria:
        statement = statement.where(
            col(SkillActivationItemORM.skill_links).any(**criteria)
        )
    return statement


class SkillEffectTypeQuery(ListQuery):
    """技能效果类型列表筛选。"""

    info: str | None = Field(
        default=None, min_length=1, max_length=200, description='效果说明包含的文本'
    )
    pve_effective: bool | None = Field(
        default=None, description='是否 PVE 生效；未知值不匹配 true 或 false'
    )
    tag_id: int | None = Field(default=None, description='技能效果标签 ID')


@resource_query(SkillEffectType)
def filter_skill_effect_types(
    statement: SelectOfScalar[SkillEffectTypeORM], query: SkillEffectTypeQuery
) -> SelectOfScalar[SkillEffectTypeORM]:
    if query.info is not None:
        statement = statement.where(
            col(SkillEffectTypeORM.info).contains(query.info, autoescape=True)
        )
    if query.pve_effective is not None:
        statement = statement.where(
            SkillEffectTypeORM.pve_effective == query.pve_effective
        )
    if query.tag_id is not None:
        statement = statement.where(col(SkillEffectTypeORM.tags).any(id=query.tag_id))
    return statement


class SkillMintmarkQuery(NamedQuery):
    """技能刻印列表筛选。"""

    rarity: int | None = Field(default=None, ge=0, description='刻印稀有度')
    pet_id: int | None = Field(
        default=None, description='专属精灵 ID；只匹配明确关联该精灵的刻印'
    )
    effect: int | None = Field(default=None, description='技能增幅效果 ID')
    arg: int | None = Field(default=None, description='技能增幅效果参数')
    skill_id: int | None = Field(default=None, description='绑定的技能 ID')


@resource_query(SkillMintmark)
def filter_skill_mintmark(
    statement: SelectOfScalar[SkillPartORM], query: SkillMintmarkQuery
) -> SelectOfScalar[SkillPartORM]:
    if (
        query.name is not None
        or query.rarity is not None
        or query.pet_id is not None
        or query.skill_id is not None
    ):
        statement = statement.join(MintmarkORM)
    if query.name is not None:
        statement = statement.where(
            col(MintmarkORM.name).contains(query.name, autoescape=True)
        )
    if query.rarity is not None:
        statement = statement.where(MintmarkORM.rarity == query.rarity)
    if query.pet_id is not None:
        statement = statement.where(col(MintmarkORM.pets).any(id=query.pet_id))
    if query.effect is not None:
        statement = statement.where(SkillPartORM.effect == query.effect)
    if query.arg is not None:
        statement = statement.where(SkillPartORM.arg == query.arg)
    if query.skill_id is not None:
        statement = statement.where(col(MintmarkORM.skills).any(id=query.skill_id))
    return statement


class SkillStoneQuery(PowerQuery):
    """技能石列表筛选。"""

    rank: int | None = Field(
        default=None, ge=1, le=5, description='技能石等级：1=D，2=C，3=B，4=A，5=S'
    )
    category_id: int | None = Field(
        default=None, description='技能石分类 ID，对应内嵌 category.id'
    )
    type_id: int | None = Field(default=None, description='属性组合 ID')


@resource_query(SkillStone)
def filter_skill_stone(
    statement: SelectOfScalar[SkillStoneORM], query: SkillStoneQuery
) -> SelectOfScalar[SkillStoneORM]:
    if query.name is not None:
        statement = statement.where(
            col(SkillStoneORM.name).contains(query.name, autoescape=True)
        )
    if query.min_power is not None:
        statement = statement.where(SkillStoneORM.power >= query.min_power)
    if query.max_power is not None:
        statement = statement.where(SkillStoneORM.power <= query.max_power)
    if query.rank is not None:
        statement = statement.where(SkillStoneORM.rank == query.rank)
    if query.category_id is not None:
        statement = statement.where(SkillStoneORM.category_id == query.category_id)
    if query.type_id is not None:
        statement = statement.join(SkillStoneCategoryORM).where(
            SkillStoneCategoryORM.type_id == query.type_id
        )
    return statement


class SoulmarkQuery(ListQuery):
    """魂印列表筛选。"""

    description: str | None = Field(
        default=None, min_length=1, max_length=200, description='魂印描述包含的文本'
    )
    intensified: bool | None = Field(default=None, description='是否强化魂印')
    is_adv: bool | None = Field(default=None, description='是否神谕觉醒魂印')
    pve_effective: bool | None = Field(
        default=None, description='是否 PVE 生效；未知值不匹配 true 或 false'
    )
    tag_id: int | None = Field(default=None, description='魂印标签 ID')
    pet_id: int | None = Field(default=None, description='关联的精灵 ID')


@resource_query(Soulmark)
def filter_soulmarks(
    statement: SelectOfScalar[SoulmarkORM], query: SoulmarkQuery
) -> SelectOfScalar[SoulmarkORM]:
    if query.description is not None:
        statement = statement.where(
            col(SoulmarkORM.desc).contains(query.description, autoescape=True)
        )
    if query.intensified is not None:
        statement = statement.where(SoulmarkORM.intensified == query.intensified)
    if query.is_adv is not None:
        statement = statement.where(SoulmarkORM.is_adv == query.is_adv)
    if query.pve_effective is not None:
        statement = statement.where(SoulmarkORM.pve_effective == query.pve_effective)
    if query.tag_id is not None:
        statement = statement.where(col(SoulmarkORM.tags).any(id=query.tag_id))
    if query.pet_id is not None:
        statement = statement.where(col(SoulmarkORM.pets).any(id=query.pet_id))
    return statement


class SuitQuery(NamedQuery):
    """套装列表筛选。"""

    transform: bool | None = Field(default=None, description='是否支持变形')
    equip_id: int | None = Field(default=None, description='包含的装备 ID')


@resource_query(Suit)
def filter_suit(
    statement: SelectOfScalar[SuitORM], query: SuitQuery
) -> SelectOfScalar[SuitORM]:
    if query.name is not None:
        statement = statement.where(
            col(SuitORM.name).contains(query.name, autoescape=True)
        )
    if query.transform is not None:
        statement = statement.where(SuitORM.transform == query.transform)
    if query.equip_id is not None:
        statement = statement.where(col(SuitORM.equips).any(id=query.equip_id))
    return statement


class TitleQuery(NamedQuery):
    """称号列表筛选。"""

    achievement_id: int | None = Field(default=None, description='所属成就 ID')
    is_ability_bonus: bool | None = Field(
        default=None, description='对应成就是否有能力加成'
    )


@resource_query(Title)
def filter_title(
    statement: SelectOfScalar[TitlePartORM], query: TitleQuery
) -> SelectOfScalar[TitlePartORM]:
    if query.name is not None:
        statement = statement.where(
            col(TitlePartORM.name).contains(query.name, autoescape=True)
        )
    if query.achievement_id is not None:
        statement = statement.where(TitlePartORM.achievement_id == query.achievement_id)
    if query.is_ability_bonus is not None:
        statement = statement.join(AchievementORM).where(
            AchievementORM.is_ability_bonus == query.is_ability_bonus
        )
    return statement


class UniversalMintmarkQuery(NamedQuery):
    """全能刻印列表筛选。"""

    rarity: int | None = Field(default=None, ge=0, description='刻印稀有度')
    pet_id: int | None = Field(
        default=None, description='专属精灵 ID；只匹配明确关联该精灵的刻印'
    )
    mintmark_class_id: int | None = Field(default=None, description='刻印系列 ID')
    is_hidden: bool | None = Field(default=None, description='是否隐藏刻印')
    connect_id: int | None = Field(default=None, description='等效关联刻印 ID')


@resource_query(UniversalMintmark)
def filter_universal_mintmark(
    statement: SelectOfScalar[UniversalPartORM], query: UniversalMintmarkQuery
) -> SelectOfScalar[UniversalPartORM]:
    if query.name is not None or query.rarity is not None or query.pet_id is not None:
        statement = statement.join(
            MintmarkORM, col(UniversalPartORM.id) == MintmarkORM.id
        )
    if query.name is not None:
        statement = statement.where(
            col(MintmarkORM.name).contains(query.name, autoescape=True)
        )
    if query.rarity is not None:
        statement = statement.where(MintmarkORM.rarity == query.rarity)
    if query.pet_id is not None:
        statement = statement.where(col(MintmarkORM.pets).any(id=query.pet_id))
    if query.mintmark_class_id is not None:
        statement = statement.where(
            UniversalPartORM.mintmark_class_id == query.mintmark_class_id
        )
    if query.is_hidden is not None:
        statement = statement.where(UniversalPartORM.is_hidden == query.is_hidden)
    if query.connect_id is not None:
        statement = statement.where(UniversalPartORM.connect_id == query.connect_id)
    return statement


class SomuaQuery(NamedQuery):
    """苏摩列表筛选。"""

    pet_id: int | None = Field(default=None, description='关联的原型精灵 ID')
    resource_id: int | None = Field(default=None, description='苏摩资源编号')
    season: int | None = Field(default=None, ge=1, description='所属赛季编号')
    main_attribute: SomuaMainAttribute | None = Field(
        default=None, description='苏摩主属性维度'
    )


@resource_query(Somua)
def filter_somua(
    statement: SelectOfScalar[SomuaORM], query: SomuaQuery
) -> SelectOfScalar[SomuaORM]:
    if query.name is not None:
        statement = statement.where(
            col(SomuaORM.name).contains(query.name, autoescape=True)
        )
    if query.pet_id is not None:
        statement = statement.where(SomuaORM.pet_id == query.pet_id)
    if query.resource_id is not None:
        statement = statement.where(SomuaORM.resource_id == query.resource_id)
    if query.season is not None:
        statement = statement.where(SomuaORM.season == query.season)
    if query.main_attribute is not None:
        statement = statement.where(SomuaORM.main_attribute == query.main_attribute)
    return statement


class SomuaSoulmarkQuery(NamedQuery):
    """苏摩魂印列表筛选。"""

    somua_id: int | None = Field(default=None, description='所属苏摩 ID')
    is_sp: bool | None = Field(default=None, description='是否为高阶「真·魂印」')
    combat_style_id: int | None = Field(default=None, description='攻击流派分类 ID')


@resource_query(SomuaSoulmark)
def filter_somua_soulmark(
    statement: SelectOfScalar[SomuaSoulmarkORM], query: SomuaSoulmarkQuery
) -> SelectOfScalar[SomuaSoulmarkORM]:
    if query.name is not None:
        statement = statement.where(
            col(SomuaSoulmarkORM.name).contains(query.name, autoescape=True)
        )
    if query.somua_id is not None:
        statement = statement.where(SomuaSoulmarkORM.somua_id == query.somua_id)
    if query.is_sp is not None:
        statement = statement.where(SomuaSoulmarkORM.is_sp == query.is_sp)
    if query.combat_style_id is not None:
        statement = statement.where(
            SomuaSoulmarkORM.combat_style_id == query.combat_style_id
        )
    return statement


class SomuaNatureQuery(NamedQuery):
    """苏摩性格列表筛选。"""

    primary_boost: SomuaMainAttribute | None = Field(
        default=None, description='主提升属性维度'
    )
    secondary_boost: SomuaMainAttribute | None = Field(
        default=None, description='副提升属性维度'
    )


@resource_query(SomuaNature)
def filter_somua_nature(
    statement: SelectOfScalar[SomuaNatureORM], query: SomuaNatureQuery
) -> SelectOfScalar[SomuaNatureORM]:
    if query.name is not None:
        statement = statement.where(
            col(SomuaNatureORM.name).contains(query.name, autoescape=True)
        )
    if query.primary_boost is not None:
        statement = statement.where(SomuaNatureORM.primary_boost == query.primary_boost)
    if query.secondary_boost is not None:
        statement = statement.where(
            SomuaNatureORM.secondary_boost == query.secondary_boost
        )
    return statement


class SomuaAbilityQuery(NamedQuery):
    """苏摩特质列表筛选。"""

    kind: SomuaAbilityKind | None = Field(default=None, description='特质大类')
    rarity: int | None = Field(default=None, ge=1, description='特质稀有度品阶')
    tag_id: int | None = Field(default=None, description='功能标签 ID')


@resource_query(SomuaAbility)
def filter_somua_ability(
    statement: SelectOfScalar[SomuaAbilityORM], query: SomuaAbilityQuery
) -> SelectOfScalar[SomuaAbilityORM]:
    if query.name is not None:
        statement = statement.where(
            col(SomuaAbilityORM.name).contains(query.name, autoescape=True)
        )
    if query.kind is not None:
        statement = statement.where(SomuaAbilityORM.kind == query.kind)
    if query.rarity is not None:
        statement = statement.where(SomuaAbilityORM.rarity == query.rarity)
    if query.tag_id is not None:
        statement = statement.where(
            col(SomuaAbilityORM.tag_links).any(
                SomuaAbilityTagLink.tag_id == query.tag_id
            )
        )
    return statement


class SomuaAttributeTierQuery(ListQuery):
    """苏摩属性档位列表筛选。"""


@resource_query(SomuaAttributeTier)
def filter_somua_attribute_tier(
    statement: SelectOfScalar[SomuaAttributeTierORM], query: SomuaAttributeTierQuery
) -> SelectOfScalar[SomuaAttributeTierORM]:
    return statement


class SomuaStatusEffectQuery(NamedQuery):
    """苏摩战斗状态列表筛选。"""

    is_buff: bool | None = Field(default=None, description='是否为正面增益状态')
    stack_rule: SomuaStackRule | None = Field(default=None, description='叠加策略')


@resource_query(SomuaStatusEffect)
def filter_somua_status_effect(
    statement: SelectOfScalar[SomuaStatusEffectORM], query: SomuaStatusEffectQuery
) -> SelectOfScalar[SomuaStatusEffectORM]:
    if query.name is not None:
        statement = statement.where(
            col(SomuaStatusEffectORM.name).contains(query.name, autoescape=True)
        )
    if query.is_buff is not None:
        statement = statement.where(SomuaStatusEffectORM.is_buff == query.is_buff)
    if query.stack_rule is not None:
        statement = statement.where(SomuaStatusEffectORM.stack_rule == query.stack_rule)
    return statement


class SomuaGeneQuery(NamedQuery):
    """苏摩基因列表筛选。"""

    rarity: int | None = Field(default=None, ge=0, description='基因稀有度等级')
    food_item_id: int | None = Field(default=None, description='对应食物道具 ID')


@resource_query(SomuaGene)
def filter_somua_gene(
    statement: SelectOfScalar[SomuaGeneORM], query: SomuaGeneQuery
) -> SelectOfScalar[SomuaGeneORM]:
    if query.name is not None:
        statement = statement.where(
            col(SomuaGeneORM.name).contains(query.name, autoescape=True)
        )
    if query.rarity is not None:
        statement = statement.where(SomuaGeneORM.rarity == query.rarity)
    if query.food_item_id is not None:
        statement = statement.where(SomuaGeneORM.food_item_id == query.food_item_id)
    return statement


class SomuaRankingQuery(NamedQuery):
    """苏摩段位列表筛选。"""

    phase: int | None = Field(default=None, ge=1, description='大段位编号')
    is_falling: bool | None = Field(default=None, description='是否可能掉段')


@resource_query(SomuaRanking)
def filter_somua_ranking(
    statement: SelectOfScalar[SomuaRankingORM], query: SomuaRankingQuery
) -> SelectOfScalar[SomuaRankingORM]:
    if query.name is not None:
        statement = statement.where(
            col(SomuaRankingORM.name).contains(query.name, autoescape=True)
        )
    if query.phase is not None:
        statement = statement.where(SomuaRankingORM.phase == query.phase)
    if query.is_falling is not None:
        statement = statement.where(SomuaRankingORM.is_falling == query.is_falling)
    return statement


class SomuaAchievementQuery(NamedQuery):
    """苏摩成就列表筛选。"""

    type_id: int | None = Field(default=None, description='成就分类 ID')


@resource_query(SomuaAchievement)
def filter_somua_achievement(
    statement: SelectOfScalar[SomuaAchievementORM], query: SomuaAchievementQuery
) -> SelectOfScalar[SomuaAchievementORM]:
    if query.name is not None:
        statement = statement.where(
            col(SomuaAchievementORM.name).contains(query.name, autoescape=True)
        )
    if query.type_id is not None:
        statement = statement.where(SomuaAchievementORM.type_id == query.type_id)
    return statement


class SomuaActionQuery(ListQuery):
    """苏摩互动动作列表筛选。"""

    trigger_type: SomuaActionTrigger | None = Field(
        default=None, description='互动触发类型'
    )
    expression: str | None = Field(
        default=None,
        min_length=1,
        max_length=50,
        description='Spine 表情动画名（精确匹配，如 happy、power、sad、pain）',
    )
    text: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
        description='台词包含的文本（% 和 _ 按普通字符匹配）',
    )
    somua_id: int | None = Field(
        default=None,
        description='限定触发方苏摩 ID；只匹配明确限定该苏摩的互动动作',
    )
    target_somua_id: int | None = Field(
        default=None, description='相遇或彩蛋目标苏摩 ID'
    )


@resource_query(SomuaAction)
def filter_somua_action(
    statement: SelectOfScalar[SomuaActionORM], query: SomuaActionQuery
) -> SelectOfScalar[SomuaActionORM]:
    if query.trigger_type is not None:
        statement = statement.where(SomuaActionORM.trigger_type == query.trigger_type)
    if query.expression is not None:
        statement = statement.where(SomuaActionORM.expression == query.expression)
    if query.text is not None:
        statement = statement.where(
            col(SomuaActionORM.text).contains(query.text, autoescape=True)
        )
    if query.somua_id is not None:
        statement = statement.where(
            col(SomuaActionORM.somua_links).any(
                SomuaActionSomuaLink.somua_id == query.somua_id
            )
        )
    if query.target_somua_id is not None:
        statement = statement.where(
            SomuaActionORM.target_somua_id == query.target_somua_id
        )
    return statement
