from fractions import Fraction as F
from itertools import product
from spiral_ln.evaluation_vesc_columns import knapsack, solve, full_columns, receipt


def test_knapsack_against_enumeration():
    for costs in ((1, 2, 3), (2, 2, 2), (4, 1, 3, 5)):
        for weights in product((F(0), F(1, 3), F(2, 3)), repeat=len(costs)):
            for b in range(sum(costs)+1):
                v, a = knapsack(costs, b, weights)
                assert v == max([F(0)]+[sum(weights[i] for i in s) for s in full_columns(costs,b)])
                assert v == sum(weights[i] for i in a)
                assert sum(costs[i] for i in a) <= b


def test_coverage_boundaries():
    assert solve((2, 2, 2), 3)['value'] == F(1, 3)
    assert solve((1, 2, 3), 3)['value'] == F(1, 2)
    assert solve((1, 2, 3), 6)['value'] == 1
    assert solve((1, 2, 3), 1)['value'] == 0
    assert solve((1, 2, 3), 0) is None


def test_receipt():
    r = receipt()
    assert r['checks'] == 857
    assert r['panels'][-1]['value'] == '61/123'
    assert r['panels'][-1]['columns'] == 66
