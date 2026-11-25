import pytest

from seerapi_backend import queries

BUILTIN_QUERIES = queries._queries.copy()


@pytest.fixture(autouse=True)
def isolate_query_registry(monkeypatch):
    monkeypatch.setattr(queries, '_queries', {})


@pytest.fixture
def builtin_queries(monkeypatch):
    """恢复实际应用导入时注册的筛选，避免用测试注册代替默认加载。"""
    monkeypatch.setattr(queries, '_queries', BUILTIN_QUERIES.copy())
