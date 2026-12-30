"""EvalMath: post-run confirmation evaluator for preregistered, zero-refit cohorts.

Pure standard library. Strictly separated from preflight.py (pre-run development
power planning). Scores root-level paired contrasts with exact rational sign tests
and exact Holm-Bonferroni adjustment while reporting matched-sham diagnostics in a
separate section so a single-draw sham outlier stays visible without overwriting
the threshold for an unrelated comparison (such as candidate vs shared interface).

All provenance booleans are caller attestations, never machine-verified proofs of
independence, sealing, or transfer beyond the declared experimental regime.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from fractions import Fraction as F
from math import comb
from pathlib import Path
from statistics import stdev

INPUT_SCHEMA = "EvalMath/mechinterp-confirmation-input/v1"
REPORT_SCHEMA = "EvalMath/mechinterp-confirmation-report/v1"
REQUIRED_ATTESTATIONS = (
    "hypothesis_preregistered",
    "zero_refit_artifacts",
    "heldout_sealed",
    "units_independent",
    "exchangeable_pair_labels",
    "disjoint_from_development",
)
VALID_ROLES = ("primary_comparison", "control_comparison")
VALID_DIRECTIONS = ("greater", "less")


def _fraction(v: object, key: str, *, signed: bool = False) -> F:
    if isinstance(v, bool) or not isinstance(v, (str, int, F)):
        raise ValueError(f"{key}: use rational/decimal strings or ints")
    try:
        x = F(v)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"{key}: invalid rational value") from exc
    low = -1 if signed else 0
    if not low <= x <= 1:
        raise ValueError(f"{key}: outside range [{low}, 1]")
    return x


def _require_str(obj: dict, key: str) -> str:
    v = obj.get(key)
    if not isinstance(v, str) or not v.strip():
        raise ValueError(f"{key}: nonempty string required")
    return v


def _require_bool(obj: dict, key: str) -> bool:
    v = obj.get(key)
    if type(v) is not bool:
        raise ValueError(f"{key}: explicit boolean required")
    return v


def _positive_int(v: object, key: str, *, minimum: int = 1) -> int:
    if type(v) is not int or v < minimum:
        raise ValueError(f"{key}: integer >= {minimum} required")
    return v


def upper_quantile(shams: list[F], q: F = F(95, 100), confidence: F = F(95, 100)) -> tuple[F | None, int | None]:
    """Smallest order statistic with >=confidence coverage of population q-quantile."""
    n = len(shams)
    for k in range(1, n + 1):
        cdf = sum((F(comb(n, j)) * q**j * (1 - q) ** (n - j) for j in range(k)), F(0))
        if cdf >= confidence:
            return sorted(shams)[k - 1], k
    return None, None


def min_n_for_order_margin(q: F, confidence: F, *, drop_top: int = 1, max_n: int = 5000) -> int | None:
    """Smallest independent sample size where upper tolerance rank is <= n - drop_top."""
    for n in range(drop_top + 1, max_n + 1):
        target_k = n - drop_top
        cdf = sum((F(comb(n, j)) * q**j * (1 - q) ** (n - j) for j in range(target_k)), F(0))
        if cdf >= confidence:
            return n
    return None


def exact_sign_test(pos: int, neg: int, *, direction: str = "greater") -> tuple[F, F]:
    """Exact binomial sign-test (one_sided, two_sided) over nonzero paired units."""
    if direction not in VALID_DIRECTIONS:
        raise ValueError(f"invalid direction: {direction}")
    n_nz = pos + neg
    if n_nz == 0:
        return F(1), F(1)
    denom = 2**n_nz
    fav = pos if direction == "greater" else neg
    p_one = F(sum(comb(n_nz, j) for j in range(fav, n_nz + 1)), denom)
    k = min(pos, neg)
    p_two = F(min(denom, 2 * sum(comb(n_nz, j) for j in range(k + 1))), denom)
    return p_one, p_two


def holm_adjust(p_values: list[F], *, family_size: int | None = None) -> list[F]:
    """Exact Holm-Bonferroni step-down adjustment, padded conservatively to family_size."""
    if not p_values:
        raise ValueError("at least one p-value required")
    m = len(p_values) if family_size is None else _positive_int(family_size, "planned_comparisons", minimum=len(p_values))
    order = sorted(range(len(p_values)), key=lambda i: (p_values[i], i))
    out = [F(0)] * len(p_values)
    running = F(0)
    for j, idx in enumerate(order):
        running = min(F(1), max(running, (m - j) * p_values[idx]))
        out[idx] = running
    return out


def _quantile_sorted(vals: list[float], q: float) -> float:
    pos = q * (len(vals) - 1)
    i = int(pos)
    return vals[i] + (vals[min(i + 1, len(vals) - 1)] - vals[i]) * (pos - i)


def bootstrap_mean_ci(values: list[float], alpha: float, *, seed: int, resamples: int) -> list[float] | None:
    if len(values) < 2:
        return None
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n for _ in range(resamples))
    half = alpha / 2.0
    return [_quantile_sorted(means, half), _quantile_sorted(means, 1.0 - half)]


def _median_exact(vals: list[F]) -> F:
    s = sorted(vals)
    n = len(s)
    mid = n // 2
    return s[mid] if n % 2 else (s[mid - 1] + s[mid]) / 2


def _summarize_sham_panel(panel: dict, valid_contrast_ids: set[str]) -> dict:
    panel_id = _require_str(panel, "panel_id")
    q = _fraction(panel.get("sham_quantile", "0.95"), f"{panel_id}.sham_quantile")
    conf = _fraction(panel.get("sham_confidence", "0.95"), f"{panel_id}.sham_confidence")
    if not (0 < q < 1 and 0 < conf < 1):
        raise ValueError(f"{panel_id}: sham_quantile and sham_confidence must lie strictly in (0, 1)")
    source = _require_str(panel, "sham_source")
    ref = panel.get("paired_contrast_ref")
    if ref is not None:
        if not isinstance(ref, str) or ref not in valid_contrast_ids:
            raise ValueError(f"{panel_id}: paired_contrast_ref must name a declared contrast_id")
    rows = panel.get("units")
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{panel_id}: nonempty units list required")

    seen: set[str] = set()
    unit_entries: list[tuple[str, F, int]] = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(f"{panel_id}: each unit must be a JSON object")
        uid = _require_str(row, "unit_id")
        if uid in seen:
            raise ValueError(f"{panel_id}: duplicate unit_id {uid}")
        seen.add(uid)
        raw_shams = row.get("sham_effects")
        if not isinstance(raw_shams, list) or not raw_shams:
            raise ValueError(f"{panel_id}: matched sham_effects required per independent unit")
        worst = max(abs(_fraction(z, f"{panel_id}.{uid}.sham_effects", signed=True)) for z in raw_shams)
        unit_entries.append((uid, worst, len(raw_shams)))

    unit_maxes = [w for _, w, _ in unit_entries]
    desc = sorted(unit_entries, key=lambda x: (-x[1], x[0]))
    obs_max = desc[0][1]
    max_ids = sorted(uid for uid, w, _ in unit_entries if w == obs_max)
    second_max = desc[1][1] if len(desc) >= 2 else None
    second_ids = sorted(uid for uid, w, _ in unit_entries if second_max is not None and w == second_max)
    floor, rank = upper_quantile(unit_maxes, q, conf)
    n = len(unit_maxes)
    is_sample_max = rank == n if rank is not None else None
    outlier_flag = bool(
        second_max is not None and obs_max > 0 and (second_max == 0 or obs_max >= 2 * second_max)
    )
    if floor is None:
        status = "SHAM_QUANTILE_UNCALIBRATED"
    elif outlier_flag:
        status = "CALIBRATED_SHAM_OUTLIER_FLAGGED"
    else:
        status = "CALIBRATED_SHAM_CLEAN"

    return {
        "panel_id": panel_id,
        "sham_source": source,
        "paired_contrast_ref": ref,
        "paired_contrast_ref_note": (
            "Informational reference only; sham diagnostics never overwrite any contrast threshold."
            if ref is not None
            else None
        ),
        "status": status,
        "n_units": n,
        "n_nonzero_units": sum(1 for w in unit_maxes if w > 0),
        "sham_quantile": float(q),
        "sham_confidence": float(conf),
        "observed_max": float(obs_max),
        "observed_max_exact": str(obs_max),
        "max_unit_ids": max_ids,
        "second_max": float(second_max) if second_max is not None else None,
        "second_max_unit_ids": second_ids,
        "median_unit_max": float(_median_exact(unit_maxes)),
        "mean_unit_max": float(sum(unit_maxes, F(0)) / n),
        "upper_tolerance_bound": float(floor) if floor is not None else None,
        "upper_tolerance_bound_exact": str(floor) if floor is not None else None,
        "order_statistic_rank": rank,
        "order_statistic_from_top": (n - rank) if rank is not None else None,
        "order_statistic_is_sample_max": is_sample_max,
        "min_n_for_dropping_one_outlier": min_n_for_order_margin(q, conf, drop_top=1),
        "outlier_concentration_flag": outlier_flag,
        "top_units": [
            {"unit_id": uid, "worst_sham_abs": float(w), "worst_sham_abs_exact": str(w), "n_draws": nd}
            for uid, w, nd in desc[:5]
        ],
    }


def evaluate_confirmation(spec: dict) -> dict:
    """Evaluate a preregistered, zero-refit post-run confirmation manifest."""
    if not isinstance(spec, dict):
        raise ValueError("confirmation manifest must be a JSON object")
    if spec.get("schema_version") != 1:
        raise ValueError("schema_version must be 1")
    if spec.get("evaluation_phase") != "post_run_confirmation":
        raise ValueError("evaluation_phase must be 'post_run_confirmation' (use preflight.py for pre-run planning)")
    if spec.get("schema") not in (None, INPUT_SCHEMA):
        raise ValueError(f"schema must be {INPUT_SCHEMA}")

    exp_id = _require_str(spec, "experiment_id")
    indep_unit = _require_str(spec, "independent_unit")
    default_alpha = _fraction(spec.get("alpha"), "alpha")
    if not 0 < default_alpha < 1:
        raise ValueError("alpha must lie strictly in (0, 1)")
    boot_seed = _positive_int(spec.get("bootstrap_seed", 20261222), "bootstrap_seed", minimum=0)
    boot_resamples = _positive_int(spec.get("bootstrap_resamples", 4096), "bootstrap_resamples", minimum=1)

    attestations = {k: _require_bool(spec, k) for k in REQUIRED_ATTESTATIONS}
    prereg_ref = spec.get("preregistration_ref")
    if prereg_ref is not None and (not isinstance(prereg_ref, str) or not prereg_ref.strip()):
        raise ValueError("preregistration_ref must be a nonempty string when provided")

    provenance_blockers = [k for k, ok in attestations.items() if not ok]
    if attestations["hypothesis_preregistered"] and not prereg_ref:
        provenance_blockers.append("preregistration_ref_missing")
    provenance_ok = not provenance_blockers

    raw_contrasts = spec.get("contrasts")
    if not isinstance(raw_contrasts, list) or not raw_contrasts:
        raise ValueError("nonempty contrasts list required")
    planned_comparisons = _positive_int(
        spec.get("planned_comparisons", len(raw_contrasts)),
        "planned_comparisons",
        minimum=len(raw_contrasts),
    )

    parsed: list[dict] = []
    seen_cids: set[str] = set()
    for item in raw_contrasts:
        if not isinstance(item, dict):
            raise ValueError("each contrast must be a JSON object")
        cid = _require_str(item, "contrast_id")
        if cid in seen_cids:
            raise ValueError(f"duplicate contrast_id: {cid}")
        seen_cids.add(cid)
        role = item.get("role", "primary_comparison")
        if role not in VALID_ROLES:
            raise ValueError(f"{cid}: role must be one of {VALID_ROLES}")
        direction = item.get("direction", "greater")
        if direction not in VALID_DIRECTIONS:
            raise ValueError(f"{cid}: direction must be one of {VALID_DIRECTIONS}")
        min_gain = _fraction(item.get("minimum_gain"), f"{cid}.minimum_gain")
        c_alpha = default_alpha if "alpha" not in item else _fraction(item["alpha"], f"{cid}.alpha")
        if not 0 < c_alpha < 1:
            raise ValueError(f"{cid}.alpha must lie strictly in (0, 1)")
        rows = item.get("units")
        if not isinstance(rows, list) or not rows:
            raise ValueError(f"{cid}: nonempty units list required")
        seen_uids: set[str] = set()
        effects: list[F] = []
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError(f"{cid}: each unit must be a JSON object")
            uid = _require_str(row, "unit_id")
            if uid in seen_uids:
                raise ValueError(f"{cid}: duplicate unit_id {uid}")
            seen_uids.add(uid)
            effects.append(_fraction(row.get("paired_effect"), f"{cid}.{uid}.paired_effect", signed=True))

        pos = sum(1 for e in effects if e > 0)
        neg = sum(1 for e in effects if e < 0)
        ties = len(effects) - pos - neg
        p_one, p_two = exact_sign_test(pos, neg, direction=direction)
        parsed.append({
            "contrast_id": cid,
            "role": role,
            "direction": direction,
            "minimum_gain": min_gain,
            "alpha": c_alpha,
            "effects": effects,
            "pos": pos,
            "neg": neg,
            "ties": ties,
            "p_one": p_one,
            "p_two": p_two,
        })

    p_holm_list = holm_adjust([p["p_one"] for p in parsed], family_size=planned_comparisons)

    contrast_reports: list[dict] = []
    failed_contrasts: list[str] = []
    for idx, p in enumerate(parsed):
        effects = p["effects"]
        n = len(effects)
        mean_e = sum(effects, F(0)) / n
        efloats = [float(x) for x in effects]
        sd = stdev(efloats) if n >= 2 else None
        p_holm = p_holm_list[idx]
        min_gain = p["minimum_gain"]
        gain_ok = (mean_e >= min_gain) if p["direction"] == "greater" else (mean_e <= -min_gain)
        sig_ok = p_holm <= p["alpha"]
        passed = bool(provenance_ok and gain_ok and sig_ok)
        if not provenance_ok:
            status = "BLOCKED_PROVENANCE"
        elif gain_ok and sig_ok:
            status = "PASSED_REGISTERED_CONTRAST"
        else:
            status = "FAILED_REGISTERED_CONTRAST"
            failed_contrasts.append(p["contrast_id"])
        failure_reasons = []
        if not gain_ok:
            failure_reasons.append("mean_below_registered_minimum_gain")
        if not sig_ok:
            failure_reasons.append("holm_sign_test_not_significant")

        ci = bootstrap_mean_ci(
            efloats,
            float(p["alpha"]),
            seed=boot_seed + idx,
            resamples=boot_resamples,
        )
        contrast_reports.append({
            "contrast_id": p["contrast_id"],
            "role": p["role"],
            "direction": p["direction"],
            "status": status,
            "passed": passed,
            "failure_reasons": failure_reasons,
            "n_units": n,
            "mean_paired_effect": float(mean_e),
            "mean_paired_effect_exact": str(mean_e),
            "median_paired_effect": float(_median_exact(effects)),
            "unit_sigma": sd,
            "min_paired_effect": float(min(effects)),
            "max_paired_effect": float(max(effects)),
            "pos": p["pos"],
            "neg": p["neg"],
            "ties": p["ties"],
            "registered_minimum_gain": float(min_gain),
            "registered_minimum_gain_exact": str(min_gain),
            "alpha": float(p["alpha"]),
            "p_one_sided_raw": float(p["p_one"]),
            "p_one_sided_raw_exact": str(p["p_one"]),
            "p_two_sided_raw": float(p["p_two"]),
            "p_one_sided_holm": float(p_holm),
            "p_one_sided_holm_exact": str(p_holm),
            "bootstrap_ci": ci,
            "bootstrap_confidence_level": float(1 - p["alpha"]),
            "bootstrap_resamples": boot_resamples,
            "sham_threshold_applied": False,
        })

    raw_sham_panels = spec.get("sham_diagnostics", [])
    if not isinstance(raw_sham_panels, list):
        raise ValueError("sham_diagnostics must be a list when provided")
    sham_reports = [_summarize_sham_panel(panel, seen_cids) for panel in raw_sham_panels]
    seen_pids = [s["panel_id"] for s in sham_reports]
    if len(set(seen_pids)) != len(seen_pids):
        raise ValueError("duplicate sham panel_id")

    n_passed = sum(1 for c in contrast_reports if c["passed"])
    if not provenance_ok:
        verdict = "AUDIT_PROVENANCE"
    elif failed_contrasts:
        verdict = "REGISTERED_CONTRAST_FAILED"
    else:
        verdict = "CONFIRMED_REGISTERED_CONTRASTS"

    return {
        "schema": REPORT_SCHEMA,
        "evaluation_phase": "post_run_confirmation",
        "power_planning_applied": False,
        "experiment_id": exp_id,
        "independent_unit": indep_unit,
        "preregistration_ref": prereg_ref,
        "frozen_artifact_refs": spec.get("frozen_artifact_refs"),
        "verdict": verdict,
        "provenance_status": "VERIFIED_ATTESTATIONS" if provenance_ok else "BLOCKED_PROVENANCE",
        "provenance_blockers": provenance_blockers,
        "attestations": attestations,
        "planned_comparisons": planned_comparisons,
        "default_alpha": float(default_alpha),
        "contrasts_summary": {
            "n_total": len(contrast_reports),
            "n_passed": n_passed,
            "all_passed": n_passed == len(contrast_reports),
            "failed_contrasts": failed_contrasts,
        },
        "contrasts": contrast_reports,
        "sham_diagnostics": sham_reports,
        "sham_outlier_warning": any(s["outlier_concentration_flag"] for s in sham_reports),
        "limits": (
            "Attested post-run confirmation for the declared population and registered contrasts only. "
            "No pre-run target-minus-floor power gate is applied here (use preflight.py before running). "
            "Sham diagnostics are reported separately and remain fully visible without overwriting "
            "unrelated contrast thresholds. Provenance booleans are caller attestations, not machine-"
            "verified proofs of independence, sealing, or transfer beyond the tested regime."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--out", type=Path)
    p.add_argument("--strict", action="store_true", help="exit 2 unless verdict is CONFIRMED_REGISTERED_CONTRASTS")
    a = p.parse_args(argv)
    raw = a.manifest.read_bytes()
    result = evaluate_confirmation(json.loads(raw.decode("utf-8")))
    result["manifest_sha256"] = hashlib.sha256(raw).hexdigest()
    serialized = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(serialized, encoding="utf-8")
    else:
        print(serialized, end="")
    return 2 if a.strict and result["verdict"] != "CONFIRMED_REGISTERED_CONTRASTS" else 0


if __name__ == "__main__":
    raise SystemExit(main())
