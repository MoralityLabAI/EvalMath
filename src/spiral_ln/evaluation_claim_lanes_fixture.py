"""Fresh WB-RLT-04-inspired Sudoku fixture; no original neural receipts imported.

Exact 81-cell candidate masks with a compatible completion. No model is run.
"""
from itertools import product

from .evaluation_bpd import Probe
from .evaluation_claim_verdicts import claim_report, directional_pilot, engineering_replay, teaching_set, unresolved

UNITS = (tuple(tuple(9*r+c for c in range(9)) for r in range(9))
         + tuple(tuple(9*r+c for r in range(9)) for c in range(9))
         + tuple(tuple(9*(r+i)+c+j for i in range(3) for j in range(3))
                 for r in range(0, 9, 3) for c in range(0, 9, 3)))
MEMBERS = tuple(tuple(j for j,u in enumerate(UNITS) if i in u) for i in range(81))
RULES = tuple((e,h,m) for e,h,m in product(range(3),range(8),range(2))
              if m == 0 or (e and h))
REFERENCE = (1,7,0)
COMPLETION = tuple((i//9*3+(i//9)//3+i%9)%9 for i in range(81))
OPS = ((5,0),(11,2),(26,2))


def state(fixed):
    s = [511]*81
    for u,d in OPS:
        for i in UNITS[u]:
            if COMPLETION[i] != d:
                s[i] &= ~(1 << d)
    for i in fixed:
        s[i] = 1 << COMPLETION[i]
    return tuple(s)


def transition(s, rule):
    e,h,m = rule
    active = [v.bit_count() > 1 for v in s]
    d = [0]*81
    hidden = [0]*81
    for i,v in enumerate(s):
        if not active[i]:
            continue
        for j,u in enumerate(MEMBERS[i]):
            if e == 1 or (e == 2 and j < 2):
                for k in UNITS[u]:
                    if k != i and s[k].bit_count() == 1:
                        d[i] |= v & s[k]
            if h >> j & 1:
                for k in range(9):
                    if v >> k & 1 and sum(s[z] >> k & 1 for z in UNITS[u]) == 1:
                        hidden[i] |= 1 << k
    if m or not any(d):
        for i,v in enumerate(s):
            if hidden[i].bit_count() == 1:
                d[i] |= v & ~hidden[i]
    return tuple(d)


def probes():
    out = []
    for name, s in (("peer_active",state((51,))),("peer_idle",state(()))):
        # Canonical categorical IDs, equality of full masks rather than count.
        values = [transition(s,r) for r in RULES]
        ids = {v:i for i,v in enumerate(sorted(set(values)))}
        out.append(Probe(name,tuple(ids[v] for v in values)))
    return tuple(out)


def pilot_spec():
    # Illustrative all-zero pilot, not fabricated WB-RLT raw data.
    return dict(schema_version=1, experiment_id="claim-lanes-demo-null",
                independent_unit="synthetic teacher root", alpha="0.05",
                scientific_min_effect="0.08", target_effect="0.15",
                measurement_resolution="1/162", sham_quantile="0.95",
                sham_confidence="0.95", planned_comparisons=1,
                confirm_units_planned=128, pilot_from_development_only=True,
                heldout_sealed=False, units_independent=True,
                pilot=[dict(unit_id=str(i),paired_effect="0",sham_effects=["0"]) for i in range(4)])


def fixture_report(planner):
    p = probes()
    ref = RULES.index(REFERENCE)
    expected = {"active":list(transition(state((51,)),REFERENCE)),
                "idle":list(transition(state(()),REFERENCE))}
    # Independently recover the unique rule from both signatures.
    signature = tuple(a.outcomes[ref] for a in p)
    fits = [r for i,r in enumerate(RULES) if tuple(a.outcomes[i] for a in p)==signature]
    if len(fits) != 1:
        raise AssertionError("teaching set failed")
    observed = {"active":list(transition(state((51,)),fits[0])),
                "idle":list(transition(state(()),fits[0]))}
    return claim_report("WB-RLT-04-inspired-claim-lanes", [
        teaching_set("finite", "Two probes are minimum in this bank for identifying 38 rules.",
                     "Two specified Sudoku candidate masks, 38 canonical deterministic rules; bank-relative minimum.",
                     p, ["peer_active","peer_idle"], 2),
        engineering_replay("replay","Recovered symbolic rule replays both deletion masks.",
                           "Synthetic finite table only; no trained checkpoint.",expected,observed),
        directional_pilot("weighted","Positive directional acquisition improvement.",
                          "Illustrative four-root zero-effect pilot, not WB-RLT raw observations.",
                          pilot_spec(),planner),
        unresolved("native","BPD improves native TRM extraction.","Native model with matched information budget."),
        unresolved("original","Original WB-RLT-04B checkpoint agreement.",
                   "Prior reported 4-checkpoint and 320-mask result; original raw archive not available here.",reported=True)
    ])
