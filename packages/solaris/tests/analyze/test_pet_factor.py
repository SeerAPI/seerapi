"""精灵分析结果中的因子引用只关联可兑换该精灵的因子。"""

from seerapi_models import (
    Factor,
    PeakCostPool,
    PeakExpertPool,
    PeakPool,
    PeakPoolVote,
    Pet,
)
from seerapi_models.common import ResourceRef
from solaris.analyze.analyzers.items.factor import FactorAnalyzer
from solaris.analyze.analyzers.peak_cost import PeakCostAnalyzer
from solaris.analyze.analyzers.peak_pool import PeakPoolAnalyzer
from solaris.analyze.analyzers.pet._general import BasePetAnalyzer
from solaris.analyze.analyzers.pet.pet import PetAnalyzer
from solaris.analyze.typing_ import AnalyzeResult


def make_pet_analyzer(factors):
    analyzer = PetAnalyzer.__new__(PetAnalyzer)
    category = {0: {'id': 0, 'name': 'none', 'description': '无'}}
    analyzer.data = {
        'patch': {
            'pet_gender.json': category,
            'pet_vipbuff.json': category,
            'pet_mount_type.json': category,
        },
    }
    analyzer._input_results = {
        PeakPoolAnalyzer: [
            AnalyzeResult(PeakPool, {}),
            AnalyzeResult(PeakExpertPool, {}),
            AnalyzeResult(PeakPoolVote, {}),
        ],
        PeakCostAnalyzer: [AnalyzeResult(PeakCostPool, {})],
        FactorAnalyzer: [AnalyzeResult(Factor, factors)],
    }
    analyzer.__dict__.update(
        pet_origin_data={
            pet_id: {
                'def_name': f'精灵{pet_id}',
                'type': 1,
                'hp': 100,
                'atk': 100,
                'def': 100,
                'sp_atk': 100,
                'sp_def': 100,
                'spd': 100,
                'YieldingEV': '000001',
                'YieldingExp': 10,
                'CatchRate': 20,
            }
            for pet_id in (1, 2, 3)
        },
        pet_archive_story_book_data={},
        pet_encyclopedia_data={},
        pet_soulmark_data={},
        pet_left_and_right_data={},
        pet_advance_data={},
    )
    return analyzer


def test_pet_references_its_factor_not_a_prerequisite_factor():
    factor = Factor(
        id=2400001,
        name='精灵2因子',
        pet_limit=True,
        pet_consume=400,
        item=ResourceRef.from_res_name(2400001, 'item'),
        pet=ResourceRef.from_res_name(2, 'pet'),
        need_pet=ResourceRef.from_res_name(1, 'pet'),
    )
    results = make_pet_analyzer({factor.id: factor}).analyze()
    pets = next(result.data for result in results if result.model is Pet)
    assert [ref.id for ref in pets[2].factors] == [factor.id]
    assert pets[2].factors[0].url.endswith('/factor/2400001')
    assert pets[1].factors == []
    assert pets[3].factors == []
    assert pets[2].model_dump(mode='json')['factors'][0]['id'] == factor.id


def test_pets_without_factors_have_empty_lists():
    results = make_pet_analyzer({}).analyze()
    pets = next(result.data for result in results if result.model is Pet)
    assert all(pet.factors == [] for pet in pets.values())


def test_pet_references_all_its_factors():
    factors = {
        item_id: Factor(
            id=item_id,
            name=f'因子{item_id}',
            pet_limit=True,
            pet_consume=400,
            item=ResourceRef.from_res_name(item_id, 'item'),
            pet=ResourceRef.from_res_name(2, 'pet'),
        )
        for item_id in (2400001, 2400002)
    }
    results = make_pet_analyzer(factors).analyze()
    pets = next(result.data for result in results if result.model is Pet)
    assert [ref.id for ref in pets[2].factors] == [2400001, 2400002]
    assert [ref['id'] for ref in pets[2].model_dump(mode='json')['factors']] == [
        2400001,
        2400002,
    ]


def test_factor_dependency_is_limited_to_pet_analyzer():
    assert FactorAnalyzer in PetAnalyzer.get_input_analyzers()
    assert FactorAnalyzer not in BasePetAnalyzer.get_input_analyzers()
    assert set(BasePetAnalyzer.get_input_analyzers()) <= set(
        PetAnalyzer.get_input_analyzers()
    )
