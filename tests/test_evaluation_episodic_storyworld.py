from collections import Counter
from spiral_ln.evaluation_episodic_storyworld import build, receipt, parse_oracle, root


def test_census_and_replay():
    p, g, c = build()
    assert (p, g, c) == build()
    r = receipt(p, g, c)
    assert r['cases'] == r['parsed_oracle_agreements'] == 1024
    assert r['answer_positions'] == 5632
    assert r['changed_positions_per_branch_before_rendering'] == {0: 0, 1: 128, 2: 128, 3: 0}


def test_grouping_and_separation():
    p, g, _ = build()
    assert Counter(x['root'] for x in p) == {f'dev-{i:03}': 16 for i in range(64)}
    assert all(set(x) == {'id', 'root', 'prompt'} for x in p)
    assert [x['id'] for x in p] == [x['id'] for x in g]


def test_chronology_and_collision():
    p, g, _ = build()
    for i in range(0, len(g), 16):
        a, b = g[i:i+8], g[i+8:i+16]
        for j in (0, 4, 6):
            assert a[j]['answer'] == b[j]['answer']
        assert a[2]['answer'] != b[2]['answer']
        for j in range(0, 8, 2):
            assert a[j]['answer'] == a[j+1]['answer']
            assert b[j]['answer'] == b[j+1]['answer']
    assert all(parse_oracle(x['prompt']) == y['answer'] for x, y in zip(p, g))
