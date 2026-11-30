"""从 seerapi-backend 在内存中导出 V2 OpenAPI 3.1 契约文档

用于本地 TypeScript SDK 生成及 CI/CD 流水线，无需连接数据库或运行 Solaris。
"""

import argparse
import json
from pathlib import Path

from seerapi_backend.app import create_app


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        'output',
        nargs='?',
        default='output/v2/openapi.json',
        help='输出文件路径（默认 output/v2/openapi.json）',
    )
    parser.add_argument(
        '--api-url',
        default='https://api.seerapi.com',
        help='写入 OpenAPI servers 的基础 URL（传入空字符串时不写入）',
    )
    args = parser.parse_args(argv)

    app = create_app(lambda: None)  # type: ignore[arg-type]
    schema = app.openapi()
    if args.api_url:
        schema['servers'] = [{'url': args.api_url.rstrip('/')}]

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(schema, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8',
    )
    print(f'已导出 OpenAPI 契约: {output_path}')


if __name__ == '__main__':
    main()
