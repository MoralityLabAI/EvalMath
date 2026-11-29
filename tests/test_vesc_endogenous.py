from fractions import Fraction as F
from spiral_ln.evaluation_vesc_endogenous import matrix, minimax, miss, receipt


def test_budget_five():
    rows, cols, a = matrix((4,4), (1,2), 5, 2)
    v, p, q = minimax(a)
    assert rows == [(1,2),(3,1),(4,0)]
    assert cols == [(0,2),(1,1),(2,0)]
    assert (v,p,q) == (F(3,10),(F(3,5),F(2,5),F(0)),(F(9,25),F(16,25),F(0)))
    assert min(max(row) for row in a) == F(1,2)


def test_boundaries():
    for k in (0,1,2,8):
        assert minimax(matrix((4,4),(1,2),0,k)[2])[0] == 1
        assert minimax(matrix((4,4),(1,2),12,k)[2])[0] == (0 if k else 1)
    assert miss(4,3,2) == 0


def test_receipt():
    assert receipt()['checks'] == 305
