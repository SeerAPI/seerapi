from pathlib import Path

import pytest

from seer_config_parser import import_parser_classes
from seer_config_parser.base import BaseParser, parsed_config_filename


def test_output_filename_keeps_source_stem():
    parsers = import_parser_classes()

    assert parsers
    for parser in parsers:
        source = parser.source_config_filename()
        assert parsed_config_filename(source) == source.rsplit('.', 1)[0] + '.json'


def test_parsers_do_not_define_output_filename():
    for parser in import_parser_classes():
        assert 'parsed_config_filename' not in parser.__dict__


def test_save_parsed_config_uses_source_stem(tmp_path: Path, monkeypatch):
    class _DemoParser(BaseParser[dict]):
        @classmethod
        def source_config_filename(cls) -> str:
            return 'Activity_TimeUpdateConfig.bytes'

        def parse(self, data: bytes) -> dict:
            return {}

    monkeypatch.chdir(tmp_path)
    _DemoParser().save_parsed_config({'root': {}})

    assert (tmp_path / 'Activity_TimeUpdateConfig.json').exists()
