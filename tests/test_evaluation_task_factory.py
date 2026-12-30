from fractions import Fraction as F
from itertools import product
import pytest
from spiral_ln.evaluation_task_factory import *

@pytest.mark.parametrize('family', FAMILIES)
def test_fixtures(family):
    for seed in range(32):
        task = generate(family, seed)
        gold = validate(task)
        assert grade(task, gold)
        assert not grade(task, str(gold))
        variant = rescue(task, 'Inspect the relevant relation.')
        assert variant['root'] == task['root'] and digest(variant) != digest(task)
        assert validate(variant) == gold


def test_invalid():
    task = generate('binary_nullspace', 0)
    task['environment']['rows'] = []
    with pytest.raises(ValueError): validate(task)
    task = generate('boolean_repair', 0)
    task['environment']['observed'] = task['environment']['target']
    with pytest.raises(ValueError): validate(task)


def test_receipts():
    task = generate('pointer', 0)
    key = [digest(task), 'h1', 'm1', 'discovery']
    def row(t, r, s, o): return dict(key=key, trial=t, retry=r, seed=s, outcome=o)
    rows = [row('a', 0, 1, 'gateway_failure'), row('a', 1, 1, 'pass'), row('b', 0, 2, 'agent_token_limit'), row('c', 0, 3, 'not_started')]
    result = summarize(task, 'h1', 'm1', 'discovery', rows)
    assert (result['n'], result['passes'], result['infra_attempts'], result['pending_trials']) == (2, 1, 2, 1)
    for invalid in [rows + [rows[1]], [rows[1]], rows + [row('c', 1, 4, 'pass')], rows + [row('d', 0, 2, 'pass')]]:
        with pytest.raises(ValueError): summarize(task, 'h1', 'm1', 'discovery', invalid)
    with pytest.raises(ValueError): summarize(rescue(task, 'hint'), 'h1', 'm1', 'discovery', rows)
    with pytest.raises(ValueError): summarize(task, 'h2', 'm1', 'discovery', rows)
    with pytest.raises(ValueError): summarize(task, 'h1', 'm1', 'confirmation', rows)


def test_exact_law():
    for p in (F(0), F(1, 4), F(1, 2), F(3, 4), F(1)):
        law = screen_law(p)
        assert sum(law.values()) == 1
        assert law[4, 'easy_drop'] == p**4
        assert law[8, 'audit_zero'] == (1-p)**8
    # Independent exhaustive fair-coin enumeration over full transcripts.
    counts = Counter()
    for bits in product((0, 1), repeat=16):
        for n in STAGES:
            label = decision(n, sum(bits[:n]))
            if label != 'continue':
                counts[n, label] += 1
                break
    assert {k: F(v, 2**16) for k, v in counts.items()} == {k:v for k,v in screen_law(F(1,2)).items() if v}


def test_split_overlap():
    task = generate('pointer', 0)
    with pytest.raises(ValueError): audit_split([task], [rescue(task, 'hint')])
    with pytest.raises(ValueError): audit_split([task], [dict(task, root='renamed')])
    audit_split([task], [generate('storyworld', 1)])
    variant = rescue(task, 'hint')
    variant['environment']['start'] = -1
    assert validate(task) >= 10
