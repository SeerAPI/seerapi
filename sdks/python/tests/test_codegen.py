"""代码生成器（OpenAPI → IR → 代码渲染）单元测试。"""

from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / 'scripts'
PACKAGE_ROOT = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from codegen.ir import build_spec_ir
from codegen.openapi import OpenAPIDocument, SchemaNode
from codegen.renderer import render_all
from codegen.writer import CodeWriter, escape_docstring
import generate_sdk

import seerapi_models as M


def _synthetic_openapi() -> dict:
    return {
        'openapi': '3.1.0',
        'info': {'title': 'Synthetic', 'version': '2'},
        'tags': [
            {
                'name': 'metadata',
                'x-displayName': 'API 元数据',
                'description': '快照元数据信息。',
            },
            {
                'name': 'pet',
                'x-displayName': '精灵',
                'description': '精灵基础数据资源。',
            },
        ],
        'x-tagGroups': [
            {'name': '系统与元数据', 'tags': ['metadata']},
            {'name': '精灵', 'tags': ['pet']},
        ],
        'paths': {
            '/v2/metadata': {
                'get': {
                    'tags': ['metadata'],
                    'summary': 'API 元数据',
                    'operationId': 'get_metadata',
                    'responses': {
                        '200': {
                            'description': 'OK',
                            'content': {
                                'application/json': {
                                    'schema': {
                                        '$ref': '#/components/schemas/ApiMetadata'
                                    }
                                }
                            },
                        }
                    },
                }
            },
            '/v2/pet': {
                'get': {
                    'tags': ['pet'],
                    'summary': '精灵列表',
                    'operationId': 'list_pet',
                    'parameters': [
                        {
                            'name': 'ids',
                            'in': 'query',
                            'required': False,
                            'schema': {
                                'type': 'array',
                                'items': {'type': 'integer'},
                                'default': [],
                                'description': '资源 ID 列表',
                            },
                        },
                        {
                            'name': 'offset',
                            'in': 'query',
                            'required': False,
                            'schema': {'type': 'integer', 'minimum': 0, 'default': 0},
                        },
                        {
                            'name': 'limit',
                            'in': 'query',
                            'required': False,
                            'schema': {
                                'type': 'integer',
                                'minimum': 1,
                                'maximum': 50,
                                'default': 20,
                            },
                        },
                        {
                            'name': 'difficulty',
                            'in': 'query',
                            'required': False,
                            'schema': {
                                'anyOf': [
                                    {'$ref': '#/components/schemas/CustomLevel'},
                                    {'type': 'null'},
                                ]
                            },
                        },
                    ],
                    'responses': {
                        '200': {
                            'description': 'OK',
                            'content': {
                                'application/json': {
                                    'schema': {'$ref': '#/components/schemas/Page_Pet_'}
                                }
                            },
                        }
                    },
                }
            },
            '/v2/pet/{resource_id}': {
                'get': {
                    'tags': ['pet'],
                    'summary': '精灵详情',
                    'operationId': 'get_pet',
                    'parameters': [
                        {
                            'name': 'resource_id',
                            'in': 'path',
                            'required': True,
                            'schema': {'type': 'integer'},
                        }
                    ],
                    'responses': {
                        '200': {
                            'description': 'OK',
                            'content': {
                                'application/json': {
                                    'schema': {'$ref': '#/components/schemas/Pet'}
                                }
                            },
                        }
                    },
                }
            },
            '/v2/custom/summary': {
                'get': {
                    'tags': ['custom'],
                    'summary': '自定义统计',
                    'operationId': 'get_summary_custom',
                    'responses': {
                        '200': {
                            'description': 'OK',
                            'content': {
                                'application/json': {
                                    'schema': {
                                        '$ref': '#/components/schemas/CustomSummaryDTO'
                                    }
                                }
                            },
                        }
                    },
                }
            },
        },
        'components': {
            'schemas': {
                'ApiMetadata': {
                    'type': 'object',
                    'properties': {'api_version': {'type': 'string'}},
                },
                'PetGender': {
                    'type': 'object',
                    'required': ['id'],
                    'properties': {
                        'id': {'type': 'integer'},
                        'icon_path': {
                            'anyOf': [{'type': 'string'}, {'type': 'null'}],
                            'description': '性别图标',
                            'x-asset-path': {
                                'platform': 'unity',
                                'template': 'pet/gender/{id}.png',
                            },
                        },
                    },
                },
                'Page_Pet_': {
                    'type': 'object',
                    'required': ['total', 'offset', 'limit', 'items'],
                    'properties': {
                        'total': {'type': 'integer', 'minimum': 0},
                        'offset': {'type': 'integer', 'minimum': 0},
                        'limit': {'type': 'integer', 'minimum': 1},
                        'items': {
                            'type': 'array',
                            'items': {'$ref': '#/components/schemas/Pet'},
                        },
                    },
                },
                'Pet': {
                    'type': 'object',
                    'required': ['id', 'gender'],
                    'properties': {
                        'id': {'type': 'integer'},
                        'gender': {'$ref': '#/components/schemas/PetGender'},
                        'head_path': {
                            'anyOf': [{'type': 'string'}, {'type': 'null'}],
                            'description': '头像',
                            'x-asset-path': {
                                'platform': 'unity',
                                'template': 'pet/{resource_id}/head.png',
                            },
                        },
                        'swf_head_path': {
                            'anyOf': [{'type': 'string'}, {'type': 'null'}],
                            'description': 'SWF头像',
                            'x-asset-path': {
                                'platform': 'flash',
                                'template': 'resource/pet/head/{resource_id}.swf',
                            },
                        },
                    },
                },
                'seerapi_models__effect__buff__Buff': {
                    'type': 'object',
                    'properties': {
                        'icon_paths': {
                            'type': 'array',
                            'items': {'type': 'string'},
                            'x-asset-path': {
                                'platform': 'unity',
                                'multiple': True,
                                'template': 'effect/{buff_type}/{icon}.png',
                            },
                        }
                    },
                },
                'CustomLevel': {
                    'type': 'string',
                    'enum': ['easy', 'hard'],
                    'description': '自定义难度枚举',
                },
                'CustomSummaryDTO': {
                    'type': 'object',
                    'required': ['total'],
                    'properties': {
                        'total': {'type': 'integer', 'description': '总数'},
                        'note': {'anyOf': [{'type': 'string'}, {'type': 'null'}]},
                    },
                },
            }
        },
    }


def test_build_spec_ir_resolves_bound_models_and_fallbacks():
    spec = build_spec_ir(_synthetic_openapi(), models_module=M)

    assert spec.api_version_prefix == '/v2'

    # 拓扑排序：PetGender 必须在 Pet 之前生成
    bound_names = [m.class_name for m in spec.bound_models]
    assert 'PetGender' in bound_names
    assert 'Pet' in bound_names
    assert 'Buff' in bound_names
    assert bound_names.index('PetGender') < bound_names.index('Pet')

    pet_bound = next(m for m in spec.bound_models if m.class_name == 'Pet')
    assert [f.attr_name for f in pet_bound.asset_fields] == ['head', 'swf_head']
    assert [f.platform for f in pet_bound.asset_fields] == ['unity', 'flash']
    assert [nf.field_name for nf in pet_bound.nested_fields] == ['gender']

    buff_bound = next(m for m in spec.bound_models if m.class_name == 'Buff')
    assert buff_bound.base_expr == 'M.Buff'
    assert buff_bound.asset_fields[0].attr_name == 'icons'
    assert buff_bound.asset_fields[0].multiple is True

    # 未在 seerapi_models 的 DTO 与 Enum 自动生成保底模型
    assert [e.class_name for e in spec.fallback_enums] == ['CustomLevel']
    assert [m.class_name for m in spec.fallback_models] == ['CustomSummaryDTO']

    # 资源与端点推导
    by_tag = {r.tag: r for r in spec.resources}
    assert set(by_tag) == {'custom', 'metadata', 'pet'}
    assert [op.method_name for op in by_tag['metadata'].operations] == ['get']
    assert [op.method_name for op in by_tag['custom'].operations] == ['get_summary']
    assert by_tag['pet'].summary == '精灵'
    assert by_tag['pet'].description == '精灵基础数据资源。'
    assert by_tag['pet'].group == '精灵'
    assert by_tag['metadata'].group == '系统与元数据'
    assert by_tag['metadata'].description == '快照元数据信息。'
    assert by_tag['custom'].group is None
    assert by_tag['custom'].description == ''

    pet_list_op = next(
        op for op in by_tag['pet'].operations if op.method_name == 'list'
    )
    assert pet_list_op.response_type_expr == 'M.Page[B.Pet]'
    assert pet_list_op.item_type_expr == 'B.Pet'
    assert pet_list_op.has_pagination is True
    assert pet_list_op.has_ids is True
    assert pet_list_op.max_limit == 50
    assert 'Page_Pet_' not in {m.schema_name for m in spec.bound_models}
    assert 'Page_Pet_' not in {m.schema_name for m in spec.fallback_models}

    outputs = render_all(
        spec,
        package_root=PACKAGE_ROOT,
        ruff_bin=generate_sdk._find_ruff(),
    )
    assert set(outputs) == {
        '__init__.py',
        '_models.py',
        '_bound_models.py',
        '_resources.py',
        '_client_base.py',
        '_registry.py',
    }
    models_code = outputs['_models.py'].decode('utf-8')
    assert 'class CustomLevel(StrEnum):' in models_code
    assert 'class CustomSummaryDTO(BaseModel):' in models_code
    resources_code = outputs['_resources.py'].decode('utf-8')
    assert '-> M.Page[B.Pet]:' in resources_code
    assert 'response_type=M.Page[B.Pet],' in resources_code
    assert 'async def get_summary(self) -> _models.CustomSummaryDTO:' in resources_code
    assert 'page_size: int = 50' in resources_code
    assert '精灵基础数据资源。' in resources_code
    registry_code = outputs['_registry.py'].decode('utf-8')
    assert "description='精灵基础数据资源。'" in registry_code
    assert "group='精灵'" in registry_code
    assert "group='系统与元数据'" in registry_code


def test_openapi_schema_node_helpers():
    no_default = SchemaNode.model_validate({'type': 'string'})
    explicit_null = SchemaNode.model_validate({'type': 'string', 'default': None})
    zero_default = SchemaNode.model_validate({'type': 'integer', 'default': 0})

    assert no_default.has_default is False
    assert explicit_null.has_default is True
    assert explicit_null.default is None
    assert zero_default.has_default is True
    assert zero_default.default == 0

    nullable_int = SchemaNode.model_validate(
        {
            'anyOf': [
                {'type': 'integer', 'minimum': 0, 'maximum': 100},
                {'type': 'null'},
            ],
            'x-asset-path': {
                'platform': 'flash',
                'multiple': True,
                'template': 'pet/{id}.swf',
            },
        }
    )
    inner, nullable = nullable_int.unwrap_nullable()
    assert nullable is True
    assert inner.type == 'integer'
    assert nullable_int.extract_constraints() == {'minimum': 0, 'maximum': 100}
    assert nullable_int.asset_path is not None
    assert nullable_int.asset_path.platform == 'flash'
    assert nullable_int.asset_path.multiple is True

    doc = OpenAPIDocument.model_validate(_synthetic_openapi())
    assert build_spec_ir(doc, models_module=M) == build_spec_ir(
        _synthetic_openapi(), models_module=M
    )


def test_code_writer_indentation_raw_and_docstring():
    assert escape_docstring('  含 """ 与 \\ 文本  ') == '含 \\"\\"\\" 与 \\\\ 文本'

    w = CodeWriter()
    with w.block('class Demo:', trailing_blank=1):
        w.docstring('类说明。')
        w.blank()
        w.raw("""
            flag: bool = True

            def ping(self) -> str:
                return 'pong'
        """)
        w.blank()
        with w.block('def fetch(self, id: int) -> dict[str, int]:'):
            w.docstring(
                '获取条目',
                '详细说明',
                args=[('id', '条目 """ID"""')],
            )
            with w.parens('return {', '}'):
                w.line("'id': id,")

    rendered = w.build()
    expected = (
        'class Demo:\n'
        '    """类说明。"""\n'
        '\n'
        '    flag: bool = True\n'
        '\n'
        '    def ping(self) -> str:\n'
        "        return 'pong'\n"
        '\n'
        '    def fetch(self, id: int) -> dict[str, int]:\n'
        '        """获取条目\n'
        '\n'
        '        详细说明\n'
        '\n'
        '        Args:\n'
        '            id: 条目 \\"\\"\\"ID\\"\\"\\"\n'
        '        """\n'
        '        return {\n'
        "            'id': id,\n"
        '        }\n'
        '\n'
    )
    assert rendered == expected
    # 确保空行不含尾随空格
    assert all(line == '' or not line.endswith(' ') for line in rendered.splitlines())


def test_generated_sdk_is_up_to_date():
    assert generate_sdk.main(['--check']) == 0, (
        '本地 seerapi2/_generated 缺失或已过期，请先运行 '
        'sdks/python/scripts/generate_sdk.py'
    )
