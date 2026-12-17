"""基于 SQLModel 元数据的极速 SQLite 快照批量写入器。

通过反射 SQLModel._sa_registry 与 SQLModel.metadata 自动推导全部表结构、
列绑定转换、自增主键发号、关系遍历与外键同步，无需手写业务表 SQL，
同时绕过 SQLAlchemy ORM Unit-of-Work 开销，直接以 sqlite3.executemany
在内存中构建快照并原子落盘。
"""

from collections import defaultdict, deque
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from decimal import Decimal
import json
import os
from pathlib import Path
import sqlite3
import tempfile
from typing import Any, TypeVar, cast

from sqlalchemy.dialects import sqlite as sa_sqlite
from sqlalchemy.orm import MANYTOONE, Mapper
from sqlalchemy.schema import CreateIndex, CreateTable
from sqlmodel import Session, SQLModel

from seerapi_models.core.assets import (
    _asset_fields_for_type,
    _AssetPath,
    _format_path,
    _template_fields,
    _validate_path,
    populate_asset_paths,
)

TModel = TypeVar('TModel', bound=SQLModel)


def _dump_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def _normalize_numeric(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    return value


class BulkRecord:
    """跳过 SQLAlchemy ORM 状态机的超轻量行记录，仅供批量导入会话消费。"""

    __slots__ = ('data', 'model_cls')

    def __init__(self, model_cls: type[SQLModel], data: dict[str, Any]) -> None:
        object.__setattr__(self, 'model_cls', model_cls)
        object.__setattr__(self, 'data', data)

    def __getattr__(self, name: str) -> Any:
        data = object.__getattribute__(self, 'data')
        if name in data:
            return data[name]
        model_cls: type[SQLModel] = object.__getattribute__(self, 'model_cls')
        field = model_cls.model_fields.get(name)
        if field is not None:
            if field.default_factory is not None:
                value = field.default_factory()  # type: ignore[call-arg]
                data[name] = value
                return value
            if not field.is_required():
                return field.default
        raise AttributeError(f'{model_cls.__name__!r} BulkRecord 没有属性 {name!r}')

    def __setattr__(self, name: str, value: Any) -> None:
        object.__getattribute__(self, 'data')[name] = value


@dataclass(frozen=True, slots=True)
class _M2MRelMeta:
    attr: str
    secondary_table: str
    local_col: str
    remote_col: str
    parent_attr: str
    child_attr: str


@dataclass(frozen=True, slots=True)
class _DirectRelMeta:
    attr: str
    uselist: bool
    # 每项为 (direction, src_attr, dst_attr):
    # - 'local_to_remote': parent[src_attr] -> child[dst_attr]
    # - 'remote_to_local': child[src_attr] -> parent[dst_attr]
    sync_pairs: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True, slots=True)
class _ModelTableMeta:
    table_name: str
    attr_names: tuple[str, ...]
    col_names: tuple[str, ...]
    proc_indices: tuple[tuple[int, Callable[[Any], Any]], ...]
    auto_pk_attr: str | None
    static_defaults: dict[str, Any]
    factory_defaults: tuple[tuple[str, Callable[[], Any]], ...]
    aliases: dict[str, str]
    m2m_rels: tuple[_M2MRelMeta, ...]
    direct_rels: tuple[_DirectRelMeta, ...]


def _compile_model_meta(
    mappers: dict[type[SQLModel], Mapper[Any]],
) -> dict[type[SQLModel], _ModelTableMeta]:
    dialect = sa_sqlite.dialect()
    compiled: dict[type[SQLModel], _ModelTableMeta] = {}

    for cls, mapper in mappers.items():
        table = mapper.local_table
        col_to_attr = {
            prop.columns[0].name: prop.key
            for prop in mapper.column_attrs
            if len(prop.columns) == 1
        }
        cols = [col for col in table.columns if col.computed is None]
        attr_names = tuple(col_to_attr[col.name] for col in cols)
        col_names = tuple(col.name for col in cols)

        proc_indices: list[tuple[int, Callable[[Any], Any]]] = []
        for idx, col in enumerate(cols):
            type_name = col.type.__class__.__name__
            if type_name in ('Integer', 'AutoString', 'Float'):
                continue
            if type_name == 'Numeric':
                proc_indices.append((idx, _normalize_numeric))
            elif type_name == 'Boolean':
                proc_indices.append((idx, int))
            elif type_name == 'JSON':
                proc_indices.append((idx, _dump_json))
            else:
                bind_proc = col.type.dialect_impl(dialect).bind_processor(dialect)
                if bind_proc is not None:
                    proc_indices.append((idx, bind_proc))

        pks = list(table.primary_key.columns)
        auto_pk_attr: str | None = None
        if (
            len(pks) == 1
            and not pks[0].foreign_keys
            and pks[0].autoincrement in (True, 'auto')
            and str(pks[0].type) == 'INTEGER'
        ):
            auto_pk_attr = col_to_attr[pks[0].name]

        static_defaults: dict[str, Any] = {}
        factory_defaults: list[tuple[str, Callable[[], Any]]] = []
        aliases: dict[str, str] = {}
        for name, field in cls.model_fields.items():
            if field.alias:
                aliases[field.alias] = name
            if field.default_factory is not None:
                factory_defaults.append(
                    (name, cast(Callable[[], Any], field.default_factory))
                )
            elif not field.is_required():
                static_defaults[name] = field.default

        m2m_rels: list[_M2MRelMeta] = []
        direct_rels: list[_DirectRelMeta] = []
        for rel in mapper.relationships:
            target_col_to_attr = {
                prop.columns[0].name: prop.key
                for prop in rel.mapper.column_attrs
                if len(prop.columns) == 1
            }
            if rel.secondary is not None:
                local_pair = next(iter(rel.synchronize_pairs))
                sec_pair = next(iter(rel.secondary_synchronize_pairs))
                m2m_rels.append(
                    _M2MRelMeta(
                        attr=rel.key,
                        secondary_table=rel.secondary.name,
                        local_col=local_pair[1].name,
                        remote_col=sec_pair[1].name,
                        parent_attr=col_to_attr[local_pair[0].name],
                        child_attr=target_col_to_attr[sec_pair[0].name],
                    )
                )
            else:
                sync_pairs: list[tuple[str, str, str]] = []
                for src_col, dst_col in rel.synchronize_pairs:
                    if src_col.table is table:
                        sync_pairs.append(
                            (
                                'local_to_remote',
                                col_to_attr[src_col.name],
                                target_col_to_attr[dst_col.name],
                            )
                        )
                    else:
                        sync_pairs.append(
                            (
                                'remote_to_local',
                                target_col_to_attr[src_col.name],
                                col_to_attr[dst_col.name],
                            )
                        )
                direct_rels.append(
                    _DirectRelMeta(
                        attr=rel.key,
                        uselist=bool(rel.uselist) and rel.direction != MANYTOONE,
                        sync_pairs=tuple(sync_pairs),
                    )
                )

        compiled[cls] = _ModelTableMeta(
            table_name=table.name,
            attr_names=attr_names,
            col_names=col_names,
            proc_indices=tuple(proc_indices),
            auto_pk_attr=auto_pk_attr,
            static_defaults=static_defaults,
            factory_defaults=tuple(factory_defaults),
            aliases=aliases,
            m2m_rels=tuple(m2m_rels),
            direct_rels=tuple(direct_rels),
        )

    return compiled


def _render_bulk_asset_path(
    model_cls: type[SQLModel],
    data: dict[str, Any],
    template: str,
    declaration: _AssetPath,
) -> str | list[str] | None:
    values: dict[str, Any] = {}
    for name in _template_fields(template):
        if name not in model_cls.model_fields:
            raise ValueError(f'路径模板引用未知字段：{name}')
        values[name] = data.get(name)
    if not declaration.multiple:
        return _format_path(template, values, declaration)

    list_fields = [name for name, value in values.items() if isinstance(value, list)]
    if len(list_fields) != 1:
        raise ValueError('路径列表模板必须引用且仅引用一个列表字段')
    item_field = list_fields[0]
    paths = []
    for item in values[item_field]:
        path = _format_path(template, values | {item_field: item}, declaration)
        if path is None:
            raise ValueError('路径列表模板字段不能为空')
        paths.append(path)
    return paths


def _populate_bulk_record_asset_paths(
    record: BulkRecord, explicit_fields: set[str]
) -> None:
    asset_fields = _asset_fields_for_type(record.model_cls)
    if not asset_fields:
        return
    data = record.data
    for name, declaration in asset_fields:
        path = data.get(name)
        if (
            path is None or (declaration.multiple and path == [])
        ) and name not in explicit_fields:
            path = _render_bulk_asset_path(
                record.model_cls, data, declaration.template, declaration
            )
            if path is None and declaration.fallback_template is not None:
                path = _render_bulk_asset_path(
                    record.model_cls,
                    data,
                    declaration.fallback_template,
                    declaration,
                )
        if declaration.multiple:
            if not isinstance(path, list):
                raise ValueError(f'{name} 必须是相对路径列表')
            for item in path:
                _validate_path(item)
        elif path is not None:
            _validate_path(path)
        data[name] = path


def _node_cls_and_dict(obj: object) -> tuple[type[SQLModel] | None, dict[str, Any]]:
    if isinstance(obj, BulkRecord):
        return obj.model_cls, obj.data
    if isinstance(obj, SQLModel):
        return type(obj), obj.__dict__
    return None, {}


class BulkSQLiteSession:
    """面向 SQLite 快照构建的只写批量收集器，兼容 Session.add / add_all / info。"""

    def __init__(self) -> None:
        self.info: dict[str, Any] = {}
        self._roots: list[object] = []

    def add(self, instance: object) -> None:
        self._roots.append(instance)

    def add_all(self, instances: Iterable[object]) -> None:
        self._roots.extend(instances)

    def write_snapshot(
        self, db_path: Path, *, max_foreign_key_errors: int = 20
    ) -> list[tuple[Any, ...]]:
        """将已收集对象一次性写入内存 SQLite、建索引、校验外键并原子落盘。

        Returns:
            外键违规列表（为空表示校验通过并已完成原子落盘）。
        """
        mappers = {
            cast(type[SQLModel], m.class_): m for m in SQLModel._sa_registry.mappers
        }
        cls_meta = _compile_model_meta(mappers)

        # 1. 遍历对象图（兼容 BulkRecord 与标准 SQLModel 实例混用）
        seen: dict[int, object] = {}
        by_cls: dict[type[SQLModel], list[tuple[object, dict[str, Any]]]] = defaultdict(
            list
        )
        bulk_explicit_fields: dict[int, set[str]] = {}
        pk_counters: dict[type[SQLModel], int] = defaultdict(int)
        m2m_edges: list[
            tuple[str, str, str, dict[str, Any], str, dict[str, Any], str]
        ] = []
        fk_syncs: list[tuple[dict[str, Any], str, dict[str, Any], str]] = []

        queue = deque(self._roots)
        while queue:
            obj = queue.popleft()
            if obj is None:
                continue
            oid = id(obj)
            if oid in seen:
                continue
            cls, data = _node_cls_and_dict(obj)
            if cls is None:
                continue
            meta = cls_meta.get(cls)
            if meta is None:
                continue

            if isinstance(obj, BulkRecord):
                # 规范化 alias 并记录显式传入字段，随后补全未传默认值。
                if meta.aliases:
                    for alias, field_name in meta.aliases.items():
                        if alias in data and field_name not in data:
                            data[field_name] = data.pop(alias)
                if _asset_fields_for_type(cls):
                    bulk_explicit_fields[oid] = set(data.keys())
                for field_name, default_val in meta.static_defaults.items():
                    if field_name not in data:
                        data[field_name] = default_val
                for field_name, factory in meta.factory_defaults:
                    if field_name not in data:
                        data[field_name] = factory()

            seen[oid] = obj
            by_cls[cls].append((obj, data))

            if meta.auto_pk_attr is not None:
                cur_pk = data.get(meta.auto_pk_attr)
                if isinstance(cur_pk, int) and cur_pk > pk_counters[cls]:
                    pk_counters[cls] = cur_pk

            for m2m in meta.m2m_rels:
                children = data.get(m2m.attr)
                if not children:
                    continue
                for child in children:
                    if child is None:
                        continue
                    _, child_data = _node_cls_and_dict(child)
                    if id(child) not in seen:
                        queue.append(child)
                    m2m_edges.append(
                        (
                            m2m.secondary_table,
                            m2m.local_col,
                            m2m.remote_col,
                            data,
                            m2m.parent_attr,
                            child_data,
                            m2m.child_attr,
                        )
                    )

            for direct in meta.direct_rels:
                val = data.get(direct.attr)
                if val is None:
                    continue
                children = val if direct.uselist else (val,)
                for child in children:
                    if child is None:
                        continue
                    _, child_data = _node_cls_and_dict(child)
                    if id(child) not in seen:
                        queue.append(child)
                    for direction, src_attr, dst_attr in direct.sync_pairs:
                        if direction == 'local_to_remote':
                            fk_syncs.append((child_data, dst_attr, data, src_attr))
                        else:
                            fk_syncs.append((data, dst_attr, child_data, src_attr))

        # 2. 为纯自增主键（非外键）且值为 None 的记录分配确定性递增主键
        for cls, items in by_cls.items():
            auto_pk_attr = cls_meta[cls].auto_pk_attr
            if auto_pk_attr is None:
                continue
            counter = pk_counters[cls]
            for _, data in items:
                if data.get(auto_pk_attr) is None:
                    counter += 1
                    data[auto_pk_attr] = counter
            pk_counters[cls] = counter

        # 3. 按关系同步外键列（最多迭代 4 轮以覆盖多级级联外键）
        for _ in range(4):
            updated = False
            for dst_data, dst_attr, src_data, src_attr in fk_syncs:
                if dst_data.get(dst_attr) is None:
                    val = src_data.get(src_attr)
                    if val is not None:
                        dst_data[dst_attr] = val
                        updated = True
            if not updated:
                break

        # 4. 填充资源路径
        for cls, items in by_cls.items():
            if not _asset_fields_for_type(cls):
                continue
            for obj, _ in items:
                if isinstance(obj, BulkRecord):
                    _populate_bulk_record_asset_paths(
                        obj, bulk_explicit_fields.get(id(obj), set())
                    )
                elif isinstance(obj, SQLModel):
                    populate_asset_paths(obj)

        # 5. 在内存 SQLite 中建表 → 批量插入 → 延迟建索引 → 外键校验
        dialect = sa_sqlite.dialect()
        mem_conn = sqlite3.connect(':memory:')
        try:
            mem_conn.execute('PRAGMA synchronous = OFF')
            mem_conn.execute('PRAGMA journal_mode = OFF')
            mem_conn.execute('PRAGMA temp_store = MEMORY')
            mem_conn.execute('PRAGMA foreign_keys = OFF')

            index_ddls: list[str] = []
            with mem_conn:
                for table in SQLModel.metadata.tables.values():
                    mem_conn.execute(str(CreateTable(table).compile(dialect=dialect)))
                    for index in table.indexes:
                        index_ddls.append(
                            str(CreateIndex(index).compile(dialect=dialect))
                        )

            with mem_conn:
                for cls, items in by_cls.items():
                    meta = cls_meta[cls]
                    quoted_cols = ', '.join(f'"{c}"' for c in meta.col_names)
                    placeholders = ', '.join('?' for _ in meta.col_names)
                    sql = (
                        f'INSERT INTO "{meta.table_name}" ({quoted_cols}) '
                        f'VALUES ({placeholders})'
                    )
                    attr_names = meta.attr_names
                    proc_indices = meta.proc_indices
                    if not proc_indices:
                        rows = [
                            tuple(data.get(attr) for attr in attr_names)
                            for _, data in items
                        ]
                    else:
                        rows = []
                        for _, data in items:
                            row = [data.get(attr) for attr in attr_names]
                            for idx, proc in proc_indices:
                                val = row[idx]
                                if val is not None:
                                    row[idx] = proc(val)
                            rows.append(tuple(row))
                    mem_conn.executemany(sql, rows)

                # 写入多对多关联表，统一列序去重以避免双向关系重复插入。
                m2m_grouped: dict[tuple[str, str, str], set[tuple[Any, Any]]] = (
                    defaultdict(set)
                )
                for (
                    sec_table,
                    col1,
                    col2,
                    parent_data,
                    parent_attr,
                    child_data,
                    child_attr,
                ) in m2m_edges:
                    pv = parent_data.get(parent_attr)
                    cv = child_data.get(child_attr)
                    if pv is None or cv is None:
                        continue
                    if col1 <= col2:
                        m2m_grouped[(sec_table, col1, col2)].add((pv, cv))
                    else:
                        m2m_grouped[(sec_table, col2, col1)].add((cv, pv))
                for (sec_table, col1, col2), pairs_set in m2m_grouped.items():
                    sql = (
                        f'INSERT OR IGNORE INTO "{sec_table}" ("{col1}", "{col2}") '
                        'VALUES (?, ?)'
                    )
                    mem_conn.executemany(sql, list(pairs_set))

            with mem_conn:
                for ddl in index_ddls:
                    mem_conn.execute(ddl)

            mem_conn.execute('PRAGMA foreign_keys = ON')
            violations = mem_conn.execute('PRAGMA foreign_key_check').fetchmany(
                max_foreign_key_errors
            )
            if violations:
                return violations

            # 6. 外键全部通过后再原子落盘，失败时不破坏原有快照文件。
            target = db_path.resolve()
            if not target.parent.exists():
                raise FileNotFoundError(f'目标数据库目录不存在: {target.parent}')
            fd, tmp_name = tempfile.mkstemp(
                dir=target.parent, prefix=f'.{target.name}.', suffix='.tmp'
            )
            os.close(fd)
            tmp_path = Path(tmp_name)
            # VACUUM INTO 要求输出文件尚不存在，先移除 mkstemp 占位文件。
            tmp_path.unlink()
            try:
                mem_conn.execute('VACUUM INTO ?', (str(tmp_path),))
                os.replace(tmp_path, target)
            except BaseException:
                if tmp_path.exists():
                    tmp_path.unlink()
                raise
            return []
        finally:
            mem_conn.close()


def build_record(
    session: Session | BulkSQLiteSession,
    model_cls: type[TModel],
    **kwargs: Any,
) -> TModel:
    """根据会话类型创建轻量行记录或标准 ORM 实例。

    - 在 BulkSQLiteSession 中返回零 instrumentation 的 BulkRecord；
    - 在普通 SQLAlchemy Session（如单元测试或非 SQLite 目标）中返回标准 ORM 对象。
    """
    if isinstance(session, BulkSQLiteSession):
        return cast(TModel, BulkRecord(model_cls, kwargs))
    return model_cls(**kwargs)
