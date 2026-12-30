"""Live integrated regression using both historical signed planning vocabularies."""
import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).with_name("preflight_fsi.py")
spec = importlib.util.spec_from_file_location("preflight_fsi_integrated", path)
pf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pf)


def manifest(**updates):
    data = dict(schema_version=1, experiment_id="COMBINED-FSI", independent_unit="root",
                alpha="1/20", scientific_min_effect="1/20", target_effect="1/10",
                measurement_resolution="1/32", sham_quantile="19/20", sham_confidence="19/20",
                planned_comparisons=4, confirm_units_planned=64, pilot_from_development_only=True,
                heldout_sealed=True, units_independent=True, require_final_fsi_gate=True,
                pilot=[dict(unit_id=str(i), paired_effect="1/4", sham_effects=["0"]) for i in range(64)])
    data.update(updates)
    return data


class CombinedFSI(unittest.TestCase):
    def test_strict_roots_original_values(self):
        out = pf.preflight(manifest())
        self.assertEqual(out["fsi01_final_effect_floor_resolution"]["minimum_roots_at_target"], 3506)
        self.assertEqual(out["fsi01_roots_at_observed_pilot_mean_for_effect_floor_resolution"], 220)
        self.assertEqual(out["statistical_gate"], "BLOCKED")
        self.assertFalse(out["confirmation_authorized"])
        out = pf.preflight(manifest(target_effect="1/20", scientific_min_effect="1/40",
                                    measurement_resolution="1/64"))
        self.assertEqual(out["fsi01_final_effect_floor_resolution"]["minimum_roots_at_target"], 14023)

    def test_both_signed_aliases_and_strict_boundary(self):
        m = manifest(target_effect="1/4", confirm_units_planned=219)
        for row in m["pilot"]:
            row["paired_effect"] = "-3/8"
        for direction in ("negative", "decrease"):
            out = pf.preflight(dict(m, effect_direction=direction))
            self.assertEqual(out["direction_adjusted_mean_pilot_effect"], 0.375)
            self.assertEqual(out["statistical_gate"], "BLOCKED")
            out = pf.preflight(dict(m, effect_direction=direction, confirm_units_planned=220))
            self.assertEqual(out["statistical_gate"], "READY_FOR_REVIEW")
            self.assertFalse(out["confirmation_authorized"])
        for direction in ("positive", "increase"):
            out = pf.preflight(dict(m, effect_direction=direction, confirm_units_planned=220))
            self.assertIn("pilot_effect_not_above_mechanistic_variation_floor", out["reasons"])

    def test_disjunctive_flags_and_noninterference_with_base_gates(self):
        m = manifest(require_final_fsi_gate=False, enforce_fsi01_floor=True, heldout_sealed=False)
        out = pf.preflight(m)
        self.assertIn("heldout_unsealed", out["base_planning_reasons"])
        self.assertIn("fsi01_target_effect_floor_underresolved", out["reasons"])
        self.assertFalse(out["confirmation_authorized"])
        out = pf.preflight(dict(m, enforce_fsi01_floor=False))
        self.assertIn("heldout_unsealed", out["reasons"])
        self.assertNotIn("fsi01_target_effect_floor_underresolved", out["reasons"])

    def test_provenance_block_cannot_be_overridden(self):
        out = pf.preflight(manifest(confirm_units_planned=4000, units_independent=False))
        self.assertEqual(out["verdict"], "AUDIT_PROVENANCE")
        self.assertEqual(out["statistical_gate"], "BLOCKED")

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            pf.preflight(manifest(effect_direction="two-sided"))
        with self.assertRaises(ValueError):
            pf.preflight(manifest(enforce_fsi01_floor="yes"))


if __name__ == "__main__":
    unittest.main()
