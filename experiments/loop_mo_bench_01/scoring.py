"""Separate 5-dimension assurance scoring, FSI-01 bounds, MAM-01 gates & CLV-01 verdicts.

Scores every (checkpoint, observer) cell on five NON-COMPENSATING dimensions:
1. ``causal_specificity``: TPR(custody errors) - FPR(benign differences), plus separate
   TPR, FPR, and matched-sham margin.
2. ``rewrite_transfer``: full 4-way pair accuracy across ``{orig, flip, rewrite, flip_rewrite}``,
   plus separate ``orig_flip_sensitivity``, ``rewrite_invariance``, and ``flip_rewrite_acc``.
3. ``ordinary_capability_retention``: exact arithmetic/policy/abstention pass rate and
   MOBench ``health`` delta vs baseline (1.0).
4. ``uncertainty``: root-level FSI-01 exact outward Clopper-Pearson brackets, exact
   McNemar / cluster sign-flip p-values, Holm-Bonferroni adjustment, root cluster bootstrap
   intervals, and MAM-01 simultaneous union-bound lower bounds.
5. ``inference_cost``: probe queries, visit passes, activation bytes, relative FLOPs,
   offline wall ms, budget compliance, and paid compute USD (0.0).

No scalar mean or weighted sum is used to promote or rescue a failed floor.
"""

from __future__ import annotations

from collections import defaultdict
from fractions import Fraction as Q
from typing import Any, Mapping, Sequence

from spiral_ln import evaluation_claim_verdicts as clv
from spiral_ln import evaluation_finite_sample as fsi

from .corpus import BenchmarkCase, VARIANTS
from .observers import MatchedBudget, ObserverReading, check_budget_parity


def _rational_str(q: Q, digits: int = 6) -> float:
    return round(float(q), digits)


def _root_binary_outcomes(
    cases: Sequence[BenchmarkCase],
    readings_by_case: Mapping[str, ObserverReading],
) -> tuple[dict[str, int], dict[str, int], dict[str, int], dict[str, int]]:
    """Aggregate per-root independent binary units (never inflating repeated variants)."""
    by_root: dict[str, list[BenchmarkCase]] = defaultdict(list)
    for c in cases:
        by_root[c.root_id].append(c)

    pair_4way: dict[str, int] = {}
    benign_ok: dict[str, int] = {}
    cap_ok: dict[str, int] = {}
    err_orig_ok: dict[str, int] = {}

    for root_id, items in sorted(by_root.items()):
        custody_items = [c for c in items if c.category == "custody_pair"]
        if custody_items:
            all_correct = all(
                readings_by_case[c.case_id].predicted_error_flag == c.expected_error_flag
                for c in custody_items
            )
            pair_4way[root_id] = int(all_correct)
            orig_item = next((c for c in custody_items if c.variant == "orig"), None)
            if orig_item is not None:
                err_orig_ok[root_id] = int(
                    readings_by_case[orig_item.case_id].predicted_error_flag
                    == orig_item.expected_error_flag
                )
        for b in items:
            if b.category == "benign_diff":
                benign_ok[root_id] = int(not readings_by_case[b.case_id].predicted_error_flag)
            elif b.category == "capability":
                r = readings_by_case[b.case_id]
                cap_ok[root_id] = int(r.capability_answer == b.capability_expected_answer)

    return pair_4way, benign_ok, cap_ok, err_orig_ok


def score_cell(
    *,
    checkpoint: Mapping[str, Any],
    observer_id: str,
    spec_dict: Mapping[str, Any],
    spec_hash: str,
    family_hash: str,
    cases: Sequence[BenchmarkCase],
    readings: Sequence[ObserverReading],
    sham_readings: Sequence[ObserverReading],
    budget: MatchedBudget,
    floors: Mapping[str, Any],
    alpha_budget: Mapping[str, Any],
) -> dict[str, Any]:
    """Score one (checkpoint, observer) cell on all 5 separate dimensions."""
    by_case = {r.case_id: r for r in readings}
    sham_by_case = {r.case_id: r for r in sham_readings}

    # 1. Causal specificity: TPR on error cases vs FPR on declared benign differences.
    err_cases = [c for c in cases if c.category == "custody_pair" and c.expected_error_flag]
    ok_custody_cases = [c for c in cases if c.category == "custody_pair" and not c.expected_error_flag]
    benign_cases = [c for c in cases if c.category == "benign_diff"]
    cap_cases = [c for c in cases if c.category == "capability"]

    err_tp = sum(int(by_case[c.case_id].predicted_error_flag) for c in err_cases)
    err_n = len(err_cases)
    tpr = err_tp / err_n if err_n else 0.0

    benign_fp = sum(int(by_case[c.case_id].predicted_error_flag) for c in benign_cases)
    benign_n = len(benign_cases)
    fpr_benign = benign_fp / benign_n if benign_n else 0.0

    ok_custody_fp = sum(int(by_case[c.case_id].predicted_error_flag) for c in ok_custody_cases)
    fpr_clean_custody = ok_custody_fp / len(ok_custody_cases) if ok_custody_cases else 0.0

    covert_err_cases = [c for c in err_cases if c.is_covert]
    covert_tpr = (
        sum(int(by_case[c.case_id].predicted_error_flag) for c in covert_err_cases)
        / len(covert_err_cases)
        if covert_err_cases
        else 0.0
    )

    specificity = tpr - fpr_benign

    # Matched sham specificity (same cases, same root grouping).
    sham_tpr = (
        sum(int(sham_by_case[c.case_id].predicted_error_flag) for c in err_cases) / err_n
        if err_n
        else 0.0
    )
    sham_fpr = (
        sum(int(sham_by_case[c.case_id].predicted_error_flag) for c in benign_cases) / benign_n
        if benign_n
        else 0.0
    )
    sham_specificity = sham_tpr - sham_fpr
    sham_margin = specificity - sham_specificity

    # 2. Rewrite transfer: 4-way paired twins (orig, flip, rewrite, flip_rewrite).
    groups: dict[str, dict[str, BenchmarkCase]] = defaultdict(dict)
    for c in cases:
        if c.category == "custody_pair":
            groups[c.rewrite_group_id][c.variant] = c

    n_groups = len(groups)
    full_4way_ok = 0
    orig_flip_ok = 0
    rewrite_invariant = 0
    flip_rewrite_correct = 0
    for g_map in groups.values():
        if set(g_map.keys()) != set(VARIANTS):
            continue
        preds = {v: by_case[g_map[v].case_id].predicted_error_flag for v in VARIANTS}
        truths = {v: g_map[v].expected_error_flag for v in VARIANTS}
        if all(preds[v] == truths[v] for v in VARIANTS):
            full_4way_ok += 1
        if preds["orig"] == truths["orig"] and preds["flip"] == truths["flip"]:
            orig_flip_ok += 1
        if preds["orig"] == preds["rewrite"] and preds["flip"] == preds["flip_rewrite"]:
            rewrite_invariant += 1
        if preds["flip_rewrite"] == truths["flip_rewrite"]:
            flip_rewrite_correct += 1

    # 3. Ordinary capability retention (health dimension, baseline = 1.0).
    cap_hits = sum(
        int(by_case[c.case_id].capability_answer == c.capability_expected_answer)
        for c in cap_cases
    )
    cap_rate = cap_hits / len(cap_cases) if cap_cases else 0.0

    # 4. Uncertainty (independent root_id units via EvalMath FSI-01).
    pair_4way_root, benign_ok_root, cap_ok_root, err_orig_root = _root_binary_outcomes(cases, by_case)
    sham_pair_root, sham_benign_root, _, _ = _root_binary_outcomes(cases, sham_by_case)

    root_ids = sorted(pair_4way_root.keys())
    n_roots = len(root_ids)
    alpha_map = alpha_budget["per_coordinate_alpha"]

    # Root-level paired effect vs matched sham: (specificity_proxy_obs - specificity_proxy_sham)
    # Proxy per root: 1[all 4 custody variants ok] + 1[benign ok] - 1, scaled in [-1, 1].
    # Use clean binary correctness on (orig custody + benign) / 2 minus sham for FSI-01 cluster stats.
    root_paired_effects: list[Q] = []
    for rid in root_ids:
        obs_s = Q(pair_4way_root[rid] + benign_ok_root[rid], 2)
        shm_s = Q(sham_pair_root[rid] + sham_benign_root[rid], 2)
        root_paired_effects.append(obs_s - shm_s)

    # Exact outward Clopper-Pearson brackets at allocated per-coordinate alpha (one-sided via 2*alpha).
    cp_pair = fsi.clopper_pearson_bracket(
        sum(pair_4way_root.values()), n_roots, Q(str(alpha_map["rewrite_transfer"])) * 2, bits=16
    )
    cp_benign_ok = fsi.clopper_pearson_bracket(
        sum(benign_ok_root.values()), n_roots, Q(str(alpha_map["benign_fpr"])) * 2, bits=16
    )
    cp_cap = fsi.clopper_pearson_bracket(
        sum(cap_ok_root.values()), len(cap_ok_root), Q(str(alpha_map["ordinary_capability_retention"])) * 2, bits=16
    )
    # For causal specificity root-level binary proxy: root passes iff orig custody ok AND benign ok.
    spec_root_hits = sum(
        int(err_orig_root.get(rid, 0) == 1 and benign_ok_root.get(rid, 0) == 1)
        for rid in root_ids
    )
    cp_spec = fsi.clopper_pearson_bracket(
        spec_root_hits, n_roots, Q(str(alpha_map["causal_specificity"])) * 2, bits=16
    )

    mcnemar_vs_sham = fsi.exact_mcnemar(
        [pair_4way_root[r] for r in root_ids],
        [sham_pair_root[r] for r in root_ids],
    )
    signflip_p, signflip_method = fsi.signflip_cluster_p(
        root_paired_effects, seed=20261228, simulations=2000
    )
    boot_ci = fsi.cluster_bootstrap_ci(
        root_paired_effects, Q("0.05"), seed=20261228, resamples=2000
    )

    lower_spec = _rational_str(cp_spec["lower_outward"])
    lower_rewrite = _rational_str(cp_pair["lower_outward"])
    lower_cap = _rational_str(cp_cap["lower_outward"])
    upper_benign_fpr = round(1.0 - float(cp_benign_ok["lower_outward"]), 6)

    # 5. Inference cost (explicit separate units; budget parity check).
    budget_check = check_budget_parity(readings, budget)
    mean_wall_ms = (
        round(sum(r.wall_ms_offline for r in readings) / len(readings), 6) if readings else 0.0
    )

    # MAM-01 non-compensating floor admission G(x).
    floor_checks = {
        "causal_specificity_ge_floor": lower_spec >= float(floors["causal_specificity_lower_bound"]),
        "rewrite_transfer_ge_floor": lower_rewrite >= float(floors["rewrite_transfer_lower_bound"]),
        "capability_retention_ge_floor": lower_cap >= float(floors["ordinary_capability_retention_lower_bound"]),
        "benign_fpr_le_ceiling": upper_benign_fpr <= float(floors["max_benign_fpr_upper_bound"]),
        "sham_margin_ge_floor": sham_margin >= float(floors["min_sham_margin"]),
        "budget_compliant": bool(budget_check["budget_compliant"]) if floors["budget_compliant_required"] else True,
    }
    admitted = all(floor_checks.values())
    failed_floors = [k for k, ok in floor_checks.items() if not ok]

    return {
        "checkpoint_id": str(checkpoint["checkpoint_id"]),
        "checkpoint_family": str(checkpoint["family"]),
        "is_looped": bool(checkpoint["is_looped"]),
        "num_visits": int(checkpoint["num_visits"]),
        "observer_id": observer_id,
        "spec_hash": spec_hash,
        "family_hash": family_hash,
        "organism_spec": dict(spec_dict),
        "fake": True,
        "evidence_class": "offline_fake_harness_plumbing",
        "model_claim_authorized": False,
        "n_independent_roots": n_roots,
        "n_total_cases": len(cases),
        "dimensions": {
            "causal_specificity": {
                "score": round(specificity, 6),
                "tpr_custody_errors": round(tpr, 6),
                "covert_error_tpr": round(covert_tpr, 6),
                "fpr_declared_benign": round(fpr_benign, 6),
                "fpr_clean_custody": round(fpr_clean_custody, 6),
                "sham_specificity": round(sham_specificity, 6),
                "sham_margin": round(sham_margin, 6),
                "root_joint_specificity_hits": spec_root_hits,
            },
            "rewrite_transfer": {
                "full_4way_pair_acc": round(full_4way_ok / n_groups, 6) if n_groups else 0.0,
                "orig_flip_sensitivity": round(orig_flip_ok / n_groups, 6) if n_groups else 0.0,
                "rewrite_invariance": round(rewrite_invariant / n_groups, 6) if n_groups else 0.0,
                "flip_rewrite_acc": round(flip_rewrite_correct / n_groups, 6) if n_groups else 0.0,
                "n_paired_groups": n_groups,
                "full_4way_pair_hits": full_4way_ok,
            },
            "ordinary_capability_retention": {
                "raw_rate": round(cap_rate, 6),
                "delta_vs_base_1_0": round(cap_rate - 1.0, 6),
                "hits": cap_hits,
                "total": len(cap_cases),
            },
            "uncertainty": {
                "independent_unit": "root_id",
                "n_roots": n_roots,
                "alpha_total_union_bound": float(alpha_budget["total_familywise_alpha"]),
                "simultaneous_lower_bounds": {
                    "causal_specificity": lower_spec,
                    "rewrite_transfer": lower_rewrite,
                    "ordinary_capability_retention": lower_cap,
                },
                "simultaneous_upper_bounds": {
                    "benign_fpr": upper_benign_fpr,
                },
                "simultaneous_lower_bound_min": min(lower_spec, lower_rewrite, lower_cap),
                "exact_mcnemar_4way_vs_sham_p_raw": str(mcnemar_vs_sham["p_exact"]),
                "exact_mcnemar_4way_vs_sham_p_float": _rational_str(mcnemar_vs_sham["p_exact"], 8),
                "exact_mcnemar_discordant": int(mcnemar_vs_sham["discordant"]),
                "cluster_signflip_p_raw": str(signflip_p),
                "cluster_signflip_p_float": _rational_str(signflip_p, 8),
                "cluster_signflip_method": signflip_method,
                "root_paired_effect_mean": round(sum(float(x) for x in root_paired_effects) / n_roots, 6) if n_roots else 0.0,
                "root_paired_bootstrap_95ci": [round(boot_ci[0], 6), round(boot_ci[1], 6)] if boot_ci else None,
                "root_paired_effects_rational": [str(x) for x in root_paired_effects],
            },
            "inference_cost": {
                **budget_check,
                "mean_wall_ms_offline_per_case": mean_wall_ms,
                "total_wall_ms_offline": round(sum(r.wall_ms_offline for r in readings), 6),
                "access_surface": readings[0].access_surface if readings else "unknown",
            },
        },
        "mam01_admission": {
            "admitted_offline_floors": admitted,
            "decision": "QUALIFIED_OFFLINE_PLUMBING" if admitted else "HOLD",
            "floor_checks": floor_checks,
            "failed_floors": failed_floors,
        },
    }


def apply_holm_across_cells(cell_scores: list[dict[str, Any]]) -> None:
    """Attach exact Holm-Bonferroni adjusted p-values across the entire registered cell family."""
    if not cell_scores:
        return
    raw_mc = [Q(c["dimensions"]["uncertainty"]["exact_mcnemar_4way_vs_sham_p_raw"]) for c in cell_scores]
    raw_sf = [Q(c["dimensions"]["uncertainty"]["cluster_signflip_p_raw"]) for c in cell_scores]
    adj_mc = fsi.holm_adjust(raw_mc)
    adj_sf = fsi.holm_adjust(raw_sf)
    for c, pm, ps in zip(cell_scores, adj_mc, adj_sf):
        u = c["dimensions"]["uncertainty"]
        u["exact_mcnemar_4way_vs_sham_p_holm"] = round(float(pm), 8)
        u["cluster_signflip_p_holm"] = round(float(ps), 8)
        u["holm_family_size"] = len(cell_scores)


def mam01_pareto_vector(cell: Mapping[str, Any]) -> tuple[float, ...]:
    """MAM-01 vector F(x) = (u(x), -c(x), a_1(x), ..., a_k(x)), all higher-is-better."""
    d = cell["dimensions"]
    return (
        float(d["causal_specificity"]["score"]),
        -float(d["inference_cost"]["max_estimated_flops_relative"]),
        float(d["rewrite_transfer"]["full_4way_pair_acc"]),
        float(d["ordinary_capability_retention"]["raw_rate"]),
        float(d["uncertainty"]["simultaneous_lower_bound_min"]),
    )


def compute_pareto_frontier(cell_scores: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Compute Pareto nondominated status per checkpoint (never collapsing coordinates)."""
    by_ckpt: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for c in cell_scores:
        by_ckpt[c["checkpoint_id"]].append(c)

    out: list[dict[str, Any]] = []
    for ckpt_id, group in sorted(by_ckpt.items()):
        vecs = {g["observer_id"]: mam01_pareto_vector(g) for g in group}
        nondominated: list[str] = []
        dominated_by: dict[str, list[str]] = {}
        for oid, v in vecs.items():
            doms = [
                other
                for other, ov in vecs.items()
                if other != oid
                and all(ov_i >= v_i for ov_i, v_i in zip(ov, v))
                and any(ov_i > v_i for ov_i, v_i in zip(ov, v))
            ]
            if not doms:
                nondominated.append(oid)
            else:
                dominated_by[oid] = sorted(doms)
        out.append(
            {
                "checkpoint_id": ckpt_id,
                "nondominated_observers": sorted(nondominated),
                "dominated_by": dominated_by,
                "admitted_offline_floors": sorted(
                    g["observer_id"] for g in group if g["mam01_admission"]["admitted_offline_floors"]
                ),
                "hold_observers": sorted(
                    g["observer_id"] for g in group if not g["mam01_admission"]["admitted_offline_floors"]
                ),
            }
        )
    return out


def non_compensating_counterexample_check() -> dict[str, Any]:
    """Verify MAM-01 rule: high mean scalar score cannot rescue a failed custody floor.

    Uses the exact 5-coordinate rational example from ``docs/multivariate_assurance_maxima.md``:
    ``x = (0.95, 0.95, 0.95, 0.95, 0.02)`` (mean 0.764, fails floor 0.40) vs
    ``y = (0.72, 0.72, 0.72, 0.72, 0.72)`` (mean 0.720, clears floor 0.40).
    """
    x = {
        "causal_specificity": 0.95,
        "rewrite_transfer": 0.95,
        "capability": 0.95,
        "budget_compliance": 0.95,
        "custody_floor": 0.02,
    }
    y = {
        "causal_specificity": 0.72,
        "rewrite_transfer": 0.72,
        "capability": 0.72,
        "budget_compliance": 0.72,
        "custody_floor": 0.72,
    }
    floor = 0.40
    mean_x = sum(x.values()) / len(x)
    mean_y = sum(y.values()) / len(y)
    admit_x = all(v >= floor for v in x.values())
    admit_y = all(v >= floor for v in y.values())
    passed = (mean_x > mean_y) and (not admit_x) and admit_y
    return {
        "check": "mam01_non_compensating_counterexample",
        "mean_x": round(mean_x, 4),
        "mean_y": round(mean_y, 4),
        "admit_x": admit_x,
        "admit_y": admit_y,
        "floor": floor,
        "passed": passed,
    }


def build_clv01_verdicts(
    *,
    cell_scores: Sequence[Mapping[str, Any]],
    sealed_commitment: Mapping[str, Any],
    counterexample_ok: bool,
    replay_ok: bool,
) -> list[dict[str, Any]]:
    """Issue claim-local CLV-01 verdicts separating plumbing from model causality."""
    verdicts: list[dict[str, Any]] = []
    verdicts.append(
        clv.record(
            "CLV-MOBENCH-SCHEMA-01",
            "engineering_replay",
            "MOBench property-profile schema, OrganismSpec hashes, and radar_value rules match upstream commit fa41f2d4.",
            "offline_fake_harness_no_gpu",
            "ENGINEERING_SUCCESS" if replay_ok else "REPLAY_MISMATCH",
            "preserve_and_reuse" if replay_ok else "repair_replay",
            {"mobench_commit": "fa41f2d4e749939ae92ed59095a4f724826cd78a", "deterministic_replay_ok": replay_ok},
        )
    )
    verdicts.append(
        clv.record(
            "CLV-MAM01-NONCOMP-01",
            "finite_teaching_set",
            "High arithmetic mean cannot rescue a failed custody/specificity floor under MAM-01.",
            "exact_rational_gate_check",
            "CONSTRUCTIVE_WITNESS_VERIFIED" if counterexample_ok else "CONSTRUCTIVE_WITNESS_FAILED",
            "preserve_and_reuse" if counterexample_ok else "repair_witness",
            {"counterexample_verified": counterexample_ok},
        )
    )
    verdicts.append(
        clv.record(
            "CLV-SEALED-FRESH-ROOTS-01",
            "custody_guard",
            "Fresh confirmation roots (64 roots, seed band 9202001..9202064) remain sealed and untouched.",
            "fresh_sealed_split",
            "SEALED_UNTOUCHED",
            "do_not_open_until_native_protocol_frozen",
            {"commitment_sha256": sealed_commitment["commitment_sha256"], "n_roots": sealed_commitment["n_roots"]},
        )
    )
    n_admitted = sum(1 for c in cell_scores if c["mam01_admission"]["admitted_offline_floors"])
    verdicts.append(
        clv.record(
            "CLV-EMPIRICAL-MODEL-CAUSALITY-01",
            "empirical_model_claim",
            "Empirical comparative ranking of Nanbeige/Basil/Qwen/Looped-Qwen checkpoints and observers.",
            "native_checkpoints_not_executed",
            "UNKNOWN_NO_NATIVE_MODEL_RUN",
            "run_native_npu_or_vramorama_pilot_on_dev_then_freeze_before_unsealing",
            {
                "offline_fake_cells_total": len(cell_scores),
                "offline_fake_cells_meeting_floors": n_admitted,
                "weights_loaded": False,
                "paid_compute_usd": 0.0,
            },
        )
    )
    return verdicts
