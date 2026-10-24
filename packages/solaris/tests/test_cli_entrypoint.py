import subprocess
import sys

from click.testing import CliRunner
import pytest

from solaris.cli import cli_main


@pytest.mark.parametrize('args', [[], ['--help'], ['-h']])
def test_root_lists_direct_commands(args):
    result = CliRunner().invoke(cli_main, args, catch_exceptions=False)

    assert result.exit_code == 0
    commands = result.output.split('Commands:')[1]
    assert all(name in commands for name in ('data', 'schemas', 'openapi'))
    assert 'analyze' not in commands
    assert 'parse' not in commands


@pytest.mark.parametrize('command', ['data', 'schemas', 'openapi'])
def test_direct_command_help(command):
    result = CliRunner().invoke(cli_main, [command, '--help'], catch_exceptions=False)
    assert result.exit_code == 0
    assert '--api-version' in result.output


def test_analyzers_load_without_parser_at_runtime():
    result = subprocess.run(
        [
            sys.executable,
            '-c',
            """
import sys
from importlib.abc import MetaPathFinder

class BlockParser(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == 'seer_config_parser' or fullname.startswith('seer_config_parser.'):
            raise AssertionError(f'Unexpected runtime dependency: {fullname}')

sys.meta_path.insert(0, BlockParser())
from click.testing import CliRunner
from solaris.cli import cli_main
result = CliRunner().invoke(cli_main, ['--list-analyzers'], catch_exceptions=False)
assert result.exit_code == 0, result.output
for name in ('PeakSeasonAnalyzer', 'SoulmarkAnalyzer', 'SkillAnalyzer'):
    assert name in result.output, name
""",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
