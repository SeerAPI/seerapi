import logging

from sqlmodel import Session, SQLModel, create_engine, select

import seerapi_models  # noqa: F401  注册全部 SQLModel 表
from seerapi_models.glossary import PetGlossaryEntryLink
from solaris.analyze.analyzers.glossary import GlossaryAnalyzer
from solaris.analyze.analyzers.pet._general import MAX_PET_ID
from solaris.analyze.store import SourceStore


def _make_analyzer(*, monsters: list[dict], effect_des: list[dict]) -> GlossaryAnalyzer:
    store = SourceStore.from_memory(
        unity={
            'monsters.json': {'monsters': {'monster': monsters}},
            'effectDes.json': {'root': {'item': effect_des}},
        },
    )
    return GlossaryAnalyzer(store)


def test_glossary_links_pet_ids_up_to_max_pet_id(caplog) -> None:
    analyzer = _make_analyzer(
        monsters=[
            {'id': 13311},
            {'id': MAX_PET_ID},
            {'id': MAX_PET_ID + 1},
        ],
        effect_des=[
            {
                'id': 596,
                'kinddes': '神魂之器',
                'desc': '测试描述',
                'kind': 1,
                'link': '',
                'monster': f'13311,{MAX_PET_ID},{MAX_PET_ID + 1},4543',
            },
        ],
    )

    engine = create_engine('sqlite://')
    SQLModel.metadata.create_all(engine)

    with (
        Session(engine) as session,
        caplog.at_level(logging.WARNING, logger='solaris.analyze.analyzers.glossary'),
    ):
        analyzer.analyze(session)
        session.flush()
        links = session.exec(select(PetGlossaryEntryLink)).all()

    assert {(link.glossary_entry_id, link.pet_id) for link in links} == {
        (596, 13311),
        (596, MAX_PET_ID),
    }
    warnings = [record.getMessage() for record in caplog.records]
    assert warnings == [
        f'术语 596 引用未定义的精灵 {MAX_PET_ID + 1}，忽略该关联',
        '术语 596 引用未定义的精灵 4543，忽略该关联',
    ]
