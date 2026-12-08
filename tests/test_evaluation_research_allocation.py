from fractions import Fraction as F

import pytest

from spiral_ln.evaluation_research_allocation import (
    Action, Problem, Response, World, action_values, available, branches,
    development_cases, exhaustive_policy_values, initial, myopic_values,
    optimal_actions, ratio_action,
)


@pytest.mark.parametrize("name", list(development_cases()))
def test_independent_oracle(name):
    p=development_cases()[name]
    assert action_values(p)==exhaustive_policy_values(p)


def test_unlock_and_ratio_failure():
    p=development_cases()["unlock_trap"]
    assert action_values(p)=={"stop":F(0),"cheap":F(2),"derive_invariant":F(7)}
    assert ratio_action(p)=="cheap"
    assert myopic_values(p)["derive_invariant"]==-1


def test_scout():
    p=development_cases()["scout_then_choose"]
    assert action_values(p)=={"stop":F(0),"scout":F(5),"left":F(2),"right":F(2)}
    assert ratio_action(p)=="left"


def test_no_double_reward():
    p=development_cases()["duplicate_no_credit"]
    assert action_values(p)["replay_old"]==-1
    assert optimal_actions(action_values(p))==("new_witness",)


def test_closed_gate():
    p=development_cases()["gate_closed"]
    assert "confirm" not in action_values(p)
    assert optimal_actions(action_values(p))==("construct",)


def test_stop_and_tie():
    p=development_cases()
    assert optimal_actions(action_values(p["stop_null"]))==("stop",)
    assert optimal_actions(action_values(p["zero_net_tie"]))==("stop","derive")


def test_counterexample_reward():
    p=development_cases()["negative_result_reuse"]
    assert action_values(p)["counterexample"]==3


def test_relays_same_information():
    p=development_cases()["shared_latent"]
    s=initial(p)
    i,a=available(p,s)[0]
    for _,_,t in branches(p,s,i,a):
        j,b=next((j,b) for j,b in available(p,t) if b.name=="relay")
        children=list(branches(p,t,j,b))
        assert len(children)==1 and children[0][0]==1
        assert children[0][2].support==t.support


def test_input_guard():
    with pytest.raises(ValueError):
        Problem((Action("bad",0),),(World(1,(Response("x"),)),),(),1,F(1))
    with pytest.raises(ValueError):
        Problem((Action("ok",1),),(World(1,(Response("x",("unknown",)),)),),(),1,F(1))
