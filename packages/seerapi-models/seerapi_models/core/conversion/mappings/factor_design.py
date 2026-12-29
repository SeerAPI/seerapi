"""API 映射与转换契约。"""

from copy import deepcopy

from seerapi_models.achievement import Achievement
from seerapi_models.common import ResourceRef
from seerapi_models.factor_design import (
    FactorDesign,
    FactorDesignDifficulty,
    FactorDesignDifficultyORM,
    FactorDesignORM,
    FactorDesignRule,
    FactorDesignRuleORM,
    FactorDesignTask,
    FactorDesignTaskORM,
)
from seerapi_models.items.factor import Factor
from seerapi_models.mintmark import Mintmark
from seerapi_models.pet.pet import Pet

from ..plans import ConversionPlan, Relation
from ..registry import register
from ..state import (
    convert_many,
    convert_model,
    loaded_id,
    ordered,
    required,
)


def convert_factor_design(source: FactorDesignORM) -> 'FactorDesign':

    return FactorDesign(
        id=source.id,
        achievement=ResourceRef.from_model(
            Achievement, id=required(source.achievement_id, source, 'achievement_id')
        )
        if source.achievement_id is not None
        else None,
        difficulties=convert_many(
            ordered(source.difficulties, 'position', source, 'difficulties'),
            source,
            'difficulties',
        ),
        reward=ResourceRef.from_model(
            Factor, id=required(source.reward_id, source, 'reward_id')
        ),
        mintmark_reward=ResourceRef.from_model(
            Mintmark,
            id=required(source.mintmark_reward_id, source, 'mintmark_reward_id'),
        )
        if source.mintmark_reward_id is not None
        else None,
    )


register(
    FactorDesignORM,
    plan=ConversionPlan(
        fields=('achievement_id', 'reward_id', 'mintmark_reward_id'),
        relations=(Relation('difficulties'),),
    ),
    build=convert_factor_design,
)


def convert_factor_design_difficulty(
    source: FactorDesignDifficultyORM,
) -> FactorDesignDifficulty:

    rules: list[FactorDesignRule] = []
    for index, link in enumerate(
        ordered(source.rule_links, 'position', source, 'rule_links')
    ):
        rules.append(convert_model(link.rule, source, f'rule_links[{index}].rule'))
    return FactorDesignDifficulty(
        id=source.id,
        level=source.level,
        reward_count=source.reward_count,
        tasks=convert_many(
            ordered(source.tasks, 'position', source, 'tasks'), source, 'tasks'
        ),
        banned_pets=[
            ResourceRef.from_model(
                Pet, id=loaded_id(link, source, 'banned_pet_links', 'pet_id')
            )
            for link in ordered(
                source.banned_pet_links, 'position', source, 'banned_pet_links'
            )
        ],
        rules=rules,
    )


register(
    FactorDesignDifficultyORM,
    plan=ConversionPlan(
        fields=('position',),
        relations=(
            Relation('tasks'),
            Relation(
                'rule_links',
                ConversionPlan(
                    fields=('position', 'rule_id'), relations=(Relation('rule'),)
                ),
            ),
            Relation('banned_pet_links', ConversionPlan(fields=('position', 'pet_id'))),
        ),
    ),
    build=convert_factor_design_difficulty,
)


def convert_factor_design_task(source: FactorDesignTaskORM) -> 'FactorDesignTask':

    return FactorDesignTask(
        id=source.id,
        desc=source.desc,
        is_single_pet=source.is_single_pet,
        boss_pet=ResourceRef.from_model(
            Pet, id=required(source.boss_pet_id, source, 'boss_pet_id')
        ),
    )


register(
    FactorDesignTaskORM,
    plan=ConversionPlan(fields=('boss_pet_id', 'position')),
    build=convert_factor_design_task,
)


def convert_factor_design_rule(source: FactorDesignRuleORM) -> 'FactorDesignRule':
    return FactorDesignRule(
        tips=source.tips,
        fail_tips=source.fail_tips,
        args=deepcopy(source.args),
        user_infos=deepcopy(source.user_infos),
        id=source.rule_id,
    )


register(
    FactorDesignRuleORM,
    plan=ConversionPlan(fields=('rule_id',)),
    build=convert_factor_design_rule,
    exclude_fields=('id',),
)
