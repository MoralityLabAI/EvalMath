from dataclasses import replace
import pytest
from spiral_ln.evaluation_research_effort import BUDGET, POLICIES, fixtures, replay, summarize


def test_fixture_and_exact_census():
    roots = fixtures()
    assert len({r.root_id for r in roots}) == 48
    assert all(sum(r.domain == d for r in roots) == 12 for d in {r.domain for r in roots})
    expected = {'low_low': (8, 16, 2000), 'high_high': (24, 24, 4680),
                'low_high': (24, 32, 3280), 'failure_aware': (32, 40, 2656)}
    for p, (valid, accepted, cost) in expected.items():
        result = summarize([replay(r, p) for r in roots])
        assert (result['valid'], result['accepted'], result['cost']) == (valid, accepted, cost)


@pytest.mark.parametrize('policy', POLICIES)
def test_every_budget(policy):
    for root in fixtures():
        for b in range(BUDGET + 1):
            r = replay(root, policy, b)
            assert 0 <= r['spent'] <= b and r['attempts'] <= 2
            assert r['accepted'] == (r['valid'] or r['false_accept'])
            assert not (r['valid'] and r['false_accept'])


def test_truth_is_not_policy_input():
    for root in fixtures():
        flipped = replace(root, traces={k: replace(v, valid=not v.valid) for k, v in root.traces.items()})
        for p in POLICIES:
            a, b = replay(root, p), replay(flipped, p)
            assert (a['events'], a['spent'], a['accepted']) == (b['events'], b['spent'], b['accepted'])
            if a['accepted']:
                assert a['valid'] != b['valid']


def test_audit_and_false_accept():
    root = next(r for r in fixtures() if r.mode == 'false_reject')
    assert replay(root, 'failure_aware', 38)['valid']
    assert not replay(root, 'failure_aware', 37)['accepted']
    hostile = next(r for r in fixtures() if r.mode == 'false_pass')
    assert replay(hostile, 'failure_aware')['false_accept']
    assert not replay(hostile, 'failure_aware')['valid']


def test_history_matters_and_duplicate_rejected():
    root = next(r for r in fixtures() if r.mode == 'hard')
    assert replay(root, 'low_high')['valid']
    assert not replay(root, 'low_low')['valid']
    with pytest.raises(ValueError):
        summarize([replay(root, 'low_low')] * 2)
    with pytest.raises(ValueError):
        replay(root, 'unregistered')
