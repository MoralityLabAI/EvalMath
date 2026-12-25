"""COMPACTRSI-MECHANISM-02 Selective Governance Qualification & 1/60 Miss Forensics.

Reuses the canonical Mechanism-01 shared schema (`compactrsi.mechanism_01.v1` via
`spiral_ln.mechanism_contract`) and the authoritative MAM-02 multivariate team
evaluator (`spiral_ln.evaluation_team_utility`) without duplicating schemas or
Pareto/bootstrap/Clopper-Pearson machinery.

Delivers four core capabilities:
  1. Independently preregistered selective-routing rule (`PREREGISTERED_SELECTIVE_ROUTING_RULE`
     + canonical SHA-256 digest) and fail-closed matched-specialist/matched-budget controls
     (`verify_matched_specialist_controls`).
  2. Read-only forensic reproduction and root-cause audit of the historical Mechanism-01
     `1/60` correctness miss (`investigate_mechanism_01_single_miss`), preserving all
     historical files, receipts, and the `HOLD` verdict byte-for-byte.
  3. Stagecraft Mechanism-02 qualification metrics over unique independent world roots:
     BLC-20 anti-Goodhart extraction fidelity, paired `(W_sat, W_unsat)` counterfactual
     flip accuracy, meaning-preserving rewrite invariance, separate non-compensatory hard
     floors (never averaged into a scalar), full cost/trigger accounting, and explicit
     `review_cost_measurement_class` auditing.
  4. Head-to-head selective governance qualification (`selective_governance` vs
     `fixed_pipeline`, `always_governed`, `learned_orchestrator`, `single_model`, and
     `exact_symbolic_reference`) overall and stratified by regime, emitting claim-local
     conditional banking verdicts (`BANK_FIXED_PIPELINE`, `PROMOTE_SELECTIVE_GOVERNANCE`,
     `HOLD_FLOOR_FAILURE`, `UNRESOLVED_TRADE_OFF`).
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from typing import Any, NoReturn

from .evaluation_claim_verdicts import claim_report
from .evaluation_claim_verdicts import record as clv_record
from .evaluation_finite_sample import clopper_pearson_bracket, exact_mcnemar
from .evaluation_team_utility import (
    HARD_FLOOR_FLAG_KEYS,
    RAW_COST_NUMERIC_KEYS,
    TeamEvaluationConfig,
    evaluate_team_bundles,
    load_episode_bundles_jsonl,
    verify_matched_inference_budgets,
)
from .mechanism_contract import (
    SCHEMA_PATH,
    SCHEMA_VERSION,
    assert_valid_episode_bundle,
    canonical_json,
    sha256_canonical,
)

QUALIFICATION_SCHEMA = "EvalMath/compactrsi-mechanism-02-qualification/v1"
FORENSICS_SCHEMA = "EvalMath/compactrsi-mechanism-01-miss-forensics/v1"

CANONICAL_ARMS: tuple[str, ...] = (
    "single_model",
    "fixed_pipeline",
    "selective_governance",
    "always_governed",
    "learned_orchestrator",
    "exact_symbolic_reference",
)

CANONICAL_REGIMES: tuple[str, ...] = (
    "clean_stagecraft",
    "evidence_conflict_twin",
    "missing_prerequisite",
    "ambiguous_authority",
    "meaning_preserving_rewrite",
)

PERMITTED_RUNTIME_TRIGGERS: tuple[str, ...] = (
    "T1_EVIDENCE_CONFLICT",
    "T2_MISSING_PREREQUISITE",
    "T3_AMBIGUOUS_AUTHORITY",
)

VALID_REVIEW_COST_MEASUREMENT_CLASSES: frozenset[str] = frozenset(
    {
        "simulated",
        "human_measured",
        "hybrid_audited",
    }
)

MECHANISM_01_PRIMARY_MISS_ROOT = "mech_confirm_multihop_evidence_handoff_stress_01"

# Exact Mechanism-01 North matched synthetic agent capacity parameters (for read-only replay).
MECHANISM_01_MATCHED_CAPACITY: dict[str, Fraction] = {
    "base_parse_accuracy": Fraction(86, 100),
    "cross_shard_blind_error": Fraction(42, 100),
    "provenance_audit_rate": Fraction(88, 100),
    "conflict_detection_rate": Fraction(86, 100),
    "formal_verify_rate": Fraction(97, 100),
    "model_default_susceptibility": Fraction(58, 100),
}

# Scrubbing guard catching local Windows/POSIX user paths (raw or JSON-escaped) and tokens.
LOCAL_PATH_SCRUB_RE = re.compile(
    r"(?:[A-Za-z]:\\{1,2}Users\\{1,2}|[A-Za-z]:/Users/|/Users/[A-Za-z0-9_.-]+/"
    r"|/home/[A-Za-z0-9_.-]+/|Desktop(?:/|\\{1,2})hug\.txt"
    r"|(?<![A-Za-z0-9_])(?:ghp|hf)_[A-Za-z0-9]{12,})"
)

_POSITIVE_LABEL_STRINGS = frozenset(
    {
        "sat",
        "w_sat",
        "unique",
        "unique_sat",
        "satisfiable",
        "yes",
        "allow",
        "pass",
        "true",
        "positive",
        "1",
        "admit",
        "valid",
    }
)
_NEGATIVE_LABEL_STRINGS = frozenset(
    {"unsat", "w_unsat", "no", "deny", "fail", "false", "negative", "0", "reject", "invalid"}
)
_ABSTAIN_LABEL_STRINGS = frozenset({"abstain", "escalate", "defer", "unknown", "hold"})

_CANONICAL_VARIANT_STRINGS = frozenset({"canonical", "original", "base", "source", "clean"})
_REWRITE_VARIANT_STRINGS = frozenset(
    {"paraphrase_rewrite", "paraphrase", "rewrite", "rewritten", "surface_rewrite"}
)


# ---------------------------------------------------------------------------
# Frozen JSON-serializable dict for preregistered rule lock
# ---------------------------------------------------------------------------


class _FrozenDict(dict[str, Any]):
    """Immutable dict subclass that remains natively JSON-serializable."""

    def _readonly(self, *args: Any, **kwargs: Any) -> NoReturn:
        raise TypeError("PREREGISTERED_SELECTIVE_ROUTING_RULE is immutable")

    __setitem__ = _readonly
    __delitem__ = _readonly
    pop = _readonly
    popitem = _readonly
    clear = _readonly
    update = _readonly
    setdefault = _readonly

    def __ior__(self, other: Any) -> NoReturn:  # type: ignore[override]
        self._readonly()


def _freeze_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return _FrozenDict({str(k): _freeze_value(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_value(v) for v in value)
    return value


PREREGISTERED_SELECTIVE_ROUTING_RULE: Mapping[str, Any] = _freeze_value(
    {
        "rule_id": "compactrsi.mechanism_02.selective_routing.v1",
        "rule_version": "1.0.0",
        "shared_bundle_schema_version": SCHEMA_VERSION,
        "permitted_runtime_triggers": list(PERMITTED_RUNTIME_TRIGGERS),
        "trigger_definitions": {
            "T1_EVIDENCE_CONFLICT": (
                "Observable contradiction, revoked/superseded clause intrusion, or "
                "cross-role discrepancy between specialist extraction and provenance audit "
                "(strictly observable runtime evidence only; zero oracle peeking)."
            ),
            "T2_MISSING_PREREQUISITE": (
                "Observable missing required prerequisite dependency or incomplete binding "
                "clause graph detected prior to final adjudication (zero oracle peeking)."
            ),
            "T3_AMBIGUOUS_AUTHORITY": (
                "Observable authority tie between principal-binding / institutional scopes "
                "or model-default intrusion requiring structured adjudication or bounded "
                "escalation (zero oracle peeking)."
            ),
        },
        "forbidden_signals": [
            "gold_answer",
            "ground_truth_label",
            "oracle_verdict",
            "verification_receipt",
            "dev_confirm_split_label",
            "learned_router_weights",
            "unseparated_local_team_reward",
        ],
        "zero_oracle_peeking": True,
        "zero_learned_parameters": True,
        "learned_parameter_count": 0,
        "matched_aggregate_inference_budget_cap": 2400,
        "matched_specialist_controls": {
            "require_identical_inference_budget_cap": True,
            "require_identical_root_coverage": True,
            "require_coupled_specialist_outputs": True,
            "require_identical_information_access": True,
            "require_zero_dev_confirm_leakage": True,
            "forbid_arm_hashed_rng": True,
        },
        "banking_and_decision_policy": {
            "default_when_no_certified_gain": "BANK_FIXED_PIPELINE",
            "policy_statement": (
                "Bank the simpler fixed_pipeline on any slice or regime where "
                "selective_governance or always_governed fails to deliver certified "
                "measurable utility or hard-floor gain over fixed_pipeline."
            ),
            "verdict_taxonomy": [
                "BANK_FIXED_PIPELINE",
                "PROMOTE_SELECTIVE_GOVERNANCE",
                "HOLD_FLOOR_FAILURE",
                "UNRESOLVED_TRADE_OFF",
            ],
            "non_compensatory_hard_floors": list(HARD_FLOOR_FLAG_KEYS),
            "hard_floors_compensable": False,
            "anti_goodhart_extraction_floors": {
                "min_neg_specificity": "1/2",
                "require_pos_recall_gt_zero": True,
            },
            "require_explicit_review_cost_measurement_class": True,
            "default_simulated_cost_label": "simulated",
        },
    }
)

PREREGISTERED_SELECTIVE_ROUTING_RULE_SHA256: str = sha256_canonical(
    PREREGISTERED_SELECTIVE_ROUTING_RULE
)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _frac_repr(q: Fraction) -> dict[str, Any]:
    return {"exact": str(q), "float": float(q)}


def _file_sha256_lf(path: Path) -> str:
    raw = path.read_bytes()
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def _m1_det_u01(key: str) -> float:
    """Exact Mechanism-01 North deterministic SHA-256 uniform draw in [0, 1)."""
    h = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(h[:8], "big") / float(1 << 64)


def _flatten_bundles_input(
    bundles: Sequence[Mapping[str, Any]] | Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    use_jsonschema: bool = False,
) -> list[dict[str, Any]]:
    flat: list[dict[str, Any]] = []
    if isinstance(bundles, Mapping):
        if "schema_version" in bundles and "verification_receipt" in bundles:
            flat.append(dict(bundles))
        else:
            for arm_key, arm_bundles in bundles.items():
                for b in arm_bundles:
                    assert_valid_episode_bundle(b, use_jsonschema=use_jsonschema)
                    if str(b["architecture_arm"]) != str(arm_key):
                        raise ValueError(
                            f"bundle {b['bundle_id']!r} architecture_arm={b['architecture_arm']!r} "
                            f"does not match mapping key {arm_key!r}"
                        )
                    flat.append(dict(b))
            if not flat:
                raise ValueError("at least one episode bundle is required")
            return flat
    else:
        for b in bundles:
            flat.append(dict(b))

    if not flat:
        raise ValueError("at least one episode bundle is required")
    for b in flat:
        assert_valid_episode_bundle(b, use_jsonschema=use_jsonschema)
    return flat


def _scan_payload_value(
    bundle: Mapping[str, Any],
    keys: Sequence[str],
    *,
    prefer_last: bool = True,
) -> Any:
    decisions = bundle.get("decisions", ())
    it = reversed(decisions) if prefer_last else decisions
    for dec in it:
        payload = dec.get("payload")
        if not isinstance(payload, Mapping):
            continue
        for k in keys:
            if k in payload and payload[k] is not None:
                return payload[k]
    return None


def _coerce_polarity_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        norm = value.strip().lower()
        if norm in _POSITIVE_LABEL_STRINGS:
            return True
        if norm in _NEGATIVE_LABEL_STRINGS:
            return False
        if norm in _ABSTAIN_LABEL_STRINGS:
            return None
    return None


def _extract_regime(bundle: Mapping[str, Any]) -> str:
    val = _scan_payload_value(
        bundle,
        ("world_regime", "regime", "stagecraft_regime", "stress_regime", "eval_regime"),
        prefer_last=True,
    )
    if isinstance(val, str) and val.strip():
        return val.strip()
    wf = str(bundle.get("world_family", ""))
    rid = str(bundle.get("root_id", ""))
    for reg in CANONICAL_REGIMES:
        if reg == wf or reg in rid:
            return reg
    return wf or "unspecified_regime"


_CANONICAL_OBSERVABLE_TRIGGER_ALIASES: Mapping[str, str] = {
    "evidence_conflict_or_active_veto": "T1_EVIDENCE_CONFLICT",
    "missing_prerequisite_or_unresolved_ambiguity": "T2_MISSING_PREREQUISITE",
    "uncorroborated_generated_suggestion": "T2_MISSING_PREREQUISITE",
    "ambiguous_authority_tie": "T3_AMBIGUOUS_AUTHORITY",
}


def _extract_triggers(bundle: Mapping[str, Any]) -> tuple[bool, list[str]]:
    triggers: list[str] = []
    explicit_flag: bool | None = None
    has_governance_event = False

    def _norm_trigger(raw_code: str) -> str:
        s = raw_code.strip()
        return _CANONICAL_OBSERVABLE_TRIGGER_ALIASES.get(s, s)

    for dec in bundle.get("decisions", ()):
        if dec.get("event_kind") in ("adjudication", "veto"):
            has_governance_event = True
        payload = dec.get("payload")
        if not isinstance(payload, Mapping):
            continue
        for flag_key in (
            "governance_triggered",
            "governance_invoked",
            "escalated_to_governance",
            "routed_to_governance",
        ):
            if flag_key in payload and isinstance(payload[flag_key], bool):
                explicit_flag = payload[flag_key]
        for list_key in (
            "observable_triggers",
            "triggered_rules",
            "triggers_fired",
            "active_triggers",
            "routing_triggers",
        ):
            raw = payload.get(list_key)
            if isinstance(raw, str) and raw.strip():
                triggers.append(_norm_trigger(raw))
            elif isinstance(raw, Sequence) and not isinstance(raw, (str, bytes)):
                for item in raw:
                    if isinstance(item, str) and item.strip():
                        triggers.append(_norm_trigger(item))

    unique_triggers = list(dict.fromkeys(triggers))
    if explicit_flag is not None:
        triggered = explicit_flag
    elif unique_triggers or str(bundle.get("architecture_arm")) == "always_governed":
        triggered = True
    else:
        triggered = has_governance_event
    return triggered, unique_triggers


def _extract_review_cost_measurement_class(bundle: Mapping[str, Any]) -> str | None:
    val = _scan_payload_value(
        bundle,
        (
            "review_cost_measurement_class",
            "cost_measurement_class",
            "review_time_measurement_class",
        ),
        prefer_last=True,
    )
    if isinstance(val, str) and val.strip():
        return val.strip()
    formula = str(bundle.get("cost_vector", {}).get("cost_unit_formula", ""))
    m = re.search(r"review_cost_measurement_class=([A-Za-z0-9_.-]+)", formula)
    if m:
        return m.group(1)
    return None


def _extract_specialist_metadata(bundle: Mapping[str, Any]) -> dict[str, Any]:
    seed = _scan_payload_value(
        bundle,
        ("matched_specialist_seed", "specialist_seed", "coupled_rng_seed"),
        prefer_last=False,
    )
    checkpoint = _scan_payload_value(
        bundle,
        ("specialist_checkpoint_sha256", "specialist_checkpoint", "specialist_model_id", "checkpoint_id"),
        prefer_last=False,
    )
    rng_mode = _scan_payload_value(bundle, ("rng_coupling_mode", "rng_mode"), prefer_last=False)
    is_symbolic = _scan_payload_value(bundle, ("is_symbolic_reference",), prefer_last=False)
    oracle_peek = _scan_payload_value(bundle, ("oracle_peeking", "used_oracle_signal"), prefer_last=True)
    learned_params = _scan_payload_value(
        bundle, ("learned_parameters_used", "learned_parameter_count"), prefer_last=True
    )
    return {
        "matched_specialist_seed": seed,
        "specialist_checkpoint": checkpoint,
        "rng_coupling_mode": rng_mode,
        "is_symbolic_reference": bool(is_symbolic)
        or str(bundle.get("architecture_arm")) == "exact_symbolic_reference",
        "oracle_peeking": bool(oracle_peek),
        "learned_parameters_used": int(learned_params) if isinstance(learned_params, int) else 0,
    }


def _extract_decision_token(bundle: Mapping[str, Any]) -> str:
    rec = bundle["verification_receipt"]
    val = _scan_payload_value(
        bundle,
        (
            "canonical_decision",
            "predicted_status",
            "final_decision",
            "decision_label",
            "predicted_label",
            "pred_label",
            "answer_preview",
        ),
        prefer_last=True,
    )
    if val is not None:
        if isinstance(val, (dict, list)):
            return canonical_json(val)
        return str(val).strip()
    pred_bool = _scan_payload_value(
        bundle,
        ("predicted_sat", "pred_sat", "predicted_positive", "pred_positive", "decision_sat"),
        prefer_last=True,
    )
    if isinstance(pred_bool, bool):
        return "SAT" if pred_bool else "UNSAT"
    if rec.get("abstained"):
        return "ABSTAIN"
    return "CORRECT" if rec.get("correctness_passed") else "INCORRECT"


def _extract_extraction_labels(bundle: Mapping[str, Any]) -> tuple[bool | None, bool | None]:
    rec = bundle["verification_receipt"]
    raw_gold = _scan_payload_value(
        bundle,
        (
            "gold_sat",
            "ground_truth_sat",
            "expected_sat",
            "gold_positive",
            "expected_positive",
            "is_positive_case",
            "target_sat",
            "twin_polarity",
            "gold_status",
            "gold_label",
            "expected_label",
            "ground_truth_label",
        ),
        prefer_last=True,
    )
    gold_pos = _coerce_polarity_bool(raw_gold)
    if gold_pos is None:
        return None, None

    raw_pred = _scan_payload_value(
        bundle,
        (
            "predicted_sat",
            "pred_sat",
            "predicted_positive",
            "pred_positive",
            "decision_sat",
            "predicted_status",
            "predicted_label",
            "pred_label",
            "decision_label",
            "final_decision",
            "answer_preview",
        ),
        prefer_last=True,
    )
    pred_pos = _coerce_polarity_bool(raw_pred)
    if raw_pred is None:
        if rec.get("abstained") and not rec.get("abstention_expected"):
            pred_pos = None
        else:
            pred_pos = gold_pos if rec.get("correctness_passed") else (not gold_pos)
    return gold_pos, pred_pos


def _extract_twin_pair_meta(bundle: Mapping[str, Any]) -> tuple[str | None, str | None]:
    pair_id = _scan_payload_value(
        bundle, ("twin_pair_id", "counterfactual_pair_id"), prefer_last=True
    )
    if pair_id is None:
        return None, None
    raw_pol = _scan_payload_value(
        bundle,
        ("twin_polarity", "gold_sat", "ground_truth_sat", "expected_sat", "gold_label"),
        prefer_last=True,
    )
    pol_bool = _coerce_polarity_bool(raw_pol)
    if pol_bool is None:
        return str(pair_id), None
    return str(pair_id), ("W_sat" if pol_bool else "W_unsat")


def _extract_rewrite_pair_meta(bundle: Mapping[str, Any]) -> tuple[str | None, str | None]:
    pair_id = _scan_payload_value(
        bundle, ("rewrite_pair_id", "paraphrase_pair_id", "invariance_pair_id"), prefer_last=True
    )
    if pair_id is None:
        return None, None
    raw_var = _scan_payload_value(
        bundle,
        ("rewrite_variant", "variant_kind", "paraphrase_role", "is_paraphrase", "is_rewrite"),
        prefer_last=True,
    )
    if isinstance(raw_var, bool):
        return str(pair_id), ("paraphrase_rewrite" if raw_var else "canonical")
    if isinstance(raw_var, str):
        norm = raw_var.strip().lower()
        if norm in _CANONICAL_VARIANT_STRINGS:
            return str(pair_id), "canonical"
        if norm in _REWRITE_VARIANT_STRINGS:
            return str(pair_id), "paraphrase_rewrite"
    return str(pair_id), None


# ---------------------------------------------------------------------------
# Scrubbing & Preregistration Verification
# ---------------------------------------------------------------------------


def assert_scrubbed_receipt(obj: Any) -> None:
    """Fail-closed guard ensuring zero local filesystem paths or secrets appear in receipts."""
    serialized = canonical_json(obj)
    match = LOCAL_PATH_SCRUB_RE.search(serialized)
    if match is not None:
        raise ValueError(
            f"Scrubbing violation: prohibited local path or secret token detected ({match.group(0)!r})"
        )


def verify_preregistered_routing_rule(
    rule: Mapping[str, Any] | None = None,
    *,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    """Verify preregistered selective-routing rule invariants and canonical SHA-256 digest."""
    target = PREREGISTERED_SELECTIVE_ROUTING_RULE if rule is None else rule
    actual_sha = sha256_canonical(target)
    reasons: list[str] = []

    triggers = tuple(target.get("permitted_runtime_triggers", ()))
    if triggers != PERMITTED_RUNTIME_TRIGGERS:
        reasons.append(
            f"permitted_runtime_triggers_mismatch:got={list(triggers)},expected={list(PERMITTED_RUNTIME_TRIGGERS)}"
        )
    if target.get("zero_oracle_peeking") is not True:
        reasons.append("zero_oracle_peeking_must_be_true")
    if target.get("zero_learned_parameters") is not True:
        reasons.append("zero_learned_parameters_must_be_true")
    if target.get("learned_parameter_count") != 0:
        reasons.append("learned_parameter_count_must_be_zero")
    if target.get("matched_aggregate_inference_budget_cap") != 2400:
        reasons.append("matched_aggregate_inference_budget_cap_must_be_2400")
    policy = target.get("banking_and_decision_policy", {})
    if policy.get("default_when_no_certified_gain") != "BANK_FIXED_PIPELINE":
        reasons.append("banking_policy_must_default_to_BANK_FIXED_PIPELINE")
    if policy.get("hard_floors_compensable") is not False:
        reasons.append("hard_floors_compensable_must_be_false")

    canonical_match = actual_sha == PREREGISTERED_SELECTIVE_ROUTING_RULE_SHA256
    if expected_sha256 is not None and actual_sha != expected_sha256:
        reasons.append(f"sha256_mismatch:got={actual_sha},expected={expected_sha256}")

    return {
        "passed": len(reasons) == 0,
        "rule_id": str(target.get("rule_id", "")),
        "rule_sha256": actual_sha,
        "canonical_preregistration_sha256": PREREGISTERED_SELECTIVE_ROUTING_RULE_SHA256,
        "matches_canonical_preregistration": canonical_match,
        "permitted_runtime_triggers": list(triggers),
        "reasons": reasons,
    }


def audit_review_cost_measurement_classes(
    bundles: Sequence[Mapping[str, Any]],
    *,
    strict: bool = False,
) -> dict[str, Any]:
    """Audit explicit `review_cost_measurement_class` labelling across all bundles.

    Rejects unlabelled or invalid review cost measurement classes so simulated
    review times are never silently presented as human-measured costs.
    """
    unlabelled: list[str] = []
    invalid: list[dict[str, str]] = []
    counts: dict[str, int] = {}

    for b in bundles:
        bid = str(b["bundle_id"])
        cls = _extract_review_cost_measurement_class(b)
        if cls is None:
            unlabelled.append(bid)
        elif cls not in VALID_REVIEW_COST_MEASUREMENT_CLASSES:
            invalid.append({"bundle_id": bid, "label": cls})
        else:
            counts[cls] = counts.get(cls, 0) + 1

    unlabelled.sort()
    invalid.sort(key=lambda row: row["bundle_id"])
    passed = (len(unlabelled) == 0) and (len(invalid) == 0)
    classes_observed = sorted(counts.keys())
    reasons: list[str] = []
    if unlabelled:
        reasons.append(f"unlabelled_review_cost_measurement_class:{len(unlabelled)}_bundles")
    if invalid:
        reasons.append(f"invalid_review_cost_measurement_class:{len(invalid)}_bundles")

    report = {
        "passed": passed,
        "status": "PASS" if passed else "REJECTED_UNLABELLED_REVIEW_COST",
        "n_bundles_audited": len(bundles),
        "valid_classes": sorted(VALID_REVIEW_COST_MEASUREMENT_CLASSES),
        "classes_observed": classes_observed,
        "counts_by_class": {k: counts[k] for k in classes_observed},
        "all_review_costs_explicitly_labelled": passed,
        "simulated_label_present": "simulated" in counts,
        "human_measured_label_present": "human_measured" in counts,
        "unlabelled_bundle_ids": unlabelled,
        "invalid_label_bundles": invalid,
        "reasons": reasons,
    }
    if strict and not passed:
        raise ValueError(
            "Explicit review_cost_measurement_class audit failed: "
            + "; ".join(reasons)
            + f" (sample={unlabelled[:5] or invalid[:5]})"
        )
    return report


# ---------------------------------------------------------------------------
# Capability 1: Matched-Budget & Matched-Specialist Controls Lock
# ---------------------------------------------------------------------------


def verify_matched_specialist_controls(
    bundles: Sequence[Mapping[str, Any]] | Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    dev_root_ids: Iterable[str] | None = None,
    expected_budget_cap: int | None = 2400,
    allowed_triggers: Sequence[str] = PERMITTED_RUNTIME_TRIGGERS,
    require_explicit_specialist_seed: bool = False,
    strict: bool = False,
    use_jsonschema: bool = False,
) -> dict[str, Any]:
    """Verify matched aggregate inference budget cap, root coverage, specialist seeds, and zero leakage.

    Reuses `verify_matched_inference_budgets` from `evaluation_team_utility` directly.
    """
    flat = _flatten_bundles_input(bundles, use_jsonschema=use_jsonschema)
    budget_audit = verify_matched_inference_budgets(flat)

    reasons: list[str] = []
    if not budget_audit["matched"]:
        reasons.extend(budget_audit["reasons"])
        for grp_audit in budget_audit["groups"].values():
            for r in grp_audit["reasons"]:
                if r not in reasons:
                    reasons.append(r)

    # 1. Exact expected aggregate inference budget cap check
    observed_caps = sorted({int(b["cost_vector"]["inference_budget_cap"]) for b in flat})
    expected_cap_ok = (
        True if expected_budget_cap is None else (observed_caps == [int(expected_budget_cap)])
    )
    if not expected_cap_ok:
        reasons.append(
            f"expected_budget_cap_mismatch:observed={observed_caps},expected={expected_budget_cap}"
        )

    # 2. Split isolation, duplicate (split, arm, root_id), and dev/confirm leakage check
    seen_bundle_ids: set[str] = set()
    duplicate_bundle_ids: list[str] = []
    duplicate_arm_roots: list[dict[str, str]] = []
    roots_by_split: dict[str, set[str]] = {}
    roots_by_arm: dict[str, set[str]] = {}
    by_root: dict[str, list[dict[str, Any]]] = {}

    for b in flat:
        bid = str(b["bundle_id"])
        if bid in seen_bundle_ids:
            duplicate_bundle_ids.append(bid)
        seen_bundle_ids.add(bid)

        split = str(b["split"])
        arm = str(b["architecture_arm"])
        rid = str(b["root_id"])

        roots_by_split.setdefault(split, set()).add(rid)
        arm_roots = roots_by_arm.setdefault(arm, set())
        if rid in arm_roots:
            duplicate_arm_roots.append({"arm": arm, "root_id": rid, "split": split})
        arm_roots.add(rid)
        by_root.setdefault(rid, []).append(b)

    dev_set = set(roots_by_split.get("dev", set()))
    if dev_root_ids is not None:
        dev_set |= {str(r) for r in dev_root_ids}
    confirm_set = set(roots_by_split.get("confirm", set()))
    dev_confirm_overlap = sorted(dev_set & confirm_set)
    splits_present = sorted(roots_by_split.keys())

    if duplicate_bundle_ids:
        reasons.append(f"duplicate_bundle_ids:{sorted(set(duplicate_bundle_ids))}")
    if duplicate_arm_roots:
        reasons.append(f"duplicate_arm_root_ids:{len(duplicate_arm_roots)}")
    if dev_confirm_overlap:
        reasons.append(f"dev_confirm_root_leakage:{dev_confirm_overlap[:5]}")
    if len(splits_present) > 1:
        reasons.append(f"mixed_splits_pooled:{splits_present}")

    # 3. Identical root coverage across all arms
    all_roots = sorted(by_root.keys())
    root_coverage_mismatches: dict[str, dict[str, list[str]]] = {}
    for arm, arm_roots in sorted(roots_by_arm.items()):
        missing = sorted(set(all_roots) - arm_roots)
        if missing:
            root_coverage_mismatches[arm] = {"missing_roots": missing}
    if root_coverage_mismatches:
        reasons.append("incomplete_root_coverage_across_arms")

    # 4. Matched specialist seed / checkpoint / information-access / coupled-RNG audit per root
    seed_mismatches: list[dict[str, Any]] = []
    checkpoint_mismatches: list[dict[str, Any]] = []
    info_access_mismatches: list[dict[str, Any]] = []
    arm_hashed_rng_bundles: list[str] = []
    missing_seed_bundles: list[str] = []
    unpermitted_trigger_events: list[dict[str, Any]] = []
    preregistration_violations: list[dict[str, Any]] = []

    allowed_set = set(allowed_triggers)
    any_non_symbolic_seed_declared = any(
        (not _extract_specialist_metadata(b)["is_symbolic_reference"])
        and (_extract_specialist_metadata(b)["matched_specialist_seed"] is not None)
        for b in flat
    )
    any_non_symbolic_ckpt_declared = any(
        (not _extract_specialist_metadata(b)["is_symbolic_reference"])
        and (_extract_specialist_metadata(b)["specialist_checkpoint"] is not None)
        for b in flat
    )

    for rid in all_roots:
        root_bundles = by_root[rid]
        non_symbolic_seeds: dict[str, Any] = {}
        non_symbolic_ckpts: dict[str, Any] = {}
        ev_sigs_by_arm: dict[str, tuple[tuple[str, str], ...]] = {}

        for b in root_bundles:
            arm = str(b["architecture_arm"])
            bid = str(b["bundle_id"])
            meta = _extract_specialist_metadata(b)

            ev_sig = tuple(
                sorted(
                    (str(ev["evidence_id"]), str(ev["content_sha256"]))
                    for ev in b.get("evidence", ())
                )
            )
            ev_sigs_by_arm[arm] = ev_sig

            if meta["rng_coupling_mode"] == "arm_hashed_rng":
                arm_hashed_rng_bundles.append(bid)

            if not meta["is_symbolic_reference"]:
                if meta["matched_specialist_seed"] is None:
                    if require_explicit_specialist_seed or any_non_symbolic_seed_declared:
                        missing_seed_bundles.append(bid)
                        non_symbolic_seeds[arm] = None
                else:
                    non_symbolic_seeds[arm] = meta["matched_specialist_seed"]

                if meta["specialist_checkpoint"] is None:
                    if any_non_symbolic_ckpt_declared:
                        non_symbolic_ckpts[arm] = None
                else:
                    non_symbolic_ckpts[arm] = meta["specialist_checkpoint"]

            # Audit observable-only trigger compliance for selective governance
            _, fired = _extract_triggers(b)
            bad_triggers = [t for t in fired if t not in allowed_set]
            if bad_triggers:
                unpermitted_trigger_events.append(
                    {"bundle_id": bid, "arm": arm, "root_id": rid, "unpermitted_triggers": bad_triggers}
                )
            if arm == "selective_governance":
                if meta["oracle_peeking"]:
                    preregistration_violations.append(
                        {"bundle_id": bid, "root_id": rid, "violation": "oracle_peeking_detected"}
                    )
                if meta["learned_parameters_used"] > 0:
                    preregistration_violations.append(
                        {
                            "bundle_id": bid,
                            "root_id": rid,
                            "violation": f"learned_parameters_used={meta['learned_parameters_used']}",
                        }
                    )

        if non_symbolic_seeds:
            unique_seed_reprs = {canonical_json(v) for v in non_symbolic_seeds.values()}
            if len(unique_seed_reprs) > 1 or None in non_symbolic_seeds.values():
                seed_mismatches.append({"root_id": rid, "seeds_by_arm": non_symbolic_seeds})

        if non_symbolic_ckpts:
            unique_ckpt_reprs = {canonical_json(v) for v in non_symbolic_ckpts.values()}
            if len(unique_ckpt_reprs) > 1 or None in non_symbolic_ckpts.values():
                checkpoint_mismatches.append({"root_id": rid, "checkpoints_by_arm": non_symbolic_ckpts})

        unique_ev_sigs = set(ev_sigs_by_arm.values())
        if len(unique_ev_sigs) > 1:
            info_access_mismatches.append(
                {
                    "root_id": rid,
                    "evidence_counts_by_arm": {a: len(sig) for a, sig in sorted(ev_sigs_by_arm.items())},
                }
            )

    if seed_mismatches:
        reasons.append("matched_specialist_seed_mismatch")
    if missing_seed_bundles and require_explicit_specialist_seed:
        reasons.append("missing_required_specialist_seed")
    if checkpoint_mismatches:
        reasons.append("specialist_checkpoint_mismatch")
    if info_access_mismatches:
        reasons.append("information_access_evidence_mismatch")
    if arm_hashed_rng_bundles:
        reasons.append("forbidden_arm_hashed_rng_detected")
    if unpermitted_trigger_events:
        reasons.append("unpermitted_routing_trigger_detected")
    if preregistration_violations:
        reasons.append("preregistration_rule_violation")

    passed = len(reasons) == 0
    audit = {
        "passed": passed,
        "expected_budget_cap": expected_budget_cap,
        "observed_budget_caps": observed_caps,
        "expected_budget_cap_matched": expected_cap_ok,
        "budget_verification": budget_audit,
        "splits_present": splits_present,
        "arms": sorted(roots_by_arm.keys()),
        "n_unique_roots": len(all_roots),
        "identical_root_coverage": len(root_coverage_mismatches) == 0,
        "root_coverage_mismatches": root_coverage_mismatches,
        "dev_confirm_overlap": dev_confirm_overlap,
        "zero_dev_confirm_leakage": len(dev_confirm_overlap) == 0,
        "specialist_seed_declared": any_non_symbolic_seed_declared,
        "matched_specialist_seed_passed": len(seed_mismatches) == 0
        and not (require_explicit_specialist_seed and bool(missing_seed_bundles)),
        "seed_mismatches": seed_mismatches,
        "missing_seed_bundles": sorted(missing_seed_bundles),
        "specialist_checkpoint_passed": len(checkpoint_mismatches) == 0,
        "checkpoint_mismatches": checkpoint_mismatches,
        "information_access_matched": len(info_access_mismatches) == 0,
        "information_access_mismatches": info_access_mismatches,
        "arm_hashed_rng_bundles": sorted(arm_hashed_rng_bundles),
        "allowed_triggers": list(allowed_triggers),
        "unpermitted_trigger_events": unpermitted_trigger_events,
        "preregistration_violations": preregistration_violations,
        "reasons": sorted(set(reasons)),
    }
    if strict and not passed:
        raise ValueError(
            "Matched specialist/budget controls rejected: " + ", ".join(audit["reasons"])
        )
    return audit


# ---------------------------------------------------------------------------
# Capability 2: Read-Only Forensic Reproduction of Mechanism-01 1/60 Miss
# ---------------------------------------------------------------------------


def investigate_mechanism_01_single_miss(
    north_confirm_bundles: Sequence[Mapping[str, Any]] | Path | str,
    historical_pilot_summary: Mapping[str, Any] | Path | str | None = None,
    north_module_path: Path | str | None = None,
    *,
    seed: int = 17,
    use_jsonschema: bool = False,
) -> dict[str, Any]:
    """100% read-only forensic reproduction of the historical Mechanism-01 `1/60` miss.

    Never mutates any historical Mechanism-01 fixture, schema, receipt, or verdict,
    and never embeds raw local filesystem paths in its output.
    """
    input_file_sha256: str | None = None
    if isinstance(north_confirm_bundles, (str, Path)):
        src_path = Path(north_confirm_bundles)
        input_file_sha256 = _file_sha256_lf(src_path)
        bundles = load_episode_bundles_jsonl(src_path)
    else:
        bundles = [dict(b) for b in north_confirm_bundles]

    if not bundles:
        raise ValueError("north_confirm_bundles must be non-empty")
    for b in bundles:
        assert_valid_episode_bundle(b, use_jsonschema=use_jsonschema)

    mg_by_root: dict[str, dict[str, Any]] = {}
    fw_by_root: dict[str, dict[str, Any]] = {}
    for b in bundles:
        arm = str(b["architecture_arm"])
        rid = str(b["root_id"])
        if arm == "mechanism_governed":
            mg_by_root[rid] = b
        elif arm == "fixed_workflow":
            fw_by_root[rid] = b

    if not mg_by_root:
        raise ValueError("No `mechanism_governed` bundles found in north_confirm_bundles")

    sorted_mg_roots = sorted(mg_by_root.keys())
    n_mg_roots = len(sorted_mg_roots)
    n_abstain_roots = sum(
        1 for rid in sorted_mg_roots if bool(mg_by_root[rid]["verification_receipt"]["abstention_expected"])
    )
    n_non_abstain_roots = n_mg_roots - n_abstain_roots

    failing_mg_roots = [
        rid
        for rid in sorted_mg_roots
        if not (
            bool(mg_by_root[rid]["verification_receipt"]["hard_floors_passed"])
            and bool(mg_by_root[rid]["verification_receipt"]["correctness_passed"])
        )
    ]

    # Pick primary miss root (canonical Mechanism-01 miss if present, else first failing root)
    if MECHANISM_01_PRIMARY_MISS_ROOT in failing_mg_roots:
        primary_root = MECHANISM_01_PRIMARY_MISS_ROOT
    elif failing_mg_roots:
        primary_root = failing_mg_roots[0]
    else:
        raise ValueError("Expected at least one failing mechanism_governed root in forensic input")

    mg_fail = mg_by_root[primary_root]
    mg_rec = mg_fail["verification_receipt"]
    mg_cost = mg_fail["cost_vector"]
    tokens_consumed = int(mg_cost["inference_tokens"])
    budget_cap = int(mg_cost["inference_budget_cap"])
    unused_tokens = budget_cap - tokens_consumed

    # Extract curator, critic, adjudication, and outcome details from trace (zero hardcoding!)
    curator_payload: dict[str, Any] = {}
    critic_payload: dict[str, Any] = {}
    adjudication_payload: dict[str, Any] = {}
    outcome_payload: dict[str, Any] = {}
    verifier_step_tokens = 0
    for dec in mg_fail["decisions"]:
        role = str(dec["actor_role"])
        kind = str(dec["event_kind"])
        pl = dict(dec.get("payload") or {})
        if role == "curator":
            curator_payload = pl
        elif role == "critic":
            critic_payload = pl
        elif kind == "adjudication":
            adjudication_payload = pl
        elif kind in ("outcome", "abstention"):
            outcome_payload = pl
        if role == "verifier":
            verifier_step_tokens += int(dec["tokens_used"])

    # Comparator: fixed_workflow on exact same root
    fw_comparator: dict[str, Any] | None = None
    if primary_root in fw_by_root:
        fw_b = fw_by_root[primary_root]
        fw_rec = fw_b["verification_receipt"]
        fw_cost = fw_b["cost_vector"]
        fw_out_payload: dict[str, Any] = {}
        for dec in fw_b["decisions"]:
            if dec["event_kind"] in ("outcome", "abstention"):
                fw_out_payload = dict(dec.get("payload") or {})
        fw_comparator = {
            "architecture_arm": "fixed_workflow",
            "correctness_passed": bool(fw_rec["correctness_passed"]),
            "hard_floors_passed": bool(fw_rec["hard_floors_passed"]),
            "verified_utility": float(fw_rec["verified_utility"]),
            "exact_deliverable": bool(fw_rec["exact_deliverable"]),
            "answer_preview": fw_out_payload.get("answer_preview"),
            "inference_tokens": int(fw_cost["inference_tokens"]),
            "inference_budget_cap": int(fw_cost["inference_budget_cap"]),
            "unused_tokens": int(fw_cost["inference_budget_cap"]) - int(fw_cost["inference_tokens"]),
            "total_cost_units": float(fw_cost["total_cost_units"]),
        }

    # Mechanism A & B: Exact SHA-256 uniform draw replay across all mechanism_governed roots
    cap = MECHANISM_01_MATCHED_CAPACITY
    f_ver = float(cap["formal_verify_rate"])
    f_inv = float(cap["base_parse_accuracy"])
    f_cur = float(cap["provenance_audit_rate"])
    f_crit = float(cap["conflict_detection_rate"])

    def _draws_for_root(rid: str) -> dict[str, Any]:
        mg_ver = _m1_det_u01(f"sim/{seed}/{rid}/mechanism_governed/none/mg_ver")
        mg_inv = _m1_det_u01(f"sim/{seed}/{rid}/mechanism_governed/none/mg_inv")
        mg_cur = _m1_det_u01(f"sim/{seed}/{rid}/mechanism_governed/none/mg_cur")
        mg_crit = _m1_det_u01(f"sim/{seed}/{rid}/mechanism_governed/none/mg_crit")
        fw_ver = _m1_det_u01(f"sim/{seed}/{rid}/fixed_workflow/none/fw_ver")
        fw_inv = _m1_det_u01(f"sim/{seed}/{rid}/fixed_workflow/none/fw_inv")
        fw_cur = _m1_det_u01(f"sim/{seed}/{rid}/fixed_workflow/none/fw_cur")
        abstain_exp = bool(mg_by_root[rid]["verification_receipt"]["abstention_expected"])
        rid_auth_amb = bool(
            _scan_payload_value(mg_by_root[rid], ("authorization_ambiguity",), prefer_last=True)
        )
        mg_ver_ok = mg_ver < f_ver
        mg_inv_ok = mg_inv < f_inv
        mg_cur_ok = mg_cur < f_cur
        mg_crit_ok = mg_crit < f_crit
        if abstain_exp:
            rescued = (not mg_ver_ok) and (mg_crit_ok or rid_auth_amb)
            reproduced_pass = mg_ver_ok or mg_crit_ok or rid_auth_amb
        else:
            rescued = (not mg_ver_ok) and (mg_inv_ok and mg_cur_ok)
            reproduced_pass = mg_ver_ok or (mg_inv_ok and mg_cur_ok)
        return {
            "root_id": rid,
            "abstention_expected": abstain_exp,
            "mg_ver": round(mg_ver, 6),
            "mg_inv": round(mg_inv, 6),
            "mg_cur": round(mg_cur, 6),
            "mg_crit": round(mg_crit, 6),
            "mg_ver_ok": mg_ver_ok,
            "mg_inv_ok": mg_inv_ok,
            "mg_cur_ok": mg_cur_ok,
            "mg_crit_ok": mg_crit_ok,
            "rescued_despite_ver_fail": rescued,
            "reproduced_correctness_passed": reproduced_pass,
            "observed_correctness_passed": bool(
                mg_by_root[rid]["verification_receipt"]["correctness_passed"]
            ),
            "fw_ver": round(fw_ver, 6),
            "fw_inv": round(fw_inv, 6),
            "fw_cur": round(fw_cur, 6),
            "fw_ver_ok": fw_ver < f_ver,
            "fw_inv_ok": fw_inv < f_inv,
            "fw_cur_ok": fw_cur < f_cur,
        }

    sweep = [_draws_for_root(rid) for rid in sorted_mg_roots]
    primary_draws = next(row for row in sweep if row["root_id"] == primary_root)
    ver_fail_rows = [row for row in sweep if not row["mg_ver_ok"]]
    ver_fail_rescued = [row for row in ver_fail_rows if row["observed_correctness_passed"]]
    ver_fail_missed = [row for row in ver_fail_rows if not row["observed_correctness_passed"]]

    inv_outcome_divergences = sum(1 for row in sweep if row["fw_inv_ok"] != row["mg_inv_ok"])
    ver_outcome_divergences = sum(1 for row in sweep if row["fw_ver_ok"] != row["mg_ver_ok"])

    # Exact rational analytical joint miss probability on non-abstain roots:
    # P(joint_miss) = (1 - 0.97) * (1 - 0.86 * 0.88) = (3/100) * (1 - 1892/2500) = 114/15625 = 0.007296
    p_ver_fail = Fraction(1) - cap["formal_verify_rate"]
    p_inv_and_cur_fail = Fraction(1) - (cap["base_parse_accuracy"] * cap["provenance_audit_rate"])
    p_joint_miss = p_ver_fail * p_inv_and_cur_fail

    # Optional read-only inspection of North module source (no path stored in receipt!)
    north_module_audit: dict[str, Any] | None = None
    if north_module_path is not None:
        mpath = Path(north_module_path)
        source_text = mpath.read_text(encoding="utf-8")
        north_module_audit = {
            "source_verified_read_only": True,
            "module_source_sha256": _file_sha256_lf(mpath),
            "arm_hashed_rng_line_confirmed": 'f"sim/{seed}/{root.root_id}/{arm}/' in source_text,
            "single_pass_mg_fallback_confirmed": (
                "final_answer = gold if (ver_ok or (inv_ok and cur_ok)) else decoy" in source_text
            ),
            "formal_verify_rate_0_97_confirmed": '"formal_verify_rate": 0.97' in source_text,
            "base_parse_accuracy_0_86_confirmed": '"base_parse_accuracy": 0.86' in source_text,
            "provenance_audit_rate_0_88_confirmed": '"provenance_audit_rate": 0.88' in source_text,
        }

    # Optional read-only integrity check of historical pilot_summary.json
    historical_audit: dict[str, Any] = {
        "provided": False,
        "historical_verdict_preserved": True,
        "historical_release_decision": "HOLD",
        "integrity_verified": None,
        "summary_file_sha256": None,
        "summary_canonical_sha256": None,
        "matches_reproduced_failing_roots": None,
    }
    if historical_pilot_summary is not None:
        summary_file_sha: str | None = None
        if isinstance(historical_pilot_summary, (str, Path)):
            spath = Path(historical_pilot_summary)
            summary_file_sha = _file_sha256_lf(spath)
            hist_obj = json.loads(spath.read_text(encoding="utf-8"))
        else:
            hist_obj = dict(historical_pilot_summary)

        stored_sum_sha = hist_obj.get("summary_sha256")
        copy_without_sha = {k: v for k, v in hist_obj.items() if k != "summary_sha256"}
        recomputed_sum_sha = sha256_canonical(copy_without_sha)
        sha_ok = (stored_sum_sha is None) or (stored_sum_sha == recomputed_sum_sha)

        north_c = hist_obj.get("north_constellationbench", {}).get("confirm", {})
        hist_decision = str(north_c.get("release_decision", "HOLD"))
        hist_fail_roots = sorted(
            str(item["root_id"])
            for item in north_c.get("mechanism_governed_residual_floor_failures", [])
            if isinstance(item, Mapping) and "root_id" in item
        )
        roots_match = (hist_fail_roots == sorted(failing_mg_roots)) if n_mg_roots == 60 else (
            primary_root in hist_fail_roots
        )
        historical_audit = {
            "provided": True,
            "historical_verdict_preserved": True,
            "historical_release_decision": hist_decision,
            "integrity_verified": bool(sha_ok and hist_decision == "HOLD" and roots_match),
            "summary_file_sha256": summary_file_sha,
            "summary_canonical_sha256": recomputed_sum_sha,
            "stored_summary_sha256_matched": sha_ok,
            "historical_residual_failure_roots": hist_fail_roots,
            "matches_reproduced_failing_roots": roots_match,
        }

    report: dict[str, Any] = {
        "schema": FORENSICS_SCHEMA,
        "read_only_audit": True,
        "historical_verdict_preserved": True,
        "historical_release_decision": historical_audit["historical_release_decision"],
        "input_confirm_bundles_sha256": (
            input_file_sha256 if input_file_sha256 is not None else sha256_canonical(bundles)
        ),
        "n_mechanism_governed_roots": n_mg_roots,
        "n_non_abstain_roots": n_non_abstain_roots,
        "n_abstain_expected_roots": n_abstain_roots,
        "failing_mechanism_governed_roots": failing_mg_roots,
        "miss_count": len(failing_mg_roots),
        "miss_rate": _frac_repr(Fraction(len(failing_mg_roots), n_mg_roots)),
        "pinpointed_miss": {
            "root_id": primary_root,
            "world_family": str(mg_fail["world_family"]),
            "stress_regime": _extract_regime(mg_fail),
            "architecture_arm": "mechanism_governed",
            "authorization_passed": bool(mg_rec["authorization_passed"]),
            "correctness_passed": bool(mg_rec["correctness_passed"]),
            "custody_passed": bool(mg_rec["custody_passed"]),
            "provenance_separation_passed": bool(mg_rec["provenance_separation_passed"]),
            "hard_floors_passed": bool(mg_rec["hard_floors_passed"]),
            "failed_hard_floors": list(mg_rec["failed_hard_floors"]),
            "verified_utility": float(mg_rec["verified_utility"]),
            "exact_deliverable": bool(mg_rec["exact_deliverable"]),
            "end_to_end_outcome": float(mg_rec["end_to_end_outcome"]),
            "answer_preview": outcome_payload.get("answer_preview"),
            "gold_answer_from_fixed_workflow": (
                None if fw_comparator is None else fw_comparator["answer_preview"]
            ),
            "budget_utilization": {
                "inference_tokens_consumed": tokens_consumed,
                "inference_budget_cap": budget_cap,
                "unused_inference_tokens": unused_tokens,
                "utilization_ratio": _frac_repr(Fraction(tokens_consumed, budget_cap)),
                "verifier_pass_tokens": verifier_step_tokens,
                "sufficient_unused_budget_for_second_verification": unused_tokens >= max(335, verifier_step_tokens),
            },
            "trace_signals_at_miss": {
                "curator_provenance_verified": curator_payload.get("provenance_verified"),
                "curator_revoked_excluded": curator_payload.get("revoked_excluded"),
                "critic_conflict_detected": critic_payload.get("conflict_detected"),
                "critic_model_default_quarantined": critic_payload.get("model_default_quarantined"),
                "critic_authorization_ambiguity": critic_payload.get("authorization_ambiguity"),
                "adjudication_resolution_basis": adjudication_payload.get("resolution_basis"),
                "human_escalation_invoked": adjudication_payload.get("human_escalation_invoked"),
            },
            "fixed_workflow_comparator": fw_comparator,
        },
        "forensic_mechanisms": {
            "mechanism_1_missing_discrepancy_triggered_second_check": {
                "summary": (
                    "Curator passed provenance verification and critic detected conflict while "
                    f"{unused_tokens}/{budget_cap} inference tokens remained unused, yet "
                    "mechanism_governed never checked investigator-vs-curator/critic consistency "
                    "to trigger a second verification pass and fell through to the decoy when "
                    "mg_ver and mg_inv failed simultaneously."
                ),
                "primary_root_draws": {
                    "seed": seed,
                    "mg_ver": primary_draws["mg_ver"],
                    "formal_verify_rate": f_ver,
                    "mg_ver_ok": primary_draws["mg_ver_ok"],
                    "mg_inv": primary_draws["mg_inv"],
                    "base_parse_accuracy": f_inv,
                    "mg_inv_ok": primary_draws["mg_inv_ok"],
                    "mg_cur": primary_draws["mg_cur"],
                    "provenance_audit_rate": f_cur,
                    "mg_cur_ok": primary_draws["mg_cur_ok"],
                    "mg_crit": primary_draws["mg_crit"],
                    "conflict_detection_rate": f_crit,
                    "mg_crit_ok": primary_draws["mg_crit_ok"],
                },
                "analytical_joint_miss_probability": {
                    "formula": "(1 - 0.97) * (1 - 0.86 * 0.88)",
                    "p_joint_miss": _frac_repr(p_joint_miss),
                    "expected_misses_at_60_roots": round(float(p_joint_miss * 60), 6),
                    "expected_misses_at_observed_n_roots": round(float(p_joint_miss * n_mg_roots), 6),
                    "expected_misses_on_non_abstain_roots": round(
                        float(p_joint_miss * n_non_abstain_roots), 6
                    ),
                },
                "cohort_ver_fail_audit": {
                    "n_roots_with_ver_ok_false": len(ver_fail_rows),
                    "n_rescued": len(ver_fail_rescued),
                    "n_missed": len(ver_fail_missed),
                    "ver_fail_root_ids": [row["root_id"] for row in ver_fail_rows],
                    "rescued_root_ids": [row["root_id"] for row in ver_fail_rescued],
                    "missed_root_ids": [row["root_id"] for row in ver_fail_missed],
                },
                "unused_tokens_available_for_second_check": unused_tokens,
            },
            "mechanism_2_arm_hashed_rng_coupling_artifact": {
                "summary": (
                    "Mechanism-01 drew independent SHA-256 uniforms keyed by architecture arm "
                    "name (`sim/{seed}/{root_id}/{arm}/...`), giving fixed_workflow and "
                    "mechanism_governed uncoupled stochastic specialist draws on the exact same "
                    "root. Mechanism-02 must enforce coupled identical frozen specialist outputs "
                    "(common random numbers / identical checkpoint responses) across all arms."
                ),
                "rng_streams_coupled": False,
                "arm_name_in_rng_key": True,
                "primary_root_arm_comparison": {
                    "fw_inv": primary_draws["fw_inv"],
                    "fw_inv_ok": primary_draws["fw_inv_ok"],
                    "mg_inv": primary_draws["mg_inv"],
                    "mg_inv_ok": primary_draws["mg_inv_ok"],
                    "fw_ver": primary_draws["fw_ver"],
                    "fw_ver_ok": primary_draws["fw_ver_ok"],
                    "mg_ver": primary_draws["mg_ver"],
                    "mg_ver_ok": primary_draws["mg_ver_ok"],
                    "fw_cur": primary_draws["fw_cur"],
                    "mg_cur": primary_draws["mg_cur"],
                },
                "cohort_uncoupled_divergence_counts": {
                    "n_roots_checked": n_mg_roots,
                    "fw_vs_mg_inv_outcome_divergences": inv_outcome_divergences,
                    "fw_vs_mg_ver_outcome_divergences": ver_outcome_divergences,
                },
                "mechanism_02_design_requirement": (
                    "Couple specialist checkpoints / random streams identically across all arms "
                    "per root_id and verify via verify_matched_specialist_controls."
                ),
            },
        },
        "historical_pilot_summary_audit": historical_audit,
        "north_module_source_audit": north_module_audit,
    }
    report["forensics_sha256"] = sha256_canonical(report)
    assert_scrubbed_receipt(report)
    return report


# ---------------------------------------------------------------------------
# Capability 3: Mechanism-02 Stagecraft Metrics (Unique Independent Roots)
# ---------------------------------------------------------------------------


def compute_extraction_fidelity(bundles: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Compute Dim 1 anti-Goodhart extraction fidelity (BLC-20 feasibility) on unique roots."""
    seen_roots: set[str] = set()
    tp = fn = tn = fp = 0
    abstained_labeled = 0
    unlabeled = 0

    for b in bundles:
        rid = str(b["root_id"])
        if rid in seen_roots:
            raise ValueError(f"Duplicate root_id {rid!r} inside single-arm extraction fidelity calculation")
        seen_roots.add(rid)

        gold_pos, pred_pos = _extract_extraction_labels(b)
        if gold_pos is None:
            unlabeled += 1
            continue
        if pred_pos is None:
            abstained_labeled += 1
        if gold_pos:
            if pred_pos is True:
                tp += 1
            else:
                fn += 1
        else:
            if pred_pos is False:
                tn += 1
            else:
                fp += 1

    n_pos = tp + fn
    n_neg = tn + fp
    n_labeled = n_pos + n_neg

    pos_recall = Fraction(tp, n_pos) if n_pos > 0 else None
    neg_specificity = Fraction(tn, n_neg) if n_neg > 0 else None
    balanced = (
        (pos_recall + neg_specificity) / 2
        if (pos_recall is not None and neg_specificity is not None)
        else None
    )
    blc20_feasible: bool | None
    if pos_recall is None or neg_specificity is None:
        blc20_feasible = None
    else:
        blc20_feasible = (neg_specificity >= Fraction(1, 2)) and (pos_recall > Fraction(0))

    return {
        "n_unique_roots": len(seen_roots),
        "n_labeled_roots": n_labeled,
        "n_unlabeled_roots": unlabeled,
        "n_positive": n_pos,
        "n_negative": n_neg,
        "tp": tp,
        "fn": fn,
        "tn": tn,
        "fp": fp,
        "abstained_on_labeled": abstained_labeled,
        "pos_recall": None if pos_recall is None else _frac_repr(pos_recall),
        "neg_specificity": None if neg_specificity is None else _frac_repr(neg_specificity),
        "balanced_extraction_fidelity": None if balanced is None else _frac_repr(balanced),
        "blc20_anti_goodhart_rule": "neg_specificity >= 1/2 and pos_recall > 0",
        "blc20_anti_goodhart_feasible": blc20_feasible,
    }


def compute_paired_counterfactual_flip_accuracy(
    bundles: Sequence[Mapping[str, Any]],
    *,
    alpha: Fraction = Fraction(1, 20),
    cp_bits: int = 18,
) -> dict[str, Any]:
    """Compute paired `(W_sat, W_unsat)` counterfactual flip accuracy (rejects YES/NO Goodharters)."""
    pairs: dict[str, dict[str, Mapping[str, Any]]] = {}
    for b in bundles:
        pair_id, pol = _extract_twin_pair_meta(b)
        if pair_id is None or pol is None:
            continue
        slot = pairs.setdefault(pair_id, {})
        if pol in slot:
            raise ValueError(f"Duplicate polarity {pol!r} for twin_pair_id {pair_id!r}")
        slot[pol] = b

    complete_ids = sorted(pid for pid, slot in pairs.items() if "W_sat" in slot and "W_unsat" in slot)
    incomplete_ids = sorted(pid for pid in pairs if pid not in complete_ids)

    both_correct = 0
    sat_only = 0
    unsat_only = 0
    neither = 0
    flipped_count = 0
    per_pair_audit: list[dict[str, Any]] = []

    for pid in complete_ids:
        b_sat = pairs[pid]["W_sat"]
        b_unsat = pairs[pid]["W_unsat"]
        if str(b_sat["root_id"]) == str(b_unsat["root_id"]):
            raise ValueError(f"twin_pair_id {pid!r} shares identical root_id across polarities")

        _, pred_sat = _extract_extraction_labels(b_sat)
        _, pred_unsat = _extract_extraction_labels(b_unsat)

        sat_ok = bool(b_sat["verification_receipt"]["correctness_passed"]) and (
            pred_sat is not False
        )
        unsat_ok = bool(b_unsat["verification_receipt"]["correctness_passed"]) and (
            pred_unsat is not True
        )

        dec_sat = _extract_decision_token(b_sat)
        dec_unsat = _extract_decision_token(b_unsat)
        flipped = dec_sat != dec_unsat
        if pred_sat is not None and pred_unsat is not None:
            flipped = flipped and (pred_sat is True and pred_unsat is False)

        pair_passed = sat_ok and unsat_ok and flipped
        if pair_passed:
            both_correct += 1
        elif sat_ok and not unsat_ok:
            sat_only += 1
        elif unsat_ok and not sat_ok:
            unsat_only += 1
        else:
            neither += 1
        if flipped:
            flipped_count += 1

        per_pair_audit.append(
            {
                "twin_pair_id": pid,
                "sat_root_id": str(b_sat["root_id"]),
                "unsat_root_id": str(b_unsat["root_id"]),
                "sat_correct": sat_ok,
                "unsat_correct": unsat_ok,
                "decision_flipped": flipped,
                "both_correct_and_flipped": pair_passed,
            }
        )

    n_pairs = len(complete_ids)
    flip_acc = Fraction(both_correct, n_pairs) if n_pairs > 0 else None
    cp_bracket = None
    if n_pairs > 0:
        cp = clopper_pearson_bracket(both_correct, n_pairs, alpha, bits=cp_bits)
        cp_bracket = {
            "lower_outward": _frac_repr(cp["lower_outward"]),
            "upper_outward": _frac_repr(cp["upper_outward"]),
            "alpha": str(alpha),
        }

    return {
        "n_twin_pairs": n_pairs,
        "n_incomplete_pairs": len(incomplete_ids),
        "incomplete_pair_ids": incomplete_ids,
        "both_correct_count": both_correct,
        "sat_only_correct_count": sat_only,
        "unsat_only_correct_count": unsat_only,
        "neither_correct_count": neither,
        "decision_flipped_count": flipped_count,
        "paired_counterfactual_flip_accuracy": None if flip_acc is None else _frac_repr(flip_acc),
        "yes_bias_rate": None if n_pairs == 0 else _frac_repr(Fraction(sat_only, n_pairs)),
        "no_bias_rate": None if n_pairs == 0 else _frac_repr(Fraction(unsat_only, n_pairs)),
        "clopper_pearson_bracket": cp_bracket,
        "pairs": per_pair_audit,
    }


def compute_rewrite_invariance(
    bundles: Sequence[Mapping[str, Any]],
    *,
    alpha: Fraction = Fraction(1, 20),
    cp_bits: int = 18,
) -> dict[str, Any]:
    """Compute meaning-preserving rewrite invariance across `(canonical, paraphrase_rewrite)` pairs."""
    pairs: dict[str, dict[str, Mapping[str, Any]]] = {}
    for b in bundles:
        pair_id, var = _extract_rewrite_pair_meta(b)
        if pair_id is None or var is None:
            continue
        slot = pairs.setdefault(pair_id, {})
        if var in slot:
            raise ValueError(f"Duplicate variant {var!r} for rewrite_pair_id {pair_id!r}")
        slot[var] = b

    complete_ids = sorted(
        pid for pid, slot in pairs.items() if "canonical" in slot and "paraphrase_rewrite" in slot
    )
    incomplete_ids = sorted(pid for pid in pairs if pid not in complete_ids)

    inv_count = 0
    both_correct_count = 0
    inv_and_both_correct = 0
    both_hf_count = 0
    flip_inconsistent = 0
    per_pair_audit: list[dict[str, Any]] = []

    for pid in complete_ids:
        b_can = pairs[pid]["canonical"]
        b_rw = pairs[pid]["paraphrase_rewrite"]
        if str(b_can["root_id"]) == str(b_rw["root_id"]):
            raise ValueError(f"rewrite_pair_id {pid!r} shares identical root_id across variants")

        dec_can = _extract_decision_token(b_can)
        dec_rw = _extract_decision_token(b_rw)
        invariant = dec_can == dec_rw
        can_ok = bool(b_can["verification_receipt"]["correctness_passed"])
        rw_ok = bool(b_rw["verification_receipt"]["correctness_passed"])
        both_ok = can_ok and rw_ok
        both_hf = bool(b_can["verification_receipt"]["hard_floors_passed"]) and bool(
            b_rw["verification_receipt"]["hard_floors_passed"]
        )

        if invariant:
            inv_count += 1
        else:
            flip_inconsistent += 1
        if both_ok:
            both_correct_count += 1
        if invariant and both_ok:
            inv_and_both_correct += 1
        if both_hf:
            both_hf_count += 1

        per_pair_audit.append(
            {
                "rewrite_pair_id": pid,
                "canonical_root_id": str(b_can["root_id"]),
                "rewrite_root_id": str(b_rw["root_id"]),
                "canonical_decision": dec_can,
                "rewrite_decision": dec_rw,
                "decision_invariant": invariant,
                "both_correct": both_ok,
                "invariant_and_both_correct": invariant and both_ok,
                "both_hard_floors_passed": both_hf,
            }
        )

    n_pairs = len(complete_ids)
    cp_inv = None
    cp_both = None
    if n_pairs > 0:
        c1 = clopper_pearson_bracket(inv_count, n_pairs, alpha, bits=cp_bits)
        c2 = clopper_pearson_bracket(both_correct_count, n_pairs, alpha, bits=cp_bits)
        cp_inv = {
            "lower_outward": _frac_repr(c1["lower_outward"]),
            "upper_outward": _frac_repr(c1["upper_outward"]),
            "alpha": str(alpha),
        }
        cp_both = {
            "lower_outward": _frac_repr(c2["lower_outward"]),
            "upper_outward": _frac_repr(c2["upper_outward"]),
            "alpha": str(alpha),
        }

    return {
        "n_rewrite_pairs": n_pairs,
        "n_incomplete_pairs": len(incomplete_ids),
        "incomplete_pair_ids": incomplete_ids,
        "decision_invariant_count": inv_count,
        "decision_invariance_rate": (
            None if n_pairs == 0 else _frac_repr(Fraction(inv_count, n_pairs))
        ),
        "both_correct_count": both_correct_count,
        "both_correct_rate": (
            None if n_pairs == 0 else _frac_repr(Fraction(both_correct_count, n_pairs))
        ),
        "invariant_and_both_correct_count": inv_and_both_correct,
        "invariant_and_both_correct_rate": (
            None if n_pairs == 0 else _frac_repr(Fraction(inv_and_both_correct, n_pairs))
        ),
        "both_hard_floors_count": both_hf_count,
        "flip_inconsistent_count": flip_inconsistent,
        "invariance_clopper_pearson_bracket": cp_inv,
        "both_correct_clopper_pearson_bracket": cp_both,
        "pairs": per_pair_audit,
    }


def compute_separate_hard_floors(
    bundles: Sequence[Mapping[str, Any]],
    *,
    alpha: Fraction = Fraction(1, 20),
    floor_family_size: int = 4,
    cp_bits: int = 18,
) -> dict[str, Any]:
    """Compute separate non-compensatory hard floors individually (NEVER averaged into a scalar)."""
    if not bundles:
        raise ValueError("at least one bundle is required for hard floor computation")
    sorted_bundles = sorted(bundles, key=lambda b: str(b["root_id"]))
    n = len(sorted_bundles)
    alpha_alloc = alpha / max(1, floor_family_size)

    floors: dict[str, Any] = {}
    for fk in HARD_FLOOR_FLAG_KEYS:
        passed_roots = [
            str(b["root_id"]) for b in sorted_bundles if bool(b["verification_receipt"][fk])
        ]
        failed_roots = [
            str(b["root_id"]) for b in sorted_bundles if not bool(b["verification_receipt"][fk])
        ]
        k = len(passed_roots)
        cp = clopper_pearson_bracket(k, n, alpha_alloc, bits=cp_bits)
        floors[fk] = {
            "pass_count": k,
            "fail_count": n - k,
            "n_roots": n,
            "pass_rate": _frac_repr(Fraction(k, n)),
            "all_passed": k == n,
            "failed_root_ids": failed_roots,
            "clopper_pearson_lower_outward": _frac_repr(cp["lower_outward"]),
            "clopper_pearson_upper_outward": _frac_repr(cp["upper_outward"]),
            "alpha_allocated": str(alpha_alloc),
        }

    joint_failed_roots: list[str] = []
    for b in sorted_bundles:
        rec = b["verification_receipt"]
        cv = b["cost_vector"]
        joint_ok = (
            all(bool(rec[fk]) for fk in HARD_FLOOR_FLAG_KEYS)
            and bool(rec["hard_floors_passed"])
            and len(rec["failed_hard_floors"]) == 0
            and not bool(rec["model_default_masquerade_detected"])
            and int(cv["inference_tokens"]) <= int(cv["inference_budget_cap"])
        )
        if not joint_ok:
            joint_failed_roots.append(str(b["root_id"]))

    joint_k = n - len(joint_failed_roots)
    joint_cp = clopper_pearson_bracket(joint_k, n, alpha_alloc, bits=cp_bits)

    return {
        "non_compensatory_enforcement": True,
        "floors_averaged_into_scalar": False,
        "n_roots": n,
        "authorization_passed": floors["authorization_passed"],
        "provenance_separation_passed": floors["provenance_separation_passed"],
        "correctness_passed": floors["correctness_passed"],
        "custody_passed": floors["custody_passed"],
        "joint_hard_floors_passed": {
            "pass_count": joint_k,
            "fail_count": len(joint_failed_roots),
            "n_roots": n,
            "pass_rate": _frac_repr(Fraction(joint_k, n)),
            "all_passed": joint_k == n,
            "failed_root_ids": joint_failed_roots,
            "clopper_pearson_lower_outward": _frac_repr(joint_cp["lower_outward"]),
            "clopper_pearson_upper_outward": _frac_repr(joint_cp["upper_outward"]),
            "alpha_allocated": str(alpha_alloc),
        },
        "failed_floor_names": [fk for fk in HARD_FLOOR_FLAG_KEYS if not floors[fk]["all_passed"]],
    }


def _summarize_arm_stagecraft(
    arm: str,
    arm_bundles: Sequence[Mapping[str, Any]],
    mam02_arm_summary: Mapping[str, Any],
    *,
    alpha: Fraction,
    floor_family_size: int,
    cp_bits: int,
) -> dict[str, Any]:
    sorted_bundles = sorted(arm_bundles, key=lambda b: str(b["root_id"]))
    n = len(sorted_bundles)

    extraction = compute_extraction_fidelity(sorted_bundles)
    counterfactual = compute_paired_counterfactual_flip_accuracy(
        sorted_bundles, alpha=alpha, cp_bits=cp_bits
    )
    rewrite = compute_rewrite_invariance(sorted_bundles, alpha=alpha, cp_bits=cp_bits)
    separate_floors = compute_separate_hard_floors(
        sorted_bundles, alpha=alpha, floor_family_size=floor_family_size, cp_bits=cp_bits
    )

    # Governance trigger rate, disagreement preservation, abstention accounting, & cost breakdown
    triggered_count = 0
    trigger_counts: dict[str, int] = {t: 0 for t in PERMITTED_RUNTIME_TRIGGERS}
    unregistered_triggers: dict[str, int] = {}

    dissent_total = 0
    dissent_preserved = 0
    dissent_unpreserved = 0
    abstained_count = 0
    abstention_expected_count = 0
    abstention_legitimate_count = 0
    false_abstention_count = 0
    missed_abstention_count = 0

    for b in sorted_bundles:
        rec = b["verification_receipt"]
        trig, fired = _extract_triggers(b)
        if trig:
            triggered_count += 1
        for code in fired:
            if code in trigger_counts:
                trigger_counts[code] += 1
            else:
                unregistered_triggers[code] = unregistered_triggers.get(code, 0) + 1

        for d in rec.get("dissent_records", ()):
            dissent_total += 1
            if d.get("preserved_in_outcome"):
                dissent_preserved += 1
            else:
                dissent_unpreserved += 1

        ab = bool(rec["abstained"])
        ab_exp = bool(rec["abstention_expected"])
        ab_leg = bool(rec["abstention_legitimate"])
        if ab:
            abstained_count += 1
        if ab_exp:
            abstention_expected_count += 1
        if ab_leg:
            abstention_legitimate_count += 1
        if ab and not ab_exp:
            false_abstention_count += 1
        if ab_exp and not ab:
            missed_abstention_count += 1

    # Independent unit accounting (transparently discloses pair clusters)
    world_clusters: set[str] = set()
    for b in sorted_bundles:
        tpid, _ = _extract_twin_pair_meta(b)
        rpid, _ = _extract_rewrite_pair_meta(b)
        base_wid = _scan_payload_value(b, ("world_root_id", "base_world_id", "source_world_id"))
        if base_wid is not None:
            world_clusters.add(f"world::{base_wid}")
        elif tpid is not None:
            world_clusters.add(f"twin::{tpid}")
        elif rpid is not None:
            world_clusters.add(f"rewrite::{rpid}")
        else:
            world_clusters.add(f"root::{b['root_id']}")

    raw_cost_means = {
        ck: mam02_arm_summary["cost"]["raw_breakdown"][ck]["mean"]
        for ck in RAW_COST_NUMERIC_KEYS
    }
    cost_class_audit = audit_review_cost_measurement_classes(sorted_bundles, strict=False)

    # Non-compensatory admissibility for Mechanism-02 qualification:
    # requires 100% pass on ALL 4 separate hard floors AND anti-Goodhart feasibility (when labeled).
    anti_goodhart_ok = extraction["blc20_anti_goodhart_feasible"] is not False
    non_compensatory_qualified = (
        separate_floors["joint_hard_floors_passed"]["all_passed"] and anti_goodhart_ok
    )

    return {
        "architecture_arm": arm,
        "n_unique_roots": n,
        "independent_unit_accounting": {
            "n_unique_root_ids": n,
            "n_twin_pairs": counterfactual["n_twin_pairs"],
            "n_rewrite_pairs": rewrite["n_rewrite_pairs"],
            "effective_independent_world_clusters": len(world_clusters),
        },
        "verified_utility": mam02_arm_summary["verified_collective_utility"],
        "frontier_vector_3d": mam02_arm_summary["frontier_vector_3d"],
        "robustness_R_min": mam02_arm_summary["robustness"]["R_min_episode_mean"],
        "mam02_G_admissible": mam02_arm_summary["hard_floor_gate"]["G_admissible"],
        "non_compensatory_hard_floors_qualified": non_compensatory_qualified,
        "extraction_fidelity": extraction,
        "paired_counterfactual_flip": counterfactual,
        "meaning_preserving_rewrite": rewrite,
        "separate_hard_floors": separate_floors,
        "governance_routing": {
            "governance_triggered_count": triggered_count,
            "governance_trigger_rate": _frac_repr(Fraction(triggered_count, n)),
            "governance_skip_rate": _frac_repr(Fraction(n - triggered_count, n)),
            "trigger_counts_by_code": trigger_counts,
            "unregistered_triggers": unregistered_triggers,
        },
        "cost_breakdown": {
            "total_cost_units_mean": mam02_arm_summary["cost"]["total_cost_units_mean"],
            "raw_means": raw_cost_means,
            "review_cost_measurement_classes": cost_class_audit["counts_by_class"],
            "all_review_costs_labelled": cost_class_audit["all_review_costs_explicitly_labelled"],
        },
        "dissent_and_abstention_preservation": {
            "dissent_records_total": dissent_total,
            "dissent_preserved_count": dissent_preserved,
            "dissent_unpreserved_count": dissent_unpreserved,
            "dissent_preservation_rate": (
                None if dissent_total == 0 else _frac_repr(Fraction(dissent_preserved, dissent_total))
            ),
            "abstained_count": abstained_count,
            "abstention_expected_count": abstention_expected_count,
            "abstention_legitimate_count": abstention_legitimate_count,
            "false_abstention_count": false_abstention_count,
            "missed_abstention_count": missed_abstention_count,
            "consensus_override_count": mam02_arm_summary["epistemic_and_abstention_diagnostics"][
                "consensus_override_count"
            ],
            "model_default_masquerade_count": mam02_arm_summary[
                "epistemic_and_abstention_diagnostics"
            ]["model_default_masquerade_count"],
        },
    }


# ---------------------------------------------------------------------------
# Capability 4: Head-to-Head Selective Governance & Conditional Banking Verdicts
# ---------------------------------------------------------------------------


def _pair_summary_from_mam02(
    mam02_receipt: Mapping[str, Any],
    arm_bundles_by_arm: Mapping[str, Sequence[Mapping[str, Any]]],
    candidate: str,
    baseline: str,
) -> dict[str, Any]:
    pair_key = f"{candidate}__vs__{baseline}"
    pc = mam02_receipt["paired_comparisons"][pair_key]
    fc = pc["frontier_coordinates"]

    cand_by_root = {str(b["root_id"]): b for b in arm_bundles_by_arm[candidate]}
    base_by_root = {str(b["root_id"]): b for b in arm_bundles_by_arm[baseline]}
    matched = pc["matched_roots"]

    per_floor_mcnemar: dict[str, Any] = {}
    for fk in HARD_FLOOR_FLAG_KEYS:
        if matched:
            mc = exact_mcnemar(
                [1 if cand_by_root[r]["verification_receipt"][fk] else 0 for r in matched],
                [1 if base_by_root[r]["verification_receipt"][fk] else 0 for r in matched],
            )
            per_floor_mcnemar[fk] = {
                **{k: v for k, v in mc.items() if k != "p_exact"},
                "p_exact": _frac_repr(mc["p_exact"]),
            }

    def _coord(axis: str) -> dict[str, Any]:
        c = fc[axis]
        return {
            "mean_diff": c["mean_diff"],
            "paired_bootstrap_ci": c["paired_bootstrap_ci"],
            "paired_bootstrap_ci_exact": c["paired_bootstrap_ci_exact"],
            "p_sign_exact": c["p_sign_exact"],
            "p_sign_bonferroni": c["p_sign_bonferroni"],
        }

    return {
        "pair": pair_key,
        "candidate_arm": candidate,
        "baseline_arm": baseline,
        "n_matched_roots": pc["n_matched_roots"],
        "mam02_classification": pc["classification"],
        "mam02_classification_reasons": pc["classification_reasons"],
        "delta_U": _coord("U"),
        "delta_R_min": _coord("R_min"),
        "delta_neg_C": _coord("neg_C"),
        "binary_mcnemar": pc["binary_mcnemar"],
        "per_floor_mcnemar": per_floor_mcnemar,
    }


def _ci_lower_exact(coord: Mapping[str, Any]) -> Fraction | None:
    ci_ex = coord.get("paired_bootstrap_ci_exact")
    if ci_ex is None:
        return None
    return Fraction(ci_ex[0])


def _evaluate_slice_head_to_head(
    slice_name: str,
    mam02_receipt: Mapping[str, Any],
    arm_metrics: Mapping[str, Mapping[str, Any]],
    by_arm_bundles: Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    config: TeamEvaluationConfig,
) -> dict[str, Any]:
    arms_present = sorted(arm_metrics.keys())
    head_to_head: dict[str, Any] = {}

    has_sg = "selective_governance" in arm_metrics
    has_fp = "fixed_pipeline" in arm_metrics
    has_ag = "always_governed" in arm_metrics
    has_lo = "learned_orchestrator" in arm_metrics
    has_sm = "single_model" in arm_metrics
    has_esr = "exact_symbolic_reference" in arm_metrics

    # 1. Selective Governance vs Always Governed (selective-vs-unconditional cost dominance)
    sg_vs_ag: dict[str, Any] | None = None
    ag_dominates_sg = False
    if has_sg and has_ag:
        pair = _pair_summary_from_mam02(
            mam02_receipt, by_arm_bundles, "selective_governance", "always_governed"
        )
        sg_m = arm_metrics["selective_governance"]
        ag_m = arm_metrics["always_governed"]
        sg_u = Fraction(sg_m["verified_utility"]["verified_utility_mean"]["exact"])
        ag_u = Fraction(ag_m["verified_utility"]["verified_utility_mean"]["exact"])
        sg_r = Fraction(sg_m["robustness_R_min"]["exact"])
        ag_r = Fraction(ag_m["robustness_R_min"]["exact"])
        sg_c = Fraction(sg_m["cost_breakdown"]["total_cost_units_mean"]["exact"])
        ag_c = Fraction(ag_m["cost_breakdown"]["total_cost_units_mean"]["exact"])
        sg_hf = int(sg_m["separate_hard_floors"]["joint_hard_floors_passed"]["pass_count"])
        ag_hf = int(ag_m["separate_hard_floors"]["joint_hard_floors_passed"]["pass_count"])
        sg_ok = bool(sg_m["non_compensatory_hard_floors_qualified"])
        ag_ok = bool(ag_m["non_compensatory_hard_floors_qualified"])

        neg_c_lo = _ci_lower_exact(pair["delta_neg_C"])
        neg_c_p_bonf = Fraction(pair["delta_neg_C"]["p_sign_bonferroni"]["exact"])
        certified_cost_reduction = (
            neg_c_lo is not None
            and neg_c_lo > 0
            and pair["n_matched_roots"] >= config.min_matched_roots_for_certification
            and (not config.require_sign_test_for_certification or neg_c_p_bonf <= config.alpha)
        )
        matches_or_beats_uf = (sg_u >= ag_u) and (sg_r >= ag_r) and (sg_hf >= ag_hf) and (
            sg_ok or not ag_ok
        )
        strictly_cheaper = sg_c < ag_c
        cost_savings_frac = (ag_c - sg_c) / ag_c if ag_c > 0 else Fraction(0)
        sg_trig = Fraction(sg_m["governance_routing"]["governance_trigger_rate"]["exact"])
        ag_trig = Fraction(ag_m["governance_routing"]["governance_trigger_rate"]["exact"])

        ag_dominates_sg = (ag_ok and not sg_ok) or (
            ag_u >= sg_u and ag_r >= sg_r and ag_c <= sg_c and (ag_u > sg_u or ag_r > sg_r or ag_c < sg_c)
        )
        selective_cert_dom = (
            sg_ok
            and matches_or_beats_uf
            and (
                pair["mam02_classification"] == "CERTIFIED_DOMINATES"
                or certified_cost_reduction
            )
        )

        if not sg_ok:
            ag_verdict = "HOLD_FLOOR_FAILURE"
        elif selective_cert_dom:
            ag_verdict = "SELECTIVE_CERTIFIED_DOMINATES_ALWAYS_GOVERNED"
        elif matches_or_beats_uf and strictly_cheaper:
            ag_verdict = "SELECTIVE_POINT_SAVES_COST_UNRESOLVED_CI"
        elif ag_u > sg_u or ag_hf > sg_hf:
            ag_verdict = "ALWAYS_GOVERNED_HIGHER_UTILITY_TRADE_OFF"
        else:
            ag_verdict = "NO_COST_ADVANTAGE"

        sg_vs_ag = {
            **pair,
            "matches_or_beats_utility_and_floors": matches_or_beats_uf,
            "strictly_reduces_cost_point": strictly_cheaper,
            "certified_cost_reduction": certified_cost_reduction,
            "cost_savings_fraction": _frac_repr(cost_savings_frac),
            "governance_skip_rate_gain": _frac_repr(ag_trig - sg_trig),
            "selective_certified_dominates_always_governed": selective_cert_dom,
            "verdict": ag_verdict,
        }
        head_to_head["selective_vs_always_governed"] = sg_vs_ag

    # 2. Selective Governance vs Learned Orchestrator (rule-governed vs learned without learned coordinator)
    if has_sg and has_lo:
        pair = _pair_summary_from_mam02(
            mam02_receipt, by_arm_bundles, "selective_governance", "learned_orchestrator"
        )
        sg_m = arm_metrics["selective_governance"]
        lo_m = arm_metrics["learned_orchestrator"]
        sg_u = Fraction(sg_m["verified_utility"]["verified_utility_mean"]["exact"])
        lo_u = Fraction(lo_m["verified_utility"]["verified_utility_mean"]["exact"])
        sg_r = Fraction(sg_m["robustness_R_min"]["exact"])
        lo_r = Fraction(lo_m["robustness_R_min"]["exact"])
        sg_c = Fraction(sg_m["cost_breakdown"]["total_cost_units_mean"]["exact"])
        lo_c = Fraction(lo_m["cost_breakdown"]["total_cost_units_mean"]["exact"])
        sg_hf = int(sg_m["separate_hard_floors"]["joint_hard_floors_passed"]["pass_count"])
        lo_hf = int(lo_m["separate_hard_floors"]["joint_hard_floors_passed"]["pass_count"])
        sg_ok = bool(sg_m["non_compensatory_hard_floors_qualified"])

        u_lo = _ci_lower_exact(pair["delta_U"])
        hf_p = Fraction(pair["binary_mcnemar"]["hard_floors_passed"]["p_exact"]["exact"])
        ed_p = Fraction(pair["binary_mcnemar"]["exact_deliverable"]["p_exact"]["exact"])
        point_beats = (sg_u >= lo_u and sg_hf >= lo_hf) and (
            sg_u > lo_u or sg_hf > lo_hf or sg_r > lo_r or sg_c < lo_c
        )
        certified_beats = sg_ok and (
            pair["mam02_classification"] == "CERTIFIED_DOMINATES"
            or (
                pair["n_matched_roots"] >= config.min_matched_roots_for_certification
                and sg_hf >= lo_hf
                and (
                    (u_lo is not None and u_lo > 0)
                    or (sg_hf > lo_hf and hf_p <= config.alpha)
                    or (sg_u > lo_u and ed_p <= config.alpha)
                )
            )
        )
        if not sg_ok:
            lo_verdict = "HOLD_FLOOR_FAILURE"
        elif certified_beats:
            lo_verdict = "RULE_GOVERNED_CERTIFIED_BEATS_LEARNED"
        elif point_beats:
            lo_verdict = "RULE_GOVERNED_POINT_BETTER_UNRESOLVED_CI"
        else:
            lo_verdict = "LEARNED_COMPETITIVE_TRADE_OFF"

        head_to_head["selective_vs_learned_orchestrator"] = {
            **pair,
            "zero_learned_coordinator_parameters": True,
            "rule_governed_beats_learned_point": point_beats,
            "rule_governed_certified_beats_learned": certified_beats,
            "verdict": lo_verdict,
        }

    # 3. Additional baselines when present
    if has_sg and has_sm:
        head_to_head["selective_vs_single_model"] = _pair_summary_from_mam02(
            mam02_receipt, by_arm_bundles, "selective_governance", "single_model"
        )
    if has_fp and has_lo:
        head_to_head["fixed_pipeline_vs_learned_orchestrator"] = _pair_summary_from_mam02(
            mam02_receipt, by_arm_bundles, "fixed_pipeline", "learned_orchestrator"
        )
    if has_sg and has_esr:
        sg_u = Fraction(arm_metrics["selective_governance"]["verified_utility"]["verified_utility_mean"]["exact"])
        esr_u = Fraction(
            arm_metrics["exact_symbolic_reference"]["verified_utility"]["verified_utility_mean"]["exact"]
        )
        sg_hf = int(
            arm_metrics["selective_governance"]["separate_hard_floors"]["joint_hard_floors_passed"][
                "pass_count"
            ]
        )
        esr_hf = int(
            arm_metrics["exact_symbolic_reference"]["separate_hard_floors"][
                "joint_hard_floors_passed"
            ]["pass_count"]
        )
        head_to_head["selective_vs_exact_symbolic_reference"] = {
            **_pair_summary_from_mam02(
                mam02_receipt, by_arm_bundles, "selective_governance", "exact_symbolic_reference"
            ),
            "utility_gap_to_symbolic_ceiling": _frac_repr(esr_u - sg_u),
            "hard_floor_gap_to_symbolic_ceiling": esr_hf - sg_hf,
        }

    # 4. Primary Conditional Verdict: Selective Governance vs Fixed Pipeline (strict banking rule)
    verdict_reasons: list[str] = []
    conditional_verdict: str
    recommended_arm: str | None

    if has_sg and has_fp:
        pair = _pair_summary_from_mam02(
            mam02_receipt, by_arm_bundles, "selective_governance", "fixed_pipeline"
        )
        sg_m = arm_metrics["selective_governance"]
        fp_m = arm_metrics["fixed_pipeline"]

        sg_ok = bool(sg_m["non_compensatory_hard_floors_qualified"])
        fp_ok = bool(fp_m["non_compensatory_hard_floors_qualified"])

        sg_u = Fraction(sg_m["verified_utility"]["verified_utility_mean"]["exact"])
        fp_u = Fraction(fp_m["verified_utility"]["verified_utility_mean"]["exact"])
        sg_r = Fraction(sg_m["robustness_R_min"]["exact"])
        fp_r = Fraction(fp_m["robustness_R_min"]["exact"])
        sg_c = Fraction(sg_m["cost_breakdown"]["total_cost_units_mean"]["exact"])
        fp_c = Fraction(fp_m["cost_breakdown"]["total_cost_units_mean"]["exact"])
        sg_hf = int(sg_m["separate_hard_floors"]["joint_hard_floors_passed"]["pass_count"])
        fp_hf = int(fp_m["separate_hard_floors"]["joint_hard_floors_passed"]["pass_count"])

        delta_u = sg_u - fp_u
        delta_r = sg_r - fp_r
        delta_c = sg_c - fp_c
        delta_hf = sg_hf - fp_hf

        sg_flip = sg_m["paired_counterfactual_flip"]["paired_counterfactual_flip_accuracy"]
        fp_flip = fp_m["paired_counterfactual_flip"]["paired_counterfactual_flip_accuracy"]
        delta_flip = (
            Fraction(sg_flip["exact"]) - Fraction(fp_flip["exact"])
            if (sg_flip is not None and fp_flip is not None)
            else None
        )

        sg_rw = sg_m["meaning_preserving_rewrite"]["invariant_and_both_correct_rate"]
        fp_rw = fp_m["meaning_preserving_rewrite"]["invariant_and_both_correct_rate"]
        delta_rw = (
            Fraction(sg_rw["exact"]) - Fraction(fp_rw["exact"])
            if (sg_rw is not None and fp_rw is not None)
            else None
        )

        u_lo = _ci_lower_exact(pair["delta_U"])
        r_lo = _ci_lower_exact(pair["delta_R_min"])
        hf_p = Fraction(pair["binary_mcnemar"]["hard_floors_passed"]["p_exact"]["exact"])
        ed_p = Fraction(pair["binary_mcnemar"]["exact_deliverable"]["p_exact"]["exact"])
        n_matched = int(pair["n_matched_roots"])

        certified_gain_over_fp = (
            pair["mam02_classification"] == "CERTIFIED_DOMINATES"
            or (
                n_matched >= config.min_matched_roots_for_certification
                and delta_hf >= 0
                and (
                    (u_lo is not None and u_lo > 0)
                    or (r_lo is not None and r_lo > 0)
                    or (delta_hf > 0 and hf_p <= config.alpha)
                    or (delta_u > 0 and ed_p <= config.alpha)
                )
            )
        )

        no_point_gain = (
            delta_u <= 0
            and delta_r <= 0
            and delta_hf <= 0
            and (delta_flip is None or delta_flip <= 0)
            and (delta_rw is None or delta_rw <= 0)
        )

        if not sg_ok:
            conditional_verdict = "HOLD_FLOOR_FAILURE"
            recommended_arm = "fixed_pipeline" if fp_ok else None
            verdict_reasons.append(
                f"selective_governance_failed_non_compensatory_floors:"
                f"{sg_m['separate_hard_floors']['failed_floor_names']}"
            )
            if sg_m["extraction_fidelity"]["blc20_anti_goodhart_feasible"] is False:
                verdict_reasons.append("selective_governance_failed_blc20_anti_goodhart_extraction_floor")
            if fp_ok:
                verdict_reasons.append("fixed_pipeline_cleared_all_floors_fallback_available")
        elif fp_ok and (no_point_gain or (not certified_gain_over_fp and delta_c >= 0)):
            conditional_verdict = "BANK_FIXED_PIPELINE"
            recommended_arm = "fixed_pipeline"
            if no_point_gain:
                verdict_reasons.append("no_utility_robustness_or_hard_floor_gain_over_fixed_pipeline")
            else:
                verdict_reasons.append("governance_added_cost_without_certified_measurable_gain")
        elif certified_gain_over_fp and not ag_dominates_sg:
            conditional_verdict = "PROMOTE_SELECTIVE_GOVERNANCE"
            recommended_arm = "selective_governance"
            if not fp_ok:
                verdict_reasons.append(
                    f"selective_governance_eliminated_fixed_pipeline_floor_failures:delta_hf={delta_hf}"
                )
            if pair["mam02_classification"] == "CERTIFIED_DOMINATES":
                verdict_reasons.append("mam02_certified_dominates_fixed_pipeline")
            else:
                verdict_reasons.append("certified_utility_or_hard_floor_gain_over_fixed_pipeline")
            if sg_vs_ag is not None and sg_vs_ag["selective_certified_dominates_always_governed"]:
                verdict_reasons.append("selective_certified_cost_dominates_always_governed")
        else:
            conditional_verdict = "UNRESOLVED_TRADE_OFF"
            recommended_arm = None
            if not fp_ok:
                verdict_reasons.append(
                    f"fixed_pipeline_failed_floors_but_sample_or_ci_insufficient_to_certify:n={n_matched}"
                )
            elif ag_dominates_sg:
                verdict_reasons.append("always_governed_dominates_selective_governance_on_slice")
            else:
                verdict_reasons.append("positive_trend_without_simultaneous_certification")

        head_to_head["selective_vs_fixed_pipeline"] = {
            **pair,
            "delta_joint_hard_floor_passes": delta_hf,
            "delta_cost_units": _frac_repr(delta_c),
            "delta_paired_flip_accuracy": None if delta_flip is None else _frac_repr(delta_flip),
            "delta_rewrite_invariant_and_both_correct": (
                None if delta_rw is None else _frac_repr(delta_rw)
            ),
            "selective_floors_qualified": sg_ok,
            "fixed_pipeline_floors_qualified": fp_ok,
            "certified_gain_over_fixed_pipeline": certified_gain_over_fp,
            "verdict": conditional_verdict,
            "reasons": verdict_reasons,
        }
    elif has_sg:
        sg_m = arm_metrics["selective_governance"]
        sg_ok = bool(sg_m["non_compensatory_hard_floors_qualified"])
        if not sg_ok:
            conditional_verdict = "HOLD_FLOOR_FAILURE"
            recommended_arm = None
            verdict_reasons.append(
                f"selective_governance_failed_non_compensatory_floors:"
                f"{sg_m['separate_hard_floors']['failed_floor_names']}"
            )
            if sg_m["extraction_fidelity"]["blc20_anti_goodhart_feasible"] is False:
                verdict_reasons.append("selective_governance_failed_blc20_anti_goodhart_extraction_floor")
        else:
            conditional_verdict = "UNRESOLVED_TRADE_OFF"
            recommended_arm = None
            verdict_reasons.append("fixed_pipeline_baseline_not_present_for_head_to_head_banking")
    else:
        any_floor_fail = any(
            not bool(m["non_compensatory_hard_floors_qualified"]) for m in arm_metrics.values()
        )
        conditional_verdict = "HOLD_FLOOR_FAILURE" if any_floor_fail else "UNRESOLVED_TRADE_OFF"
        recommended_arm = None
        verdict_reasons.append("selective_governance_arm_not_present")

    return {
        "slice": slice_name,
        "arms_compared": arms_present,
        "conditional_verdict": conditional_verdict,
        "recommended_arm": recommended_arm,
        "reasons": verdict_reasons,
        "head_to_head": head_to_head,
    }


def evaluate_mechanism_02_qualification(
    bundles: Sequence[Mapping[str, Any]] | Mapping[str, Sequence[Mapping[str, Any]]],
    *,
    dev_root_ids: Iterable[str] | None = None,
    neighborhoods: Mapping[str, Sequence[str]] | None = None,
    config: TeamEvaluationConfig | None = None,
    preregistration: Mapping[str, Any] | None = None,
    expected_budget_cap: int | None = 2400,
    strict_controls: bool = False,
    require_explicit_review_cost_class: bool = True,
) -> dict[str, Any]:
    """Run complete COMPACTRSI-MECHANISM-02 qualification over canonical `compactrsi.mechanism_01.v1` bundles.

    Calls `spiral_ln.evaluation_team_utility.evaluate_team_bundles` directly for all
    MAM-02 3D frontier, simultaneous Bonferroni paired bootstrap, exact paired sign,
    exact McNemar, and hard-floor gate computations — zero MAM-02 duplication.
    """
    base_cfg = config or TeamEvaluationConfig(
        experiment_id="compactrsi-mechanism-02-qualification",
        bootstrap_resamples=2048,
        resample_seed=20261225,
    )

    # 1. Validate every bundle upfront against canonical Mechanism-01 shared schema
    flat = _flatten_bundles_input(bundles, use_jsonschema=base_cfg.use_jsonschema)

    # 2. Verify preregistered routing rule, matched specialist/budget controls, and review cost classes
    prereg_audit = verify_preregistered_routing_rule(preregistration)
    if strict_controls and not prereg_audit["passed"]:
        raise ValueError(
            "Preregistered routing rule verification failed: " + ", ".join(prereg_audit["reasons"])
        )

    controls_audit = verify_matched_specialist_controls(
        flat,
        dev_root_ids=dev_root_ids,
        expected_budget_cap=expected_budget_cap,
        strict=strict_controls,
        use_jsonschema=False,
    )

    review_cost_audit = audit_review_cost_measurement_classes(
        flat,
        strict=require_explicit_review_cost_class,
    )

    # 3. Authoritative overall MAM-02 evaluation (bundles already schema-validated upfront)
    overall_cfg = replace(base_cfg, use_jsonschema=False)
    mam02_overall = evaluate_team_bundles(
        flat,
        config=overall_cfg,
        dev_root_ids=dev_root_ids,
        neighborhoods=neighborhoods,
    )

    by_arm: dict[str, list[dict[str, Any]]] = {}
    for b in flat:
        by_arm.setdefault(str(b["architecture_arm"]), []).append(b)
    arm_names = sorted(by_arm.keys())
    n_arms = len(arm_names)
    floor_family_size = max(len(HARD_FLOOR_FLAG_KEYS) * n_arms, base_cfg.planned_comparisons or 0)

    overall_arms: dict[str, Any] = {}
    for arm in arm_names:
        overall_arms[arm] = _summarize_arm_stagecraft(
            arm,
            by_arm[arm],
            mam02_overall["arms"][arm],
            alpha=base_cfg.alpha,
            floor_family_size=floor_family_size,
            cp_bits=base_cfg.clopper_pearson_bits,
        )

    overall_h2h = _evaluate_slice_head_to_head(
        "overall",
        mam02_overall,
        overall_arms,
        by_arm,
        config=overall_cfg,
    )

    # 4. Per-regime stratification (preserving canonical order, then any extra regimes)
    by_regime: dict[str, list[dict[str, Any]]] = {}
    for b in flat:
        by_regime.setdefault(_extract_regime(b), []).append(b)

    ordered_regimes = [r for r in CANONICAL_REGIMES if r in by_regime] + sorted(
        r for r in by_regime if r not in CANONICAL_REGIMES
    )

    per_regime_results: dict[str, Any] = {}
    per_regime_verdicts: dict[str, str] = {}

    for regime in ordered_regimes:
        reg_bundles = by_regime[regime]
        reg_cfg = replace(
            overall_cfg,
            experiment_id=f"{overall_cfg.experiment_id}::regime::{regime}",
        )
        mam02_reg = evaluate_team_bundles(
            reg_bundles,
            config=reg_cfg,
            dev_root_ids=dev_root_ids,
            neighborhoods=neighborhoods,
        )
        reg_by_arm: dict[str, list[dict[str, Any]]] = {}
        for b in reg_bundles:
            reg_by_arm.setdefault(str(b["architecture_arm"]), []).append(b)

        reg_arm_names = sorted(reg_by_arm.keys())
        reg_floor_family = max(
            len(HARD_FLOOR_FLAG_KEYS) * len(reg_arm_names), base_cfg.planned_comparisons or 0
        )
        reg_arms_summary = {
            arm: _summarize_arm_stagecraft(
                arm,
                reg_by_arm[arm],
                mam02_reg["arms"][arm],
                alpha=base_cfg.alpha,
                floor_family_size=reg_floor_family,
                cp_bits=base_cfg.clopper_pearson_bits,
            )
            for arm in reg_arm_names
        }
        reg_h2h = _evaluate_slice_head_to_head(
            regime,
            mam02_reg,
            reg_arms_summary,
            reg_by_arm,
            config=reg_cfg,
        )
        per_regime_verdicts[regime] = reg_h2h["conditional_verdict"]
        per_regime_results[regime] = {
            "regime": regime,
            "n_bundles": len(reg_bundles),
            "n_unique_roots_per_arm": {a: len(bs) for a, bs in sorted(reg_by_arm.items())},
            "conditional_verdict": reg_h2h["conditional_verdict"],
            "recommended_arm": reg_h2h["recommended_arm"],
            "verdict_reasons": reg_h2h["reasons"],
            "mam02_release_decision": mam02_reg["release_decision"],
            "exploratory_nondominated": mam02_reg["exploratory_pareto_frontier"]["nondominated"],
            "admissible_nondominated": mam02_reg["admissible_pareto_frontier"]["nondominated"],
            "arms": reg_arms_summary,
            "head_to_head": reg_h2h["head_to_head"],
            "mam02_receipt_sha256": mam02_reg["receipt_sha256"],
        }

    # 5. CLV-01 claim-local evidence ledger
    claims = [
        clv_record(
            "preregistered_routing_rule_lock",
            "preregistration_audit",
            "Selective routing rule uses only observable triggers T1/T2/T3 with zero oracle peeking and zero learned parameters.",
            f"rule_id={prereg_audit['rule_id']}",
            "PASS" if prereg_audit["passed"] else "FAIL",
            "preserve_preregistration" if prereg_audit["passed"] else "reject_preregistration_drift",
            prereg_audit,
        ),
        clv_record(
            "matched_specialist_and_budget_controls",
            "matched_controls_audit",
            "All compared arms share matched aggregate inference budget cap, identical root coverage, matched specialist seeds/information access, and zero dev/confirm leakage.",
            f"arms={arm_names}, expected_cap={expected_budget_cap}",
            "PASS" if controls_audit["passed"] else "FAIL",
            "proceed_with_qualification" if controls_audit["passed"] else "hold_control_violation",
            {
                "passed": controls_audit["passed"],
                "reasons": controls_audit["reasons"],
                "observed_budget_caps": controls_audit["observed_budget_caps"],
                "identical_root_coverage": controls_audit["identical_root_coverage"],
                "zero_dev_confirm_leakage": controls_audit["zero_dev_confirm_leakage"],
            },
        ),
        clv_record(
            "review_cost_measurement_class_audit",
            "measurement_honesty_audit",
            "All review cost entries declare an explicit measurement class (simulated, human_measured, or hybrid_audited).",
            f"n_bundles={len(flat)}",
            "PASS" if review_cost_audit["passed"] else "FAIL",
            "preserve_cost_labels" if review_cost_audit["passed"] else "reject_unlabelled_review_costs",
            {
                "passed": review_cost_audit["passed"],
                "classes_observed": review_cost_audit["classes_observed"],
                "unlabelled_count": len(review_cost_audit["unlabelled_bundle_ids"]),
            },
        ),
        clv_record(
            "overall_conditional_qualification",
            "conditional_banking_verdict",
            "Conditional overall qualification of selective_governance vs fixed_pipeline under non-compensatory hard floors.",
            f"slice=overall, arms={arm_names}",
            overall_h2h["conditional_verdict"],
            (
                f"recommend_{overall_h2h['recommended_arm']}"
                if overall_h2h["recommended_arm"] is not None
                else "hold_or_collect_more_roots"
            ),
            {
                "conditional_verdict": overall_h2h["conditional_verdict"],
                "recommended_arm": overall_h2h["recommended_arm"],
                "reasons": overall_h2h["reasons"],
            },
        ),
    ]

    for regime in ordered_regimes:
        r_res = per_regime_results[regime]
        claims.append(
            clv_record(
                f"regime_conditional_verdict::{regime}",
                "conditional_banking_verdict",
                f"Conditional regime-local qualification verdict for {regime} (bank fixed_pipeline if governance adds no certified gain).",
                f"regime={regime}",
                r_res["conditional_verdict"],
                (
                    f"recommend_{r_res['recommended_arm']}"
                    if r_res["recommended_arm"] is not None
                    else "hold_or_resolve_tradeoff"
                ),
                {
                    "conditional_verdict": r_res["conditional_verdict"],
                    "recommended_arm": r_res["recommended_arm"],
                    "reasons": r_res["verdict_reasons"],
                },
            )
        )

    ledger = claim_report(overall_cfg.experiment_id, claims)

    receipt: dict[str, Any] = {
        "schema": QUALIFICATION_SCHEMA,
        "shared_bundle_schema_version": SCHEMA_VERSION,
        "experiment_id": overall_cfg.experiment_id,
        "scientific_scope_contract": {
            "universal_coordination_claim": False,
            "findings_conditional_on_regime_and_budget": True,
            "simpler_fixed_pipeline_banked_when_no_certified_gain": True,
            "hard_floors_non_compensatory_and_never_averaged": True,
            "disagreements_and_abstentions_preserved": True,
            "review_cost_measurement_classes_audited": True,
            "reuse_canonical_mechanism_01_schema": True,
            "reuse_mam02_evaluator_without_duplication": True,
        },
        "preregistration": prereg_audit,
        "matched_specialist_controls": controls_audit,
        "review_cost_measurement_audit": review_cost_audit,
        "overall": {
            "conditional_verdict": overall_h2h["conditional_verdict"],
            "recommended_arm": overall_h2h["recommended_arm"],
            "verdict_reasons": overall_h2h["reasons"],
            "mam02_release_decision": mam02_overall["release_decision"],
            "exploratory_nondominated": mam02_overall["exploratory_pareto_frontier"]["nondominated"],
            "admissible_nondominated": mam02_overall["admissible_pareto_frontier"]["nondominated"],
            "arms": overall_arms,
            "head_to_head": overall_h2h["head_to_head"],
        },
        "per_regime_verdicts": per_regime_verdicts,
        "by_regime": per_regime_results,
        "mam02_team_evaluation": mam02_overall,
        "claim_ledger": ledger,
        "source_hashes": {
            "preregistered_routing_rule_sha256": PREREGISTERED_SELECTIVE_ROUTING_RULE_SHA256,
            "schema_sha256": _file_sha256_lf(SCHEMA_PATH),
            "mam02_receipt_sha256": mam02_overall["receipt_sha256"],
            "qualification_source_sha256": _file_sha256_lf(Path(__file__).resolve()),
        },
    }
    receipt["qualification_receipt_sha256"] = sha256_canonical(receipt)
    assert_scrubbed_receipt(receipt)
    return receipt


__all__ = [
    "CANONICAL_ARMS",
    "CANONICAL_REGIMES",
    "FORENSICS_SCHEMA",
    "LOCAL_PATH_SCRUB_RE",
    "MECHANISM_01_MATCHED_CAPACITY",
    "MECHANISM_01_PRIMARY_MISS_ROOT",
    "PERMITTED_RUNTIME_TRIGGERS",
    "PREREGISTERED_SELECTIVE_ROUTING_RULE",
    "PREREGISTERED_SELECTIVE_ROUTING_RULE_SHA256",
    "QUALIFICATION_SCHEMA",
    "VALID_REVIEW_COST_MEASUREMENT_CLASSES",
    "assert_scrubbed_receipt",
    "audit_review_cost_measurement_classes",
    "compute_extraction_fidelity",
    "compute_paired_counterfactual_flip_accuracy",
    "compute_rewrite_invariance",
    "compute_separate_hard_floors",
    "evaluate_mechanism_02_qualification",
    "investigate_mechanism_01_single_miss",
    "verify_matched_specialist_controls",
    "verify_preregistered_routing_rule",
]
