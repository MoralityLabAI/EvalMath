from fractions import Fraction as F
from spiral_ln.evaluation_vesc_frontier import Frontier, at_risk, hull, receipt
from spiral_ln.evaluation_vesc_gym import World


def test_convex_policy_randomization():
    chain = hull([(0,0),(2,2),(1,0),(3,2),(4,3)])
    assert chain == ((0,0),(2,2),(4,3))
    assert at_risk(chain,F(3)) == F(5,2)


def test_zero_risk_certified_prior():
    g = Frontier(World((4,4,4),0,(0,0,0)))
    assert at_risk(g.chain(g.ids,g.menu,2),0)/g.mass == 3
    assert g.robust(g.ids,g.menu,2,F(0))/g.mass == 1
    assert g.robust(g.ids,g.menu,2,F(2,3))/g.mass == 3
    g.clear()


def test_full_receipt():
    r = receipt()
    assert r['checks'] == 1248 and len(r['rows']) == 24
    assert r['panels']['confirmation']['7']['0'] == ['14639/12288','15161/12288']
