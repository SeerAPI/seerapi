"""验证通用分页模型 Page[T] 的序列化、校验与辅助属性。"""

from pydantic import TypeAdapter, ValidationError
import pytest

from seerapi_models import ErrorCode, Page


def test_page_serialization_excludes_helper_properties():
    item = ErrorCode(id=1, name='E1', message='说明')
    page = Page[ErrorCode](total=25, offset=0, limit=20, items=[item])

    assert page.has_next is True
    assert page.has_prev is False

    dumped = page.model_dump()
    assert dumped == {
        'total': 25,
        'offset': 0,
        'limit': 20,
        'items': [{'id': 1, 'name': 'E1', 'message': '说明'}],
    }
    assert 'has_next' not in dumped
    assert 'has_prev' not in dumped

    schema = Page[ErrorCode].model_json_schema()
    assert set(schema['properties']) == {'total', 'offset', 'limit', 'items'}
    assert set(schema['required']) == {'total', 'offset', 'limit', 'items'}
    assert Page.schema_path() == 'common/page/'


@pytest.mark.parametrize(
    ('total', 'offset', 'limit', 'expected_next', 'expected_prev'),
    [
        (0, 0, 20, False, False),
        (0, 20, 20, False, False),
        (10, 0, 20, False, False),
        (20, 0, 20, False, False),
        (21, 0, 20, True, False),
        (55, 20, 20, True, True),
        (55, 40, 20, False, True),
        (55, 100, 20, False, True),
        (15, 5, 20, False, True),
    ],
)
def test_page_has_next_and_has_prev_boundaries(
    total: int,
    offset: int,
    limit: int,
    expected_next: bool,
    expected_prev: bool,
):
    page = Page[ErrorCode](total=total, offset=offset, limit=limit, items=[])
    assert page.has_next is expected_next
    assert page.has_prev is expected_prev


def test_page_roundtrip_and_validation():
    raw = (
        b'{"total": 2, "offset": 1, "limit": 1, '
        b'"items": [{"id": 2, "name": "E2", "message": "M2"}]}'
    )
    parsed = TypeAdapter(Page[ErrorCode]).validate_json(raw)
    assert isinstance(parsed, Page)
    assert parsed.total == 2
    assert parsed.offset == 1
    assert parsed.limit == 1
    assert parsed.has_prev is True
    assert parsed.has_next is False
    assert parsed.items == [ErrorCode(id=2, name='E2', message='M2')]

    with pytest.raises(ValidationError):
        Page[ErrorCode](total=-1, offset=0, limit=20, items=[])
    with pytest.raises(ValidationError):
        Page[ErrorCode](total=0, offset=-1, limit=20, items=[])
    with pytest.raises(ValidationError):
        Page[ErrorCode](total=0, offset=0, limit=0, items=[])
