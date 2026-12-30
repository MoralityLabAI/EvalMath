from fractions import Fraction as F
from itertools import product
from random import Random

from spiral_ln.evaluation_vesc_utility import (
    Utility, affordable, master, partition_seed, price, solve,
)


def test_nonadditive_pricing():
    u = Utility(3, [(z, 1) for z in range(8)])
    assert [u(tuple(range(a))) for a in (1, 2, 3)] == [F(1), F(5, 8), F(3, 8)]
    c = (1, 2, 3)
    for lam in product((F(0), F(1, 4), F(1)), repeat=3):
        for b in range(1, 7):
            res, _, _ = price(c, b, u, lam)
            assert res[0] == max(u(a) + sum(lam[i] for i in a) for a in affordable(c, b))


def test_known_optimum_and_certificate():
    u = Utility(2, [(1, 1)])
    c = (1, 2)
    seed = (((0,), F(1, 2)), ((1,), F(1, 2)))
    result = solve(c, 2, u, F(1, 3), seed)
    assert result['value'] == F(2, 3)
    assert result['mix'] == (((0,), F(2, 3)), ((1,), F(1, 3)))
    assert result['eta'] - F(1, 3)*sum(result['lam']) == result['value']
    assert price(c, 2, u, result['lam'])[0][0] == result['eta']


def test_infeasible_seed():
    import pytest
    u = Utility(2, [(3, 1)])
    with pytest.raises(AssertionError):
        solve((1, 1), 1, u, F(3, 4), partition_seed((1, 1), 1))


def test_independent_replay():
    rng = Random(124)
    n = 5
    scenarios = [(z, rng.randint(1, 9)) for z in range(1<<n)]
    u = Utility(n, scenarios)
    c = (2, 3, 4, 1, 2)
    seed = partition_seed(c, 6)
    t = F(1, len(seed))
    result = solve(c, 6, u, t, seed)
    total = sum(w for _, w in scenarios)
    expected = F(0)
    for a, p in result['mix']:
        assert sum(c[i] for i in a) <= 6
        for z, w in scenarios:
            if all(z & (1<<i) for i in a):
                expected += p * F(w*z.bit_count(), total)
    assert expected == result['value']
    assert sum(p for _,p in result['mix']) == 1
    assert all(sum(p for a,p in result['mix'] if i in a) >= t for i in range(n))
    cols = affordable(c, 6)
    assert result['value'] == master(cols, u, t, max(u((i,)) for i in range(n)))[0]
