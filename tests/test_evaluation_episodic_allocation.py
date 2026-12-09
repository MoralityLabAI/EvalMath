from spiral_ln.evaluation_episodic_allocation import (fixture, query_bank, masks_for, score, brute,
                                                       interval_opt, inverse_opt, receipt)


def test_compound_complementarity():
    points = [(1, 1), (2, 1), (4, 3)]
    joint = [(3, 10)]
    assert interval_opt(3, 2, points, joint) == 3
    assert score(3, points, joint) == 12
    assert score(5, points, joint) == 4


def test_suffix_cost():
    points, joint = [(1, 1), (2, 9)], []
    assert interval_opt(2, 1, points, joint) == 2
    assert inverse_opt([(1, 2)], 1, points, joint) == 1
    assert inverse_opt([(1, 2)], 2, points, joint) == 3
    assert interval_opt(2, 0, points, joint) == 0


def test_exhaustive_small():
    for i in range(3):
        records, chains, _, req, _ = fixture(i)
        points, joint = query_bank(req, (8, 2, 1))
        for b in (0, 3, 6):
            masks = masks_for(records, chains, b, points, joint)
            assert score(masks[-1], points, joint) == brute(len(records), b, points, joint)
            assert score(masks[-2], points, joint) == brute(len(records), b, points, joint, chains)


def test_receipt():
    r = receipt()
    assert r['archive_evaluations'] == 4800
    assert r['brute_force_checks'] > 0
    assert r['neural_results'] is None
