"""现有数据库输出器能完整持久化因子关卡的嵌套关联对象。"""

from sqlmodel import Session, SQLModel, create_engine, select

from seerapi_models import (
    FactorDesign,
    FactorDesignDifficulty,
    FactorDesignDifficultyBannedPetLink,
    FactorDesignDifficultyORM,
    FactorDesignDifficultyRuleLink,
    FactorDesignLevel,
    FactorDesignORM,
    FactorDesignRule,
    FactorDesignRuleORM,
    FactorDesignTask,
    FactorDesignTaskORM,
)
from seerapi_models.common import ResourceRef
from solaris.analyze.output.db import write_result_to_db


def test_writer_persists_complete_factor_design_graph():
    rule = FactorDesignRule(id=7, tips='规则', fail_tips='', args=[6], user_info=[])
    design = FactorDesign(
        id=5,
        reward=ResourceRef.from_res_name(100, 'factor'),
        difficulties=[
            FactorDesignDifficulty(
                level=level,
                reward_count=18,
                tasks=[
                    FactorDesignTask(
                        desc='BOSS',
                        is_single_pet=True,
                        boss_pet=ResourceRef.from_res_name(1, 'pet'),
                    )
                ],
                banned_pets=[ResourceRef.from_res_name(2, 'pet')],
                rules=[rule],
            )
            for level in (FactorDesignLevel.normal, FactorDesignLevel.hard)
        ],
    )
    engine = create_engine('sqlite://')
    try:
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session:
            write_result_to_db(session, {design.id: design})
            # 输出器已有的跳过重复资源行为也应适用于整个对象图。
            write_result_to_db(session, {design.id: design})
        with Session(engine) as session:
            for model, expected in (
                (FactorDesignORM, 1),
                (FactorDesignDifficultyORM, 2),
                (FactorDesignTaskORM, 2),
                (FactorDesignRuleORM, 1),
                (FactorDesignDifficultyRuleLink, 2),
                (FactorDesignDifficultyBannedPetLink, 2),
            ):
                assert len(session.exec(select(model)).all()) == expected
            normal, hard = session.get(FactorDesignORM, 5).difficulties
            assert normal.rule_links[0].rule is hard.rule_links[0].rule
            assert normal.tasks[0].boss_pet_id == 1
            assert normal.banned_pet_links[0].pet_id == 2
    finally:
        engine.dispose()
