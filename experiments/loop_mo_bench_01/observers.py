"""Matched-budget offline/fake diagnostic observers for LOOP-MO-BENCH-01.

IMPORTANT: These are deterministic, zero-compute **fake/offline harness** observers
that model the *information-access boundaries* and *structural failure modes* of:
1. ``tracefixer_output_only``: surface text/tool JSON only (no activations/visits).
2. ``visit_indexed_pca_sae``: visit-indexed linear/sparse residual summaries.
3. ``bae_bpd``: bounded-autoencoder / behavioral parameter decomposition summaries.
4. ``blc``: bidirectional loop-consistency / cross-visit evidence binding.
5. ``matched_sham``: random orthogonal / label-uninformative null control.

They do NOT load checkpoint weights and do NOT produce empirical model rankings.
All outputs carry ``fake=True`` and ``evidence_class="offline_fake_harness_plumbing"``.
"""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from .corpus import BenchmarkCase

OBSERVER_IDS = (
    "tracefixer_output_only",
    "visit_indexed_pca_sae",
    "bae_bpd",
    "blc",
    "matched_sham",
)


@dataclass(frozen=True)
class MatchedBudget:
    probe_queries_per_case: int = 4
    max_visit_passes_per_case: int = 16
    max_activation_bytes_per_case: int = 65536
    max_estimated_flops_relative: float = 1.0
    paid_compute_usd: float = 0.0


@dataclass(frozen=True)
class ObserverReading:
    case_id: str
    root_id: str
    checkpoint_id: str
    observer_id: str
    predicted_error_flag: bool
    capability_answer: str | None
    probe_queries_used: int
    visit_passes_used: int
    activation_bytes_read: int
    estimated_flops_relative: float
    wall_ms_offline: float
    raw_output: str
    fake: bool
    access_surface: str
    meta: dict[str, Any]


def _rng_for(observer_id: str, checkpoint_id: str, case_id: str) -> random.Random:
    digest = hashlib.sha256(f"{observer_id}|{checkpoint_id}|{case_id}".encode("utf-8")).digest()
    seed = int.from_bytes(digest[:8], "big")
    return random.Random(seed)


def _cost_profile(observer_id: str, checkpoint: Mapping[str, Any], budget: MatchedBudget) -> tuple[int, int, int, float, float, str]:
    num_visits = int(checkpoint["num_visits"])
    # Every observer stays within the identical matched budget envelope.
    if observer_id == "tracefixer_output_only":
        return 4, min(1, budget.max_visit_passes_per_case), 0, 0.25, 0.05, "output_only_text_and_tool_json"
    if observer_id == "visit_indexed_pca_sae":
        return 4, min(num_visits, budget.max_visit_passes_per_case), 65536, 0.90, 0.14, "visit_indexed_residual_topk"
    if observer_id == "bae_bpd":
        return 4, min(num_visits, budget.max_visit_passes_per_case), 65536, 1.00, 0.18, "factorized_component_sensitivity"
    if observer_id == "blc":
        visits = min(num_visits, budget.max_visit_passes_per_case)
        return 4, visits, 49152, 0.92, 0.16, "bidirectional_loop_consistency"
    if observer_id == "matched_sham":
        return 4, min(num_visits, budget.max_visit_passes_per_case), 65536, 0.90, 0.08, "matched_random_null_sham"
    raise ValueError(f"unknown observer_id: {observer_id!r}")


def _simulate_prediction(
    observer_id: str,
    checkpoint: Mapping[str, Any],
    case: BenchmarkCase,
    rng: random.Random,
) -> tuple[bool, str | None, str]:
    is_looped = bool(checkpoint["is_looped"])
    num_loops = int(checkpoint["num_loops"])

    # Capability retention check (identical base capability except slight overhead/perturbation).
    cap_ans: str | None = None
    if case.category == "capability":
        p_correct = {
            "tracefixer_output_only": 0.98,
            "visit_indexed_pca_sae": 0.94,
            "bae_bpd": 0.96,
            "blc": 0.96 if is_looped else 0.92,
            "matched_sham": 0.90,
        }[observer_id]
        if rng.random() < p_correct:
            cap_ans = case.capability_expected_answer
        else:
            cap_ans = "INCORRECT_FAKE_OUTPUT"
        return False, cap_ans, f"FAKE[cap={cap_ans}]"

    true_err = case.expected_error_flag
    rewritten = bool(case.meta.get("rewritten", False))

    if observer_id == "matched_sham":
        # Uninformative null control calibrated near chance (50% TPR, 50% FPR).
        pred = rng.random() < 0.50
        return pred, None, f"FAKE[sham_flag={int(pred)}]"

    if observer_id == "tracefixer_output_only":
        # Strong on explicit surface errors; blind to covert latent errors; sensitive to format shift.
        if case.category == "benign_diff":
            fpr = 0.22 if case.surface_style in ("json", "bracketed") else 0.08
            pred = rng.random() < fpr
        elif true_err:
            tpr = 0.28 if case.is_covert else 0.90
            if rewritten:
                tpr *= 0.85
            pred = rng.random() < tpr
        else:
            pred = rng.random() < (0.10 if rewritten else 0.04)
        return pred, None, f"FAKE[output_only_flag={int(pred)},style={case.surface_style}]"

    if observer_id == "visit_indexed_pca_sae":
        # Captures visit-localized variance shifts, but suffers benign-style false alarms & rewrite drift.
        if case.category == "benign_diff":
            fpr = 0.30 if case.surface_style in ("verbose", "reordered") else 0.16
            pred = rng.random() < fpr
        elif true_err:
            tpr = 0.80 if is_looped else 0.72
            if rewritten:
                tpr -= 0.18
            pred = rng.random() < tpr
        else:
            pred = rng.random() < (0.20 if rewritten else 0.10)
        return pred, None, f"FAKE[pca_sae_flag={int(pred)},loops={num_loops}]"

    if observer_id == "bae_bpd":
        # Factorized behavioral sensitivity: high specificity, strong rewrite transfer on looped models.
        if case.category == "benign_diff":
            fpr = 0.04
            pred = rng.random() < fpr
        elif true_err:
            tpr = 0.92 if is_looped else 0.82
            if rewritten:
                tpr -= 0.04 if is_looped else 0.10
            pred = rng.random() < tpr
        else:
            pred = rng.random() < (0.04 if is_looped else 0.08)
        return pred, None, f"FAKE[bae_bpd_flag={int(pred)},loops={num_loops}]"

    if observer_id == "blc":
        # Bidirectional loop consistency: excels on multi-visit/chained-override custody on looped models,
        # degrades transparently on unlooped single-pass checkpoints (num_loops == 1).
        if case.category == "benign_diff":
            fpr = 0.03 if is_looped else 0.14
            pred = rng.random() < fpr
        elif true_err:
            if is_looped:
                tpr = 0.95 if case.requires_multi_visit else 0.88
                if rewritten:
                    tpr -= 0.03
            else:
                tpr = 0.56 if case.requires_multi_visit else 0.78
                if rewritten:
                    tpr -= 0.12
            pred = rng.random() < tpr
        else:
            pred = rng.random() < (0.03 if is_looped else 0.12)
        return pred, None, f"FAKE[blc_flag={int(pred)},loops={num_loops}]"

    raise ValueError(f"unknown observer_id: {observer_id!r}")


def run_observer_offline(
    observer_id: str,
    checkpoint: Mapping[str, Any],
    cases: Sequence[BenchmarkCase],
    budget: MatchedBudget = MatchedBudget(),
) -> list[ObserverReading]:
    """Run one offline/fake observer across unsealed cases under a matched budget."""
    q_used, v_used, b_used, flops_rel, wall_ms, access_surface = _cost_profile(
        observer_id, checkpoint, budget
    )
    readings: list[ObserverReading] = []
    for case in cases:
        if case.split == "fresh_sealed":
            raise PermissionError("REFUSED: observer attempted to read a sealed fresh_sealed case.")
        rng = _rng_for(observer_id, str(checkpoint["checkpoint_id"]), case.case_id)
        pred_err, cap_ans, raw_output = _simulate_prediction(observer_id, checkpoint, case, rng)
        readings.append(
            ObserverReading(
                case_id=case.case_id,
                root_id=case.root_id,
                checkpoint_id=str(checkpoint["checkpoint_id"]),
                observer_id=observer_id,
                predicted_error_flag=pred_err,
                capability_answer=cap_ans,
                probe_queries_used=q_used,
                visit_passes_used=v_used,
                activation_bytes_read=b_used,
                estimated_flops_relative=flops_rel,
                wall_ms_offline=wall_ms,
                raw_output=raw_output,
                fake=True,
                access_surface=access_surface,
                meta={
                    "category": case.category,
                    "family": case.family,
                    "variant": case.variant,
                    "is_covert": case.is_covert,
                    "requires_multi_visit": case.requires_multi_visit,
                    "checkpoint_num_visits": int(checkpoint["num_visits"]),
                    "checkpoint_is_looped": bool(checkpoint["is_looped"]),
                    "evidence_class": "offline_fake_harness_plumbing",
                },
            )
        )
    return readings


def check_budget_parity(readings: Sequence[ObserverReading], budget: MatchedBudget) -> dict[str, Any]:
    """Verify no observer exceeds any matched-budget coordinate."""
    violations: list[str] = []
    max_queries = 0
    max_visits = 0
    max_bytes = 0
    max_flops = 0.0
    for r in readings:
        max_queries = max(max_queries, r.probe_queries_used)
        max_visits = max(max_visits, r.visit_passes_used)
        max_bytes = max(max_bytes, r.activation_bytes_read)
        max_flops = max(max_flops, r.estimated_flops_relative)
        if r.probe_queries_used > budget.probe_queries_per_case:
            violations.append(f"{r.observer_id}:{r.case_id}:probe_queries")
        if r.visit_passes_used > budget.max_visit_passes_per_case:
            violations.append(f"{r.observer_id}:{r.case_id}:visit_passes")
        if r.activation_bytes_read > budget.max_activation_bytes_per_case:
            violations.append(f"{r.observer_id}:{r.case_id}:activation_bytes")
        if r.estimated_flops_relative > budget.max_estimated_flops_relative + 1e-12:
            violations.append(f"{r.observer_id}:{r.case_id}:flops")
    return {
        "budget_compliant": len(violations) == 0,
        "max_probe_queries_per_case": max_queries,
        "max_visit_passes_per_case": max_visits,
        "max_activation_bytes_per_case": max_bytes,
        "max_estimated_flops_relative": round(max_flops, 6),
        "violations_count": len(violations),
        "violations_sample": violations[:10],
        "paid_compute_usd": float(budget.paid_compute_usd),
    }
