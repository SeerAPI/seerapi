from enum import IntEnum
from typing import TypeVar

from sqlalchemy import Integer
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator

_Enum = TypeVar('_Enum', bound=IntEnum)


class IntEnumType(TypeDecorator[_Enum]):
    """以整数存储枚举，查询时恢复为对应的枚举成员。"""

    impl = Integer
    cache_ok = True

    def __init__(self, enum_class: type[_Enum]) -> None:
        super().__init__()
        self.enum_class = enum_class

    @property
    def python_type(self) -> type[_Enum]:
        return self.enum_class

    def process_bind_param(
        self, value: _Enum | int | None, dialect: Dialect
    ) -> int | None:
        if value is None:
            return None
        return int(self.enum_class(value))

    def process_result_value(self, value: int | None, dialect: Dialect) -> _Enum | None:
        if value is None:
            return None
        return self.enum_class(value)
