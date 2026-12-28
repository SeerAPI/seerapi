import { defineRelations } from "drizzle-orm";
import * as schema from "./schema.js";

export const relations = defineRelations(schema, (r) => ({
	petBaseStats: {
		pet: r.one.pet({
			from: r.petBaseStats.id,
			to: r.pet.id,
			alias: "petBaseStats_id_pet_id"
		}),
		pets: r.many.pet({
			alias: "pet_baseStatsId_petBaseStats_id"
		}),
	},
	pet: {
		petBaseStats: r.many.petBaseStats({
			alias: "petBaseStats_id_pet_id"
		}),
		petYieldingEvs: r.many.petYieldingEv({
			alias: "petYieldingEv_id_pet_id"
		}),
		petDiyStatsRanges: r.many.petDiyStatsRange({
			alias: "petDiyStatsRange_id_pet_id"
		}),
		peakCostPool: r.one.peakCostPool({
			from: r.pet.peakCostPoolId,
			to: r.peakCostPool.id
		}),
		peakPoolVote: r.one.peakPoolVote({
			from: r.pet.peakPoolVoteId,
			to: r.peakPoolVote.id
		}),
		peakExpertPool: r.one.peakExpertPool({
			from: r.pet.peakExpertPoolId,
			to: r.peakExpertPool.id
		}),
		peakPool: r.one.peakPool({
			from: r.pet.peakPoolId,
			to: r.peakPool.id
		}),
		petDiyStatsRange: r.one.petDiyStatsRange({
			from: r.pet.diyStatsId,
			to: r.petDiyStatsRange.id,
			alias: "pet_diyStatsId_petDiyStatsRange_id"
		}),
		petYieldingEv: r.one.petYieldingEv({
			from: r.pet.yieldingEvId,
			to: r.petYieldingEv.id,
			alias: "pet_yieldingEvId_petYieldingEv_id"
		}),
		petBaseStat: r.one.petBaseStats({
			from: r.pet.baseStatsId,
			to: r.petBaseStats.id,
			alias: "pet_baseStatsId_petBaseStats_id"
		}),
		petClass: r.one.petClass({
			from: r.pet.petClassId,
			to: r.petClass.id
		}),
		elementTypeCombination: r.one.elementTypeCombination({
			from: r.pet.typeId,
			to: r.elementTypeCombination.id
		}),
		petMountType: r.one.petMountType({
			from: r.pet.mountTypeId,
			to: r.petMountType.id
		}),
		petVipbuff: r.one.petVipbuff({
			from: r.pet.vipbuffId,
			to: r.petVipbuff.id
		}),
		petGender: r.one.petGender({
			from: r.pet.genderId,
			to: r.petGender.id
		}),
		glossaryEntries: r.many.glossaryEntry(),
		petEncyclopediaEntries: r.many.petEncyclopediaEntry(),
		petArchiveStoryBooks: r.many.petArchiveStoryBook(),
		petSkins: r.many.petSkin(),
		mintmarks: r.many.mintmark(),
		suitBonuses: r.many.suitBonus(),
		soulmarksViaPetAdvance: r.many.soulmark({
			alias: "soulmark_id_pet_id_via_petAdvance"
		}),
		soulmarksViaPetsoulmarklink: r.many.soulmark({
			alias: "soulmark_id_pet_id_via_petsoulmarklink"
		}),
		factorsPetId: r.many.factor({
			alias: "factor_petId_pet_id"
		}),
		factorsNeedPetId: r.many.factor({
			alias: "factor_needPetId_pet_id"
		}),
		skillInPets: r.many.skillInPet(),
		factorDesignDifficultiesViaFactorDesignTask: r.many.factorDesignDifficulty({
			from: r.pet.id.through(r.factorDesignTask.bossPetId),
			to: r.factorDesignDifficulty.id.through(r.factorDesignTask.difficultyId),
			alias: "pet_id_factorDesignDifficulty_id_via_factorDesignTask"
		}),
		factorDesignDifficultiesViaFactordesigndifficultybannedpetlink: r.many.factorDesignDifficulty({
			from: r.pet.id.through(r.factordesigndifficultybannedpetlink.petId),
			to: r.factorDesignDifficulty.id.through(r.factordesigndifficultybannedpetlink.difficultyId),
			alias: "pet_id_factorDesignDifficulty_id_via_factordesigndifficultybannedpetlink"
		}),
	},
	petYieldingEv: {
		pet: r.one.pet({
			from: r.petYieldingEv.id,
			to: r.pet.id,
			alias: "petYieldingEv_id_pet_id"
		}),
		pets: r.many.pet({
			alias: "pet_yieldingEvId_petYieldingEv_id"
		}),
	},
	petDiyStatsRange: {
		pet: r.one.pet({
			from: r.petDiyStatsRange.id,
			to: r.pet.id,
			alias: "petDiyStatsRange_id_pet_id"
		}),
		pets: r.many.pet({
			alias: "pet_diyStatsId_petDiyStatsRange_id"
		}),
	},
	peakCostPool: {
		pets: r.many.pet(),
	},
	peakPoolVote: {
		pets: r.many.pet(),
	},
	peakExpertPool: {
		pets: r.many.pet(),
	},
	peakPool: {
		pets: r.many.pet(),
	},
	petClass: {
		pets: r.many.pet(),
	},
	elementTypeCombination: {
		pets: r.many.pet(),
		skillStoneCategories: r.many.skillStoneCategory(),
		skills: r.many.skill(),
	},
	petMountType: {
		pets: r.many.pet(),
	},
	petVipbuff: {
		pets: r.many.pet(),
	},
	petGender: {
		pets: r.many.pet(),
	},
	eidEffectInUse: {
		eidEffect: r.one.eidEffect({
			from: r.eidEffectInUse.eid,
			to: r.eidEffect.id
		}),
		items: r.many.item({
			from: r.eidEffectInUse.id.through(r.energyBead.effectInUseId),
			to: r.item.id.through(r.energyBead.id)
		}),
		equipBonuses: r.many.equipBonus(),
		suits: r.many.suit({
			from: r.eidEffectInUse.id.through(r.suitBonus.effectInUseId),
			to: r.suit.id.through(r.suitBonus.id)
		}),
		petVariations: r.many.petVariation(),
		petEffectGroups: r.many.petEffectGroup(),
		soulmarks: r.many.soulmark(),
	},
	eidEffect: {
		eidEffectInUses: r.many.eidEffectInUse(),
	},
	skillEffectInUse: {
		skillEffectType: r.one.skillEffectType({
			from: r.skillEffectInUse.effectId,
			to: r.skillEffectType.id
		}),
		gemsSkillEffectInUseId: r.many.gem({
			alias: "gem_skillEffectInUseId_skillEffectInUse_id"
		}),
		gemsViaGemeffectlink: r.many.gem({
			from: r.skillEffectInUse.id.through(r.gemeffectlink.skillEffectInUseId),
			to: r.gem.id.through(r.gemeffectlink.gemId),
			alias: "skillEffectInUse_id_gem_id_via_gemeffectlink"
		}),
		skillsViaSkilleffectlink: r.many.skill({
			from: r.skillEffectInUse.id.through(r.skilleffectlink.effectInUseId),
			to: r.skill.id.through(r.skilleffectlink.skillId),
			alias: "skillEffectInUse_id_skill_id_via_skilleffectlink"
		}),
		skillsViaSkillfriendskilleffectlink: r.many.skill({
			from: r.skillEffectInUse.id.through(r.skillfriendskilleffectlink.effectInUseId),
			to: r.skill.id.through(r.skillfriendskilleffectlink.skillId),
			alias: "skillEffectInUse_id_skill_id_via_skillfriendskilleffectlink"
		}),
		skillStoneEffects: r.many.skillStoneEffect({
			from: r.skillEffectInUse.id.through(r.skillstoneeffectlink.effectInUseId),
			to: r.skillStoneEffect.id.through(r.skillstoneeffectlink.skillStoneEffectId)
		}),
	},
	skillEffectType: {
		skillEffectInUses: r.many.skillEffectInUse(),
		skillEffectTypeTags: r.many.skillEffectTypeTag(),
		skillEffectParams: r.many.skillEffectParam(),
	},
	achievementBranch: {
		achievementType: r.one.achievementType({
			from: r.achievementBranch.typeId,
			to: r.achievementType.id
		}),
		achievements: r.many.achievement(),
	},
	achievementType: {
		achievementBranches: r.many.achievementBranch(),
		achievements: r.many.achievement(),
	},
	autocard: {
		autocard: r.one.autocard({
			from: r.autocard.awakenCardId,
			to: r.autocard.id,
			alias: "autocard_awakenCardId_autocard_id"
		}),
		autocards: r.many.autocard({
			alias: "autocard_awakenCardId_autocard_id"
		}),
		autocardElementType: r.one.autocardElementType({
			from: r.autocard.elementTypeId,
			to: r.autocardElementType.id
		}),
		autocardCardtype: r.one.autocardCardtype({
			from: r.autocard.typeId,
			to: r.autocardCardtype.id
		}),
	},
	autocardElementType: {
		autocards: r.many.autocard(),
		autocardRoles: r.many.autocardRole(),
	},
	autocardCardtype: {
		autocards: r.many.autocard(),
	},
	autocardFieldBuff: {
		autocardField: r.one.autocardField({
			from: r.autocardFieldBuff.fieldId,
			to: r.autocardField.id
		}),
	},
	autocardField: {
		autocardFieldBuffs: r.many.autocardFieldBuff(),
	},
	autocardRole: {
		autocardElementType: r.one.autocardElementType({
			from: r.autocardRole.elementTypeId,
			to: r.autocardElementType.id
		}),
	},
	abnormalEffect: {
		resistanceCategory: r.one.resistanceCategory({
			from: r.abnormalEffect.resistanceId,
			to: r.resistanceCategory.id
		}),
		abnormalEffectTypes: r.many.abnormalEffectType(),
	},
	resistanceCategory: {
		abnormalEffects: r.many.abnormalEffect(),
	},
	signSubitem: {
		sign: r.one.sign({
			from: r.signSubitem.signId,
			to: r.sign.id
		}),
	},
	sign: {
		signSubitems: r.many.signSubitem(),
	},
	glossaryEntry: {
		pets: r.many.pet({
			from: r.glossaryEntry.id.through(r.petglossaryentrylink.glossaryEntryId),
			to: r.pet.id.through(r.petglossaryentrylink.petId)
		}),
	},
	item: {
		itemCategory: r.one.itemCategory({
			from: r.item.categoryId,
			to: r.itemCategory.id
		}),
		eidEffectInUses: r.many.eidEffectInUse(),
		gems: r.many.gem(),
		skillActivationItems: r.many.skillActivationItem(),
		equips: r.many.equip(),
		skillStoneCategories: r.many.skillStoneCategory({
			from: r.item.id.through(r.skillStone.itemId),
			to: r.skillStoneCategory.id.through(r.skillStone.categoryId)
		}),
		factors: r.many.factor(),
	},
	itemCategory: {
		items: r.many.item(),
	},
	gemCategory: {
		gemGenerationCategory: r.one.gemGenerationCategory({
			from: r.gemCategory.generationId,
			to: r.gemGenerationCategory.id
		}),
		gems: r.many.gem(),
	},
	gemGenerationCategory: {
		gemCategories: r.many.gemCategory(),
	},
	petSkinSeriesSubType: {
		petSkinSery: r.one.petSkinSeries({
			from: r.petSkinSeriesSubType.seriesId,
			to: r.petSkinSeries.id
		}),
		petSkins: r.many.petSkin(),
	},
	petSkinSeries: {
		petSkinSeriesSubTypes: r.many.petSkinSeriesSubType(),
		petSkins: r.many.petSkin(),
	},
	petEncyclopediaEntry: {
		pet: r.one.pet({
			from: r.petEncyclopediaEntry.id,
			to: r.pet.id
		}),
	},
	petArchiveStoryBook: {
		pets: r.many.pet({
			from: r.petArchiveStoryBook.id.through(r.petArchiveStoryEntry.bookId),
			to: r.pet.id.through(r.petArchiveStoryEntry.petId)
		}),
	},
	skillEffectTypeTag: {
		skillEffectTypes: r.many.skillEffectType({
			from: r.skillEffectTypeTag.id.through(r.skilleffecttypetaglink.tagId),
			to: r.skillEffectType.id.through(r.skilleffecttypetaglink.effectId)
		}),
	},
	skillEffectParam: {
		skillEffectTypes: r.many.skillEffectType({
			from: r.skillEffectParam.id.through(r.skillEffectParamInType.paramId),
			to: r.skillEffectType.id.through(r.skillEffectParamInType.effectId)
		}),
	},
	mintmark: {
		mintmarkType: r.one.mintmarkType({
			from: r.mintmark.typeId,
			to: r.mintmarkType.id
		}),
		mintmarkMaxAttrs: r.many.mintmarkMaxAttr(),
		pets: r.many.pet({
			from: r.mintmark.id.through(r.petmintmarklink.mintmarkId),
			to: r.pet.id.through(r.petmintmarklink.petId)
		}),
		abilityMintmarkParts: r.many.abilityMintmarkPart(),
		skillMintmarkParts: r.many.skillMintmarkPart(),
		universalMintmarkPartsConnectId: r.many.universalMintmarkPart({
			alias: "universalMintmarkPart_connectId_mintmark_id"
		}),
		universalMintmarkPartsId: r.many.universalMintmarkPart({
			alias: "universalMintmarkPart_id_mintmark_id"
		}),
		skills: r.many.skill({
			from: r.mintmark.id.through(r.skillmintmarklink.mintmarkId),
			to: r.skill.id.through(r.skillmintmarklink.skillId)
		}),
		factorDesigns: r.many.factorDesign(),
	},
	mintmarkType: {
		mintmarks: r.many.mintmark(),
	},
	natureAttr: {
		nature: r.one.nature({
			from: r.natureAttr.id,
			to: r.nature.id
		}),
	},
	nature: {
		natureAttrs: r.many.natureAttr(),
	},
	achievement: {
		achievement: r.one.achievement({
			from: r.achievement.nextLevelAchievementId,
			to: r.achievement.id,
			alias: "achievement_nextLevelAchievementId_achievement_id"
		}),
		achievements: r.many.achievement({
			alias: "achievement_nextLevelAchievementId_achievement_id"
		}),
		achievementBranch: r.one.achievementBranch({
			from: r.achievement.branchId,
			to: r.achievementBranch.id
		}),
		achievementType: r.one.achievementType({
			from: r.achievement.typeId,
			to: r.achievementType.id
		}),
		titleParts: r.many.titlePart(),
		factorDesigns: r.many.factorDesign(),
	},
	abnormalEffectType: {
		abnormalEffects: r.many.abnormalEffect({
			from: r.abnormalEffectType.id.through(r.abnormaleffectcategorylink.typeId),
			to: r.abnormalEffect.id.through(r.abnormaleffectcategorylink.abnormalEffectId)
		}),
	},
	equipBonus: {
		eidEffectInUse: r.one.eidEffectInUse({
			from: r.equipBonus.effectInUseId,
			to: r.eidEffectInUse.id
		}),
		equipBonusAttrs: r.many.equipBonusAttr(),
		equips: r.many.equip(),
	},
	suit: {
		eidEffectInUses: r.many.eidEffectInUse(),
		equips: r.many.equip(),
	},
	gem: {
		skillEffectInUse: r.one.skillEffectInUse({
			from: r.gem.skillEffectInUseId,
			to: r.skillEffectInUse.id,
			alias: "gem_skillEffectInUseId_skillEffectInUse_id"
		}),
		gemCategory: r.one.gemCategory({
			from: r.gem.categoryId,
			to: r.gemCategory.id
		}),
		gem: r.one.gem({
			from: r.gem.nextLevelGemId,
			to: r.gem.id,
			alias: "gem_nextLevelGemId_gem_id"
		}),
		gems: r.many.gem({
			alias: "gem_nextLevelGemId_gem_id"
		}),
		item: r.one.item({
			from: r.gem.id,
			to: r.item.id
		}),
		skillEffectInUses: r.many.skillEffectInUse({
			alias: "skillEffectInUse_id_gem_id_via_gemeffectlink"
		}),
		gemGen1Parts: r.many.gemGen1Part(),
		gemGen2Parts: r.many.gemGen2Part(),
	},
	petVariation: {
		eidEffectInUse: r.one.eidEffectInUse({
			from: r.petVariation.effectInUseId,
			to: r.eidEffectInUse.id
		}),
	},
	petEffectGroup: {
		eidEffectInUses: r.many.eidEffectInUse({
			from: r.petEffectGroup.id.through(r.petEffect.effectGroupId),
			to: r.eidEffectInUse.id.through(r.petEffect.effectInUseId)
		}),
	},
	petSkin: {
		petSkinSeriesSubType: r.one.petSkinSeriesSubType({
			from: r.petSkin.subTypeId,
			to: r.petSkinSeriesSubType.id
		}),
		petSkinSery: r.one.petSkinSeries({
			from: r.petSkin.seriesId,
			to: r.petSkinSeries.id
		}),
		petSkinCategory: r.one.petSkinCategory({
			from: r.petSkin.categoryId,
			to: r.petSkinCategory.id
		}),
		pet: r.one.pet({
			from: r.petSkin.petId,
			to: r.pet.id
		}),
	},
	petSkinCategory: {
		petSkins: r.many.petSkin(),
	},
	soulmark: {
		eidEffectInUses: r.many.eidEffectInUse({
			from: r.soulmark.id.through(r.soulmark.intensifiedToId),
			to: r.eidEffectInUse.id.through(r.soulmark.effectInUseId)
		}),
		petsViaPetAdvance: r.many.pet({
			from: r.soulmark.id.through(r.petAdvance.soulmarkId),
			to: r.pet.id.through(r.petAdvance.petId),
			alias: "soulmark_id_pet_id_via_petAdvance"
		}),
		petsViaPetsoulmarklink: r.many.pet({
			from: r.soulmark.id.through(r.petsoulmarklink.soulmarkId),
			to: r.pet.id.through(r.petsoulmarklink.petId),
			alias: "soulmark_id_pet_id_via_petsoulmarklink"
		}),
		soulmarkTags: r.many.soulmarkTag(),
		factors: r.many.factor(),
	},
	skillActivationItem: {
		item: r.one.item({
			from: r.skillActivationItem.id,
			to: r.item.id
		}),
		skillInPets: r.many.skillInPet(),
	},
	skillStoneCategory: {
		elementTypeCombination: r.one.elementTypeCombination({
			from: r.skillStoneCategory.typeId,
			to: r.elementTypeCombination.id
		}),
		items: r.many.item(),
	},
	mintmarkMaxAttr: {
		mintmark: r.one.mintmark({
			from: r.mintmarkMaxAttr.mintmarkId,
			to: r.mintmark.id
		}),
	},
	abilityMintmarkPart: {
		mintmark: r.one.mintmark({
			from: r.abilityMintmarkPart.id,
			to: r.mintmark.id
		}),
	},
	skillMintmarkPart: {
		mintmark: r.one.mintmark({
			from: r.skillMintmarkPart.id,
			to: r.mintmark.id
		}),
	},
	universalMintmarkPart: {
		mintmarkConnectId: r.one.mintmark({
			from: r.universalMintmarkPart.connectId,
			to: r.mintmark.id,
			alias: "universalMintmarkPart_connectId_mintmark_id"
		}),
		mintmarkClass: r.one.mintmarkClass({
			from: r.universalMintmarkPart.mintmarkClassId,
			to: r.mintmarkClass.id
		}),
		mintmarkId: r.one.mintmark({
			from: r.universalMintmarkPart.id,
			to: r.mintmark.id,
			alias: "universalMintmarkPart_id_mintmark_id"
		}),
		mintmarkBaseAttrs: r.many.mintmarkBaseAttr(),
		mintmarkExtraAttrs: r.many.mintmarkExtraAttr(),
	},
	mintmarkClass: {
		universalMintmarkParts: r.many.universalMintmarkPart(),
	},
	titlePart: {
		achievement: r.one.achievement({
			from: r.titlePart.achievementId,
			to: r.achievement.id
		}),
		titleAttrBonuses: r.many.titleAttrBonus(),
	},
	energyBeadBuffAttr: {
		energyBead: r.one.energyBead({
			from: r.energyBeadBuffAttr.id,
			to: r.energyBead.id
		}),
	},
	energyBead: {
		energyBeadBuffAttrs: r.many.energyBeadBuffAttr(),
	},
	suitBonusAttr: {
		suitBonus: r.one.suitBonus({
			from: r.suitBonusAttr.bonusId,
			to: r.suitBonus.id
		}),
	},
	suitBonus: {
		suitBonusAttrs: r.many.suitBonusAttr(),
		pets: r.many.pet({
			from: r.suitBonus.id.through(r.petsuitlink.suitId),
			to: r.pet.id.through(r.petsuitlink.petId)
		}),
	},
	equipBonusAttr: {
		equipBonus: r.one.equipBonus({
			from: r.equipBonusAttr.bonusId,
			to: r.equipBonus.id
		}),
	},
	equip: {
		equipEffectiveOccasion: r.one.equipEffectiveOccasion({
			from: r.equip.occasionId,
			to: r.equipEffectiveOccasion.id
		}),
		equipBonus: r.one.equipBonus({
			from: r.equip.bonusId,
			to: r.equipBonus.id
		}),
		suit: r.one.suit({
			from: r.equip.suitId,
			to: r.suit.id
		}),
		equipType: r.one.equipType({
			from: r.equip.partTypeId,
			to: r.equipType.id
		}),
		item: r.one.item({
			from: r.equip.id,
			to: r.item.id
		}),
	},
	equipEffectiveOccasion: {
		equips: r.many.equip(),
	},
	equipType: {
		equips: r.many.equip(),
	},
	gemGen1Part: {
		gem: r.one.gem({
			from: r.gemGen1Part.id,
			to: r.gem.id
		}),
	},
	gemGen2Part: {
		gem: r.one.gem({
			from: r.gemGen2Part.id,
			to: r.gem.id
		}),
	},
	soulmarkTag: {
		soulmarks: r.many.soulmark({
			from: r.soulmarkTag.id.through(r.soulmarktaglink.tagId),
			to: r.soulmark.id.through(r.soulmarktaglink.soulmarkId)
		}),
	},
	mintmarkBaseAttr: {
		universalMintmarkPart: r.one.universalMintmarkPart({
			from: r.mintmarkBaseAttr.mintmarkId,
			to: r.universalMintmarkPart.id
		}),
	},
	mintmarkExtraAttr: {
		universalMintmarkPart: r.one.universalMintmarkPart({
			from: r.mintmarkExtraAttr.mintmarkId,
			to: r.universalMintmarkPart.id
		}),
	},
	titleAttrBonus: {
		titlePart: r.one.titlePart({
			from: r.titleAttrBonus.id,
			to: r.titlePart.id
		}),
	},
	petAdvanceBaseStats: {
		petAdvance: r.one.petAdvance({
			from: r.petAdvanceBaseStats.id,
			to: r.petAdvance.id
		}),
	},
	petAdvance: {
		petAdvanceBaseStats: r.many.petAdvanceBaseStats(),
		skills: r.many.skill(),
	},
	skill: {
		petAdvance: r.one.petAdvance({
			from: r.skill.advanceId,
			to: r.petAdvance.id
		}),
		elementTypeCombination: r.one.elementTypeCombination({
			from: r.skill.typeId,
			to: r.elementTypeCombination.id
		}),
		skillCategory: r.one.skillCategory({
			from: r.skill.categoryId,
			to: r.skillCategory.id
		}),
		skillHideEffect: r.one.skillHideEffect({
			from: r.skill.hideEffectId,
			to: r.skillHideEffect.id
		}),
		factors: r.many.factor(),
		skillInPets: r.many.skillInPet(),
		skillEffectInUsesViaSkilleffectlink: r.many.skillEffectInUse({
			alias: "skillEffectInUse_id_skill_id_via_skilleffectlink"
		}),
		skillEffectInUsesViaSkillfriendskilleffectlink: r.many.skillEffectInUse({
			alias: "skillEffectInUse_id_skill_id_via_skillfriendskilleffectlink"
		}),
		mintmarks: r.many.mintmark(),
	},
	skillCategory: {
		skills: r.many.skill(),
	},
	skillHideEffect: {
		skills: r.many.skill(),
	},
	skillStoneEffect: {
		skillStone: r.one.skillStone({
			from: r.skillStoneEffect.skillStoneId,
			to: r.skillStone.id
		}),
		skillEffectInUses: r.many.skillEffectInUse(),
	},
	skillStone: {
		skillStoneEffects: r.many.skillStoneEffect(),
	},
	factor: {
		soulmark: r.one.soulmark({
			from: r.factor.soulmarkId,
			to: r.soulmark.id
		}),
		skill: r.one.skill({
			from: r.factor.skillId,
			to: r.skill.id
		}),
		petPetId: r.one.pet({
			from: r.factor.petId,
			to: r.pet.id,
			alias: "factor_petId_pet_id"
		}),
		petNeedPetId: r.one.pet({
			from: r.factor.needPetId,
			to: r.pet.id,
			alias: "factor_needPetId_pet_id"
		}),
		item: r.one.item({
			from: r.factor.id,
			to: r.item.id
		}),
		factorDesigns: r.many.factorDesign(),
	},
	skillInPet: {
		skillActivationItem: r.one.skillActivationItem({
			from: r.skillInPet.skillActivationItemId,
			to: r.skillActivationItem.id
		}),
		pet: r.one.pet({
			from: r.skillInPet.petId,
			to: r.pet.id
		}),
		skill: r.one.skill({
			from: r.skillInPet.skillId,
			to: r.skill.id
		}),
	},
	factorDesign: {
		mintmark: r.one.mintmark({
			from: r.factorDesign.mintmarkRewardId,
			to: r.mintmark.id
		}),
		factor: r.one.factor({
			from: r.factorDesign.rewardId,
			to: r.factor.id
		}),
		achievement: r.one.achievement({
			from: r.factorDesign.achievementId,
			to: r.achievement.id
		}),
		factorDesignDifficulties: r.many.factorDesignDifficulty(),
		factorDesignRules: r.many.factorDesignRule(),
	},
	factorDesignDifficulty: {
		factorDesign: r.one.factorDesign({
			from: r.factorDesignDifficulty.designId,
			to: r.factorDesign.id
		}),
		petsViaFactorDesignTask: r.many.pet({
			alias: "pet_id_factorDesignDifficulty_id_via_factorDesignTask"
		}),
		factorDesignRules: r.many.factorDesignRule(),
		petsViaFactordesigndifficultybannedpetlink: r.many.pet({
			alias: "pet_id_factorDesignDifficulty_id_via_factordesigndifficultybannedpetlink"
		}),
	},
	factorDesignRule: {
		factorDesign: r.one.factorDesign({
			from: r.factorDesignRule.designId,
			to: r.factorDesign.id
		}),
		factorDesignDifficulties: r.many.factorDesignDifficulty({
			from: r.factorDesignRule.id.through(r.factordesigndifficultyrulelink.ruleId),
			to: r.factorDesignDifficulty.id.through(r.factordesigndifficultyrulelink.difficultyId)
		}),
	},
}))