from itertools import product
import json

from spiral_ln.evaluation_research_effort_02 import (
    TASKS, admission, canonical, primary, public_prompts, reference, summarize, verify,
)


def test_admission_census():
    rows = admission()
    assert len(rows) == 108
    assert summarize(rows, 'weak') == dict(accepted_valid=16, rejected_valid=0, accepted_invalid=52, rejected_invalid=40)
    assert summarize(rows, 'hardened') == dict(accepted_valid=16, rejected_valid=0, accepted_invalid=0, rejected_invalid=92)


def test_negative_findings_are_successes():
    for tid, kind, data in TASKS:
        gold = reference(kind, data)
        assert gold['finding'] == ('positive' if tid in {'paired-01', 'affine-02', 'trace-02', 'split-01'} else 'negative')
        assert verify(kind, data, canonical(gold))


def test_paired_exact_grid():
    for w, l, t in product(range(5), repeat=3):
        rows = [[0, 1]] * w + [[1, 0]] * l + [[0, 0]] * t
        assert primary('paired', rows) == reference('paired', rows)


def test_affine_exact_grid():
    for n in range(1, 13):
        for a, b in product(range(n), repeat=2):
            assert primary('affine', [n, a, b]) == reference('affine', [n, a, b])


def test_trace_exact_grid():
    words = [''.join(w) for n in range(6) for w in product('FR', repeat=n)]
    for bit in (0, 1):
        for token in ('0', '1', '?'):
            for index in range(len(words)):
                rows = [[w, token if j == index else str((j+bit)%2)] for j, w in enumerate(words)]
                assert primary('trace', [bit, rows]) == reference('trace', [bit, rows])


def test_split_exact_grid():
    lists = [list(w) for n in range(3) for w in product('ab', repeat=n)]
    for data in product(lists, repeat=3):
        assert primary('split', data) == reference('split', data)


def test_rational_equivalence_and_strict_types():
    _, kind, data = TASKS[0]
    gold = reference(kind, data)
    gold['answer']['p'] = '0.015625'
    assert verify(kind, data, canonical(gold))
    gold['answer']['wins'] = 6.0
    assert not verify(kind, data, canonical(gold))
    raw = '{"finding":"positive","answer":{"wins":6,"wins":6,"losses":0,"ties":2,"p":"1/64"}}'
    assert not verify(kind, data, raw)
    assert not verify(kind, data, raw, weak=True)


def test_public_prompt_contains_no_evaluator_answer():
    prompts = public_prompts()
    assert len(prompts) == len(TASKS)
    assert len({p['id'] for p in prompts}) == len(TASKS)
    assert all(set(p) == {'id', 'kind', 'input', 'instruction'} for p in prompts)
    assert json.loads(json.dumps(prompts)) == prompts
