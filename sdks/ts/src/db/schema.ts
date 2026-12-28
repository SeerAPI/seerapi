import { sqliteTable, foreignKey, type AnySQLiteColumn, primaryKey, index, text, integer, numeric, customType, real } from "drizzle-orm/sqlite-core"
import { sql } from "drizzle-orm"

export const resourceHash = sqliteTable("resource_hash", {
	resourceName: text("resource_name").primaryKey(),
	contentHash: text("content_hash").notNull(),
	itemCount: integer("item_count").notNull(),
});

export const apiMetadata = sqliteTable("api_metadata", {
	apiUrl: text("api_url").notNull(),
	apiVersion: text("api_version").notNull(),
	generatorName: text("generator_name").notNull(),
	generatorVersion: text("generator_version").notNull(),
	generateTime: numeric("generate_time").notNull(),
	dataSource: text("data_source").notNull(),
	dataVersion: text("data_version").notNull(),
	patchSource: text("patch_source").notNull(),
	patchVersion: text("patch_version").notNull(),
	snapshotHash: text("snapshot_hash").notNull(),
	id: integer().primaryKey(),
});

export const eidEffect = sqliteTable("eid_effect", {
	id: integer().primaryKey(),
	argsNum: integer("args_num").notNull(),
});

export const achievementType = sqliteTable("achievement_type", {
	id: integer().primaryKey(),
	name: text().notNull(),
	pointTotal: integer("point_total").notNull(),
});

export const activity = sqliteTable("activity", {
	id: integer().primaryKey(),
	name: text().notNull(),
	startTime: numeric("start_time"),
	endTime: numeric("end_time"),
	isShow: numeric("is_show").notNull(),
	sortOrder: integer("sort_order").notNull(),
	typeId: integer("type_id").notNull(),
});

export const autocardElementType = sqliteTable("autocard_element_type", {
	id: integer().primaryKey(),
	name: text().notNull(),
});

export const autocardCardtype = sqliteTable("autocard_cardtype", {
	id: integer().primaryKey(),
	name: text().notNull(),
});

export const autocardField = sqliteTable("autocard_field", {
	id: integer().primaryKey(),
	name: text().notNull(),
});

export const avatarHead = sqliteTable("avatar_head", {
	id: integer().primaryKey(),
	name: text().notNull(),
	desc: text().notNull(),
	iconId: integer("icon_id").notNull(),
	iconPath: text("icon_path"),
});

export const avatarFrame = sqliteTable("avatar_frame", {
	id: integer().primaryKey(),
	name: text().notNull(),
	desc: text().notNull(),
	iconId: integer("icon_id").notNull(),
	iconPath: text("icon_path"),
});

export const namecardBackground = sqliteTable("namecard_background", {
	id: integer().primaryKey(),
	name: text().notNull(),
	desc: text().notNull(),
	iconId: integer("icon_id").notNull(),
	iconPath: text("icon_path"),
	thumbnailPath: text("thumbnail_path"),
});

export const nicknameBackground = sqliteTable("nickname_background", {
	id: integer().primaryKey(),
	name: text().notNull(),
	desc: text().notNull(),
	iconId: integer("icon_id").notNull(),
	iconPath: text("icon_path"),
});

export const homepageBackground = sqliteTable("homepage_background", {
	id: integer().primaryKey(),
	name: text().notNull(),
	desc: text().notNull(),
	iconId: integer("icon_id").notNull(),
});

export const emoji = sqliteTable("emoji", {
	id: integer().primaryKey(),
	name: text().notNull(),
	desc: text().notNull(),
	iconId: integer("icon_id").notNull(),
	iconPath: text("icon_path"),
});

export const resistanceCategory = sqliteTable("resistance_category", {
	id: integer().primaryKey(),
	name: text().notNull(),
});

export const abnormalEffectType = sqliteTable("abnormal_effect_type", {
	id: integer().primaryKey(),
	name: text().notNull(),
});

export const buff = sqliteTable("buff", {
	id: integer().primaryKey(),
	iconPaths: customType({ dataType: () => 'JSON' })("icon_paths").notNull(),
	desc: text().notNull(),
	tag: text().notNull(),
	descTag: text("desc_tag"),
	buffType: integer("buff_type").notNull(),
	icon: customType({ dataType: () => 'JSON' })().notNull(),
});

export const fieldEffect = sqliteTable("field_effect", {
	id: integer().primaryKey(),
	name: text().notNull(),
	desc: text().notNull(),
	type: integer().notNull(),
});

export const sign = sqliteTable("sign", {
	id: integer().primaryKey(),
	iconPath: text("icon_path"),
	name: text().notNull(),
	desc: text(),
	sort: integer().notNull(),
	isShowNum: numeric("is_show_num").notNull(),
	numDes: text("num_des"),
});

export const elementType = sqliteTable("element_type", {
	id: integer().primaryKey(),
	iconPath: text("icon_path"),
	name: text().notNull(),
	nameEn: text("name_en").notNull(),
});

export const errorCode = sqliteTable("error_code", {
	id: integer().primaryKey(),
	name: text().notNull(),
	message: text().notNull(),
});

export const glossaryEntry = sqliteTable("glossary_entry", {
	id: integer().primaryKey(),
	name: text().notNull(),
	desc: text().notNull(),
	kind: integer().notNull(),
});

export const itemCategory = sqliteTable("item_category", {
	id: integer().primaryKey(),
	name: text().notNull(),
	max: integer().notNull(),
});

export const suit = sqliteTable("suit", {
	id: integer().primaryKey(),
	iconPath: text("icon_path"),
	swfIconPath: text("swf_icon_path"),
	name: text().notNull(),
	transform: numeric().notNull(),
	tranSpeed: real("tran_speed"),
	suitDesc: text("suit_desc").notNull(),
});

export const equipType = sqliteTable("equip_type", {
	id: integer().primaryKey(),
	name: text().notNull(),
});

export const equipEffectiveOccasion = sqliteTable("equip_effective_occasion", {
	id: integer().primaryKey(),
	description: text().notNull(),
});

export const gemGenerationCategory = sqliteTable("gem_generation_category", {
	id: integer().primaryKey(),
});

export const petGender = sqliteTable("pet_gender", {
	id: integer().primaryKey(),
	iconPath: text("icon_path"),
	name: text().notNull(),
	description: text().notNull(),
});

export const petVipbuff = sqliteTable("pet_vipbuff", {
	id: integer().primaryKey(),
	name: text().notNull(),
	description: text().notNull(),
});

export const petMountType = sqliteTable("pet_mount_type", {
	id: integer().primaryKey(),
	name: text().notNull(),
	description: text().notNull(),
});

export const petBaseStats = sqliteTable("pet_base_stats", {
	atk: numeric().notNull(),
	def: numeric().notNull(),
	spAtk: numeric("sp_atk").notNull(),
	spDef: numeric("sp_def").notNull(),
	spd: numeric().notNull(),
	hp: numeric().notNull(),
	percent: numeric().notNull(),
	id: integer().primaryKey().references((): AnySQLiteColumn => pet.id),
	total: numeric().notNull(),
});

export const petYieldingEv = sqliteTable("pet_yielding_ev", {
	atk: numeric().notNull(),
	def: numeric().notNull(),
	spAtk: numeric("sp_atk").notNull(),
	spDef: numeric("sp_def").notNull(),
	spd: numeric().notNull(),
	hp: numeric().notNull(),
	percent: numeric().notNull(),
	id: integer().primaryKey().references((): AnySQLiteColumn => pet.id),
	total: numeric().notNull(),
});

export const petDiyStatsRange = sqliteTable("pet_diy_stats_range", {
	id: integer().primaryKey().references((): AnySQLiteColumn => pet.id),
	atkMin: integer("atk_min").notNull(),
	defMin: integer("def_min").notNull(),
	spAtkMin: integer("sp_atk_min").notNull(),
	spDefMin: integer("sp_def_min").notNull(),
	spdMin: integer("spd_min").notNull(),
	hpMin: integer("hp_min").notNull(),
	atkMax: integer("atk_max").notNull(),
	defMax: integer("def_max").notNull(),
	spAtkMax: integer("sp_atk_max").notNull(),
	spDefMax: integer("sp_def_max").notNull(),
	spdMax: integer("spd_max").notNull(),
	hpMax: integer("hp_max").notNull(),
});

export const pet = sqliteTable("pet", {
	id: integer().primaryKey(),
	headPath: text("head_path"),
	bodyPath: text("body_path"),
	swfHeadPath: text("swf_head_path"),
	swfBodyPath: text("swf_body_path"),
	swfFollowPath: text("swf_follow_path"),
	name: text().notNull(),
	yieldingExp: integer("yielding_exp").notNull(),
	catchRate: integer("catch_rate").notNull(),
	evolvingLv: integer("evolving_lv"),
	evolutionChainIndex: integer("evolution_chain_index").notNull(),
	releaseable: numeric().notNull(),
	fusionMaster: numeric("fusion_master").notNull(),
	fusionSub: numeric("fusion_sub").notNull(),
	hasResistance: numeric("has_resistance").notNull(),
	resourceId: integer("resource_id").notNull(),
	enemyResourceId: integer("enemy_resource_id"),
	genderId: integer("gender_id").notNull().references(() => petGender.id),
	vipbuffId: integer("vipbuff_id").notNull().references(() => petVipbuff.id),
	mountTypeId: integer("mount_type_id").notNull().references(() => petMountType.id),
	typeId: integer("type_id").notNull().references(() => elementTypeCombination.id),
	petClassId: integer("pet_class_id").references(() => petClass.id),
	baseStatsId: integer("base_stats_id").notNull().references((): AnySQLiteColumn => petBaseStats.id),
	yieldingEvId: integer("yielding_ev_id").notNull().references((): AnySQLiteColumn => petYieldingEv.id),
	diyStatsId: integer("diy_stats_id").references((): AnySQLiteColumn => petDiyStatsRange.id),
	peakPoolId: integer("peak_pool_id").references(() => peakPool.id),
	peakExpertPoolId: integer("peak_expert_pool_id").references(() => peakExpertPool.id),
	peakPoolVoteId: integer("peak_pool_vote_id").references(() => peakPoolVote.id),
	peakCostPoolId: integer("peak_cost_pool_id").references(() => peakCostPool.id),
},
(table) => [index("ix_pet_vipbuff_id").on(table.vipbuffId),
index("ix_pet_gender_id").on(table.genderId),
index("ix_pet_mount_type_id").on(table.mountTypeId),
]);

export const petClass = sqliteTable("pet_class", {
	id: integer().primaryKey(),
	isVariantPet: numeric("is_variant_pet").notNull(),
	isDarkPet: numeric("is_dark_pet").notNull(),
	isShinePet: numeric("is_shine_pet").notNull(),
	isRarePet: numeric("is_rare_pet").notNull(),
	isBreedingPet: numeric("is_breeding_pet").notNull(),
	isFusionPet: numeric("is_fusion_pet").notNull(),
});

export const petEffectGroup = sqliteTable("pet_effect_group", {
	id: integer().primaryKey(),
	name: text().notNull(),
});

export const petSkinSeries = sqliteTable("pet_skin_series", {
	id: integer().primaryKey(),
	name: text().notNull(),
});

export const petSkinCategory = sqliteTable("pet_skin_category", {
	id: integer().primaryKey(),
});

export const petArchiveStoryBook = sqliteTable("pet_archive_story_book", {
	id: integer().primaryKey(),
	name: text().notNull(),
});

export const soulmarkTag = sqliteTable("soulmark_tag", {
	id: integer().primaryKey(),
	name: text().notNull(),
});

export const skillEffectParam = sqliteTable("skill_effect_param", {
	id: integer().primaryKey(),
	infos: customType({ dataType: () => 'JSON' })(),
});

export const skillEffectType = sqliteTable("skill_effect_type", {
	id: integer().primaryKey(),
	argsNum: integer("args_num").notNull(),
	info: text().notNull(),
	infoFormattingAdjustment: text("info_formatting_adjustment"),
	analyzeInfo: text("analyze_info").notNull(),
	pveEffective: numeric("pve_effective").notNull(),
});

export const skillCategory = sqliteTable("skill_category", {
	id: integer().primaryKey(),
	name: text().notNull(),
});

export const skillHideEffect = sqliteTable("skill_hide_effect", {
	id: integer().primaryKey(),
	name: text().notNull(),
	description: text().notNull(),
});

export const skillEffectTypeTag = sqliteTable("skill_effect_type_tag", {
	id: integer().primaryKey(),
	name: text().notNull(),
});

export const mintmarkType = sqliteTable("mintmark_type", {
	id: integer().primaryKey(),
	name: text().notNull(),
	description: text().notNull(),
});

export const mintmarkClass = sqliteTable("mintmark_class", {
	id: integer().primaryKey(),
	name: text().notNull(),
});

export const peakSeason = sqliteTable("peak_season", {
	id: integer().primaryKey(),
	startTime: numeric("start_time").notNull(),
	endTime: numeric("end_time").notNull(),
});

export const peakCostPool = sqliteTable("peak_cost_pool", {
	id: integer().primaryKey(),
	cost: integer().notNull(),
	name: text().notNull(),
	startTime: numeric("start_time").notNull(),
	endTime: numeric("end_time").notNull(),
});

export const peakPool = sqliteTable("peak_pool", {
	id: integer().primaryKey(),
	count: integer().notNull(),
	startTime: numeric("start_time").notNull(),
	endTime: numeric("end_time").notNull(),
});

export const peakExpertPool = sqliteTable("peak_expert_pool", {
	id: integer().primaryKey(),
	count: integer().notNull(),
	startTime: numeric("start_time").notNull(),
	endTime: numeric("end_time").notNull(),
});

export const peakPoolVote = sqliteTable("peak_pool_vote", {
	id: integer().primaryKey(),
	startTime: numeric("start_time").notNull(),
	endTime: numeric("end_time").notNull(),
	count: integer().notNull(),
	subkey: integer().notNull(),
});

export const nature = sqliteTable("nature", {
	id: integer().primaryKey(),
	name: text().notNull(),
	des: text().notNull(),
	des2: text().notNull(),
});

export const eidEffectInUse = sqliteTable("eid_effect_in_use", {
	effectArgs: customType({ dataType: () => 'JSON' })("effect_args"),
	id: integer().primaryKey(),
	eid: integer().notNull().references(() => eidEffect.id),
});

export const skillEffectInUse = sqliteTable("skill_effect_in_use", {
	info: text().notNull(),
	analyzeInfo: text("analyze_info").notNull(),
	args: customType({ dataType: () => 'JSON' })().notNull(),
	id: integer().primaryKey(),
	effectId: integer("effect_id").notNull().references(() => skillEffectType.id),
});

export const achievementBranch = sqliteTable("achievement_branch", {
	id: integer().primaryKey(),
	name: text().notNull(),
	pointTotal: integer("point_total").notNull(),
	isSeries: numeric("is_series").notNull(),
	typeId: integer("type_id").notNull().references(() => achievementType.id),
});

export const autocard = sqliteTable("autocard", {
	id: integer().primaryKey(),
	cardPath: text("card_path"),
	name: text().notNull(),
	description: text().notNull(),
	level: integer().notNull(),
	cost: integer().notNull(),
	isToken: numeric("is_token").notNull(),
	attack: integer(),
	health: integer(),
	isAwakened: numeric("is_awakened").notNull(),
	typeId: integer("type_id").notNull().references(() => autocardCardtype.id),
	elementTypeId: integer("element_type_id").notNull().references(() => autocardElementType.id),
	awakenCardId: integer("awaken_card_id").references((): AnySQLiteColumn => autocard.id),
},
(table) => [index("ix_autocard_type_id").on(table.typeId),
index("ix_autocard_element_type_id").on(table.elementTypeId),
]);

export const autocardFieldBuff = sqliteTable("autocard_field_buff", {
	name: text().notNull(),
	description: text().notNull(),
	openTurn: integer("open_turn").notNull(),
	id: integer().primaryKey(),
	stage: integer().notNull(),
	fieldId: integer("field_id").notNull().references(() => autocardField.id),
});

export const autocardRole = sqliteTable("autocard_role", {
	id: integer().primaryKey(),
	picId: integer("pic_id").notNull(),
	skillId: integer("skill_id").notNull(),
	cardPath: text("card_path"),
	headPath: text("head_path"),
	skillIconPath: text("skill_icon_path"),
	name: text().notNull(),
	description: text().notNull(),
	health: integer().notNull(),
	skillDesc: text("skill_desc").notNull(),
	isPassiveSkill: numeric("is_passive_skill").notNull(),
	skillCost: integer("skill_cost"),
	skillGameLimit: integer("skill_game_limit"),
	skillRoundLimit: integer("skill_round_limit"),
	elementTypeId: integer("element_type_id").notNull().references(() => autocardElementType.id),
},
(table) => [index("ix_autocard_role_element_type_id").on(table.elementTypeId),
]);

export const abnormalEffect = sqliteTable("abnormal_effect", {
	id: integer().primaryKey(),
	iconPath: text("icon_path"),
	swfIconPath: text("swf_icon_path"),
	name: text().notNull(),
	desc: text().notNull(),
	resistanceId: integer("resistance_id").notNull().references(() => resistanceCategory.id),
},
(table) => [index("ix_abnormal_effect_resistance_id").on(table.resistanceId),
]);

export const signSubitem = sqliteTable("sign_subitem", {
	iconPath: text("icon_path"),
	swfIconPath: text("swf_icon_path"),
	subitemId: integer("subitem_id").notNull(),
	name: text(),
	desc: text(),
	iconSubid: integer("icon_subid"),
	id: integer().primaryKey(),
	signId: integer("sign_id").notNull().references(() => sign.id),
});

export const elementTypeRelation = sqliteTable("element_type_relation", {
	sourceId: integer("source_id").notNull().references(() => elementType.id),
	targetId: integer("target_id").notNull().references(() => elementType.id),
	multiple: real().notNull(),
},
(table) => [primaryKey({ columns: [table.sourceId, table.targetId], name: "element_type_relation_pk"}),
]);

export const elementTypeCombination = sqliteTable("element_type_combination", {
	id: integer().primaryKey(),
	iconPath: text("icon_path"),
	name: text().notNull(),
	nameEn: text("name_en").notNull(),
	primaryId: integer("primary_id").notNull().references(() => elementType.id),
	secondaryId: integer("secondary_id").references(() => elementType.id),
	isDouble: numeric("is_double").notNull(),
});

export const glossaryentrylink = sqliteTable("glossaryentrylink", {
	sourceId: integer("source_id").notNull().references(() => glossaryEntry.id),
	targetId: integer("target_id").notNull().references(() => glossaryEntry.id),
},
(table) => [primaryKey({ columns: [table.sourceId, table.targetId], name: "glossaryentrylink_pk"}),
]);

export const petglossaryentrylink = sqliteTable("petglossaryentrylink", {
	petId: integer("pet_id").notNull().references(() => pet.id),
	glossaryEntryId: integer("glossary_entry_id").notNull().references(() => glossaryEntry.id),
},
(table) => [primaryKey({ columns: [table.petId, table.glossaryEntryId], name: "petglossaryentrylink_pk"}),
]);

export const item = sqliteTable("item", {
	id: integer().primaryKey(),
	iconPath: text("icon_path"),
	name: text().notNull(),
	desc: text(),
	max: integer().notNull(),
	categoryId: integer("category_id").notNull().references(() => itemCategory.id),
},
(table) => [index("ix_item_category_id").on(table.categoryId),
]);

export const gemCategory = sqliteTable("gem_category", {
	id: integer().primaryKey(),
	name: text().notNull(),
	generationId: integer("generation_id").notNull().references(() => gemGenerationCategory.id),
},
(table) => [index("ix_gem_category_generation_id").on(table.generationId),
]);

export const petSkinSeriesSubType = sqliteTable("pet_skin_series_sub_type", {
	id: integer().primaryKey(),
	name: text().notNull(),
	seriesId: integer("series_id").notNull().references(() => petSkinSeries.id),
});

export const petEncyclopediaEntry = sqliteTable("pet_encyclopedia_entry", {
	id: integer().primaryKey().references(() => pet.id),
	name: text().notNull(),
	hasSound: numeric("has_sound").notNull(),
	height: real(),
	weight: real(),
	foundin: text(),
	food: text(),
	introduction: text().notNull(),
});

export const petArchiveStoryEntry = sqliteTable("pet_archive_story_entry", {
	id: integer().primaryKey(),
	content: text().notNull(),
	petId: integer("pet_id").notNull().references(() => pet.id),
	bookId: integer("book_id").notNull().references(() => petArchiveStoryBook.id),
});

export const skilleffecttypetaglink = sqliteTable("skilleffecttypetaglink", {
	effectId: integer("effect_id").notNull().references(() => skillEffectType.id),
	tagId: integer("tag_id").notNull().references(() => skillEffectTypeTag.id),
},
(table) => [index("ix_skilleffecttypetaglink_tag_id").on(table.tagId),
primaryKey({ columns: [table.effectId, table.tagId], name: "skilleffecttypetaglink_pk"}),
]);

export const skillEffectParamInType = sqliteTable("skill_effect_param_in_type", {
	effectId: integer("effect_id").notNull().references(() => skillEffectType.id, { onDelete: "cascade" } ),
	position: integer().notNull(),
	paramId: integer("param_id").notNull().references(() => skillEffectParam.id, { onDelete: "restrict" } ),
},
(table) => [index("ix_skill_effect_param_in_type_param_id").on(table.paramId),
primaryKey({ columns: [table.effectId, table.position], name: "skill_effect_param_in_type_pk"}),
]);

export const mintmark = sqliteTable("mintmark", {
	id: integer().primaryKey(),
	iconPath: text("icon_path"),
	swfIconPath: text("swf_icon_path"),
	name: text().notNull(),
	desc: text().notNull(),
	rarity: integer().notNull(),
	typeId: integer("type_id").notNull().references(() => mintmarkType.id),
},
(table) => [index("ix_mintmark_type_id").on(table.typeId),
]);

export const natureAttr = sqliteTable("nature_attr", {
	atk: numeric().notNull(),
	def: numeric().notNull(),
	spAtk: numeric("sp_atk").notNull(),
	spDef: numeric("sp_def").notNull(),
	spd: numeric().notNull(),
	hp: numeric().notNull(),
	percent: numeric().notNull(),
	id: integer().primaryKey().references(() => nature.id),
	total: numeric().notNull(),
});

export const achievement = sqliteTable("achievement", {
	isAbilityBonus: numeric("is_ability_bonus").notNull(),
	abilityDesc: text("ability_desc"),
	id: integer().primaryKey(),
	iconPath: text("icon_path"),
	pointIconPath: text("point_icon_path"),
	swfIconPath: text("swf_icon_path"),
	name: text().notNull(),
	proicon: integer().notNull(),
	point: integer().notNull(),
	desc: text().notNull(),
	isHide: numeric("is_hide").notNull(),
	typeId: integer("type_id").notNull().references(() => achievementType.id),
	branchId: integer("branch_id").notNull().references(() => achievementBranch.id),
	nextLevelAchievementId: integer("next_level_achievement_id").references((): AnySQLiteColumn => achievement.id),
});

export const abnormaleffectcategorylink = sqliteTable("abnormaleffectcategorylink", {
	abnormalEffectId: integer("abnormal_effect_id").notNull().references(() => abnormalEffect.id),
	typeId: integer("type_id").notNull().references(() => abnormalEffectType.id),
},
(table) => [index("ix_abnormaleffectcategorylink_type_id").on(table.typeId),
primaryKey({ columns: [table.abnormalEffectId, table.typeId], name: "abnormaleffectcategorylink_pk"}),
]);

export const energyBead = sqliteTable("energy_bead", {
	id: integer().primaryKey().references(() => item.id),
	iconPath: text("icon_path"),
	swfIconPath: text("swf_icon_path"),
	name: text().notNull(),
	desc: text().notNull(),
	idx: integer().notNull(),
	useCount: integer("use_count").notNull(),
	effectInUseId: integer("effect_in_use_id").references(() => eidEffectInUse.id),
});

export const equipBonus = sqliteTable("equip_bonus", {
	desc: text().notNull(),
	id: integer().primaryKey(),
	effectInUseId: integer("effect_in_use_id").references(() => eidEffectInUse.id),
	newseId: integer("newse_id"),
	hitRate: integer("hit_rate"),
	dodgeRate: integer("dodge_rate"),
	critRate: integer("crit_rate"),
});

export const suitBonus = sqliteTable("suit_bonus", {
	id: integer().primaryKey().references(() => suit.id),
	desc: text().notNull(),
	newseId: integer("newse_id"),
	effectInUseId: integer("effect_in_use_id").references(() => eidEffectInUse.id),
});

export const gem = sqliteTable("gem", {
	id: integer().primaryKey().references(() => item.id),
	iconPath: text("icon_path"),
	swfIconPath: text("swf_icon_path"),
	name: text().notNull(),
	level: integer().notNull(),
	nextLevelGemId: integer("next_level_gem_id").references((): AnySQLiteColumn => gem.id),
	categoryId: integer("category_id").notNull().references(() => gemCategory.id),
	skillEffectInUseId: integer("skill_effect_in_use_id").references(() => skillEffectInUse.id),
},
(table) => [index("ix_gem_category_id").on(table.categoryId),
]);

export const petVariation = sqliteTable("pet_variation", {
	id: integer().primaryKey(),
	name: text().notNull(),
	desc: text().notNull(),
	effectInUseId: integer("effect_in_use_id").references(() => eidEffectInUse.id),
});

export const petEffect = sqliteTable("pet_effect", {
	id: integer().primaryKey(),
	name: text().notNull(),
	desc: text().notNull(),
	effectInUseId: integer("effect_in_use_id").references(() => eidEffectInUse.id),
	starLevel: integer("star_level").notNull(),
	effectGroupId: integer("effect_group_id").notNull().references(() => petEffectGroup.id),
},
(table) => [index("ix_pet_effect_effect_group_id").on(table.effectGroupId),
]);

export const petSkin = sqliteTable("pet_skin", {
	id: integer().primaryKey(),
	headPath: text("head_path"),
	bodyPath: text("body_path"),
	swfHeadPath: text("swf_head_path"),
	swfBodyPath: text("swf_body_path"),
	swfFollowPath: text("swf_follow_path"),
	name: text().notNull(),
	resourceId: integer("resource_id").notNull(),
	enemyResourceId: integer("enemy_resource_id"),
	cardPrice: integer("card_price"),
	diamondPrice: integer("diamond_price"),
	skinhousePrice: integer("skinhouse_price"),
	discountedSkinhousePrice: integer("discounted_skinhouse_price"),
	ticketNum: integer("ticket_num"),
	petId: integer("pet_id").notNull().references(() => pet.id),
	categoryId: integer("category_id").notNull().references(() => petSkinCategory.id),
	seriesId: integer("series_id").references(() => petSkinSeries.id),
	subTypeId: integer("sub_type_id").references(() => petSkinSeriesSubType.id),
},
(table) => [index("ix_pet_skin_sub_type_id").on(table.subTypeId),
index("ix_pet_skin_series_id").on(table.seriesId),
index("ix_pet_skin_category_id").on(table.categoryId),
]);

export const soulmark = sqliteTable("soulmark", {
	id: integer().primaryKey(),
	iconId: integer("icon_id").notNull(),
	iconPath: text("icon_path"),
	swfIconPath: text("swf_icon_path"),
	desc: text().notNull(),
	descFormattingAdjustment: text("desc_formatting_adjustment"),
	analyzeDesc: text("analyze_desc"),
	pveEffective: numeric("pve_effective"),
	intensified: numeric().notNull(),
	isAdv: numeric("is_adv").notNull(),
	effectInUseId: integer("effect_in_use_id").references(() => eidEffectInUse.id),
	intensifiedToId: integer("intensified_to_id").references((): AnySQLiteColumn => soulmark.id),
});

export const skillActivationItem = sqliteTable("skill_activation_item", {
	id: integer().primaryKey().references(() => item.id),
	iconPath: text("icon_path"),
	name: text().notNull(),
	itemNumber: integer("item_number").notNull(),
});

export const skillStoneCategory = sqliteTable("skill_stone_category", {
	id: integer().primaryKey(),
	name: text().notNull(),
	typeId: integer("type_id").notNull().references(() => elementTypeCombination.id),
},
(table) => [index("ix_skill_stone_category_type_id").on(table.typeId),
]);

export const mintmarkMaxAttr = sqliteTable("mintmark_max_attr", {
	atk: numeric().notNull(),
	def: numeric().notNull(),
	spAtk: numeric("sp_atk").notNull(),
	spDef: numeric("sp_def").notNull(),
	spd: numeric().notNull(),
	hp: numeric().notNull(),
	percent: numeric().notNull(),
	mintmarkId: integer("mintmark_id").primaryKey().references(() => mintmark.id),
	total: numeric().notNull(),
});

export const petmintmarklink = sqliteTable("petmintmarklink", {
	petId: integer("pet_id").notNull().references(() => pet.id),
	mintmarkId: integer("mintmark_id").notNull().references(() => mintmark.id),
},
(table) => [primaryKey({ columns: [table.petId, table.mintmarkId], name: "petmintmarklink_pk"}),
]);

export const abilityMintmarkPart = sqliteTable("ability_mintmark_part", {
	id: integer().primaryKey().references(() => mintmark.id),
});

export const skillMintmarkPart = sqliteTable("skill_mintmark_part", {
	id: integer().primaryKey().references(() => mintmark.id),
	effect: integer().notNull(),
	arg: integer(),
});

export const universalMintmarkPart = sqliteTable("universal_mintmark_part", {
	id: integer().primaryKey().references(() => mintmark.id),
	mintmarkClassId: integer("mintmark_class_id").references(() => mintmarkClass.id),
	isHidden: numeric("is_hidden").notNull(),
	connectId: integer("connect_id").references(() => mintmark.id),
},
(table) => [index("ix_universal_mintmark_part_mintmark_class_id").on(table.mintmarkClassId),
]);

export const titlePart = sqliteTable("title_part", {
	name: text().notNull(),
	originalName: text("original_name").notNull(),
	id: integer().primaryKey(),
	iconPath: text("icon_path"),
	swfEquippedPath: text("swf_equipped_path"),
	abilityDesc: text("ability_desc"),
	achievementId: integer("achievement_id").notNull().references(() => achievement.id),
});

export const energyBeadBuffAttr = sqliteTable("energy_bead_buff_attr", {
	atk: numeric().notNull(),
	def: numeric().notNull(),
	spAtk: numeric("sp_atk").notNull(),
	spDef: numeric("sp_def").notNull(),
	spd: numeric().notNull(),
	hp: numeric().notNull(),
	percent: numeric().notNull(),
	id: integer().primaryKey().references(() => energyBead.id),
	total: numeric().notNull(),
});

export const suitBonusAttr = sqliteTable("suit_bonus_attr", {
	atk: numeric().notNull(),
	def: numeric().notNull(),
	spAtk: numeric("sp_atk").notNull(),
	spDef: numeric("sp_def").notNull(),
	spd: numeric().notNull(),
	hp: numeric().notNull(),
	percent: numeric().notNull(),
	bonusId: integer("bonus_id").primaryKey().references(() => suitBonus.id),
	total: numeric().notNull(),
});

export const equipBonusAttr = sqliteTable("equip_bonus_attr", {
	atk: numeric().notNull(),
	def: numeric().notNull(),
	spAtk: numeric("sp_atk").notNull(),
	spDef: numeric("sp_def").notNull(),
	spd: numeric().notNull(),
	hp: numeric().notNull(),
	percent: numeric().notNull(),
	bonusId: integer("bonus_id").primaryKey().references(() => equipBonus.id),
	total: numeric().notNull(),
});

export const petsuitlink = sqliteTable("petsuitlink", {
	petId: integer("pet_id").notNull().references(() => pet.id),
	suitId: integer("suit_id").notNull().references(() => suitBonus.id),
},
(table) => [primaryKey({ columns: [table.petId, table.suitId], name: "petsuitlink_pk"}),
]);

export const equip = sqliteTable("equip", {
	id: integer().primaryKey().references(() => item.id),
	iconPath: text("icon_path"),
	previewPath: text("preview_path"),
	swfIconPath: text("swf_icon_path"),
	swfPreviewPath: text("swf_preview_path"),
	name: text().notNull(),
	speed: real(),
	xPosition: integer("x_position").notNull(),
	yPosition: integer("y_position").notNull(),
	partTypeId: integer("part_type_id").notNull().references(() => equipType.id),
	suitId: integer("suit_id").references(() => suit.id),
	bonusId: integer("bonus_id").references(() => equipBonus.id),
	occasionId: integer("occasion_id").references(() => equipEffectiveOccasion.id),
	pkHp: integer("pk_hp"),
	pkAtk: integer("pk_atk"),
	pkFireRange: integer("pk_fire_range"),
},
(table) => [index("ix_equip_part_type_id").on(table.partTypeId),
index("ix_equip_occasion_id").on(table.occasionId),
]);

export const gemeffectlink = sqliteTable("gemeffectlink", {
	gemId: integer("gem_id").notNull().references(() => gem.id),
	skillEffectInUseId: integer("skill_effect_in_use_id").notNull().references(() => skillEffectInUse.id),
},
(table) => [primaryKey({ columns: [table.gemId, table.skillEffectInUseId], name: "gemeffectlink_pk"}),
]);

export const gemGen1Part = sqliteTable("gem_gen1_part", {
	id: integer().primaryKey().references(() => gem.id),
	inlayRate: real("inlay_rate").notNull(),
	equivalentLevel1Count: integer("equivalent_level1_count").notNull(),
	failCompensateLevelStart: integer("fail_compensate_level_start").notNull(),
	failCompensateLevelEnd: integer("fail_compensate_level_end").notNull(),
});

export const gemGen2Part = sqliteTable("gem_gen2_part", {
	id: integer().primaryKey().references(() => gem.id),
	upgradeCost: integer("upgrade_cost").notNull(),
});

export const petAdvance = sqliteTable("pet_advance", {
	id: integer().primaryKey(),
	petId: integer("pet_id").notNull().references(() => pet.id),
	soulmarkId: integer("soulmark_id").notNull().references(() => soulmark.id),
});

export const petsoulmarklink = sqliteTable("petsoulmarklink", {
	petId: integer("pet_id").notNull().references(() => pet.id),
	soulmarkId: integer("soulmark_id").notNull().references(() => soulmark.id),
},
(table) => [primaryKey({ columns: [table.petId, table.soulmarkId], name: "petsoulmarklink_pk"}),
]);

export const soulmarktaglink = sqliteTable("soulmarktaglink", {
	soulmarkId: integer("soulmark_id").notNull().references(() => soulmark.id),
	tagId: integer("tag_id").notNull().references(() => soulmarkTag.id),
},
(table) => [index("ix_soulmarktaglink_tag_id").on(table.tagId),
primaryKey({ columns: [table.soulmarkId, table.tagId], name: "soulmarktaglink_pk"}),
]);

export const skillStone = sqliteTable("skill_stone", {
	id: integer().primaryKey(),
	iconPath: text("icon_path"),
	swfIconPath: text("swf_icon_path"),
	name: text().notNull(),
	rank: integer().notNull(),
	power: integer().notNull(),
	maxPp: integer("max_pp").notNull(),
	accuracy: integer().notNull(),
	categoryId: integer("category_id").notNull().references(() => skillStoneCategory.id),
	itemId: integer("item_id").notNull().references(() => item.id),
},
(table) => [index("ix_skill_stone_category_id").on(table.categoryId),
]);

export const mintmarkBaseAttr = sqliteTable("mintmark_base_attr", {
	atk: numeric().notNull(),
	def: numeric().notNull(),
	spAtk: numeric("sp_atk").notNull(),
	spDef: numeric("sp_def").notNull(),
	spd: numeric().notNull(),
	hp: numeric().notNull(),
	percent: numeric().notNull(),
	mintmarkId: integer("mintmark_id").primaryKey().references(() => universalMintmarkPart.id),
	total: numeric().notNull(),
});

export const mintmarkExtraAttr = sqliteTable("mintmark_extra_attr", {
	atk: numeric().notNull(),
	def: numeric().notNull(),
	spAtk: numeric("sp_atk").notNull(),
	spDef: numeric("sp_def").notNull(),
	spd: numeric().notNull(),
	hp: numeric().notNull(),
	percent: numeric().notNull(),
	mintmarkId: integer("mintmark_id").primaryKey().references(() => universalMintmarkPart.id),
	total: numeric().notNull(),
});

export const titleAttrBonus = sqliteTable("title_attr_bonus", {
	atk: numeric().notNull(),
	def: numeric().notNull(),
	spAtk: numeric("sp_atk").notNull(),
	spDef: numeric("sp_def").notNull(),
	spd: numeric().notNull(),
	hp: numeric().notNull(),
	percent: numeric().notNull(),
	id: integer().primaryKey().references(() => titlePart.id),
	total: numeric().notNull(),
});

export const petAdvanceBaseStats = sqliteTable("pet_advance_base_stats", {
	atk: numeric().notNull(),
	def: numeric().notNull(),
	spAtk: numeric("sp_atk").notNull(),
	spDef: numeric("sp_def").notNull(),
	spd: numeric().notNull(),
	hp: numeric().notNull(),
	percent: numeric().notNull(),
	id: integer().primaryKey().references(() => petAdvance.id),
	total: numeric().notNull(),
});

export const skill = sqliteTable("skill", {
	id: integer().primaryKey(),
	name: text().notNull(),
	power: integer().notNull(),
	maxPp: integer("max_pp").notNull(),
	accuracy: integer().notNull(),
	critRate: real("crit_rate"),
	priority: integer().notNull(),
	mustHit: numeric("must_hit").notNull(),
	atkNum: integer("atk_num").notNull(),
	info: text(),
	hideEffectId: integer("hide_effect_id").references(() => skillHideEffect.id),
	categoryId: integer("category_id").notNull().references(() => skillCategory.id),
	typeId: integer("type_id").notNull().references(() => elementTypeCombination.id),
	advanceId: integer("advance_id").references(() => petAdvance.id),
},
(table) => [index("ix_skill_hide_effect_id").on(table.hideEffectId),
index("ix_skill_category_id").on(table.categoryId),
]);

export const skillStoneEffect = sqliteTable("skill_stone_effect", {
	innerId: integer("inner_id").notNull(),
	prob: real().notNull(),
	id: integer().primaryKey(),
	skillStoneId: integer("skill_stone_id").notNull().references(() => skillStone.id),
});

export const factor = sqliteTable("factor", {
	id: integer().primaryKey().references(() => item.id),
	name: text().notNull(),
	petLimit: numeric("pet_limit").notNull(),
	petConsume: integer("pet_consume").notNull(),
	skillConsume: integer("skill_consume"),
	soulmarkConsume: integer("soulmark_consume"),
	needPetId: integer("need_pet_id").references(() => pet.id),
	petId: integer("pet_id").notNull().references(() => pet.id),
	skillId: integer("skill_id").references(() => skill.id),
	soulmarkId: integer("soulmark_id").references(() => soulmark.id),
});

export const skillInPet = sqliteTable("skill_in_pet", {
	learningLevel: integer("learning_level"),
	isSpecial: numeric("is_special").notNull(),
	isAdvanced: numeric("is_advanced").notNull(),
	isFifth: numeric("is_fifth").notNull(),
	skillId: integer("skill_id").notNull().references(() => skill.id),
	petId: integer("pet_id").notNull().references(() => pet.id),
	skillActivationItemId: integer("skill_activation_item_id").references(() => skillActivationItem.id),
},
(table) => [primaryKey({ columns: [table.skillId, table.petId], name: "skill_in_pet_pk"}),
]);

export const skilleffectlink = sqliteTable("skilleffectlink", {
	skillId: integer("skill_id").notNull().references(() => skill.id),
	effectInUseId: integer("effect_in_use_id").notNull().references(() => skillEffectInUse.id),
},
(table) => [primaryKey({ columns: [table.skillId, table.effectInUseId], name: "skilleffectlink_pk"}),
]);

export const skillfriendskilleffectlink = sqliteTable("skillfriendskilleffectlink", {
	skillId: integer("skill_id").notNull().references(() => skill.id),
	effectInUseId: integer("effect_in_use_id").notNull().references(() => skillEffectInUse.id),
},
(table) => [primaryKey({ columns: [table.skillId, table.effectInUseId], name: "skillfriendskilleffectlink_pk"}),
]);

export const skillstoneeffectlink = sqliteTable("skillstoneeffectlink", {
	skillStoneEffectId: integer("skill_stone_effect_id").notNull().references(() => skillStoneEffect.id),
	effectInUseId: integer("effect_in_use_id").notNull().references(() => skillEffectInUse.id),
},
(table) => [primaryKey({ columns: [table.skillStoneEffectId, table.effectInUseId], name: "skillstoneeffectlink_pk"}),
]);

export const skillmintmarklink = sqliteTable("skillmintmarklink", {
	skillId: integer("skill_id").notNull().references(() => skill.id),
	mintmarkId: integer("mintmark_id").notNull().references(() => mintmark.id),
},
(table) => [primaryKey({ columns: [table.skillId, table.mintmarkId], name: "skillmintmarklink_pk"}),
]);

export const factorDesign = sqliteTable("factor_design", {
	id: integer().primaryKey(),
	achievementId: integer("achievement_id").references(() => achievement.id),
	rewardId: integer("reward_id").notNull().references(() => factor.id),
	mintmarkRewardId: integer("mintmark_reward_id").references(() => mintmark.id),
});

export const factorDesignDifficulty = sqliteTable("factor_design_difficulty", {
	id: integer().primaryKey(),
	level: text().notNull(),
	rewardCount: integer("reward_count").notNull(),
	designId: integer("design_id").notNull().references(() => factorDesign.id),
	position: integer().notNull(),
});

export const factorDesignRule = sqliteTable("factor_design_rule", {
	tips: text().notNull(),
	failTips: text("fail_tips").notNull(),
	args: customType({ dataType: () => 'JSON' })().notNull(),
	userInfo: customType({ dataType: () => 'JSON' })("user_info").notNull(),
	id: integer().primaryKey(),
	designId: integer("design_id").notNull().references(() => factorDesign.id),
	ruleId: integer("rule_id").notNull(),
});

export const factorDesignTask = sqliteTable("factor_design_task", {
	desc: text().notNull(),
	isSinglePet: numeric("is_single_pet").notNull(),
	id: integer().primaryKey(),
	difficultyId: integer("difficulty_id").notNull().references(() => factorDesignDifficulty.id),
	position: integer().notNull(),
	bossPetId: integer("boss_pet_id").notNull().references(() => pet.id),
});

export const factordesigndifficultyrulelink = sqliteTable("factordesigndifficultyrulelink", {
	difficultyId: integer("difficulty_id").notNull().references(() => factorDesignDifficulty.id),
	ruleId: integer("rule_id").notNull().references(() => factorDesignRule.id),
	position: integer().notNull(),
},
(table) => [primaryKey({ columns: [table.difficultyId, table.ruleId], name: "factordesigndifficultyrulelink_pk"}),
]);

export const factordesigndifficultybannedpetlink = sqliteTable("factordesigndifficultybannedpetlink", {
	difficultyId: integer("difficulty_id").notNull().references(() => factorDesignDifficulty.id),
	petId: integer("pet_id").notNull().references(() => pet.id),
	position: integer().notNull(),
},
(table) => [primaryKey({ columns: [table.difficultyId, table.petId], name: "factordesigndifficultybannedpetlink_pk"}),
]);

