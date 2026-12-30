import json

from pydantic import ValidationError
import pytest

from solaris.analyze.portrait_patch import PortraitPatch

RULE = {
    'display_id': 15829,
    'original': {
        'pixels_sha256': 'a' * 64,
        'bundle_hash': 'b' * 32,
        'model_hashes': ['c' * 32] * 3,
    },
    'candidate': {
        'source': 'h5_fight',
        'resource_id': 70,
        'png_sha256': 'd' * 64,
        'pixels_sha256': 'e' * 64,
    },
}


def test_guarded_lookup():
    patch = PortraitPatch.model_validate_json(json.dumps({'rules': [RULE]}))
    rule = patch.rules[0]
    assert patch.resolve(15829, rule.original) == rule.candidate
    assert patch.resolve(70, rule.original) is None
    assert patch.resolve(15829, None) is None
    assert rule.candidate.matches('d' * 64, 'e' * 64)
    assert not rule.candidate.matches('f' * 64, 'e' * 64)
    for field, value in [
        ('pixels_sha256', '0' * 64),
        ('bundle_hash', '0' * 32),
        ('model_hashes', ('0' * 32,) * 3),
    ]:
        assert (
            patch.resolve(15829, rule.original.model_copy(update={field: value}))
            is None
        )


@pytest.mark.parametrize(
    'rules', [[RULE, RULE], [dict(RULE, display_id=-1)], [dict(RULE, original={})]]
)
def test_invalid_rules(rules):
    with pytest.raises(ValidationError):
        PortraitPatch.model_validate_json(json.dumps({'rules': rules}))
