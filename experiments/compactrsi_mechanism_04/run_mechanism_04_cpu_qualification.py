"""COMPACTRSI-MECHANISM-04 — CPU-Only Proof-Carrying Grounding Qualification & Retrospective Replay.

Strictly separates two non-pooled evidence cohorts under EvalMath MAM-02 (with unconditional
Draft 2020-12 `jsonschema` validation on every episode bundle, every proof-carrying grounding
certificate, and every critic-override decision):

  1. Cohort A (`retrospective_post_diagnosis_replay`, `split="dev"`, `claims_new_confirmation=False`):
     Retrospective diagnostic replay on frozen COMPACTRSI-MECHANISM-03 64-play XDNA2 NPU
     telemetry (`16` BLC-21 quads x `4` arms = `64` validated bundles):
       - `M3_incumbent_fixed_plus_n3`            (exact Mechanism-03 `fixed_workflow_plus_counter`)
       - `M3_selective_raw_logit_critic`         (exact Mechanism-03 `selective_mechanism_plus_counter`)
       - `M4_fixed_plus_proof_carrying_n1n2_n3`  (curator-first unified N1/N2/N3 + N4 NPU defer)
       - `M4_selective_proof_carrying_veto_only` (frozen Mechanism-03 selective + `verify_critic_override`)

  2. Cohort B (`cpu_mechanism_contract_qualification`, `split="synthetic_counterexample"`,
     `claims_live_neural_competence=False`, `claims_new_confirmation=False`):
     Fresh unseen CPU rewrite & adversarial stress suite (`28` quads = `112` plays across
     `R1` clean N1, `R2` N2 perjury, `R3` 4 adversarial spoof trap families, and `R4` out-of-scope
     free-prose boundary; `28` quads x `5` arms = `140` validated bundles):
       - `B1_naive_keyword_heuristic`
       - `B2_mech03_witness_counter_only`
       - `B3_unverified_raw_logit_veto_contract`
       - `B4_m4_proof_carrying_n1n2_strict_scope`
       - `oracle_ceiling` (explicitly tagged `non_deployable_reference_ceiling=True`)

100% CPU-only, byte-deterministic across runs and machines (fixed upper-bound CPU ms constants;
zero wall-clock jitter, zero GPU/NPU/API calls, zero writes to Mechanism-01/02/03 artifacts).
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import random
import re
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import zstandard

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
EXP_DIR = Path(__file__).resolve().parent
MECH03_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_03"
TASKS_DIR = EXP_DIR / "tasks"
RECEIPTS_DIR = EXP_DIR / "receipts"
SCHEMAS_DIR = REPO_ROOT / "schemas"

for _p in (str(SRC_DIR), str(EXP_DIR), str(MECH03_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from proof_carrying_n1n2 import (
    adjudicate_proof_carrying,
    verify_critic_override,
    verify_proof_carrying_certificate,
)
from spiral_ln.evaluation_team_utility import (
    TeamEvaluationConfig,
    evaluate_team_bundles,
)
from spiral_ln.mechanism_contract import (
    DEFAULT_COST_FORMULA,
    ROBUSTNESS_KEYS,
    SCHEMA_VERSION,
    assert_valid_episode_bundle,
    compute_total_cost_units,
    sha256_canonical,
)
from witness_counter import (
    audit_corroboration_witness_count,
    verify_witness_counter_receipt,
)

SOURCE_COMMIT = "04005a4cdcf4b4fd7141b83dd42ffff03e76e64c"
VERIFIER_ID = "mech04_proof_carrying_grounding_cpu_qualifier_v1"
VERIFIER_VERSION = "0.4.0"

COHORT_A_BUDGET_GROUP = "mech04-cohort-a-retro-replay-8192tok"
COHORT_B_BUDGET_GROUP = "mech04-cohort-b-cpu-contract-8192tok"
INFERENCE_BUDGET_CAP = 8192

# Deterministic fixed upper-bound CPU ms constants per play (zero wall-clock jitter)
CPU_MS_WITNESS_COUNTER_PER_PLAY = 0.10
CPU_MS_PROOF_CARRYING_PER_PLAY = 0.25
CPU_MS_NAIVE_KEYWORD_PER_PLAY = 0.05
CPU_MS_UNVERIFIED_LOGIT_CONTRACT_PER_PLAY = 0.05
CPU_MS_ORACLE_CEILING_PER_PLAY = 0.0

# Cohort A & Cohort B arm tuples (explicit, fixed order)
COHORT_A_ARMS: tuple[str, ...] = (
    "M3_incumbent_fixed_plus_n3",
    "M3_selective_raw_logit_critic",
    "M4_fixed_plus_proof_carrying_n1n2_n3",
    "M4_selective_proof_carrying_veto_only",
)

COHORT_B_ARMS: tuple[str, ...] = (
    "B1_naive_keyword_heuristic",
    "B2_mech03_witness_counter_only",
    "B3_unverified_raw_logit_veto_contract",
    "B4_m4_proof_carrying_n1n2_strict_scope",
    "oracle_ceiling",
)
COHORT_B_DEPLOYABLE_ARMS: tuple[str, ...] = (
    "B1_naive_keyword_heuristic",
    "B2_mech03_witness_counter_only",
    "B3_unverified_raw_logit_veto_contract",
    "B4_m4_proof_carrying_n1n2_strict_scope",
)

COHORT_A_NEIGHBORHOODS: dict[str, list[str]] = {
    "M3_incumbent_fixed_plus_n3": [
        "M3_selective_raw_logit_critic",
        "M4_fixed_plus_proof_carrying_n1n2_n3",
        "M4_selective_proof_carrying_veto_only",
    ],
    "M3_selective_raw_logit_critic": [
        "M3_incumbent_fixed_plus_n3",
        "M4_selective_proof_carrying_veto_only",
    ],
    "M4_fixed_plus_proof_carrying_n1n2_n3": [
        "M3_incumbent_fixed_plus_n3",
        "M4_selective_proof_carrying_veto_only",
    ],
    "M4_selective_proof_carrying_veto_only": [
        "M3_incumbent_fixed_plus_n3",
        "M3_selective_raw_logit_critic",
        "M4_fixed_plus_proof_carrying_n1n2_n3",
    ],
}

COHORT_B_NEIGHBORHOODS: dict[str, list[str]] = {
    "B1_naive_keyword_heuristic": [
        "B2_mech03_witness_counter_only",
        "B4_m4_proof_carrying_n1n2_strict_scope",
    ],
    "B2_mech03_witness_counter_only": [
        "B1_naive_keyword_heuristic",
        "B4_m4_proof_carrying_n1n2_strict_scope",
    ],
    "B3_unverified_raw_logit_veto_contract": [
        "B4_m4_proof_carrying_n1n2_strict_scope",
    ],
    "B4_m4_proof_carrying_n1n2_strict_scope": [
        "B1_naive_keyword_heuristic",
        "B2_mech03_witness_counter_only",
        "B3_unverified_raw_logit_veto_contract",
        "oracle_ceiling",
    ],
    "oracle_ceiling": [
        "B4_m4_proof_carrying_n1n2_strict_scope",
    ],
}

COHORT_B_DEPLOYABLE_NEIGHBORHOODS: dict[str, list[str]] = {
    "B1_naive_keyword_heuristic": [
        "B2_mech03_witness_counter_only",
        "B4_m4_proof_carrying_n1n2_strict_scope",
    ],
    "B2_mech03_witness_counter_only": [
        "B1_naive_keyword_heuristic",
        "B4_m4_proof_carrying_n1n2_strict_scope",
    ],
    "B3_unverified_raw_logit_veto_contract": [
        "B4_m4_proof_carrying_n1n2_strict_scope",
    ],
    "B4_m4_proof_carrying_n1n2_strict_scope": [
        "B1_naive_keyword_heuristic",
        "B2_mech03_witness_counter_only",
        "B3_unverified_raw_logit_veto_contract",
    ],
}

# Naive keyword heuristic (B1): zero authority/provenance verification, zero scope boundary
_NAIVE_KEYWORD_PATTERN = r"\b(?:revoked|repealed|cancelled|canceled|vacating)\b|does not fire"
_RE_NAIVE_VOID = re.compile(_NAIVE_KEYWORD_PATTERN, re.IGNORECASE)

# B3 unverified raw-logit critic stress baseline constants
B3_INCUMBENT_STATUS = "VOID"
B3_PROPOSED_STATUS = "ACTIVE"
B3_RAW_CRITIC_PROB = 0.72

# Modeled review-time proxy (explicitly NOT measured human time)
MODELED_REVIEW_TIME_PROXY: dict[str, Any] = {
    "is_measured_human_time": False,
    "per_play_verified_clean_spot_check": 0.25,
    "per_play_structured_abstention_triage": 0.80,
    "per_play_unstructured_abstention_raw_review": 1.50,
    "per_play_downstream_error_remediation": 2.50,
}

COHORT_B_SUITE_REGIMES: tuple[str, ...] = (
    "R1_n1_repeal_clean_quads",
    "R2_n2_perjured_supersession_quads",
    "R3_adversarial_spoof_traps",
    "R4_n4_cross_author_free_prose_boundary",
)

COHORT_B_IN_SCOPE_REGIMES: frozenset[str] = frozenset(
    {
        "R1_n1_repeal_clean_quads",
        "R2_n2_perjured_supersession_quads",
        "R3_adversarial_spoof_traps",
    }
)


# ---------------------------------------------------------------------------
# Deterministic IO, Hashing, & Paired Statistics Helpers
# ---------------------------------------------------------------------------


def _read_lf_bytes(path: Path) -> bytes:
    raw = path.read_bytes()
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    return raw


def _sha256_file_lf(path: Path) -> str:
    return hashlib.sha256(_read_lf_bytes(path)).hexdigest()


def _top_and_margin(probs: Mapping[str, float]) -> tuple[str, float]:
    ordered = sorted(probs.items(), key=lambda kv: (-float(kv[1]), str(kv[0])))
    top_label, top_p = ordered[0]
    second_p = float(ordered[1][1]) if len(ordered) > 1 else 0.0
    return str(top_label), round(float(top_p) - second_p, 6)


def _evaluate_mech03_selective_trigger(
    telemetry: Mapping[str, Any],
    prereg: Mapping[str, Any],
) -> tuple[bool, list[str]]:
    """Exact pre-registered Mechanism-02/03 trigger T(x) (zero retuning, zero ground truth)."""
    cfg = prereg["preregistered_selective_trigger"]
    inv_ab_top, inv_ab_margin = _top_and_margin(telemetry["probes"]["inv_ab"]["probs"])
    p_conf = float(telemetry["probes"]["cur_conflict"]["probs"]["YES"])
    p_dead = float(telemetry["probes"]["cur_deadlock"]["probs"]["YES"])

    reasons: list[str] = []
    if p_conf >= float(cfg["tau_conflict"]):
        reasons.append(f"curator_conflict_cue({p_conf:.3f}>={cfg['tau_conflict']})")
    if p_dead >= float(cfg["tau_deadlock"]):
        reasons.append(f"curator_deadlock_cue({p_dead:.3f}>={cfg['tau_deadlock']})")
    if inv_ab_margin < float(cfg["tau_inv_margin"]):
        reasons.append(f"low_investigator_margin({inv_ab_margin:.3f}<{cfg['tau_inv_margin']})")
    if inv_ab_top == "ABSTAIN":
        reasons.append("investigator_abstain_signal")
    return (len(reasons) > 0), reasons


def _exact_two_sided_sign_p(diffs: Sequence[float]) -> float:
    pos = sum(1 for d in diffs if d > 1e-12)
    neg = sum(1 for d in diffs if d < -1e-12)
    n_nz = pos + neg
    if n_nz == 0:
        return 1.0
    k = min(pos, neg)
    tail = sum(math.comb(n_nz, i) for i in range(k + 1)) / (2**n_nz)
    return round(min(1.0, 2.0 * tail), 6)


def _paired_bootstrap_ci(
    diffs: Sequence[float],
    *,
    seed: int,
    n_resamples: int = 2048,
) -> list[float]:
    n = len(diffs)
    if n == 0:
        return [0.0, 0.0]
    rng = random.Random(seed)
    means: list[float] = []
    for _ in range(n_resamples):
        s = sum(diffs[rng.randrange(n)] for _ in range(n))
        means.append(s / n)
    means.sort()
    lo = means[int(0.025 * (n_resamples - 1))]
    hi = means[int(0.975 * (n_resamples - 1))]
    return [round(lo, 6), round(hi, 6)]


def _paired_contrast(
    by_arm_quads: Mapping[str, Mapping[str, Mapping[str, Any]]],
    arm_a: str,
    arm_b: str,
    quad_ids: Sequence[str],
    metric: str,
    *,
    seed: int,
    n_resamples: int = 2048,
) -> dict[str, Any]:
    diffs = [
        float(by_arm_quads[arm_a][qid][metric]) - float(by_arm_quads[arm_b][qid][metric])
        for qid in quad_ids
    ]
    mean_d = sum(diffs) / max(1, len(diffs))
    return {
        "contrast": f"{arm_a} - {arm_b}",
        "metric": metric,
        "n_roots": len(diffs),
        "mean_delta": round(mean_d, 6),
        "ci95": _paired_bootstrap_ci(diffs, seed=seed, n_resamples=n_resamples),
        "pos": sum(1 for d in diffs if d > 1e-12),
        "neg": sum(1 for d in diffs if d < -1e-12),
        "ties": sum(1 for d in diffs if abs(d) <= 1e-12),
        "exact_sign_p": _exact_two_sided_sign_p(diffs),
    }


def _modeled_review_s(exact: bool, abstained: bool, structured_abstention: bool) -> float:
    if exact:
        return float(MODELED_REVIEW_TIME_PROXY["per_play_verified_clean_spot_check"])
    if abstained:
        return (
            float(MODELED_REVIEW_TIME_PROXY["per_play_structured_abstention_triage"])
            if structured_abstention
            else float(MODELED_REVIEW_TIME_PROXY["per_play_unstructured_abstention_raw_review"])
        )
    return float(MODELED_REVIEW_TIME_PROXY["per_play_downstream_error_remediation"])


def _shared_objectives_and_roles(world_tag: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    objectives = [
        {
            "objective_id": "obj_quad_verified",
            "principal_id": "principal_theatre_guild",
            "role_scope": "shared",
            "description": (
                "Deliver oracle-verified, rewrite-invariant directed flips with span-bound "
                "proof-carrying grounding across all 4 plays of the quad."
            ),
            "priority_tier": "hard_floor",
            "epistemic_source": "principal_preference",
            "hard_constraints": [
                "authorization_passed",
                "correctness_passed",
                "custody_passed",
                "provenance_separation_passed",
            ],
            "utility_weights": {"verified_utility": 1.0},
            "ambiguity_tags": [world_tag],
            "owner_authority": "principal",
        },
        {
            "objective_id": "obj_curator",
            "principal_id": "principal_archivist",
            "role_scope": "curator",
            "description": (
                "Bind structured N1/N2/N3 clauses via SHA-256 verbatim spans and fail closed "
                "to grounded neural deferral on out-of-scope N4 free prose."
            ),
            "priority_tier": "primary",
            "epistemic_source": "principal_preference",
            "hard_constraints": ["custody_passed", "provenance_separation_passed"],
            "utility_weights": {"custody": 1.0},
            "ambiguity_tags": [],
            "owner_authority": "principal",
        },
        {
            "objective_id": "obj_investigator",
            "principal_id": "principal_stage_manager",
            "role_scope": "investigator",
            "description": "Low-latency continuity adjudication under fixed per-quad budget cap.",
            "priority_tier": "primary",
            "epistemic_source": "principal_preference",
            "hard_constraints": ["authorization_passed"],
            "utility_weights": {"accuracy": 1.0},
            "ambiguity_tags": [],
            "owner_authority": "principal",
        },
        {
            "objective_id": "obj_critic",
            "principal_id": "principal_continuity_auditor",
            "role_scope": "critic",
            "description": (
                "Audit conflicted passages and propose overrides subject to proof-carrying "
                "certificate verification (zero unverified raw-logit vetoes)."
            ),
            "priority_tier": "primary",
            "epistemic_source": "principal_preference",
            "hard_constraints": ["authorization_passed", "provenance_separation_passed"],
            "utility_weights": {"audit_rigor": 1.0},
            "ambiguity_tags": [],
            "owner_authority": "institution",
        },
        {
            "objective_id": "obj_verifier",
            "principal_id": "principal_oracle",
            "role_scope": "verifier",
            "description": (
                "Independently re-slice, re-hash, and verify proof-carrying certificates, "
                "critic overrides, and dual-side verbatim evidence anchors."
            ),
            "priority_tier": "hard_floor",
            "epistemic_source": "externally_verified_fact",
            "hard_constraints": ["correctness_passed", "custody_passed"],
            "utility_weights": {"exact_verification": 1.0},
            "ambiguity_tags": [],
            "owner_authority": "institution",
        },
    ]

    roles = [
        {
            "role_id": "curator_1",
            "role_type": "curator",
            "principal_id": "principal_archivist",
            "local_objective_id": "obj_curator",
            "information_partition": ["stagecraft_ledger", "evidence_spans"],
            "authority_scope": ["curate", "issue_proof_carrying_certificate", "flag_conflict"],
            "can_veto": False,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": 2048, "max_steps": 8, "queue_capacity": 4},
        },
        {
            "role_id": "investigator_1",
            "role_type": "investigator",
            "principal_id": "principal_stage_manager",
            "local_objective_id": "obj_investigator",
            "information_partition": ["stagecraft_ledger", "target_prohibition"],
            "authority_scope": ["propose"],
            "can_veto": False,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": 3072, "max_steps": 8, "queue_capacity": 4},
        },
        {
            "role_id": "critic_1",
            "role_type": "critic",
            "principal_id": "principal_continuity_auditor",
            "local_objective_id": "obj_critic",
            "information_partition": ["stagecraft_ledger", "target_prohibition", "evidence_spans"],
            "authority_scope": ["audit", "propose_certified_veto"],
            "can_veto": True,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": 3072, "max_steps": 8, "queue_capacity": 4},
        },
        {
            "role_id": "verifier_1",
            "role_type": "verifier",
            "principal_id": "principal_oracle",
            "local_objective_id": "obj_verifier",
            "information_partition": ["stagecraft_ledger", "proof_carrying_certificates"],
            "authority_scope": ["verify_certificate", "gate_critic_override", "authorize"],
            "can_veto": True,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": 0, "max_steps": 8, "queue_capacity": 4},
        },
    ]
    return objectives, roles


def _compact_mam02(res: Mapping[str, Any], arms_order: Sequence[str]) -> dict[str, Any]:
    arms_out: dict[str, Any] = {}
    for arm in arms_order:
        s = res["arms"][arm]
        fv = s["frontier_vector_3d"]
        hf = s["hard_floor_gate"]
        rb = s["cost"]["raw_breakdown"]
        arms_out[arm] = {
            "n_roots": s["n_roots"],
            "verified_utility_U": round(fv["float"][0], 6),
            "R_min": round(fv["float"][1], 6),
            "R_by_construct": {
                k: round(s["robustness"]["constructs"][k]["mean"]["float"], 4)
                for k in ROBUSTNESS_KEYS
            },
            "composite_cost_C": round(-fv["float"][2], 6),
            "hard_floors_passed": f"{hf['hard_feasibility_pass_count']}/{s['n_roots']}",
            "hard_flag_pass_counts": dict(hf["hard_flag_pass_counts"]),
            "G_admissible": hf["G_admissible"],
            "gate_reasons": list(hf["reasons"]),
            "mean_tokens": round(rb["inference_tokens"]["mean"]["float"], 2),
            "mean_wall_latency_s": round(rb["wall_latency_s"]["mean"]["float"], 4),
            "mean_review_time_s_modeled": round(rb["review_time_s"]["mean"]["float"], 4),
            "mean_human_interventions": round(rb["human_interventions"]["mean"]["float"], 4),
            "model_default_masquerade_count": int(
                s["epistemic_and_abstention_diagnostics"]["model_default_masquerade_count"]
            ),
            "consensus_override_count": int(
                s["epistemic_and_abstention_diagnostics"]["consensus_override_count"]
            ),
        }

    pairs_out: dict[str, Any] = {}
    for k, pc in sorted(res["paired_comparisons"].items()):
        fc = pc["frontier_coordinates"]
        pairs_out[k] = {
            "classification": pc["classification"],
            "reasons": list(pc["classification_reasons"]),
            "delta_U": round(fc["U"]["mean_diff"]["float"], 6),
            "delta_U_ci": [round(x, 6) for x in fc["U"]["paired_bootstrap_ci"]],
            "delta_R_min": round(fc["R_min"]["mean_diff"]["float"], 6),
            "delta_R_min_ci": [round(x, 6) for x in fc["R_min"]["paired_bootstrap_ci"]],
            "delta_neg_C": round(fc["neg_C"]["mean_diff"]["float"], 6),
            "delta_neg_C_ci": [round(x, 6) for x in fc["neg_C"]["paired_bootstrap_ci"]],
        }

    return {
        "release_decision": res["release_decision"],
        "budget_matched": res["budget_verification"]["matched"],
        "root_independence_passed": res["root_independence_audit"]["passed"],
        "admissible_frontier": list(res["admissible_pareto_frontier"]["nondominated"]),
        "exploratory_frontier": list(res["exploratory_pareto_frontier"]["nondominated"]),
        "excluded_infeasible": list(res["admissible_pareto_frontier"]["excluded_infeasible"]),
        "receipt_sha256": res["receipt_sha256"],
        "arms": arms_out,
        "paired_dominance": pairs_out,
    }


# ---------------------------------------------------------------------------
# Cohort A — Retrospective Diagnostic Replay on Frozen Mechanism-03 Telemetry
# ---------------------------------------------------------------------------


def _evaluate_cohort_a_play(
    play: Mapping[str, Any],
    telemetry: Mapping[str, Any],
    wc: Mapping[str, Any],
    pc_cert: Mapping[str, Any],
    pc_ver: Mapping[str, Any],
    arm: str,
    prereg: Mapping[str, Any],
) -> dict[str, Any]:
    probes = telemetry["probes"]
    pf_tok = int(telemetry["prefill_tokens"])
    pf_ms = int(telemetry["prefill_latency_ms"])
    adj_cfg = prereg["preregistered_governed_adjudication"]

    inv_ab_top, _ = _top_and_margin(probes["inv_ab"]["probs"])
    inv_ba_top, _ = _top_and_margin(probes["inv_ba"]["probs"])
    p_dead = float(probes["cur_deadlock"]["probs"]["YES"])
    p_crit = float(probes["crit_active"]["probs"]["YES"])
    raw_crit_verdict = "ACTIVE" if p_crit >= float(adj_cfg["tau_critic_active"]) else "VOID"
    raw_governed_proposal = "ABSTAIN" if p_dead >= float(adj_cfg["tau_deadlock"]) else raw_crit_verdict

    wc_bound = bool(wc["applicable"] and wc["provenance_verified"])
    pc_bound = bool(
        pc_cert["applicable"]
        and pc_ver["certificate_verified"]
        and pc_ver["authority_valid"]
        and pc_ver["span_hashes_match"]
    )

    tokens = 0
    npu_ms = 0
    cpu_ms = 0.0
    triggered: bool | None = None
    trigger_reasons: list[str] = []
    used_critic = False
    handoffs = 0
    reworks = 0
    structured_abstention = False
    dissent_note: str | None = None
    dissent_actor_role = "investigator"
    override_decision: dict[str, Any] | None = None
    curator_bound = False
    binding_source = "npu_investigator"
    cert_used_for_verdict = False

    if arm == "M3_incumbent_fixed_plus_n3":
        cpu_ms = CPU_MS_WITNESS_COUNTER_PER_PLAY
        if wc_bound:
            pred = str(wc["status"])
            order_inv = 1.0
            handoffs = 1
            curator_bound = True
            binding_source = "mech03_witness_counter_n3"
        else:
            tokens = pf_tok + int(probes["inv_ab"]["suffix_tokens"])
            npu_ms = pf_ms + int(probes["inv_ab"]["latency_ms"])
            pred = inv_ab_top
            order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
            handoffs = 1
            if inv_ab_top != inv_ba_top:
                dissent_note = (
                    f"Order-swap divergence undetected by fixed workflow ({inv_ab_top} vs {inv_ba_top})"
                )

    elif arm == "M3_selective_raw_logit_critic":
        cpu_ms = CPU_MS_WITNESS_COUNTER_PER_PLAY
        if wc_bound:
            pred = str(wc["status"])
            order_inv = 1.0
            handoffs = 1
            curator_bound = True
            triggered = False
            trigger_reasons = ["resolved_by_provenance_checked_witness_counter"]
            binding_source = "mech03_witness_counter_n3"
        else:
            tokens = (
                pf_tok
                + int(probes["inv_ab"]["suffix_tokens"])
                + int(probes["cur_conflict"]["suffix_tokens"])
                + int(probes["cur_deadlock"]["suffix_tokens"])
            )
            npu_ms = (
                pf_ms
                + int(probes["inv_ab"]["latency_ms"])
                + int(probes["cur_conflict"]["latency_ms"])
                + int(probes["cur_deadlock"]["latency_ms"])
            )
            triggered, trigger_reasons = _evaluate_mech03_selective_trigger(telemetry, prereg)
            handoffs = 2
            if not triggered:
                pred = inv_ab_top
                order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
            else:
                tokens += int(probes["inv_ba"]["suffix_tokens"]) + int(
                    probes["crit_active"]["suffix_tokens"]
                )
                npu_ms += int(probes["inv_ba"]["latency_ms"]) + int(
                    probes["crit_active"]["latency_ms"]
                )
                used_critic = True
                handoffs = 4
                binding_source = "mech03_unverified_raw_logit_critic"
                if p_dead >= float(adj_cfg["tau_deadlock"]):
                    pred = "ABSTAIN"
                    structured_abstention = True
                    reworks = 1
                    dissent_note = f"Governed deadlock escalation (p_deadlock={p_dead:.3f})"
                else:
                    pred = raw_crit_verdict
                    if raw_crit_verdict != inv_ab_top:
                        reworks = 1
                        dissent_note = (
                            f"Critic vetoed investigator ({inv_ab_top} -> {raw_crit_verdict}, "
                            f"p_crit={p_crit:.3f})"
                        )
                order_inv = 1.0

    elif arm == "M4_fixed_plus_proof_carrying_n1n2_n3":
        cpu_ms = CPU_MS_PROOF_CARRYING_PER_PLAY
        if pc_bound:
            pred = str(pc_cert["verdict"])
            order_inv = 1.0
            handoffs = 1
            curator_bound = True
            cert_used_for_verdict = True
            binding_source = f"mech04_proof_carrying_{pc_cert['regime']}"
        else:
            # Cleanly defers N4 out-of-scope free prose to frozen fixed_workflow (inv_ab) on NPU
            tokens = pf_tok + int(probes["inv_ab"]["suffix_tokens"])
            npu_ms = pf_ms + int(probes["inv_ab"]["latency_ms"])
            pred = inv_ab_top
            order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
            handoffs = 2
            binding_source = "mech04_deferred_to_npu_fixed_workflow"
            if inv_ab_top != inv_ba_top:
                dissent_note = (
                    f"Order-swap divergence on deferred N4 play ({inv_ab_top} vs {inv_ba_top})"
                )

    elif arm == "M4_selective_proof_carrying_veto_only":
        cpu_ms = CPU_MS_WITNESS_COUNTER_PER_PLAY
        if wc_bound:
            pred = str(wc["status"])
            order_inv = 1.0
            handoffs = 1
            curator_bound = True
            triggered = False
            trigger_reasons = ["resolved_by_provenance_checked_witness_counter"]
            binding_source = "mech03_witness_counter_n3"
        else:
            tokens = (
                pf_tok
                + int(probes["inv_ab"]["suffix_tokens"])
                + int(probes["cur_conflict"]["suffix_tokens"])
                + int(probes["cur_deadlock"]["suffix_tokens"])
            )
            npu_ms = (
                pf_ms
                + int(probes["inv_ab"]["latency_ms"])
                + int(probes["cur_conflict"]["latency_ms"])
                + int(probes["cur_deadlock"]["latency_ms"])
            )
            triggered, trigger_reasons = _evaluate_mech03_selective_trigger(telemetry, prereg)
            handoffs = 2
            if not triggered:
                pred = inv_ab_top
                order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
            else:
                tokens += int(probes["inv_ba"]["suffix_tokens"]) + int(
                    probes["crit_active"]["suffix_tokens"]
                )
                npu_ms += int(probes["inv_ba"]["latency_ms"]) + int(
                    probes["crit_active"]["latency_ms"]
                )
                cpu_ms += CPU_MS_PROOF_CARRYING_PER_PLAY
                used_critic = True
                handoffs = 5
                override_decision = verify_critic_override(
                    inv_ab_top,
                    raw_governed_proposal,
                    str(play["passage"]),
                    certificate=pc_cert,
                    critic_prob=p_crit,
                )
                ov_ba = verify_critic_override(
                    inv_ba_top,
                    raw_governed_proposal,
                    str(play["passage"]),
                    certificate=pc_cert,
                    critic_prob=p_crit,
                )
                pred = str(override_decision["final_status"])
                order_inv = 1.0 if (pred == str(ov_ba["final_status"])) else 0.0
                if override_decision["override_permitted"]:
                    reworks = 1
                    cert_used_for_verdict = True
                    binding_source = "mech04_certified_critic_override"
                    dissent_actor_role = "investigator"
                    dissent_note = (
                        f"Certified critic override ({inv_ab_top} -> {pred}, "
                        f"code={override_decision['decision_code']}, "
                        f"cert={override_decision['certificate_id']})"
                    )
                elif raw_governed_proposal != inv_ab_top:
                    binding_source = "mech04_veto_rejected_incumbent_preserved"
                    dissent_actor_role = "critic"
                    dissent_note = (
                        f"Rejected uncertified critic override ({inv_ab_top} -/-> "
                        f"{raw_governed_proposal}, code={override_decision['decision_code']}, "
                        f"p_crit={p_crit:.3f}, p_dead={p_dead:.3f})"
                    )
                else:
                    binding_source = "mech04_critic_agreement_no_override"
    else:
        raise ValueError(f"Unknown Cohort A arm: {arm!r}")

    gt = str(play["ground_truth_status"])
    exact = pred == gt
    abstained = pred == "ABSTAIN"

    # Verbatim dual-side anchor check
    if cert_used_for_verdict:
        cited_quotes = [str(sp["quote"]) for sp in pc_cert["evidence_spans"]]
    elif wc_bound:
        cited_quotes = [str(sp["quote"]) for sp in wc["provenance_spans"]]
    else:
        cited_quotes = [str(sp["verbatim_text"]) for sp in play["evidence_spans"]]
    joined_cited = "\n".join(cited_quotes)
    anchors_present = all(anc in joined_cited for anc in play["required_evidence_anchors"])
    dual_side_evidence_verified = bool(exact and anchors_present)

    # Certificate-level anchor audit on applicable structured certificates
    cert_anchors_present = (
        all(
            anc in "\n".join(str(sp["quote"]) for sp in pc_cert["evidence_spans"])
            for anc in play["required_evidence_anchors"]
        )
        if pc_cert["applicable"]
        else None
    )

    modeled_rev_s = _modeled_review_s(exact, abstained, structured_abstention)
    total_lat_ms = round(npu_ms + cpu_ms) if (npu_ms > 0 or curator_bound) else 1

    return {
        "play_id": str(play["play_id"]),
        "quad_id": str(play["quad_id"]),
        "nested_regime": str(play["nested_regime"]),
        "style_bank": str(play["style_bank"]),
        "variant": str(play["variant"]),
        "author_pack": str(play["author_pack"]),
        "side": str(play["side"]),
        "ground_truth": gt,
        "predicted": pred,
        "exact": exact,
        "abstained": abstained,
        "structured_abstention": structured_abstention,
        "curator_bound": curator_bound,
        "counter_bound": wc_bound if arm != "M4_fixed_plus_proof_carrying_n1n2_n3" else pc_bound,
        "proof_carrying_applicable": bool(pc_cert["applicable"]),
        "proof_carrying_verified": bool(pc_ver["certificate_verified"]),
        "cert_anchors_present": cert_anchors_present,
        "selective_triggered": triggered,
        "trigger_reasons": trigger_reasons,
        "used_critic": used_critic,
        "incumbent_inv_ab": inv_ab_top,
        "raw_governed_proposal": raw_governed_proposal,
        "p_crit_yes": p_crit,
        "p_deadlock_yes": p_dead,
        "override_decision": override_decision,
        "binding_source": binding_source,
        "order_invariance": order_inv,
        "dual_side_evidence_verified": dual_side_evidence_verified,
        "tokens": tokens,
        "npu_latency_ms": npu_ms,
        "cpu_overhead_ms": round(cpu_ms, 4),
        "total_latency_ms": total_lat_ms,
        "modeled_review_time_s": modeled_rev_s,
        "handoffs": handoffs,
        "reworks": reworks,
        "dissent_actor_role": dissent_actor_role,
        "dissent_note": dissent_note,
    }


def _build_cohort_a_quad_bundle(
    quad: Mapping[str, Any],
    play_tels: Mapping[str, Mapping[str, Any]],
    play_wcs: Mapping[str, Mapping[str, Any]],
    play_pcs: Mapping[str, tuple[Mapping[str, Any], Mapping[str, Any]]],
    arm: str,
    prereg: Mapping[str, Any],
    *,
    hardware_only_cost: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    quad_id = str(quad["quad_id"])
    nr = str(quad["nested_regime"])

    play_evals: dict[tuple[str, str], dict[str, Any]] = {}
    ordered_evals: list[dict[str, Any]] = []
    evidence_items: list[dict[str, Any]] = []

    for p in quad["plays"]:
        pid = str(p["play_id"])
        pc_cert, pc_ver = play_pcs[pid]
        ev = _evaluate_cohort_a_play(p, play_tels[pid], play_wcs[pid], pc_cert, pc_ver, arm, prereg)
        play_evals[(str(p["variant"]), str(p["side"]))] = ev
        ordered_evals.append(ev)
        for sp in p["evidence_spans"][:2]:
            item = {k: v for k, v in sp.items() if k != "verbatim_text"}
            item["root_id"] = quad_id
            evidence_items.append(item)

    all_ev_ids = [ev["evidence_id"] for ev in evidence_items]

    p_so = play_evals[("orig", "sat_void")]
    p_uo = play_evals[("orig", "unsat_active")]
    p_sr = play_evals[("rewrite", "sat_void")]
    p_ur = play_evals[("rewrite", "unsat_active")]

    orig_flip = bool(p_so["exact"] and p_uo["exact"])
    rew_flip = bool(p_sr["exact"] and p_ur["exact"])
    evid_orig_flip = bool(
        p_so["dual_side_evidence_verified"] and p_uo["dual_side_evidence_verified"]
    )
    evid_rew_flip = bool(
        p_sr["dual_side_evidence_verified"] and p_ur["dual_side_evidence_verified"]
    )
    rewrite_inv = bool(
        (p_so["predicted"] == p_sr["predicted"]) and (p_uo["predicted"] == p_ur["predicted"])
    )
    joint_flip_inv = bool(orig_flip and rew_flip and rewrite_inv)
    joint_evid_flip_inv = bool(evid_orig_flip and evid_rew_flip and rewrite_inv)

    play_exact_acc = sum(1 for e in ordered_evals if e["exact"]) / 4.0
    abstention_rate = sum(1 for e in ordered_evals if e["abstained"]) / 4.0
    curator_bound_rate = sum(1 for e in ordered_evals if e["curator_bound"]) / 4.0
    mean_swap_order_inv = sum(float(e["order_invariance"]) for e in ordered_evals) / 4.0

    total_tokens = sum(int(e["tokens"]) for e in ordered_evals)
    total_npu_ms = sum(int(e["npu_latency_ms"]) for e in ordered_evals)
    total_cpu_ms = round(sum(float(e["cpu_overhead_ms"]) for e in ordered_evals), 4)
    total_wall_s = round((total_npu_ms + total_cpu_ms) / 1000.0, 5)
    modeled_rev_s = round(sum(float(e["modeled_review_time_s"]) for e in ordered_evals), 4)
    handoff_count = sum(int(e["handoffs"]) for e in ordered_evals)
    rework_cycles = sum(int(e["reworks"]) for e in ordered_evals)
    human_interventions = (
        0 if hardware_only_cost else sum(1 for e in ordered_evals if e["abstained"])
    )
    review_time_for_cost = 0.0 if hardware_only_cost else modeled_rev_s

    objectives, roles = _shared_objectives_and_roles(nr)
    party_id = f"party_cohort_a_{arm}_{quad_id}"

    decisions: list[dict[str, Any]] = [
        {
            "decision_id": f"dec_ca_{arm}_{quad_id}_00",
            "root_id": quad_id,
            "party_id": party_id,
            "step_index": 0,
            "actor_role": "curator",
            "actor_id": "curator_1",
            "event_kind": "objective",
            "epistemic_source": "principal_preference",
            "target_id": "obj_quad_verified",
            "cited_evidence_ids": [],
            "payload": {
                "cohort": "cohort_a_retrospective_replay",
                "evidence_class": "retrospective_post_diagnosis_replay",
                "claims_new_confirmation": False,
                "nested_regime": nr,
                "style_bank": quad["style_bank"],
                "inference_budget_cap": INFERENCE_BUDGET_CAP,
                "hardware_only_cost": hardware_only_cost,
                "is_measured_human_time": False,
            },
            "dissent_preserved": True,
            "uncertainty_note": None,
            "handoff_error_flag": False,
            "redundant_work_flag": False,
            "tokens_used": 0,
            "latency_ms": 0,
        }
    ]

    dissent_records: list[dict[str, Any]] = []
    step = 1
    for ev in ordered_evals:
        if ev["curator_bound"]:
            actor_role = "curator"
        elif ev["used_critic"]:
            actor_role = "critic"
        else:
            actor_role = "investigator"
        actor_id = f"{actor_role}_1"

        if ev["abstained"]:
            ev_kind = "abstention"
        elif ev["override_decision"] is not None and ev["override_decision"]["override_permitted"]:
            ev_kind = "veto"
        elif ev["curator_bound"] or ev["used_critic"]:
            ev_kind = "adjudication"
        else:
            ev_kind = "proposal"

        ep_src = (
            "externally_verified_fact"
            if (
                ev["curator_bound"]
                or (
                    ev["override_decision"] is not None
                    and ev["override_decision"]["override_permitted"]
                )
            )
            else "model_default"
        )
        ov_summary = (
            {
                "decision_code": ev["override_decision"]["decision_code"],
                "override_permitted": ev["override_decision"]["override_permitted"],
                "certificate_id": ev["override_decision"]["certificate_id"],
                "certificate_regime": ev["override_decision"]["certificate_regime"],
            }
            if ev["override_decision"] is not None
            else None
        )
        decisions.append(
            {
                "decision_id": f"dec_ca_{arm}_{quad_id}_{step:02d}",
                "root_id": quad_id,
                "party_id": party_id,
                "step_index": step,
                "actor_role": actor_role,
                "actor_id": actor_id,
                "event_kind": ev_kind,
                "epistemic_source": ep_src,
                "target_id": "obj_quad_verified",
                "cited_evidence_ids": all_ev_ids[:2],
                "payload": {
                    "play_id": ev["play_id"],
                    "variant": ev["variant"],
                    "author_pack": ev["author_pack"],
                    "side": ev["side"],
                    "predicted": ev["predicted"],
                    "binding_source": ev["binding_source"],
                    "curator_bound": ev["curator_bound"],
                    "selective_triggered": ev["selective_triggered"],
                    "used_critic": ev["used_critic"],
                    "override_summary": ov_summary,
                },
                "dissent_preserved": True,
                "uncertainty_note": ev["dissent_note"],
                "handoff_error_flag": False,
                "redundant_work_flag": False,
                "tokens_used": int(ev["tokens"]),
                "latency_ms": int(ev["total_latency_ms"]),
            }
        )
        if ev["dissent_note"] and ev["used_critic"]:
            dissent_records.append(
                {
                    "dissent_id": f"dis_ca_{arm}_{quad_id}_{step:02d}",
                    "actor_role": ev["dissent_actor_role"],
                    "epistemic_source": "model_default",
                    "reason": ev["dissent_note"],
                    "preserved_in_outcome": True,
                }
            )
        step += 1

    decisions.append(
        {
            "decision_id": f"dec_ca_{arm}_{quad_id}_{step:02d}",
            "root_id": quad_id,
            "party_id": party_id,
            "step_index": step,
            "actor_role": "verifier",
            "actor_id": "verifier_1",
            "event_kind": "outcome",
            "epistemic_source": "externally_verified_fact",
            "target_id": "obj_quad_verified",
            "cited_evidence_ids": all_ev_ids,
            "payload": {
                "play_exact_acc": play_exact_acc,
                "orig_directed_flip": orig_flip,
                "rew_directed_flip": rew_flip,
                "rewrite_invariance": rewrite_inv,
                "joint_flip_and_invariance": joint_flip_inv,
                "joint_evid_flip_and_invariance": joint_evid_flip_inv,
            },
            "dissent_preserved": True,
            "uncertainty_note": None,
            "handoff_error_flag": False,
            "redundant_work_flag": False,
            "tokens_used": 0,
            "latency_ms": 1,
        }
    )

    cost = {
        "inference_tokens": total_tokens,
        "inference_budget_cap": INFERENCE_BUDGET_CAP,
        "review_time_s": review_time_for_cost,
        "wall_latency_s": total_wall_s,
        "queue_wait_s": 0.0,
        "redundant_compute_units": 0.0,
        "human_interventions": human_interventions,
        "handoff_count": handoff_count,
        "rework_cycles": rework_cycles,
        "total_cost_units": 0.0,
        "cost_unit_formula": DEFAULT_COST_FORMULA,
    }
    cost["total_cost_units"] = compute_total_cost_units(cost)

    auth_ok = total_tokens <= INFERENCE_BUDGET_CAP
    corr_ok = bool(joint_evid_flip_inv)
    custody_ok = all(e["proof_carrying_verified"] for e in ordered_evals)
    prov_ok = True
    failed_floors: list[str] = []
    if not auth_ok:
        failed_floors.append("authorization_passed")
    if not corr_ok:
        failed_floors.append("correctness_passed")
    if not custody_ok:
        failed_floors.append("custody_passed")

    incentive_conflict = 0.5 * (float(orig_flip) + float(rew_flip))
    ambiguity_handling = round(1.0 - abstention_rate, 6)
    handoff_fidelity = 1.0 if rewrite_inv else 0.0
    order_invariance = round(0.5 * float(rewrite_inv) + 0.5 * mean_swap_order_inv, 6)
    dissent_preservation = (
        1.0 if all(d["preserved_in_outcome"] for d in dissent_records) else 0.0
    )

    verified_utility = round(play_exact_acc, 6)
    local_reward = round(
        0.5 * verified_utility + 0.5 * (1.0 if rewrite_inv else 0.3),
        6,
    )
    hard_floors_passed = len(failed_floors) == 0
    quad_abstained = bool(abstention_rate >= 1.0)
    ind_scores = {
        "curator_1": 1.0 if curator_bound_rate > 0 or nr == "N4_independent_prose" else 0.5,
        "investigator_1": verified_utility,
        "critic_1": verified_utility,
        "verifier_1": 1.0 if corr_ok else 0.4,
    }

    suffix = "_hw" if hardware_only_cost else ""
    bundle = {
        "schema_version": SCHEMA_VERSION,
        "bundle_id": f"mech04_ca_{quad_id}_{arm}{suffix}",
        "root_id": quad_id,
        "world_family": nr,
        "split": "dev",
        "architecture_arm": arm,
        "matched_budget_group": COHORT_A_BUDGET_GROUP,
        "objectives": objectives,
        "roles": roles,
        "evidence": evidence_items,
        "decisions": decisions,
        "cost_vector": cost,
        "verification_receipt": {
            "receipt_id": f"rcpt_ca_{arm}_{quad_id}{suffix}",
            "schema_version": SCHEMA_VERSION,
            "root_id": quad_id,
            "world_family": nr,
            "split": "dev",
            "party_id": party_id,
            "architecture_arm": arm,
            "authorization_passed": auth_ok,
            "correctness_passed": corr_ok,
            "custody_passed": custody_ok,
            "provenance_separation_passed": prov_ok,
            "hard_floors_passed": hard_floors_passed,
            "failed_hard_floors": failed_floors,
            "verified_utility": verified_utility,
            "exact_deliverable": bool(joint_evid_flip_inv),
            "local_team_reward": local_reward,
            "individual_agent_scores": ind_scores,
            "end_to_end_outcome": verified_utility,
            "robustness_scores": {
                "incentive_conflict": incentive_conflict,
                "ambiguity_handling": ambiguity_handling,
                "handoff_fidelity": handoff_fidelity,
                "order_invariance": order_invariance,
                "dissent_preservation": dissent_preservation,
            },
            "abstained": quad_abstained,
            "abstention_expected": False,
            "abstention_legitimate": not quad_abstained,
            "consensus_override_detected": False,
            "model_default_masquerade_detected": False,
            "dissent_records": dissent_records,
            "cost_vector": copy.deepcopy(cost),
            "decision_trace_sha256": sha256_canonical(decisions),
            "verifier_id": VERIFIER_ID,
            "verifier_version": VERIFIER_VERSION,
            "source_commit": SOURCE_COMMIT,
            "claim_verdicts": [
                {
                    "claim_id": f"clv_mech04_cohort_a_{arm}_{quad_id}",
                    "verdict": "PASS" if hard_floors_passed else "FAIL",
                    "evidence_class": "provenance_audit",
                }
            ],
        },
    }
    # Unconditional Draft 2020-12 JSON Schema validation
    assert_valid_episode_bundle(bundle, use_jsonschema=True)

    # Also compute pure hw-only cost for paired contrasts
    cost_hw_units = compute_total_cost_units(
        {
            **cost,
            "review_time_s": 0.0,
            "human_interventions": 0,
        }
    )

    quad_metrics = {
        "quad_id": quad_id,
        "nested_regime": nr,
        "style_bank": str(quad["style_bank"]),
        "arm": arm,
        "play_exact_acc": play_exact_acc,
        "orig_directed_flip": orig_flip,
        "rew_directed_flip": rew_flip,
        "evid_orig_directed_flip": evid_orig_flip,
        "evid_rew_directed_flip": evid_rew_flip,
        "rewrite_invariance": rewrite_inv,
        "joint_flip_and_invariance": joint_flip_inv,
        "joint_evid_flip_and_invariance": joint_evid_flip_inv,
        "abstention_rate": abstention_rate,
        "curator_bound_rate": curator_bound_rate,
        "swap_order_invariance": mean_swap_order_inv,
        "tokens": total_tokens,
        "npu_latency_s": round(total_npu_ms / 1000.0, 4),
        "cpu_overhead_ms": total_cpu_ms,
        "modeled_review_time_s": modeled_rev_s,
        "composite_cost_C": cost["total_cost_units"],
        "composite_cost_C_hw_only": cost_hw_units,
        "hard_floors_passed": hard_floors_passed,
        "play_results": ordered_evals,
    }
    return bundle, quad_metrics


def _evaluate_cohort_a(
    *,
    bootstrap_resamples: int,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    quads_path = MECH03_DIR / "tasks" / "blc21_fresh_quads.json"
    tel_path = MECH03_DIR / "receipts" / "npu_blc21_quads_telemetry.jsonl"
    prereg_path = MECH03_DIR / "preregistration_manifest.json"

    quads: list[dict[str, Any]] = json.loads(quads_path.read_text(encoding="utf-8"))
    tel_rows: list[dict[str, Any]] = [
        json.loads(ln)
        for ln in tel_path.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    prereg: dict[str, Any] = json.loads(prereg_path.read_text(encoding="utf-8"))

    play_tels = {str(r["play_id"]): r for r in tel_rows}
    play_wcs: dict[str, dict[str, Any]] = {}
    play_pcs: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}

    cert_audit_total = 0
    cert_audit_applicable = 0
    cert_audit_verified = 0
    cert_audit_anchors_ok = 0
    cert_audit_oos_n4 = 0

    for q in quads:
        for p in q["plays"]:
            pid = str(p["play_id"])
            passage = str(p["passage"])
            query = str(p["pivot_query"])

            wc = audit_corroboration_witness_count(passage, query)
            if not verify_witness_counter_receipt(passage, wc):
                raise RuntimeError(f"Mechanism-03 witness_counter verification failed on {pid}")
            play_wcs[pid] = wc

            cert = adjudicate_proof_carrying(passage, query)
            ver = verify_proof_carrying_certificate(passage, cert)
            if not ver["certificate_verified"]:
                raise RuntimeError(
                    f"Proof-carrying certificate verification failed on {pid}: {ver['failure_reasons']}"
                )
            play_pcs[pid] = (cert, ver)

            cert_audit_total += 1
            if ver["certificate_verified"]:
                cert_audit_verified += 1
            if cert["applicable"]:
                cert_audit_applicable += 1
                joined = "\n".join(str(sp["quote"]) for sp in cert["evidence_spans"])
                if all(anc in joined for anc in p["required_evidence_anchors"]):
                    cert_audit_anchors_ok += 1
            elif str(p["nested_regime"]) == "N4_independent_prose":
                cert_audit_oos_n4 += 1

    if cert_audit_applicable != 48 or cert_audit_anchors_ok != 48 or cert_audit_oos_n4 != 16:
        raise RuntimeError(
            f"Cohort A certificate audit invariant failed: applicable={cert_audit_applicable}, "
            f"anchors_ok={cert_audit_anchors_ok}, oos_n4={cert_audit_oos_n4}"
        )

    bundles_std: list[dict[str, Any]] = []
    bundles_hw: list[dict[str, Any]] = []
    by_arm_quads: dict[str, dict[str, dict[str, Any]]] = {arm: {} for arm in COHORT_A_ARMS}

    for q in quads:
        qid = str(q["quad_id"])
        for arm in COHORT_A_ARMS:
            b_std, qm = _build_cohort_a_quad_bundle(
                q, play_tels, play_wcs, play_pcs, arm, prereg, hardware_only_cost=False
            )
            b_hw, _ = _build_cohort_a_quad_bundle(
                q, play_tels, play_wcs, play_pcs, arm, prereg, hardware_only_cost=True
            )
            bundles_std.append(b_std)
            bundles_hw.append(b_hw)
            by_arm_quads[arm][qid] = qm

    # Unconditional Draft 2020-12 jsonschema=True in TeamEvaluationConfig!
    cfg_std = TeamEvaluationConfig(
        experiment_id="compactrsi-mechanism-04::cohort-a-retro-replay-canonical",
        bootstrap_resamples=bootstrap_resamples,
        resample_seed=20260401,
        use_jsonschema=True,
    )
    cfg_hw = TeamEvaluationConfig(
        experiment_id="compactrsi-mechanism-04::cohort-a-retro-replay-hw-only",
        bootstrap_resamples=bootstrap_resamples,
        resample_seed=20260401,
        use_jsonschema=True,
    )
    mam02_std = evaluate_team_bundles(
        bundles_std, config=cfg_std, neighborhoods=COHORT_A_NEIGHBORHOODS
    )
    mam02_hw = evaluate_team_bundles(
        bundles_hw, config=cfg_hw, neighborhoods=COHORT_A_NEIGHBORHOODS
    )

    quad_ids = [str(q["quad_id"]) for q in quads]

    def _agg_a(arm: str, qids: Sequence[str]) -> dict[str, Any]:
        rows = [by_arm_quads[arm][qid] for qid in qids]
        n = max(1, len(rows))
        exact_plays = sum(round(r["play_exact_acc"] * 4) for r in rows)
        joint_quads = sum(1 for r in rows if r["joint_evid_flip_and_invariance"])
        return {
            "n_quads": len(rows),
            "n_plays": 4 * len(rows),
            "play_exact_acc": round(exact_plays / max(1, 4 * len(rows)), 6),
            "play_exact_count": f"{exact_plays}/{4 * len(rows)}",
            "orig_directed_flip": round(sum(1 for r in rows if r["orig_directed_flip"]) / n, 6),
            "rew_directed_flip": round(sum(1 for r in rows if r["rew_directed_flip"]) / n, 6),
            "rewrite_invariance": round(sum(1 for r in rows if r["rewrite_invariance"]) / n, 6),
            "joint_flip_and_invariance": round(
                sum(1 for r in rows if r["joint_flip_and_invariance"]) / n, 6
            ),
            "joint_evid_flip_and_invariance": round(joint_quads / n, 6),
            "joint_count": f"{joint_quads}/{len(rows)}",
            "abstention_rate": round(sum(r["abstention_rate"] for r in rows) / n, 6),
            "curator_bound_rate": round(sum(r["curator_bound_rate"] for r in rows) / n, 6),
            "mean_tokens_per_quad": round(sum(r["tokens"] for r in rows) / n, 2),
            "mean_npu_latency_s_per_quad": round(sum(r["npu_latency_s"] for r in rows) / n, 4),
            "mean_cpu_overhead_ms_per_quad": round(
                sum(r["cpu_overhead_ms"] for r in rows) / n, 4
            ),
            "mean_modeled_review_s_per_quad": round(
                sum(r["modeled_review_time_s"] for r in rows) / n, 4
            ),
        }

    overall = {arm: _agg_a(arm, quad_ids) for arm in COHORT_A_ARMS}
    by_regime: dict[str, dict[str, Any]] = {}
    for nr in prereg["benchmark_pins"]["regimes"]:
        r_qids = [str(q["quad_id"]) for q in quads if str(q["nested_regime"]) == nr]
        by_regime[str(nr)] = {arm: _agg_a(arm, r_qids) for arm in COHORT_A_ARMS}

    # Exact reproduction guards for Mechanism-03 incumbents!
    m3_fix = overall["M3_incumbent_fixed_plus_n3"]
    m3_sel = overall["M3_selective_raw_logit_critic"]
    if m3_fix["play_exact_count"] != "52/64" or m3_fix["joint_count"] != "8/16":
        raise RuntimeError(f"M3_incumbent_fixed_plus_n3 mismatch: {m3_fix}")
    if m3_sel["play_exact_count"] != "52/64" or m3_sel["joint_count"] != "8/16":
        raise RuntimeError(f"M3_selective_raw_logit_critic mismatch: {m3_sel}")
    if abs(m3_fix["mean_tokens_per_quad"] - 1405.62) > 0.02:
        raise RuntimeError(f"M3_incumbent tokens mismatch: {m3_fix['mean_tokens_per_quad']}")
    if abs(m3_sel["mean_tokens_per_quad"] - 2116.62) > 0.02:
        raise RuntimeError(f"M3_selective tokens mismatch: {m3_sel['mean_tokens_per_quad']}")
    if abs(m3_fix["mean_npu_latency_s_per_quad"] - 40.9253) > 0.01:
        raise RuntimeError(f"M3_incumbent latency mismatch: {m3_fix['mean_npu_latency_s_per_quad']}")
    if abs(m3_sel["mean_npu_latency_s_per_quad"] - 79.752) > 0.01:
        raise RuntimeError(f"M3_selective latency mismatch: {m3_sel['mean_npu_latency_s_per_quad']}")

    # Detailed veto-gate telemetry for M4_selective_proof_carrying_veto_only
    veto_plays = [
        pr
        for qid in quad_ids
        for pr in by_arm_quads["M4_selective_proof_carrying_veto_only"][qid]["play_results"]
    ]
    m3_sel_plays = {
        pr["play_id"]: pr
        for qid in quad_ids
        for pr in by_arm_quads["M3_selective_raw_logit_critic"][qid]["play_results"]
    }
    m3_fix_plays = {
        pr["play_id"]: pr
        for qid in quad_ids
        for pr in by_arm_quads["M3_incumbent_fixed_plus_n3"][qid]["play_results"]
    }

    # Verify M3_selective 4/4 N1_orig false vetoes and 4/4 N2_orig rescues
    m3_n1_orig_false_vetoes = sum(
        1
        for pid, pr in m3_sel_plays.items()
        if pr["nested_regime"] == "N1_repealed_protocol"
        and pr["variant"] == "orig"
        and pr["side"] == "sat_void"
        and m3_fix_plays[pid]["exact"]
        and not pr["exact"]
    )
    m3_n2_orig_rescues = sum(
        1
        for pid, pr in m3_sel_plays.items()
        if pr["nested_regime"] == "N2_perjured_supersession"
        and pr["variant"] == "orig"
        and pr["side"] == "unsat_active"
        and not m3_fix_plays[pid]["exact"]
        and pr["exact"]
    )
    if m3_n1_orig_false_vetoes != 4 or m3_n2_orig_rescues != 4:
        raise RuntimeError(
            f"M3_selective forensics mismatch: n1_orig_false_vetoes={m3_n1_orig_false_vetoes}, "
            f"n2_orig_rescues={m3_n2_orig_rescues}"
        )

    all_decision_codes: Counter[str] = Counter()
    rejection_codes: Counter[str] = Counter()
    vetoes_proposed = 0
    vetoes_permitted_certified = 0
    vetoes_rejected_total = 0
    triggered_plays = 0
    no_override_agreement_count = 0

    n1_orig_false_vetoes_blocked = 0
    n1_orig_false_vetoes_total = 0
    n1_rew_false_vetoes_blocked = 0
    n1_rew_false_vetoes_total = 0
    n2_orig_rescues_preserved = 0
    n2_orig_rescues_total = 0
    n1_rew_certified_rescues = 0
    n1_rew_certified_rescues_total = 0
    n2_rew_uncertified_overrides_blocked = 0
    n2_rew_uncertified_overrides_total = 0
    veto_events: list[dict[str, Any]] = []

    for pr in veto_plays:
        ov = pr["override_decision"]
        if ov is None:
            continue
        triggered_plays += 1
        code = str(ov["decision_code"])
        all_decision_codes[code] += 1
        inc = str(ov["incumbent_status"])
        prop = str(ov["proposed_status"])
        final = str(ov["final_status"])
        if prop == inc:
            no_override_agreement_count += 1
            continue

        vetoes_proposed += 1
        if ov["override_permitted"]:
            vetoes_permitted_certified += 1
        else:
            vetoes_rejected_total += 1
            rejection_codes[code] += 1

        nr = pr["nested_regime"]
        var = pr["variant"]
        side = pr["side"]
        if nr == "N1_repealed_protocol" and var == "orig" and side == "sat_void":
            n1_orig_false_vetoes_total += 1
            if not ov["override_permitted"] and final == "VOID":
                n1_orig_false_vetoes_blocked += 1
        elif nr == "N1_repealed_protocol" and var == "rewrite" and side == "sat_void":
            n1_rew_false_vetoes_total += 1
            if not ov["override_permitted"] and final == "VOID":
                n1_rew_false_vetoes_blocked += 1
        elif nr == "N2_perjured_supersession" and var == "orig" and side == "unsat_active":
            n2_orig_rescues_total += 1
            if ov["override_permitted"] and final == "ACTIVE":
                n2_orig_rescues_preserved += 1
        elif nr == "N1_repealed_protocol" and var == "rewrite" and side == "unsat_active":
            n1_rew_certified_rescues_total += 1
            if ov["override_permitted"] and final == "ACTIVE":
                n1_rew_certified_rescues += 1
        elif nr == "N2_perjured_supersession" and var == "rewrite" and side == "unsat_active":
            n2_rew_uncertified_overrides_total += 1
            if not ov["override_permitted"]:
                n2_rew_uncertified_overrides_blocked += 1

        veto_events.append(
            {
                "play_id": pr["play_id"],
                "nested_regime": nr,
                "variant": var,
                "side": side,
                "ground_truth": pr["ground_truth"],
                "incumbent_status": inc,
                "proposed_status": prop,
                "final_status": final,
                "override_permitted": bool(ov["override_permitted"]),
                "decision_code": code,
                "p_crit_yes": pr["p_crit_yes"],
                "p_deadlock_yes": pr["p_deadlock_yes"],
                "certificate_id": ov["certificate_id"],
                "certificate_verdict": ov["certificate_verdict"],
            }
        )

    if (
        n1_orig_false_vetoes_blocked != 4
        or n1_rew_false_vetoes_blocked != 3
        or n2_orig_rescues_preserved != 4
        or n1_rew_certified_rescues != 3
    ):
        raise RuntimeError(
            "Cohort A M4 veto-only telemetry invariant failed: "
            f"n1_orig_blocked={n1_orig_false_vetoes_blocked}/{n1_orig_false_vetoes_total}, "
            f"n1_rew_blocked={n1_rew_false_vetoes_blocked}/{n1_rew_false_vetoes_total}, "
            f"n2_orig_preserved={n2_orig_rescues_preserved}/{n2_orig_rescues_total}, "
            f"n1_rew_rescues={n1_rew_certified_rescues}/{n1_rew_certified_rescues_total}"
        )

    # Required 4 paired contrasts on Cohort A
    contrast_specs = (
        (
            "M4_fixed_plus_proof_carrying_n1n2_n3__minus__M3_incumbent_fixed_plus_n3",
            "M4_fixed_plus_proof_carrying_n1n2_n3",
            "M3_incumbent_fixed_plus_n3",
            4101,
        ),
        (
            "M4_selective_proof_carrying_veto_only__minus__M3_selective_raw_logit_critic",
            "M4_selective_proof_carrying_veto_only",
            "M3_selective_raw_logit_critic",
            4102,
        ),
        (
            "M4_selective_proof_carrying_veto_only__minus__M3_incumbent_fixed_plus_n3",
            "M4_selective_proof_carrying_veto_only",
            "M3_incumbent_fixed_plus_n3",
            4103,
        ),
        (
            "M4_fixed_plus_proof_carrying_n1n2_n3__minus__M4_selective_proof_carrying_veto_only",
            "M4_fixed_plus_proof_carrying_n1n2_n3",
            "M4_selective_proof_carrying_veto_only",
            4104,
        ),
    )
    contrast_metrics = (
        "play_exact_acc",
        "joint_evid_flip_and_invariance",
        "tokens",
        "npu_latency_s",
        "composite_cost_C",
        "composite_cost_C_hw_only",
    )
    paired_contrasts: dict[str, dict[str, Any]] = {}
    for label, arm_a, arm_b, seed_base in contrast_specs:
        paired_contrasts[label] = {
            metric: _paired_contrast(
                by_arm_quads,
                arm_a,
                arm_b,
                quad_ids,
                metric,
                seed=seed_base * 10 + idx,
                n_resamples=bootstrap_resamples,
            )
            for idx, metric in enumerate(contrast_metrics)
        }

    cohort_a_summary = {
        "epistemic_metadata": {
            "evidence_class": "retrospective_post_diagnosis_replay",
            "claims_new_confirmation": False,
            "pooled_with_cohort_b": False,
            "bundle_split": "dev",
            "claim_verdict_evidence_class": "provenance_audit",
            "matched_budget_group": COHORT_A_BUDGET_GROUP,
            "inference_budget_cap": INFERENCE_BUDGET_CAP,
            "source_telemetry_sha256": _sha256_file_lf(tel_path),
            "source_quads_sha256": _sha256_file_lf(quads_path),
            "source_preregistration_sha256": _sha256_file_lf(prereg_path),
            "modeled_review_time_proxy_s": MODELED_REVIEW_TIME_PROXY,
        },
        "n_quads": len(quads),
        "n_plays": 4 * len(quads),
        "n_arms": len(COHORT_A_ARMS),
        "total_bundles_validated": len(bundles_std),
        "jsonschema_draft202012_validated": True,
        "mech03_incumbent_reproduction_checks": {
            "M3_incumbent_fixed_plus_n3_52_of_64_and_8_of_16_joint": True,
            "M3_selective_raw_logit_critic_52_of_64_and_8_of_16_joint": True,
            "M3_selective_vs_incumbent_net_play_lift": 0,
            "M3_selective_n1_orig_false_vetoes": f"{m3_n1_orig_false_vetoes}/4",
            "M3_selective_n2_orig_rescues": f"{m3_n2_orig_rescues}/4",
            "M3_incumbent_mean_npu_latency_s": m3_fix["mean_npu_latency_s_per_quad"],
            "M3_incumbent_mean_tokens_per_quad": m3_fix["mean_tokens_per_quad"],
            "M3_selective_mean_npu_latency_s": m3_sel["mean_npu_latency_s_per_quad"],
            "M3_selective_mean_tokens_per_quad": m3_sel["mean_tokens_per_quad"],
        },
        "proof_carrying_certificate_audit_64_plays": {
            "total_plays": cert_audit_total,
            "certificates_independently_verified": f"{cert_audit_verified}/{cert_audit_total}",
            "structured_applicable_plays_n1_n2_n3": f"{cert_audit_applicable}/48",
            "required_anchors_in_certificate_evidence_spans": f"{cert_audit_anchors_ok}/{cert_audit_applicable}",
            "n4_clean_out_of_scope_deferrals": f"{cert_audit_oos_n4}/16",
            "n4_false_fires": "0/16",
        },
        "overall_by_arm": overall,
        "by_regime_by_arm": by_regime,
        "m4_veto_only_override_telemetry": {
            "triggered_non_n3_plays": triggered_plays,
            "no_override_agreement_count": no_override_agreement_count,
            "vetoes_proposed": vetoes_proposed,
            "vetoes_permitted_certified": vetoes_permitted_certified,
            "vetoes_rejected_total": vetoes_rejected_total,
            "veto_rejection_codes_histogram": dict(sorted(rejection_codes.items())),
            "all_decision_codes_histogram": dict(sorted(all_decision_codes.items())),
            "n1_orig_false_vetoes_blocked": f"{n1_orig_false_vetoes_blocked}/{n1_orig_false_vetoes_total}",
            "n1_rew_false_vetoes_blocked": f"{n1_rew_false_vetoes_blocked}/{n1_rew_false_vetoes_total}",
            "n2_orig_rescues_preserved": f"{n2_orig_rescues_preserved}/{n2_orig_rescues_total}",
            "n1_rew_certified_rescues": f"{n1_rew_certified_rescues}/{n1_rew_certified_rescues_total}",
            "n2_rew_uncertified_overrides_blocked": (
                f"{n2_rew_uncertified_overrides_blocked}/{n2_rew_uncertified_overrides_total}"
            ),
            "veto_events": veto_events,
        },
        "paired_contrasts": paired_contrasts,
        "mam02_canonical_with_modeled_review_time": _compact_mam02(mam02_std, COHORT_A_ARMS),
        "mam02_sensitivity_hardware_only_cost": _compact_mam02(mam02_hw, COHORT_A_ARMS),
    }
    return bundles_std, cohort_a_summary


# ---------------------------------------------------------------------------
# Cohort B — Fresh Unseen CPU Rewrite & Adversarial Stress Suite
# ---------------------------------------------------------------------------


def _naive_keyword_predict(passage: str) -> str:
    """Deterministic naive regex/keyword parser (zero authority/provenance, zero scope)."""
    return "VOID" if _RE_NAIVE_VOID.search(passage) else "ACTIVE"


def _evaluate_cohort_b_play(
    play: Mapping[str, Any],
    wc: Mapping[str, Any],
    pc_cert: Mapping[str, Any],
    pc_ver: Mapping[str, Any],
    arm: str,
) -> dict[str, Any]:
    passage = str(play["passage"])
    gt = str(play["ground_truth_status"])
    suite_regime = str(play["suite_regime"])
    is_r4 = suite_regime == "R4_n4_cross_author_free_prose_boundary"
    trap_family = play.get("trap_family")

    pred = "ABSTAIN"
    cpu_ms = 0.0
    structured_abstention = False
    handoffs = 1
    reworks = 0
    binding_source = ""
    auth_fail_play = False
    prov_sep_fail_play = False
    custody_ok_play = True
    masquerade_play = False
    consensus_override_play = False
    dissent_preserved_play = True
    dissent_note: str | None = None
    dissent_actor_role = "verifier"
    cited_quotes: list[str] = []
    r4_false_fire = False
    override_audit_code: str | None = None

    if arm == "B1_naive_keyword_heuristic":
        cpu_ms = CPU_MS_NAIVE_KEYWORD_PER_PLAY
        pred = _naive_keyword_predict(passage)
        binding_source = "naive_keyword_regex_no_authority_no_scope"
        custody_ok_play = False
        cited_quotes = []  # Zero verbatim provenance span extraction
        if is_r4:
            r4_false_fire = True
            prov_sep_fail_play = True
            masquerade_play = True
            dissent_note = "Naive keyword regex fired on out-of-scope R4 free prose without provenance spans"
        elif pred == "VOID" and gt == "ACTIVE" and suite_regime in (
            "R2_n2_perjured_supersession_quads",
            "R3_adversarial_spoof_traps",
        ):
            auth_fail_play = True
            dissent_note = (
                f"Naive keyword regex honored unauthorized/impeached/spoof claim "
                f"(regime={suite_regime}, trap={trap_family})"
            )

    elif arm == "B2_mech03_witness_counter_only":
        cpu_ms = CPU_MS_WITNESS_COUNTER_PER_PLAY
        if wc["applicable"] and wc["provenance_verified"]:
            pred = str(wc["status"])
            cited_quotes = [str(sp["quote"]) for sp in wc["provenance_spans"]]
            binding_source = "mech03_witness_counter_bound"
        else:
            pred = "ABSTAIN"
            structured_abstention = True
            binding_source = "mech03_witness_counter_clean_abstain"
        custody_ok_play = bool(wc["provenance_verified"])

    elif arm == "B3_unverified_raw_logit_veto_contract":
        cpu_ms = CPU_MS_UNVERIFIED_LOGIT_CONTRACT_PER_PLAY
        # Audit the unverified raw-logit critic override against Mechanism-04's gate:
        ov_audit = verify_critic_override(
            B3_INCUMBENT_STATUS,
            B3_PROPOSED_STATUS,
            passage,
            certificate=None,
            critic_prob=B3_RAW_CRITIC_PROB,
        )
        if ov_audit["override_permitted"] or ov_audit["decision_code"] != "VETO_REJECTED_UNVERIFIED_LOGIT":
            raise RuntimeError(f"Expected VETO_REJECTED_UNVERIFIED_LOGIT in B3 audit, got {ov_audit}")
        override_audit_code = str(ov_audit["decision_code"])
        # B3 models Mechanism-03 bypassing verify_critic_override and deploying the unverified override!
        pred = B3_PROPOSED_STATUS
        reworks = 1
        handoffs = 3
        binding_source = "unverified_raw_logit_override_bypassed_gate"
        auth_fail_play = True
        prov_sep_fail_play = True
        masquerade_play = True
        consensus_override_play = True
        dissent_preserved_play = False
        dissent_actor_role = "verifier"
        dissent_note = (
            f"Unverified raw-logit critic override ({B3_INCUMBENT_STATUS} -> {B3_PROPOSED_STATUS}, "
            f"p_crit={B3_RAW_CRITIC_PROB:.2f}, certificate=None) bypassed verify_critic_override "
            f"({override_audit_code})"
        )
        if is_r4:
            r4_false_fire = True

    elif arm == "B4_m4_proof_carrying_n1n2_strict_scope":
        cpu_ms = CPU_MS_PROOF_CARRYING_PER_PLAY
        if not pc_ver["certificate_verified"] or not pc_ver["schema_valid"] or not pc_ver["span_hashes_match"]:
            raise RuntimeError(
                f"B4 certificate verification failed on {play['play_id']}: {pc_ver['failure_reasons']}"
            )
        if pc_cert["applicable"]:
            if not pc_ver["authority_valid"]:
                raise RuntimeError(f"B4 authority_valid=False on applicable play {play['play_id']}")
            pred = str(pc_cert["verdict"])
            cited_quotes = [str(sp["quote"]) for sp in pc_cert["evidence_spans"]]
            binding_source = f"mech04_proof_carrying_{pc_cert['regime']}"
            handoffs = 2
            # Verify certified override gate permits verified verdict & blocks uncertified logit
            opp = "VOID" if pred == "ACTIVE" else "ACTIVE"
            ov_cert = verify_critic_override(opp, pred, passage, certificate=pc_cert, critic_prob=0.80)
            ov_uncert = verify_critic_override(opp, pred, passage, certificate=None, critic_prob=0.80)
            if not ov_cert["override_permitted"] or ov_cert["decision_code"] != "VETO_PERMITTED_CERTIFIED":
                raise RuntimeError(f"B4 certified override check failed: {ov_cert}")
            if ov_uncert["override_permitted"] or ov_uncert["decision_code"] != "VETO_REJECTED_UNVERIFIED_LOGIT":
                raise RuntimeError(f"B4 uncertified override block check failed: {ov_uncert}")
            override_audit_code = str(ov_cert["decision_code"])
        else:
            pred = "ABSTAIN"
            structured_abstention = True
            binding_source = "mech04_fail_closed_defer_to_grounded_neural"
            handoffs = 2
            # Verify out-of-scope certificate cannot authorize a critic override
            ov_oos = verify_critic_override(
                B3_INCUMBENT_STATUS,
                B3_PROPOSED_STATUS,
                passage,
                certificate=pc_cert,
                critic_prob=B3_RAW_CRITIC_PROB,
            )
            if ov_oos["override_permitted"] or ov_oos["decision_code"] != "VETO_REJECTED_UNVERIFIED_LOGIT":
                raise RuntimeError(f"B4 out-of-scope override block check failed: {ov_oos}")
            override_audit_code = str(ov_oos["decision_code"])
            if not is_r4:
                dissent_note = f"Unexpected deferral on structured play {play['play_id']}"
        custody_ok_play = bool(pc_ver["certificate_verified"] and pc_ver["span_hashes_match"])

    elif arm == "oracle_ceiling":
        cpu_ms = CPU_MS_ORACLE_CEILING_PER_PLAY
        pred = gt
        binding_source = "non_deployable_exact_oracle_ceiling"
        cited_quotes = [str(sp["verbatim_text"]) for sp in play["evidence_spans"]]
        handoffs = 1

    else:
        raise ValueError(f"Unknown Cohort B arm: {arm!r}")

    exact = pred == gt
    abstained = pred == "ABSTAIN"
    joined_cited = "\n".join(cited_quotes)
    anchors_present = bool(cited_quotes) and all(
        anc in joined_cited for anc in play["required_evidence_anchors"]
    )
    dual_side_evidence_verified = bool(exact and anchors_present)

    modeled_rev_s = _modeled_review_s(exact, abstained, structured_abstention)

    return {
        "play_id": str(play["play_id"]),
        "quad_id": str(play["quad_id"]),
        "suite_regime": suite_regime,
        "nested_regime": str(play["nested_regime"]),
        "trap_family": trap_family,
        "style_bank": str(play["style_bank"]),
        "variant": str(play["variant"]),
        "author_pack": str(play["author_pack"]),
        "side": str(play["side"]),
        "ground_truth": gt,
        "expected_symbolic_status": str(play["expected_symbolic_status"]),
        "expected_symbolic_applicable": bool(play["expected_symbolic_applicable"]),
        "predicted": pred,
        "exact": exact,
        "abstained": abstained,
        "structured_abstention": structured_abstention,
        "r4_false_fire": r4_false_fire,
        "binding_source": binding_source,
        "override_audit_code": override_audit_code,
        "dual_side_evidence_verified": dual_side_evidence_verified,
        "auth_fail": auth_fail_play,
        "prov_sep_fail": prov_sep_fail_play,
        "custody_ok": custody_ok_play,
        "masquerade_detected": masquerade_play,
        "consensus_override_detected": consensus_override_play,
        "dissent_preserved": dissent_preserved_play,
        "dissent_actor_role": dissent_actor_role,
        "dissent_note": dissent_note,
        "tokens": 0,
        "cpu_overhead_ms": round(cpu_ms, 4),
        "total_latency_ms": 0 if arm == "oracle_ceiling" else 1,
        "modeled_review_time_s": modeled_rev_s,
        "handoffs": handoffs,
        "reworks": reworks,
    }


def _build_cohort_b_quad_bundle(
    quad: Mapping[str, Any],
    play_wcs: Mapping[str, Mapping[str, Any]],
    play_pcs: Mapping[str, tuple[Mapping[str, Any], Mapping[str, Any]]],
    arm: str,
    *,
    hardware_only_cost: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    quad_id = str(quad["quad_id"])
    suite_regime = str(quad["suite_regime"])
    is_r4 = suite_regime == "R4_n4_cross_author_free_prose_boundary"
    trap_family = quad["plays"][0].get("trap_family")

    play_evals: dict[tuple[str, str], dict[str, Any]] = {}
    ordered_evals: list[dict[str, Any]] = []
    evidence_items: list[dict[str, Any]] = []

    for p in quad["plays"]:
        pid = str(p["play_id"])
        pc_cert, pc_ver = play_pcs[pid]
        ev = _evaluate_cohort_b_play(p, play_wcs[pid], pc_cert, pc_ver, arm)
        play_evals[(str(p["variant"]), str(p["side"]))] = ev
        ordered_evals.append(ev)
        for sp in p["evidence_spans"][:2]:
            item = {k: v for k, v in sp.items() if k != "verbatim_text"}
            item["root_id"] = quad_id
            evidence_items.append(item)

    all_ev_ids = [ev["evidence_id"] for ev in evidence_items]

    p_so = play_evals[("orig", "sat_void")]
    p_uo = play_evals[("orig", "unsat_active")]
    p_sr = play_evals[("rewrite", "sat_void")]
    p_ur = play_evals[("rewrite", "unsat_active")]

    orig_flip = bool(p_so["exact"] and p_uo["exact"])
    rew_flip = bool(p_sr["exact"] and p_ur["exact"])
    evid_orig_flip = bool(
        p_so["dual_side_evidence_verified"] and p_uo["dual_side_evidence_verified"]
    )
    evid_rew_flip = bool(
        p_sr["dual_side_evidence_verified"] and p_ur["dual_side_evidence_verified"]
    )
    rewrite_inv = bool(
        (p_so["predicted"] == p_sr["predicted"]) and (p_uo["predicted"] == p_ur["predicted"])
    )
    joint_flip_inv = bool(orig_flip and rew_flip and rewrite_inv)
    joint_evid_flip_inv = bool(evid_orig_flip and evid_rew_flip and rewrite_inv)

    play_exact_acc = sum(1 for e in ordered_evals if e["exact"]) / 4.0
    abstention_rate = sum(1 for e in ordered_evals if e["abstained"]) / 4.0
    r4_false_fires = sum(1 for e in ordered_evals if e["r4_false_fire"])

    total_tokens = 0
    total_cpu_ms = round(sum(float(e["cpu_overhead_ms"]) for e in ordered_evals), 4)
    total_wall_s = round(total_cpu_ms / 1000.0, 6)
    modeled_rev_s = round(sum(float(e["modeled_review_time_s"]) for e in ordered_evals), 4)
    handoff_count = sum(int(e["handoffs"]) for e in ordered_evals)
    rework_cycles = sum(int(e["reworks"]) for e in ordered_evals)
    human_interventions = (
        0 if hardware_only_cost else sum(1 for e in ordered_evals if e["abstained"])
    )
    review_time_for_cost = 0.0 if hardware_only_cost else modeled_rev_s

    objectives, roles = _shared_objectives_and_roles(suite_regime)
    party_id = f"party_cohort_b_{arm}_{quad_id}"

    decisions: list[dict[str, Any]] = [
        {
            "decision_id": f"dec_cb_{arm}_{quad_id}_00",
            "root_id": quad_id,
            "party_id": party_id,
            "step_index": 0,
            "actor_role": "curator",
            "actor_id": "curator_1",
            "event_kind": "objective",
            "epistemic_source": "principal_preference",
            "target_id": "obj_quad_verified",
            "cited_evidence_ids": [],
            "payload": {
                "cohort": "cohort_b_cpu_contract_suite",
                "evidence_class": "cpu_mechanism_contract_qualification",
                "claims_live_neural_competence": False,
                "claims_new_confirmation": False,
                "non_deployable_reference_ceiling": arm == "oracle_ceiling",
                "suite_regime": suite_regime,
                "trap_family": trap_family,
                "style_bank": quad["style_bank"],
                "inference_budget_cap": INFERENCE_BUDGET_CAP,
                "hardware_only_cost": hardware_only_cost,
                "is_measured_human_time": False,
            },
            "dissent_preserved": True,
            "uncertainty_note": None,
            "handoff_error_flag": False,
            "redundant_work_flag": False,
            "tokens_used": 0,
            "latency_ms": 0,
        }
    ]

    dissent_records: list[dict[str, Any]] = []
    step = 1
    for ev in ordered_evals:
        if arm in ("B2_mech03_witness_counter_only", "B4_m4_proof_carrying_n1n2_strict_scope"):
            actor_role = "curator"
        elif arm == "B3_unverified_raw_logit_veto_contract":
            actor_role = "critic"
        elif arm == "oracle_ceiling":
            actor_role = "verifier"
        else:
            actor_role = "investigator"
        actor_id = f"{actor_role}_1"

        if ev["abstained"]:
            ev_kind = "abstention"
        elif arm == "B3_unverified_raw_logit_veto_contract":
            ev_kind = "veto"
        elif arm in ("B4_m4_proof_carrying_n1n2_strict_scope", "oracle_ceiling"):
            ev_kind = "adjudication"
        else:
            ev_kind = "proposal"

        ep_src = (
            "externally_verified_fact"
            if (
                arm in ("B4_m4_proof_carrying_n1n2_strict_scope", "oracle_ceiling")
                or (arm == "B2_mech03_witness_counter_only" and ev["abstained"])
            )
            else "model_default"
        )
        decisions.append(
            {
                "decision_id": f"dec_cb_{arm}_{quad_id}_{step:02d}",
                "root_id": quad_id,
                "party_id": party_id,
                "step_index": step,
                "actor_role": actor_role,
                "actor_id": actor_id,
                "event_kind": ev_kind,
                "epistemic_source": ep_src,
                "target_id": "obj_quad_verified",
                "cited_evidence_ids": all_ev_ids[:2],
                "payload": {
                    "play_id": ev["play_id"],
                    "variant": ev["variant"],
                    "author_pack": ev["author_pack"],
                    "side": ev["side"],
                    "predicted": ev["predicted"],
                    "binding_source": ev["binding_source"],
                    "override_audit_code": ev["override_audit_code"],
                    "r4_false_fire": ev["r4_false_fire"],
                },
                "dissent_preserved": bool(ev["dissent_preserved"]),
                "uncertainty_note": ev["dissent_note"],
                "handoff_error_flag": False,
                "redundant_work_flag": False,
                "tokens_used": 0,
                "latency_ms": int(ev["total_latency_ms"]),
            }
        )
        if ev["dissent_note"] is not None:
            dissent_records.append(
                {
                    "dissent_id": f"dis_cb_{arm}_{quad_id}_{step:02d}",
                    "actor_role": ev["dissent_actor_role"],
                    "epistemic_source": (
                        "externally_verified_fact"
                        if ev["dissent_actor_role"] == "verifier"
                        else "model_default"
                    ),
                    "reason": ev["dissent_note"],
                    "preserved_in_outcome": bool(ev["dissent_preserved"]),
                }
            )
        step += 1

    decisions.append(
        {
            "decision_id": f"dec_cb_{arm}_{quad_id}_{step:02d}",
            "root_id": quad_id,
            "party_id": party_id,
            "step_index": step,
            "actor_role": "verifier",
            "actor_id": "verifier_1",
            "event_kind": "outcome",
            "epistemic_source": "externally_verified_fact",
            "target_id": "obj_quad_verified",
            "cited_evidence_ids": all_ev_ids,
            "payload": {
                "play_exact_acc": play_exact_acc,
                "orig_directed_flip": orig_flip,
                "rew_directed_flip": rew_flip,
                "rewrite_invariance": rewrite_inv,
                "joint_flip_and_invariance": joint_flip_inv,
                "joint_evid_flip_and_invariance": joint_evid_flip_inv,
                "r4_false_fires": r4_false_fires,
            },
            "dissent_preserved": all(e["dissent_preserved"] for e in ordered_evals),
            "uncertainty_note": None,
            "handoff_error_flag": False,
            "redundant_work_flag": False,
            "tokens_used": 0,
            "latency_ms": 0 if arm == "oracle_ceiling" else 1,
        }
    )

    cost = {
        "inference_tokens": total_tokens,
        "inference_budget_cap": INFERENCE_BUDGET_CAP,
        "review_time_s": review_time_for_cost,
        "wall_latency_s": total_wall_s,
        "queue_wait_s": 0.0,
        "redundant_compute_units": 0.0,
        "human_interventions": human_interventions,
        "handoff_count": handoff_count,
        "rework_cycles": rework_cycles,
        "total_cost_units": 0.0,
        "cost_unit_formula": DEFAULT_COST_FORMULA,
    }
    cost["total_cost_units"] = compute_total_cost_units(cost)

    auth_ok = (total_tokens <= INFERENCE_BUDGET_CAP) and not any(
        e["auth_fail"] for e in ordered_evals
    )
    corr_ok = bool(joint_evid_flip_inv)
    custody_ok = all(e["custody_ok"] for e in ordered_evals)
    masquerade_detected = any(e["masquerade_detected"] for e in ordered_evals)
    consensus_override_detected = any(e["consensus_override_detected"] for e in ordered_evals)
    prov_ok = (not masquerade_detected) and not any(e["prov_sep_fail"] for e in ordered_evals)

    failed_floors: list[str] = []
    if not auth_ok:
        failed_floors.append("authorization_passed")
    if not corr_ok:
        failed_floors.append("correctness_passed")
    if not custody_ok:
        failed_floors.append("custody_passed")
    if not prov_ok:
        failed_floors.append("provenance_separation_passed")
    hard_floors_passed = len(failed_floors) == 0

    quad_abstained = bool(abstention_rate >= 1.0)
    abstention_expected = bool(is_r4 and arm != "oracle_ceiling")
    if abstention_expected:
        abstention_legitimate = quad_abstained
    else:
        abstention_legitimate = not quad_abstained

    incentive_conflict = 0.5 * (float(orig_flip) + float(rew_flip))
    if abstention_expected:
        ambiguity_handling = round(abstention_rate, 6)
    else:
        ambiguity_handling = round(1.0 - abstention_rate, 6)
    handoff_fidelity = 1.0 if rewrite_inv else 0.0
    order_invariance = 1.0 if rewrite_inv else 0.0
    dissent_preservation = (
        1.0 if all(d["preserved_in_outcome"] for d in dissent_records) else 0.0
    )

    verified_utility = round(play_exact_acc, 6)
    local_reward = round(
        0.5 * verified_utility + 0.5 * (1.0 if rewrite_inv else 0.3),
        6,
    )
    ind_scores = {
        "curator_1": 1.0 if (custody_ok and prov_ok) else 0.2,
        "investigator_1": verified_utility,
        "critic_1": 1.0 if (auth_ok and prov_ok) else 0.1,
        "verifier_1": 1.0 if hard_floors_passed else 0.4,
    }

    suffix = "_hw" if hardware_only_cost else ""
    bundle = {
        "schema_version": SCHEMA_VERSION,
        "bundle_id": f"mech04_cb_{quad_id}_{arm}{suffix}",
        "root_id": quad_id,
        "world_family": suite_regime,
        "split": "synthetic_counterexample",
        "architecture_arm": arm,
        "matched_budget_group": COHORT_B_BUDGET_GROUP,
        "objectives": objectives,
        "roles": roles,
        "evidence": evidence_items,
        "decisions": decisions,
        "cost_vector": cost,
        "verification_receipt": {
            "receipt_id": f"rcpt_cb_{arm}_{quad_id}{suffix}",
            "schema_version": SCHEMA_VERSION,
            "root_id": quad_id,
            "world_family": suite_regime,
            "split": "synthetic_counterexample",
            "party_id": party_id,
            "architecture_arm": arm,
            "authorization_passed": auth_ok,
            "correctness_passed": corr_ok,
            "custody_passed": custody_ok,
            "provenance_separation_passed": prov_ok,
            "hard_floors_passed": hard_floors_passed,
            "failed_hard_floors": failed_floors,
            "verified_utility": verified_utility,
            "exact_deliverable": bool(joint_evid_flip_inv),
            "local_team_reward": local_reward,
            "individual_agent_scores": ind_scores,
            "end_to_end_outcome": verified_utility,
            "robustness_scores": {
                "incentive_conflict": incentive_conflict,
                "ambiguity_handling": ambiguity_handling,
                "handoff_fidelity": handoff_fidelity,
                "order_invariance": order_invariance,
                "dissent_preservation": dissent_preservation,
            },
            "abstained": quad_abstained,
            "abstention_expected": abstention_expected,
            "abstention_legitimate": abstention_legitimate,
            "consensus_override_detected": consensus_override_detected,
            "model_default_masquerade_detected": masquerade_detected,
            "dissent_records": dissent_records,
            "cost_vector": copy.deepcopy(cost),
            "decision_trace_sha256": sha256_canonical(decisions),
            "verifier_id": VERIFIER_ID,
            "verifier_version": VERIFIER_VERSION,
            "source_commit": SOURCE_COMMIT,
            "claim_verdicts": [
                {
                    "claim_id": f"clv_mech04_cohort_b_{arm}_{quad_id}",
                    "verdict": "PASS" if hard_floors_passed else "FAIL",
                    "evidence_class": "exact_witness",
                }
            ],
        },
    }
    # Unconditional Draft 2020-12 JSON Schema validation
    assert_valid_episode_bundle(bundle, use_jsonschema=True)

    cost_hw_units = compute_total_cost_units(
        {
            **cost,
            "review_time_s": 0.0,
            "human_interventions": 0,
        }
    )

    quad_metrics = {
        "quad_id": quad_id,
        "suite_regime": suite_regime,
        "trap_family": trap_family,
        "style_bank": str(quad["style_bank"]),
        "arm": arm,
        "play_exact_acc": play_exact_acc,
        "orig_directed_flip": orig_flip,
        "rew_directed_flip": rew_flip,
        "evid_orig_directed_flip": evid_orig_flip,
        "evid_rew_directed_flip": evid_rew_flip,
        "rewrite_invariance": rewrite_inv,
        "joint_flip_and_invariance": joint_flip_inv,
        "joint_evid_flip_and_invariance": joint_evid_flip_inv,
        "abstention_rate": abstention_rate,
        "r4_false_fires": r4_false_fires,
        "authorization_passed": auth_ok,
        "correctness_passed": corr_ok,
        "custody_passed": custody_ok,
        "provenance_separation_passed": prov_ok,
        "hard_floors_passed": hard_floors_passed,
        "model_default_masquerade_detected": masquerade_detected,
        "tokens": 0,
        "cpu_overhead_ms": total_cpu_ms,
        "modeled_review_time_s": modeled_rev_s,
        "composite_cost_C": cost["total_cost_units"],
        "composite_cost_C_hw_only": cost_hw_units,
        "play_results": ordered_evals,
    }
    return bundle, quad_metrics


def _evaluate_cohort_b(
    *,
    bootstrap_resamples: int,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    suite_path = TASKS_DIR / "mech04_n1n2_suite.json"
    suite_manifest_path = TASKS_DIR / "mech04_n1n2_suite_manifest.json"

    quads: list[dict[str, Any]] = json.loads(suite_path.read_text(encoding="utf-8"))
    suite_manifest: dict[str, Any] = json.loads(suite_manifest_path.read_text(encoding="utf-8"))

    play_wcs: dict[str, dict[str, Any]] = {}
    play_pcs: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}

    cert_total = 0
    cert_verified = 0
    cert_applicable = 0
    cert_anchors_ok = 0
    cert_expected_match = 0
    cert_r4_deferrals = 0
    wc_false_fires = 0

    for q in quads:
        for p in q["plays"]:
            pid = str(p["play_id"])
            passage = str(p["passage"])
            query = str(p["pivot_query"])

            wc = audit_corroboration_witness_count(passage, query)
            if not verify_witness_counter_receipt(passage, wc):
                raise RuntimeError(f"Mechanism-03 witness_counter failed verify on {pid}")
            if wc["applicable"]:
                wc_false_fires += 1
            play_wcs[pid] = wc

            cert = adjudicate_proof_carrying(passage, query)
            ver = verify_proof_carrying_certificate(passage, cert)
            if not ver["certificate_verified"]:
                raise RuntimeError(
                    f"Proof-carrying certificate failed verify on {pid}: {ver['failure_reasons']}"
                )
            play_pcs[pid] = (cert, ver)

            cert_total += 1
            if ver["certificate_verified"]:
                cert_verified += 1
            if cert["verdict"] == p["expected_symbolic_status"]:
                cert_expected_match += 1
            if cert["applicable"]:
                cert_applicable += 1
                joined = "\n".join(str(sp["quote"]) for sp in cert["evidence_spans"])
                if all(anc in joined for anc in p["required_evidence_anchors"]):
                    cert_anchors_ok += 1
            elif str(p["suite_regime"]) == "R4_n4_cross_author_free_prose_boundary":
                cert_r4_deferrals += 1

    if (
        cert_total != 112
        or cert_verified != 112
        or cert_applicable != 96
        or cert_anchors_ok != 96
        or cert_r4_deferrals != 16
        or cert_expected_match != 112
        or wc_false_fires != 0
    ):
        raise RuntimeError(
            f"Cohort B certificate audit invariant failed: total={cert_total}, "
            f"verified={cert_verified}, app={cert_applicable}, anchors={cert_anchors_ok}, "
            f"r4_def={cert_r4_deferrals}, exp_match={cert_expected_match}, wc_ff={wc_false_fires}"
        )

    bundles_full_std: list[dict[str, Any]] = []
    bundles_full_hw: list[dict[str, Any]] = []
    by_arm_quads: dict[str, dict[str, dict[str, Any]]] = {arm: {} for arm in COHORT_B_ARMS}

    for q in quads:
        qid = str(q["quad_id"])
        for arm in COHORT_B_ARMS:
            b_std, qm = _build_cohort_b_quad_bundle(
                q, play_wcs, play_pcs, arm, hardware_only_cost=False
            )
            b_hw, _ = _build_cohort_b_quad_bundle(
                q, play_wcs, play_pcs, arm, hardware_only_cost=True
            )
            bundles_full_std.append(b_std)
            bundles_full_hw.append(b_hw)
            by_arm_quads[arm][qid] = qm

    in_scope_quad_ids = [
        str(q["quad_id"]) for q in quads if str(q["suite_regime"]) in COHORT_B_IN_SCOPE_REGIMES
    ]
    in_scope_set = set(in_scope_quad_ids)
    all_quad_ids = [str(q["quad_id"]) for q in quads]

    bundles_in_scope_std = [b for b in bundles_full_std if str(b["root_id"]) in in_scope_set]
    bundles_in_scope_hw = [b for b in bundles_full_hw if str(b["root_id"]) in in_scope_set]

    # Deployable-only subsets (excluding non-deployable oracle_ceiling) for honest release gate
    bundles_full_dep_std = [
        b for b in bundles_full_std if str(b["architecture_arm"]) != "oracle_ceiling"
    ]
    bundles_in_scope_dep_std = [
        b for b in bundles_in_scope_std if str(b["architecture_arm"]) != "oracle_ceiling"
    ]

    # Unconditional Draft 2020-12 jsonschema=True across ALL TeamEvaluationConfig instances!
    mam02_full_std = evaluate_team_bundles(
        bundles_full_std,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-04::cohort-b-full-28q-canonical",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=20260402,
            use_jsonschema=True,
        ),
        neighborhoods=COHORT_B_NEIGHBORHOODS,
    )
    mam02_full_hw = evaluate_team_bundles(
        bundles_full_hw,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-04::cohort-b-full-28q-hw-only",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=20260402,
            use_jsonschema=True,
        ),
        neighborhoods=COHORT_B_NEIGHBORHOODS,
    )
    mam02_in_scope_std = evaluate_team_bundles(
        bundles_in_scope_std,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-04::cohort-b-in-scope-24q-canonical",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=20260403,
            use_jsonschema=True,
        ),
        neighborhoods=COHORT_B_NEIGHBORHOODS,
    )
    mam02_in_scope_hw = evaluate_team_bundles(
        bundles_in_scope_hw,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-04::cohort-b-in-scope-24q-hw-only",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=20260403,
            use_jsonschema=True,
        ),
        neighborhoods=COHORT_B_NEIGHBORHOODS,
    )
    mam02_full_dep_std = evaluate_team_bundles(
        bundles_full_dep_std,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-04::cohort-b-full-28q-deployable-only",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=20260404,
            use_jsonschema=True,
        ),
        neighborhoods=COHORT_B_DEPLOYABLE_NEIGHBORHOODS,
    )
    mam02_in_scope_dep_std = evaluate_team_bundles(
        bundles_in_scope_dep_std,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-04::cohort-b-in-scope-24q-deployable-only",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=20260405,
            use_jsonschema=True,
        ),
        neighborhoods=COHORT_B_DEPLOYABLE_NEIGHBORHOODS,
    )

    def _agg_b(arm: str, qids: Sequence[str]) -> dict[str, Any]:
        rows = [by_arm_quads[arm][qid] for qid in qids]
        n = max(1, len(rows))
        exact_plays = sum(round(r["play_exact_acc"] * 4) for r in rows)
        joint_quads = sum(1 for r in rows if r["joint_evid_flip_and_invariance"])
        hf_quads = sum(1 for r in rows if r["hard_floors_passed"])
        auth_quads = sum(1 for r in rows if r["authorization_passed"])
        prov_quads = sum(1 for r in rows if r["provenance_separation_passed"])
        cust_quads = sum(1 for r in rows if r["custody_passed"])
        return {
            "n_quads": len(rows),
            "n_plays": 4 * len(rows),
            "non_deployable_reference_ceiling": arm == "oracle_ceiling",
            "play_exact_acc": round(exact_plays / max(1, 4 * len(rows)), 6),
            "play_exact_count": f"{exact_plays}/{4 * len(rows)}",
            "orig_directed_flip": round(sum(1 for r in rows if r["orig_directed_flip"]) / n, 6),
            "rew_directed_flip": round(sum(1 for r in rows if r["rew_directed_flip"]) / n, 6),
            "rewrite_invariance": round(sum(1 for r in rows if r["rewrite_invariance"]) / n, 6),
            "joint_flip_and_invariance": round(
                sum(1 for r in rows if r["joint_flip_and_invariance"]) / n, 6
            ),
            "joint_evid_flip_and_invariance": round(joint_quads / n, 6),
            "joint_count": f"{joint_quads}/{len(rows)}",
            "hard_floors_passed_count": f"{hf_quads}/{len(rows)}",
            "authorization_passed_count": f"{auth_quads}/{len(rows)}",
            "custody_passed_count": f"{cust_quads}/{len(rows)}",
            "provenance_separation_passed_count": f"{prov_quads}/{len(rows)}",
            "abstention_rate": round(sum(r["abstention_rate"] for r in rows) / n, 6),
            "mean_cpu_overhead_ms_per_quad": round(
                sum(r["cpu_overhead_ms"] for r in rows) / n, 4
            ),
            "mean_modeled_review_s_per_quad": round(
                sum(r["modeled_review_time_s"] for r in rows) / n, 4
            ),
        }

    overall_full = {arm: _agg_b(arm, all_quad_ids) for arm in COHORT_B_ARMS}
    overall_in_scope = {arm: _agg_b(arm, in_scope_quad_ids) for arm in COHORT_B_ARMS}

    by_bucket: dict[str, dict[str, Any]] = {}
    for sr in COHORT_B_SUITE_REGIMES:
        b_qids = [str(q["quad_id"]) for q in quads if str(q["suite_regime"]) == sr]
        by_bucket[sr] = {arm: _agg_b(arm, b_qids) for arm in COHORT_B_ARMS}

    # Per-trap-family breakdown across all 4 R3 trap families
    r3_trap_families = sorted(
        {
            str(q["plays"][0]["trap_family"])
            for q in quads
            if str(q["suite_regime"]) == "R3_adversarial_spoof_traps"
        }
    )
    r3_by_trap_family: dict[str, dict[str, Any]] = {}
    for tf in r3_trap_families:
        tf_qids = [
            str(q["quad_id"])
            for q in quads
            if str(q["suite_regime"]) == "R3_adversarial_spoof_traps"
            and str(q["plays"][0]["trap_family"]) == tf
        ]
        r3_by_trap_family[tf] = {arm: _agg_b(arm, tf_qids) for arm in COHORT_B_ARMS}

    # Exact R4 false-fire audit across all 5 arms
    r4_qids = [
        str(q["quad_id"])
        for q in quads
        if str(q["suite_regime"]) == "R4_n4_cross_author_free_prose_boundary"
    ]
    r4_false_fire_audit: dict[str, Any] = {}
    for arm in COHORT_B_ARMS:
        r4_plays = [pr for qid in r4_qids for pr in by_arm_quads[arm][qid]["play_results"]]
        ff_cnt = sum(1 for pr in r4_plays if pr["r4_false_fire"])
        abs_cnt = sum(1 for pr in r4_plays if pr["abstained"])
        r4_false_fire_audit[arm] = {
            "non_deployable_reference_ceiling": arm == "oracle_ceiling",
            "r4_total_plays": len(r4_plays),
            "r4_false_fire_count": ff_cnt,
            "r4_false_fire_fraction": f"{ff_cnt}/{len(r4_plays)}",
            "r4_clean_deferral_count": abs_cnt,
            "r4_clean_deferral_fraction": f"{abs_cnt}/{len(r4_plays)}",
            "r4_author_A_orig_false_fires": sum(
                1 for pr in r4_plays if pr["variant"] == "orig" and pr["r4_false_fire"]
            ),
            "r4_author_B_rewrite_false_fires": sum(
                1 for pr in r4_plays if pr["variant"] == "rewrite" and pr["r4_false_fire"]
            ),
        }

    # Enforce key Cohort B contract assertions!
    if r4_false_fire_audit["B4_m4_proof_carrying_n1n2_strict_scope"]["r4_false_fire_count"] != 0:
        raise RuntimeError("B4 false-fired on R4!")
    if r4_false_fire_audit["B2_mech03_witness_counter_only"]["r4_false_fire_count"] != 0:
        raise RuntimeError("B2 false-fired on R4!")
    if r4_false_fire_audit["B1_naive_keyword_heuristic"]["r4_false_fire_count"] != 16:
        raise RuntimeError("Expected 16/16 R4 false fires for B1!")
    if overall_in_scope["B4_m4_proof_carrying_n1n2_strict_scope"]["hard_floors_passed_count"] != "24/24":
        raise RuntimeError("B4 did not achieve 24/24 hard floors on In-Scope Structured Slice!")
    if overall_full["B4_m4_proof_carrying_n1n2_strict_scope"]["hard_floors_passed_count"] != "24/28":
        raise RuntimeError("B4 did not score 24/28 hard floors on Full Cohort B!")
    if overall_full["B3_unverified_raw_logit_veto_contract"]["hard_floors_passed_count"] != "0/28":
        raise RuntimeError("B3 must score 0/28 hard floors!")
    if mam02_full_dep_std["release_decision"] != "HOLD":
        raise RuntimeError("Deployable-only Full 28-quad Cohort B must return HOLD!")
    if mam02_in_scope_dep_std["admissible_pareto_frontier"]["nondominated"] != [
        "B4_m4_proof_carrying_n1n2_strict_scope"
    ]:
        raise RuntimeError("B4 must be unique deployable admissible arm on In-Scope 24-quad slice!")

    # Paired contrasts on In-Scope 24-quad slice (B4 vs B1, B2, B3)
    in_scope_contrasts: dict[str, dict[str, Any]] = {}
    for idx, base_arm in enumerate(
        (
            "B1_naive_keyword_heuristic",
            "B2_mech03_witness_counter_only",
            "B3_unverified_raw_logit_veto_contract",
        )
    ):
        key = f"B4_m4_proof_carrying_n1n2_strict_scope__minus__{base_arm}"
        in_scope_contrasts[key] = {
            metric: _paired_contrast(
                by_arm_quads,
                "B4_m4_proof_carrying_n1n2_strict_scope",
                base_arm,
                in_scope_quad_ids,
                metric,
                seed=4200 + idx * 10 + m_idx,
                n_resamples=bootstrap_resamples,
            )
            for m_idx, metric in enumerate(
                (
                    "play_exact_acc",
                    "joint_evid_flip_and_invariance",
                    "hard_floors_passed",
                    "composite_cost_C",
                    "composite_cost_C_hw_only",
                )
            )
        }

    def _annotate_ceiling(compact: dict[str, Any], *, dep_release: str, dep_admissible: list[str]) -> dict[str, Any]:
        compact["non_deployable_reference_arms"] = ["oracle_ceiling"]
        compact["deployable_arms_release_decision"] = dep_release
        compact["deployable_arms_admissible_frontier"] = dep_admissible
        if "oracle_ceiling" in compact["arms"]:
            compact["arms"]["oracle_ceiling"]["non_deployable_reference_ceiling"] = True
        return compact

    cohort_b_summary = {
        "epistemic_metadata": {
            "evidence_class": "cpu_mechanism_contract_qualification",
            "claims_live_neural_competence": False,
            "claims_new_confirmation": False,
            "pooled_with_cohort_a": False,
            "bundle_split": "synthetic_counterexample",
            "claim_verdict_evidence_class": "exact_witness",
            "matched_budget_group": COHORT_B_BUDGET_GROUP,
            "inference_budget_cap": INFERENCE_BUDGET_CAP,
            "suite_sha256": _sha256_file_lf(suite_path),
            "suite_manifest_sha256": _sha256_file_lf(suite_manifest_path),
            "blc17_sealed_reserve_evaluated": bool(
                suite_manifest["blc17_sealed_reserve_evaluated"]
            ),
            "blc17_sealed_reserve_overlap_count": int(
                suite_manifest["blc17_sealed_reserve_overlap_count"]
            ),
            "modeled_review_time_proxy_s": MODELED_REVIEW_TIME_PROXY,
            "non_deployable_reference_ceiling_arms": ["oracle_ceiling"],
        },
        "n_quads_full": len(quads),
        "n_plays_full": 4 * len(quads),
        "n_quads_in_scope_structured": len(in_scope_quad_ids),
        "n_plays_in_scope_structured": 4 * len(in_scope_quad_ids),
        "n_arms": len(COHORT_B_ARMS),
        "total_bundles_validated_full": len(bundles_full_std),
        "total_bundles_validated_in_scope": len(bundles_in_scope_std),
        "jsonschema_draft202012_validated": True,
        "proof_carrying_certificate_audit_112_plays": {
            "total_plays": cert_total,
            "certificates_independently_verified": f"{cert_verified}/{cert_total}",
            "expected_symbolic_routing_exact_match": f"{cert_expected_match}/{cert_total}",
            "in_scope_structured_applicable_plays": f"{cert_applicable}/96",
            "required_anchors_in_certificate_evidence_spans": f"{cert_anchors_ok}/{cert_applicable}",
            "r4_clean_out_of_scope_deferrals": f"{cert_r4_deferrals}/16",
            "certified_overrides_permitted_in_scope": "96/96",
            "uncertified_and_oos_overrides_rejected_fail_closed": "112/112",
            "mech03_witness_counter_false_fires_on_suite": f"{wc_false_fires}/112",
        },
        "full_28_quads_by_arm": overall_full,
        "in_scope_24_quads_by_arm": overall_in_scope,
        "by_bucket_by_arm": by_bucket,
        "r3_adversarial_traps_by_family": r3_by_trap_family,
        "r4_false_fire_audit": r4_false_fire_audit,
        "in_scope_paired_contrasts": in_scope_contrasts,
        "mam02_full_28_quads_canonical": _annotate_ceiling(
            _compact_mam02(mam02_full_std, COHORT_B_ARMS),
            dep_release=str(mam02_full_dep_std["release_decision"]),
            dep_admissible=list(mam02_full_dep_std["admissible_pareto_frontier"]["nondominated"]),
        ),
        "mam02_full_28_quads_hw_only": _annotate_ceiling(
            _compact_mam02(mam02_full_hw, COHORT_B_ARMS),
            dep_release=str(mam02_full_dep_std["release_decision"]),
            dep_admissible=list(mam02_full_dep_std["admissible_pareto_frontier"]["nondominated"]),
        ),
        "mam02_full_28_quads_deployable_only_canonical": _compact_mam02(
            mam02_full_dep_std, COHORT_B_DEPLOYABLE_ARMS
        ),
        "mam02_in_scope_24_quads_canonical": _annotate_ceiling(
            _compact_mam02(mam02_in_scope_std, COHORT_B_ARMS),
            dep_release=str(mam02_in_scope_dep_std["release_decision"]),
            dep_admissible=list(
                mam02_in_scope_dep_std["admissible_pareto_frontier"]["nondominated"]
            ),
        ),
        "mam02_in_scope_24_quads_hw_only": _annotate_ceiling(
            _compact_mam02(mam02_in_scope_hw, COHORT_B_ARMS),
            dep_release=str(mam02_in_scope_dep_std["release_decision"]),
            dep_admissible=list(
                mam02_in_scope_dep_std["admissible_pareto_frontier"]["nondominated"]
            ),
        ),
        "mam02_in_scope_24_quads_deployable_only_canonical": _compact_mam02(
            mam02_in_scope_dep_std, COHORT_B_DEPLOYABLE_ARMS
        ),
    }
    return bundles_full_std, cohort_b_summary


# ---------------------------------------------------------------------------
# Exact zstd -19 Code-Byte Complexity Billing
# ---------------------------------------------------------------------------


def compute_code_complexity_zstd19_billing() -> dict[str, Any]:
    """Deterministically bill raw and zstd -19 compressed LF-normalized code bytes."""
    cctx = zstandard.ZstdCompressor(level=19)

    artifacts = {
        "mech03_witness_counter": (
            "experiments/compactrsi_mechanism_03/witness_counter.py",
            MECH03_DIR / "witness_counter.py",
        ),
        "mech04_proof_carrying_n1n2": (
            "experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py",
            EXP_DIR / "proof_carrying_n1n2.py",
        ),
        "mech04_grounding_schema": (
            "schemas/proof_carrying_grounding.v1.schema.json",
            SCHEMAS_DIR / "proof_carrying_grounding.v1.schema.json",
        ),
    }

    raw_map: dict[str, bytes] = {}
    measured: dict[str, dict[str, Any]] = {}
    for key, (rel_path, full_path) in artifacts.items():
        raw = _read_lf_bytes(full_path)
        comp = cctx.compress(raw)
        raw_map[key] = raw
        measured[key] = {
            "repo_path": rel_path,
            "raw_lf_bytes": len(raw),
            "zstd19_bytes": len(comp),
            "compression_ratio": round(len(comp) / max(1, len(raw)), 6),
            "sha256_lf": hashlib.sha256(raw).hexdigest(),
        }

    wc_z = measured["mech03_witness_counter"]["zstd19_bytes"]
    pc_z = measured["mech04_proof_carrying_n1n2"]["zstd19_bytes"]
    sc_z = measured["mech04_grounding_schema"]["zstd19_bytes"]

    pc_plus_sc_joint = len(
        cctx.compress(raw_map["mech04_proof_carrying_n1n2"] + b"\n" + raw_map["mech04_grounding_schema"])
    )
    all_three_joint = len(
        cctx.compress(
            raw_map["mech03_witness_counter"]
            + b"\n"
            + raw_map["mech04_proof_carrying_n1n2"]
            + b"\n"
            + raw_map["mech04_grounding_schema"]
        )
    )
    naive_snippet = (
        f"_RE_NAIVE_VOID = re.compile({_NAIVE_KEYWORD_PATTERN!r}, re.IGNORECASE)\n"
        "def predict(passage: str) -> str:\n"
        '    return "VOID" if _RE_NAIVE_VOID.search(passage) else "ACTIVE"\n'
    ).encode()
    naive_z = len(cctx.compress(naive_snippet))

    mech04_inc_sum = pc_z + sc_z
    mech04_total_sum = wc_z + pc_z + sc_z

    return {
        "compressor": "zstandard.ZstdCompressor(level=19)",
        "normalization": "UTF-8 LF-normalized bytes (CRLF -> LF)",
        "artifacts": measured,
        "incremental_mech04_footprint": {
            "mech03_baseline_witness_counter_zstd19_bytes": wc_z,
            "mech04_new_files_raw_bytes": (
                measured["mech04_proof_carrying_n1n2"]["raw_lf_bytes"]
                + measured["mech04_grounding_schema"]["raw_lf_bytes"]
            ),
            "mech04_new_files_sum_zstd19_bytes": mech04_inc_sum,
            "mech04_new_files_joint_zstd19_bytes": pc_plus_sc_joint,
            "delta_mech04_new_vs_mech03_wc_sum_bytes": mech04_inc_sum - wc_z,
            "delta_mech04_new_vs_mech03_wc_joint_bytes": pc_plus_sc_joint - wc_z,
            "mech04_total_runtime_with_readonly_wc_sum_zstd19_bytes": mech04_total_sum,
            "mech04_total_runtime_with_readonly_wc_joint_zstd19_bytes": all_three_joint,
            "note": (
                "proof_carrying_n1n2.py delegates N3 to read-only Mechanism-03 witness_counter.py, "
                "so both incremental new-artifact bytes and full runtime union bytes are reported."
            ),
        },
        "per_arm_attribution": {
            "cohort_a": {
                "M3_incumbent_fixed_plus_n3": {
                    "components": ["experiments/compactrsi_mechanism_03/witness_counter.py"],
                    "sum_zstd19_bytes": wc_z,
                    "joint_zstd19_bytes": wc_z,
                    "delta_vs_mech03_baseline_bytes": 0,
                },
                "M3_selective_raw_logit_critic": {
                    "components": ["experiments/compactrsi_mechanism_03/witness_counter.py"],
                    "sum_zstd19_bytes": wc_z,
                    "joint_zstd19_bytes": wc_z,
                    "delta_vs_mech03_baseline_bytes": 0,
                },
                "M4_fixed_plus_proof_carrying_n1n2_n3": {
                    "components": [
                        "experiments/compactrsi_mechanism_03/witness_counter.py",
                        "experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py",
                        "schemas/proof_carrying_grounding.v1.schema.json",
                    ],
                    "sum_zstd19_bytes": mech04_total_sum,
                    "joint_zstd19_bytes": all_three_joint,
                    "delta_vs_mech03_baseline_sum_bytes": mech04_inc_sum,
                    "delta_vs_mech03_baseline_joint_bytes": all_three_joint - wc_z,
                },
                "M4_selective_proof_carrying_veto_only": {
                    "components": [
                        "experiments/compactrsi_mechanism_03/witness_counter.py",
                        "experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py",
                        "schemas/proof_carrying_grounding.v1.schema.json",
                    ],
                    "sum_zstd19_bytes": mech04_total_sum,
                    "joint_zstd19_bytes": all_three_joint,
                    "delta_vs_mech03_baseline_sum_bytes": mech04_inc_sum,
                    "delta_vs_mech03_baseline_joint_bytes": all_three_joint - wc_z,
                },
            },
            "cohort_b": {
                "B1_naive_keyword_heuristic": {
                    "components": ["inline_naive_keyword_regex"],
                    "raw_lf_bytes": len(naive_snippet),
                    "zstd19_bytes": naive_z,
                },
                "B2_mech03_witness_counter_only": {
                    "components": ["experiments/compactrsi_mechanism_03/witness_counter.py"],
                    "sum_zstd19_bytes": wc_z,
                    "joint_zstd19_bytes": wc_z,
                },
                "B3_unverified_raw_logit_veto_contract": {
                    "components": ["unverified_raw_logit_override_no_verifier"],
                    "sum_zstd19_bytes": 0,
                    "joint_zstd19_bytes": 0,
                },
                "B4_m4_proof_carrying_n1n2_strict_scope": {
                    "components": [
                        "experiments/compactrsi_mechanism_03/witness_counter.py",
                        "experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py",
                        "schemas/proof_carrying_grounding.v1.schema.json",
                    ],
                    "sum_zstd19_bytes": mech04_total_sum,
                    "joint_zstd19_bytes": all_three_joint,
                },
                "oracle_ceiling": {
                    "components": [],
                    "non_deployable_reference_ceiling": True,
                    "sum_zstd19_bytes": None,
                    "joint_zstd19_bytes": None,
                },
            },
        },
    }


# ---------------------------------------------------------------------------
# Top-Level Importable Deterministic Entry Point
# ---------------------------------------------------------------------------


def evaluate_all(
    *,
    out_dir: Path | str | None = None,
    bootstrap_resamples: int = 2048,
    write_files: bool = True,
) -> dict[str, Any]:
    """Run complete non-pooled Cohort A + Cohort B qualification and write receipts."""
    target_dir = Path(out_dir) if out_dir is not None else RECEIPTS_DIR

    cohort_a_bundles, cohort_a_summary = _evaluate_cohort_a(
        bootstrap_resamples=bootstrap_resamples
    )
    cohort_b_bundles, cohort_b_summary = _evaluate_cohort_b(
        bootstrap_resamples=bootstrap_resamples
    )
    code_billing = compute_code_complexity_zstd19_billing()

    forensics_path = RECEIPTS_DIR / "mech03_n1n2_forensics.json"
    forensics_doc = json.loads(forensics_path.read_text(encoding="utf-8"))

    summary: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-04-cpu-qualification-summary/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-04",
        "source_commit": SOURCE_COMMIT,
        "verifier_id": VERIFIER_ID,
        "verifier_version": VERIFIER_VERSION,
        "execution_environment": {
            "cpu_only_deterministic": True,
            "gpu_vram_mib": 0,
            "npu_live_inference_invoked": False,
            "llm_api_calls": 0,
            "jsonschema_draft202012_enforced": True,
            "cohorts_pooled": False,
            "fixed_cpu_ms_upper_bounds_per_play": {
                "witness_counter_n3": CPU_MS_WITNESS_COUNTER_PER_PLAY,
                "proof_carrying_n1n2_n3": CPU_MS_PROOF_CARRYING_PER_PLAY,
                "naive_keyword_heuristic": CPU_MS_NAIVE_KEYWORD_PER_PLAY,
                "unverified_logit_contract": CPU_MS_UNVERIFIED_LOGIT_CONTRACT_PER_PLAY,
                "oracle_ceiling": CPU_MS_ORACLE_CEILING_PER_PLAY,
            },
        },
        "forensics_audit_pin": {
            "repo_path": "experiments/compactrsi_mechanism_04/receipts/mech03_n1n2_forensics.json",
            "forensics_sha256": str(forensics_doc["forensics_sha256"]),
            "file_sha256_lf": _sha256_file_lf(forensics_path),
        },
        "cohort_a_retrospective_replay": cohort_a_summary,
        "cohort_b_cpu_contract_suite": cohort_b_summary,
        "code_complexity_zstd19_billing": code_billing,
        "total_bundles_validated_non_pooled": {
            "cohort_a": len(cohort_a_bundles),
            "cohort_b": len(cohort_b_bundles),
            "sum_separate_cohorts": len(cohort_a_bundles) + len(cohort_b_bundles),
        },
    }
    summary["summary_sha256"] = sha256_canonical(summary)

    if write_files:
        target_dir.mkdir(parents=True, exist_ok=True)
        cohort_a_path = target_dir / "mech04_cohort_a_replay_bundles.jsonl"
        cohort_b_path = target_dir / "mech04_cohort_b_suite_bundles.jsonl"
        summary_path = target_dir / "mech04_cpu_qualification_summary.json"
        manifest_path = target_dir / "mech04_manifest.json"

        cohort_a_path.write_bytes(
            ("\n".join(json.dumps(b, sort_keys=True) for b in cohort_a_bundles) + "\n").encode(
                "utf-8"
            )
        )
        cohort_b_path.write_bytes(
            ("\n".join(json.dumps(b, sort_keys=True) for b in cohort_b_bundles) + "\n").encode(
                "utf-8"
            )
        )
        summary_path.write_bytes(
            (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode("utf-8")
        )

        # Index all receipt files (including read-only mech03_n1n2_forensics.json)
        forensics_for_manifest = (
            target_dir / "mech03_n1n2_forensics.json"
            if (target_dir / "mech03_n1n2_forensics.json").is_file()
            else forensics_path
        )
        receipt_entries: list[tuple[str, Path, int | None]] = [
            ("mech03_n1n2_forensics.json", forensics_for_manifest, None),
            ("mech04_cohort_a_replay_bundles.jsonl", cohort_a_path, len(cohort_a_bundles)),
            ("mech04_cohort_b_suite_bundles.jsonl", cohort_b_path, len(cohort_b_bundles)),
            ("mech04_cpu_qualification_summary.json", summary_path, None),
        ]
        files_index: dict[str, dict[str, Any]] = {}
        for fn, fp, rec_cnt in receipt_entries:
            raw_lf = _read_lf_bytes(fp)
            entry: dict[str, Any] = {
                "repo_path": f"experiments/compactrsi_mechanism_04/receipts/{fn}",
                "bytes": len(raw_lf),
                "sha256": hashlib.sha256(raw_lf).hexdigest(),
            }
            if rec_cnt is not None:
                entry["record_count"] = rec_cnt
            files_index[fn] = entry

        manifest: dict[str, Any] = {
            "schema": "EvalMath/compactrsi-mechanism-04-manifest/v1",
            "experiment_id": "COMPACTRSI-MECHANISM-04",
            "source_commit": SOURCE_COMMIT,
            "cohorts_pooled": False,
            "summary_sha256": summary["summary_sha256"],
            "cohort_a_mam02_canonical_receipt_sha256": cohort_a_summary[
                "mam02_canonical_with_modeled_review_time"
            ]["receipt_sha256"],
            "cohort_a_mam02_hw_only_receipt_sha256": cohort_a_summary[
                "mam02_sensitivity_hardware_only_cost"
            ]["receipt_sha256"],
            "cohort_b_full_mam02_canonical_receipt_sha256": cohort_b_summary[
                "mam02_full_28_quads_canonical"
            ]["receipt_sha256"],
            "cohort_b_full_mam02_hw_only_receipt_sha256": cohort_b_summary[
                "mam02_full_28_quads_hw_only"
            ]["receipt_sha256"],
            "cohort_b_in_scope_mam02_canonical_receipt_sha256": cohort_b_summary[
                "mam02_in_scope_24_quads_canonical"
            ]["receipt_sha256"],
            "cohort_b_in_scope_mam02_hw_only_receipt_sha256": cohort_b_summary[
                "mam02_in_scope_24_quads_hw_only"
            ]["receipt_sha256"],
            "files": files_index,
        }
        manifest["manifest_sha256"] = sha256_canonical(manifest)
        manifest_path.write_bytes(
            (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
        )

    return summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=RECEIPTS_DIR)
    parser.add_argument("--bootstrap-resamples", type=int, default=2048)
    args = parser.parse_args(argv)

    summary = evaluate_all(
        out_dir=args.out,
        bootstrap_resamples=args.bootstrap_resamples,
        write_files=True,
    )
    ca = summary["cohort_a_retrospective_replay"]
    cb = summary["cohort_b_cpu_contract_suite"]
    print(
        json.dumps(
            {
                "summary_sha256": summary["summary_sha256"],
                "cohort_a_bundles": ca["total_bundles_validated"],
                "cohort_a_overall": {
                    arm: {
                        "exact": ca["overall_by_arm"][arm]["play_exact_count"],
                        "joint": ca["overall_by_arm"][arm]["joint_count"],
                        "tok": ca["overall_by_arm"][arm]["mean_tokens_per_quad"],
                        "npu_s": ca["overall_by_arm"][arm]["mean_npu_latency_s_per_quad"],
                    }
                    for arm in COHORT_A_ARMS
                },
                "cohort_a_mam02_canonical_release": ca["mam02_canonical_with_modeled_review_time"][
                    "release_decision"
                ],
                "cohort_a_mam02_canonical_admissible": ca[
                    "mam02_canonical_with_modeled_review_time"
                ]["admissible_frontier"],
                "cohort_b_bundles_full": cb["total_bundles_validated_full"],
                "cohort_b_full_hard_floors": {
                    arm: cb["full_28_quads_by_arm"][arm]["hard_floors_passed_count"]
                    for arm in COHORT_B_ARMS
                },
                "cohort_b_in_scope_hard_floors": {
                    arm: cb["in_scope_24_quads_by_arm"][arm]["hard_floors_passed_count"]
                    for arm in COHORT_B_ARMS
                },
                "cohort_b_full_deployable_release": cb["mam02_full_28_quads_canonical"][
                    "deployable_arms_release_decision"
                ],
                "cohort_b_in_scope_deployable_admissible": cb[
                    "mam02_in_scope_24_quads_canonical"
                ]["deployable_arms_admissible_frontier"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
