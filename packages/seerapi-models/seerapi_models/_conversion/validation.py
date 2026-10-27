"""依据转换契约和 ORM 关系定义验证对象图，不触发属性加载。"""

from dataclasses import dataclass
from functools import cache
from typing import Any

from sqlalchemy import inspect
from sqlalchemy.orm import MANYTOONE
from sqlalchemy.orm.base import NO_VALUE

from .plans import ConversionPlan, Relation
from .state import APIConversionError, _state, require_loaded


@dataclass(frozen=True)
class RelationshipKeys:
    pairs: tuple[tuple[str, str], ...]
    forward: bool
    nullable_fields: frozenset[str]


@cache
def relationship_keys(model: type, name: str) -> RelationshipKeys:
    """从连接条件取得字段对应关系；多对多关系由中间表维护。"""
    mapper = inspect(model)
    relationship = mapper.relationships[name]
    pairs = (
        ()
        if relationship.secondary is not None
        else tuple(
            (
                mapper.get_property_by_column(local).key,
                relationship.mapper.get_property_by_column(remote).key,
            )
            for local, remote in relationship.local_remote_pairs
        )
    )
    return RelationshipKeys(
        pairs,
        relationship.direction is MANYTOONE,
        frozenset(
            mapper.get_property_by_column(column).key
            for column in relationship.local_columns
            if column.nullable
        ),
    )


def relation_plan(model: type, relation: Relation) -> ConversionPlan:
    if relation.plan is not None:
        return relation.plan
    from .registry import get_conversion

    target = inspect(model).relationships[relation.name].mapper.class_
    return get_conversion(target).plan


def fields_for_plan(
    source: object, plan: ConversionPlan, incoming_keys: tuple[str, ...] = ()
) -> tuple[str, ...]:
    """持久化对象还需读取连接字段，以验证未加载或过期的关联键。"""
    state = _state(source)
    keys = list(incoming_keys) if state.identity is not None else []
    for relation in plan.relations:
        binding = relationship_keys(type(source), relation.name)
        if binding.forward or state.identity is not None:
            keys.extend(local for local, _ in binding.pairs)
    return tuple(dict.fromkeys((*plan.fields, *keys)))


def relation_enabled(source: object, relation: Relation) -> bool:
    if relation.when is not None and not relation.when(source):
        return False
    binding = relationship_keys(type(source), relation.name)
    if binding.forward:
        state = _state(source)
        missing = [
            local
            for local, _ in binding.pairs
            if state.attrs[local].loaded_value is None
        ]
        if missing:
            invalid = [name for name in missing if name not in binding.nullable_fields]
            if invalid or relation.required:
                field = invalid[0] if invalid else missing[0]
                raise APIConversionError(source, field, '缺少必需外键')
            return False
    return True


def validate_relation(source: object, relation: Relation) -> None:
    """验证关联存在性和连接键，保留临时对象尚未同步的空反向外键。"""
    require_loaded(source, relation.name)
    state = _state(source)
    value = state.attrs[relation.name].loaded_value
    binding = relationship_keys(type(source), relation.name)
    if value is None:
        if binding.forward:
            raise APIConversionError(source, relation.name, '外键没有对应的关联记录')
        if relation.required:
            raise APIConversionError(source, relation.name, '缺少必需数据')
        return
    relationship = state.mapper.relationships[relation.name]
    children = value if relationship.uselist else (value,)
    for index, child in enumerate(children):
        path = f'{relation.name}[{index}]' if relationship.uselist else relation.name
        child_state = inspect(child)
        for local, remote in binding.pairs:
            left = state.attrs[local].loaded_value
            right = child_state.attrs[remote].loaded_value
            # 临时对象的反向键可能要等 flush 才同步，已有非空值仍必须匹配。
            if not binding.forward and not relation.required:
                if state.identity is None and (left is None or left is NO_VALUE):
                    continue
                if child_state.identity is None and (
                    right is None or right is NO_VALUE
                ):
                    continue
            require_loaded(source, local)
            require_loaded(child, remote, parent=source, path=path)
            if left != right or left is None:
                raise APIConversionError(
                    source, path, f'关联字段 {remote} 与 {local} 不一致'
                )


def validate_plan(
    source: Any, plan: ConversionPlan, incoming_keys: tuple[str, ...] = ()
) -> None:
    require_loaded(source, *fields_for_plan(source, plan, incoming_keys))
    for relation in plan.relations:
        if not relation_enabled(source, relation):
            continue
        require_loaded(source, relation.name)
        relationship = inspect(type(source)).relationships[relation.name]
        value = inspect(source).attrs[relation.name].loaded_value
        children = (
            value if relationship.uselist else (() if value is None else (value,))
        )
        child_plan = relation_plan(type(source), relation)
        keys = tuple(
            remote for _, remote in relationship_keys(type(source), relation.name).pairs
        )
        for index, child in enumerate(children):
            path = (
                f'{relation.name}[{index}]' if relationship.uselist else relation.name
            )
            try:
                validate_plan(child, child_plan, keys)
            except APIConversionError as exc:
                raise APIConversionError(
                    source, f'{path}.{exc.path}', exc.reason
                ) from exc
        validate_relation(source, relation)
    for branch in plan.branches:
        if branch.when(source):
            validate_plan(source, branch.plan)
