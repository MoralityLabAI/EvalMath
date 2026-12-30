from fractions import Fraction as Q
from itertools import combinations, product

import pytest

from spiral_ln.evaluation_efficacy import (
    balanced_accuracy, calibration_interval, detection_frontier, law,
    projected_parity, reported_score, tv,
)


def test_bayes_against_all_binary_rules():
    for a, b in product(range(5), repeat=2):
        p, q = ({0: Q(i, 4), 1: Q(4-i, 4)} for i in (a, b))
        best = max(sum((q[z] if d[z] else p[z]) / 2 for z in p)
                   for d in product((0, 1), repeat=2))
        assert balanced_accuracy(p, q) == best


def test_frontier_against_all_grid_randomized_rules():
    # All optimal vertices have coordinates on the quarter grid for uniform p.
    p = {0: Q(1, 2), 1: Q(1, 2)}
    for b, k in product(range(5), range(9)):
        q, alpha = {0: Q(b, 4), 1: Q(4-b, 4)}, Q(k, 8)
        rules = product((Q(i, 4) for i in range(5)), repeat=2)
        brute = max(sum(q[z]*d[z] for z in p) for d in rules
                    if sum(p[z]*d[z] for z in p) <= alpha)
        assert detection_frontier(p, q, alpha) == brute


def test_zero_clean_mass_and_endpoints():
    p, q = {0: Q(1)}, {0: Q(1, 3), 1: Q(2, 3)}
    assert detection_frontier(p, q, 0) == Q(2, 3)
    assert detection_frontier(p, q, 1) == 1
    assert detection_frontier(p, p, Q(1, 7)) == Q(1, 7)


def test_all_parity_projections():
    for n in range(1, 8):
        for k in range(n+1):
            for idx in combinations(range(n), k):
                p, q = projected_parity(n, idx)
                assert tv(p, q) == int(k == n)
                assert detection_frontier(p, q, Q(1, 5)) == (1 if k == n else Q(1, 5))


def test_differential_judge_reverses_order():
    a, b = Q(3, 4), Q(2, 3)
    assert a > b
    assert reported_score(a, Q(4, 5), Q(1, 10)) == Q(5, 8)
    assert reported_score(b, 1, Q(1, 4)) == Q(3, 4)
    assert reported_score(a, Q(4, 5), Q(1, 10)) > reported_score(b, Q(4, 5), Q(1, 10))


def test_calibration_sharp_and_boundary():
    s, f = (Q(3, 4), Q(1)), (Q(0), Q(1, 4))
    q = Q(5, 8)
    lo, hi = calibration_interval(q, s, f)
    assert (lo, hi) == (Q(1, 2), Q(5, 6))
    assert reported_score(lo, s[1], f[1]) == q
    assert reported_score(hi, s[0], f[0]) == q
    assert calibration_interval(0, (1, 1), (0, 0)) == (0, 0)
    assert calibration_interval(1, (1, 1), (0, 0)) == (1, 1)
    with pytest.raises(ValueError):
        calibration_interval(0, (Q(3, 4), 1), (Q(1, 4), Q(1, 4)))


def test_invalid_inputs():
    with pytest.raises(ValueError):
        law({0: 0.5, 1: 0.5})
    with pytest.raises(ValueError):
        law({0: Q(1, 2)})
    with pytest.raises(ValueError):
        projected_parity(3, (0, 0))
    with pytest.raises(ValueError):
        calibration_interval(Q(1, 2), (Q(1, 4), 1), (0, Q(1, 2)))
