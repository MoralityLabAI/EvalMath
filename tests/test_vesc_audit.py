from fractions import Fraction as F
from spiral_ln.evaluation_vesc_audit import oracle, receipt, solve, static_audit


def test_static_audit():
    assert static_audit(F(1, 5), F(4), F(1, 2), F(1, 20)) == (F(1, 2), F(3, 20))


def test_dynamic_common_mode():
    params = (F(1, 5), F(1, 4), F(1, 2), F(1, 20), F(1, 10))
    x = solve(2, F(1, 5), F(0), params)
    assert x[:2] == oracle(2, F(1, 5), F(0), params)
    assert x[0] + x[1] == F(52, 125)
    assert x[2] == 'diagnose'
    assert solve(8, F(1, 5), F(0), params, False, False)[0] >= F(8, 5)


def test_receipt():
    assert receipt()['checks'] == 329
