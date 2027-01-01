"""V2 CLI 命令测试。"""

import json
from pathlib import Path
from typing import Any

from click.testing import CliRunner
import httpx2

from seerapi2.cli import cli_main
from seerapi2.cli.context import CliContext


def _pet_payload(pet_id: int, name: str = '布布种子') -> dict[str, Any]:
    return {
        'id': pet_id,
        'name': name,
        'head_path': f'pet/{pet_id}/head.png',
        'body_path': f'pet/{pet_id}/body.png',
        'swf_head_path': f'resource/pet/head/{pet_id}.swf',
        'swf_body_path': None,
        'swf_follow_path': None,
        'yielding_exp': 60,
        'catch_rate': 45,
        'evolving_lv': 16,
        'evolution_chain_index': 0,
        'releaseable': True,
        'fusion_master': False,
        'fusion_sub': False,
        'has_resistance': True,
        'resource_id': pet_id,
        'enemy_resource_id': None,
        'type': {
            'id': 1,
            'url': 'https://api.example.com/v2/element_type_combination/1',
        },
        'gender': {
            'id': 1,
            'name': '雄性',
            'description': '雄性',
            'icon_path': 'pet/gender/1.png',
        },
        'base_stats': {
            'atk': 50,
            'def': 50,
            'sp_atk': 50,
            'sp_def': 50,
            'spd': 50,
            'hp': 50,
            'percent': False,
        },
        'pet_class': None,
        'evolution_chain': [],
        'yielding_ev': {
            'atk': 0,
            'def': 0,
            'sp_atk': 1,
            'sp_def': 0,
            'spd': 0,
            'hp': 0,
            'percent': False,
        },
        'vipbuff': None,
        'mount_type': None,
        'diy_stats': None,
        'skills': [],
        'soulmarks': [],
        'encyclopedia_entry': None,
        'pet_advance': None,
        'factors': [],
        'skins': [],
        'main_form': None,
        'forms': [],
    }


def test_cli_offline_resources_describe_and_asset_url():
    runner = CliRunner()
    ctx = CliContext(asset_base_urls={'unity': 'https://unity.test'})

    res = runner.invoke(cli_main, ['resources'], obj=ctx)
    assert res.exit_code == 0, res.output
    items = json.loads(res.stdout)
    by_name = {item['name']: item for item in items}
    assert 'pet' in by_name
    assert 'metadata' in by_name
    assert by_name['pet']['group'] == '精灵'
    assert by_name['pet']['description']
    assert by_name['metadata']['group'] == '系统与元数据'
    assert by_name['metadata']['description']
    assert 'name' in by_name['pet']['filters']
    assert 'order' not in by_name['pet']['filters']
    assert 'head' in by_name['pet']['assets']

    desc = runner.invoke(cli_main, ['describe', 'pet', '--fields', 'id,name'], obj=ctx)
    assert desc.exit_code == 0, desc.output
    desc_payload = json.loads(desc.stdout)
    assert desc_payload['resource'] == 'pet'
    assert desc_payload['group'] == '精灵'
    assert desc_payload['description'] == by_name['pet']['description']
    assert set(desc_payload['schema']['properties']) == {'id', 'name'}
    assert any(f['name'] == 'type_id' for f in desc_payload['filters'])
    assert any(
        f['name'] == 'order' and f['enum'] == ['asc', 'desc']
        for f in desc_payload['filters']
    )
    assert any(
        a['name'] == 'head' and a['platform'] == 'unity' for a in desc_payload['assets']
    )

    typo = runner.invoke(cli_main, ['describe', 'pets'], obj=ctx)
    assert typo.exit_code == 2
    err = json.loads(typo.stderr)
    assert err['error'] == 'unknown resource'
    assert 'pet' in err['did_you_mean']

    asset_url = runner.invoke(cli_main, ['asset', 'url', 'pet/1/head.png'], obj=ctx)
    assert asset_url.exit_code == 0, asset_url.output
    assert json.loads(asset_url.stdout) == {
        'path': 'pet/1/head.png',
        'platform': 'unity',
        'url': 'https://unity.test/pet/1/head.png',
    }


def test_cli_online_commands_and_filter_validation(tmp_path: Path):
    recorded: list[str] = []

    def api_handler(request: httpx2.Request) -> httpx2.Response:
        recorded.append(str(request.url))
        if request.url.path == '/v2/metadata':
            return httpx2.Response(
                200,
                json={
                    'api_url': 'https://api.example.com/v2',
                    'api_version': '2',
                    'generator_name': 'solaris',
                    'generator_version': '2.0.0',
                    'generate_time': '2026-10-30T00:00:00Z',
                    'resources': {},
                },
            )
        if request.url.path == '/v2/pet/1':
            return httpx2.Response(200, json=_pet_payload(1))
        if request.url.path == '/v2/pet':
            order = request.url.params.get('order', 'asc')
            offset = int(request.url.params.get('offset', '0'))
            limit = int(request.url.params.get('limit', '20'))
            ids_seq = (3, 2, 1) if order == 'desc' else (1, 2, 3)
            all_items = [_pet_payload(i, f'精灵{i}') for i in ids_seq]
            return httpx2.Response(
                200,
                json={
                    'total': len(all_items),
                    'offset': offset,
                    'limit': limit,
                    'items': all_items[offset : offset + limit],
                },
            )
        if request.url.path == '/v2/skill':
            offset = int(request.url.params.get('offset', '0'))
            limit = int(request.url.params.get('limit', '20'))
            return httpx2.Response(
                200,
                json={'total': 0, 'offset': offset, 'limit': limit, 'items': []},
            )
        return httpx2.Response(404, json={'detail': '资源不存在'})

    def asset_handler(request: httpx2.Request) -> httpx2.Response:
        if str(request.url) == 'https://unity.test/pet/1/head.png':
            return httpx2.Response(
                200, content=b'PNG-DATA', headers={'content-type': 'image/png'}
            )
        return httpx2.Response(404)

    ctx = CliContext(
        base_url='https://api.example.com/v2',
        asset_base_urls={'unity': 'https://unity.test', 'flash': 'https://flash.test'},
        cache=False,
        transport=httpx2.MockTransport(api_handler),
        asset_transport=httpx2.MockTransport(asset_handler),
    )
    runner = CliRunner()

    # metadata
    meta_res = runner.invoke(cli_main, ['metadata', '--fields', 'api_version'], obj=ctx)
    assert meta_res.exit_code == 0, meta_res.output
    assert json.loads(meta_res.stdout) == {'api_version': '2'}

    # get + --with-asset-urls
    get_res = runner.invoke(
        cli_main,
        ['get', 'pet', '1', '--fields', 'id,name', '--with-asset-urls'],
        obj=ctx,
    )
    assert get_res.exit_code == 0, get_res.output
    get_data = json.loads(get_res.stdout)
    assert get_data['id'] == 1
    assert get_data['_asset_urls']['head'] == 'https://unity.test/pet/1/head.png'
    assert (
        get_data['_asset_urls']['swf_head']
        == 'https://flash.test/resource/pet/head/1.swf'
    )

    # list with V2 business filters
    list_res = runner.invoke(
        cli_main,
        [
            'list',
            'skill',
            '--ids',
            '10,20',
            '-f',
            'type_id=0',
            '-f',
            'must_hit=false',
            '-f',
            'min_power=0',
            '--limit',
            '10',
        ],
        obj=ctx,
    )
    assert list_res.exit_code == 0, list_res.output
    assert json.loads(list_res.stdout) == {
        'total': 0,
        'offset': 0,
        'limit': 10,
        'items': [],
    }
    assert 'ids=10&ids=20' in recorded[-1]
    assert 'type_id=0' in recorded[-1]
    assert 'must_hit=false' in recorded[-1]
    assert 'min_power=0' in recorded[-1]

    # list with unknown filter → exit 2 with available_filters
    bad_filter = runner.invoke(
        cli_main, ['list', 'skill', '-f', 'nonexistent=1'], obj=ctx
    )
    assert bad_filter.exit_code == 2
    err = json.loads(bad_filter.stderr)
    assert err['error'] == 'unknown filter'
    assert 'min_power' in err['available_filters']

    # list --all --max-items
    all_res = runner.invoke(
        cli_main,
        ['list', 'pet', '--all', '--max-items', '2', '--fields', 'id'],
        obj=ctx,
    )
    assert all_res.exit_code == 0, all_res.output
    assert json.loads(all_res.stdout) == [{'id': 1}, {'id': 2}]

    # list --order desc (single page outputs Page object; --all outputs JSON array)
    desc_res = runner.invoke(
        cli_main,
        ['list', 'pet', '--order', 'desc', '--limit', '2', '--fields', 'id'],
        obj=ctx,
    )
    assert desc_res.exit_code == 0, desc_res.output
    assert 'order=desc' in recorded[-1]
    assert json.loads(desc_res.stdout) == {
        'total': 3,
        'offset': 0,
        'limit': 2,
        'items': [{'id': 3}, {'id': 2}],
    }

    desc_all_res = runner.invoke(
        cli_main,
        [
            'list',
            'pet',
            '--order',
            'desc',
            '--all',
            '--max-items',
            '2',
            '--fields',
            'id',
        ],
        obj=ctx,
    )
    assert desc_all_res.exit_code == 0, desc_all_res.output
    assert json.loads(desc_all_res.stdout) == [{'id': 3}, {'id': 2}]

    bad_order = runner.invoke(cli_main, ['list', 'pet', '--order', 'invalid'], obj=ctx)
    assert bad_order.exit_code == 2

    # asset download
    dest = tmp_path / 'out' / '1.png'
    dl_res = runner.invoke(
        cli_main,
        ['asset', 'download', 'pet/1/head.png', '-o', str(dest)],
        obj=ctx,
    )
    assert dl_res.exit_code == 0, dl_res.output
    dl_payload = json.loads(dl_res.stdout)
    assert dl_payload['size'] == 8
    assert dest.read_bytes() == b'PNG-DATA'


def test_cli_help_lists_expected_commands():
    runner = CliRunner()
    res = runner.invoke(cli_main, ['-h'])
    assert res.exit_code == 0, res.output
    for cmd in ('metadata', 'resources', 'describe', 'get', 'list', 'asset'):
        assert cmd in res.stdout
    assert 'skill' not in cli_main.commands
