"""加载与验证共用的转换契约。"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ConversionPlan:
    fields: tuple[str, ...] = ()
    relations: tuple['Relation', ...] = ()
    branches: tuple['Branch', ...] = ()


@dataclass(frozen=True)
class Relation:
    name: str
    # None 表示使用目标模型的默认转换计划。资源引用仅声明标识字段，
    # 避免反向引用递归展开。
    plan: ConversionPlan | None = None
    when: Callable[[Any], bool] | None = None
    # 反向关系的存在性无法由外键推导，条件分表在所属分支中声明必需。
    required: bool = False


@dataclass(frozen=True)
class Branch:
    when: Callable[[Any], bool]
    plan: ConversionPlan


REFERENCE = ConversionPlan(fields=('id',))
