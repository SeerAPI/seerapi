# 由 scripts/generate_conversion_types.py 生成，请勿手动修改。

from collections.abc import Mapping, Sequence
from typing import overload

from sqlalchemy.ext.asyncio import AsyncSession

from seerapi_models import achievement as _achievement
from seerapi_models import activity as _activity
from seerapi_models import common as _common
from seerapi_models import decoration as _decoration
from seerapi_models import element_type as _element_type
from seerapi_models import error_code as _error_code
from seerapi_models import factor_design as _factor_design
from seerapi_models import glossary as _glossary
from seerapi_models import metadata as _metadata
from seerapi_models import mintmark as _mintmark
from seerapi_models import skill as _skill
from seerapi_models.autocard import card as _autocard_card
from seerapi_models.autocard import element_type as _autocard_element_type
from seerapi_models.autocard import field_buff as _autocard_field_buff
from seerapi_models.autocard import role as _autocard_role
from seerapi_models.core.assets import AssetPlatform
from seerapi_models.effect import abnormal as _effect_abnormal
from seerapi_models.effect import buff as _effect_buff
from seerapi_models.effect import field_effect as _effect_field_effect
from seerapi_models.effect import sign as _effect_sign
from seerapi_models.items import _common as _items__common
from seerapi_models.items import enegry_bead as _items_enegry_bead
from seerapi_models.items import equip as _items_equip
from seerapi_models.items import factor as _items_factor
from seerapi_models.items import mintmark_gem as _items_mintmark_gem
from seerapi_models.items import skill_activation_item as _items_skill_activation_item
from seerapi_models.items import skill_stone as _items_skill_stone
from seerapi_models.peak import peak as _peak_peak
from seerapi_models.peak import peak_cost as _peak_peak_cost
from seerapi_models.peak import peak_pool as _peak_peak_pool
from seerapi_models.pet import nature as _pet_nature
from seerapi_models.pet import pet as _pet_pet
from seerapi_models.pet import pet_advance as _pet_pet_advance
from seerapi_models.pet import pet_effect as _pet_pet_effect
from seerapi_models.pet import pet_partner as _pet_pet_partner
from seerapi_models.pet import pet_skin as _pet_pet_skin
from seerapi_models.pet import petbook as _pet_petbook
from seerapi_models.pet import soulmark as _pet_soulmark
from seerapi_models.somua import ability as _somua_ability
from seerapi_models.somua import achievement as _somua_achievement
from seerapi_models.somua import action as _somua_action
from seerapi_models.somua import attribute_tier as _somua_attribute_tier
from seerapi_models.somua import gene as _somua_gene
from seerapi_models.somua import nature as _somua_nature
from seerapi_models.somua import ranking as _somua_ranking
from seerapi_models.somua import somua as _somua_somua
from seerapi_models.somua import soulmark as _somua_soulmark
from seerapi_models.somua import status_effect as _somua_status_effect

from .registry import ConversionInfo as ConversionInfo
from .registry import get_conversions as get_conversions
from .state import APIConversionError as APIConversionError

@overload
async def to_api(
    source: _mintmark.AbilityPartORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _mintmark.AbilityMintmark: ...

@overload
async def to_api(
    source: Sequence[_mintmark.AbilityPartORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_mintmark.AbilityMintmark]: ...

@overload
async def to_api(
    source: _effect_abnormal.AbnormalEffectCategoryORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _effect_abnormal.AbnormalEffectCategory: ...

@overload
async def to_api(
    source: Sequence[_effect_abnormal.AbnormalEffectCategoryORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_effect_abnormal.AbnormalEffectCategory]: ...

@overload
async def to_api(
    source: _effect_abnormal.AbnormalEffectORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _effect_abnormal.AbnormalEffect: ...

@overload
async def to_api(
    source: Sequence[_effect_abnormal.AbnormalEffectORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_effect_abnormal.AbnormalEffect]: ...

@overload
async def to_api(
    source: _achievement.AchievementBranchORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _achievement.AchievementBranch: ...

@overload
async def to_api(
    source: Sequence[_achievement.AchievementBranchORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_achievement.AchievementBranch]: ...

@overload
async def to_api(
    source: _achievement.AchievementORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _achievement.Achievement: ...

@overload
async def to_api(
    source: Sequence[_achievement.AchievementORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_achievement.Achievement]: ...

@overload
async def to_api(
    source: _achievement.AchievementTypeORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _achievement.AchievementType: ...

@overload
async def to_api(
    source: Sequence[_achievement.AchievementTypeORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_achievement.AchievementType]: ...

@overload
async def to_api(
    source: _activity.ActivityORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _activity.Activity: ...

@overload
async def to_api(
    source: Sequence[_activity.ActivityORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_activity.Activity]: ...

@overload
async def to_api(
    source: _metadata.ApiMetadataORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _metadata.ApiMetadata: ...

@overload
async def to_api(
    source: Sequence[_metadata.ApiMetadataORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_metadata.ApiMetadata]: ...

@overload
async def to_api(
    source: _autocard_card.AutocardCardTypeORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _autocard_card.AutocardCardType: ...

@overload
async def to_api(
    source: Sequence[_autocard_card.AutocardCardTypeORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_autocard_card.AutocardCardType]: ...

@overload
async def to_api(
    source: _autocard_element_type.AutocardElementTypeORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _autocard_element_type.AutocardElementType: ...

@overload
async def to_api(
    source: Sequence[_autocard_element_type.AutocardElementTypeORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_autocard_element_type.AutocardElementType]: ...

@overload
async def to_api(
    source: _autocard_field_buff.AutocardFieldBuffORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _autocard_field_buff.Buff: ...

@overload
async def to_api(
    source: Sequence[_autocard_field_buff.AutocardFieldBuffORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_autocard_field_buff.Buff]: ...

@overload
async def to_api(
    source: _autocard_field_buff.AutocardFieldORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _autocard_field_buff.AutocardField: ...

@overload
async def to_api(
    source: Sequence[_autocard_field_buff.AutocardFieldORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_autocard_field_buff.AutocardField]: ...

@overload
async def to_api(
    source: _autocard_card.AutocardORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _autocard_card.Autocard: ...

@overload
async def to_api(
    source: Sequence[_autocard_card.AutocardORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_autocard_card.Autocard]: ...

@overload
async def to_api(
    source: _autocard_role.AutocardRoleORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _autocard_role.AutocardRole: ...

@overload
async def to_api(
    source: Sequence[_autocard_role.AutocardRoleORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_autocard_role.AutocardRole]: ...

@overload
async def to_api(
    source: _decoration.AvatarFrameORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _decoration.AvatarFrame: ...

@overload
async def to_api(
    source: Sequence[_decoration.AvatarFrameORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_decoration.AvatarFrame]: ...

@overload
async def to_api(
    source: _decoration.AvatarHeadORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _decoration.AvatarHead: ...

@overload
async def to_api(
    source: Sequence[_decoration.AvatarHeadORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_decoration.AvatarHead]: ...

@overload
async def to_api(
    source: _effect_buff.BuffORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _effect_buff.Buff: ...

@overload
async def to_api(
    source: Sequence[_effect_buff.BuffORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_effect_buff.Buff]: ...

@overload
async def to_api(
    source: _pet_pet.DiyStatsRangeORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet.DiyStatsRange: ...

@overload
async def to_api(
    source: Sequence[_pet_pet.DiyStatsRangeORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet.DiyStatsRange]: ...

@overload
async def to_api(
    source: _common.EidEffectInUseORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _common.EidEffectInUse: ...

@overload
async def to_api(
    source: Sequence[_common.EidEffectInUseORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_common.EidEffectInUse]: ...

@overload
async def to_api(
    source: _common.EidEffectORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _common.EidEffect: ...

@overload
async def to_api(
    source: Sequence[_common.EidEffectORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_common.EidEffect]: ...

@overload
async def to_api(
    source: _element_type.ElementTypeORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _element_type.ElementType: ...

@overload
async def to_api(
    source: Sequence[_element_type.ElementTypeORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_element_type.ElementType]: ...

@overload
async def to_api(
    source: _element_type.ElementTypeRelationORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _element_type.ElementTypeRelation: ...

@overload
async def to_api(
    source: Sequence[_element_type.ElementTypeRelationORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_element_type.ElementTypeRelation]: ...

@overload
async def to_api(
    source: _decoration.EmojiORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _decoration.Emoji: ...

@overload
async def to_api(
    source: Sequence[_decoration.EmojiORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_decoration.Emoji]: ...

@overload
async def to_api(
    source: _items_enegry_bead.EnergyBeadORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_enegry_bead.EnergyBead: ...

@overload
async def to_api(
    source: Sequence[_items_enegry_bead.EnergyBeadORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_enegry_bead.EnergyBead]: ...

@overload
async def to_api(
    source: _items_equip.EquipBonusORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_equip.EquipBonus: ...

@overload
async def to_api(
    source: Sequence[_items_equip.EquipBonusORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_equip.EquipBonus]: ...

@overload
async def to_api(
    source: _items_equip.EquipEffectiveOccasionORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_equip.EquipEffectiveOccasion: ...

@overload
async def to_api(
    source: Sequence[_items_equip.EquipEffectiveOccasionORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_equip.EquipEffectiveOccasion]: ...

@overload
async def to_api(
    source: _items_equip.EquipORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_equip.Equip: ...

@overload
async def to_api(
    source: Sequence[_items_equip.EquipORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_equip.Equip]: ...

@overload
async def to_api(
    source: _items_equip.EquipTypeORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_equip.EquipType: ...

@overload
async def to_api(
    source: Sequence[_items_equip.EquipTypeORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_equip.EquipType]: ...

@overload
async def to_api(
    source: _error_code.ErrorCodeORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _error_code.ErrorCode: ...

@overload
async def to_api(
    source: Sequence[_error_code.ErrorCodeORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_error_code.ErrorCode]: ...

@overload
async def to_api(
    source: _factor_design.FactorDesignDifficultyORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _factor_design.FactorDesignDifficulty: ...

@overload
async def to_api(
    source: Sequence[_factor_design.FactorDesignDifficultyORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_factor_design.FactorDesignDifficulty]: ...

@overload
async def to_api(
    source: _factor_design.FactorDesignORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _factor_design.FactorDesign: ...

@overload
async def to_api(
    source: Sequence[_factor_design.FactorDesignORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_factor_design.FactorDesign]: ...

@overload
async def to_api(
    source: _factor_design.FactorDesignRuleORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _factor_design.FactorDesignRule: ...

@overload
async def to_api(
    source: Sequence[_factor_design.FactorDesignRuleORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_factor_design.FactorDesignRule]: ...

@overload
async def to_api(
    source: _factor_design.FactorDesignTaskORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _factor_design.FactorDesignTask: ...

@overload
async def to_api(
    source: Sequence[_factor_design.FactorDesignTaskORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_factor_design.FactorDesignTask]: ...

@overload
async def to_api(
    source: _items_factor.FactorORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_factor.Factor: ...

@overload
async def to_api(
    source: Sequence[_items_factor.FactorORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_factor.Factor]: ...

@overload
async def to_api(
    source: _effect_field_effect.FieldEffectORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _effect_field_effect.FieldEffect: ...

@overload
async def to_api(
    source: Sequence[_effect_field_effect.FieldEffectORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_effect_field_effect.FieldEffect]: ...

@overload
async def to_api(
    source: _items_mintmark_gem.GemCategoryORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_mintmark_gem.GemCategory: ...

@overload
async def to_api(
    source: Sequence[_items_mintmark_gem.GemCategoryORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_mintmark_gem.GemCategory]: ...

@overload
async def to_api(
    source: _items_mintmark_gem.GemGen1PartORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_mintmark_gem.GemGen1: ...

@overload
async def to_api(
    source: Sequence[_items_mintmark_gem.GemGen1PartORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_mintmark_gem.GemGen1]: ...

@overload
async def to_api(
    source: _items_mintmark_gem.GemGen2PartORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_mintmark_gem.GemGen2: ...

@overload
async def to_api(
    source: Sequence[_items_mintmark_gem.GemGen2PartORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_mintmark_gem.GemGen2]: ...

@overload
async def to_api(
    source: _items_mintmark_gem.GemORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_mintmark_gem.Gem: ...

@overload
async def to_api(
    source: Sequence[_items_mintmark_gem.GemORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_mintmark_gem.Gem]: ...

@overload
async def to_api(
    source: _glossary.GlossaryEntryORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _glossary.GlossaryEntry: ...

@overload
async def to_api(
    source: Sequence[_glossary.GlossaryEntryORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_glossary.GlossaryEntry]: ...

@overload
async def to_api(
    source: _decoration.HomepageBackgroundORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _decoration.HomepageBackground: ...

@overload
async def to_api(
    source: Sequence[_decoration.HomepageBackgroundORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_decoration.HomepageBackground]: ...

@overload
async def to_api(
    source: _items__common.ItemCategoryORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items__common.ItemCategory: ...

@overload
async def to_api(
    source: Sequence[_items__common.ItemCategoryORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items__common.ItemCategory]: ...

@overload
async def to_api(
    source: _items__common.ItemORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items__common.Item: ...

@overload
async def to_api(
    source: Sequence[_items__common.ItemORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items__common.Item]: ...

@overload
async def to_api(
    source: _mintmark.MintmarkClassCategoryORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _mintmark.MintmarkClassCategory: ...

@overload
async def to_api(
    source: Sequence[_mintmark.MintmarkClassCategoryORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_mintmark.MintmarkClassCategory]: ...

@overload
async def to_api(
    source: _mintmark.MintmarkORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _mintmark.Mintmark: ...

@overload
async def to_api(
    source: Sequence[_mintmark.MintmarkORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_mintmark.Mintmark]: ...

@overload
async def to_api(
    source: _mintmark.MintmarkTypeORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _mintmark.MintmarkType: ...

@overload
async def to_api(
    source: Sequence[_mintmark.MintmarkTypeORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_mintmark.MintmarkType]: ...

@overload
async def to_api(
    source: _decoration.NamecardBackgroundORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _decoration.NamecardBackground: ...

@overload
async def to_api(
    source: Sequence[_decoration.NamecardBackgroundORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_decoration.NamecardBackground]: ...

@overload
async def to_api(
    source: _pet_nature.NatureORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_nature.Nature: ...

@overload
async def to_api(
    source: Sequence[_pet_nature.NatureORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_nature.Nature]: ...

@overload
async def to_api(
    source: _decoration.NicknameBackgroundORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _decoration.NicknameBackground: ...

@overload
async def to_api(
    source: Sequence[_decoration.NicknameBackgroundORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_decoration.NicknameBackground]: ...

@overload
async def to_api(
    source: _peak_peak_cost.PeakCostPoolORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _peak_peak_cost.PeakCostPool: ...

@overload
async def to_api(
    source: Sequence[_peak_peak_cost.PeakCostPoolORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_peak_peak_cost.PeakCostPool]: ...

@overload
async def to_api(
    source: _peak_peak_pool.PeakExpertPoolORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _peak_peak_pool.PeakExpertPool: ...

@overload
async def to_api(
    source: Sequence[_peak_peak_pool.PeakExpertPoolORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_peak_peak_pool.PeakExpertPool]: ...

@overload
async def to_api(
    source: _peak_peak_pool.PeakPoolORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _peak_peak_pool.PeakPool: ...

@overload
async def to_api(
    source: Sequence[_peak_peak_pool.PeakPoolORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_peak_peak_pool.PeakPool]: ...

@overload
async def to_api(
    source: _peak_peak_pool.PeakPoolVoteORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _peak_peak_pool.PeakPoolVote: ...

@overload
async def to_api(
    source: Sequence[_peak_peak_pool.PeakPoolVoteORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_peak_peak_pool.PeakPoolVote]: ...

@overload
async def to_api(
    source: _peak_peak.PeakSeasonORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _peak_peak.PeakSeason: ...

@overload
async def to_api(
    source: Sequence[_peak_peak.PeakSeasonORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_peak_peak.PeakSeason]: ...

@overload
async def to_api(
    source: _pet_pet_advance.PetAdvanceORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet_advance.PetAdvance: ...

@overload
async def to_api(
    source: Sequence[_pet_pet_advance.PetAdvanceORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet_advance.PetAdvance]: ...

@overload
async def to_api(
    source: _pet_petbook.PetArchiveStoryBookORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_petbook.PetArchiveStoryBook: ...

@overload
async def to_api(
    source: Sequence[_pet_petbook.PetArchiveStoryBookORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_petbook.PetArchiveStoryBook]: ...

@overload
async def to_api(
    source: _pet_petbook.PetArchiveStoryEntryORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_petbook.PetArchiveStoryEntry: ...

@overload
async def to_api(
    source: Sequence[_pet_petbook.PetArchiveStoryEntryORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_petbook.PetArchiveStoryEntry]: ...

@overload
async def to_api(
    source: _pet_pet.PetClassORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet.PetClass: ...

@overload
async def to_api(
    source: Sequence[_pet_pet.PetClassORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet.PetClass]: ...

@overload
async def to_api(
    source: _pet_pet_effect.PetEffectGroupORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet_effect.PetEffectGroup: ...

@overload
async def to_api(
    source: Sequence[_pet_pet_effect.PetEffectGroupORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet_effect.PetEffectGroup]: ...

@overload
async def to_api(
    source: _pet_pet_effect.PetEffectORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet_effect.PetEffect: ...

@overload
async def to_api(
    source: Sequence[_pet_pet_effect.PetEffectORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet_effect.PetEffect]: ...

@overload
async def to_api(
    source: _pet_petbook.PetEncyclopediaEntryORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_petbook.PetEncyclopediaEntry: ...

@overload
async def to_api(
    source: Sequence[_pet_petbook.PetEncyclopediaEntryORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_petbook.PetEncyclopediaEntry]: ...

@overload
async def to_api(
    source: _pet_pet.PetGenderORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet.PetGender: ...

@overload
async def to_api(
    source: Sequence[_pet_pet.PetGenderORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet.PetGender]: ...

@overload
async def to_api(
    source: _pet_pet.PetMountTypeORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet.PetMountType: ...

@overload
async def to_api(
    source: Sequence[_pet_pet.PetMountTypeORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet.PetMountType]: ...

@overload
async def to_api(
    source: _pet_pet.PetORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet.Pet: ...

@overload
async def to_api(
    source: Sequence[_pet_pet.PetORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet.Pet]: ...

@overload
async def to_api(
    source: _pet_pet_partner.PetPartnerCategoryORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet_partner.PetPartnerCategory: ...

@overload
async def to_api(
    source: Sequence[_pet_pet_partner.PetPartnerCategoryORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet_partner.PetPartnerCategory]: ...

@overload
async def to_api(
    source: _pet_pet_partner.PetPartnerMemberORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet_partner.PetPartnerMember: ...

@overload
async def to_api(
    source: Sequence[_pet_pet_partner.PetPartnerMemberORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet_partner.PetPartnerMember]: ...

@overload
async def to_api(
    source: _pet_pet_partner.PetPartnerORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet_partner.PetPartner: ...

@overload
async def to_api(
    source: Sequence[_pet_pet_partner.PetPartnerORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet_partner.PetPartner]: ...

@overload
async def to_api(
    source: _pet_pet_skin.PetSkinCategoryORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet_skin.PetSkinCategory: ...

@overload
async def to_api(
    source: Sequence[_pet_pet_skin.PetSkinCategoryORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet_skin.PetSkinCategory]: ...

@overload
async def to_api(
    source: _pet_pet_skin.PetSkinORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet_skin.PetSkin: ...

@overload
async def to_api(
    source: Sequence[_pet_pet_skin.PetSkinORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet_skin.PetSkin]: ...

@overload
async def to_api(
    source: _pet_pet_skin.PetSkinSeriesORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet_skin.PetSkinSeries: ...

@overload
async def to_api(
    source: Sequence[_pet_pet_skin.PetSkinSeriesORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet_skin.PetSkinSeries]: ...

@overload
async def to_api(
    source: _pet_pet_skin.PetSkinSeriesSubTypeORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet_skin.PetSkinSeriesSubType: ...

@overload
async def to_api(
    source: Sequence[_pet_pet_skin.PetSkinSeriesSubTypeORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet_skin.PetSkinSeriesSubType]: ...

@overload
async def to_api(
    source: _pet_pet.PetVipBuffORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet.PetVipBuff: ...

@overload
async def to_api(
    source: Sequence[_pet_pet.PetVipBuffORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet.PetVipBuff]: ...

@overload
async def to_api(
    source: _effect_abnormal.ResistanceCategoryORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _effect_abnormal.ResistanceCategory: ...

@overload
async def to_api(
    source: Sequence[_effect_abnormal.ResistanceCategoryORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_effect_abnormal.ResistanceCategory]: ...

@overload
async def to_api(
    source: _effect_sign.SignORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _effect_sign.Sign: ...

@overload
async def to_api(
    source: Sequence[_effect_sign.SignORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_effect_sign.Sign]: ...

@overload
async def to_api(
    source: _effect_sign.SignSubitemORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _effect_sign.SignSubitem: ...

@overload
async def to_api(
    source: Sequence[_effect_sign.SignSubitemORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_effect_sign.SignSubitem]: ...

@overload
async def to_api(
    source: _common.SixAttributesORMBase,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _common.SixAttributes: ...

@overload
async def to_api(
    source: Sequence[_common.SixAttributesORMBase],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_common.SixAttributes]: ...

@overload
async def to_api(
    source: _items_skill_activation_item.SkillActivationItemORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_skill_activation_item.SkillActivationItem: ...

@overload
async def to_api(
    source: Sequence[_items_skill_activation_item.SkillActivationItemORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_skill_activation_item.SkillActivationItem]: ...

@overload
async def to_api(
    source: _skill.SkillCategoryORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _skill.SkillCategory: ...

@overload
async def to_api(
    source: Sequence[_skill.SkillCategoryORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_skill.SkillCategory]: ...

@overload
async def to_api(
    source: _common.SkillEffectInUseORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _common.SkillEffectInUse: ...

@overload
async def to_api(
    source: Sequence[_common.SkillEffectInUseORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_common.SkillEffectInUse]: ...

@overload
async def to_api(
    source: _skill.SkillEffectParamInTypeORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _skill.SkillEffectParamInType: ...

@overload
async def to_api(
    source: Sequence[_skill.SkillEffectParamInTypeORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_skill.SkillEffectParamInType]: ...

@overload
async def to_api(
    source: _skill.SkillEffectParamORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _skill.SkillEffectParam: ...

@overload
async def to_api(
    source: Sequence[_skill.SkillEffectParamORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_skill.SkillEffectParam]: ...

@overload
async def to_api(
    source: _skill.SkillEffectTypeORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _skill.SkillEffectType: ...

@overload
async def to_api(
    source: Sequence[_skill.SkillEffectTypeORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_skill.SkillEffectType]: ...

@overload
async def to_api(
    source: _skill.SkillEffectTypeTagORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _skill.SkillEffectTypeTag: ...

@overload
async def to_api(
    source: Sequence[_skill.SkillEffectTypeTagORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_skill.SkillEffectTypeTag]: ...

@overload
async def to_api(
    source: _skill.SkillHideEffectORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _skill.SkillHideEffect: ...

@overload
async def to_api(
    source: Sequence[_skill.SkillHideEffectORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_skill.SkillHideEffect]: ...

@overload
async def to_api(
    source: _pet_pet.SkillInPetORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet.SkillInPet: ...

@overload
async def to_api(
    source: Sequence[_pet_pet.SkillInPetORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet.SkillInPet]: ...

@overload
async def to_api(
    source: _skill.SkillORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _skill.Skill: ...

@overload
async def to_api(
    source: Sequence[_skill.SkillORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_skill.Skill]: ...

@overload
async def to_api(
    source: _mintmark.SkillPartORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _mintmark.SkillMintmark: ...

@overload
async def to_api(
    source: Sequence[_mintmark.SkillPartORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_mintmark.SkillMintmark]: ...

@overload
async def to_api(
    source: _items_skill_stone.SkillStoneCategoryORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_skill_stone.SkillStoneCategory: ...

@overload
async def to_api(
    source: Sequence[_items_skill_stone.SkillStoneCategoryORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_skill_stone.SkillStoneCategory]: ...

@overload
async def to_api(
    source: _items_skill_stone.SkillStoneEffectORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_skill_stone.SkillStoneEffect: ...

@overload
async def to_api(
    source: Sequence[_items_skill_stone.SkillStoneEffectORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_skill_stone.SkillStoneEffect]: ...

@overload
async def to_api(
    source: _items_skill_stone.SkillStoneORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_skill_stone.SkillStone: ...

@overload
async def to_api(
    source: Sequence[_items_skill_stone.SkillStoneORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_skill_stone.SkillStone]: ...

@overload
async def to_api(
    source: _somua_ability.SomuaAbilityORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _somua_ability.SomuaAbility: ...

@overload
async def to_api(
    source: Sequence[_somua_ability.SomuaAbilityORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_somua_ability.SomuaAbility]: ...

@overload
async def to_api(
    source: _somua_ability.SomuaAbilityTagORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _somua_ability.SomuaAbilityTag: ...

@overload
async def to_api(
    source: Sequence[_somua_ability.SomuaAbilityTagORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_somua_ability.SomuaAbilityTag]: ...

@overload
async def to_api(
    source: _somua_achievement.SomuaAchievementORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _somua_achievement.SomuaAchievement: ...

@overload
async def to_api(
    source: Sequence[_somua_achievement.SomuaAchievementORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_somua_achievement.SomuaAchievement]: ...

@overload
async def to_api(
    source: _somua_achievement.SomuaAchievementTypeORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _somua_achievement.SomuaAchievementType: ...

@overload
async def to_api(
    source: Sequence[_somua_achievement.SomuaAchievementTypeORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_somua_achievement.SomuaAchievementType]: ...

@overload
async def to_api(
    source: _somua_action.SomuaActionORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _somua_action.SomuaAction: ...

@overload
async def to_api(
    source: Sequence[_somua_action.SomuaActionORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_somua_action.SomuaAction]: ...

@overload
async def to_api(
    source: _somua_attribute_tier.SomuaAttributeTierORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _somua_attribute_tier.SomuaAttributeTier: ...

@overload
async def to_api(
    source: Sequence[_somua_attribute_tier.SomuaAttributeTierORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_somua_attribute_tier.SomuaAttributeTier]: ...

@overload
async def to_api(
    source: _somua_soulmark.SomuaCombatStyleORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _somua_soulmark.SomuaCombatStyle: ...

@overload
async def to_api(
    source: Sequence[_somua_soulmark.SomuaCombatStyleORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_somua_soulmark.SomuaCombatStyle]: ...

@overload
async def to_api(
    source: _somua_gene.SomuaGeneORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _somua_gene.SomuaGene: ...

@overload
async def to_api(
    source: Sequence[_somua_gene.SomuaGeneORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_somua_gene.SomuaGene]: ...

@overload
async def to_api(
    source: _somua_nature.SomuaNatureORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _somua_nature.SomuaNature: ...

@overload
async def to_api(
    source: Sequence[_somua_nature.SomuaNatureORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_somua_nature.SomuaNature]: ...

@overload
async def to_api(
    source: _somua_somua.SomuaORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _somua_somua.Somua: ...

@overload
async def to_api(
    source: Sequence[_somua_somua.SomuaORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_somua_somua.Somua]: ...

@overload
async def to_api(
    source: _somua_ranking.SomuaRankingORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _somua_ranking.SomuaRanking: ...

@overload
async def to_api(
    source: Sequence[_somua_ranking.SomuaRankingORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_somua_ranking.SomuaRanking]: ...

@overload
async def to_api(
    source: _somua_soulmark.SomuaSoulmarkORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _somua_soulmark.SomuaSoulmark: ...

@overload
async def to_api(
    source: Sequence[_somua_soulmark.SomuaSoulmarkORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_somua_soulmark.SomuaSoulmark]: ...

@overload
async def to_api(
    source: _somua_status_effect.SomuaStatusEffectORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _somua_status_effect.SomuaStatusEffect: ...

@overload
async def to_api(
    source: Sequence[_somua_status_effect.SomuaStatusEffectORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_somua_status_effect.SomuaStatusEffect]: ...

@overload
async def to_api(
    source: _pet_soulmark.SoulmarkORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_soulmark.Soulmark: ...

@overload
async def to_api(
    source: Sequence[_pet_soulmark.SoulmarkORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_soulmark.Soulmark]: ...

@overload
async def to_api(
    source: _pet_soulmark.SoulmarkTagORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_soulmark.SoulmarkTagCategory: ...

@overload
async def to_api(
    source: Sequence[_pet_soulmark.SoulmarkTagORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_soulmark.SoulmarkTagCategory]: ...

@overload
async def to_api(
    source: _items_equip.SuitBonusORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_equip.SuitBonus: ...

@overload
async def to_api(
    source: Sequence[_items_equip.SuitBonusORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_equip.SuitBonus]: ...

@overload
async def to_api(
    source: _items_equip.SuitORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _items_equip.Suit: ...

@overload
async def to_api(
    source: Sequence[_items_equip.SuitORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_items_equip.Suit]: ...

@overload
async def to_api(
    source: _achievement.TitlePartORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _achievement.Title: ...

@overload
async def to_api(
    source: Sequence[_achievement.TitlePartORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_achievement.Title]: ...

@overload
async def to_api(
    source: _element_type.TypeCombinationORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _element_type.TypeCombination: ...

@overload
async def to_api(
    source: Sequence[_element_type.TypeCombinationORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_element_type.TypeCombination]: ...

@overload
async def to_api(
    source: _mintmark.UniversalPartORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _mintmark.UniversalMintmark: ...

@overload
async def to_api(
    source: Sequence[_mintmark.UniversalPartORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_mintmark.UniversalMintmark]: ...

@overload
async def to_api(
    source: _pet_pet_effect.VariationEffectORM,
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> _pet_pet_effect.VariationEffect: ...

@overload
async def to_api(
    source: Sequence[_pet_pet_effect.VariationEffectORM],
    *,
    session: AsyncSession | None = None,
    asset_base_urls: Mapping[AssetPlatform, str] | None = None,
    include_asset_urls: bool = True,
) -> list[_pet_pet_effect.VariationEffect]: ...
