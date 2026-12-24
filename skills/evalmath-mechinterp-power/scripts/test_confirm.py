"""Tests for post-run confirmation evaluator separated from pre-run preflight."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

SCRIPT = Path(__file__).with_name("confirm.py")
spec = importlib.util.spec_from_file_location("evalmath_mechinterp_confirm", SCRIPT)
cf = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(cf)


def make_manifest(
    *,
    shared_effects=None,
    control_effects=None,
    shams=None,
    planned_comparisons=2,
    zero_refit=True,
    prereg_ref="commit:deadbeef",
):
    shared_effects = shared_effects if shared_effects is not None else ["1/2"] * 44 + ["-1/32"] * 8 + ["0"] * 12
    control_effects = control_effects if control_effects is not None else ["1"] * 64
    shams = shams if shams is not None else [["0", "0", "0", "0"]] * 63 + [["0", "22/32", "0", "7/32"]]
    return {
        "schema": cf.INPUT_SCHEMA,
        "schema_version": 1,
        "evaluation_phase": "post_run_confirmation",
        "experiment_id": "TEST-CONFIRM",
        "independent_unit": "trained model root",
        "alpha": "0.05",
        "planned_comparisons": planned_comparisons,
        "hypothesis_preregistered": True,
        "zero_refit_artifacts": zero_refit,
        "heldout_sealed": True,
        "units_independent": True,
        "exchangeable_pair_labels": True,
        "disjoint_from_development": True,
        "preregistration_ref": prereg_ref,
        "bootstrap_resamples": 256,
        "bootstrap_seed": 7,
        "contrasts": [
            {
                "contrast_id": "v3_cal_vs_shared",
                "role": "primary_comparison",
                "minimum_gain": "0.15",
                "units": [{"unit_id": f"r{i}", "paired_effect": e} for i, e in enumerate(shared_effects)],
            },
            {
                "contrast_id": "v3_cal_vs_max_wrong_rules",
                "role": "control_comparison",
                "minimum_gain": "0.50",
                "alpha": "0.001",
                "units": [{"unit_id": f"r{i}", "paired_effect": e} for i, e in enumerate(control_effects)],
            },
        ],
        "sham_diagnostics": [
            {
                "panel_id": "v3_matched_dose_shams",
                "sham_quantile": "0.95",
                "sham_confidence": "0.95",
                "sham_source": "4 exact L2^2-matched coordinate derangements",
                "paired_contrast_ref": "v3_cal_vs_shared",
                "units": [{"unit_id": f"r{i}", "sham_effects": s} for i, s in enumerate(shams)],
            }
        ],
    }


class PostRunConfirmationTests(unittest.TestCase):
    def test_sham_outlier_visible_without_blocking_shared_contrast(self):
        out = cf.evaluate_confirmation(make_manifest())
        self.assertEqual(out["evaluation_phase"], "post_run_confirmation")
        self.assertFalse(out["power_planning_applied"])
        self.assertEqual(out["verdict"], "CONFIRMED_REGISTERED_CONTRASTS")
        self.assertTrue(out["contrasts_summary"]["all_passed"])
        self.assertTrue(out["sham_outlier_warning"])

        shared = out["contrasts"][0]
        self.assertEqual(shared["contrast_id"], "v3_cal_vs_shared")
        self.assertTrue(shared["passed"])
        self.assertFalse(shared["sham_threshold_applied"])
        self.assertEqual((shared["pos"], shared["neg"], shared["ties"]), (44, 8, 12))
        self.assertAlmostEqual(shared["p_one_sided_holm"], 2.0196608696565477e-07, places=15)

        sham = out["sham_diagnostics"][0]
        self.assertEqual(sham["status"], "CALIBRATED_SHAM_OUTLIER_FLAGGED")
        self.assertEqual(sham["observed_max_exact"], "11/16")
        self.assertEqual(sham["max_unit_ids"], ["r63"])
        self.assertEqual(sham["order_statistic_rank"], 64)
        self.assertTrue(sham["order_statistic_is_sample_max"])
        self.assertEqual(sham["min_n_for_dropping_one_outlier"], 93)
        self.assertEqual(sham["second_max"], 0.0)
        self.assertTrue(sham["outlier_concentration_flag"])

    def test_zero_refit_and_provenance_fail_closed(self):
        out = cf.evaluate_confirmation(make_manifest(zero_refit=False))
        self.assertEqual(out["verdict"], "AUDIT_PROVENANCE")
        self.assertEqual(out["provenance_status"], "BLOCKED_PROVENANCE")
        self.assertIn("zero_refit_artifacts", out["provenance_blockers"])
        self.assertFalse(out["contrasts_summary"]["all_passed"])

        out_missing_ref = cf.evaluate_confirmation(make_manifest(prereg_ref=None))
        self.assertEqual(out_missing_ref["verdict"], "AUDIT_PROVENANCE")
        self.assertIn("preregistration_ref_missing", out_missing_ref["provenance_blockers"])

    def test_failed_contrast_blocks_confirmation(self):
        out = cf.evaluate_confirmation(make_manifest(shared_effects=["1/10"] * 64))
        self.assertEqual(out["verdict"], "REGISTERED_CONTRAST_FAILED")
        self.assertEqual(out["contrasts_summary"]["failed_contrasts"], ["v3_cal_vs_shared"])
        self.assertIn("mean_below_registered_minimum_gain", out["contrasts"][0]["failure_reasons"])

    def test_holm_pads_to_planned_comparisons_and_rejects_shrinking(self):
        out = cf.evaluate_confirmation(make_manifest(planned_comparisons=5))
        ctrl = out["contrasts"][1]
        self.assertEqual(F(ctrl["p_one_sided_holm_exact"]), F(5, 2**64))
        with self.assertRaisesRegex(ValueError, "planned_comparisons"):
            cf.evaluate_confirmation(make_manifest(planned_comparisons=1))

    def test_rejects_prerun_spec_floats_bools_and_duplicates(self):
        with self.assertRaisesRegex(ValueError, "post_run_confirmation"):
            cf.evaluate_confirmation({"schema_version": 1, "evaluation_phase": "pre_run_planning"})
        m = make_manifest()
        m["alpha"] = 0.05
        with self.assertRaisesRegex(ValueError, "rational"):
            cf.evaluate_confirmation(m)
        m = make_manifest()
        m["contrasts"][0]["units"][1]["unit_id"] = m["contrasts"][0]["units"][0]["unit_id"]
        with self.assertRaisesRegex(ValueError, "duplicate unit_id"):
            cf.evaluate_confirmation(m)
        m = make_manifest()
        m["zero_refit_artifacts"] = 1
        with self.assertRaisesRegex(ValueError, "boolean"):
            cf.evaluate_confirmation(m)

    def test_small_sham_panel_stays_uncalibrated_without_blocking_contrasts(self):
        m = make_manifest(shams=[["0"]] * 32)
        out = cf.evaluate_confirmation(m)
        self.assertEqual(out["sham_diagnostics"][0]["status"], "SHAM_QUANTILE_UNCALIBRATED")
        self.assertIsNone(out["sham_diagnostics"][0]["upper_tolerance_bound"])
        self.assertEqual(out["verdict"], "CONFIRMED_REGISTERED_CONTRASTS")

    def test_cli_strict_exit_codes_and_manifest_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "m.json"
            for doc, exp_rc in ((make_manifest(), 0), (make_manifest(zero_refit=False), 2)):
                p.write_text(json.dumps(doc), encoding="utf-8")
                proc = subprocess.run(
                    [sys.executable, str(SCRIPT), "--manifest", str(p), "--strict"],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc.returncode, exp_rc)
                parsed = json.loads(proc.stdout)
                self.assertEqual(len(parsed["manifest_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
