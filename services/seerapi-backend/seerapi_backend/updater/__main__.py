"""支持通过 ``python -m seerapi_backend.updater`` 启动快照自动更新器。"""

from .cli import run_updater_cli

if __name__ == '__main__':
    run_updater_cli()
