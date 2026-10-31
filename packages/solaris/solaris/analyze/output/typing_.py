"""旧文件输出实现使用的类型，留待后续输出模块重构。"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import (
    Generic,
    Literal,
    TypeAlias,
    TypeVar,
)

from seerapi_models.build_model import BaseResModel, InnerModel

ResModel: TypeAlias = 'BaseResModel | InnerModel'


TResModelRequiredId = TypeVar('TResModelRequiredId', bound=BaseResModel)
TResModelWithOptionalId = TypeVar('TResModelWithOptionalId', bound=InnerModel)

TResModel = TypeVar('TResModel', bound=ResModel)

NameGenerator: TypeAlias = Callable[[TResModelRequiredId], str | None]

JsonFormat: TypeAlias = Literal['split', 'merged', 'sharded']


@dataclass(frozen=True, slots=True)
class AnalyzeResult(Generic[TResModelRequiredId]):
    """分析结果数据结构

    Args:
            model: 资源模型类型
            data: 资源数据字典，键为ID，值为模型实例
            output_mode: 输出模式，控制数据的输出方式
    """

    model: type[TResModelRequiredId]
    data: Mapping[int, TResModelRequiredId]
    output_mode: Literal['all', 'not_output', 'db', 'json'] = 'all'
