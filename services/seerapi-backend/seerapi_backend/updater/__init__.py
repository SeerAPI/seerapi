"""独立 Sidecar 快照发布与自动更新子包。

离线发布相关接口位于 ``publisher`` 子模块，仅依赖数据库驱动；
自动拉取与 Sidecar HTTP 服务位于 ``core`` 与 ``app``，需安装可选依赖
``seerapi-backend[updater]``（``httpx2``）。
"""

from importlib import import_module
from typing import TYPE_CHECKING, Any

from .publisher import (
    DEFAULT_INSERT_BATCH_SIZE,
    ActiveSnapshotInfo,
    PublishResult,
    fetch_snapshot_status,
    publish_sqlite_snapshot,
    rollback_snapshot,
    run_publish_cli,
    validate_slot_pair,
)

if TYPE_CHECKING:
    from .app import (
        create_default_updater_app,
        create_updater_app,
        verify_bearer_token,
        verify_github_signature,
    )
    from .core import (
        DEFAULT_MAX_DOWNLOAD_BYTES,
        DEFAULT_POLL_INTERVAL,
        DEFAULT_REQUEST_TIMEOUT,
        ChecksumMismatchError,
        DownloadTooLargeError,
        InvalidSnapshotError,
        PgUpdaterStateStore,
        SnapshotUpdateError,
        SnapshotUpdater,
        UpdaterConfig,
        UpdaterStateRecord,
        UpdateRunResult,
        parse_remote_checksum,
        validate_sqlite_file,
    )

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    'DEFAULT_MAX_DOWNLOAD_BYTES': ('.core', 'DEFAULT_MAX_DOWNLOAD_BYTES'),
    'DEFAULT_POLL_INTERVAL': ('.core', 'DEFAULT_POLL_INTERVAL'),
    'DEFAULT_REQUEST_TIMEOUT': ('.core', 'DEFAULT_REQUEST_TIMEOUT'),
    'ChecksumMismatchError': ('.core', 'ChecksumMismatchError'),
    'DownloadTooLargeError': ('.core', 'DownloadTooLargeError'),
    'InvalidSnapshotError': ('.core', 'InvalidSnapshotError'),
    'PgUpdaterStateStore': ('.core', 'PgUpdaterStateStore'),
    'SnapshotUpdateError': ('.core', 'SnapshotUpdateError'),
    'SnapshotUpdater': ('.core', 'SnapshotUpdater'),
    'UpdateRunResult': ('.core', 'UpdateRunResult'),
    'UpdaterConfig': ('.core', 'UpdaterConfig'),
    'UpdaterStateRecord': ('.core', 'UpdaterStateRecord'),
    'parse_remote_checksum': ('.core', 'parse_remote_checksum'),
    'validate_sqlite_file': ('.core', 'validate_sqlite_file'),
    'create_default_updater_app': ('.app', 'create_default_updater_app'),
    'create_updater_app': ('.app', 'create_updater_app'),
    'verify_bearer_token': ('.app', 'verify_bearer_token'),
    'verify_github_signature': ('.app', 'verify_github_signature'),
}


def __getattr__(name: str) -> Any:
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
    module_name, attr_name = target
    module = import_module(module_name, __name__)
    value = getattr(module, attr_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted([*globals(), *_LAZY_EXPORTS])


__all__ = [
    'DEFAULT_INSERT_BATCH_SIZE',
    'DEFAULT_MAX_DOWNLOAD_BYTES',
    'DEFAULT_POLL_INTERVAL',
    'DEFAULT_REQUEST_TIMEOUT',
    'ActiveSnapshotInfo',
    'ChecksumMismatchError',
    'DownloadTooLargeError',
    'InvalidSnapshotError',
    'PgUpdaterStateStore',
    'PublishResult',
    'SnapshotUpdateError',
    'SnapshotUpdater',
    'UpdateRunResult',
    'UpdaterConfig',
    'UpdaterStateRecord',
    'create_default_updater_app',
    'create_updater_app',
    'fetch_snapshot_status',
    'parse_remote_checksum',
    'publish_sqlite_snapshot',
    'rollback_snapshot',
    'run_publish_cli',
    'validate_slot_pair',
    'validate_sqlite_file',
    'verify_bearer_token',
    'verify_github_signature',
]
