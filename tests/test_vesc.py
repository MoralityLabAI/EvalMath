from fractions import Fraction as F
from spiral_ln.evaluation_vesc import adaptive, fixed, exhaustive, receipt, worlds, squared_risk


def test_routing_strict_adaptive_advantage():
    rows, costs = worlds()["routing"]
    assert adaptive(rows, costs, 3) == (F(1), F(3))
    assert fixed(rows, costs, 3) == (F(3, 4), 2)
    assert fixed(rows, costs, 4) == (F(1), 4)


def test_reversal_and_risk():
    rows, costs = worlds()["reversal"]
    assert adaptive(rows, costs, 1) == (F(3, 4), F(1))
    assert adaptive(rows, costs, 3) == (F(1), F(3))
    rows, _ = worlds()["routing"]
    assert squared_risk(rows, ()) == squared_risk(rows, (0,)) == F(1, 4)


def test_exact_receipt_and_exhaustive_oracle():
    for rows, costs in worlds().values():
        for budget in range(5):
            assert adaptive(rows, costs, budget) == exhaustive(rows, costs, budget)
    assert receipt()["checks"] == 26
