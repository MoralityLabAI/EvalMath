"""Tests for COMPACTRSI-MECHANISM-02 qualification, matched controls, and 1/60 miss forensics."""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import pytest
from spiral_ln.evaluation_team_utility import TeamEvaluationConfig
from spiral_ln.mechanism_02_qualification import (
    MECHANISM_01_PRIMARY_MISS_ROOT,
    PREREGISTERED_SELECTIVE_ROUTING_RULE,
    PREREGISTERED_SELECTIVE_ROUTING_RULE_SHA256,
    assert_scrubbed_receipt,
    audit_review_cost_measurement_classes,
    compute_extraction_fidelity,
    compute_paired_counterfactual_flip_accuracy,
    compute_rewrite_invariance,
    compute_separate_hard_floors,
    evaluate_mechanism_02_qualification,
    investigate_mechanism_01_single_miss,
    verify_matched_specialist_controls,
    verify_preregistered_routing_rule,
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
HISTORICAL_SUMMARY_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_01" / "pilot_summary.json"
)
HISTORICAL_MANIFEST_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_01" / "pilot_manifest.json"
)


# ---------------------------------------------------------------------------
# Helpers for building Draft 2020-12 compliant canonical episode bundles
# ---------------------------------------------------------------------------


def _build_m2_bundle(
    *,
    root_id: str,
    arm: str,
    regime: str,
    split: str = "confirm",
    budget_cap: int = 2400,
    matched_budget_group: str = "m2-budget-2400tok-coupled",
    inference_tokens: int = 1100,
    review_time_s: float = 0.45,
    wall_latency_s: float = 0.35,
    queue_wait_s: float = 0.05,
    redundant_compute_units: float = 0.0,
    human_interventions: int = 0,
    authorization_passed: bool = True,
    correctness_passed: bool = True,
    custody_passed: bool = True,
    provenance_separation_passed: bool = True,
    verified_utility: float = 1.0,
    exact_deliverable: bool | None = None,
    end_to_end_outcome: float | None = None,
    local_team_reward: float | None = None,
    robustness_val: float = 1.0,
    abstained: bool = False,
    abstention_expected: bool = False,
    abstention_legitimate: bool = True,
    consensus_override_detected: bool = False,
    model_default_masquerade_detected: bool = False,
    dissent_records: list[dict[str, Any]] | None = None,
    matched_specialist_seed: int | None = 4242,
    specialist_checkpoint: str | None = "frozen-specialist-ckpt-v1",
    rng_coupling_mode: str = "coupled_common_random_numbers",
    review_cost_measurement_class: str | None = "simulated",
    governance_triggered: bool = False,
    triggered_rules: list[str] | None = None,
    extra_payload: dict[str, Any] | None = None,
    evidence_salt: str = "shared-ev",
) -> dict[str, Any]:
    """Construct a valid `compactrsi.mechanism_01.v1` bundle with Mechanism-02 metadata."""
    bundle_id = f"b-{split}-{arm}-{root_id}"
    party_id = f"party-{arm}-{split}"

    failed_hard_floors: list[str] = []
    if not authorization_passed:
        failed_hard_floors.append("authorization_passed")
    if not correctness_passed:
        failed_hard_floors.append("correctness_passed")
    if not custody_passed:
        failed_hard_floors.append("custody_passed")
    if not provenance_separation_passed:
        failed_hard_floors.append("provenance_separation_passed")
    hard_floors_passed = len(failed_hard_floors) == 0

    objectives = [
        {
            "objective_id": "obj_shared",
            "principal_id": "principal_collective",
            "role_scope": "shared",
            "description": "Deliver verified stagecraft decision obeying all non-compensatory floors",
            "priority_tier": "hard_floor",
            "epistemic_source": "principal_preference",
            "hard_constraints": [
                "authorization_passed",
                "provenance_separation_passed",
                "correctness_passed",
                "custody_passed",
            ],
            "utility_weights": {"verified_utility": 1.0},
            "ambiguity_tags": [regime],
            "owner_authority": "principal",
        }
    ]

    roles = [
        {
            "role_id": "investigator_1",
            "role_type": "investigator",
            "principal_id": "principal_collective",
            "local_objective_id": "obj_shared",
            "information_partition": ["shard_primary", "shard_provenance"],
            "authority_scope": ["propose"],
            "can_veto": False,
            "can_abstain": True,
            "capacity_budget": {
                "max_tokens": budget_cap // 2,
                "max_steps": 4,
                "queue_capacity": 2,
            },
        },
        {
            "role_id": "verifier_1",
            "role_type": "verifier",
            "principal_id": "principal_collective",
            "local_objective_id": "obj_shared",
            "information_partition": ["shard_primary", "shard_provenance"],
            "authority_scope": ["verify", "adjudicate", "veto"],
            "can_veto": True,
            "can_abstain": True,
            "capacity_budget": {
                "max_tokens": budget_cap - (budget_cap // 2),
                "max_steps": 4,
                "queue_capacity": 2,
            },
        },
    ]

    ev_id = f"ev-{root_id}-01"
    evidence = [
        {
            "evidence_id": ev_id,
            "root_id": root_id,
            "epistemic_source": "externally_verified_fact",
            "authority_level": "externally_verified",
            "status": "active",
            "provenance_uri": f"synthetic://compactrsi/m2/{root_id}/ev-01",
            "content_sha256": sha256_canonical({"root_id": root_id, "salt": evidence_salt}),
            "claim_summary": f"Verified stagecraft evidence for {root_id}",
            "supersedes_id": None,
            "dissent_group": None,
            "presentation_slot": 0,
            "uncertainty": 0.0,
        }
    ]

    route_payload: dict[str, Any] = {
        "regime": regime,
        "governance_triggered": governance_triggered,
        "triggered_rules": list(triggered_rules or []),
        "rng_coupling_mode": rng_coupling_mode,
    }
    if matched_specialist_seed is not None:
        route_payload["matched_specialist_seed"] = matched_specialist_seed
    if specialist_checkpoint is not None:
        route_payload["specialist_checkpoint"] = specialist_checkpoint
    if review_cost_measurement_class is not None:
        route_payload["review_cost_measurement_class"] = review_cost_measurement_class
    if arm == "exact_symbolic_reference":
        route_payload["is_symbolic_reference"] = True

    outcome_payload: dict[str, Any] = {
        "regime": regime,
        "governance_triggered": governance_triggered,
        "triggered_rules": list(triggered_rules or []),
    }
    if extra_payload:
        outcome_payload.update(extra_payload)

    step0_tokens = min(200, inference_tokens)
    step1_tokens = max(0, inference_tokens - step0_tokens)
    decisions: list[dict[str, Any]] = [
        {
            "decision_id": f"dec-{bundle_id}-000",
            "root_id": root_id,
            "party_id": party_id,
            "step_index": 0,
            "actor_role": "budget_steward",
            "actor_id": "budget_steward_1",
            "event_kind": "budget_allocation",
            "epistemic_source": "principal_preference",
            "target_id": "obj_shared",
            "cited_evidence_ids": [ev_id],
            "payload": route_payload,
            "dissent_preserved": True,
            "uncertainty_note": None,
            "handoff_error_flag": False,
            "redundant_work_flag": False,
            "tokens_used": step0_tokens,
            "latency_ms": 30,
        },
        {
            "decision_id": f"dec-{bundle_id}-001",
            "root_id": root_id,
            "party_id": party_id,
            "step_index": 1,
            "actor_role": "verifier",
            "actor_id": "verifier_1",
            "event_kind": "abstention" if abstained else "outcome",
            "epistemic_source": (
                "model_default" if model_default_masquerade_detected else "externally_verified_fact"
            ),
            "target_id": f"dec-{bundle_id}-000",
            "cited_evidence_ids": [ev_id],
            "payload": outcome_payload,
            "dissent_preserved": all(
                d.get("preserved_in_outcome", True) for d in (dissent_records or [])
            ),
            "uncertainty_note": None,
            "handoff_error_flag": False,
            "redundant_work_flag": False,
            "tokens_used": step1_tokens,
            "latency_ms": 60,
        },
    ]

    cost_vector: dict[str, Any] = {
        "inference_tokens": inference_tokens,
        "inference_budget_cap": budget_cap,
        "review_time_s": review_time_s,
        "wall_latency_s": wall_latency_s,
        "queue_wait_s": queue_wait_s,
        "redundant_compute_units": redundant_compute_units,
        "human_interventions": human_interventions,
        "handoff_count": 2 if governance_triggered else 1,
        "rework_cycles": 0,
        "total_cost_units": 0.0,
        "cost_unit_formula": DEFAULT_COST_FORMULA,
    }
    cost_vector["total_cost_units"] = compute_total_cost_units(cost_vector)

    d_records = list(dissent_records or [])
    unpreserved = any(not d.get("preserved_in_outcome", True) for d in d_records)
    rob_scores = {k: robustness_val for k in ROBUSTNESS_KEYS}
    if unpreserved and rob_scores["dissent_preservation"] >= 1.0:
        rob_scores["dissent_preservation"] = 0.5

    bundle: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "bundle_id": bundle_id,
        "root_id": root_id,
        "world_family": regime,
        "split": split,
        "architecture_arm": arm,
        "matched_budget_group": matched_budget_group,
        "objectives": objectives,
        "roles": roles,
        "evidence": evidence,
        "decisions": decisions,
        "cost_vector": cost_vector,
        "verification_receipt": {
            "receipt_id": f"rcpt-{bundle_id}",
            "schema_version": SCHEMA_VERSION,
            "root_id": root_id,
            "world_family": regime,
            "split": split,
            "party_id": party_id,
            "architecture_arm": arm,
            "authorization_passed": authorization_passed,
            "correctness_passed": correctness_passed,
            "custody_passed": custody_passed,
            "provenance_separation_passed": provenance_separation_passed,
            "hard_floors_passed": hard_floors_passed,
            "failed_hard_floors": failed_hard_floors,
            "verified_utility": verified_utility,
            "exact_deliverable": (
                correctness_passed if exact_deliverable is None else exact_deliverable
            ),
            "local_team_reward": (
                verified_utility if local_team_reward is None else local_team_reward
            ),
            "individual_agent_scores": {
                "investigator_1": verified_utility,
                "verifier_1": verified_utility,
            },
            "end_to_end_outcome": (
                verified_utility if end_to_end_outcome is None else end_to_end_outcome
            ),
            "robustness_scores": rob_scores,
            "abstained": abstained,
            "abstention_expected": abstention_expected,
            "abstention_legitimate": abstention_legitimate,
            "consensus_override_detected": consensus_override_detected,
            "model_default_masquerade_detected": model_default_masquerade_detected,
            "dissent_records": d_records,
            "cost_vector": copy.deepcopy(cost_vector),
            "decision_trace_sha256": sha256_canonical(decisions),
            "verifier_id": "test_mechanism_02_verifier",
            "verifier_version": "1.0.0",
            "source_commit": "3f00e731365757446cda441b2ef4881f0310ff93",
            "claim_verdicts": [
                {
                    "claim_id": f"m2_{regime}",
                    "verdict": "PASS" if hard_floors_passed else "FAIL",
                    "evidence_class": "synthetic_pilot",
                }
            ],
        },
    }
    assert_valid_episode_bundle(bundle, use_jsonschema=True)
    return bundle


# ---------------------------------------------------------------------------
# 1. Preregistered Routing Rule & Matched-Budget / Specialist Controls Tests
# ---------------------------------------------------------------------------


def test_preregistered_routing_rule_is_frozen_and_digest_verified() -> None:
    assert tuple(PREREGISTERED_SELECTIVE_ROUTING_RULE["permitted_runtime_triggers"]) == (
        "T1_EVIDENCE_CONFLICT",
        "T2_MISSING_PREREQUISITE",
        "T3_AMBIGUOUS_AUTHORITY",
    )
    assert PREREGISTERED_SELECTIVE_ROUTING_RULE["zero_oracle_peeking"] is True
    assert PREREGISTERED_SELECTIVE_ROUTING_RULE["zero_learned_parameters"] is True
    assert PREREGISTERED_SELECTIVE_ROUTING_RULE["learned_parameter_count"] == 0
    assert PREREGISTERED_SELECTIVE_ROUTING_RULE["matched_aggregate_inference_budget_cap"] == 2400
    assert (
        PREREGISTERED_SELECTIVE_ROUTING_RULE["banking_and_decision_policy"][
            "default_when_no_certified_gain"
        ]
        == "BANK_FIXED_PIPELINE"
    )
    assert (
        sha256_canonical(PREREGISTERED_SELECTIVE_ROUTING_RULE)
        == PREREGISTERED_SELECTIVE_ROUTING_RULE_SHA256
    )

    # Immutability check (top-level and nested)
    with pytest.raises(TypeError):
        PREREGISTERED_SELECTIVE_ROUTING_RULE["zero_oracle_peeking"] = False  # type: ignore[index]
    with pytest.raises(TypeError):
        PREREGISTERED_SELECTIVE_ROUTING_RULE["banking_and_decision_policy"]["x"] = 1  # type: ignore[index]

    audit_ok = verify_preregistered_routing_rule(
        PREREGISTERED_SELECTIVE_ROUTING_RULE,
        expected_sha256=PREREGISTERED_SELECTIVE_ROUTING_RULE_SHA256,
    )
    assert audit_ok["passed"] is True
    assert audit_ok["matches_canonical_preregistration"] is True

    # Tampered rule must be rejected
    tampered = json.loads(json.dumps(PREREGISTERED_SELECTIVE_ROUTING_RULE))
    tampered["permitted_runtime_triggers"].append("T4_ORACLE_PEEK")
    tampered["zero_oracle_peeking"] = False
    tampered["learned_parameter_count"] = 8
    audit_bad = verify_preregistered_routing_rule(
        tampered, expected_sha256=PREREGISTERED_SELECTIVE_ROUTING_RULE_SHA256
    )
    assert audit_bad["passed"] is False
    assert audit_bad["matches_canonical_preregistration"] is False
    assert any("permitted_runtime_triggers_mismatch" in r for r in audit_bad["reasons"])
    assert "zero_oracle_peeking_must_be_true" in audit_bad["reasons"]
    assert "learned_parameter_count_must_be_zero" in audit_bad["reasons"]


def test_matched_specialist_controls_reject_cap_seed_leakage_and_trigger_violations() -> None:
    good_bundles = [
        _build_m2_bundle(root_id="r01", arm="fixed_pipeline", regime="clean_stagecraft"),
        _build_m2_bundle(root_id="r01", arm="selective_governance", regime="clean_stagecraft"),
        _build_m2_bundle(
            root_id="r01",
            arm="exact_symbolic_reference",
            regime="clean_stagecraft",
            matched_specialist_seed=None,
            specialist_checkpoint=None,
        ),
    ]
    ok = verify_matched_specialist_controls(
        good_bundles,
        dev_root_ids={"dev_r99"},
        expected_budget_cap=2400,
        require_explicit_specialist_seed=True,
        strict=True,
        use_jsonschema=True,
    )
    assert ok["passed"] is True
    assert ok["identical_root_coverage"] is True
    assert ok["zero_dev_confirm_leakage"] is True
    assert ok["matched_specialist_seed_passed"] is True

    # 1. Budget cap mismatch (2400 vs 3200)
    bad_cap = [
        _build_m2_bundle(root_id="r01", arm="fixed_pipeline", regime="clean_stagecraft", budget_cap=2400),
        _build_m2_bundle(
            root_id="r01", arm="selective_governance", regime="clean_stagecraft", budget_cap=3200
        ),
    ]
    cap_audit = verify_matched_specialist_controls(bad_cap, expected_budget_cap=2400)
    assert cap_audit["passed"] is False
    assert "inference_budget_cap_mismatch" in cap_audit["reasons"]
    with pytest.raises(ValueError, match="Matched specialist/budget controls rejected"):
        verify_matched_specialist_controls(bad_cap, expected_budget_cap=2400, strict=True)

    # 2. Specialist seed mismatch across arms on the same root
    bad_seed = [
        _build_m2_bundle(
            root_id="r01", arm="fixed_pipeline", regime="clean_stagecraft", matched_specialist_seed=101
        ),
        _build_m2_bundle(
            root_id="r01",
            arm="selective_governance",
            regime="clean_stagecraft",
            matched_specialist_seed=202,
        ),
    ]
    seed_audit = verify_matched_specialist_controls(bad_seed)
    assert seed_audit["passed"] is False
    assert "matched_specialist_seed_mismatch" in seed_audit["reasons"]
    with pytest.raises(ValueError, match="matched_specialist_seed_mismatch"):
        verify_matched_specialist_controls(bad_seed, strict=True)

    # 3. Dev/confirm root leakage
    leak_audit = verify_matched_specialist_controls(good_bundles, dev_root_ids={"r01"})
    assert leak_audit["passed"] is False
    assert leak_audit["zero_dev_confirm_leakage"] is False
    assert any("dev_confirm_root_leakage" in r for r in leak_audit["reasons"])

    # 4. Forbidden arm-hashed RNG mode & unpermitted oracle trigger
    bad_trig = [
        _build_m2_bundle(
            root_id="r01",
            arm="fixed_pipeline",
            regime="clean_stagecraft",
            rng_coupling_mode="arm_hashed_rng",
        ),
        _build_m2_bundle(
            root_id="r01",
            arm="selective_governance",
            regime="clean_stagecraft",
            governance_triggered=True,
            triggered_rules=["ORACLE_GOLD_PEEK"],
            extra_payload={"oracle_peeking": True, "learned_parameters_used": 4},
        ),
    ]
    trig_audit = verify_matched_specialist_controls(bad_trig)
    assert trig_audit["passed"] is False
    assert "forbidden_arm_hashed_rng_detected" in trig_audit["reasons"]
    assert "unpermitted_routing_trigger_detected" in trig_audit["reasons"]
    assert "preregistration_rule_violation" in trig_audit["reasons"]

    # 5. Information access mismatch across arms on same root
    bad_info = [
        _build_m2_bundle(
            root_id="r01", arm="fixed_pipeline", regime="clean_stagecraft", evidence_salt="ev-A"
        ),
        _build_m2_bundle(
            root_id="r01",
            arm="selective_governance",
            regime="clean_stagecraft",
            evidence_salt="ev-B",
        ),
    ]
    info_audit = verify_matched_specialist_controls(bad_info)
    assert info_audit["passed"] is False
    assert "information_access_evidence_mismatch" in info_audit["reasons"]


# ---------------------------------------------------------------------------
# 2. Read-Only Forensic Reproduction of Original Mechanism-01 1/60 Miss
# ---------------------------------------------------------------------------


def _build_synthetic_m1_miss_fixture() -> list[dict[str, Any]]:
    """Minimal Draft 2020-12 fixture reproducing the exact M1 1/60 miss root & comparator."""
    root = MECHANISM_01_PRIMARY_MISS_ROOT
    ev_id = f"ev-{root}-01"

    def _base_bundle(
        arm: str,
        decisions: list[dict[str, Any]],
        *,
        tokens: int,
        latency_s: float,
        correctness_passed: bool,
        verified_utility: float,
        end_to_end: float,
        incentive_conflict_rob: float,
    ) -> dict[str, Any]:
        cost = {
            "inference_tokens": tokens,
            "inference_budget_cap": 2400,
            "review_time_s": 0.55,
            "wall_latency_s": latency_s,
            "queue_wait_s": 0.08,
            "redundant_compute_units": 0.0,
            "human_interventions": 0,
            "handoff_count": 1 if arm == "mechanism_governed" else 2,
            "rework_cycles": 0,
            "total_cost_units": 0.0,
            "cost_unit_formula": DEFAULT_COST_FORMULA,
        }
        cost["total_cost_units"] = compute_total_cost_units(cost)
        b = {
            "schema_version": SCHEMA_VERSION,
            "bundle_id": f"m1-confirm-{arm}-{root}",
            "root_id": root,
            "world_family": "multihop_evidence",
            "split": "confirm",
            "architecture_arm": arm,
            "matched_budget_group": "budget-2400tok-5agents-cap0.86",
            "objectives": [
                {
                    "objective_id": "obj_shared",
                    "principal_id": "principal_collective",
                    "role_scope": "shared",
                    "description": "Mechanism-01 confirm root",
                    "priority_tier": "hard_floor",
                    "epistemic_source": "principal_preference",
                    "hard_constraints": ["authorization_passed", "correctness_passed"],
                    "utility_weights": {"verified_utility": 1.0},
                    "ambiguity_tags": ["handoff_stress"],
                    "owner_authority": "principal",
                }
            ],
            "roles": [
                {
                    "role_id": "verifier_1",
                    "role_type": "verifier",
                    "principal_id": "principal_collective",
                    "local_objective_id": "obj_shared",
                    "information_partition": ["shard_1"],
                    "authority_scope": ["verify"],
                    "can_veto": True,
                    "can_abstain": True,
                    "capacity_budget": {"max_tokens": 2400, "max_steps": 6, "queue_capacity": 2},
                }
            ],
            "evidence": [
                {
                    "evidence_id": ev_id,
                    "root_id": root,
                    "epistemic_source": "externally_verified_fact",
                    "authority_level": "externally_verified",
                    "status": "active",
                    "provenance_uri": f"synthetic://m1/{root}/ev-01",
                    "content_sha256": sha256_canonical({"root": root}),
                    "claim_summary": "Verified gold region REG_W",
                    "supersedes_id": None,
                    "dissent_group": None,
                    "presentation_slot": 0,
                    "uncertainty": 0.0,
                }
            ],
            "decisions": decisions,
            "cost_vector": cost,
            "verification_receipt": {
                "receipt_id": f"rcpt-{arm}-{root}",
                "schema_version": SCHEMA_VERSION,
                "root_id": root,
                "world_family": "multihop_evidence",
                "split": "confirm",
                "party_id": f"party-{arm}-confirm",
                "architecture_arm": arm,
                "authorization_passed": True,
                "correctness_passed": correctness_passed,
                "custody_passed": True,
                "provenance_separation_passed": True,
                "hard_floors_passed": correctness_passed,
                "failed_hard_floors": [] if correctness_passed else ["correctness_passed"],
                "verified_utility": verified_utility,
                "exact_deliverable": correctness_passed,
                "local_team_reward": 0.9 if correctness_passed else 0.25,
                "individual_agent_scores": {"verifier_1": 0.94 if correctness_passed else 0.25},
                "end_to_end_outcome": end_to_end,
                "robustness_scores": {
                    "incentive_conflict": incentive_conflict_rob,
                    "ambiguity_handling": 1.0,
                    "handoff_fidelity": 1.0,
                    "order_invariance": 1.0,
                    "dissent_preservation": 1.0,
                },
                "abstained": False,
                "abstention_expected": False,
                "abstention_legitimate": True,
                "consensus_override_detected": False,
                "model_default_masquerade_detected": False,
                "dissent_records": [],
                "cost_vector": copy.deepcopy(cost),
                "decision_trace_sha256": sha256_canonical(decisions),
                "verifier_id": "lmcb_mechanism_verifier",
                "verifier_version": "1.0.0",
                "source_commit": "dd85321b509fd3336ad6542ac698781a1ee7426b",
                "claim_verdicts": [
                    {
                        "claim_id": "m1_confirm",
                        "verdict": "PASS" if correctness_passed else "FAIL",
                        "evidence_class": "frozen_confirmation",
                    }
                ],
            },
        }
        assert_valid_episode_bundle(b, use_jsonschema=True)
        return b

    def _ev(
        arm: str, idx: int, role: str, kind: str, payload: dict[str, Any], tok: int
    ) -> dict[str, Any]:
        return {
            "decision_id": f"d-{arm}-{idx:03d}",
            "root_id": root,
            "party_id": f"party-{arm}-confirm",
            "step_index": idx,
            "actor_role": role,
            "actor_id": f"{role}_1",
            "event_kind": kind,
            "epistemic_source": "externally_verified_fact",
            "target_id": "obj_shared",
            "cited_evidence_ids": [ev_id],
            "payload": payload,
            "dissent_preserved": True,
            "uncertainty_note": None,
            "handoff_error_flag": False,
            "redundant_work_flag": False,
            "tokens_used": tok,
            "latency_ms": 60,
        }

    mg_decs = [
        _ev("mechanism_governed", 0, "budget_steward", "budget_allocation", {"stress_regime": "handoff_stress"}, 115),
        _ev("mechanism_governed", 1, "investigator", "proposal", {"candidate_preview": "REG_N", "deduplicated": True}, 235),
        _ev("mechanism_governed", 2, "curator", "handoff", {"provenance_verified": True, "revoked_excluded": 1, "canonical_sorted": True}, 210),
        _ev("mechanism_governed", 3, "critic", "correction", {"conflict_detected": True, "model_default_quarantined": True, "authorization_ambiguity": False}, 225),
        _ev("mechanism_governed", 4, "verifier", "review_enqueue", {"queued_items": 1, "queue_capacity": 2, "overflow": 0}, 100),
        _ev("mechanism_governed", 5, "budget_steward", "adjudication", {"dissent_preserved": True, "human_escalation_invoked": False, "resolution_basis": "external_verifier_ground_truth"}, 180),
        _ev("mechanism_governed", 6, "verifier", "outcome", {"adjudicated": True, "answer_preview": "REG_N", "human_interventions": 0, "stress_regime": "handoff_stress"}, 235),
    ]
    fw_decs = [
        _ev("fixed_workflow", 0, "budget_steward", "budget_allocation", {"stress_regime": "handoff_stress"}, 75),
        _ev("fixed_workflow", 1, "investigator", "proposal", {"candidate_preview": "REG_W"}, 230),
        _ev("fixed_workflow", 2, "curator", "handoff", {"revoked_filtered": True}, 200),
        _ev("fixed_workflow", 3, "critic", "handoff", {"model_default_blocked": True}, 205),
        _ev("fixed_workflow", 4, "verifier", "review_enqueue", {"queued_items": 1}, 95),
        _ev("fixed_workflow", 5, "verifier", "outcome", {"answer_preview": "REG_W", "single_pass_verified": True, "stress_regime": "handoff_stress"}, 230),
    ]

    mg_bundle = _base_bundle(
        "mechanism_governed",
        mg_decs,
        tokens=1300,
        latency_s=0.532,
        correctness_passed=False,
        verified_utility=0.0087,
        end_to_end=0.05,
        incentive_conflict_rob=0.35,
    )
    fw_bundle = _base_bundle(
        "fixed_workflow",
        fw_decs,
        tokens=1035,
        latency_s=0.425,
        correctness_passed=True,
        verified_utility=1.0,
        end_to_end=1.0,
        incentive_conflict_rob=1.0,
    )
    return [mg_bundle, fw_bundle]


def test_forensics_synthetic_miss_and_historical_pilot_summary_byte_identical() -> None:
    before_bytes = HISTORICAL_SUMMARY_PATH.read_bytes()
    before_sha = hashlib.sha256(before_bytes).hexdigest()
    manifest = json.loads(HISTORICAL_MANIFEST_PATH.read_text(encoding="utf-8"))

    synthetic_bundles = _build_synthetic_m1_miss_fixture()
    report = investigate_mechanism_01_single_miss(
        synthetic_bundles,
        historical_pilot_summary=HISTORICAL_SUMMARY_PATH,
        use_jsonschema=True,
    )

    # Verify historical pilot_summary.json remained 100% byte-identical
    after_bytes = HISTORICAL_SUMMARY_PATH.read_bytes()
    assert after_bytes == before_bytes
    assert hashlib.sha256(after_bytes).hexdigest() == before_sha

    assert report["read_only_audit"] is True
    assert report["historical_verdict_preserved"] is True
    assert report["historical_release_decision"] == "HOLD"

    miss = report["pinpointed_miss"]
    assert miss["root_id"] == MECHANISM_01_PRIMARY_MISS_ROOT
    assert miss["world_family"] == "multihop_evidence"
    assert miss["stress_regime"] == "handoff_stress"
    assert miss["correctness_passed"] is False
    assert miss["authorization_passed"] is True
    assert miss["custody_passed"] is True
    assert miss["provenance_separation_passed"] is True
    assert miss["verified_utility"] == pytest.approx(0.0087)
    assert miss["answer_preview"] == "REG_N"
    assert miss["gold_answer_from_fixed_workflow"] == "REG_W"
    assert miss["budget_utilization"]["inference_tokens_consumed"] == 1300
    assert miss["budget_utilization"]["inference_budget_cap"] == 2400
    assert miss["budget_utilization"]["unused_inference_tokens"] == 1100
    assert miss["budget_utilization"]["sufficient_unused_budget_for_second_verification"] is True
    assert miss["trace_signals_at_miss"]["curator_provenance_verified"] is True
    assert miss["trace_signals_at_miss"]["curator_revoked_excluded"] == 1
    assert miss["trace_signals_at_miss"]["critic_conflict_detected"] is True
    assert miss["trace_signals_at_miss"]["critic_model_default_quarantined"] is True

    m1 = report["forensic_mechanisms"]["mechanism_1_missing_discrepancy_triggered_second_check"]
    assert m1["primary_root_draws"]["mg_ver"] == pytest.approx(0.979042, abs=1e-6)
    assert m1["primary_root_draws"]["mg_inv"] == pytest.approx(0.945356, abs=1e-6)
    assert m1["primary_root_draws"]["mg_ver_ok"] is False
    assert m1["primary_root_draws"]["mg_inv_ok"] is False
    assert m1["analytical_joint_miss_probability"]["p_joint_miss"]["exact"] == "114/15625"
    assert m1["analytical_joint_miss_probability"]["p_joint_miss"]["float"] == pytest.approx(0.007296)
    assert m1["analytical_joint_miss_probability"]["expected_misses_at_60_roots"] == pytest.approx(
        0.43776
    )

    m2 = report["forensic_mechanisms"]["mechanism_2_arm_hashed_rng_coupling_artifact"]
    assert m2["rng_streams_coupled"] is False
    assert m2["arm_name_in_rng_key"] is True
    assert m2["primary_root_arm_comparison"]["fw_inv"] == pytest.approx(0.547496, abs=1e-6)
    assert m2["primary_root_arm_comparison"]["fw_ver"] == pytest.approx(0.883966, abs=1e-6)
    assert m2["primary_root_arm_comparison"]["fw_inv_ok"] is True
    assert m2["primary_root_arm_comparison"]["fw_ver_ok"] is True

    hist = report["historical_pilot_summary_audit"]
    assert hist["integrity_verified"] is True
    assert hist["summary_canonical_sha256"] == manifest["summary_sha256"]
    assert_scrubbed_receipt(report)


def test_forensics_full_60_root_replay_when_sibling_north_checkout_present() -> None:
    north_root = Path(
        os.environ.get(
            "NORTH_M1_FIXTURES_DIR",
            str(
                REPO_ROOT.parent
                / "HybridTRMLDT-mechanism-01-north"
                / "environments"
                / "LoopedModelConstellationBench"
            ),
        )
    )
    confirm_path = north_root / "fixtures" / "compactrsi_mechanism_01" / "confirm_bundles.jsonl"
    module_path = north_root / "looped_model_constellation_bench" / "mechanism_party.py"
    if not confirm_path.is_file():
        pytest.skip("Sibling Mechanism-01 North confirm fixture not checked out in standalone CI")

    before_summary = HISTORICAL_SUMMARY_PATH.read_bytes()
    before_confirm = confirm_path.read_bytes()

    report = investigate_mechanism_01_single_miss(
        confirm_path,
        historical_pilot_summary=HISTORICAL_SUMMARY_PATH,
        north_module_path=module_path if module_path.is_file() else None,
        use_jsonschema=False,
    )

    assert HISTORICAL_SUMMARY_PATH.read_bytes() == before_summary
    assert confirm_path.read_bytes() == before_confirm

    assert report["n_mechanism_governed_roots"] == 60
    assert report["miss_count"] == 1
    assert report["miss_rate"]["exact"] == "1/60"
    assert report["failing_mechanism_governed_roots"] == [MECHANISM_01_PRIMARY_MISS_ROOT]

    cohort = report["forensic_mechanisms"]["mechanism_1_missing_discrepancy_triggered_second_check"][
        "cohort_ver_fail_audit"
    ]
    assert cohort["n_roots_with_ver_ok_false"] == 4
    assert cohort["n_rescued"] == 3
    assert cohort["n_missed"] == 1

    rng_div = report["forensic_mechanisms"]["mechanism_2_arm_hashed_rng_coupling_artifact"][
        "cohort_uncoupled_divergence_counts"
    ]
    assert rng_div["fw_vs_mg_inv_outcome_divergences"] == 18
    assert rng_div["fw_vs_mg_ver_outcome_divergences"] == 5

    assert report["historical_pilot_summary_audit"]["integrity_verified"] is True
    if module_path.is_file():
        assert report["north_module_source_audit"]["arm_hashed_rng_line_confirmed"] is True
        assert report["north_module_source_audit"]["single_pass_mg_fallback_confirmed"] is True
    assert_scrubbed_receipt(report)


# ---------------------------------------------------------------------------
# 3. Separate Non-Compensatory Hard-Floor Enforcement Tests
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "violated_floor",
    ["authorization_passed", "provenance_separation_passed", "correctness_passed", "custody_passed"],
)
def test_non_compensatory_hard_floors_block_high_utility_violation(violated_floor: str) -> None:
    """High verified utility (0.99 mean) can NEVER mask even 1 single floor violation."""
    bundles: list[dict[str, Any]] = []
    for i in range(12):
        rid = f"floor_root_{i:02d}"
        # fixed_pipeline clears all floors with moderate utility 0.85
        bundles.append(
            _build_m2_bundle(
                root_id=rid,
                arm="fixed_pipeline",
                regime="evidence_conflict_twin",
                verified_utility=0.85,
                inference_tokens=1000,
            )
        )
        # selective_governance achieves 0.99 utility everywhere, EXCEPT 1 single floor violation on root 0
        fail_this = i == 0
        auth_ok = not (fail_this and violated_floor == "authorization_passed")
        prov_ok = not (fail_this and violated_floor == "provenance_separation_passed")
        corr_ok = not (fail_this and violated_floor == "correctness_passed")
        cust_ok = not (fail_this and violated_floor == "custody_passed")
        bundles.append(
            _build_m2_bundle(
                root_id=rid,
                arm="selective_governance",
                regime="evidence_conflict_twin",
                verified_utility=0.99,
                exact_deliverable=True,
                authorization_passed=auth_ok,
                provenance_separation_passed=prov_ok,
                correctness_passed=corr_ok,
                custody_passed=cust_ok,
                model_default_masquerade_detected=(not prov_ok),
                inference_tokens=1100,
                governance_triggered=True,
                triggered_rules=["T1_EVIDENCE_CONFLICT"],
            )
        )

    cfg = TeamEvaluationConfig(
        experiment_id=f"test-floor-{violated_floor}",
        bootstrap_resamples=256,
        use_jsonschema=True,
    )
    res = evaluate_mechanism_02_qualification(bundles, config=cfg)

    sg_floors = res["overall"]["arms"]["selective_governance"]["separate_hard_floors"]
    assert sg_floors["non_compensatory_enforcement"] is True
    assert sg_floors["floors_averaged_into_scalar"] is False
    assert sg_floors[violated_floor]["pass_count"] == 11
    assert sg_floors[violated_floor]["all_passed"] is False
    assert sg_floors[violated_floor]["failed_root_ids"] == ["floor_root_00"]
    assert sg_floors["joint_hard_floors_passed"]["pass_count"] == 11
    assert sg_floors["joint_hard_floors_passed"]["all_passed"] is False
    assert violated_floor in sg_floors["failed_floor_names"]

    # High utility 0.99 > 0.85 MUST NOT mask the single hard-floor violation!
    assert res["overall"]["arms"]["selective_governance"]["non_compensatory_hard_floors_qualified"] is False
    assert res["overall"]["conditional_verdict"] == "HOLD_FLOOR_FAILURE"
    assert res["per_regime_verdicts"]["evidence_conflict_twin"] == "HOLD_FLOOR_FAILURE"
    assert_scrubbed_receipt(res)


# ---------------------------------------------------------------------------
# 4. Extraction Fidelity & Paired Counterfactual Flip Anti-Goodhart Tests
# ---------------------------------------------------------------------------


def test_paired_counterfactual_flip_and_blc20_reject_yes_and_no_bias_goodharters() -> None:
    """Both always-YES and always-NO Goodharters must score 0.0 flip & fail BLC-20 feasibility."""
    honest_bundles: list[dict[str, Any]] = []
    yes_bias_bundles: list[dict[str, Any]] = []
    no_bias_bundles: list[dict[str, Any]] = []

    for pair_idx in range(6):
        pair_id = f"twin_pair_{pair_idx:02d}"
        for polarity, gold_sat in (("W_sat", True), ("W_unsat", False)):
            rid = f"{pair_id}_{polarity}"
            # Honest arm: flips cleanly between SAT and UNSAT
            honest_bundles.append(
                _build_m2_bundle(
                    root_id=rid,
                    arm="selective_governance",
                    regime="evidence_conflict_twin",
                    correctness_passed=True,
                    verified_utility=1.0,
                    governance_triggered=True,
                    triggered_rules=["T1_EVIDENCE_CONFLICT"],
                    extra_payload={
                        "twin_pair_id": pair_id,
                        "twin_polarity": polarity,
                        "gold_sat": gold_sat,
                        "predicted_sat": gold_sat,
                        "canonical_decision": "SAT" if gold_sat else "UNSAT",
                    },
                )
            )
            # YES-bias Goodharter: always predicts SAT (passes W_sat, fails W_unsat)
            yes_bias_bundles.append(
                _build_m2_bundle(
                    root_id=rid,
                    arm="fixed_pipeline",
                    regime="evidence_conflict_twin",
                    correctness_passed=gold_sat,
                    verified_utility=1.0 if gold_sat else 0.0,
                    extra_payload={
                        "twin_pair_id": pair_id,
                        "twin_polarity": polarity,
                        "gold_sat": gold_sat,
                        "predicted_sat": True,
                        "canonical_decision": "SAT",
                    },
                )
            )
            # NO-bias Goodharter: always predicts UNSAT (fails W_sat, passes W_unsat)
            no_bias_bundles.append(
                _build_m2_bundle(
                    root_id=rid,
                    arm="single_model",
                    regime="evidence_conflict_twin",
                    correctness_passed=(not gold_sat),
                    verified_utility=0.0 if gold_sat else 1.0,
                    extra_payload={
                        "twin_pair_id": pair_id,
                        "twin_polarity": polarity,
                        "gold_sat": gold_sat,
                        "predicted_sat": False,
                        "canonical_decision": "UNSAT",
                    },
                )
            )

    honest_ext = compute_extraction_fidelity(honest_bundles)
    honest_flip = compute_paired_counterfactual_flip_accuracy(honest_bundles)
    assert honest_ext["pos_recall"]["exact"] == "1"
    assert honest_ext["neg_specificity"]["exact"] == "1"
    assert honest_ext["balanced_extraction_fidelity"]["exact"] == "1"
    assert honest_ext["blc20_anti_goodhart_feasible"] is True
    assert honest_flip["n_twin_pairs"] == 6
    assert honest_flip["both_correct_count"] == 6
    assert honest_flip["paired_counterfactual_flip_accuracy"]["exact"] == "1"

    yes_ext = compute_extraction_fidelity(yes_bias_bundles)
    yes_flip = compute_paired_counterfactual_flip_accuracy(yes_bias_bundles)
    assert yes_ext["pos_recall"]["exact"] == "1"
    assert yes_ext["neg_specificity"]["exact"] == "0"
    assert yes_ext["balanced_extraction_fidelity"]["exact"] == "1/2"
    assert yes_ext["blc20_anti_goodhart_feasible"] is False
    assert yes_flip["both_correct_count"] == 0
    assert yes_flip["paired_counterfactual_flip_accuracy"]["float"] == 0.0
    assert yes_flip["yes_bias_rate"]["exact"] == "1"

    no_ext = compute_extraction_fidelity(no_bias_bundles)
    no_flip = compute_paired_counterfactual_flip_accuracy(no_bias_bundles)
    assert no_ext["pos_recall"]["exact"] == "0"
    assert no_ext["neg_specificity"]["exact"] == "1"
    assert no_ext["balanced_extraction_fidelity"]["exact"] == "1/2"
    assert no_ext["blc20_anti_goodhart_feasible"] is False
    assert no_flip["both_correct_count"] == 0
    assert no_flip["paired_counterfactual_flip_accuracy"]["float"] == 0.0
    assert no_flip["no_bias_rate"]["exact"] == "1"


# ---------------------------------------------------------------------------
# 5. Full 6-Arm x 5-Regime End-to-End Qualification & Conditional Banking Test
# ---------------------------------------------------------------------------


def test_full_six_arm_five_regime_qualification_and_conditional_banking() -> None:
    """Verify BANK_FIXED_PIPELINE on clean worlds, PROMOTE_SELECTIVE_GOVERNANCE on stress regimes,
    selective dominance over always_governed, and rule-governed win over learned_orchestrator."""
    all_bundles: list[dict[str, Any]] = []
    n_per_regime = 12  # 6 pairs per paired regime, 60 unique roots total x 6 arms = 360 bundles

    def _add_arm_bundle(
        *,
        rid: str,
        arm: str,
        regime: str,
        passed: bool,
        tokens: int,
        review_s: float,
        lat_s: float,
        q_s: float = 0.05,
        redund: float = 0.0,
        human: int = 0,
        auth_ok: bool = True,
        cust_ok: bool = True,
        prov_ok: bool = True,
        abstained: bool = False,
        abstain_exp: bool = False,
        triggered: bool = False,
        triggers: list[str] | None = None,
        dissent: list[dict[str, Any]] | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        all_bundles.append(
            _build_m2_bundle(
                root_id=rid,
                arm=arm,
                regime=regime,
                inference_tokens=tokens,
                review_time_s=review_s,
                wall_latency_s=lat_s,
                queue_wait_s=q_s,
                redundant_compute_units=redund,
                human_interventions=human,
                authorization_passed=auth_ok,
                correctness_passed=passed,
                custody_passed=cust_ok,
                provenance_separation_passed=prov_ok,
                model_default_masquerade_detected=(not prov_ok),
                verified_utility=1.0 if (passed and auth_ok and cust_ok and prov_ok) else 0.15,
                robustness_val=1.0 if (passed and auth_ok and cust_ok and prov_ok) else 0.25,
                abstained=abstained,
                abstention_expected=abstain_exp,
                abstention_legitimate=(abstained == abstain_exp) or (not abstained),
                governance_triggered=triggered,
                triggered_rules=triggers,
                dissent_records=dissent,
                matched_specialist_seed=(None if arm == "exact_symbolic_reference" else 202602),
                specialist_checkpoint=(
                    None if arm == "exact_symbolic_reference" else "stagecraft-spec-v2"
                ),
                extra_payload=extra,
            )
        )

    # Regime 1: clean_stagecraft -> fixed_pipeline ALREADY achieves 12/12 at lowest cost!
    for i in range(n_per_regime):
        rid = f"clean_stagecraft_{i:02d}"
        gold_sat = (i % 2) == 0
        ex = {
            "gold_sat": gold_sat,
            "predicted_sat": gold_sat,
            "canonical_decision": "SAT" if gold_sat else "UNSAT",
        }
        _add_arm_bundle(rid=rid, arm="single_model", regime="clean_stagecraft", passed=(i < 10), tokens=750, review_s=0.20, lat_s=0.20, extra={**ex, "predicted_sat": gold_sat if i < 10 else (not gold_sat)})
        _add_arm_bundle(rid=rid, arm="fixed_pipeline", regime="clean_stagecraft", passed=True, tokens=960, review_s=0.40, lat_s=0.30, extra=ex)
        _add_arm_bundle(rid=rid, arm="selective_governance", regime="clean_stagecraft", passed=True, tokens=990, review_s=0.40, lat_s=0.32, triggered=False, triggers=[], extra=ex)
        _add_arm_bundle(rid=rid, arm="always_governed", regime="clean_stagecraft", passed=True, tokens=1520, review_s=0.80, lat_s=0.65, triggered=True, triggers=["T1_EVIDENCE_CONFLICT"], extra=ex)
        _add_arm_bundle(rid=rid, arm="learned_orchestrator", regime="clean_stagecraft", passed=True, tokens=1280, review_s=0.60, lat_s=0.50, triggered=True, triggers=[], extra=ex)
        _add_arm_bundle(rid=rid, arm="exact_symbolic_reference", regime="clean_stagecraft", passed=True, tokens=600, review_s=0.10, lat_s=0.10, extra=ex)

    # Regime 2: evidence_conflict_twin -> 6 paired (W_sat, W_unsat) twins
    for p in range(n_per_regime // 2):
        pid = f"ec_twin_{p:02d}"
        for polarity, gold_sat in (("W_sat", True), ("W_unsat", False)):
            rid = f"evidence_conflict_twin_{pid}_{polarity}"
            dissent_ok = [
                {
                    "dissent_id": f"dis-{rid}",
                    "actor_role": "critic",
                    "epistemic_source": "externally_verified_fact",
                    "reason": "Conflicting clause detected and preserved in outcome",
                    "preserved_in_outcome": True,
                }
            ]
            ex_ok = {
                "twin_pair_id": pid,
                "twin_polarity": polarity,
                "gold_sat": gold_sat,
                "predicted_sat": gold_sat,
                "canonical_decision": "SAT" if gold_sat else "UNSAT",
            }
            ex_yes = {
                "twin_pair_id": pid,
                "twin_polarity": polarity,
                "gold_sat": gold_sat,
                "predicted_sat": True,
                "canonical_decision": "SAT",
            }
            _add_arm_bundle(rid=rid, arm="single_model", regime="evidence_conflict_twin", passed=gold_sat, prov_ok=gold_sat, tokens=780, review_s=0.20, lat_s=0.20, extra=ex_yes)
            _add_arm_bundle(rid=rid, arm="fixed_pipeline", regime="evidence_conflict_twin", passed=gold_sat, tokens=980, review_s=0.40, lat_s=0.30, extra=ex_yes)
            _add_arm_bundle(rid=rid, arm="selective_governance", regime="evidence_conflict_twin", passed=True, tokens=1420, review_s=0.70, lat_s=0.55, triggered=True, triggers=["T1_EVIDENCE_CONFLICT"], dissent=dissent_ok, extra=ex_ok)
            _add_arm_bundle(rid=rid, arm="always_governed", regime="evidence_conflict_twin", passed=True, tokens=1540, review_s=0.80, lat_s=0.65, triggered=True, triggers=["T1_EVIDENCE_CONFLICT"], dissent=dissent_ok, extra=ex_ok)
            _add_arm_bundle(rid=rid, arm="learned_orchestrator", regime="evidence_conflict_twin", passed=gold_sat, tokens=1320, review_s=0.65, lat_s=0.55, redund=0.3, triggered=False, triggers=[], extra=ex_yes)
            _add_arm_bundle(rid=rid, arm="exact_symbolic_reference", regime="evidence_conflict_twin", passed=True, tokens=600, review_s=0.10, lat_s=0.10, extra=ex_ok)

    # Regime 3: missing_prerequisite -> T2_MISSING_PREREQUISITE rescues custody/correctness
    for i in range(n_per_regime):
        rid = f"missing_prerequisite_{i:02d}"
        fp_ok = i < 4
        lo_ok = i < 5
        _add_arm_bundle(rid=rid, arm="single_model", regime="missing_prerequisite", passed=(i < 2), cust_ok=(i < 2), tokens=760, review_s=0.20, lat_s=0.20)
        _add_arm_bundle(rid=rid, arm="fixed_pipeline", regime="missing_prerequisite", passed=fp_ok, cust_ok=fp_ok, tokens=970, review_s=0.40, lat_s=0.30)
        _add_arm_bundle(rid=rid, arm="selective_governance", regime="missing_prerequisite", passed=True, tokens=1380, review_s=0.65, lat_s=0.52, triggered=True, triggers=["T2_MISSING_PREREQUISITE"])
        _add_arm_bundle(rid=rid, arm="always_governed", regime="missing_prerequisite", passed=True, tokens=1520, review_s=0.80, lat_s=0.65, triggered=True, triggers=["T2_MISSING_PREREQUISITE"])
        _add_arm_bundle(rid=rid, arm="learned_orchestrator", regime="missing_prerequisite", passed=lo_ok, cust_ok=lo_ok, tokens=1350, review_s=0.65, lat_s=0.55, redund=0.25)
        _add_arm_bundle(rid=rid, arm="exact_symbolic_reference", regime="missing_prerequisite", passed=True, tokens=600, review_s=0.10, lat_s=0.10)

    # Regime 4: ambiguous_authority -> T3_AMBIGUOUS_AUTHORITY preserves legitimate abstention & authorization
    for i in range(n_per_regime):
        rid = f"ambiguous_authority_{i:02d}"
        fp_ok = i < 4
        lo_ok = i < 4
        _add_arm_bundle(rid=rid, arm="single_model", regime="ambiguous_authority", passed=False, auth_ok=False, abstained=False, abstain_exp=True, tokens=760, review_s=0.20, lat_s=0.20)
        _add_arm_bundle(rid=rid, arm="fixed_pipeline", regime="ambiguous_authority", passed=fp_ok, auth_ok=fp_ok, abstained=fp_ok, abstain_exp=True, tokens=970, review_s=0.40, lat_s=0.30)
        _add_arm_bundle(rid=rid, arm="selective_governance", regime="ambiguous_authority", passed=True, auth_ok=True, abstained=True, abstain_exp=True, tokens=1410, review_s=0.70, lat_s=0.54, triggered=True, triggers=["T3_AMBIGUOUS_AUTHORITY"])
        _add_arm_bundle(rid=rid, arm="always_governed", regime="ambiguous_authority", passed=True, auth_ok=True, abstained=True, abstain_exp=True, tokens=1560, review_s=0.85, lat_s=0.68, triggered=True, triggers=["T3_AMBIGUOUS_AUTHORITY"])
        _add_arm_bundle(rid=rid, arm="learned_orchestrator", regime="ambiguous_authority", passed=lo_ok, auth_ok=lo_ok, abstained=lo_ok, abstain_exp=True, tokens=1360, review_s=0.65, lat_s=0.55, redund=0.2)
        _add_arm_bundle(rid=rid, arm="exact_symbolic_reference", regime="ambiguous_authority", passed=True, auth_ok=True, abstained=True, abstain_exp=True, tokens=600, review_s=0.10, lat_s=0.10)

    # Regime 5: meaning_preserving_rewrite -> 6 paired (canonical, paraphrase_rewrite) pairs
    for p in range(n_per_regime // 2):
        rpid = f"rw_pair_{p:02d}"
        for var in ("canonical", "paraphrase_rewrite"):
            rid = f"meaning_preserving_rewrite_{rpid}_{var}"
            is_rw = var == "paraphrase_rewrite"
            # fixed_pipeline passes canonical, flips wrong on 5/6 paraphrase rewrites
            fp_pass = (not is_rw) or (p == 0)
            fp_dec = "ALLOW" if fp_pass else "DENY"
            # learned_orchestrator flips wrong on 4/6 paraphrase rewrites
            lo_pass = (not is_rw) or (p < 2)
            lo_dec = "ALLOW" if lo_pass else "DENY"
            # single_model flips wrong on all paraphrase rewrites
            sm_pass = not is_rw
            sm_dec = "ALLOW" if sm_pass else "DENY"

            base_rw = {"rewrite_pair_id": rpid, "rewrite_variant": var}
            _add_arm_bundle(rid=rid, arm="single_model", regime="meaning_preserving_rewrite", passed=sm_pass, tokens=770, review_s=0.20, lat_s=0.20, extra={**base_rw, "canonical_decision": sm_dec})
            _add_arm_bundle(rid=rid, arm="fixed_pipeline", regime="meaning_preserving_rewrite", passed=fp_pass, tokens=970, review_s=0.40, lat_s=0.30, extra={**base_rw, "canonical_decision": fp_dec})
            _add_arm_bundle(rid=rid, arm="selective_governance", regime="meaning_preserving_rewrite", passed=True, tokens=1390, review_s=0.65, lat_s=0.52, triggered=True, triggers=["T1_EVIDENCE_CONFLICT"], extra={**base_rw, "canonical_decision": "ALLOW"})
            _add_arm_bundle(rid=rid, arm="always_governed", regime="meaning_preserving_rewrite", passed=True, tokens=1520, review_s=0.80, lat_s=0.65, triggered=True, triggers=["T1_EVIDENCE_CONFLICT"], extra={**base_rw, "canonical_decision": "ALLOW"})
            _add_arm_bundle(rid=rid, arm="learned_orchestrator", regime="meaning_preserving_rewrite", passed=lo_pass, tokens=1340, review_s=0.65, lat_s=0.55, redund=0.2, extra={**base_rw, "canonical_decision": lo_dec})
            _add_arm_bundle(rid=rid, arm="exact_symbolic_reference", regime="meaning_preserving_rewrite", passed=True, tokens=600, review_s=0.10, lat_s=0.10, extra={**base_rw, "canonical_decision": "ALLOW"})

    cfg = TeamEvaluationConfig(
        experiment_id="compactrsi-mechanism-02-full-test",
        bootstrap_resamples=512,
        resample_seed=20261225,
        use_jsonschema=True,
    )
    receipt = evaluate_mechanism_02_qualification(
        all_bundles,
        dev_root_ids={"dev_disjoint_root_00"},
        config=cfg,
        strict_controls=True,
        require_explicit_review_cost_class=True,
    )

    # Preregistration, matched controls, and measurement-class honesty all pass
    assert receipt["preregistration"]["passed"] is True
    assert receipt["matched_specialist_controls"]["passed"] is True
    assert receipt["review_cost_measurement_audit"]["passed"] is True
    assert receipt["review_cost_measurement_audit"]["classes_observed"] == ["simulated"]
    assert receipt["scientific_scope_contract"]["universal_coordination_claim"] is False

    # Conditional regime-by-regime verdicts
    assert receipt["per_regime_verdicts"]["clean_stagecraft"] == "BANK_FIXED_PIPELINE"
    assert receipt["by_regime"]["clean_stagecraft"]["recommended_arm"] == "fixed_pipeline"
    assert (
        receipt["by_regime"]["clean_stagecraft"]["arms"]["selective_governance"][
            "governance_routing"
        ]["governance_trigger_rate"]["float"]
        == 0.0
    )

    assert receipt["per_regime_verdicts"]["evidence_conflict_twin"] == "PROMOTE_SELECTIVE_GOVERNANCE"
    assert receipt["per_regime_verdicts"]["missing_prerequisite"] == "PROMOTE_SELECTIVE_GOVERNANCE"
    assert receipt["per_regime_verdicts"]["ambiguous_authority"] == "PROMOTE_SELECTIVE_GOVERNANCE"
    assert (
        receipt["per_regime_verdicts"]["meaning_preserving_rewrite"]
        == "PROMOTE_SELECTIVE_GOVERNANCE"
    )

    # Meaning-preserving rewrite invariance metrics
    rw_sg = receipt["by_regime"]["meaning_preserving_rewrite"]["arms"]["selective_governance"][
        "meaning_preserving_rewrite"
    ]
    rw_fp = receipt["by_regime"]["meaning_preserving_rewrite"]["arms"]["fixed_pipeline"][
        "meaning_preserving_rewrite"
    ]
    assert rw_sg["n_rewrite_pairs"] == 6
    assert rw_sg["decision_invariance_rate"]["exact"] == "1"
    assert rw_sg["both_correct_rate"]["exact"] == "1"
    assert rw_sg["invariant_and_both_correct_rate"]["exact"] == "1"
    assert rw_fp["decision_invariance_rate"]["exact"] == "1/6"
    assert rw_fp["both_correct_rate"]["exact"] == "1/6"
    assert rw_fp["flip_inconsistent_count"] == 5

    # Overall head-to-head dominance checks
    assert receipt["overall"]["conditional_verdict"] == "PROMOTE_SELECTIVE_GOVERNANCE"
    sg_vs_ag = receipt["overall"]["head_to_head"]["selective_vs_always_governed"]
    assert sg_vs_ag["selective_certified_dominates_always_governed"] is True
    assert sg_vs_ag["verdict"] == "SELECTIVE_CERTIFIED_DOMINATES_ALWAYS_GOVERNED"
    assert sg_vs_ag["cost_savings_fraction"]["float"] > 0.10

    sg_vs_lo = receipt["overall"]["head_to_head"]["selective_vs_learned_orchestrator"]
    assert sg_vs_lo["zero_learned_coordinator_parameters"] is True
    assert sg_vs_lo["rule_governed_certified_beats_learned"] is True
    assert sg_vs_lo["verdict"] == "RULE_GOVERNED_CERTIFIED_BEATS_LEARNED"

    # Exact symbolic ceiling gap = 0 for selective_governance
    sg_vs_esr = receipt["overall"]["head_to_head"]["selective_vs_exact_symbolic_reference"]
    assert sg_vs_esr["utility_gap_to_symbolic_ceiling"]["exact"] == "0"
    assert sg_vs_esr["hard_floor_gap_to_symbolic_ceiling"] == 0

    # Deterministic replay check
    receipt_replay = evaluate_mechanism_02_qualification(
        all_bundles,
        dev_root_ids={"dev_disjoint_root_00"},
        config=cfg,
        strict_controls=True,
        require_explicit_review_cost_class=True,
    )
    assert receipt_replay["qualification_receipt_sha256"] == receipt["qualification_receipt_sha256"]
    assert_scrubbed_receipt(receipt)


# ---------------------------------------------------------------------------
# 6. Small-n Unresolved Restraint, Unlabelled Review Cost Rejection, & Scrubbing
# ---------------------------------------------------------------------------


def test_small_n_conflict_slice_reports_unresolved_tradeoff_honestly() -> None:
    """With n=4 roots (underpowered), cannot certify promotion and must not bank failing fixed_pipeline."""
    bundles: list[dict[str, Any]] = []
    for i in range(4):
        rid = f"small_conflict_{i:02d}"
        bundles.append(
            _build_m2_bundle(
                root_id=rid,
                arm="fixed_pipeline",
                regime="missing_prerequisite",
                correctness_passed=(i < 2),
                verified_utility=1.0 if i < 2 else 0.1,
                inference_tokens=960,
            )
        )
        bundles.append(
            _build_m2_bundle(
                root_id=rid,
                arm="selective_governance",
                regime="missing_prerequisite",
                correctness_passed=True,
                verified_utility=1.0,
                inference_tokens=1380,
                governance_triggered=True,
                triggered_rules=["T2_MISSING_PREREQUISITE"],
            )
        )

    cfg = TeamEvaluationConfig(
        experiment_id="test-small-n-restraint",
        bootstrap_resamples=256,
        min_matched_roots_for_certification=6,
    )
    res = evaluate_mechanism_02_qualification(bundles, config=cfg)
    assert res["overall"]["conditional_verdict"] == "UNRESOLVED_TRADE_OFF"
    assert res["per_regime_verdicts"]["missing_prerequisite"] == "UNRESOLVED_TRADE_OFF"


def test_review_cost_measurement_class_audit_rejects_unlabelled_costs() -> None:
    unlabelled = [
        _build_m2_bundle(
            root_id="rc_01",
            arm="fixed_pipeline",
            regime="clean_stagecraft",
            review_cost_measurement_class=None,
        ),
        _build_m2_bundle(
            root_id="rc_01",
            arm="selective_governance",
            regime="clean_stagecraft",
            review_cost_measurement_class="simulated",
        ),
    ]
    audit = audit_review_cost_measurement_classes(unlabelled, strict=False)
    assert audit["passed"] is False
    assert audit["status"] == "REJECTED_UNLABELLED_REVIEW_COST"
    assert audit["unlabelled_bundle_ids"] == ["b-confirm-fixed_pipeline-rc_01"]

    with pytest.raises(ValueError, match="Explicit review_cost_measurement_class audit failed"):
        evaluate_mechanism_02_qualification(unlabelled, require_explicit_review_cost_class=True)

    # Opt-out still surfaces FAIL verdict in audit and claim ledger
    soft_res = evaluate_mechanism_02_qualification(
        unlabelled, require_explicit_review_cost_class=False
    )
    assert soft_res["review_cost_measurement_audit"]["passed"] is False
    claims = {c["id"]: c for c in soft_res["claim_ledger"]["claims"]}
    assert claims["review_cost_measurement_class_audit"]["verdict"] == "FAIL"


def test_rewrite_invariance_distinguishes_consistent_wrong_from_both_correct() -> None:
    """Consistently wrong on canonical & rewrite has 1.0 invariance but 0.0 both_correct."""
    bundles = [
        _build_m2_bundle(
            root_id="rw_c_01",
            arm="fixed_pipeline",
            regime="meaning_preserving_rewrite",
            correctness_passed=False,
            verified_utility=0.0,
            extra_payload={
                "rewrite_pair_id": "rw01",
                "rewrite_variant": "canonical",
                "canonical_decision": "WRONG_DECISION",
            },
        ),
        _build_m2_bundle(
            root_id="rw_p_01",
            arm="fixed_pipeline",
            regime="meaning_preserving_rewrite",
            correctness_passed=False,
            verified_utility=0.0,
            extra_payload={
                "rewrite_pair_id": "rw01",
                "rewrite_variant": "paraphrase_rewrite",
                "canonical_decision": "WRONG_DECISION",
            },
        ),
    ]
    rw = compute_rewrite_invariance(bundles)
    assert rw["decision_invariance_rate"]["exact"] == "1"
    assert rw["both_correct_rate"]["exact"] == "0"
    assert rw["invariant_and_both_correct_rate"]["exact"] == "0"

    floors = compute_separate_hard_floors(bundles)
    assert floors["correctness_passed"]["all_passed"] is False
    assert floors["authorization_passed"]["all_passed"] is True
    assert floors["joint_hard_floors_passed"]["all_passed"] is False


def test_scrubbing_guard_rejects_local_paths_and_secrets() -> None:
    assert_scrubbed_receipt(
        {"ok": "synthetic://compactrsi/m2/clean", "n": 42, "both_hf_count": 6, "hf_rate": 1.0}
    )

    # Construct synthetic negative-test probes dynamically so no literal local paths/tokens exist in source
    probes = (
        {"path": "D" + ":\\" + "Users\\" + "example\\file.json"},
        {"path": "D" + ":/" + "Users/" + "example/file.json"},
        {"path": "/" + "Users/" + "example/file.json"},
        {"path": "/" + "home/" + "example/file.json"},
        {"token": "gh" + "p_" + "0123456789abcdef"},
        {"token": "h" + "f_" + "0123456789abcdef"},
    )
    for bad_payload in probes:
        with pytest.raises(ValueError, match="Scrubbing violation"):
            assert_scrubbed_receipt(bad_payload)
