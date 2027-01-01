"""验证 SourceStore 透明补丁引擎、校验报告、内存隔离与内置封闭枚举。"""

from copy import deepcopy
import json
import logging
from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel, create_engine, select

import seerapi_models  # noqa: F401
from seerapi_models.autocard.card import AutocardCardTypeORM
from seerapi_models.effect.abnormal import (
    AbnormalEffectCategoryORM,
    AbnormalEffectORM,
    ResistanceCategoryORM,
)
from seerapi_models.items.equip import EquipEffectiveOccasionORM, EquipTypeORM
from seerapi_models.mintmark import MintmarkTypeORM
from seerapi_models.pet.pet import PetGenderORM, PetMountTypeORM, PetVipBuffORM
from seerapi_models.skill import SkillCategoryORM, SkillHideEffectORM
from solaris.analyze.analyzers.autocard.analyzer import AutocardCardAnalyzer
from solaris.analyze.analyzers.battle_effect import BattleEffectAnalyzer
from solaris.analyze.analyzers.items._general import ItemAnalyzer
from solaris.analyze.analyzers.items.equip import EquipAnalyzer
from solaris.analyze.analyzers.mintmark import MintmarkAnalyzer
from solaris.analyze.analyzers.pet.pet import PetAnalyzer
from solaris.analyze.analyzers.skill.analyzer import SkillAnalyzer
from solaris.analyze.settings import DataSourceDirSettings
from solaris.analyze.store import SourcePatchError, SourceStore


def _make_disk_dirs(tmp_path: Path) -> DataSourceDirSettings:
    for name in ('unity', 'flash', 'html5', 'patch'):
        (tmp_path / name).mkdir()
    return DataSourceDirSettings(BASE_DIR=tmp_path)


def _make_session() -> Session:
    engine = create_engine('sqlite://')
    SQLModel.metadata.create_all(engine)
    return Session(engine)


class TestSourceStorePatchEngine:
    """验证结构化补丁、遗留补丁与严格校验行为。"""

    def test_missing_target_warns_by_default_and_raises_when_strict(
        self, tmp_path: Path, caplog
    ):
        settings = _make_disk_dirs(tmp_path)
        (settings.PATCH_DIR / 'skill_effect.json').write_text(
            json.dumps(
                {
                    'type': 'unity',
                    'target': 'skillEffect.json',
                    'mode': 'append',
                    'path': 'data',
                    'content': [{'id': 21}],
                }
            ),
            encoding='utf-8',
        )

        with caplog.at_level(logging.WARNING, logger='solaris.analyze.store'):
            store = SourceStore(settings)

        assert len(store.patch_report.issues) == 1
        assert store.patch_report.issues[0].kind == 'missing_target'
        assert store.patch_report.issues[0].target == 'unity/skillEffect.json'
        assert store.patch_report.has_errors is True
        assert 'unity/skillEffect.json' in caplog.text

        with pytest.raises(SourcePatchError, match=r'unity/skillEffect\.json'):
            SourceStore(settings, strict_patches=True)

    def test_scan_patch_dir_ignores_assets_patch_directory(self, tmp_path: Path):
        settings = _make_disk_dirs(tmp_path)
        assets_dir = settings.PATCH_DIR / 'assets'
        assets_dir.mkdir()
        # 即使 assets/ 下存在包含 target/ops 或非数据补丁格式的 JSON，也不应被 SourceStore 误解析。
        (assets_dir / 'manifest.json').write_text(
            json.dumps(
                {
                    'schema': 'seerapi-asset-patch/v1',
                    'patches': [],
                }
            ),
            encoding='utf-8',
        )
        (assets_dir / 'ignored_even_with_target_ops.json').write_text(
            json.dumps({'target': 'invalid', 'ops': 'invalid'}),
            encoding='utf-8',
        )

        store = SourceStore(settings, strict_patches=True)
        assert store.patch_report.issues == []
        assert store.patch_report.applications == []

    def test_missing_path_warns_or_raises_when_strict(self):
        patch = {
            'type': 'unity',
            'target': 'sample.json',
            'mode': 'append',
            'path': 'root.nonexistent',
            'content': [{'id': 1}],
        }
        store = SourceStore.from_memory(
            unity={'sample.json': {'root': {'items': []}}},
            patches={'bad_path.json': patch},
        )
        assert store.get('unity', 'sample.json') == {'root': {'items': []}}
        assert [i.kind for i in store.patch_report.issues] == ['missing_path']

        strict_store = SourceStore.from_memory(
            unity={'sample.json': {'root': {'items': []}}},
            patches={'bad_path.json': patch},
            strict_patches=True,
        )
        with pytest.raises(SourcePatchError, match=r'root\.nonexistent'):
            strict_store.get('unity', 'sample.json')

    def test_legacy_append_detects_stale_and_conflict_entries(self):
        original = {
            'root': {
                'items': [
                    {'id': 1, 'name': '相同'},
                    {'id': 2, 'name': '上游新版'},
                ]
            }
        }
        snapshot = deepcopy(original)
        store = SourceStore.from_memory(
            unity={'items.json': original},
            patches={
                'items_patch.json': {
                    'type': 'unity',
                    'target': 'items.json',
                    'mode': 'append',
                    'path': 'root.items',
                    'content': [
                        {'id': 1, 'name': '相同'},
                        {'id': 2, 'name': '旧补丁'},
                        {'id': 3, 'name': '新增'},
                    ],
                }
            },
        )

        result = store.get('unity', 'items.json')
        # 原始测试夹具不被修改
        assert original == snapshot
        # id=1 相同被跳过，id=2 保留遗留追加行为但记录 conflict，id=3 正常追加
        assert result['root']['items'] == [
            {'id': 1, 'name': '相同'},
            {'id': 2, 'name': '上游新版'},
            {'id': 2, 'name': '旧补丁'},
            {'id': 3, 'name': '新增'},
        ]
        assert [(i.kind, i.record_id) for i in store.patch_report.issues] == [
            ('stale', 1),
            ('conflict', 2),
        ]

    def test_structured_add_missing_never_overwrites_upstream(self):
        store = SourceStore.from_memory(
            unity={
                'moves.json': {
                    'root': {
                        'moves': {
                            'move': [
                                {'id': 1, 'side_effect': [5]},
                                {'id': 2, 'side_effect': []},
                            ]
                        }
                    }
                }
            },
            patches={
                'moves.json': {
                    'target': {'source': 'unity', 'file': 'moves.json'},
                    'reason': '测试仅补缺失记录',
                    'ops': [
                        {
                            'op': 'add_missing',
                            'path': 'root.moves.move',
                            'key': 'id',
                            'items': [
                                {'id': 1, 'side_effect': []},
                                {'id': 2, 'side_effect': []},
                                {'id': 3, 'side_effect': [10]},
                            ],
                        }
                    ],
                }
            },
        )

        moves = store.get('unity', 'moves.json')['root']['moves']['move']
        assert moves == [
            {'id': 1, 'side_effect': [5]},
            {'id': 2, 'side_effect': []},
            {'id': 3, 'side_effect': [10]},
        ]
        assert [(i.kind, i.record_id) for i in store.patch_report.issues] == [
            ('conflict', 1),
            ('stale', 2),
        ]

    def test_structured_replace_merge_and_remove_ops(self):
        store = SourceStore.from_memory(
            unity={
                'mintmark.json': {
                    'mint_marks': {
                        'mint_mark': [
                            {'id': 10, 'arg': [1], 'name': 'A'},
                            {'id': 20187, 'arg': [50], 'name': '飓风利袭'},
                            {'id': 99, 'arg': [], 'name': '坏记录'},
                        ]
                    }
                }
            },
            patches={
                'mintmark.json': {
                    'target': {'source': 'unity', 'file': 'mintmark.json'},
                    'ops': [
                        {
                            'op': 'replace',
                            'path': 'mint_marks.mint_mark',
                            'key': 'id',
                            'items': [
                                {'id': 10, 'arg': [2], 'name': 'A+'},
                                {'id': 11, 'arg': [], 'name': 'B'},
                            ],
                        },
                        {
                            'op': 'merge',
                            'path': 'mint_marks.mint_mark',
                            'key': 'id',
                            'id': 20187,
                            'expect': {'arg': [50]},
                            'set': {'arg': []},
                        },
                        {
                            'op': 'remove',
                            'path': 'mint_marks.mint_mark',
                            'key': 'id',
                            'ids': [99],
                        },
                    ],
                }
            },
        )

        items = store.get('unity', 'mintmark.json')['mint_marks']['mint_mark']
        assert items == [
            {'id': 10, 'arg': [2], 'name': 'A+'},
            {'id': 20187, 'arg': [], 'name': '飓风利袭'},
            {'id': 11, 'arg': [], 'name': 'B'},
        ]
        assert store.patch_report.issues == []

    def test_structured_merge_expect_mismatch_skips_and_fails_in_strict_mode(self):
        patch = {
            'target': {'source': 'unity', 'file': 'mintmark.json'},
            'ops': [
                {
                    'op': 'merge',
                    'path': 'mint_marks.mint_mark',
                    'key': 'id',
                    'id': 20187,
                    'expect': {'arg': [50]},
                    'set': {'arg': []},
                }
            ],
        }
        store = SourceStore.from_memory(
            unity={
                'mintmark.json': {
                    'mint_marks': {'mint_mark': [{'id': 20187, 'arg': [99]}]}
                }
            },
            patches={'mintmark.json': patch},
        )
        items = store.get('unity', 'mintmark.json')['mint_marks']['mint_mark']
        assert items == [{'id': 20187, 'arg': [99]}]
        assert [(i.kind, i.record_id) for i in store.patch_report.issues] == [
            ('expect_mismatch', 20187)
        ]

        strict_store = SourceStore.from_memory(
            unity={
                'mintmark.json': {
                    'mint_marks': {'mint_mark': [{'id': 20187, 'arg': [99]}]}
                }
            },
            patches={'mintmark.json': patch},
            strict_patches=True,
        )
        with pytest.raises(SourcePatchError, match='前置断言不匹配'):
            strict_store.validate_patches()

    def test_table_loading_supports_both_legacy_envelope_and_plain_json(
        self, tmp_path: Path
    ):
        settings = _make_disk_dirs(tmp_path)
        (settings.PATCH_DIR / 'legacy_table.json').write_text(
            json.dumps(
                {
                    'type': 'patch',
                    'target': 'legacy_table.json',
                    'mode': 'create',
                    'path': '',
                    'content': {'1': {'id': 1, 'name': '永夜纪年'}},
                }
            ),
            encoding='utf-8',
        )
        (settings.PATCH_DIR / 'plain_table.json').write_text(
            json.dumps([{'id': 2, 'name': '莱达物语'}]),
            encoding='utf-8',
        )

        store = SourceStore(settings)
        assert store.get('patch', 'legacy_table.json') == {
            1: {'id': 1, 'name': '永夜纪年'}
        }
        assert store.get('patch', 'plain_table.json') == {
            2: {'id': 2, 'name': '莱达物语'}
        }
        assert store.patch_report.issues == []

    def test_base_item_analyzer_merges_max_without_mutating_store(self):
        raw_cat_items = {
            'root': {
                'items': [
                    {'id': 1, 'name': '测试物品', 'max': 0, 'cat_id': 0},
                ]
            }
        }
        store = SourceStore.from_memory(
            unity={
                'itemsOptimizeCat.json': {
                    'root': {
                        'cats': [
                            {
                                'id': 0,
                                'db_cat_id': 0,
                                'max': 99,
                                'name': '常规',
                                'url': '',
                            }
                        ]
                    }
                },
                'itemsTip.json': {'root': {'item': []}},
                'itemsOptimizeCatItems0.json': raw_cat_items,
            }
        )
        analyzer = ItemAnalyzer(store)
        merged = analyzer.get_category_items(0)
        assert merged['root']['items'][0]['max'] == 99
        # SourceStore 内缓存的源数据未被分析器就地污染
        assert (
            store.get('unity', 'itemsOptimizeCatItems0.json')['root']['items'][0]['max']
            == 0
        )


class TestBuiltinClosedEnums:
    """验证 11 个封闭枚举已内置于 solaris，无需外部 patch 文件即可生成字典表。"""

    def test_analyzers_persist_closed_enums_without_enum_patch_files(self):
        store = SourceStore.from_memory(
            unity={
                # Autocard
                'autocardContent.json': {'data': []},
                'autocardNature.json': {'data': []},
                'autocardRole.json': {'data': []},
                'autocardSeasonEffect.json': {'data': []},
                # BattleEffect
                'battle_effects.json': {
                    'battle_effects': {
                        'battle_effect': [
                            {
                                'sub_effect': [
                                    {
                                        'id': 3,
                                        'name': '寄生对手',
                                        'efftype': 2,
                                        'ctrl': 0,
                                        'weaken': 1,
                                        'dependent': 0,
                                        'restriction': 0,
                                        'derivation': 0,
                                    }
                                ]
                            }
                        ]
                    }
                },
                'effectDes.json': {'root': {'item': []}},
                # Equip
                'itemsOptimizeCat.json': {'root': {'cats': []}},
                'itemsTip.json': {'root': {'item': []}},
                'itemsOptimizeCatItems1.json': {'root': {'items': []}},
                'itemsOptimizeCatItems13.json': {'root': {'items': []}},
                'suit.json': {'root': {'item': []}},
                'equip.json': {'equips': {'equip': []}},
                'clothPos.json': {'clothpos': []},
                # Mintmark
                'mintmark.json': {
                    'mint_marks': {'mintmark_class': [], 'mint_mark': []}
                },
                # Pet
                'monsters.json': {'monsters': {'monster': []}},
                'pvp_ban.json': {'data': []},
                'pvp_ban_expert.json': {'data': []},
                'pvp_vote.json': {'data': []},
                'pvpCostMode_cost.json': {'item': []},
                'petCompositio.json': {'data': []},
                # Skill
                'effectInfo.json': {'root': {'param_type': [], 'effect': []}},
                'skill_effect.json': {'data': []},
                'skillTypes.json': {'root': {'item': []}},
                'moves.json': {'root': {'moves': {'move': []}}},
                'awakendetail.json': {'root': {'task': []}},
            },
            flash={
                'config.xml.ItemSeXMLInfo.xml': {'Equips': {'Equip': []}},
                'config.xml.ItemXMLInfo.xml': {'root': {'items': []}},
                'config.xml.CountermarkXMLInfo.xml': {'MintMarks': {'MintMark': []}},
                'config.xml.PetXMLInfo.xml': {'Monsters': {'Monster': []}},
                'config.xml.PetLeftAndRightXmlInfo_petClass.xml': {},
                'config.xml.SkillXMLInfo.xml': {'root': {'item': []}},
            },
            patch={
                'battle_effects_custom.json': [
                    {'id': 3, 'desc': '寄生对手说明'},
                ],
            },
        )

        with _make_session() as session:
            for analyzer_cls in (
                AutocardCardAnalyzer,
                BattleEffectAnalyzer,
                EquipAnalyzer,
                MintmarkAnalyzer,
                PetAnalyzer,
                SkillAnalyzer,
            ):
                analyzer_cls(store).analyze(session)
            session.flush()

            assert len(session.exec(select(AutocardCardTypeORM)).all()) == 4
            assert len(session.exec(select(AbnormalEffectCategoryORM)).all()) == 5
            assert len(session.exec(select(ResistanceCategoryORM)).all()) == 3
            assert len(session.exec(select(AbnormalEffectORM)).all()) == 1
            assert len(session.exec(select(EquipTypeORM)).all()) == 7
            assert len(session.exec(select(EquipEffectiveOccasionORM)).all()) == 3
            assert len(session.exec(select(MintmarkTypeORM)).all()) == 3
            assert len(session.exec(select(PetGenderORM)).all()) == 3
            assert len(session.exec(select(PetVipBuffORM)).all()) == 3
            assert len(session.exec(select(PetMountTypeORM)).all()) == 3
            assert len(session.exec(select(SkillCategoryORM)).all()) == 3
            assert len(session.exec(select(SkillHideEffectORM)).all()) == 9
