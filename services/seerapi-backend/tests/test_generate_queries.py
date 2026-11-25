import importlib.util
from pathlib import Path

import pytest
from sqlmodel import select

from seerapi_backend import queries
from seerapi_backend.resources import resolve_resources
from seerapi_models import ErrorCode, Title, TitlePartORM
from seerapi_models.core.api import ResourceSpec, get_api_resources

SCRIPT = Path(__file__).parents[1] / 'scripts' / 'generate_queries.py'
spec = importlib.util.spec_from_file_location('generate_queries', SCRIPT)
assert spec is not None
assert spec.loader is not None
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


def test_generated_queries_cover_all_published_resources():
    bindings = resolve_resources()
    content = generator.render_queries(bindings)
    assert content == generator.render_queries(reversed(bindings))
    namespace = {}
    exec(compile(content, str(SCRIPT), 'exec'), namespace)

    published = {resource.model for resource in get_api_resources()}
    assert set(queries._queries) == published
    for binding in resolve_resources():
        assert binding.query is not None
        query = binding.query.params_model(ids=[0, 1])
        assert query.offset == 0
        assert query.limit == 20
        statement = select(binding.conversion.source_type)
        filtered = binding.query.apply(statement, query)
        assert (
            filtered.column_descriptions[0]['entity'] is binding.conversion.source_type
        )
        assert filtered is statement
        assert 'ids' not in binding.query.params_model.__annotations__


def test_generated_filter_uses_registered_orm_source():
    bindings = resolve_resources([ResourceSpec(ErrorCode), ResourceSpec(Title)])
    namespace = {}
    exec(generator.render_queries(bindings), namespace)
    assert namespace['TitlePartORM'] is TitlePartORM
    assert namespace['filter_title'].__annotations__['query'] is namespace['TitleQuery']


def test_cli_output_and_overwrite_protection(tmp_path, capsys):
    assert generator.main([]) == 0
    expected = capsys.readouterr().out
    output = tmp_path / 'queries.py'
    assert generator.main(['--output', str(output)]) == 0
    assert output.read_text(encoding='utf-8') == expected

    output.write_text('# 手写查询\n', encoding='utf-8')
    with pytest.raises(SystemExit) as error:
        generator.main(['--output', str(output)])
    assert error.value.code == 1
    assert output.read_text(encoding='utf-8') == '# 手写查询\n'
    assert generator.main(['--output', str(output), '--force']) == 0
    assert output.read_text(encoding='utf-8') == expected


def test_invalid_binding_does_not_truncate_output(tmp_path, monkeypatch):
    output = tmp_path / 'queries.py'
    output.write_text('# 保留\n', encoding='utf-8')

    def invalid_bindings():
        raise ValueError('缺失转换')

    monkeypatch.setattr(generator, 'load_bindings', invalid_bindings)
    with pytest.raises(SystemExit) as error:
        generator.main(['--output', str(output), '--force'])
    assert error.value.code == 1
    assert output.read_text(encoding='utf-8') == '# 保留\n'
