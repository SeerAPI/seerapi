"""验证 BulkSQLiteSession 与原 SQLAlchemy Session 写入结果的逐表等价性、原子替换及源缓存隔离。"""

from datetime import UTC, datetime
import json
from pathlib import Path
import sqlite3
from unittest.mock import patch

import pytest
from sqlmodel import Session, SQLModel

import seerapi_models  # noqa: F401
from seerapi_models.achievement import (
    AchievementBranchORM,
    AchievementORM,
    AchievementTypeORM,
    TitleAttrBonusORM,
    TitlePartORM,
)
from seerapi_models.effect.buff import BuffORM
from seerapi_models.items import ItemCategoryORM, ItemORM
from seerapi_models.metadata import ApiMetadataBase
from seerapi_models.mintmark import (
    MintmarkBaseAttrORM,
    MintmarkClassCategoryORM,
    MintmarkMaxAttrORM,
    MintmarkORM,
    MintmarkTypeORM,
    UniversalPartORM,
)
from seerapi_models.pet.pet import (
    BaseStatORM,
    PetGenderORM,
    PetMountTypeORM,
    PetORM,
    PetVipBuffORM,
    SkillInPetORM,
    YieldingEvORM,
)
from seerapi_models.skill import (
    SkillCategoryORM,
    SkillEffectTypeORM,
    SkillORM,
)
from solaris.analyze import (
    AnalyzerExecutionError,
    _clear_snapshot,
    _create_import_engine,
    _run_analyzers,
    _validate_foreign_keys,
    run_all_analyzer,
)
from solaris.analyze.base import (
    BaseAnalyzer,
    BaseDataSourceAnalyzer,
    DataImportConfig,
    source_cache_scope,
)
from solaris.analyze.bulk_sqlite import build_record
from solaris.analyze.effects import build_eid_effect
from solaris.analyze.settings import DataSourceDirSettings


def _metadata() -> ApiMetadataBase:
    return ApiMetadataBase(
        api_url='https://api.example.com',
        api_version='v2',
        generator_name='solaris',
        generator_version='200.0.0b1',
        generate_time=datetime(2026, 12, 17, 0, 0, 0, tzinfo=UTC),
    )


class _RichFixtureAnalyzer(BaseAnalyzer):
    """覆盖循环外键、纯自增主键、主外键合一、多对多、Computed 列、单/多值资源路径与共享 EID。"""

    def analyze(self, session: Session) -> None:
        # 字典与基础引用
        session.add(
            build_record(session, PetGenderORM, id=0, name='无', description='无')
        )
        session.add(
            build_record(session, PetVipBuffORM, id=0, name='无', description='无')
        )
        session.add(
            build_record(session, PetMountTypeORM, id=0, name='无', description='无')
        )
        session.add(build_record(session, SkillCategoryORM, id=1, name='物理攻击'))
        session.add(
            build_record(
                session,
                SkillEffectTypeORM,
                id=10,
                args_num=1,
                info='威力+{0}',
                analyze_info='威力+{0}',
                pve_effective=True,
            )
        )
        # 精灵与基础种族值（循环外键 + 1:1 + Computed total）
        from seerapi_models.element_type import ElementTypeORM, TypeCombinationORM

        el = ElementTypeORM(id=1, name='草', name_en='grass')
        tc = TypeCombinationORM(id=1, name='草', name_en='grass', primary=el)
        session.add_all([el, tc])

        from seerapi_models.common import SkillEffectInUseORM

        effect_use = build_record(
            session,
            SkillEffectInUseORM,
            effect_id=10,
            args=[50],
            info='威力+50',
            analyze_info='威力+50',
        )
        skill = build_record(
            session,
            SkillORM,
            id=1001,
            name='撞击',
            type_id=1,
            category_id=1,
            power=35,
            max_pp=35,
            accuracy=100,
            crit_rate=6.25,
            priority=0,
            atk_num=1,
            must_hit=False,
            skill_effect=[effect_use],
        )
        session.add(skill)

        pet = build_record(
            session,
            PetORM,
            id=1,
            name='布布种子',
            type_id=1,
            gender_id=0,
            vipbuff_id=0,
            mount_type_id=0,
            evolution_chain_index=0,
            yielding_exp=64,
            catch_rate=45,
            releaseable=True,
            fusion_master=False,
            fusion_sub=False,
            has_resistance=False,
            resource_id=1,
            base_stats_id=1,
            base_stats=build_record(
                session,
                BaseStatORM,
                id=1,
                atk=49,
                def_=49,
                sp_atk=65,
                sp_def=65,
                spd=45,
                hp=45,
                percent=False,
            ),
            yielding_ev_id=1,
            yielding_ev=build_record(
                session,
                YieldingEvORM,
                id=1,
                atk=0,
                def_=0,
                sp_atk=1,
                sp_def=0,
                spd=0,
                hp=0,
                percent=False,
            ),
            skill_links=[
                build_record(
                    session,
                    SkillInPetORM,
                    pet_id=1,
                    skill_id=1001,
                    learning_level=1,
                    is_special=False,
                    is_advanced=False,
                    is_fifth=False,
                )
            ],
        )
        session.add(pet)

        # 主外键合一（MintmarkBaseAttrORM.mintmark_id -> UniversalPartORM.id）
        session.add(
            build_record(
                session, MintmarkTypeORM, id=3, name='全能', description='全能刻印'
            )
        )
        session.add(build_record(session, MintmarkClassCategoryORM, id=1, name='系列'))
        session.add(
            build_record(
                session,
                MintmarkORM,
                id=40001,
                name='测试刻印',
                desc='测试',
                type_id=3,
                rarity=5,
                universal_part=build_record(
                    session,
                    UniversalPartORM,
                    id=40001,
                    mintmark_class_id=1,
                    is_hidden=False,
                    base_attr_value=build_record(
                        session,
                        MintmarkBaseAttrORM,
                        atk=1,
                        def_=2,
                        sp_atk=3,
                        sp_def=4,
                        spd=5,
                        hp=6,
                        percent=False,
                    ),
                    max_attr_value=build_record(
                        session,
                        MintmarkMaxAttrORM,
                        atk=10,
                        def_=20,
                        sp_atk=30,
                        sp_def=40,
                        spd=50,
                        hp=60,
                        percent=False,
                    ),
                ),
            )
        )

        # 单值显式 None 资源路径 + 默认生成资源路径
        session.add(build_record(session, ItemCategoryORM, id=0, name='普通', max=99))
        item_with_icon = build_record(
            session, ItemORM, id=100, name='带图标', max=99, category_id=0
        )
        item_without_icon = build_record(
            session, ItemORM, id=101, name='无图标', max=99, category_id=0
        )
        item_without_icon.icon_path = None
        session.add_all([item_with_icon, item_without_icon])

        # 多值资源路径（BuffORM.icon_paths）
        session.add(
            BuffORM(
                id=1,
                desc='测试状态',
                tag='测试',
                desc_tag=None,
                buff_type=1,
                icon=[18, 2],
            )
        )

        # 成就 + 称号 + 属性加成（级联主外键合一）
        cat = build_record(
            session, AchievementTypeORM, id=1, name='分类', point_total=10
        )
        branch = build_record(
            session,
            AchievementBranchORM,
            id=10,
            type_id=1,
            name='分支',
            point_total=10,
            is_series=False,
            type=cat,
        )
        ach = build_record(
            session,
            AchievementORM,
            id=2010001,
            name='成就',
            proicon=1,
            point=10,
            desc='描述',
            is_hide=False,
            is_ability_bonus=True,
            ability_desc='攻击+10',
            type_id=1,
            branch_id=10,
            type=cat,
            branch=branch,
            title_part=build_record(
                session,
                TitlePartORM,
                id=99,
                achievement_id=2010001,
                name='称号',
                original_name='称号',
                ability_desc='攻击+10',
                attr_bonus=build_record(
                    session,
                    TitleAttrBonusORM,
                    atk=10,
                    def_=0,
                    sp_atk=0,
                    sp_def=0,
                    spd=0,
                    hp=0,
                    percent=False,
                ),
            ),
        )
        session.add_all([cat, branch, ach])

        # 共享 EID 效果（验证跨记录 args_num 归约与自增发号）
        e1 = build_eid_effect(session, 500, [1])
        e2 = build_eid_effect(session, 500, [1, 2, 3])
        session.add_all([e1, e2])


def _dump_all_tables(db_path: Path) -> dict[str, list[tuple]]:
    conn = sqlite3.connect(db_path)
    try:
        tables = sorted(
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%'"
            )
        )
        result: dict[str, list[tuple]] = {}
        for table in tables:
            col_info = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
            cols = [r[1] for r in col_info]
            json_indices = [i for i, r in enumerate(col_info) if r[2].upper() == 'JSON']
            order_by = ', '.join(f'"{c}"' for c in cols)
            rows = conn.execute(
                f'SELECT * FROM "{table}" ORDER BY {order_by}'
            ).fetchall()
            if json_indices:
                # 归一化 JSON 列（紧凑输出与带空格输出语义等价）
                normalized = []
                for row in rows:
                    vals = list(row)
                    for idx in json_indices:
                        if isinstance(vals[idx], str):
                            vals[idx] = json.loads(vals[idx])
                    normalized.append(tuple(vals))
                rows = normalized
            result[table] = rows
        return result
    finally:
        conn.close()


def _run_legacy_sqlalchemy_path(db_path: Path, metadata: ApiMetadataBase) -> None:
    """运行原始 SQLAlchemy ORM 路径，作为等价性参照基线。"""
    from seerapi_models.core.assets import populate_asset_paths
    from seerapi_models.metadata import ApiMetadataORM

    engine = _create_import_engine(f'sqlite:///{db_path.as_posix()}')
    try:
        SQLModel.metadata.create_all(engine)
        with Session(engine, autoflush=False) as session, session.begin():
            _clear_snapshot(session)
            _run_analyzers(session, [_RichFixtureAnalyzer])
            for record in session.new:
                if isinstance(record, SQLModel):
                    populate_asset_paths(record)
            session.add(ApiMetadataORM(**metadata.model_dump(exclude={'resources'})))
            session.flush()
            _validate_foreign_keys(session)
    finally:
        engine.dispose()


def test_bulk_sqlite_matches_legacy_sqlalchemy_row_for_row(tmp_path: Path):
    meta = _metadata()
    bulk_db = tmp_path / 'bulk.db'
    legacy_db = tmp_path / 'legacy.db'

    run_all_analyzer(
        [_RichFixtureAnalyzer],
        db_url=f'sqlite:///{bulk_db.as_posix()}',
        metadata=meta,
    )
    _run_legacy_sqlalchemy_path(legacy_db, meta)

    bulk_dump = _dump_all_tables(bulk_db)
    legacy_dump = _dump_all_tables(legacy_db)
    assert bulk_dump == legacy_dump
    # 关键数据抽检：Computed 列、显式 None 资源路径、多值资源路径、EID 参数长度归约
    assert bulk_dump['pet_base_stats'][0][-1] == 318
    assert bulk_dump['eid_effect'] == [(500, 3)]
    item_icons = {row[0]: row[1] for row in bulk_dump['item']}
    assert item_icons[100] is not None
    assert item_icons[101] is None


class _BrokenFkAnalyzer(BaseAnalyzer):
    def analyze(self, session: Session) -> None:
        session.add(
            build_record(
                session,
                SkillInPetORM,
                pet_id=99999,
                skill_id=88888,
                is_special=False,
                is_advanced=False,
                is_fifth=False,
            )
        )


def test_failed_bulk_run_preserves_existing_snapshot_and_leaves_no_tmp(tmp_path: Path):
    db_path = tmp_path / 'snapshot.db'
    db_url = f'sqlite:///{db_path.as_posix()}'

    run_all_analyzer([_RichFixtureAnalyzer], db_url=db_url, metadata=_metadata())
    before = _dump_all_tables(db_path)

    with pytest.raises(AnalyzerExecutionError, match='无效外键'):
        run_all_analyzer([_BrokenFkAnalyzer], db_url=db_url, metadata=_metadata())

    assert _dump_all_tables(db_path) == before
    assert list(tmp_path.glob('*.tmp')) == []


def test_source_cache_isolates_append_patch_and_deduplicates_reads(tmp_path: Path):
    unity_dir = tmp_path / 'unity'
    flash_dir = tmp_path / 'flash'
    patch_dir = tmp_path / 'patch'
    html5_dir = tmp_path / 'html5'
    for d in (unity_dir, flash_dir, patch_dir, html5_dir):
        d.mkdir()

    (unity_dir / 'sample.json').write_text(
        json.dumps({'root': {'items': [{'id': 1}]}}), encoding='utf-8'
    )
    (patch_dir / 'sample_patch.json').write_text(
        json.dumps(
            {
                'type': 'unity',
                'target': 'sample.json',
                'mode': 'append',
                'path': 'root.items',
                'content': [{'id': 2}],
            }
        ),
        encoding='utf-8',
    )
    # .xml 后缀但内容为 JSON，以及真正的 XML 文件
    (flash_dir / 'fake_json.xml').write_text('{"1": 100}', encoding='utf-8')
    (flash_dir / 'real.xml').write_text(
        '<Root><Item ID="1" Rate="1.5" Name="测试" /></Root>', encoding='utf-8'
    )

    class _PatchedLoader(BaseDataSourceAnalyzer):
        @classmethod
        def get_data_import_config(cls) -> DataImportConfig:
            return DataImportConfig(
                unity_paths=('sample.json',),
                patch_paths=('sample_patch.json',),
                flash_paths=('fake_json.xml', 'real.xml'),
            )

        def analyze(self, session: Session) -> None:
            return None

    class _PlainLoader(BaseDataSourceAnalyzer):
        @classmethod
        def get_data_import_config(cls) -> DataImportConfig:
            return DataImportConfig(unity_paths=('sample.json',))

        def analyze(self, session: Session) -> None:
            return None

    old_settings = DataImportConfig.SOURCE_DIR_SETTINGS
    DataImportConfig.set_source_dir(
        DataSourceDirSettings(
            BASE_DIR=tmp_path,
            UNITY_DIR=unity_dir,
            FLASH_DIR=flash_dir,
            HTML5_DIR=html5_dir,
            PATCH_DIR=patch_dir,
        )
    )
    try:
        orig_read_bytes = Path.read_bytes
        read_count = 0

        def counting_read_bytes(self: Path) -> bytes:
            nonlocal read_count
            if self.name == 'sample.json':
                read_count += 1
            return orig_read_bytes(self)

        with (
            patch.object(Path, 'read_bytes', counting_read_bytes),
            source_cache_scope(),
        ):
            patched = _PatchedLoader()
            plain = _PlainLoader()

        assert read_count == 1
        assert patched._get_data('unity', 'sample.json')['root']['items'] == [
            {'id': 1},
            {'id': 2},
        ]
        # 补丁不会污染缓存中的原始数据
        assert plain._get_data('unity', 'sample.json')['root']['items'] == [{'id': 1}]
        assert patched._get_data('flash', 'fake_json.xml') == {'1': 100}
        assert patched._get_data('flash', 'real.xml') == {
            'Root': {'Item': {'ID': 1, 'Rate': 1.5, 'Name': '测试'}}
        }
    finally:
        DataImportConfig.set_source_dir(old_settings)
