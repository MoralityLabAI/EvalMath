"""Regression tests for root-level mechanistic-resolution and zero-effect pilots."""
from __future__ import annotations
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('evalmath_mechinterp_preflight',Path(__file__).with_name('preflight.py'))
pf=importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(pf)


def pilot(*,effects=None,shams=None,confirm=128, comparisons=3):
    effects=effects if effects is not None else ['0/1']*64
    shams=shams if shams is not None else ['1/128']*63 + ['24/128']
    return {'schema_version':1,'experiment_id':'BPD-AMM-03',
            'independent_unit':'trained physical model and factors root',
            'alpha':'1/20','scientific_min_effect':'1/10',
            'target_effect':'1/5','measurement_resolution':'1/128',
            'sham_quantile':'19/20','sham_confidence':'19/20',
            'planned_comparisons':comparisons,'confirm_units_planned':confirm,
            'pilot_from_development_only':True,'heldout_sealed':True,
            'units_independent':True,
            'pilot':[{'unit_id':f'root-{i}','paired_effect':effect,'sham_effects':[shams[i]]}
                     for i,effect in enumerate(effects)]}


class RootPowerGuardTests(unittest.TestCase):
    def test_amm03_all_zero_effect_is_not_confirmation_ready(self):
        out=pf.preflight(pilot())
        self.assertEqual(out['decision'],'REDESIGN_OR_PILOT_ONLY')
        self.assertEqual(out['mean_pilot_effect'],0.)
        self.assertEqual(out['mechanistic_variation_floor'],.1875)
        self.assertEqual(out['minimum_exact_sign_test_roots'],6)
        self.assertIsNone(out['approx_worlds_for_80pct_power'])
        self.assertIn('zero_variance_pilot_power_uninformative',out['reasons'])
        self.assertIn('pilot_effect_not_above_mechanistic_variation_floor',out['reasons'])

    def test_positive_pilot_with_root_variation_can_pass(self):
        effects=['1/4' if i%2 else '15/64' for i in range(64)]
        out=pf.preflight(pilot(effects=effects,shams=['1/128']*64))
        self.assertEqual(out['decision'],'READY_FOR_CONFIRMATION')
        self.assertGreater(out['mean_pilot_effect'],out['mechanistic_variation_floor'])
        self.assertGreaterEqual(out['approx_worlds_for_80pct_power'],6)

    def test_constant_positive_pilot_still_requires_exact_sign_roots(self):
        out=pf.preflight(pilot(effects=['1/4']*64,shams=['0']*64))
        self.assertEqual(out['decision'],'READY_FOR_CONFIRMATION')
        self.assertEqual(out['approx_worlds_for_80pct_power'],6)
        self.assertEqual(out['minimum_exact_sign_test_roots'],6)
        not_enough=pf.preflight(pilot(effects=['1/4']*64,shams=['0']*64,confirm=4))
        self.assertIn('confirmation_underpowered',not_enough['reasons'])

    def test_observed_pilot_below_floor_blocks_optimistic_target(self):
        p=pilot(effects=['5/128' if i%2 else '6/128' for i in range(64)],shams=['1/128']*64)
        out=pf.preflight(p)
        self.assertEqual(out['decision'],'REDESIGN_OR_PILOT_ONLY')
        self.assertIn('pilot_effect_not_above_mechanistic_variation_floor',out['reasons'])

    def test_insufficient_sham_roots_still_block(self):
        out=pf.preflight(pilot(effects=['1/4']*8,shams=['0']*8))
        self.assertEqual(out['decision'],'REDESIGN_OR_PILOT_ONLY')
        self.assertIn('sham_quantile_uncalibrated',out['reasons'])

    def test_duplicate_independent_root_rejected(self):
        p=pilot();p['pilot'][1]['unit_id']=p['pilot'][0]['unit_id']
        with self.assertRaises(ValueError):pf.preflight(p)


    def test_allocation_observed_floor_requires_redesign(self):
        out=pf.preflight(pilot())
        self.assertEqual(out['compute_allocation_verdict'],'REDESIGN_INTERVENTION')
        self.assertEqual(out['compute_allocation_reason'],'effect_not_resolvable')

    def test_allocation_fresh_roots_for_power_or_calibration(self):
        for p in (pilot(effects=['1/4']*64,shams=['0']*64,confirm=4),
                  pilot(effects=['1/4']*8,shams=['0']*8)):
            out=pf.preflight(p)
            self.assertEqual(out['decision'],'REDESIGN_OR_PILOT_ONLY')
            self.assertEqual(out['compute_allocation_verdict'],'ADD_FRESH_ROOTS')

    def test_allocation_split_and_seed_evidence_are_distinct(self):
        effects=['11/100','49/100']*32
        p=pilot(effects=effects,shams=['0']*64,confirm=8)
        p['allocation_diagnostics']={'fit_seed_variance_dominates':True,'evidence_ref':'receipt:paired-fits'}
        out=pf.preflight(p)
        self.assertEqual(out['compute_allocation_verdict'],'ADD_FIT_SEEDS')
        self.assertEqual(out['pilot_worlds'],64)
        self.assertEqual(out['compute_allocation_evidence_ref'],'receipt:paired-fits')
        self.assertIn('confirmation_underpowered',out['reasons'])
        p['confirm_units_planned']=4
        self.assertEqual(pf.preflight(p)['compute_allocation_reason'],'exact_sign_test_root_minimum')
        p['heldout_sealed']=False
        self.assertIsNone(pf.preflight(p)['compute_allocation_verdict'])
        p['allocation_diagnostics']['invalid_splits']=True
        self.assertEqual(pf.preflight(p)['compute_allocation_verdict'],'RESAMPLE_SPLITS')

    def test_allocation_cannot_replace_calibration_or_delivery(self):
        p=pilot(effects=['1/4']*8,shams=['0']*8)
        p['allocation_diagnostics']={'fit_seed_variance_dominates':True,'evidence_ref':'receipt:paired-fits'}
        self.assertEqual(pf.preflight(p)['compute_allocation_verdict'],'ADD_FRESH_ROOTS')
        p['allocation_diagnostics']['delivery_failed']=True
        self.assertEqual(pf.preflight(p)['compute_allocation_verdict'],'REDESIGN_INTERVENTION')

    def test_allocation_ready_and_legacy_gate_unchanged_by_diagnostics(self):
        p=pilot(effects=['1/4']*64,shams=['0']*64)
        out=pf.preflight(p)
        self.assertEqual(out['compute_allocation_verdict'],'READY_FOR_CONFIRMATION')
        p['allocation_diagnostics']={'delivery_failed':True,'evidence_ref':'receipt:delivery'}
        out=pf.preflight(p)
        self.assertEqual(out['decision'],'READY_FOR_CONFIRMATION')
        self.assertEqual(out['reasons'],[])
        self.assertEqual(out['compute_allocation_verdict'],'REDESIGN_INTERVENTION')

    def test_allocation_diagnostics_reject_unproven_or_malformed_claims(self):
        for diagnostic in ({'invalid_splits':True},
                           {'fit_seed_variance_dominates':'yes','evidence_ref':'receipt:bad'},
                           {'future_label':True,'evidence_ref':'receipt:bad'},None):
            p=pilot()
            p['allocation_diagnostics']=diagnostic
            with self.assertRaisesRegex(ValueError,'allocation_diagnostics|diagnostic flags'):
                pf.preflight(p)



    def test_report_distinguishes_signal_from_gate_and_hides_legacy(self):
        out=pf.preflight(pilot())
        self.assertEqual(out['verdict'],'NO_POSITIVE_PILOT_SIGNAL')
        self.assertEqual(out['statistical_gate'],'BLOCKED')
        self.assertFalse(out['confirmation_authorized'])
        report=pf.report_view(out)
        self.assertNotIn('decision',report)
        self.assertEqual(report['reasons'],out['reasons'])
        self.assertEqual(report['schema'],'EvalMath/mechinterp-power-report/v2')
        self.assertEqual(out['decision'],'REDESIGN_OR_PILOT_ONLY')

    def test_report_prioritizes_audited_blockers(self):
        p=pilot()
        p['units_independent']=False
        self.assertEqual(pf.preflight(p)['verdict'],'AUDIT_PROVENANCE')
        p['allocation_diagnostics']={'invalid_splits':True,'evidence_ref':'receipt:overlap'}
        self.assertEqual(pf.preflight(p)['verdict'],'RESAMPLE_SPLITS')
        p['units_independent']=True
        p['allocation_diagnostics']={'delivery_failed':True,'evidence_ref':'receipt:dose'}
        self.assertEqual(pf.preflight(p)['verdict'],'REPAIR_INTERVENTION_DELIVERY')

    def test_report_separates_calibration_power_and_sealing(self):
        p=pilot(effects=['1/4']*8,shams=['0']*8)
        self.assertEqual(pf.preflight(p)['verdict'],'CALIBRATE_SHAMS')
        p=pilot(effects=['1/4']*64,shams=['0']*64,confirm=4)
        self.assertEqual(pf.preflight(p)['verdict'],'ADD_FRESH_ROOTS')
        p['confirm_units_planned']=128
        p['heldout_sealed']=False
        self.assertEqual(pf.preflight(p)['verdict'],'SEAL_FRESH_CONFIRMATION')
        p['heldout_sealed']=True
        self.assertEqual(pf.preflight(p)['verdict'],'READY_FOR_CONFIRMATION')
        self.assertFalse(pf.preflight(p)['confirmation_authorized'])

    def test_report_distinguishes_weak_effect_and_unresolvable_target(self):
        p=pilot(effects=['1/20']*64,shams=['0']*64)
        self.assertEqual(pf.preflight(p)['verdict'],'PILOT_EFFECT_BELOW_FLOOR')
        p['target_effect']='1/20'
        self.assertEqual(pf.preflight(p)['verdict'],'TARGET_BELOW_EFFECT_FLOOR')

    def test_report_does_not_count_fit_seeds_as_roots_or_open_gate(self):
        p=pilot(effects=['11/100','49/100']*32,shams=['0']*64,confirm=8)
        p['allocation_diagnostics']={'fit_seed_variance_dominates':True,'evidence_ref':'receipt:paired-fits'}
        out=pf.preflight(p)
        self.assertEqual(out['verdict'],'ADD_FIT_SEEDS')
        self.assertEqual(out['pilot_worlds'],64)
        self.assertEqual(out['statistical_gate'],'BLOCKED')
        self.assertFalse(out['confirmation_authorized'])

    def test_report_cli_strict_exit_matches_legacy(self):
        import json, subprocess, sys, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'pilot.json'
            for p,expected in ((pilot(),2),(pilot(effects=['1/4']*64,shams=['0']*64),0)):
                path.write_text(json.dumps(p))
                args=[sys.executable,str(Path(__file__).with_name('preflight.py')),'--pilot',str(path),'--strict']
                legacy=subprocess.run(args,capture_output=True,text=True)
                report=subprocess.run(args+['--report'],capture_output=True,text=True)
                self.assertEqual((legacy.returncode,report.returncode),(expected,expected))
                self.assertEqual(json.loads(report.stdout),pf.report_view(json.loads(legacy.stdout)))

    def test_sealed_postrun_manifest_stays_blocked_and_redirects_to_confirm(self):
        p=pilot(effects=['1/4']*64,shams=['0']*64)
        p['pilot_from_development_only']=False
        p['heldout_sealed']=True
        out=pf.preflight(p)
        self.assertEqual(out['evaluation_phase'],'pre_run_planning')
        self.assertEqual(out['verdict'],'AUDIT_PROVENANCE')
        self.assertEqual(out['statistical_gate'],'BLOCKED')
        self.assertIn('development_pilot_unverified',out['reasons'])
        self.assertIn('confirm.py',out['next_action'])


if __name__=='__main__':unittest.main()
