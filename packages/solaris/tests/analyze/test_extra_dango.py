from unittest.mock import Mock

import pytest
from sqlmodel import Session

from seerapi_models.dango import RESOURCES
from solaris.extra_dango.analyzer import DangoAnalyzer


def test_optional_tables():
    assert len(RESOURCES) == 13
    assert len({m.resource_name() for m in RESOURCES.values()}) == len(RESOURCES)
    assert set(DangoAnalyzer.get_data_import_config().unity_paths) == set(RESOURCES)


@pytest.mark.parametrize('payload', [{}, {'data': [{'id': 1}]}])
def test_invalid_payload(payload):
    store = Mock()
    store.get.return_value = payload
    with pytest.raises(ValueError, match=r'Invalid data|Field drift'):
        DangoAnalyzer(store).analyze(Mock(spec=Session))


def test_import_and_duplicates():
    row = {
        'id': 1,
        'describe': '',
        'gene': '',
        'grade': 0,
        'name': 'test',
        'pet_id': 1,
        'skin': '',
        'value': 0,
    }
    payload = [row]
    store = Mock()
    store.get.side_effect = lambda _, key: {
        'data': payload if key == 'dango.json' else []
    }
    session = Mock(spec=Session)
    analyzer = DangoAnalyzer(store)
    analyzer.analyze(session)
    session.add.assert_called_once()
    assert session.add.call_args.args[0].model_dump() == row
    payload.append(row)
    with pytest.raises(ValueError, match='Duplicate ID'):
        analyzer.analyze(session)
