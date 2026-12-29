"""成就的 API 映射与加载需求。"""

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
from seerapi_models.common import ResourceRef

from ..plans import REFERENCE, ConversionPlan, Relation
from ..registry import register
from ..state import (
    convert_optional,
    loaded_id,
    required,
)

ACHIEVEMENT_PLAN = ConversionPlan(
    fields=(
        'id',
        'name',
        'proicon',
        'icon_path',
        'point_icon_path',
        'swf_icon_path',
        'point',
        'desc',
        'is_hide',
        'is_ability_bonus',
        'ability_desc',
        'type_id',
        'branch_id',
        'next_level_achievement_id',
    ),
    relations=(
        Relation('prev_level_achievement', REFERENCE),
        Relation(
            'title_part',
            ConversionPlan(
                fields=('id', 'achievement_id', 'name', 'original_name', 'icon_path'),
                relations=(Relation('attr_bonus'),),
            ),
        ),
    ),
)


def convert_achievement(source: AchievementORM) -> Achievement:
    title = source.title_part
    return Achievement(
        icon_path=source.icon_path,
        swf_icon_path=source.swf_icon_path,
        point_icon_path=source.point_icon_path,
        id=source.id,
        name=source.name,
        proicon=source.proicon,
        point=source.point,
        desc=source.desc,
        is_hide=source.is_hide,
        is_ability_bonus=source.is_ability_bonus,
        ability_desc=source.ability_desc,
        type=ResourceRef.from_model(
            AchievementType, id=required(source.type_id, source, 'type_id')
        ),
        branch=ResourceRef.from_model(
            AchievementBranch, id=required(source.branch_id, source, 'branch_id')
        ),
        next_level_achievement=ResourceRef.from_model(
            Achievement,
            id=required(
                source.next_level_achievement_id, source, 'next_level_achievement_id'
            ),
        )
        if source.next_level_achievement_id is not None
        else None,
        prev_level_achievement=ResourceRef.from_model(
            Achievement,
            id=loaded_id(
                source.prev_level_achievement, source, 'prev_level_achievement'
            ),
        )
        if source.prev_level_achievement is not None
        else None,
        title_id=title.id if title is not None else None,
        title=title.name if title is not None else None,
        original_title=title.original_name if title is not None else None,
        attr_bonus=convert_optional(title.attr_bonus, source, 'title_part.attr_bonus')
        if title is not None
        else None,
    )


register(AchievementORM, plan=ACHIEVEMENT_PLAN, build=convert_achievement)


def convert_title(source: TitlePartORM) -> Title:
    achievement = required(source.achievement, source, 'achievement')
    return Title(
        icon_path=source.icon_path,
        swf_icon_path=achievement.swf_icon_path,
        swf_equipped_path=source.swf_equipped_path,
        achievement_icon_path=achievement.icon_path,
        point_icon_path=achievement.point_icon_path,
        id=source.id,
        name=source.name,
        original_name=source.original_name,
        achievement_id=achievement.id,
        achievement_name=achievement.name,
        proicon=achievement.proicon,
        point=achievement.point,
        desc=achievement.desc,
        is_hide=achievement.is_hide,
        is_ability_bonus=achievement.is_ability_bonus,
        ability_desc=achievement.ability_desc,
        type=ResourceRef.from_model(AchievementType, id=achievement.type_id),
        branch=ResourceRef.from_model(AchievementBranch, id=achievement.branch_id),
        next_level_achievement=ResourceRef.from_model(
            Achievement, id=achievement.next_level_achievement_id
        )
        if achievement.next_level_achievement_id is not None
        else None,
        prev_level_achievement=ResourceRef.from_model(
            Achievement,
            id=loaded_id(
                achievement.prev_level_achievement,
                source,
                'achievement.prev_level_achievement',
            ),
        )
        if achievement.prev_level_achievement is not None
        else None,
        attr_bonus=convert_optional(source.attr_bonus, source, 'attr_bonus'),
    )


register(
    TitlePartORM,
    plan=ConversionPlan(
        relations=(
            Relation(
                'achievement',
                ConversionPlan(
                    fields=ACHIEVEMENT_PLAN.fields,
                    relations=(Relation('prev_level_achievement', REFERENCE),),
                ),
                required=True,
            ),
            Relation('attr_bonus'),
        )
    ),
    build=convert_title,
    exclude_fields=('ability_desc',),
)


def convert_achievement_type(source: AchievementTypeORM) -> 'AchievementType':
    return AchievementType(
        id=source.id,
        name=source.name,
        point_total=source.point_total,
        achievements=[
            ResourceRef.from_model(
                Achievement, id=loaded_id(item, source, 'achievements', 'id')
            )
            for item in source.achievements
        ],
        branches=[
            ResourceRef.from_model(
                AchievementBranch, id=loaded_id(item, source, 'branches', 'id')
            )
            for item in source.branches
        ],
    )


register(
    AchievementTypeORM,
    plan=ConversionPlan(
        relations=(Relation('achievements', REFERENCE), Relation('branches', REFERENCE))
    ),
    build=convert_achievement_type,
)


def convert_achievement_branch(source: AchievementBranchORM) -> 'AchievementBranch':
    return AchievementBranch(
        id=source.id,
        name=source.name,
        point_total=source.point_total,
        is_series=source.is_series,
        achievements=[
            ResourceRef.from_model(
                Achievement, id=loaded_id(item, source, 'achievements', 'id')
            )
            for item in source.achievements
        ],
        type=ResourceRef.from_model(
            AchievementType, id=required(source.type_id, source, 'type_id')
        ),
    )


register(
    AchievementBranchORM,
    plan=ConversionPlan(
        fields=('type_id',), relations=(Relation('achievements', REFERENCE),)
    ),
    build=convert_achievement_branch,
)
