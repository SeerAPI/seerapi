from collections.abc import MutableMapping
from typing import (
    Literal,
    TypeAlias,
    TypedDict,
    TypeVar,
)

from solaris.typing import JSON, ClientPlatform, JSONObject

DataSourceType: TypeAlias = Literal[ClientPlatform, 'patch']


class Patch(TypedDict):
    type: DataSourceType
    target: str
    mode: Literal['append', 'create']
    path: str
    content: JSON


_T = TypeVar('_T')
DataMap: TypeAlias = MutableMapping[str, _T]


class AnalyzeData(TypedDict, total=False):
    unity: DataMap[JSONObject]
    flash: DataMap[JSONObject]
    html5: DataMap[JSONObject]
    patch: DataMap[Patch]
