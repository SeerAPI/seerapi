"""因子关卡分析器可将嵌套关联对象完整持久化到数据库并还原为 API 模型。"""

import asyncio

from sqlalchemy.orm import selectinload
from sqlmodel import Session, SQLModel, create_engine, select

import seerapi_models  # noqa: F401  注册全部 SQLModel 表
from seerapi_models import (
    FactorDesignDifficultyBannedPetLink,
    FactorDesignDifficultyORM,
    FactorDesignDifficultyRuleLink,
    FactorDesignLevel,
    FactorDesignORM,
    FactorDesignRuleORM,
    FactorDesignTaskORM,
)
from seerapi_models.core.conversion import to_api
from solaris.analyze.analyzers.factor_design import DesignAnalyzer


def test_design_analyzer_persists_complete_factor_design_graph():
    battle = {
        'desc': '依次挑战',
        'task': [
            {
                'id': 1,
                'desc': 'BOSS',
                'battle_boss': 1,
                'battle_type': 1,
                'battlelevel': 3,
            }
        ],
        'battle_cnt': 1,
        'out': 18,
        'task_style': 1,
        'rule_id': '7 8',
    }
    design_item = {
        'id': 5,
        'achievement': None,
        'configure': None,
        'easy_battle': None,
        'normal_battle': battle,
        'hard_battle': dict(battle),
        'reward': {
            'item_id': 100,
            'mint_mark_id': 0,
            'gain_value': 0,
            'monster_id': 1,
        },
        'rules': {
            'rule': [
                {
                    'id': 7,
                    'mould_id': 2,
                    'args': '6',
                    'check_tips': '规则',
                    'fail_tips': '',
                    'repeat_tips': '',
                    'user_info': '',
                },
                {
                    'id': 8,
                    'mould_id': 3,
                    'args': '2',
                    'check_tips': '禁用精灵',
                    'fail_tips': '',
                    'repeat_tips': '',
                    'user_info': '',
                },
            ]
        },
        'sweep': None,
    }

    analyzer = object.__new__(DesignAnalyzer)
    analyzer.data = {
        'unity': {
            'new_super_design.json': {'root': {'design': [design_item]}},
            'achievements.json': {'achievement_rules': {'type': []}},
        },
        'html5': {},
        'flash': {},
        'patch': {},
    }

    engine = create_engine('sqlite://')
    try:
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session:
            analyzer.analyze(session)
            session.commit()

        with Session(engine) as session:
            for model, expected in (
                (FactorDesignORM, 1),
                (FactorDesignDifficultyORM, 2),
                (FactorDesignTaskORM, 2),
                (FactorDesignRuleORM, 2),
                (FactorDesignDifficultyRuleLink, 4),
                (FactorDesignDifficultyBannedPetLink, 2),
            ):
                assert len(session.exec(select(model)).all()) == expected

            design = session.exec(
                select(FactorDesignORM)
                .where(FactorDesignORM.id == 5)
                .options(
                    selectinload(FactorDesignORM.difficulties).selectinload(
                        FactorDesignDifficultyORM.tasks
                    ),
                    selectinload(FactorDesignORM.difficulties)
                    .selectinload(FactorDesignDifficultyORM.rule_links)
                    .selectinload(FactorDesignDifficultyRuleLink.rule),
                    selectinload(FactorDesignORM.difficulties).selectinload(
                        FactorDesignDifficultyORM.banned_pet_links
                    ),
                )
            ).one()
            normal, hard = design.difficulties
            assert [d.level for d in design.difficulties] == [
                FactorDesignLevel.normal,
                FactorDesignLevel.hard,
            ]
            assert normal.rule_links[0].rule is hard.rule_links[0].rule
            assert normal.tasks[0].boss_pet_id == 1
            assert normal.banned_pet_links[0].pet_id == 2

            api_design = asyncio.run(to_api(design))
            assert api_design.id == 5
            assert [r.id for r in api_design.difficulties[0].rules] == [7, 8]
            assert [p.id for p in api_design.difficulties[0].banned_pets] == [2]
    finally:
        engine.dispose()
