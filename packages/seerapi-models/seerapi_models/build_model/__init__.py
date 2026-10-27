from abc import ABC, abstractmethod

from sqlalchemy.orm import declared_attr
from sqlmodel import Field, SQLModel


class BaseResModel(SQLModel, ABC):
    """资源模型抽象基类"""

    id: int = Field(description='资源ID', primary_key=True)

    @classmethod
    def named_fields(cls) -> frozenset[str]:
        return frozenset()

    @classmethod
    @abstractmethod
    def resource_name(cls) -> str:
        pass

    @declared_attr.directive
    def __tablename__(cls) -> str:  # type: ignore
        return cls.resource_name()


class BaseGeneralModel(SQLModel, ABC):
    @classmethod
    @abstractmethod
    def schema_path(cls) -> str:
        pass


__all__ = [
    'BaseGeneralModel',
    'BaseResModel',
]
