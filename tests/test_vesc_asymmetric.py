from fractions import Fraction as F
from spiral_ln.evaluation_vesc_asymmetric import Oracle, designs, receipt
from spiral_ln.evaluation_vesc_gym import World


def test_pathwise_feasibility():
    d = (((0, 1), F(1, 2)), ((2,), F(1, 2)))
    assert d in designs((1, 2, 3), 3, F(1, 2))
    assert not designs((1, 2, 3), 3, F(1, 2), True)
    assert not designs((2, 2, 2), 3, F(1, 2))


def test_replay():
    g = Oracle(World((1, 2, 3), 2, (1, 0, 1)))
    for uniform in (False, True):
        v, t = g.plan(g.ids, g.menu, 5, F(1, 2), uniform)
        assert v == g.replay(t, 5, F(1, 2))
    g.clear()


def test_receipt():
    r = receipt()
    assert r['checks'] == 2469 and r['strict_cells'] == 112
    assert r['panels']['confirmation']['7']['1/2'][1][0] == '5849/4096'
