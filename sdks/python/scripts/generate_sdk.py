#!/usr/bin/env python3
"""从 OpenAPI 3.1 契约自动生成 SeerAPI Python SDK 代码。"""

import argparse
from pathlib import Path
import shutil
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
PACKAGE_ROOT = SCRIPT_DIR.parent
OUTPUT_DIR = PACKAGE_ROOT / 'seerapi2' / '_generated'

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from codegen.ir import build_spec_ir
from codegen.loader import load_openapi
from codegen.renderer import render_all, write_or_check


def _find_ruff() -> str | None:
    venv_ruff = Path(sys.executable).resolve().parent / 'ruff'
    if venv_ruff.is_file():
        return str(venv_ruff)
    repo_venv_ruff = PACKAGE_ROOT.parents[1] / '.venv' / 'bin' / 'ruff'
    if repo_venv_ruff.is_file():
        return str(repo_venv_ruff)
    return shutil.which('ruff')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--input',
        default=None,
        help='OpenAPI JSON 本地文件路径或 HTTP(S) URL；省略时直接从 seerapi-backend 内存导出',
    )
    parser.add_argument(
        '--check',
        action='store_true',
        help='仅检查生成物是否已是最新，不修改任何文件',
    )
    args = parser.parse_args(argv)

    openapi = load_openapi(args.input)
    spec = build_spec_ir(openapi)
    outputs = render_all(spec, package_root=PACKAGE_ROOT, ruff_bin=_find_ruff())
    changed = write_or_check(outputs, OUTPUT_DIR, check=args.check)
    for path in changed:
        status = 'Out of date' if args.check else 'Updated'
        print(f'{status}: {path}')  # noqa: T201
    return int(args.check and bool(changed))


if __name__ == '__main__':
    raise SystemExit(main())
