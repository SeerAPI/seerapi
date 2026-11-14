"""因子兑换配置转换为资源模型，并接入现有分析器依赖。"""

from copy import deepcopy

import pytest

from seerapi_models import Factor, FactorDesign, Item
from seerapi_models.common import ResourceRef
from solaris.analyze import _build_dependency_graph, _topological_sort_analyzers
from solaris.analyze.analyzers.achievement import AchievementAnalyzer
from solaris.analyze.analyzers.factor_design import DesignAnalyzer
from solaris.analyze.analyzers.items._general import ItemAnalyzer
from solaris.analyze.analyzers.items.factor import FactorAnalyzer
from solaris.analyze.analyzers.peak_cost import PeakCostAnalyzer
from solaris.analyze.analyzers.peak_pool import PeakPoolAnalyzer
from solaris.analyze.analyzers.pet.pet import PetAnalyzer
from solaris.analyze.typing_ import AnalyzeResult


@pytest.fixture
def fragments():
    return [
        {
            'id': 2400001,
            'monster_id': 4246,
            'move_id': 35220,
            'moves_consume': 108,
            'needmon_id': 4213,
            'new_se_idx': 5736,
            'new_se_consume': 270,
            'pet_consume': 540,
            'pet_limit': 1,
            'rarity': 3,
            'effect_id': 1466,
            'show': 1,
        },
        {
            'id': 2400002,
            'monster_id': 4228,
            'move_id': 0,
            'moves_consume': 0,
            'needmon_id': 0,
            'new_se_idx': 0,
            'new_se_consume': 0,
            'pet_consume': 200,
            'pet_limit': 0,
            'rarity': 1,
            'effect_id': 0,
            'show': 0,
        },
    ]


def make_analyzer(fragments):
    analyzer = FactorAnalyzer.__new__(FactorAnalyzer)
    analyzer.data = {
        'unity': {'Fragment.json': {'root': {'fragment': fragments}}},
    }
    items = {
        item_id: Item(
            id=item_id,
            name=f'因子{item_id}',
            max=9999,
            category=ResourceRef.from_res_name(24, 'item_category'),
        )
        for item_id in (2400001, 2400002)
    }
    design = FactorDesign(
        id=5,
        reward=ResourceRef.from_res_name(2400001, 'factor'),
        difficulties=[],
    )
    analyzer._input_results = {
        ItemAnalyzer: [AnalyzeResult(Item, items)],
        DesignAnalyzer: [AnalyzeResult(FactorDesign, {design.id: design})],
    }
    return analyzer


def test_maps_exchange_fields_and_resource_references(fragments):
    original = deepcopy(fragments)
    (result,) = make_analyzer(fragments).analyze()
    assert result.model is Factor
    factor = result.data[2400001]
    assert factor.name == '因子2400001'
    assert factor.item.id == factor.id
    assert factor.item.url.endswith('/item/2400001')
    assert factor.design.id == 5
    assert factor.design.url.endswith('/factor_design/5')
    assert factor.pet.id == 4246
    assert factor.pet_limit is True
    assert factor.pet_consume == 540
    assert factor.need_pet.id == 4213
    assert factor.skill.id == 35220
    assert factor.skill_consume == 108
    # effect_id 是魂印资源ID；new_se_idx 是兑换道具效果索引。
    assert factor.soulmark.id == 1466
    assert factor.soulmark.url.endswith('/soulmark/1466')
    assert factor.soulmark_consume == 270
    assert fragments == original
    orm = factor.to_orm()
    assert orm.pet_id == 4246
    assert orm.need_pet_id == 4213
    assert orm.skill_id == 35220
    assert orm.soulmark_id == 1466
    assert factor.model_dump(mode='json')['design']['id'] == 5


def test_optional_exchanges_and_design_are_null(fragments):
    # 无兑换目标时，即使配置残留消耗数量，也不对外声明可兑换。
    fragments[1]['moves_consume'] = 100
    fragments[1]['new_se_consume'] = 200
    (result,) = make_analyzer(fragments).analyze()
    factor = result.data[2400002]
    assert factor.pet.id == 4228
    assert factor.pet_limit is False
    assert factor.pet_consume == 200
    assert factor.design is None
    assert factor.need_pet is None
    assert factor.skill is factor.skill_consume is None
    assert factor.soulmark is factor.soulmark_consume is None


def test_zero_exchange_cost_is_preserved_for_existing_targets(fragments):
    fragments[0]['moves_consume'] = 0
    fragments[0]['new_se_consume'] = 0
    (result,) = make_analyzer(fragments).analyze()
    assert result.data[2400001].skill_consume == 0
    assert result.data[2400001].soulmark_consume == 0


@pytest.mark.parametrize('root', [None, {'fragment': []}])
def test_empty_fragment_config(root):
    analyzer = make_analyzer([])
    analyzer.data['unity']['Fragment.json'] = {'root': root}
    (result,) = analyzer.analyze()
    assert result.data == {}


def test_multiple_factors_for_the_same_pet_are_preserved(fragments):
    fragments[1]['monster_id'] = fragments[0]['monster_id']
    (result,) = make_analyzer(fragments).analyze()
    assert set(result.data) == {2400001, 2400002}
    assert all(factor.pet.id == 4246 for factor in result.data.values())


def test_factor_and_pet_dependencies_have_no_cycle():
    analyzers = [
        PetAnalyzer,
        FactorAnalyzer,
        DesignAnalyzer,
        ItemAnalyzer,
        AchievementAnalyzer,
        PeakPoolAnalyzer,
        PeakCostAnalyzer,
    ]
    graph = _build_dependency_graph(analyzers)
    ordered = _topological_sort_analyzers(analyzers, graph)
    assert ordered.index(AchievementAnalyzer) < ordered.index(DesignAnalyzer)
    assert ordered.index(DesignAnalyzer) < ordered.index(FactorAnalyzer)
    assert ordered.index(ItemAnalyzer) < ordered.index(FactorAnalyzer)
    assert ordered.index(FactorAnalyzer) < ordered.index(PetAnalyzer)
