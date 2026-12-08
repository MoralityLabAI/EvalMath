"""Claim-scoped evidence lanes. The caller owns provenance and verifier trust.

No lane authorizes a statistical claim, opens a split or promotes a model.
Finite statements are relative to explicitly supplied response tables.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Callable

from .evaluation_bpd import Probe, minimum_test_collection

SCHEMA = "EvalMath/claim-verdicts/v1"


def record(cid, kind, statement, scope, verdict, next_action, evidence):
    for value in (cid, statement, scope):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("claim id, statement and explicit scope required")
    return dict(id=cid, kind=kind, statement=statement, scope=scope,
                verdict=verdict, next_action=next_action, evidence=evidence)


def teaching_set(cid, statement, scope, rows, selected, claimed_minimum):
    """Check a finite response matrix, separating witness and minimum cost."""
    if type(claimed_minimum) is not int or claimed_minimum < 1:
        raise ValueError("positive claimed minimum required")
    rows = tuple(rows)
    if not rows or any(p.cost != 1 or not p.routed for p in rows):
        raise ValueError("unit-cost, routed probes required")
    by_name = {p.name: p for p in rows}
    if not selected or len(set(selected)) != len(selected) or set(selected) - by_name.keys():
        raise ValueError("selected probes must be distinct registered names")
    optimum = minimum_test_collection(rows)  # validates the complete matrix
    n = len(rows[0].outcomes)
    signatures = {tuple(by_name[name].outcomes[i] for name in selected) for i in range(n)}
    good = (len(signatures) == n and len(selected) == claimed_minimum
            and optimum is not None and optimum[0] == claimed_minimum)
    return record(cid, "finite_teaching_set", statement, scope,
                  "CONSTRUCTIVE_WITNESS_VERIFIED" if good else "CONSTRUCTIVE_WITNESS_FAILED",
                  "preserve_and_reuse" if good else "repair_witness",
                  dict(hypotheses=n, probes=len(rows), selected=list(selected),
                       distinct_signatures=len(signatures), claimed_minimum=claimed_minimum,
                       exact_bank_minimum=None if optimum is None else optimum[0]))


def engineering_replay(cid, statement, scope, expected, replayed):
    """Compare exact, nonempty case-id mappings supplied by a trusted replay adapter.

    This checks equality of records, not independence, authenticity or population accuracy.
    """
    if type(expected) is not dict or not expected or type(replayed) is not dict:
        raise ValueError("nonempty expected record map and replay map required")
    if not all(type(k) is str and k for k in expected | replayed):
        raise ValueError("case IDs must be nonempty strings")
    from .evaluation_frozen_evidence import canonical_bytes
    for v in (*expected.values(), *replayed.values()):
        canonical_bytes(v)
    different = sorted(k for k in expected.keys() & replayed.keys()
                       if canonical_bytes(expected[k]) != canonical_bytes(replayed[k]))
    missing = sorted(expected.keys() - replayed.keys())
    extra = sorted(replayed.keys() - expected.keys())
    good = not (different or missing or extra)
    return record(cid, "engineering_replay", statement, scope,
                  "ENGINEERING_SUCCESS" if good else "REPLAY_MISMATCH",
                  "preserve_and_reuse" if good else "repair_replay",
                  dict(n_expected=len(expected), n_replayed=len(replayed),
                       different=different, missing=missing, extra=extra))


def directional_pilot(cid, statement, scope, spec, planner: Callable):
    """Run the existing preflight, without relaxing or substituting any gate.

    Unsupported means the *observed* positive directional hypothesis lacked a
    positive mean. It is neither population refutation nor equivalence.
    The planner must be the trusted existing implementation, never proposer code.
    """
    result = planner(spec)
    effects = [Fraction(row["paired_effect"]) for row in spec["pilot"]]
    mean = sum(effects, Fraction()) / len(effects)
    decision = result["decision"]
    if decision not in ("REDESIGN_OR_PILOT_ONLY", "READY_FOR_CONFIRMATION"):
        raise ValueError("unexpected preflight decision")
    if mean <= 0:
        verdict, action = "HYPOTHESIS_UNSUPPORTED", "retire_or_redesign_contrast"
    elif decision == "READY_FOR_CONFIRMATION":
        verdict, action = "READY_FOR_CONFIRMATION", "independent_confirmation_review"
    else:
        verdict, action = "PILOT_ONLY", "improve_instrument_or_stop"
    return record(cid, "directional_pilot", statement, scope, verdict, action,
                  dict(observed_mean=str(mean), independent_units=len(effects),
                       preflight_decision=decision, reasons=result["reasons"],
                       equivalence_established=False, population_refuted=False,
                       heldout_sealed=spec["heldout_sealed"]))


def unresolved(cid, statement, scope, *, reported=False):
    if type(reported) is not bool:
        raise ValueError("reported must be bool")
    return record(cid, "unresolved", statement, scope,
                  "REPORTED_UNVERIFIED" if reported else "UNTESTED",
                  "retrieve_and_replay" if reported else "design_test",
                  dict(reported=reported))


def claim_report(experiment_id, claims):
    claims = list(claims)
    if not isinstance(experiment_id, str) or not experiment_id.strip() or not claims:
        raise ValueError("experiment ID and nonempty claims required")
    if len({c["id"] for c in claims}) != len(claims):
        raise ValueError("duplicate claim IDs")
    return dict(schema=SCHEMA, experiment_id=experiment_id, claims=claims,
                authorization="NONE",
                limits="Claim-local evidence only; no statistical confirmation or promotion.")
