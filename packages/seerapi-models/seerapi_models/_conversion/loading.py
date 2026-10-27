"""批量补齐缺失属性，不覆盖已有值，也不自动写入数据库。"""

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from sqlalchemy import and_, inspect, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import load_only, raiseload, selectinload
from sqlalchemy.orm.base import NO_VALUE

from .plans import ConversionPlan, Relation
from .state import APIConversionError
from .validation import (
    fields_for_plan,
    relation_enabled,
    relation_plan,
    relationship_keys,
    validate_relation,
)

_BATCH_SIZE = 200


@dataclass(frozen=True)
class _Node:
    value: Any
    root: object
    path: str = ''

    def error(self, name: str, reason: str) -> APIConversionError:
        path = '.'.join(part for part in (self.path, name) if part)
        return APIConversionError(self.root, path, reason)


async def load_for_conversion(
    sources: list[object], plan: ConversionPlan, session: AsyncSession | None
) -> None:
    await _load([_Node(source, source) for source in sources], plan, session)


async def _load(
    nodes: list[_Node],
    plan: ConversionPlan,
    session: AsyncSession | None,
    incoming_keys: tuple[str, ...] = (),
) -> None:
    # 多个根对象共享的内嵌记录只需加载一次。
    unique: dict[int, _Node] = {}
    for node in nodes:
        unique.setdefault(id(node.value), node)
    nodes = list(unique.values())
    if not nodes:
        return
    for node in nodes:
        _validate_state(node, session)
    missing: dict[type, list[_Node]] = defaultdict(list)
    missing_fields: dict[type, set[str]] = defaultdict(set)
    for node in nodes:
        fields = tuple(
            name
            for name in fields_for_plan(node.value, plan, incoming_keys)
            if _unloaded(node, name)
        )
        if fields:
            model = type(node.value)
            missing[model].append(node)
            missing_fields[model].update(fields)
    for model, group in missing.items():
        # 合并缺失字段，避免针对每种部分加载状态分别查询。
        # 不启用 populate_existing，使 SQLAlchemy 保留已加载的值。
        await _fetch(group, tuple(sorted(missing_fields[model])), session)
    for relation in plan.relations:
        eligible = []
        for node in nodes:
            try:
                if relation_enabled(node.value, relation):
                    eligible.append(node)
            except APIConversionError as exc:
                raise node.error(exc.path, exc.reason) from exc
        await _load_relation(eligible, relation, session)
    # 分支条件可能依赖基础计划加载的关系。
    for branch in plan.branches:
        eligible = [node for node in nodes if branch.when(node.value)]
        await _load(eligible, branch.plan, session)


async def _load_relation(
    nodes: list[_Node], relation: Relation, session: AsyncSession | None
) -> None:
    groups: dict[type, list[_Node]] = defaultdict(list)
    for node in nodes:
        groups[type(node.value)].append(node)
    for source_type, group in groups.items():
        relationship = inspect(source_type).relationships[relation.name]
        plan = relation_plan(source_type, relation)
        missing = [node for node in group if _unloaded(node, relation.name)]
        if missing:
            for node in missing:
                state = inspect(node.value)
                for column in relationship.local_columns:
                    name = state.mapper.get_property_by_column(column).key
                    if state.attrs[name].history.has_changes():
                        raise node.error(
                            relation.name,
                            f'{name} 存在尚未写入数据库的修改；加载此关系前请先调用 flush',
                        )
            await _fetch(missing, (), session, relation.name, plan)
        children = []
        for node in group:
            value = inspect(node.value).attrs[relation.name].loaded_value
            if value is None:
                continue
            path = '.'.join(part for part in (node.path, relation.name) if part)
            if relationship.uselist:
                children.extend(
                    _Node(child, node.root, f'{path}[{index}]')
                    for index, child in enumerate(value)
                )
            else:
                children.append(_Node(value, node.root, path))
        keys = tuple(
            remote for _, remote in relationship_keys(source_type, relation.name).pairs
        )
        await _load(children, plan, session, keys)
        for node in group:
            try:
                validate_relation(node.value, relation)
            except APIConversionError as exc:
                raise node.error(exc.path, exc.reason) from exc


def _unloaded(node: _Node, name: str) -> bool:
    return inspect(node.value).attrs[name].loaded_value is NO_VALUE


def _validate_state(node: _Node, session: AsyncSession | None) -> None:
    state = inspect(node.value)
    if state.deleted or (
        state.session is not None and node.value in state.session.deleted
    ):
        raise node.error('', '无法转换已删除或待删除的对象')
    if (
        session is not None
        and state.session is not None
        and state.session is not session.sync_session
    ):
        raise node.error('', '对象属于另一个 Session')


async def _fetch(
    nodes: list[_Node],
    fields: tuple[str, ...],
    session: AsyncSession | None,
    relationship_name: str | None = None,
    child_plan: ConversionPlan | None = None,
) -> None:
    attribute = relationship_name or fields[0]
    for node in nodes:
        state = inspect(node.value)
        if session is None:
            raise node.error(attribute, '加载数据需要提供 AsyncSession')
        if not state.persistent or state.session is not session.sync_session:
            raise node.error(
                attribute, '补齐缺失数据要求对象已持久化且属于当前 Session'
            )
        for column in state.mapper.primary_key:
            name = state.mapper.get_property_by_column(column).key
            if state.attrs[name].history.has_changes():
                raise node.error(attribute, '主键存在尚未写入数据库的修改')
    assert session is not None
    model = type(nodes[0].value)
    mapper = inspect(model)
    primary_keys = tuple(
        mapper.get_property_by_column(column).key for column in mapper.primary_key
    )
    columns = [getattr(model, name) for name in dict.fromkeys((*primary_keys, *fields))]
    options = [raiseload('*'), load_only(*columns, raiseload=True)]
    if relationship_name is not None:
        assert child_plan is not None
        target = mapper.relationships[relationship_name].mapper
        child_fields = tuple(
            dict.fromkeys(
                (
                    *child_plan.fields,
                    *(
                        remote
                        for _, remote in relationship_keys(
                            model, relationship_name
                        ).pairs
                    ),
                    *(
                        target.get_property_by_column(column).key
                        for column in target.primary_key
                    ),
                )
            )
        )
        options.append(
            selectinload(getattr(model, relationship_name))
            .load_only(
                *(getattr(target.class_, name) for name in child_fields), raiseload=True
            )
            .raiseload('*')
        )
    for start in range(0, len(nodes), _BATCH_SIZE):
        batch = nodes[start : start + _BATCH_SIZE]
        identities = [inspect(node.value).identity for node in batch]
        # 使用 OR 连接多个 AND 条件，兼容不支持元组 IN 查询的数据库复合主键。
        predicate = or_(
            *(
                and_(
                    *(
                        column == value
                        for column, value in zip(mapper.primary_key, identity)
                    )
                )
                for identity in identities
            )
        )
        statement = select(model).where(predicate).options(*options)
        result = await session.scalars(statement)
        found = {inspect(value).identity for value in result.unique().all()}
        for node in batch:
            if inspect(node.value).identity not in found:
                raise node.error(attribute, '数据库记录已不存在')
            for name in (relationship_name,) if relationship_name else fields:
                if _unloaded(node, name):
                    raise node.error(name, '查询未能加载所需属性')
