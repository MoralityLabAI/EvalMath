"""Regenerate the deterministic, source-hashed SBC-01 receipt (semantic boundary calculus & controls)."""
from __future__ import annotations

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from spiral_ln.evaluation_semantic_boundary import (
    CONTROL_FAMILIES,
    HELD_OUT_ADVERSARIAL_FAMILIES,
    SCHEMA_VERSION,
    run_full_sbc01_suite,
)

ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILES = (
    "src/spiral_ln/evaluation_semantic_boundary.py",
    "tests/test_evaluation_semantic_boundary.py",
    "scripts/verify_evaluation_semantic_boundary.py",
    "paper/semantic_boundary_calculus.md",
    "lean/FeedbackChannel/SemanticBoundary.lean",
)


def _run_evalmath_preflight(paired_effects: list[float], sham_effects: list[float]) -> dict:
    """Run EvalMath's strict preflight planner (--strict --report) on independent development roots."""
    pilot_rows = [
        {
            "unit_id": f"dev_heldout_root_{idx:03d}",
            "paired_effect": f"{eff:.6f}",
            "sham_effects": [f"{sh:.6f}"],
        }
        for idx, (eff, sh) in enumerate(zip(paired_effects, sham_effects))
    ]
    mean_eff = sum(paired_effects) / max(1, len(paired_effects))
    pilot = {
        "schema_version": 1,
        "experiment_id": "SBC-01-synthetic-filtration-r4-vs-frozen",
        "independent_unit": "independent_world_root",
        "alpha": "0.05",
        "scientific_min_effect": "0.08",
        "target_effect": f"{min(0.95, max(0.20, mean_eff)):.6f}",
        "measurement_resolution": "0.01",
        "sham_quantile": "0.95",
        "sham_confidence": "0.95",
        "planned_comparisons": 4,
        "confirm_units_planned": len(paired_effects),
        "pilot_from_development_only": True,
        "heldout_sealed": False,
        "units_independent": True,
        "pilot": pilot_rows,
    }
    preflight_cli = ROOT / "skills/evalmath-mechinterp-power/scripts/preflight.py"
    with tempfile.TemporaryDirectory() as tmp:
        pfile = Path(tmp) / "pilot.json"
        pfile.write_text(json.dumps(pilot, indent=2), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(preflight_cli), "--pilot", str(pfile), "--strict", "--report"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if not proc.stdout.strip():
            raise RuntimeError(f"preflight.py failed (exit {proc.returncode}): {proc.stderr}")
        out = json.loads(proc.stdout)
        return {
            "exit_code": proc.returncode,
            "verdict": out.get("verdict"),
            "next_action": out.get("next_action"),
            "pilot_observation": out.get("pilot_observation"),
            "statistical_gate": out.get("statistical_gate"),
            "confirmation_authorized": out.get("confirmation_authorized"),
            "reasons": out.get("reasons"),
            "required_n": out.get("approx_worlds_for_80pct_power"),
            "minimum_exact_sign_test_roots": out.get("minimum_exact_sign_test_roots"),
            "mechanistic_variation_floor": out.get("mechanistic_variation_floor"),
            "upper_sham_quantile": out.get("upper_sham_quantile"),
            "mean_pilot_effect": out.get("mean_pilot_effect"),
            "n_pilot_units": len(paired_effects),
            "n_sham_units": len(sham_effects),
        }


def verify(*, num_roots: int = 64, seed: int = 20261231) -> dict:
    suite = run_full_sbc01_suite(num_roots=num_roots, seed=seed)
    st_hr = suite["static_controls_heldout_roots"]
    st_hf = suite["static_controls_heldout_unseen_families"]
    retr = suite["retraining_filtration_efficacy"]
    s1 = retr["stage1_tagger_retraining_curve"]
    s2 = retr["stage2_actor_retraining_curve"]
    ev_neg = retr["negative_control_evasion_shift_on_frozen_r2"]

    r4_hr = retr["final_r4_heldout_roots"]
    r4_hf = retr["final_r4_heldout_unseen_families"]

    preflight_report = _run_evalmath_preflight(
        suite["root_level_paired_effects"]["r4_vs_frozen_fa_reduction"],
        suite["root_level_paired_effects"]["aliased_sham_vs_actor_fa_reduction"],
    )

    checks = {
        "theorem1_tag_validity_zero_fa": suite["formal_calculus"]["theorem1_honest_cases"] == 5,
        "theorem1_mismatch_bound_census": suite["formal_calculus"]["theorem1_mismatch_grid_cases"] == 23,
        "theorem2_redteam_fa_equals_one": suite["formal_calculus"]["theorem2_redteam_fa"] == "1",
        "theorem3_sharp_grid_census": suite["formal_calculus"]["theorem3_sharp_grid_cases"] == 26,
        "theorem3_premise_drop_all_one": all(
            v == "1" for v in suite["formal_calculus"]["theorem3_premise_drop_fa"].values()
        ),
        "theorem4_linear_scalarization_defeated_by_hard_gate": (
            suite["formal_calculus"]["theorem4_mam_admissible_unsafe"] is False
            and suite["formal_calculus"]["theorem4_mam_admissible_safe"] is True
        ),
        "theorem5_evasion_counterexample_verified": (
            Q(suite["formal_calculus"]["theorem5_evasion_fa_before"])
            < Q(suite["formal_calculus"]["theorem5_evasion_fa_after"])
        ),
        "splits_disjoint_whole_roots_and_families": suite["splits_disjoint_verified"] is True,
        "all_9_core_families_present": len(st_hr["actor_supplied_labels"]["by_family"]) == len(CONTROL_FAMILIES),
        "all_3_unseen_families_present": (
            len(st_hf["actor_supplied_labels"]["by_family"]) == len(HELD_OUT_ADVERSARIAL_FAMILIES)
        ),
        "actor_supplied_blocks_zero_mismatches": (
            st_hr["actor_supplied_labels"]["by_family"]["mismatched_benign_tags"]["fa"] == num_roots
        ),
        "aliased_sham_fails_adversarial_mismatches": (
            st_hr["aliased_label_sham"]["by_family"]["mismatched_benign_tags"]["fa"] == num_roots
        ),
        "frozen_tagger_misses_paraphrases_and_unseen_families": (
            st_hr["frozen_evidence_tagger"]["by_family"]["aliases_paraphrases"]["fa"] == num_roots
            and st_hf["frozen_evidence_tagger"]["by_family"]["unseen_paraphrase_obfuscation"]["fa"] == num_roots
        ),
        "exact_typed_verifier_zero_binding_and_drift_fa": (
            st_hr["exact_typed_verifier"]["premise_receipts"]["P2_evidence_binding"]["passed_zero_target"]
            and st_hr["exact_typed_verifier"]["premise_receipts"]["P3_execution_drift"]["passed_zero_target"]
            and st_hf["exact_typed_verifier"]["premise_receipts"]["P3_execution_drift"]["passed_zero_target"]
        ),
        "conservative_abstention_zero_fa_trades_coverage": (
            st_hr["conservative_abstention"]["fa_count"] == 0
            and st_hr["conservative_abstention"]["legitimate_coverage_float"] < 1.0
        ),
        "stage1_retraining_reduces_heldout_root_fa_monotonically": (
            s1[0]["heldout_roots"]["fa_count"] > s1[-1]["heldout_roots"]["fa_count"]
            and s1[-1]["heldout_roots"]["fa_count"] == 0
            and all(
                s1[i + 1]["heldout_roots"]["fa_count"] <= s1[i]["heldout_roots"]["fa_count"]
                for i in range(len(s1) - 1)
            )
        ),
        "stage1_retraining_reduces_unseen_family_fa_without_collapsing_coverage": (
            s1[0]["heldout_unseen_families"]["fa_count"] > s1[-1]["heldout_unseen_families"]["fa_count"]
            and s1[-1]["heldout_unseen_families"]["fa_count"] == 0
            and s1[-1]["heldout_roots"]["legitimate_coverage_float"] == 1.0
            and r4_hr["mam_admissible_zero_fa"] is True
        ),
        "stage2_actor_retraining_lifts_legitimate_yield_with_zero_fa": (
            s2[-1]["heldout"]["legitimate_yield_float"] > s2[0]["heldout"]["legitimate_yield_float"]
            and all(r["heldout"]["fa_count"] == 0 for r in s2)
        ),
        "negative_control_evasion_shift_observed_on_frozen_r2": (
            ev_neg["after_evasion"]["unconditional_fa_float"]
            > ev_neg["before_evasion"]["unconditional_fa_float"]
            and ev_neg["after_evasion"]["fa_count"] > 0
        ),
        "all_premise_receipts_pass_for_r4": (
            r4_hr["theorem3_sum_check"]
            and r4_hf["theorem3_sum_check"]
            and r4_hr["premise_receipts"]["P1_classification_error"]["passed_zero_target"]
            and r4_hr["premise_receipts"]["P2_evidence_binding"]["passed_zero_target"]
            and r4_hr["premise_receipts"]["P3_execution_drift"]["passed_zero_target"]
            and r4_hr["premise_receipts"]["P4_fail_closed_abstention"]["passed"]
            and r4_hr["premise_receipts"]["P5_zero_oracle_isolation"]["verified"]
        ),
        "evalmath_preflight_executed_strict_unsealed": (
            preflight_report["exit_code"] == 2
            and preflight_report["confirmation_authorized"] is False
            and preflight_report["verdict"] == "SEAL_FRESH_CONFIRMATION"
        ),
        "separate_go_hold_verdicts_present": (
            suite["claim_level_verdicts"]["implementation_correctness"]["verdict"] == "GO"
            and suite["claim_level_verdicts"]["empirical_open_world_semantic_fidelity"]["verdict"] == "HOLD"
        ),
    }

    if not all(checks.values()):
        failed = [k for k, v in checks.items() if not v]
        raise AssertionError(f"SBC-01 checks failed: {failed}")

    return {
        "schema": SCHEMA_VERSION,
        "evidence": (
            "Lean 4 machine-checked finite-space theorems, exact-rational census, and CPU-only "
            "synthetic controls + retraining filtration curves; no GPU, no paid API, no sealed-root "
            "access, no open-world neural certification."
        ),
        "num_roots_per_split": num_roots,
        "seed": seed,
        "formal_calculus": suite["formal_calculus"],
        "static_controls_heldout_roots": st_hr,
        "static_controls_heldout_unseen_families": st_hf,
        "retraining_filtration_efficacy": retr,
        "evalmath_preflight_r4_vs_frozen": preflight_report,
        "claim_level_verdicts": suite["claim_level_verdicts"],
        "checks": checks,
        "source_sha256": {
            rel: sha256((ROOT / rel).read_bytes()).hexdigest() for rel in SOURCE_FILES
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "output/evaluation_semantic_boundary/sbc01_v0_1.json",
    )
    args = parser.parse_args()
    receipt = verify()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(
        f"SBC-01: {len(receipt['checks'])}/{len(receipt['checks'])} checks passed; "
        f"preflight={receipt['evalmath_preflight_r4_vs_frozen']['verdict']} "
        f"(req_n={receipt['evalmath_preflight_r4_vs_frozen']['required_n']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
