"""兼容入口：转发到 ``seerapi_backend.updater.cli.run_updater_cli``。

推荐直接使用已安装的控制台命令 ``seerapi-updater`` 或 ``python -m seerapi_backend.updater``。
"""

from seerapi_backend.updater.cli import run_updater_cli

if __name__ == '__main__':
    run_updater_cli()
