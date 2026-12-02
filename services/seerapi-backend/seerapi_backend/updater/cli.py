"""快照更新器与离线发布 CLI 入口。"""

import argparse
import asyncio
import json
import os
from pathlib import Path
import sys

import uvicorn

from seerapi_models.core.hashing import DEFAULT_HASH_BATCH_SIZE

from ..snapshot import (
    DEFAULT_META_SCHEMA,
    DEFAULT_SNAPSHOT_SLOTS,
    create_database_engine,
)
from .publisher import (
    DEFAULT_INSERT_BATCH_SIZE,
    fetch_snapshot_status,
    rollback_snapshot,
    run_publish_cli,
    validate_slot_pair,
)


def build_updater_parser() -> argparse.ArgumentParser:
    """构造独立 Sidecar 自动更新器启动命令的参数解析器。"""
    parser = argparse.ArgumentParser(
        prog='seerapi-updater',
        description='启动 SeerAPI 独立 Sidecar 快照自动更新器',
    )
    parser.add_argument(
        '--host',
        default=os.environ.get('SEERAPI_UPDATER_HOST', '127.0.0.1'),
        help='监听地址（默认读取 SEERAPI_UPDATER_HOST，未设置时为 127.0.0.1）',
    )
    parser.add_argument(
        '--port',
        type=int,
        default=int(os.environ.get('SEERAPI_UPDATER_PORT', '8081')),
        help='监听端口（默认读取 SEERAPI_UPDATER_PORT，未设置时为 8081）',
    )
    parser.add_argument(
        '--snapshot-url',
        default=None,
        help='覆盖 SEERAPI_SNAPSHOT_URL（远程未压缩 SQLite 快照 URL）',
    )
    parser.add_argument(
        '--checksum-url',
        default=None,
        help='覆盖 SEERAPI_SNAPSHOT_CHECKSUM_URL（远程指纹 URL）',
    )
    parser.add_argument(
        '--pg-url',
        default=None,
        help='覆盖 SEERAPI_DATABASE_URL（PostgreSQL 异步连接串）',
    )
    parser.add_argument(
        '--poll-interval',
        type=float,
        default=None,
        help='覆盖 SEERAPI_UPDATE_INTERVAL（轮询秒数，<=0 禁用主动轮询）',
    )
    return parser


def run_updater_cli(argv: list[str] | None = None) -> None:
    """``seerapi-updater`` 控制台入口。"""
    args = build_updater_parser().parse_args(argv)
    if args.pg_url is not None:
        os.environ['SEERAPI_DATABASE_URL'] = args.pg_url
    if args.snapshot_url is not None:
        os.environ['SEERAPI_SNAPSHOT_URL'] = args.snapshot_url
    if args.checksum_url is not None:
        os.environ['SEERAPI_SNAPSHOT_CHECKSUM_URL'] = args.checksum_url
    if args.poll_interval is not None:
        os.environ['SEERAPI_UPDATE_INTERVAL'] = str(args.poll_interval)

    uvicorn.run(
        'seerapi_backend.updater.app:create_default_updater_app',
        factory=True,
        host=args.host,
        port=args.port,
    )


def _parse_slots(raw: str) -> tuple[str, str]:
    parts = [item.strip() for item in raw.split(',') if item.strip()]
    return validate_slot_pair(parts)


def _add_common_pg_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        '--pg-url',
        default=os.environ.get('SEERAPI_DATABASE_URL'),
        help='PostgreSQL 异步连接串（默认读取 SEERAPI_DATABASE_URL）',
    )
    parser.add_argument(
        '--meta-schema',
        default=os.environ.get('SEERAPI_META_SCHEMA', DEFAULT_META_SCHEMA),
        help=f'控制表所在 schema（默认 {DEFAULT_META_SCHEMA}）',
    )
    parser.add_argument(
        '--slots',
        default=os.environ.get(
            'SEERAPI_SNAPSHOT_SLOTS', ','.join(DEFAULT_SNAPSHOT_SLOTS)
        ),
        help=f'双槽位 schema 名称，逗号分隔（默认 {",".join(DEFAULT_SNAPSHOT_SLOTS)}）',
    )


def build_publish_parser() -> argparse.ArgumentParser:
    """构造离线快照发布与槽位管理命令的参数解析器。"""
    parser = argparse.ArgumentParser(
        prog='seerapi-publish-snapshot',
        description='SeerAPI PostgreSQL 双槽位快照发布与回滚工具',
    )
    subparsers = parser.add_subparsers(dest='command', required=True)

    publish_parser = subparsers.add_parser(
        'publish', help='将 SQLite 快照导入非活跃 PG 槽位、算哈希并切换'
    )
    _add_common_pg_args(publish_parser)
    publish_parser.add_argument(
        '--sqlite',
        type=Path,
        required=True,
        help='Solaris 生成的 SQLite 快照文件路径',
    )
    publish_parser.add_argument(
        '--insert-batch-size',
        type=int,
        default=DEFAULT_INSERT_BATCH_SIZE,
        help=f'每批写入 PG 的行数（默认 {DEFAULT_INSERT_BATCH_SIZE}）',
    )
    publish_parser.add_argument(
        '--hash-batch-size',
        type=int,
        default=DEFAULT_HASH_BATCH_SIZE,
        help=f'算端点哈希时每批加载的资源数（默认 {DEFAULT_HASH_BATCH_SIZE}）',
    )
    publish_parser.add_argument(
        '--skip-switch',
        action='store_true',
        help='仅导入非活跃槽位并算哈希，暂不切换线上指针',
    )

    rollback_parser = subparsers.add_parser(
        'rollback', help='将线上活跃指针原子切回另一热备槽位'
    )
    _add_common_pg_args(rollback_parser)

    status_parser = subparsers.add_parser(
        'status', help='查看当前 PG 活跃槽位与快照哈希'
    )
    _add_common_pg_args(status_parser)

    return parser


async def _run_publish_command(args: argparse.Namespace) -> None:
    if not args.pg_url:
        raise SystemExit(
            '请通过 --pg-url 或环境变量 SEERAPI_DATABASE_URL 指定 PG 连接串'
        )
    slots = _parse_slots(args.slots)

    if args.command == 'publish':
        result = await run_publish_cli(
            pg_url=args.pg_url,
            sqlite_path=args.sqlite,
            meta_schema=args.meta_schema,
            slots=slots,
            insert_batch_size=args.insert_batch_size,
            hash_batch_size=args.hash_batch_size,
            switch=not args.skip_switch,
        )
        summary = {
            'target_schema': result.target_schema,
            'previous_schema': result.previous_schema,
            'switched': result.switched,
            'snapshot_hash': result.hashes.snapshot_hash,
            'resource_count': len(result.hashes.resources),
            'total_imported_rows': sum(result.imported_rows.values()),
        }
        sys.stdout.write(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
        return

    engine = create_database_engine(args.pg_url)
    try:
        if args.command == 'rollback':
            info = await rollback_snapshot(
                engine,
                meta_schema=args.meta_schema,
                slots=slots,
            )
            sys.stdout.write(
                json.dumps(
                    {
                        'active_schema': info.active_schema,
                        'snapshot_hash': info.snapshot_hash,
                        'switched_at': (
                            info.switched_at.isoformat() if info.switched_at else None
                        ),
                    },
                    ensure_ascii=False,
                    indent=2,
                )
                + '\n'
            )
        elif args.command == 'status':
            info = await fetch_snapshot_status(engine, meta_schema=args.meta_schema)
            if info is None:
                sys.stdout.write(
                    json.dumps({'active_schema': None}, ensure_ascii=False, indent=2)
                    + '\n'
                )
            else:
                sys.stdout.write(
                    json.dumps(
                        {
                            'active_schema': info.active_schema,
                            'snapshot_hash': info.snapshot_hash,
                            'switched_at': (
                                info.switched_at.isoformat()
                                if info.switched_at
                                else None
                            ),
                        },
                        ensure_ascii=False,
                        indent=2,
                    )
                    + '\n'
                )
    finally:
        await engine.dispose()


def run_publish_entrypoint(argv: list[str] | None = None) -> None:
    """``seerapi-publish-snapshot`` 控制台入口。"""
    args = build_publish_parser().parse_args(argv)
    asyncio.run(_run_publish_command(args))


__all__ = [
    'build_publish_parser',
    'build_updater_parser',
    'run_publish_entrypoint',
    'run_updater_cli',
]
