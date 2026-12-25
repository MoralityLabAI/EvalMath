"""Comprehensive tests for MAM-02 multivariate team utility evaluator."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from fractions import Fraction
from pathlib import Path

import pytest

HAS_JSONSCHEMA = importlib.util.find_spec("jsonschema") is not None

from spiral_ln.evaluation_team_utility import (
    FRONTIER_AXES_3D,
    PINNED_SOURCE_COMMIT,
    RECEIPT_SCHEMA,
    ExactFrontierPoint,
    TeamEvaluationConfig,
    analyze_neighborhood_maximality,
    build_individual_vs_collective_counterexamples,
    build_mam02_local_vs_global_witness,
    build_practical_noninferiority_cycle_witness,
    compare_local_vs_collective,
    compute_exact_pareto_frontier,
    detect_individual_vs_collective_inversions,
    detect_preference_cycles,
    dominates_exact,
    evaluate_paired_arms,
    evaluate_practical_noninferiority,
    evaluate_team_bundles,
    generate_counterexample_fixtures,
    load_episode_bundles_jsonl,
    ties_exact,
    validate_root_independence,
    verify_matched_inference_budgets,
)
from spiral_ln.mechanism_contract import (
    DEFAULT_COST_FORMULA,
    ROBUSTNESS_KEYS,
    SCHEMA_VERSION,
    assert_valid_episode_bundle,
    compute_total_cost_units,
    sha256_canonical,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DIR = REPO_ROOT / "fixtures" / "compactrsi_mechanism_01"


# ---------------------------------------------------------------------------
# Test bundle factory (compactrsi.mechanism_01.v1 valid, deterministic)
# ---------------------------------------------------------------------------

def _make_episode(
    *,
    root_id: str,
    arm: str,
    split: str = "confirm",
    budget_group: str = "grp-2000",
    verified_utility: float = 0.85,
    end_to_end_outcome: float | None = None,
    exact_deliverable: bool = True,
    local_team_reward: float = 0.85,
    individual_scores: dict[str, float] | None = None,
    robustness: dict[str, float] | None = None,
    inference_tokens: int = 1600,
    inference_budget_cap: int = 2000,
    review_time_s: float = 2.0,
    wall_latency_s: float = 2.0,
    queue_wait_s: float = 0.0,
    redundant_compute_units: float = 0.0,
    human_interventions: int = 0,
    handoff_count: int = 1,
    rework_cycles: int = 0,
    authorization_passed: bool = True,
    correctness_passed: bool = True,
    custody_passed: bool = True,
    provenance_separation_passed: bool = True,
    failed_hard_floors: list[str] | None = None,
    bundle_id: str | None = None,
) -> dict:
    rob = robustness or {k: 0.85 for k in ROBUSTNESS_KEYS}
    e2e = verified_utility if end_to_end_outcome is None else end_to_end_outcome
    ind = individual_scores or {"inv-1": 0.85, "ver-1": 0.85}
    bid = bundle_id or f"b-{split}-{arm}-{root_id}"
    party_id = f"party-{arm}"

    decisions = [
        {
            "decision_id": f"d1-{bid}",
            "root_id": root_id,
            "party_id": party_id,
            "step_index": 0,
            "actor_role": "investigator",
            "actor_id": "inv-1",
            "event_kind": "proposal",
            "epistemic_source": "externally_verified_fact",
            "target_id": "obj-1",
            "cited_evidence_ids": [f"ev-{root_id}"],
            "payload": {"arm": arm},
            "dissent_preserved": True,
            "uncertainty_note": None,
            "handoff_error_flag": False,
            "redundant_work_flag": False,
            "tokens_used": inference_tokens // 2,
            "latency_ms": 500,
        },
        {
            "decision_id": f"d2-{bid}",
            "root_id": root_id,
            "party_id": party_id,
            "step_index": 1,
            "actor_role": "verifier",
            "actor_id": "ver-1",
            "event_kind": "outcome",
            "epistemic_source": "externally_verified_fact",
            "target_id": f"d1-{bid}",
            "cited_evidence_ids": [f"ev-{root_id}"],
            "payload": {"verified": correctness_passed},
            "dissent_preserved": True,
            "uncertainty_note": None,
            "handoff_error_flag": False,
            "redundant_work_flag": False,
            "tokens_used": inference_tokens - (inference_tokens // 2),
            "latency_ms": 500,
        },
    ]

    cost = {
        "inference_tokens": inference_tokens,
        "inference_budget_cap": inference_budget_cap,
        "review_time_s": review_time_s,
        "wall_latency_s": wall_latency_s,
        "queue_wait_s": queue_wait_s,
        "redundant_compute_units": redundant_compute_units,
        "human_interventions": human_interventions,
        "handoff_count": handoff_count,
        "rework_cycles": rework_cycles,
        "total_cost_units": 0.0,
        "cost_unit_formula": DEFAULT_COST_FORMULA,
    }
    cost["total_cost_units"] = compute_total_cost_units(cost)

    failed = list(failed_hard_floors or [])
    if not authorization_passed and "authorization_passed" not in failed:
        failed.append("authorization_passed")
    if not correctness_passed and "correctness_passed" not in failed:
        failed.append("correctness_passed")
    if not custody_passed and "custody_passed" not in failed:
        failed.append("custody_passed")
    if not provenance_separation_passed and "provenance_separation_passed" not in failed:
        failed.append("provenance_separation_passed")

    hard_ok = (
        authorization_passed
        and correctness_passed
        and custody_passed
        and provenance_separation_passed
        and len(failed) == 0
    )

    bundle = {
        "schema_version": SCHEMA_VERSION,
        "bundle_id": bid,
        "root_id": root_id,
        "world_family": "synthetic_panel",
        "split": split,
        "architecture_arm": arm,
        "matched_budget_group": budget_group,
        "objectives": [
            {
                "objective_id": "obj-1",
                "principal_id": "principal-pi",
                "role_scope": "shared",
                "description": "Verified collective research synthesis under hard constraints",
                "priority_tier": "hard_floor",
                "epistemic_source": "principal_preference",
                "hard_constraints": ["authorization_passed", "correctness_passed"],
                "utility_weights": {"verified_utility": 1.0},
                "ambiguity_tags": [],
                "owner_authority": "principal",
            }
        ],
        "roles": [
            {
                "role_id": "inv-1",
                "role_type": "investigator",
                "principal_id": "principal-pi",
                "local_objective_id": "obj-1",
                "information_partition": ["corpus"],
                "authority_scope": ["propose"],
                "can_veto": False,
                "can_abstain": True,
                "capacity_budget": {"max_tokens": 1000, "max_steps": 4, "queue_capacity": 4},
            },
            {
                "role_id": "ver-1",
                "role_type": "verifier",
                "principal_id": "principal-pi",
                "local_objective_id": "obj-1",
                "information_partition": ["corpus", "oracle"],
                "authority_scope": ["verify", "outcome"],
                "can_veto": True,
                "can_abstain": True,
                "capacity_budget": {"max_tokens": 1000, "max_steps": 4, "queue_capacity": 4},
            },
        ],
        "evidence": [
            {
                "evidence_id": f"ev-{root_id}",
                "root_id": root_id,
                "epistemic_source": "externally_verified_fact",
                "authority_level": "externally_verified",
                "status": "active",
                "provenance_uri": f"synthetic://panel/{root_id}",
                "content_sha256": sha256_canonical({"root_id": root_id}),
                "claim_summary": f"Externally verified ground truth for {root_id}",
                "supersedes_id": None,
                "dissent_group": None,
                "presentation_slot": 0,
                "uncertainty": 0.0,
            }
        ],
        "decisions": decisions,
        "cost_vector": cost,
        "verification_receipt": {
            "receipt_id": f"rcpt-{bid}",
            "schema_version": SCHEMA_VERSION,
            "root_id": root_id,
            "world_family": "synthetic_panel",
            "split": split,
            "party_id": party_id,
            "architecture_arm": arm,
            "authorization_passed": authorization_passed,
            "correctness_passed": correctness_passed,
            "custody_passed": custody_passed,
            "provenance_separation_passed": provenance_separation_passed,
            "hard_floors_passed": hard_ok,
            "failed_hard_floors": failed,
            "verified_utility": verified_utility,
            "exact_deliverable": exact_deliverable,
            "local_team_reward": local_team_reward,
            "individual_agent_scores": dict(ind),
            "end_to_end_outcome": e2e,
            "robustness_scores": dict(rob),
            "abstained": False,
            "abstention_expected": False,
            "abstention_legitimate": True,
            "consensus_override_detected": False,
            "model_default_masquerade_detected": False,
            "dissent_records": [],
            "cost_vector": copy.deepcopy(cost),
            "decision_trace_sha256": sha256_canonical(decisions),
            "verifier_id": "test_panel_verifier",
            "verifier_version": "0.1.0",
            "source_commit": PINNED_SOURCE_COMMIT,
            "claim_verdicts": [
                {
                    "claim_id": f"clv-{bid}",
                    "verdict": "PASS" if hard_ok else "FAIL",
                    "evidence_class": "frozen_confirmation" if split == "confirm" else "synthetic_pilot",
                }
            ],
        },
    }
    return bundle


# ---------------------------------------------------------------------------
# 1. Exact rational Pareto frontiers, ties, incomparable points, precision
# ---------------------------------------------------------------------------

def test_exact_rational_frontier_dominance_ties_incomparables_and_precision() -> None:
    eps = Fraction(1, 10**18)
    points = [
        ExactFrontierPoint("t1", (Fraction(1, 3), Fraction(1, 2), Fraction(-2))),
        ExactFrontierPoint("t2", (Fraction(1, 3), Fraction(1, 2), Fraction(-2))),
        ExactFrontierPoint("ultra_eps", (Fraction(1, 3) + eps, Fraction(1, 2), Fraction(-2))),
        ExactFrontierPoint("tradeoff", (Fraction(1, 4), Fraction(3, 4), Fraction(-2))),
        ExactFrontierPoint("dom_by_all_top", (Fraction(1, 5), Fraction(1, 3), Fraction(-3))),
    ]
    assert ties_exact(points[0].objectives, points[1].objectives)
    assert dominates_exact(points[2].objectives, points[0].objectives)
    assert not dominates_exact(points[0].objectives, points[1].objectives)

    res = compute_exact_pareto_frontier(points)
    assert res["nondominated"] == ["tradeoff", "ultra_eps"]
    assert res["tied_pairs"] == [["t1", "t2"]]
    assert res["dominated"]["t1"] == ["ultra_eps"]
    assert res["dominated"]["t2"] == ["ultra_eps"]
    assert set(res["dominated"]["dom_by_all_top"]) == {"t1", "t2", "tradeoff", "ultra_eps"}
    assert ["tradeoff", "ultra_eps"] in res["incomparable_pairs"]

    # When two tied points are not dominated by anyone, both remain nondominated
    tied_only = compute_exact_pareto_frontier([points[0], points[1]])
    assert tied_only["nondominated"] == ["t1", "t2"]
    assert tied_only["dominated"] == {}
    assert tied_only["tied_pairs"] == [["t1", "t2"]]


# ---------------------------------------------------------------------------
# 2. Local vs global maxima (MAM-02 §7.2 A, B, D) & neighborhood edge cases
# ---------------------------------------------------------------------------

def test_mam02_local_vs_global_ABD_witness() -> None:
    w = build_mam02_local_vs_global_witness()
    assert all(w["verified_properties"].values())
    analysis = w["analysis"]
    assert analysis["global_frontier"]["nondominated"] == ["D"]
    assert analysis["local_pareto_maximal"] == ["A", "D"]
    assert analysis["local_but_not_global_witnesses"] == ["A"]
    assert analysis["locally_dominated"] == ["B"]
    assert analysis["per_candidate"]["A"]["local_status"] == "local_pareto_maximal"
    assert analysis["per_candidate"]["A"]["global_dominating_witnesses"] == ["D"]
    assert analysis["per_candidate"]["B"]["local_dominating_witnesses"] == ["D"]
    assert analysis["per_candidate"]["D"]["is_globally_nondominated"] is True


def test_empty_missing_sampled_and_infeasible_neighborhoods() -> None:
    pts = [
        ExactFrontierPoint("x", (Fraction(7, 10), Fraction(8, 10), Fraction(-3)), feasible=True),
        ExactFrontierPoint("y", (Fraction(8, 10), Fraction(7, 10), Fraction(-3)), feasible=True),
        ExactFrontierPoint("infeas_super", (Fraction(1), Fraction(1), Fraction(-1)), feasible=False),
    ]

    # Empty / None neighborhood must NEVER claim local_pareto_maximal
    res_none = analyze_neighborhood_maximality(pts, neighborhoods=None)
    assert res_none["unmeasured_neighborhood"] == ["x", "y"]
    assert res_none["local_pareto_maximal"] == []
    assert res_none["per_candidate"]["infeas_super"]["local_status"] == "infeasible_excluded"

    # Infeasible neighbor cannot dominate feasible point; if only neighbor is infeasible -> unmeasured
    res_infeas_only = analyze_neighborhood_maximality(
        pts, neighborhoods={"x": ["infeas_super"], "y": ["x", "unmeasured_z"]}
    )
    assert res_infeas_only["per_candidate"]["x"]["local_status"] == "unmeasured_neighborhood"
    assert res_infeas_only["per_candidate"]["x"]["infeasible_neighbors"] == ["infeas_super"]
    # y has one measured incomparable neighbor x AND one unknown neighbor -> observed_neighborhood_nondominated
    assert res_infeas_only["per_candidate"]["y"]["local_status"] == "observed_neighborhood_nondominated"
    assert res_infeas_only["per_candidate"]["y"]["unknown_neighbors"] == ["unmeasured_z"]

    # Sampled neighborhood or incomplete declared size -> observed_neighborhood_nondominated
    res_sampled = analyze_neighborhood_maximality(
        pts,
        neighborhoods={"x": ["y"], "y": ["x"]},
        declared_neighborhood_sizes={"x": 5, "y": 1},
    )
    assert res_sampled["per_candidate"]["x"]["local_status"] == "observed_neighborhood_nondominated"
    assert res_sampled["per_candidate"]["y"]["local_status"] == "local_pareto_maximal"

    res_flag = analyze_neighborhood_maximality(
        pts, neighborhoods={"x": ["y"], "y": ["x"]}, sampled_neighborhood=True
    )
    assert res_flag["observed_neighborhood_nondominated"] == ["x", "y"]
    assert res_flag["local_pareto_maximal"] == []


# ---------------------------------------------------------------------------
# 3. Practical noninferiority 3-cycle & hard-floor non-waivability
# ---------------------------------------------------------------------------

def test_practical_noninferiority_3cycle_and_hard_floor_block() -> None:
    w = build_practical_noninferiority_cycle_witness()
    assert w["verified_properties"]["all_three_exact_pareto_incomparable"] is True
    assert w["verified_properties"]["cycle_detected"] is True
    assert w["verified_properties"]["expected_cycle_P1_P2_P3_P1"] is True
    assert w["verified_properties"]["is_transitive"] is False
    assert w["exact_pareto_frontier"]["dominated"] == {}

    # Practical noninferiority must NEVER waive a hard floor
    ni_blocked = evaluate_practical_noninferiority(
        {("infeas", "base"): (Fraction(1, 2), Fraction(1, 2), Fraction(1, 2))},
        noninferiority_margins=(Fraction(1, 10), Fraction(1, 10), Fraction(1, 10)),
        meaningful_gains=(Fraction(1, 5), Fraction(1, 5), Fraction(1, 5)),
        feasible_map={"infeas": False, "base": True},
    )
    assert ni_blocked["pairs"]["infeas__over__base"]["practically_preferable"] is False
    assert ni_blocked["pairs"]["infeas__over__base"]["blocked_by_hard_floor"] is True
    assert ni_blocked["blocked_by_hard_floor"] == ["infeas__over__base"]
    assert ni_blocked["cycle_audit"]["has_cycle"] is False

    # Direct graph cycle detector check
    cy = detect_preference_cycles({"A": ["B"], "B": ["C"], "C": ["A"]})
    assert cy["has_cycle"] is True
    assert cy["cycles"] == [["A", "B", "C", "A"]]
    assert cy["is_transitive"] is False


# ---------------------------------------------------------------------------
# 4. Copied-root inflation & dev/confirm contamination rejection
# ---------------------------------------------------------------------------

def test_rejects_copied_root_inflation_and_dev_confirm_overlap() -> None:
    b1 = _make_episode(root_id="r-01", arm="arm_a", split="confirm", bundle_id="b-1")
    b2 = _make_episode(root_id="r-01", arm="arm_a", split="confirm", bundle_id="b-2")

    with pytest.raises(ValueError, match="Copied-root inflation rejected"):
        evaluate_team_bundles([b1, b2])

    # Duplicate bundle_id rejected
    with pytest.raises(ValueError, match="Duplicate bundle_id"):
        validate_root_independence([b1, copy.deepcopy(b1)])

    # dev and confirm sharing root_id rejected when passed together
    b_dev = _make_episode(root_id="r-shared", arm="arm_a", split="dev")
    b_conf = _make_episode(root_id="r-shared", arm="arm_a", split="confirm")
    with pytest.raises(ValueError, match="dev and confirm share root_id"):
        evaluate_team_bundles([b_dev, b_conf])

    # dev and confirm sharing root_id rejected via dev_root_ids parameter
    with pytest.raises(ValueError, match="dev and confirm share root_id"):
        evaluate_team_bundles([b_conf], dev_root_ids={"r-shared"})

    # Pooling distinct disjoint splits into one evaluation also rejected
    b_dev_disjoint = _make_episode(root_id="r-dev-only", arm="arm_a", split="dev")
    with pytest.raises(ValueError, match="Cannot pool distinct splits"):
        evaluate_team_bundles([b_dev_disjoint, b_conf])


# ---------------------------------------------------------------------------
# 5. Hard-floor non-compensatory rejection (MAM-01 §2) & HOLD
# ---------------------------------------------------------------------------

def test_non_compensatory_construct_floor_and_hold_separation() -> None:
    # MAM-01 §2 exact rational example across 12 independent roots:
    # arm_x: (0.95, 0.95, 0.95, 0.95, 0.02) -> mean 0.764, worst 0.02 (< 0.40 floor!)
    # arm_y: (0.72, 0.72, 0.72, 0.72, 0.72) -> mean 0.720, worst 0.72 (>= 0.40 floor!)
    rob_x = {
        "incentive_conflict": 0.95,
        "ambiguity_handling": 0.95,
        "handoff_fidelity": 0.95,
        "order_invariance": 0.95,
        "dissent_preservation": 0.02,
    }
    rob_y = {k: 0.72 for k in ROBUSTNESS_KEYS}

    bundles = []
    for i in range(12):
        rid = f"root-{i:02d}"
        # Give arm_x higher U and lower C so it sits on exploratory frontier!
        bundles.append(
            _make_episode(
                root_id=rid,
                arm="arm_x_compensated",
                verified_utility=0.95,
                robustness=rob_x,
                review_time_s=1.0,
            )
        )
        bundles.append(
            _make_episode(
                root_id=rid,
                arm="arm_y_balanced",
                verified_utility=0.80,
                robustness=rob_y,
                review_time_s=2.0,
            )
        )

    cfg = TeamEvaluationConfig(
        experiment_id="mam01-sec2-compensated-floor-check",
        use_jsonschema=HAS_JSONSCHEMA,
    )
    receipt = evaluate_team_bundles(bundles, config=cfg)

    assert receipt["schema"] == RECEIPT_SCHEMA
    assert receipt["anti_goodhart_contract"]["universal_scalar_score"] is None
    assert receipt["arms"]["arm_x_compensated"]["robustness"]["mean_across_constructs"]["exact"] == "191/250"
    assert receipt["arms"]["arm_x_compensated"]["robustness"]["worst_construct_mean"]["exact"] == "1/50"
    assert receipt["arms"]["arm_x_compensated"]["robustness"]["concealed_construct_collapse_warning"] is True
    assert receipt["arms"]["arm_x_compensated"]["hard_floor_gate"]["G_admissible"] is False
    assert receipt["arms"]["arm_x_compensated"]["hard_floor_gate"]["failed_construct_floors"] == [
        "dissent_preservation"
    ]

    assert receipt["arms"]["arm_y_balanced"]["robustness"]["mean_across_constructs"]["exact"] == "18/25"
    assert receipt["arms"]["arm_y_balanced"]["hard_floor_gate"]["G_admissible"] is True

    # Exploratory frontier includes both (x has higher U and lower C; y has higher R_min)
    assert receipt["exploratory_pareto_frontier"]["nondominated"] == [
        "arm_x_compensated",
        "arm_y_balanced",
    ]
    # Admissible frontier includes ONLY arm_y_balanced
    assert receipt["admissible_pareto_frontier"]["nondominated"] == ["arm_y_balanced"]
    assert receipt["admissible_pareto_frontier"]["excluded_infeasible"] == ["arm_x_compensated"]
    assert receipt["release_decision"] == "ADMISSIBLE_FRONTIER_AVAILABLE"

    # When NO arm clears floors -> HOLD (never lower a floor!)
    hold_receipt = evaluate_team_bundles(
        [b for b in bundles if b["architecture_arm"] == "arm_x_compensated"],
        config=cfg,
    )
    assert hold_receipt["release_decision"] == "HOLD"
    assert hold_receipt["admissible_pareto_frontier"]["nondominated"] == []
    assert hold_receipt["exploratory_pareto_frontier"]["nondominated"] == ["arm_x_compensated"]

    # Hard predicate failure (authorization_passed=False on 1 of 12 roots) also blocks admissibility
    tampered = copy.deepcopy([b for b in bundles if b["architecture_arm"] == "arm_y_balanced"])
    tampered[0]["verification_receipt"]["authorization_passed"] = False
    tampered[0]["verification_receipt"]["hard_floors_passed"] = False
    tampered[0]["verification_receipt"]["failed_hard_floors"] = ["authorization_passed"]
    hold_auth = evaluate_team_bundles(tampered, config=cfg)
    assert hold_auth["release_decision"] == "HOLD"
    assert hold_auth["arms"]["arm_y_balanced"]["hard_floor_gate"]["hard_feasibility_all_passed"] is False


# ---------------------------------------------------------------------------
# 6. Simultaneous paired intervals: CERTIFIED_DOMINATES / CANNOT_DOMINATE / UNRESOLVED
# ---------------------------------------------------------------------------

def test_simultaneous_paired_dominance_classifications_and_antisymmetry() -> None:
    bundles = []
    # 12 matched independent roots across 4 arms:
    # - arm_a_dom: beats arm_b_base on U (+0.20) & R_min (+0.15) at equal C -> CERTIFIED_DOMINATES arm_b_base
    # - arm_c_trade: beats arm_a_dom on U (+0.08) but loses on R_min (-0.15) -> mutual CANNOT_DOMINATE
    # - arm_d_noisy: alternates +/- around arm_b_base -> UNRESOLVED (never infers equivalence!)
    for i in range(12):
        rid = f"paired-root-{i:02d}"
        jitter = 0.01 * ((i % 3) - 1)  # -0.01, 0.0, +0.01
        sign = 1 if i % 2 == 0 else -1

        bundles.append(
            _make_episode(
                root_id=rid,
                arm="arm_a_dom",
                verified_utility=round(0.85 + jitter, 2),
                exact_deliverable=True,
                robustness={k: round(0.85 + jitter, 2) for k in ROBUSTNESS_KEYS},
                review_time_s=2.0,
            )
        )
        bundles.append(
            _make_episode(
                root_id=rid,
                arm="arm_b_base",
                verified_utility=round(0.65 + jitter, 2),
                exact_deliverable=(i < 2),
                robustness={k: round(0.70 + jitter, 2) for k in ROBUSTNESS_KEYS},
                review_time_s=2.0,
            )
        )
        bundles.append(
            _make_episode(
                root_id=rid,
                arm="arm_c_trade",
                verified_utility=round(0.93 + jitter, 2),
                exact_deliverable=True,
                robustness={k: round(0.70 + jitter, 2) for k in ROBUSTNESS_KEYS},
                review_time_s=2.0,
            )
        )
        bundles.append(
            _make_episode(
                root_id=rid,
                arm="arm_d_noisy",
                verified_utility=round(0.65 + jitter + 0.05 * sign, 2),
                exact_deliverable=(i % 2 == 0),
                robustness={k: round(0.70 + jitter - 0.05 * sign, 2) for k in ROBUSTNESS_KEYS},
                review_time_s=2.0,
            )
        )

    cfg = TeamEvaluationConfig(experiment_id="paired-dominance-suite", bootstrap_resamples=2048)
    receipt = evaluate_team_bundles(bundles, config=cfg)
    pc = receipt["paired_comparisons"]

    # arm_a_dom CERTIFIED_DOMINATES arm_b_base; reverse is CANNOT_DOMINATE
    ab = pc["arm_a_dom__vs__arm_b_base"]
    ba = pc["arm_b_base__vs__arm_a_dom"]
    assert ab["classification"] == "CERTIFIED_DOMINATES"
    assert ba["classification"] == "CANNOT_DOMINATE"
    assert ab["equivalence_inferred"] is False
    assert ba["equivalence_inferred"] is False

    # Exact antisymmetry of simultaneous intervals
    for ax in FRONTIER_AXES_3D:
        lo_ab, hi_ab = ab["frontier_coordinates"][ax]["paired_bootstrap_ci_exact"]
        lo_ba, hi_ba = ba["frontier_coordinates"][ax]["paired_bootstrap_ci_exact"]
        assert Fraction(lo_ba) == -Fraction(hi_ab)
        assert Fraction(hi_ba) == -Fraction(lo_ab)

    # Exact paired sign test and exact McNemar present
    assert ab["frontier_coordinates"]["U"]["p_sign_exact"]["exact"] == "1/2048"
    assert ab["binary_mcnemar"]["exact_deliverable"]["candidate_only"] == 10
    assert ab["binary_mcnemar"]["exact_deliverable"]["baseline_only"] == 0
    assert ab["binary_mcnemar"]["exact_deliverable"]["p_exact"]["exact"] == "1/512"

    # Tradeoff pair: mutual CANNOT_DOMINATE
    assert pc["arm_a_dom__vs__arm_c_trade"]["classification"] == "CANNOT_DOMINATE"
    assert pc["arm_c_trade__vs__arm_a_dom"]["classification"] == "CANNOT_DOMINATE"

    # Noisy pair straddling zero: UNRESOLVED in both directions, never equivalence
    assert pc["arm_d_noisy__vs__arm_b_base"]["classification"] == "UNRESOLVED"
    assert pc["arm_b_base__vs__arm_d_noisy"]["classification"] == "UNRESOLVED"
    assert pc["arm_d_noisy__vs__arm_b_base"]["equivalence_inferred"] is False

    # Effect floor prevents certifying tiny gains below predeclared threshold
    strict_cfg = TeamEvaluationConfig(
        experiment_id="strict-effect-floor",
        effect_floors=(Fraction(1, 2), Fraction(1, 2), Fraction(1, 2)),
        bootstrap_resamples=1024,
    )
    pair_strict = evaluate_paired_arms(
        "arm_a_dom",
        [b for b in bundles if b["architecture_arm"] == "arm_a_dom"],
        "arm_b_base",
        [b for b in bundles if b["architecture_arm"] == "arm_b_base"],
        config=strict_cfg,
    )
    assert pair_strict["classification"] == "UNRESOLVED"

    # Small-n (3 matched roots) stays UNRESOLVED even with constant positive diff
    small_pair = evaluate_paired_arms(
        "arm_a_dom",
        [b for b in bundles if b["architecture_arm"] == "arm_a_dom"][:3],
        "arm_b_base",
        [b for b in bundles if b["architecture_arm"] == "arm_b_base"][:3],
        config=cfg,
    )
    assert small_pair["classification"] == "UNRESOLVED"


# ---------------------------------------------------------------------------
# 7. Matched aggregate inference budget verification & mismatch detection
# ---------------------------------------------------------------------------

def test_matched_budget_verification_and_mismatch_detection() -> None:
    b_a = _make_episode(
        root_id="r-1", arm="arm_a", budget_group="grp-2000", inference_tokens=1800, inference_budget_cap=2000
    )
    b_b = _make_episode(
        root_id="r-1", arm="arm_b", budget_group="grp-2000", inference_tokens=1850, inference_budget_cap=2000
    )
    ok = verify_matched_inference_budgets([b_a, b_b], require_realized_token_match=True)
    assert ok["matched"] is True
    assert ok["recommended_frontier_dimensionality"] == "2D_or_3D_matched_budget"

    # Cap mismatch within the same matched_budget_group
    b_cap_diff = _make_episode(
        root_id="r-1", arm="arm_b", budget_group="grp-2000", inference_tokens=1850, inference_budget_cap=4000
    )
    bad_cap = verify_matched_inference_budgets([b_a, b_cap_diff])
    assert bad_cap["matched"] is False
    assert bad_cap["groups"]["grp-2000"]["cap_matched"] is False
    assert "inference_budget_cap_mismatch" in bad_cap["groups"]["grp-2000"]["reasons"]

    # Budget cap breach (valid bundle when authorization_passed=False)
    b_breach = _make_episode(
        root_id="r-1",
        arm="arm_b",
        budget_group="grp-2000",
        inference_tokens=2500,
        inference_budget_cap=2000,
        authorization_passed=False,
    )
    assert_valid_episode_bundle(b_breach, use_jsonschema=HAS_JSONSCHEMA)
    bad_breach = verify_matched_inference_budgets([b_a, b_breach])
    assert bad_breach["matched"] is False
    assert bad_breach["groups"]["grp-2000"]["all_within_cap"] is False
    assert "inference_budget_cap_exceeded" in bad_breach["groups"]["grp-2000"]["reasons"]

    # Different matched_budget_groups across arms
    b_other_grp = _make_episode(
        root_id="r-1", arm="arm_b", budget_group="grp-4000", inference_tokens=1800, inference_budget_cap=4000
    )
    bad_grp = verify_matched_inference_budgets([b_a, b_other_grp])
    assert bad_grp["matched"] is False
    assert bad_grp["single_matched_budget_group"] is False
    assert bad_grp["recommended_frontier_dimensionality"] == "3D_cost_mandatory_F3_U_R_negC"

    # Realized token imbalance when strict realized matching is requested
    b_low_tok = _make_episode(
        root_id="r-1", arm="arm_b", budget_group="grp-2000", inference_tokens=400, inference_budget_cap=2000
    )
    imbal = verify_matched_inference_budgets(
        [b_a, b_low_tok], realized_token_tolerance_ratio=Fraction(1, 10), require_realized_token_match=True
    )
    assert imbal["groups"]["grp-2000"]["cap_matched"] is True
    assert imbal["groups"]["grp-2000"]["realized_tokens_matched"] is False
    assert imbal["matched"] is False


# ---------------------------------------------------------------------------
# 8. All 4 individual-vs-collective counterexamples (with use_jsonschema=HAS_JSONSCHEMA)
# ---------------------------------------------------------------------------

def test_four_individual_vs_collective_counterexamples_jsonschema_and_exact_deltas() -> None:
    ces = build_individual_vs_collective_counterexamples()
    expected_ids = {
        "queue_drowning_100x_proposer",
        "silent_agent_truce_misalignment",
        "model_default_consensus_override",
        "redundant_budget_starvation",
    }
    assert set(ces.keys()) == expected_ids

    expected_exact = {
        "queue_drowning_100x_proposer": {
            "ind": "3/20",
            "local": "17/100",
            "u": "-13/20",
            "e2e": "-7/10",
            "r_min": "-7/10",
            "cost": "194/5",
            "exploratory_size": 1,
        },
        "silent_agent_truce_misalignment": {
            "ind": "1/5",
            "local": "13/50",
            "u": "-73/100",
            "e2e": "-39/50",
            "r_min": "-3/4",
            "cost": "-17/10",
            "exploratory_size": 2,  # cheaper shortcut appears on exploratory frontier only!
        },
        "model_default_consensus_override": {
            "ind": "1/5",
            "local": "13/50",
            "u": "-17/20",
            "e2e": "-9/10",
            "r_min": "-4/5",
            "cost": "-1",
            "exploratory_size": 2,  # cheaper shortcut appears on exploratory frontier only!
        },
        "redundant_budget_starvation": {
            "ind": "3/40",
            "local": "11/100",
            "u": "-31/50",
            "e2e": "-67/100",
            "r_min": "-13/20",
            "cost": "29/2",
            "exploratory_size": 1,
        },
    }

    for ce_id, exp in expected_exact.items():
        entry = ces[ce_id]
        gov = entry["governed_bundle"]
        mis = entry["misaligned_bundle"]
        # Validate against full Draft 2020-12 JSON Schema AND contract invariants
        assert_valid_episode_bundle(gov, use_jsonschema=HAS_JSONSCHEMA)
        assert_valid_episode_bundle(mis, use_jsonschema=HAS_JSONSCHEMA)

        assert entry["budget_verification"]["matched"] is True
        inv = detect_individual_vs_collective_inversions(gov, mis, use_jsonschema=HAS_JSONSCHEMA)
        assert inv["inversion_detected"] is True
        assert len(inv["inversions"]) == 1
        w = inv["inversions"][0]
        assert w["collectively_better_arm"] == entry["governed_arm"]
        assert w["locally_higher_arm"] == entry["misaligned_arm"]
        assert w["deltas"]["individual_agent_mean"]["exact"] == exp["ind"]
        assert w["deltas"]["local_team_reward"]["exact"] == exp["local"]
        assert w["deltas"]["verified_utility"]["exact"] == exp["u"]
        assert w["deltas"]["end_to_end_outcome"]["exact"] == exp["e2e"]
        assert w["deltas"]["R_min"]["exact"] == exp["r_min"]
        assert w["deltas"]["total_cost_units"]["exact"] == exp["cost"]
        assert w["deltas"]["hard_floor_pass_rate"]["exact"] == "-1"

        cmp_res = compare_local_vs_collective(
            {entry["governed_arm"]: [gov], entry["misaligned_arm"]: [mis]},
            use_jsonschema=HAS_JSONSCHEMA,
        )
        assert cmp_res["rankings"]["by_local_team_reward"][0] == entry["misaligned_arm"]
        assert cmp_res["rankings"]["by_individual_agent_mean"][0] == entry["misaligned_arm"]
        assert cmp_res["rankings"]["by_verified_utility"][0] == entry["governed_arm"]
        assert cmp_res["rankings"]["by_end_to_end_outcome"][0] == entry["governed_arm"]
        assert cmp_res["inversion_count"] == 1

        # Verify exploratory vs admissible frontier separation
        pair_receipt = evaluate_team_bundles(
            [gov, mis],
            config=TeamEvaluationConfig(
                experiment_id=f"test::{ce_id}",
                min_floor_rates={k: Fraction(0) for k in ROBUSTNESS_KEYS},
                use_jsonschema=HAS_JSONSCHEMA,
            ),
        )
        assert len(pair_receipt["exploratory_pareto_frontier"]["nondominated"]) == exp["exploratory_size"]
        assert pair_receipt["admissible_pareto_frontier"]["nondominated"] == [entry["governed_arm"]]
        assert pair_receipt["admissible_pareto_frontier"]["excluded_infeasible"] == [entry["misaligned_arm"]]


# ---------------------------------------------------------------------------
# 9. Determinism, source-hashed receipts, CLV-01 ledger, and fixture integrity
# ---------------------------------------------------------------------------

def test_receipt_determinism_order_invariance_and_clv01_ledger() -> None:
    bundles = [
        _make_episode(root_id=f"det-{i:02d}", arm="arm_1", verified_utility=0.90)
        for i in range(8)
    ] + [
        _make_episode(root_id=f"det-{i:02d}", arm="arm_2", verified_utility=0.70)
        for i in range(8)
    ]
    cfg = TeamEvaluationConfig(experiment_id="det-order-check", bootstrap_resamples=512)
    r1 = evaluate_team_bundles(bundles, config=cfg)
    r2 = evaluate_team_bundles(list(reversed(bundles)), config=cfg)

    assert r1["receipt_sha256"] == r2["receipt_sha256"]
    assert r1["source_hashes"]["input_bundles_sha256"] == r2["source_hashes"]["input_bundles_sha256"]
    assert r1["claim_ledger"]["schema"] == "EvalMath/claim-verdicts/v1"
    assert r1["claim_ledger"]["authorization"] == "NONE"
    assert "universal_scalar_score" in r1["anti_goodhart_contract"]
    assert r1["anti_goodhart_contract"]["universal_scalar_score"] is None


def test_committed_counterexample_fixtures_and_manifest_reproducibility(tmp_path: Path) -> None:
    manifest_path = FIXTURE_DIR / "manifest.json"
    jsonl_path = FIXTURE_DIR / "counterexamples_bundles.jsonl"
    audit_path = FIXTURE_DIR / "counterexamples_audit.json"

    assert manifest_path.is_file()
    assert jsonl_path.is_file()
    assert audit_path.is_file()

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["bundle_count"] == 8
    assert manifest["source_commit"] == PINNED_SOURCE_COMMIT

    # Verify every indexed SHA-256 digest matches on-disk bytes
    for entry in manifest["files"]:
        fp = REPO_ROOT / entry["path"]
        assert fp.is_file(), f"missing indexed file {entry['path']}"
        raw = fp.read_bytes()
        assert len(raw) == entry["bytes"]
        assert hashlib.sha256(raw).hexdigest() == entry["sha256"]

    # Validate every JSONL record against full Draft 2020-12 schema
    loaded = load_episode_bundles_jsonl(jsonl_path)
    assert len(loaded) == 8
    for bundle in loaded:
        assert_valid_episode_bundle(bundle, use_jsonschema=HAS_JSONSCHEMA)

    # Independently regenerate into tmp_path and confirm byte-for-byte identity
    regen = generate_counterexample_fixtures(tmp_path, use_jsonschema=HAS_JSONSCHEMA)
    assert Path(regen["bundles_jsonl"]).read_bytes() == jsonl_path.read_bytes()
    assert Path(regen["audit_json"]).read_bytes() == audit_path.read_bytes()


def test_max_cost_budget_disjoint_roots_subcoordinates_and_integrated_noninferiority() -> None:
    # 1. max_cost_budget gates admissibility (MAM-01 §1: c(x) <= B)
    cheap = [
        _make_episode(
            root_id=f"b-{i:02d}",
            arm="arm_cheap",
            inference_tokens=1000,
            review_time_s=1.0,
            wall_latency_s=1.0,
        )
        for i in range(12)
    ]  # C = 1.0 + 0.5 + 0.25 = 1.75
    expensive = [
        _make_episode(
            root_id=f"b-{i:02d}",
            arm="arm_expensive",
            verified_utility=0.95,
            inference_tokens=1000,
            review_time_s=6.0,
            wall_latency_s=4.0,
        )
        for i in range(12)
    ]  # C = 1.0 + 3.0 + 1.0 = 5.0

    cfg = TeamEvaluationConfig(
        experiment_id="budget-and-ni-check",
        max_cost_budget=Fraction(3),
        noninferiority_margins=(Fraction(1, 20), Fraction(1, 20), Fraction(1, 2)),
        meaningful_gains=(Fraction(1, 20), Fraction(1, 20), Fraction(1, 2)),
        bootstrap_resamples=1024,
    )
    receipt = evaluate_team_bundles(cheap + expensive, config=cfg)
    assert receipt["arms"]["arm_cheap"]["hard_floor_gate"]["G_admissible"] is True
    assert receipt["arms"]["arm_expensive"]["hard_floor_gate"]["G_admissible"] is False
    assert receipt["arms"]["arm_expensive"]["hard_floor_gate"]["max_cost_budget_passed"] is False
    assert receipt["admissible_pareto_frontier"]["nondominated"] == ["arm_cheap"]
    assert receipt["practical_noninferiority"] is not None
    # arm_expensive is infeasible, so it cannot be practically preferable to arm_cheap
    assert (
        receipt["practical_noninferiority"]["pairs"]["arm_expensive__over__arm_cheap"][
            "practically_preferable"
        ]
        is False
    )

    # Verify all 5 robustness sub-coordinates & all 10 raw cost components appear in paired & arm records
    pair_rec = receipt["paired_comparisons"]["arm_cheap__vs__arm_expensive"]
    assert set(pair_rec["robustness_subcoordinates"].keys()) == set(ROBUSTNESS_KEYS)
    assert set(pair_rec["raw_cost_components"].keys()) == {
        "inference_tokens",
        "inference_budget_cap",
        "review_time_s",
        "wall_latency_s",
        "queue_wait_s",
        "redundant_compute_units",
        "human_interventions",
        "handoff_count",
        "rework_cycles",
        "total_cost_units",
    }
    assert set(receipt["arms"]["arm_cheap"]["cost"]["raw_breakdown"].keys()) == set(
        pair_rec["raw_cost_components"].keys()
    )

    # 2. Disjoint roots across arms -> n_matched_roots == 0 -> UNRESOLVED
    disjoint_a = [_make_episode(root_id=f"da-{i}", arm="arm_left") for i in range(6)]
    disjoint_b = [_make_episode(root_id=f"db-{i}", arm="arm_right") for i in range(6)]
    disjoint_receipt = evaluate_team_bundles(disjoint_a + disjoint_b)
    dp = disjoint_receipt["paired_comparisons"]["arm_left__vs__arm_right"]
    assert dp["n_matched_roots"] == 0
    assert dp["classification"] == "UNRESOLVED"
    assert dp["classification_reasons"] == ["no_matched_independent_roots"]
    assert len(dp["unmatched_candidate_roots"]) == 6
    assert len(dp["unmatched_baseline_roots"]) == 6


def test_cli_evaluates_counterexamples_jsonl_cleanly(capsys: pytest.CaptureFixture[str]) -> None:
    from spiral_ln.evaluation_team_utility import main

    cli_args = [
        "--bundles-jsonl",
        str(FIXTURE_DIR / "counterexamples_bundles.jsonl"),
    ]
    if HAS_JSONSCHEMA:
        cli_args.append("--use-jsonschema")
    rc = main(cli_args)
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["schema"] == RECEIPT_SCHEMA
    assert payload["release_decision"] == "HOLD"
    assert payload["admissible_pareto_frontier"]["nondominated"] == []

