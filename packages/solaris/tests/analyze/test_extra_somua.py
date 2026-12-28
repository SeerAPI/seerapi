from unittest.mock import Mock

import pytest
from sqlmodel import Session

from seerapi_models.somua import RESOURCES
from solaris.extra_somua.analyzer import SomuaAnalyzer


def test_optional_tables():
    assert len(RESOURCES) == 15
    assert len({m.resource_name() for m in RESOURCES.values()}) == len(RESOURCES)
    assert set(SomuaAnalyzer.get_data_import_config().unity_paths) == set(RESOURCES)


@pytest.mark.parametrize('payload', [{}, {'data': [{'id': 1}]}])
def test_invalid_payload(payload):
    store = Mock()
    store.get.return_value = payload
    with pytest.raises(ValueError, match=r'Invalid data|Field drift'):
        SomuaAnalyzer(store).analyze(Mock(spec=Session))


def test_import_and_duplicates():
    row = {'id': 1, 'condition': 1, 'desc': '', 'icon': 1, 'name': 'test', 'type': 0}
    payload = [row]
    store = Mock()
    store.get.side_effect = lambda _, key: {
        'data': payload if key == 'SomuaAchievementConfig.json' else []
    }
    session = Mock(spec=Session)
    analyzer = SomuaAnalyzer(store)
    analyzer.analyze(session)
    session.add.assert_called_once()
    assert session.add.call_args.args[0].model_dump() == row
    payload.append(row)
    with pytest.raises(ValueError, match='Duplicate ID'):
        analyzer.analyze(session)
