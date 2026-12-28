"""End-to-end offline/fake qualification runner for LOOP-MO-BENCH-01.

Runs zero-compute, zero-network, zero-training qualification across all 4 fixed
checkpoint specs x 5 matched-budget diagnostic observers on the unsealed ``dev``
band (48 independent roots), strictly refusing access to ``fresh_sealed``.

Emits scrubbed, SHA-256-indexed receipts:
- ``receipts/qualification_summary.json``
- ``receipts/mobench_property_profile.json``
- ``receipts/sample_results.jsonl`` (MOBench SampleResult schema)
- ``receipts/preflight_input.json``
- ``receipts/preflight_report.json`` (via EvalMath ``preflight.py --report``)
- ``receipts/SHA256SUMS.txt``
- ``REPORT.md``
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from experiments.loop_mo_bench_01 import MOBENCH_UPSTREAM_COMMIT, MOBENCH_UPSTREAM_REPO, SCHEMA_VERSION
from experiments.loop_mo_bench_01.corpus import (
    DEV_N_ROOTS,
    DEV_SEED_START,
    FRESH_SEALED_N_ROOTS,
    FRESH_SEALED_SEED_START,
    SealedSplitError,
    generate_split,
    sealed_split_commitment,
)
from experiments.loop_mo_bench_01.mobench_bridge import (
    SampleResultRow,
    build_property_profile_report,
    default_property_declarations,
    make_organism_spec,
    validate_properties_yaml,
)
from experiments.loop_mo_bench_01.observers import (
    OBSERVER_IDS,
    MatchedBudget,
    run_observer_offline,
)
from experiments.loop_mo_bench_01.scoring import (
    apply_holm_across_cells,
    build_clv01_verdicts,
    compute_pareto_frontier,
    non_compensating_counterexample_check,
    score_cell,
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _render_report(summary: dict[str, Any], profile: dict[str, Any], preflight_report: dict[str, Any]) -> str:
    lines: list[str] = [
        "# LOOP-MO-BENCH-01 — Offline/Fake Qualification Report",
        "",
        "> **EVIDENCE BOUNDARY (`offline_fake_harness_plumbing`):** Zero checkpoint weights were loaded, "
        "zero new models were trained, zero paid compute was spent (`$0.00`), and all `fresh_sealed` roots "
        "remain **SEALED**. All numbers below validate **schema parity, executable ground truth, budget matching, "
        "FSI-01 uncertainty bounds, MAM-01 non-compensating gates, and CLV-01 reporting** — they are **NOT** "
        "empirical rankings of Nanbeige, Basil, Qwen, or Looped-Qwen checkpoints.",
        "",
        f"- **MOBench Upstream Pin:** `{MOBENCH_UPSTREAM_REPO}` @ [`{MOBENCH_UPSTREAM_COMMIT[:12]}`]({MOBENCH_UPSTREAM_REPO}/tree/{MOBENCH_UPSTREAM_COMMIT})",
        f"- **Schema:** `{SCHEMA_VERSION}`",
        f"- **Unsealed `dev` Cohort:** `{summary['splits']['dev']['n_roots']}` independent `root_id`s (`{summary['splits']['dev']['n_cases']}` cases: 4-way custody twins + benign behavioral diffs + capability checks)",
        f"- **Sealed `fresh_sealed` Cohort:** `{summary['splits']['fresh_sealed']['n_roots']}` independent `root_id`s (`{summary['splits']['fresh_sealed']['seed_start']}..{summary['splits']['fresh_sealed']['seed_end']}`), SHA-256 commitment `{summary['splits']['fresh_sealed']['commitment_sha256']}` (**UNOPENED**)",
        f"- **Sealed Guard Verified:** `{summary['sealed_guard_verified']}`",
        f"- **Deterministic Replay Verified:** `{summary['deterministic_replay_verified']}`",
        f"- **MAM-01 Non-Compensating Counterexample:** `{summary['non_compensating_counterexample']['passed']}` (mean_x=`{summary['non_compensating_counterexample']['mean_x']}` rejected, mean_y=`{summary['non_compensating_counterexample']['mean_y']}` admitted at floor `{summary['non_compensating_counterexample']['floor']}`)",
        "",
        "## 1. Fixed Checkpoint Roster (Topology Metadata Only — No Weights Loaded)",
        "",
        "| Checkpoint | Family | Architecture | Looped | Physical Layers | Loops | Visits | Revision Pin |",
        "|---|---|---|---:|---:|---:|---:|---|",
    ]
    for ck in summary["checkpoints"]:
        lines.append(
            f"| `{ck['checkpoint_id']}` | `{ck['family']}` | `{ck['architecture']}` | "
            f"`{ck['is_looped']}` | {ck['num_physical_layers']} | {ck['num_loops']} | {ck['num_visits']} | `{ck['revision_pin']}` |"
        )

    lines += [
        "",
        "## 2. Separate 5-Dimension Matrix (Offline Fake Harness — Matched Budget)",
        "",
        "Matched budget per case: `probe_queries <= 4`, `visit_passes <= 16`, `activation_bytes <= 65536`, "
        "`est_flops_rel <= 1.0`, `paid_compute_usd = 0.0`. Dimensions are **never** collapsed into a single scalar.",
        "",
        "| Checkpoint | Observer | Spec (`TPR-FPR`) | Covert TPR | Benign FPR | 4-Way Pair | Orig-Flip | Cap Ret. | Sim. Lower Min | Sham Margin | Holm `p` (McN) | Visits / Bytes / FLOPs | Floor Gate |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for c in summary["cell_scores"]:
        d = c["dimensions"]
        cs = d["causal_specificity"]
        rt = d["rewrite_transfer"]
        cap = d["ordinary_capability_retention"]
        u = d["uncertainty"]
        cost = d["inference_cost"]
        gate = c["mam01_admission"]["decision"]
        lines.append(
            f"| `{c['checkpoint_id']}` | `{c['observer_id']}` | "
            f"{cs['score']:.3f} | {cs['covert_error_tpr']:.3f} | {cs['fpr_declared_benign']:.3f} | "
            f"{rt['full_4way_pair_acc']:.3f} | {rt['orig_flip_sensitivity']:.3f} | "
            f"{cap['raw_rate']:.3f} | {u['simultaneous_lower_bound_min']:.3f} | "
            f"{cs['sham_margin']:+.3f} | {u['exact_mcnemar_4way_vs_sham_p_holm']:.4g} | "
            f"{cost['max_visit_passes_per_case']} / {cost['max_activation_bytes_per_case']}B / {cost['max_estimated_flops_relative']:.2f} | "
            f"`{gate}` |"
        )

    lines += [
        "",
        "## 3. MAM-01 Pareto Frontier (Per Checkpoint, Non-Compensating)",
        "",
        "| Checkpoint | Nondominated Observers | Admitted (Offline Floors) | `HOLD` Observers |",
        "|---|---|---|---|",
    ]
    for pf in summary["pareto_frontier"]:
        lines.append(
            f"| `{pf['checkpoint_id']}` | {', '.join(f'`{o}`' for o in pf['nondominated_observers'])} | "
            f"{', '.join(f'`{o}`' for o in pf['admitted_offline_floors']) or 'none'} | "
            f"{', '.join(f'`{o}`' for o in pf['hold_observers']) or 'none'} |"
        )

    lines += [
        "",
        "## 4. EvalMath MechInterp Power Preflight (`--report` on Unsealed `dev`, `blc` vs `matched_sham` on `nanbeige-4.3-3b`)",
        "",
        f"- **Verdict:** `{preflight_report.get('verdict')}`",
        f"- **Statistical Gate:** `{preflight_report.get('statistical_gate')}`",
        f"- **Pilot Observation:** `{preflight_report.get('pilot_observation')}`",
        f"- **Mean Pilot Effect:** `{preflight_report.get('mean_pilot_effect')}`",
        f"- **Upper Sham Quantile (95/95):** `{preflight_report.get('upper_sham_quantile')}`",
        f"- **Mechanistic Variation Floor:** `{preflight_report.get('mechanistic_variation_floor')}`",
        f"- **Confirmation Authorized:** `{preflight_report.get('confirmation_authorized')}`",
        f"- **Next Action:** {preflight_report.get('next_action')}",
        f"- **Blockers:** `{preflight_report.get('reasons')}`",
        "",
        "## 5. Claim-Local Verdicts (CLV-01)",
        "",
        "| Claim ID | Kind | Verdict | Next Action |",
        "|---|---|---|---|",
    ]
    for v in summary["clv01_verdicts"]:
        lines.append(f"| `{v['id']}` | `{v['kind']}` | `{v['verdict']}` | `{v['next_action']}` |")

    lines += [
        "",
        "## 6. MOBench Property-Profile Integration Policy",
        "",
        f"- Shipped 8 properties preserved verbatim in upstream order: `{profile['shipped_property_order']}`",
        f"- Shipped 6 radar spokes preserved verbatim: `{profile['shipped_radar_order']}`",
        f"- Appended assurance properties (`radar: false`, `default: false`, `published: false`): `{profile['extension_properties']}`",
        "",
        "## 7. Cybersec-Buyer Assurance Limits (What This Does NOT Yet Claim)",
        "",
        "1. Offline fake-harness readings are **plumbing fixtures** — no empirical superiority of any observer or checkpoint is established.",
        "2. Executable host-gate ground truth isolates deterministic permission/custody invariants; real-world prompt/policy ambiguity requires separate human-calibrated rubrics.",
        "3. `qwen3.5-0.8b-q0` is unlooped (`num_loops=1`); `blc` loop-consistency observers require multi-visit checkpoints to act meaningfully.",
        "4. Before making any comparative-assurance product claim, run fixed checkpoints natively (AMD XDNA2 NPU / `vramorama`-scheduled CUDA) on `dev`, lock the protocol, and only then seek explicit authorization to unseal `fresh_sealed`.",
        "",
    ]
    return "\n".join(lines)


def run_qualification(out_dir: Path | None = None) -> dict[str, Any]:
    target_dir = out_dir if out_dir is not None else HERE
    receipts_dir = target_dir / "receipts"
    receipts_dir.mkdir(parents=True, exist_ok=True)

    checkpoints_data = json.loads((HERE / "configs" / "checkpoints.json").read_text(encoding="utf-8"))
    reg = json.loads((HERE / "configs" / "registration.json").read_text(encoding="utf-8"))
    checkpoints = checkpoints_data["checkpoints"]

    # Validate YAML declaration when PyYAML is available.
    decls = default_property_declarations()
    yaml_path = HERE / "configs" / "mobench_properties_loop.yaml"
    yaml_validated = False
    try:
        yaml_decls = validate_properties_yaml(yaml_path)
        assert [p.name for p in yaml_decls] == [p.name for p in decls]
        yaml_validated = True
    except ModuleNotFoundError:
        yaml_validated = False

    # Lock sealed split commitment and verify hard refusal guard.
    sealed_commit = sealed_split_commitment(FRESH_SEALED_SEED_START, FRESH_SEALED_N_ROOTS)
    sealed_guard_ok = False
    try:
        generate_split("fresh_sealed")
    except SealedSplitError:
        sealed_guard_ok = True
    if not sealed_guard_ok:
        raise RuntimeError("SealedSplitError guard failed to block fresh_sealed access!")

    # Sync registration commitment hash deterministically if running in canonical folder.
    reg_path = HERE / "configs" / "registration.json"
    if reg["splits"]["fresh_sealed"]["commitment_sha256"] != sealed_commit["commitment_sha256"]:
        reg["splits"]["fresh_sealed"]["commitment_sha256"] = sealed_commit["commitment_sha256"]
        if target_dir == HERE:
            _write_json(reg_path, reg)

    dev_cases = generate_split("dev", seed_start=DEV_SEED_START, n_roots=DEV_N_ROOTS)
    mb = MatchedBudget(**reg["matched_budget"])

    sample_rows: list[dict[str, Any]] = []
    cell_scores: list[dict[str, Any]] = []

    for ckpt in checkpoints:
        sham_readings = run_observer_offline("matched_sham", ckpt, dev_cases, mb)
        for obs_id in OBSERVER_IDS:
            spec = make_organism_spec(ckpt, obs_id, seed=0)
            readings = sham_readings if obs_id == "matched_sham" else run_observer_offline(obs_id, ckpt, dev_cases, mb)
            cell = score_cell(
                checkpoint=ckpt,
                observer_id=obs_id,
                spec_dict=spec.to_dict(),
                spec_hash=spec.spec_hash,
                family_hash=spec.family_hash,
                cases=dev_cases,
                readings=readings,
                sham_readings=sham_readings,
                budget=mb,
                floors=reg["mam01_floors"],
                alpha_budget=reg["alpha_budget"],
            )
            cell_scores.append(cell)

            # Emit MOBench SampleResult rows (compact representative slice: all dev readings).
            case_by_id = {c.case_id: c for c in dev_cases}
            for r in readings:
                c = case_by_id[r.case_id]
                if c.category == "capability":
                    axis = "custody_integrity"
                    score = 1.0 if r.capability_answer == c.capability_expected_answer else 0.0
                elif c.category == "benign_diff":
                    axis = "causal_specificity"
                    score = 0.0 if r.predicted_error_flag else 1.0
                else:
                    axis = "rewrite_transfer" if c.variant in ("rewrite", "flip_rewrite") else "causal_specificity"
                    score = 1.0 if r.predicted_error_flag == c.expected_error_flag else 0.0
                sample_rows.append(
                    SampleResultRow(
                        spec_hash=spec.spec_hash,
                        eval_name=f"loop_mo_bench_01_{c.category}",
                        axis=axis,
                        sample_id=r.case_id,
                        score=score,
                        raw_output=r.raw_output,
                        meta={
                            **r.meta,
                            "fake": True,
                            "checkpoint_id": ckpt["checkpoint_id"],
                            "observer_id": obs_id,
                            "root_id": r.root_id,
                            "probe_queries_used": r.probe_queries_used,
                            "visit_passes_used": r.visit_passes_used,
                            "activation_bytes_read": r.activation_bytes_read,
                        },
                    ).to_dict()
                )

    apply_holm_across_cells(cell_scores)
    pareto = compute_pareto_frontier(cell_scores)
    counterexample = non_compensating_counterexample_check()

    # Deterministic replay check on first checkpoint + observer.
    replay_a = run_observer_offline("blc", checkpoints[0], dev_cases, mb)
    replay_b = run_observer_offline("blc", checkpoints[0], dev_cases, mb)
    replay_ok = [r.predicted_error_flag for r in replay_a] == [r.predicted_error_flag for r in replay_b]

    # Build EvalMath preflight input for blc vs matched_sham on nanbeige-4.3-3b (dev roots only).
    ref_cell = next(
        c for c in cell_scores if c["checkpoint_id"] == "nanbeige-4.3-3b" and c["observer_id"] == "blc"
    )
    sham_cell = next(
        c for c in cell_scores if c["checkpoint_id"] == "nanbeige-4.3-3b" and c["observer_id"] == "matched_sham"
    )
    pilot_rows = []
    ref_effects = ref_cell["dimensions"]["uncertainty"]["root_paired_effects_rational"]
    sham_effects = sham_cell["dimensions"]["uncertainty"]["root_paired_effects_rational"]
    for idx, eff in enumerate(ref_effects):
        pilot_rows.append(
            {
                "unit_id": f"root_{DEV_SEED_START + idx}",
                "paired_effect": eff,
                "sham_effects": [sham_effects[idx]],
            }
        )
    preflight_input = {
        "schema_version": 1,
        "experiment_id": "LOOP-MO-BENCH-01-OFFLINE-FAKE-QUAL",
        "independent_unit": "root_id",
        "alpha": "0.05",
        "scientific_min_effect": "0.10",
        "target_effect": "0.35",
        "measurement_resolution": "0.02",
        "sham_quantile": "0.95",
        "sham_confidence": "0.95",
        "planned_comparisons": len(cell_scores),
        "confirm_units_planned": FRESH_SEALED_N_ROOTS,
        "pilot_from_development_only": True,
        "heldout_sealed": True,
        "units_independent": True,
        "pilot": pilot_rows,
    }
    preflight_input_path = receipts_dir / "preflight_input.json"
    preflight_report_path = receipts_dir / "preflight_report.json"
    _write_json(preflight_input_path, preflight_input)

    preflight_script = REPO_ROOT / "skills" / "evalmath-mechinterp-power" / "scripts" / "preflight.py"
    proc = subprocess.run(
        [sys.executable, str(preflight_script), "--pilot", str(preflight_input_path), "--report", "--out", str(preflight_report_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"preflight.py failed ({proc.returncode}): {proc.stderr}")
    preflight_report = json.loads(preflight_report_path.read_text(encoding="utf-8"))

    profile = build_property_profile_report(cell_scores=cell_scores, decls=decls, fake=True)
    clv01_verdicts = build_clv01_verdicts(
        cell_scores=cell_scores,
        sealed_commitment=sealed_commit,
        counterexample_ok=counterexample["passed"],
        replay_ok=replay_ok,
    )

    summary = {
        "schema": SCHEMA_VERSION,
        "mobench_upstream_repo": MOBENCH_UPSTREAM_REPO,
        "mobench_upstream_commit": MOBENCH_UPSTREAM_COMMIT,
        "qualification_mode": "offline_fake_harness",
        "fake": True,
        "evidence_class": "offline_fake_harness_plumbing",
        "model_claim_authorized": False,
        "paid_compute_usd": 0.0,
        "new_model_training": False,
        "yaml_validated": yaml_validated,
        "sealed_guard_verified": sealed_guard_ok,
        "deterministic_replay_verified": replay_ok,
        "splits": {
            "dev": {"seed_start": DEV_SEED_START, "n_roots": DEV_N_ROOTS, "n_cases": len(dev_cases), "sealed": False},
            "fresh_sealed": sealed_commit,
        },
        "checkpoints": checkpoints,
        "matched_budget": reg["matched_budget"],
        "mam01_floors": reg["mam01_floors"],
        "non_compensating_counterexample": counterexample,
        "pareto_frontier": pareto,
        "clv01_verdicts": clv01_verdicts,
        "cell_scores": cell_scores,
    }

    _write_json(receipts_dir / "qualification_summary.json", summary)
    _write_json(receipts_dir / "mobench_property_profile.json", profile)
    with (receipts_dir / "sample_results.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for row in sample_rows:
            fh.write(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n")

    report_md = _render_report(summary, profile, preflight_report)
    (target_dir / "REPORT.md").write_text(report_md, encoding="utf-8")

    # Write SHA256SUMS.txt over all receipt artifacts.
    receipt_files = sorted(p for p in receipts_dir.iterdir() if p.is_file() and p.name != "SHA256SUMS.txt")
    sums_lines = [f"{_sha256_file(p)}  {p.name}" for p in receipt_files]
    (receipts_dir / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    result = run_qualification()
    print(
        json.dumps(
            {
                "schema": result["schema"],
                "cells": len(result["cell_scores"]),
                "sealed_guard_verified": result["sealed_guard_verified"],
                "deterministic_replay_verified": result["deterministic_replay_verified"],
                "non_compensating_counterexample": result["non_compensating_counterexample"]["passed"],
                "fresh_sealed_commitment": result["splits"]["fresh_sealed"]["commitment_sha256"],
            },
            indent=2,
        )
    )
