from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from sqlalchemy.orm import declared_attr
from sqlmodel import Field, SQLModel

_TModel = TypeVar('_TModel', bound=SQLModel)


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


class ConvertToORM(ABC, Generic[_TModel]):
    @classmethod
    @abstractmethod
    def get_orm_model(cls) -> type[_TModel]:
        """获取SQLModel ORM模型类型"""
        pass

    @abstractmethod
    def to_orm(self) -> _TModel:
        """将Pydantic模型转为SQLModel ORM模型"""
        pass


class BaseGeneralModel(SQLModel, ABC):
    @classmethod
    @abstractmethod
    def schema_path(cls) -> str:
        pass


__all__ = [
    'BaseGeneralModel',
    'BaseResModel',
    'ConvertToORM',
]
