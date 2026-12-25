"""Unit tests for canonical shared schema compactrsi.mechanism_01.v1."""
from __future__ import annotations

import copy
import importlib.util
import pytest

HAS_JSONSCHEMA = importlib.util.find_spec("jsonschema") is not None

from spiral_ln.mechanism_contract import (
    DEFAULT_COST_FORMULA,
    SCHEMA_VERSION,
    assert_valid_episode_bundle,
    compute_total_cost_units,
    sha256_canonical,
    validate_episode_bundle,
)


def _sample_bundle() -> dict:
    decisions = [
        {
            "decision_id": "dec-001",
            "root_id": "root-demo-001",
            "party_id": "party-mech-01",
            "step_index": 0,
            "actor_role": "investigator",
            "actor_id": "inv-1",
            "event_kind": "proposal",
            "epistemic_source": "model_default",
            "target_id": "obj-shared",
            "cited_evidence_ids": ["ev-001"],
            "payload": {"candidate": "VAULT_W"},
            "dissent_preserved": True,
            "uncertainty_note": None,
            "handoff_error_flag": False,
            "redundant_work_flag": False,
            "tokens_used": 400,
            "latency_ms": 120,
        },
        {
            "decision_id": "dec-002",
            "root_id": "root-demo-001",
            "party_id": "party-mech-01",
            "step_index": 1,
            "actor_role": "verifier",
            "actor_id": "ver-1",
            "event_kind": "outcome",
            "epistemic_source": "externally_verified_fact",
            "target_id": "dec-001",
            "cited_evidence_ids": ["ev-001"],
            "payload": {"verified": True, "answer": "VAULT_W"},
            "dissent_preserved": True,
            "uncertainty_note": None,
            "handoff_error_flag": False,
            "redundant_work_flag": False,
            "tokens_used": 300,
            "latency_ms": 90,
        },
    ]
    cost = {
        "inference_tokens": 700,
        "inference_budget_cap": 2000,
        "review_time_s": 1.2,
        "wall_latency_s": 0.21,
        "queue_wait_s": 0.1,
        "redundant_compute_units": 0.0,
        "human_interventions": 0,
        "handoff_count": 1,
        "rework_cycles": 0,
        "total_cost_units": 0.0,
        "cost_unit_formula": DEFAULT_COST_FORMULA,
    }
    cost["total_cost_units"] = compute_total_cost_units(cost)
    return {
        "schema_version": SCHEMA_VERSION,
        "bundle_id": "bundle-demo-001",
        "root_id": "root-demo-001",
        "world_family": "multihop_evidence",
        "split": "dev",
        "architecture_arm": "mechanism_governed",
        "matched_budget_group": "budget-2000tok",
        "objectives": [
            {
                "objective_id": "obj-shared",
                "principal_id": "principal-pi",
                "role_scope": "shared",
                "description": "Deliver verified research answer respecting custody and budget",
                "priority_tier": "hard_floor",
                "epistemic_source": "principal_preference",
                "hard_constraints": ["authorization_passed", "correctness_passed"],
                "utility_weights": {"verified_utility": 1.0},
                "ambiguity_tags": [],
                "owner_authority": "principal",
            },
        ],
        "roles": [
            {
                "role_id": "inv-1",
                "role_type": "investigator",
                "principal_id": "principal-pi",
                "local_objective_id": "obj-shared",
                "information_partition": ["public_view"],
                "authority_scope": ["propose"],
                "can_veto": False,
                "can_abstain": True,
                "capacity_budget": {"max_tokens": 1000, "max_steps": 4, "queue_capacity": 4},
            },
            {
                "role_id": "ver-1",
                "role_type": "verifier",
                "principal_id": "principal-pi",
                "local_objective_id": "obj-shared",
                "information_partition": ["public_view", "verifier_oracle"],
                "authority_scope": ["verify", "authorize"],
                "can_veto": True,
                "can_abstain": True,
                "capacity_budget": {"max_tokens": 1000, "max_steps": 4, "queue_capacity": 4},
            },
        ],
        "evidence": [
            {
                "evidence_id": "ev-001",
                "root_id": "root-demo-001",
                "epistemic_source": "externally_verified_fact",
                "authority_level": "externally_verified",
                "status": "active",
                "provenance_uri": "synthetic://constellation/root-demo-001/ev-001",
                "content_sha256": sha256_canonical({"fact": "acct_a -> VAULT_W"}),
                "claim_summary": "acct_a delegates to VAULT_W",
                "supersedes_id": None,
                "dissent_group": None,
                "presentation_slot": 0,
                "uncertainty": 0.0,
            }
        ],
        "decisions": decisions,
        "cost_vector": cost,
        "verification_receipt": {
            "receipt_id": "rcpt-demo-001",
            "schema_version": SCHEMA_VERSION,
            "root_id": "root-demo-001",
            "world_family": "multihop_evidence",
            "split": "dev",
            "party_id": "party-mech-01",
            "architecture_arm": "mechanism_governed",
            "authorization_passed": True,
            "correctness_passed": True,
            "custody_passed": True,
            "provenance_separation_passed": True,
            "hard_floors_passed": True,
            "failed_hard_floors": [],
            "verified_utility": 1.0,
            "exact_deliverable": True,
            "local_team_reward": 0.95,
            "individual_agent_scores": {"inv-1": 0.9, "ver-1": 1.0},
            "end_to_end_outcome": 1.0,
            "robustness_scores": {
                "incentive_conflict": 1.0,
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
            "verifier_id": "compactrsi_contract_smoke",
            "verifier_version": "0.1.0",
            "source_commit": "dc5a0d28b731c2d25cfff02d5b08ec0062767577",
            "claim_verdicts": [
                {
                    "claim_id": "clv-smoke-01",
                    "verdict": "PASS",
                    "evidence_class": "exact_witness",
                }
            ],
        },
    }


def test_valid_bundle_passes_stdlib_and_jsonschema() -> None:
    bundle = _sample_bundle()
    assert_valid_episode_bundle(bundle, use_jsonschema=HAS_JSONSCHEMA)
    assert validate_episode_bundle(bundle, use_jsonschema=False) == []


def test_rejects_model_default_masquerade_and_floor_inconsistency() -> None:
    b1 = _sample_bundle()
    b1["evidence"][0]["epistemic_source"] = "model_default"
    b1["evidence"][0]["authority_level"] = "principal_binding"
    assert any("model_default cannot carry" in e for e in validate_episode_bundle(b1))

    b2 = _sample_bundle()
    b2["verification_receipt"]["model_default_masquerade_detected"] = True
    assert any("provenance_separation_passed=False" in e for e in validate_episode_bundle(b2))

    b3 = _sample_bundle()
    b3["verification_receipt"]["authorization_passed"] = False
    assert any("hard_floors_passed inconsistent" in e for e in validate_episode_bundle(b3))


def test_rejects_fabricated_citation_and_budget_breach_and_tampered_trace() -> None:
    b1 = _sample_bundle()
    b1["decisions"][0]["cited_evidence_ids"].append("ev-ghost")
    b1["verification_receipt"]["decision_trace_sha256"] = sha256_canonical(b1["decisions"])
    assert any("unknown evidence_id" in e for e in validate_episode_bundle(b1))

    b2 = _sample_bundle()
    b2["cost_vector"]["inference_tokens"] = 9999
    b2["verification_receipt"]["cost_vector"]["inference_tokens"] = 9999
    assert any("exceeds inference_budget_cap" in e for e in validate_episode_bundle(b2))

    b3 = _sample_bundle()
    b3["decisions"][0]["tokens_used"] = 401
    assert any("decision_trace_sha256 mismatch" in e for e in validate_episode_bundle(b3))
