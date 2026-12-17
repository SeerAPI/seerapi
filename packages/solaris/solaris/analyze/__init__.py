"""将客户端配置解析为数据库中的完整数据快照。"""

from collections.abc import Sequence
from pathlib import Path
from sqlite3 import Connection
from typing import cast

from sqlalchemy import Engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.schema import sort_tables_and_constraints
from sqlmodel import Session, SQLModel, create_engine
from tqdm import tqdm

from seerapi_models.core.assets import populate_asset_paths
from seerapi_models.metadata import ApiMetadataBase, ApiMetadataORM
from solaris.utils import import_all_classes

from .base import BaseAnalyzer, source_cache_scope
from .bulk_sqlite import BulkSQLiteSession

ANALYZER_DEFAULT_PACKAGE_NAME = 'solaris.analyze.analyzers'
MAX_FOREIGN_KEY_ERRORS = 20


class AnalyzerExecutionError(RuntimeError):
    """某个分析器无法解析或写入数据。"""


def import_analyzer_classes(
    package_name: str = ANALYZER_DEFAULT_PACKAGE_NAME,
) -> list[type[BaseAnalyzer]]:
    return sorted(
        set(import_all_classes(package_name, BaseAnalyzer)),
        key=lambda cls: (cls.__module__, cls.__name__),
    )


def _resolve_sqlite_file_path(db_url: str) -> Path | None:
    """判断 db_url 是否指向本地 SQLite 文件；内存库与非 SQLite 返回 None。"""
    url = make_url(db_url)
    if url.get_backend_name() != 'sqlite':
        return None
    if not url.database or url.database == ':memory:':
        return None
    if url.query.get('mode') == 'memory':
        return None
    return Path(url.database)


def run_all_analyzer(
    analyzers: Sequence[type[BaseAnalyzer]],
    *,
    db_url: str,
    metadata: ApiMetadataBase,
) -> None:
    """在一个事务中替换数据快照，失败时保留上次成功写入的数据。

    所有分析器共享会话，仅添加记录，不提交事务。跨资源关系使用外键，
    不传递分析器结果；SQLite 在事务末尾检查外键，以允许资源循环引用。
    """
    if not analyzers:
        raise ValueError('没有可执行的分析器，数据库未修改')

    sqlite_file = _resolve_sqlite_file_path(db_url)
    if sqlite_file is not None:
        _run_all_analyzer_sqlite_bulk(analyzers, db_path=sqlite_file, metadata=metadata)
        return

    engine = _create_import_engine(db_url)
    try:
        SQLModel.metadata.create_all(engine)
        # 删除旧快照与写入新快照必须处于同一事务；任一步失败都恢复旧数据。
        # 关闭自动 flush，避免跨分析器的外键目标尚未添加时提前执行 INSERT。
        with (
            source_cache_scope(),
            Session(engine, autoflush=False) as session,
            session.begin(),
        ):
            _clear_snapshot(session)
            _run_analyzers(session, analyzers)
            for record in session.new:
                if isinstance(record, SQLModel):
                    populate_asset_paths(record)
            session.add(ApiMetadataORM(**metadata.model_dump(exclude={'resources'})))
            session.flush()
            _validate_foreign_keys(session)
    finally:
        engine.dispose()


def _run_all_analyzer_sqlite_bulk(
    analyzers: Sequence[type[BaseAnalyzer]],
    *,
    db_path: Path,
    metadata: ApiMetadataBase,
) -> None:
    """使用内存批量收集 + VACUUM INTO 原子替换，大幅降低 SQLite 快照写入开销。"""
    bulk_session = BulkSQLiteSession()
    with source_cache_scope():
        _run_analyzers(cast(Session, bulk_session), analyzers)
    bulk_session.add(ApiMetadataORM(**metadata.model_dump(exclude={'resources'})))
    violations = bulk_session.write_snapshot(
        db_path, max_foreign_key_errors=MAX_FOREIGN_KEY_ERRORS
    )
    if violations:
        raise AnalyzerExecutionError(
            f'数据库存在无效外键（最多显示 {MAX_FOREIGN_KEY_ERRORS} 条）: {violations}'
        )


def _create_import_engine(db_url: str) -> Engine:
    engine = create_engine(db_url)
    if engine.dialect.name == 'sqlite':

        @event.listens_for(engine, 'connect')
        def enable_foreign_keys(connection: Connection, _record: object) -> None:
            connection.execute('PRAGMA foreign_keys = ON')

    return engine


def _clear_snapshot(session: Session) -> None:
    if session.get_bind().dialect.name == 'sqlite':
        # 精灵与种族值等表互相引用，约束必须延后到完整快照写入之后检查。
        session.execute(text('PRAGMA defer_foreign_keys = ON'))
    ordered_tables = sort_tables_and_constraints(SQLModel.metadata.tables.values())
    # 先删除引用方，避免反复扫描尚未清空的关联表；None 项代表延后的环状约束。
    for table, _ in reversed(ordered_tables):
        if table is not None:
            session.execute(table.delete())


def _run_analyzers(session: Session, analyzers: Sequence[type[BaseAnalyzer]]) -> None:
    with tqdm(list(dict.fromkeys(analyzers)), leave=False) as progress:
        for analyzer_class in progress:
            progress.set_description(analyzer_class.__name__)
            try:
                analyzer_class().analyze(session)
            except Exception as exc:
                # 在调度边界补充分析器名称，保留原异常链以定位具体配置或字段。
                raise AnalyzerExecutionError(
                    f'{analyzer_class.__name__} 解析失败: {exc}'
                ) from exc


def _validate_foreign_keys(session: Session) -> None:
    if session.get_bind().dialect.name != 'sqlite':
        return
    violations = session.execute(text('PRAGMA foreign_key_check')).fetchmany(
        MAX_FOREIGN_KEY_ERRORS
    )
    if violations:
        raise AnalyzerExecutionError(
            f'数据库存在无效外键（最多显示 {MAX_FOREIGN_KEY_ERRORS} 条）: {violations}'
        )
