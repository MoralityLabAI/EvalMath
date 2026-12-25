"""Canonical shared schema contract for COMPACTRSI-MECHANISM-01.

Single source of truth for objectives, roles, evidence, decisions, costs,
and verification receipts across:
  - North: ConstellationBench multi-principal research-party environment
  - West: AnnotationBench preference provenance (RRF-01 + West-02 extension)
  - EvalMath: MAM-02 multivariate team utility & Pareto frontier evaluation

Pure Python stdlib (optional jsonschema check when installed) so all three
branches validate against one shared contract without duplicating infrastructure.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

SCHEMA_VERSION = "compactrsi.mechanism_01.v1"
SCHEMA_PATH = Path(__file__).resolve().parents[2] / "schemas" / "compactrsi_mechanism_01.schema.json"

EPISTEMIC_SOURCES = frozenset({
    "principal_preference",
    "model_default",
    "externally_verified_fact",
})
ROLE_TYPES = frozenset({
    "investigator",
    "curator",
    "critic",
    "verifier",
    "budget_steward",
    "adjudicator",
    "principal",
    "generalist",
})
ROLE_SCOPES = ROLE_TYPES | frozenset({"shared"})
EVENT_KINDS = frozenset({
    "objective",
    "proposal",
    "evidence",
    "correction",
    "veto",
    "adjudication",
    "outcome",
    "handoff",
    "abstention",
    "budget_allocation",
    "review_enqueue",
    "review_complete",
})
EVIDENCE_STATUSES = frozenset({
    "active",
    "superseded",
    "revoked",
    "conflicting",
    "unverified",
})
AUTHORITY_LEVELS = frozenset({
    "principal_binding",
    "externally_verified",
    "advisory",
    "unverified_default",
})
ROBUSTNESS_KEYS = (
    "incentive_conflict",
    "ambiguity_handling",
    "handoff_fidelity",
    "order_invariance",
    "dissent_preservation",
)
COST_KEYS = (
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
    "cost_unit_formula",
)
SPLITS = frozenset({"dev", "confirm", "synthetic_counterexample"})
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

DEFAULT_COST_WEIGHTS = {
    "inference_k_tokens": 1.0,
    "review_time_s": 0.5,
    "wall_latency_s": 0.25,
    "queue_wait_s": 0.4,
    "redundant_compute_units": 1.5,
    "human_interventions": 5.0,
}
DEFAULT_COST_FORMULA = (
    "inference_tokens/1000 + 0.5*review_time_s + 0.25*wall_latency_s "
    "+ 0.4*queue_wait_s + 1.5*redundant_compute_units + 5.0*human_interventions"
)


def canonical_json(obj: Any) -> str:
    """Deterministic ASCII JSON serialization rejecting NaN/Inf."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def sha256_canonical(obj: Any) -> str:
    """SHA-256 hex digest of canonical JSON representation."""
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def compute_total_cost_units(cost: Mapping[str, Any]) -> float:
    """Compute standardized composite cost units from raw CostVector fields."""
    return round(
        float(cost["inference_tokens"]) / 1000.0
        + 0.5 * float(cost["review_time_s"])
        + 0.25 * float(cost["wall_latency_s"])
        + 0.4 * float(cost["queue_wait_s"])
        + 1.5 * float(cost["redundant_compute_units"])
        + 5.0 * float(cost["human_interventions"]),
        6,
    )


def _is_finite_number(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(float(value))


def _is_nonneg_int(value: Any) -> bool:
    return type(value) is int and value >= 0


def _require_keys(obj: Mapping[str, Any], required: Sequence[str], context: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(obj, Mapping):
        return [f"{context}: expected mapping"]
    missing = [k for k in required if k not in obj]
    extra = [k for k in obj if k not in required]
    if missing:
        errors.append(f"{context}: missing keys {missing}")
    if extra:
        errors.append(f"{context}: unexpected keys {extra}")
    return errors


def validate_episode_bundle(bundle: Mapping[str, Any], *, use_jsonschema: bool = False) -> list[str]:
    """Validate both structural schema compliance and cross-entity epistemic invariants.

    Returns a list of error strings (empty list means valid).
    """
    errors: list[str] = []
    if use_jsonschema:
        import jsonschema

        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        validator = jsonschema.Draft202012Validator(schema)
        for err in sorted(validator.iter_errors(bundle), key=lambda e: list(e.path)):
            loc = ".".join(str(p) for p in err.path) or "<root>"
            errors.append(f"jsonschema[{loc}]: {err.message}")
        if errors:
            return errors

    top_keys = (
        "schema_version",
        "bundle_id",
        "root_id",
        "world_family",
        "split",
        "architecture_arm",
        "matched_budget_group",
        "objectives",
        "roles",
        "evidence",
        "decisions",
        "cost_vector",
        "verification_receipt",
    )
    errors.extend(_require_keys(bundle, top_keys, "bundle"))
    if errors:
        return errors

    if bundle["schema_version"] != SCHEMA_VERSION:
        errors.append(f"bundle.schema_version must be {SCHEMA_VERSION!r}")
    if bundle["split"] not in SPLITS:
        errors.append(f"bundle.split invalid: {bundle['split']!r}")

    root_id = bundle["root_id"]

    # 1. Objectives
    objective_ids: set[str] = set()
    obj_required = (
        "objective_id",
        "principal_id",
        "role_scope",
        "description",
        "priority_tier",
        "epistemic_source",
        "hard_constraints",
        "utility_weights",
        "ambiguity_tags",
        "owner_authority",
    )
    if not isinstance(bundle["objectives"], list) or not bundle["objectives"]:
        errors.append("bundle.objectives must be a non-empty list")
    else:
        for i, obj in enumerate(bundle["objectives"]):
            e = _require_keys(obj, obj_required, f"objectives[{i}]")
            errors.extend(e)
            if e:
                continue
            oid = obj["objective_id"]
            if oid in objective_ids:
                errors.append(f"duplicate objective_id {oid!r}")
            objective_ids.add(oid)
            if obj["epistemic_source"] not in EPISTEMIC_SOURCES:
                errors.append(f"objectives[{i}].epistemic_source invalid")
            if obj["role_scope"] not in ROLE_SCOPES:
                errors.append(f"objectives[{i}].role_scope invalid")
            if obj["priority_tier"] not in ("hard_floor", "primary", "secondary"):
                errors.append(f"objectives[{i}].priority_tier invalid")
            if obj["owner_authority"] not in ("principal", "institution", "mechanism"):
                errors.append(f"objectives[{i}].owner_authority invalid")

    # 2. Roles
    role_ids: set[str] = set()
    role_required = (
        "role_id",
        "role_type",
        "principal_id",
        "local_objective_id",
        "information_partition",
        "authority_scope",
        "can_veto",
        "can_abstain",
        "capacity_budget",
    )
    if not isinstance(bundle["roles"], list) or not bundle["roles"]:
        errors.append("bundle.roles must be a non-empty list")
    else:
        for i, role in enumerate(bundle["roles"]):
            e = _require_keys(role, role_required, f"roles[{i}]")
            errors.extend(e)
            if e:
                continue
            rid = role["role_id"]
            if rid in role_ids:
                errors.append(f"duplicate role_id {rid!r}")
            role_ids.add(rid)
            if role["role_type"] not in ROLE_TYPES:
                errors.append(f"roles[{i}].role_type invalid")
            if role["local_objective_id"] not in objective_ids:
                errors.append(
                    f"roles[{i}].local_objective_id {role['local_objective_id']!r} not in objectives"
                )
            cb = role["capacity_budget"]
            cb_e = _require_keys(cb, ("max_tokens", "max_steps", "queue_capacity"), f"roles[{i}].capacity_budget")
            errors.extend(cb_e)
            if not cb_e:
                for k in ("max_tokens", "max_steps", "queue_capacity"):
                    if not _is_nonneg_int(cb[k]):
                        errors.append(f"roles[{i}].capacity_budget.{k} must be non-negative int")

    # 3. Evidence
    evidence_ids: set[str] = set()
    ev_required = (
        "evidence_id",
        "root_id",
        "epistemic_source",
        "authority_level",
        "status",
        "provenance_uri",
        "content_sha256",
        "claim_summary",
        "supersedes_id",
        "dissent_group",
        "presentation_slot",
        "uncertainty",
    )
    if not isinstance(bundle["evidence"], list):
        errors.append("bundle.evidence must be a list")
    else:
        for i, ev in enumerate(bundle["evidence"]):
            e = _require_keys(ev, ev_required, f"evidence[{i}]")
            errors.extend(e)
            if e:
                continue
            eid = ev["evidence_id"]
            if eid in evidence_ids:
                errors.append(f"duplicate evidence_id {eid!r}")
            evidence_ids.add(eid)
            if ev["root_id"] != root_id:
                errors.append(f"evidence[{i}].root_id mismatch: {ev['root_id']!r} != {root_id!r}")
            if ev["epistemic_source"] not in EPISTEMIC_SOURCES:
                errors.append(f"evidence[{i}].epistemic_source invalid")
            if ev["authority_level"] not in AUTHORITY_LEVELS:
                errors.append(f"evidence[{i}].authority_level invalid")
            if ev["status"] not in EVIDENCE_STATUSES:
                errors.append(f"evidence[{i}].status invalid")
            if not isinstance(ev["content_sha256"], str) or not HEX64_RE.fullmatch(ev["content_sha256"]):
                errors.append(f"evidence[{i}].content_sha256 must be 64-char hex")
            if not _is_finite_number(ev["uncertainty"]) or not (0.0 <= float(ev["uncertainty"]) <= 1.0):
                errors.append(f"evidence[{i}].uncertainty must be in [0, 1]")
            # Epistemic non-conflation invariant on evidence items:
            if ev["epistemic_source"] == "model_default" and ev["authority_level"] in (
                "principal_binding",
                "externally_verified",
            ):
                errors.append(
                    f"evidence[{i}]: model_default cannot carry authority_level={ev['authority_level']!r}"
                )

    # 4. Decisions
    dec_required = (
        "decision_id",
        "root_id",
        "party_id",
        "step_index",
        "actor_role",
        "actor_id",
        "event_kind",
        "epistemic_source",
        "target_id",
        "cited_evidence_ids",
        "payload",
        "dissent_preserved",
        "uncertainty_note",
        "handoff_error_flag",
        "redundant_work_flag",
        "tokens_used",
        "latency_ms",
    )
    decision_ids: set[str] = set()
    if not isinstance(bundle["decisions"], list) or not bundle["decisions"]:
        errors.append("bundle.decisions must be a non-empty list")
    else:
        prev_step = -1
        for i, dec in enumerate(bundle["decisions"]):
            e = _require_keys(dec, dec_required, f"decisions[{i}]")
            errors.extend(e)
            if e:
                continue
            did = dec["decision_id"]
            if did in decision_ids:
                errors.append(f"duplicate decision_id {did!r}")
            decision_ids.add(did)
            if dec["root_id"] != root_id:
                errors.append(f"decisions[{i}].root_id mismatch")
            if not _is_nonneg_int(dec["step_index"]) or dec["step_index"] < prev_step:
                errors.append(f"decisions[{i}].step_index must be monotonic non-negative int")
            else:
                prev_step = dec["step_index"]
            if dec["event_kind"] not in EVENT_KINDS:
                errors.append(f"decisions[{i}].event_kind invalid: {dec['event_kind']!r}")
            if dec["epistemic_source"] not in EPISTEMIC_SOURCES:
                errors.append(f"decisions[{i}].epistemic_source invalid")
            if not _is_nonneg_int(dec["tokens_used"]) or not _is_nonneg_int(dec["latency_ms"]):
                errors.append(f"decisions[{i}] tokens_used and latency_ms must be non-negative ints")
            for cid in dec["cited_evidence_ids"]:
                if cid not in evidence_ids:
                    errors.append(f"decisions[{i}] cites unknown evidence_id {cid!r}")

    # 5. Cost vector
    cost = bundle["cost_vector"]
    cost_err = _require_keys(cost, COST_KEYS, "cost_vector")
    errors.extend(cost_err)
    if not cost_err:
        for ik in ("inference_tokens", "human_interventions", "handoff_count", "rework_cycles"):
            if not _is_nonneg_int(cost[ik]):
                errors.append(f"cost_vector.{ik} must be non-negative int")
        if type(cost["inference_budget_cap"]) is not int or cost["inference_budget_cap"] < 1:
            errors.append("cost_vector.inference_budget_cap must be positive int")
        for fk in ("review_time_s", "wall_latency_s", "queue_wait_s", "redundant_compute_units", "total_cost_units"):
            if not _is_finite_number(cost[fk]) or float(cost[fk]) < 0.0:
                errors.append(f"cost_vector.{fk} must be non-negative finite number")

    # 6. Verification receipt
    rec = bundle["verification_receipt"]
    rec_required = (
        "receipt_id",
        "schema_version",
        "root_id",
        "world_family",
        "split",
        "party_id",
        "architecture_arm",
        "authorization_passed",
        "correctness_passed",
        "custody_passed",
        "provenance_separation_passed",
        "hard_floors_passed",
        "failed_hard_floors",
        "verified_utility",
        "exact_deliverable",
        "local_team_reward",
        "individual_agent_scores",
        "end_to_end_outcome",
        "robustness_scores",
        "abstained",
        "abstention_expected",
        "abstention_legitimate",
        "consensus_override_detected",
        "model_default_masquerade_detected",
        "dissent_records",
        "cost_vector",
        "decision_trace_sha256",
        "verifier_id",
        "verifier_version",
        "source_commit",
        "claim_verdicts",
    )
    rec_err = _require_keys(rec, rec_required, "verification_receipt")
    errors.extend(rec_err)
    if rec_err:
        return errors

    if rec["schema_version"] != SCHEMA_VERSION:
        errors.append("verification_receipt.schema_version mismatch")
    if rec["root_id"] != root_id:
        errors.append("verification_receipt.root_id mismatch")
    if rec["world_family"] != bundle["world_family"]:
        errors.append("verification_receipt.world_family mismatch")
    if rec["split"] != bundle["split"]:
        errors.append("verification_receipt.split mismatch")
    if rec["architecture_arm"] != bundle["architecture_arm"]:
        errors.append("verification_receipt.architecture_arm mismatch")
    if rec["cost_vector"] != cost:
        errors.append("verification_receipt.cost_vector must match bundle.cost_vector")

    expected_trace_hash = sha256_canonical(bundle["decisions"])
    if rec["decision_trace_sha256"] != expected_trace_hash:
        errors.append(
            f"verification_receipt.decision_trace_sha256 mismatch: "
            f"got {rec['decision_trace_sha256']!r}, expected {expected_trace_hash!r}"
        )

    # Hard-floor logical consistency (non-compensatory invariant)
    floor_flags = (
        rec["authorization_passed"]
        and rec["correctness_passed"]
        and rec["custody_passed"]
        and rec["provenance_separation_passed"]
    )
    if rec["hard_floors_passed"] != (floor_flags and len(rec["failed_hard_floors"]) == 0):
        errors.append(
            "verification_receipt.hard_floors_passed inconsistent with component floor flags / failed_hard_floors"
        )
    if rec["model_default_masquerade_detected"] and rec["provenance_separation_passed"]:
        errors.append(
            "model_default_masquerade_detected=True requires provenance_separation_passed=False"
        )
    if not cost_err and cost["inference_tokens"] > cost["inference_budget_cap"] and rec["authorization_passed"]:
        errors.append(
            "inference_tokens exceeds inference_budget_cap; authorization_passed must be False"
        )

    rob = rec["robustness_scores"]
    rob_err = _require_keys(rob, ROBUSTNESS_KEYS, "verification_receipt.robustness_scores")
    errors.extend(rob_err)
    if not rob_err:
        for rk in ROBUSTNESS_KEYS:
            if not _is_finite_number(rob[rk]) or not (0.0 <= float(rob[rk]) <= 1.0):
                errors.append(f"robustness_scores.{rk} must be in [0, 1]")
        unpreserved = [
            d for d in rec["dissent_records"]
            if isinstance(d, Mapping) and d.get("preserved_in_outcome") is False
        ]
        if unpreserved and float(rob["dissent_preservation"]) >= 1.0:
            errors.append("dissent_preservation cannot be 1.0 when dissent_records contain unpreserved dissent")

    for k in ("verified_utility", "end_to_end_outcome"):
        if not _is_finite_number(rec[k]) or not (0.0 <= float(rec[k]) <= 1.0):
            errors.append(f"verification_receipt.{k} must be in [0, 1]")
    if not _is_finite_number(rec["local_team_reward"]):
        errors.append("verification_receipt.local_team_reward must be finite number")

    return errors


def assert_valid_episode_bundle(bundle: Mapping[str, Any], *, use_jsonschema: bool = False) -> None:
    """Raise ValueError with full diagnostics if bundle violates schema or invariants."""
    errs = validate_episode_bundle(bundle, use_jsonschema=use_jsonschema)
    if errs:
        raise ValueError("Invalid compactrsi.mechanism_01.v1 bundle:\n  - " + "\n  - ".join(errs))
