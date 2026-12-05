from pathlib import Path
import importlib.util
import pytest

from spiral_ln.evaluation_bpd import Probe
from spiral_ln.evaluation_claim_verdicts import claim_report, engineering_replay, teaching_set, unresolved
from spiral_ln.evaluation_claim_lanes_fixture import COMPLETION, RULES, UNITS, fixture_report, probes, state, transition

ROOT = Path(__file__).resolve().parents[1]


def planner():
    s = importlib.util.spec_from_file_location("planner", ROOT/"skills/evalmath-mechinterp-power/scripts/preflight.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m.preflight


def test_sudoku_geometry():
    assert len(RULES) == 38
    assert all(set(COMPLETION[i] for i in unit)==set(range(9)) for unit in UNITS)
    for s in (state(()),state((51,))):
        assert all(v & (1 << d) for v,d in zip(s,COMPLETION))
        for r in RULES:
            d = transition(s,r)
            assert all(not (x & ~v) and not (x & (1 << k)) for x,v,k in zip(d,s,COMPLETION))


def test_two_query_bank_minimum():
    a,b = probes()
    assert len(set(a.outcomes)) == 24
    assert len(set(b.outcomes)) == 8
    assert len(set(zip(a.outcomes,b.outcomes))) == 38


def test_mixed_outcomes_do_not_collapse():
    report = fixture_report(planner())
    assert [c["verdict"] for c in report["claims"]] == [
        "CONSTRUCTIVE_WITNESS_VERIFIED","ENGINEERING_SUCCESS","HYPOTHESIS_UNSUPPORTED",
        "UNTESTED","REPORTED_UNVERIFIED"]
    assert report["authorization"] == "NONE"
    assert report["claims"][2]["evidence"]["preflight_decision"] == "REDESIGN_OR_PILOT_ONLY"
    assert not report["claims"][2]["evidence"]["equivalence_established"]


def test_failed_finite():
    r = teaching_set("x","s","finite",[Probe("a",(0,0))],["a"],1)
    assert r["verdict"] == "CONSTRUCTIVE_WITNESS_FAILED"


def test_wrong_optimum():
    r = teaching_set("x","s","finite",[Probe("a",(0,1)),Probe("b",(1,0))],["a","b"],2)
    assert r["verdict"] == "CONSTRUCTIVE_WITNESS_FAILED"


def test_invalid_selected():
    with pytest.raises(ValueError):
        teaching_set("x","s","finite",probes(),["peer_active","peer_active"],2)


def test_missing_extra_and_type_confusion():
    r = engineering_replay("x","s","fixture",{"a":True,"b":1},{"a":1,"c":1})
    assert r["verdict"] == "REPLAY_MISMATCH"
    assert r["evidence"]["different"] == ["a"]
    assert r["evidence"]["missing"] == ["b"]
    assert r["evidence"]["extra"] == ["c"]


def test_duplicate_ids():
    r = unresolved("x","s","scope")
    with pytest.raises(ValueError):
        claim_report("id",[r,r])
