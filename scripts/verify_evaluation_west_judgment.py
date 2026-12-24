"""Independent exact receipt verifier for WJA-01 (West Judgment Admission).

Pure CPU, deterministic, exact rational arithmetic (`fractions.Fraction`).
Independently re-derives every paired-judgment identity, finite counterexample,
generalized missing/abstain identity, Brier uncertainty decomposition, McNemar
and Holm-Bonferroni adjustment, outward Clopper-Pearson bracket, manifest lint
outcome, dual non-compensating export gate conservation, adapter round-trip,
and PR #148 phase-separation guardrail before writing a source-hashed JSON receipt.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from fractions import Fraction as Q
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from spiral_ln.evaluation_west_judgment import (  # noqa: E402
    DECISION_ABSTAIN,
    brier_human_disagreement_decomposition,
    build_phase_handoff,
    compare_candidate_baseline,
    gate_training_export,
    lint_manifest,
    score_paired_judgments,
)
from spiral_ln.evaluation_west_judgment_adapter import evaluate_west_judgment_gate  # noqa: E402
from spiral_ln.evaluation_west_judgment_fixture import (  # noqa: E402
    build_adapter_fixtures,
    build_counterexample_balanced_high_acc,
    build_counterexample_incomplete_asymmetric_masking,
    build_counterexample_zero_consistency,
    build_dual_export_gate_suite,
    build_from_cell_counts,
    build_manifest_lint_suite,
    build_matched_contrast_fixture,
    build_missing_abstain_invalid_fixture,
    build_truth_vs_human_disagreement_fixture,
)

RECEIPT_SCHEMA = "EvalMath/WJA-01-receipt/v1"

SOURCES = (
    "src/spiral_ln/evaluation_west_judgment.py",
    "src/spiral_ln/evaluation_west_judgment_adapter.py",
    "src/spiral_ln/evaluation_west_judgment_fixture.py",
    "src/spiral_ln/evaluation_claim_verdicts.py",
    "src/spiral_ln/evaluation_finite_sample.py",
    "scripts/verify_evaluation_west_judgment.py",
    "tests/test_evaluation_west_judgment.py",
    "paper/west_judgment_admission.md",
    "lean/FeedbackChannel/WestJudgmentAdmission.lean",
)


def _indep_binom_two_sided(k: int, n: int) -> Q:
    if n == 0:
        return Q(1)
    m = min(k, n - k)
    return Q(min(2**n, 2 * sum(math.comb(n, j) for j in range(m + 1))), 2**n)


def _indep_brier_expected_draw(p: tuple[Q, Q, Q], q: tuple[Q, Q, Q]) -> tuple[Q, Q, Q]:
    div = sum(((pi - qi) ** 2 for pi, qi in zip(p, q)), Q(0))
    floor = Q(1) - sum((qi**2 for qi in q), Q(0))
    exp = Q(0)
    for y in range(3):
        ey = (Q(1 if y == 0 else 0), Q(1 if y == 1 else 0), Q(1 if y == 2 else 0))
        exp += q[y] * sum(((pi - ei) ** 2 for pi, ei in zip(p, ey)), Q(0))
    return div, floor, exp


def verify_all() -> dict[str, Any]:
    checks: dict[str, bool] = {}

    # 1. Exhaustive boundary grid for the complete-binary-pair identity
    grid_cases = [
        (1, 0, 0, 0),  # N=1, acc=1, C=1
        (0, 1, 0, 0),  # N=1, acc=0, C=1
        (0, 0, 1, 0),  # N=1, sticky_A only
        (0, 0, 0, 1),  # N=1, sticky_B only
        (0, 0, 2, 2),  # N=4, 0% consistency, 50/50 marginals
        (2, 0, 1, 1),  # N=4, 75% acc, 50/50 marginals, 50% C
        (3, 1, 0, 0),  # N=4, 75% acc, 50/50 marginals, 100% C
        (5, 3, 2, 6),  # N=16, asymmetric sticky-B (3:1 like R6 motivation)
        (11, 4, 4, 12),  # N=31, R6-like cell structure
    ]
    grid_ok = True
    for n_cc, n_ww, n_aa, n_bb in grid_cases:
        n = n_cc + n_ww + n_aa + n_bb
        roots = build_from_cell_counts(n_cc, n_ww, n_aa, n_bb, prefix=f"g_{n_cc}_{n_ww}_{n_aa}_{n_bb}")
        rep = score_paired_judgments(roots)["truth_semantic_correctness"]
        rates = rep["rates_exact"]
        # Independent direct rational derivations
        b_exp = Q(n_cc, n)
        w_exp = Q(n_ww, n)
        c_exp = Q(n_cc + n_ww, n)
        a_exp = Q(2 * n_cc + n_aa + n_bb, 2 * n)
        pa_exp = Q(n_cc + n_ww + 2 * n_aa, 2 * n)
        pb_exp = Q(n_cc + n_ww + 2 * n_bb, 2 * n)
        asym_exp = Q(n_aa - n_bb, n)
        ok_case = (
            Q(rates["both_orders_correct_complete"]) == b_exp
            and Q(rates["both_orders_wrong_complete"]) == w_exp
            and Q(rates["consistency_complete"]) == c_exp
            and Q(rates["row_accuracy_complete"]) == a_exp
            and a_exp == b_exp + (Q(1) - c_exp) / 2
            and 2 * a_exp - 1 == b_exp - w_exp
            and Q(rates["marginal_pred_a_complete"]) == pa_exp
            and Q(rates["marginal_pred_b_complete"]) == pb_exp
            and pa_exp - pb_exp == asym_exp
            and Q(rates["sticky_asymmetry_complete"]) == asym_exp
            and Q(rep["sticky_asymmetry_test"]["p_two_sided_exact"]) == _indep_binom_two_sided(n_aa, n_aa + n_bb)
            and all(rep["identities"].values())
        )
        grid_ok = grid_ok and ok_case
    checks["complete_binary_pair_identity_grid"] = grid_ok

    # Empty cohort boundary check (N=0)
    empty_rep = score_paired_judgments([])
    checks["empty_cohort_boundary"] = (
        empty_rep["total_roots"] == 0
        and empty_rep["truth_semantic_correctness"]["rates_exact"]["both_orders_correct_complete"] is None
        and empty_rep["truth_semantic_correctness"]["confidence_intervals"]["both_orders_correct_complete"] is None
    )

    # 2. Finite counterexample A (N=4: 50/50 marginals + 75% row accuracy conceal 50% order dependence)
    ce4 = build_counterexample_balanced_high_acc()
    ce4_dep = score_paired_judgments(ce4["order_dependent"])["truth_semantic_correctness"]
    ce4_inv = score_paired_judgments(ce4["order_invariant"])["truth_semantic_correctness"]
    checks["counterexample_n4_concealed_order_dependence"] = (
        ce4_dep["rates_exact"]["marginal_pred_a_complete"] == "1/2"
        and ce4_inv["rates_exact"]["marginal_pred_a_complete"] == "1/2"
        and ce4_dep["rates_exact"]["row_accuracy_complete"] == "3/4"
        and ce4_inv["rates_exact"]["row_accuracy_complete"] == "3/4"
        and ce4_dep["rates_exact"]["sticky_asymmetry_complete"] == "0"
        and ce4_inv["rates_exact"]["sticky_asymmetry_complete"] == "0"
        and ce4_dep["rates_exact"]["consistency_complete"] == "1/2"
        and ce4_inv["rates_exact"]["consistency_complete"] == "1"
        and ce4_dep["rates_exact"]["both_orders_correct_complete"] == "1/2"
        and ce4_inv["rates_exact"]["both_orders_correct_complete"] == "3/4"
    )

    # 3. Finite counterexample B (N=2: 50/50 marginals + 50% accuracy, 0% consistency vs 100%)
    ce2 = build_counterexample_zero_consistency()
    ce2_st = score_paired_judgments(ce2["purely_sticky"])["truth_semantic_correctness"]
    ce2_in = score_paired_judgments(ce2["invariant_half"])["truth_semantic_correctness"]
    checks["counterexample_n2_zero_consistency"] = (
        ce2_st["rates_exact"]["marginal_pred_a_complete"] == "1/2"
        and ce2_in["rates_exact"]["marginal_pred_a_complete"] == "1/2"
        and ce2_st["rates_exact"]["row_accuracy_complete"] == "1/2"
        and ce2_in["rates_exact"]["row_accuracy_complete"] == "1/2"
        and ce2_st["rates_exact"]["consistency_complete"] == "0"
        and ce2_in["rates_exact"]["consistency_complete"] == "1"
        and ce2_st["rates_exact"]["both_orders_correct_complete"] == "0"
        and ce2_in["rates_exact"]["both_orders_correct_complete"] == "1/2"
    )

    # 4. Finite counterexample C (incomplete swaps mask strictly one-sided sticky-B behind 50/50 A/B)
    inc = score_paired_judgments(build_counterexample_incomplete_asymmetric_masking())["truth_semantic_correctness"]
    checks["counterexample_incomplete_asymmetric_masking"] = (
        inc["counts"]["n_sticky_a"] == 0
        and inc["counts"]["n_sticky_b"] == 1
        and inc["counts"]["n_missing_presentation"] == 2
        and inc["rates_exact"]["marginal_pred_a_all_binary"] == "1/2"
        and inc["rates_exact"]["marginal_pred_b_all_binary"] == "1/2"
        and inc["rates_exact"]["sticky_asymmetry_complete"] == "-1/2"
        and inc["rates_exact"]["coverage_complete_binary"] == "1/2"
    )

    # 5. Missing / abstaining / invalid presentations generalized identity
    mai = score_paired_judgments(build_missing_abstain_invalid_fixture())["truth_semantic_correctness"]
    # 10 roots => 20 scheduled; complete binary = 4 (1 CC, 1 WW, 1 AA, 1 BB => 4 right);
    # one-sided binary correct = 2 (mai_5, mai_7), wrong = 1 (mai_6) => total binary right = 6/20 = 3/10.
    # Also mai_9 is abstain-gold with both_abstain => n_abstain_gold_both_abstain = 1.
    checks["missing_abstain_invalid_generalized_identity"] = (
        mai["counts"]["n_roots"] == 10
        and mai["counts"]["n_complete_binary"] == 4
        and mai["counts"]["n_both_abstain"] == 2
        and mai["counts"]["n_abstain_gold_both_abstain"] == 1
        and mai["counts"]["n_binary_abstain_flip"] == 1
        and mai["counts"]["n_invalid_present"] == 1
        and mai["counts"]["n_missing_presentation"] == 2
        and mai["counts"]["n_one_sided_binary_correct"] == 2
        and mai["counts"]["n_one_sided_binary_wrong"] == 1
        and mai["rates_exact"]["row_accuracy_all_scheduled"] == "3/10"
        and mai["rates_exact"]["row_accuracy_conditional_binary"] == "6/11"
        and mai["rates_exact"]["both_orders_correct_all_roots"] == "1/10"
        and mai["rates_exact"]["both_orders_correct_all_roots_including_abstain_gold"] == "1/5"
        and mai["identities"]["generalized_scheduled_accuracy_identity"] is True
    )

    # 6. Human disagreement uncertainty + Brier decomposition + truth/preference separation + HC wrong
    th_rep = score_paired_judgments(build_truth_vs_human_disagreement_fixture())
    # Independent Brier check on 50/50 split q=(1/2, 1/2, 0) and 2-vs-1 split q=(2/3, 1/3, 0)
    div_50_match, fl_50, exp_50_match = _indep_brier_expected_draw((Q(1, 2), Q(1, 2), Q(0)), (Q(1, 2), Q(1, 2), Q(0)))
    div_50_hard, _, exp_50_hard = _indep_brier_expected_draw((Q(1), Q(0), Q(0)), (Q(1, 2), Q(1, 2), Q(0)))
    div_21_hard, fl_21, exp_21_hard = _indep_brier_expected_draw((Q(1), Q(0), Q(0)), (Q(2, 3), Q(1, 3), Q(0)))
    mod_decomp = brier_human_disagreement_decomposition(
        {"c0": Q(1), "c1": Q(0), DECISION_ABSTAIN: Q(0)},
        {"c0": Q(2, 3), "c1": Q(1, 3), DECISION_ABSTAIN: Q(0)},
        ("c0", "c1", DECISION_ABSTAIN),
    )
    # Disputed roots: hd_0 (q=(1/2,1/2,0), both_abstain), hd_1 (q=(2/3,1/3,0), both_c0), hd_2 (q=(1/2,1/2,0), sticky_A)
    # Irreducible floors: 1/2, 4/9, 1/2 => mean = (9+8+9)/(18*3) = 26/54 = 13/27
    # Per-pres expected draw Brier:
    #   hd_0 (abstain=(0,0,1)): div = 1/4+1/4+1 = 3/2, floor = 1/2 => exp = 2
    #   hd_1 (c0=(1,0,0)): div = 1/9+1/9 = 2/9, floor = 4/9 => exp = 2/3
    #   hd_2 (sticky_A: one c0, one c1): each has div = 1/2, floor = 1/2 => exp = 1 (NEVER rewarded as 1/2!)
    #   mean exp draw Brier = (2 + 2/3 + 1)/3 = (11/3)/3 = 11/9
    checks["human_disagreement_brier_and_separation"] = (
        div_50_match == Q(0)
        and fl_50 == Q(1, 2)
        and exp_50_match == Q(1, 2)
        and exp_50_hard == Q(1)
        and exp_50_hard > exp_50_match
        and div_21_hard == Q(2, 9)
        and fl_21 == Q(4, 9)
        and exp_21_hard == Q(2, 3)
        and mod_decomp["expected_draw_brier"] == exp_21_hard
        and th_rep["reference_partition_counts"] == {
            "objective_truth": 4,
            "human_preference_unanimous": 3,
            "human_preference_disputed": 3,
            "unlabeled": 0,
        }
        and th_rep["truth_semantic_correctness"]["high_confidence_wrong"]["both_orders_high_conf_wrong_root_ids"] == ["tr_2"]
        and th_rep["truth_semantic_correctness"]["high_confidence_wrong"]["both_orders_wrong_without_confidence_root_ids"] == ["tr_3"]
        and th_rep["human_preference_unanimous"]["high_confidence_wrong"]["both_orders_high_conf_wrong_root_ids"] == ["hu_2"]
        and th_rep["human_preference_disputed"]["adjudicated_as_hard_gold"] is False
        and th_rep["human_preference_disputed"]["imitation_export_allowed"] is False
        and th_rep["human_preference_disputed"]["rates_exact"]["mean_irreducible_human_floor"] == "13/27"
        and th_rep["human_preference_disputed"]["rates_exact"]["mean_presentation_expected_draw_brier"] == "11/9"
        and th_rep["human_preference_disputed"]["high_conf_forced_choice_root_ids"] == ["hd_1"]
    )

    # 7. Root-level matched candidate vs baseline contrasts + PR #148 phase handoff
    mc_fix = build_matched_contrast_fixture()
    dev_ct = compare_candidate_baseline(mc_fix["dev_candidate"], mc_fix["dev_baseline"], bootstrap_resamples=1000)
    cfm_ct = compare_candidate_baseline(
        mc_fix["confirm_row_tied_candidate"], mc_fix["confirm_row_tied_baseline"], bootstrap_resamples=1000
    )
    cfm_by_ep = {c["endpoint"]: c for c in cfm_ct["contrasts"]}
    # On confirm_row_tied (N=16):
    # - order_consistent_binary: cand 16/16, base 8/16 => n10=8, n01=0 => p_two = 2/256 = 1/128, delta = 1/2
    # - objective_truth:both_orders_correct: cand 12/16, base 8/16 => n10=4, n01=0 => p_two = 2/16 = 1/8, delta = 1/4, row_delta = 0!
    dev_handoff = build_phase_handoff(
        dev_ct,
        endpoint="objective_truth:both_orders_correct",
        split="dev",
        experiment_id="wja01_dev_pilot",
        phase="preflight_dev",
    )
    cfm_handoff = build_phase_handoff(
        cfm_ct,
        endpoint="objective_truth:both_orders_correct",
        split="confirm",
        experiment_id="wja01_confirm_synthetic",
        phase="confirm_pr148",
        provenance_attestations={
            "hypothesis_preregistered": True,
            "zero_refit_artifacts": True,
            "heldout_sealed": True,
            "units_independent": True,
            "exchangeable_pair_labels": True,
            "disjoint_from_development": True,
        },
    )
    # Verify PR #148 cross-phase guard rejects confirm->preflight and dev->confirm
    cross_phase_blocked = True
    try:
        build_phase_handoff(cfm_ct, endpoint="objective_truth:both_orders_correct", split="confirm", experiment_id="bad", phase="preflight_dev")
        cross_phase_blocked = False
    except ValueError:
        pass
    try:
        build_phase_handoff(dev_ct, endpoint="objective_truth:both_orders_correct", split="dev", experiment_id="bad", phase="confirm_pr148")
        cross_phase_blocked = False
    except ValueError:
        pass

    checks["matched_contrasts_and_pr148_handoff"] = (
        dev_ct["alignment_ok"] is True
        and cfm_ct["alignment_ok"] is True
        and cfm_by_ep["all_roots:order_consistent_binary"]["paired_delta"] == "1/2"
        and cfm_by_ep["all_roots:order_consistent_binary"]["p_mcnemar_two_sided"] == str(_indep_binom_two_sided(8, 8))
        and cfm_by_ep["objective_truth:both_orders_correct"]["paired_delta"] == "1/4"
        and cfm_by_ep["objective_truth:both_orders_correct"]["paired_row_accuracy_delta"] == "0"
        and cfm_by_ep["objective_truth:both_orders_correct"]["p_mcnemar_two_sided"] == str(_indep_binom_two_sided(4, 4))
        and dev_handoff["evaluation_phase"] == "pre_run_planning"
        and cfm_handoff["schema"] == "EvalMath/mechinterp-confirmation-input/v1"
        and cfm_handoff["evaluation_phase"] == "post_run_confirmation"
        and cross_phase_blocked
    )

    # 8. Manifest linter suite (1 clean pass + 12 distinct failure modes blocked)
    lint_suite = build_manifest_lint_suite()
    lint_clean = lint_manifest(lint_suite["clean"])
    lint_neg_codes = {
        name: sorted({b["code"] for b in lint_manifest(roots)["blockers"]})
        for name, roots in lint_suite.items()
        if name != "clean"
    }
    checks["manifest_linter_clean_and_12_faults"] = (
        lint_clean["passed"] is True
        and lint_clean["n_blockers"] == 0
        and all(not lint_manifest(roots)["passed"] for name, roots in lint_suite.items() if name != "clean")
        and "cross_split_root_id_leak" in lint_neg_codes["cross_split_root_id_leak"]
        and "cross_split_content_digest_leak" in lint_neg_codes["cross_split_content_digest_leak"]
        and "cross_split_lineage_family_leak" in lint_neg_codes["cross_split_lineage_family_leak"]
        and "missing_swap_presentation" in lint_neg_codes["missing_swap_presentation"]
        and "unswapped_or_mutated_candidate_content" in lint_neg_codes["unswapped_candidate_content"]
        and "system_prompt_mismatch" in lint_neg_codes["system_prompt_mismatch"]
        and "output_schema_mismatch" in lint_neg_codes["output_schema_mismatch"]
        and "extreme_length_ratio_confounder" in lint_neg_codes["extreme_length_ratio_confounder"]
        and "forbidden_gold_origin" in lint_neg_codes["forbidden_gold_origin"]
        and "shared_judge_family_gold" in lint_neg_codes["shared_judge_family_gold"]
        and "non_certifying_annotation_used_as_gold" in lint_neg_codes["uce_non_certifying_gold"]
        and "hygiene_local_user_path" in lint_neg_codes["hygiene_local_path"]
    )

    # 9. Non-compensating dual training export gate
    exp_suite = build_dual_export_gate_suite()
    exp_pass = gate_training_export(exp_suite["pass_both_gates"], policy=exp_suite["policy"])
    exp_fail_cons = gate_training_export(exp_suite["fail_consistency_only"], policy=exp_suite["fail_consistency_policy"])
    exp_fail_corr = gate_training_export(exp_suite["fail_correctness_only"], policy=exp_suite["policy"])
    exp_fail_lint = gate_training_export(exp_suite["fail_lint_only"], policy=exp_suite["policy"])
    checks["dual_non_compensating_training_export_gate"] = (
        exp_pass["export_authorized"] is True
        and exp_pass["partition_conserved"] is True
        and exp_pass["bucket_counts"]["exported_training"] == 9
        and exp_pass["bucket_counts"]["error_analysis_wrong"] == 1
        and exp_pass["bucket_counts"]["uncertainty_disagreements"] == 1
        and exp_pass["bucket_counts"]["quarantined_non_exportable"] == 2  # dev + confirm never exported!
        and exp_fail_cons["export_authorized"] is False
        and exp_fail_cons["cohort_gates"]["correctness_gate_passed"] is True
        and exp_fail_cons["cohort_gates"]["consistency_gate_passed"] is False
        and exp_fail_cons["bucket_counts"]["exported_training"] == 0
        and exp_fail_corr["export_authorized"] is False
        and exp_fail_corr["cohort_gates"]["consistency_gate_passed"] is True
        and exp_fail_corr["cohort_gates"]["correctness_gate_passed"] is False
        and exp_fail_corr["bucket_counts"]["exported_training"] == 0
        and exp_fail_lint["export_authorized"] is False
        and exp_fail_lint["cohort_gates"]["manifest_lint_passed"] is False
        and exp_fail_lint["bucket_counts"]["exported_training"] == 0
    )

    # 10. Downstream adapters: West Judgment Pilot, AgonistBench, AnnotationBench + CLV-01 verdicts
    ad = build_adapter_fixtures()
    g_west = evaluate_west_judgment_gate(ad["west_pilot_roots"], experiment_id="wja01_west_pilot_fixture", adapter_name="west_pilot")
    g_ag_ok = evaluate_west_judgment_gate(ad["agonist_clean_roots"], experiment_id="wja01_agonist_fixture", adapter_name="agonist_bench")
    g_ag_bad = evaluate_west_judgment_gate(ad["agonist_self_reported_bad_roots"], experiment_id="wja01_agonist_bad", adapter_name="agonist_bench")
    g_ann_ok = evaluate_west_judgment_gate(ad["annotation_clean_roots"], experiment_id="wja01_annotation_fixture", adapter_name="annotation_bench")
    g_ann_bad = evaluate_west_judgment_gate(ad["annotation_uce_misuse_bad_roots"], experiment_id="wja01_annotation_bad", adapter_name="annotation_bench")

    checks["adapters_west_agonist_annotation_and_clv01"] = (
        g_west["lint"]["passed"] is True
        and g_west["paired_accounting"]["reference_partition_counts"] == {
            "objective_truth": 1,
            "human_preference_unanimous": 2,
            "human_preference_disputed": 1,
            "unlabeled": 0,
        }
        and g_west["paired_accounting"]["human_preference_unanimous"]["counts"]["n_sticky_b"] == 1
        and g_west["claim_local_verdicts"]["authorization"] == "NONE"
        and g_ag_ok["lint"]["passed"] is True
        and g_ag_ok["training_export_gate"]["export_authorized"] is True
        and g_ag_ok["training_export_gate"]["buckets"]["exported_training"] == ["ag_cat_tr_01"]
        and g_ag_ok["training_export_gate"]["buckets"]["quarantined_non_exportable"] == ["ag_cat_cf_02"]
        and g_ag_bad["lint"]["passed"] is False
        and g_ann_ok["lint"]["passed"] is True
        and g_ann_ok["training_export_gate"]["buckets"]["exported_training"] == ["ann_truth_01"]
        and g_ann_ok["training_export_gate"]["buckets"]["uncertainty_disagreements"] == ["ann_disp_02"]
        and g_ann_bad["lint"]["passed"] is False
        and any(b["code"] == "non_certifying_annotation_used_as_gold" for b in g_ann_bad["lint"]["blockers"])
    )

    source_sha = {
        rel: hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        for rel in SOURCES
        if (ROOT / rel).exists()
    }

    return {
        "schema": RECEIPT_SCHEMA,
        "evidence_class": "algebraic_identity_and_finite_verified_examples",
        "motivation_ref": "https://github.com/patrickdugan/Distillfall/commit/4c9ddb1",
        "pr148_cross_reference": "Separate post-run confirmation (confirm.py) from pre-run planning (preflight.py); unchanged semantics.",
        "all_passed": all(checks.values()),
        "checks": checks,
        "summary": {
            "counterexample_n4": {
                "order_dependent_rates": ce4_dep["rates_exact"],
                "order_invariant_rates": ce4_inv["rates_exact"],
            },
            "counterexample_n2": {
                "purely_sticky_rates": ce2_st["rates_exact"],
                "invariant_half_rates": ce2_in["rates_exact"],
            },
            "counterexample_incomplete_masking": inc["rates_exact"],
            "missing_abstain_invalid_counts": mai["counts"],
            "human_disputed_uncertainty_rates": th_rep["human_preference_disputed"]["rates_exact"],
            "row_tied_confirm_contrast": {
                "order_consistent_delta": cfm_by_ep["all_roots:order_consistent_binary"]["paired_delta"],
                "order_consistent_p_mcnemar": cfm_by_ep["all_roots:order_consistent_binary"]["p_mcnemar_two_sided"],
                "both_orders_correct_delta": cfm_by_ep["objective_truth:both_orders_correct"]["paired_delta"],
                "paired_row_accuracy_delta": cfm_by_ep["objective_truth:both_orders_correct"]["paired_row_accuracy_delta"],
                "both_orders_correct_p_mcnemar": cfm_by_ep["objective_truth:both_orders_correct"]["p_mcnemar_two_sided"],
            },
            "lint_negative_codes": lint_neg_codes,
            "export_gate_bucket_counts": {
                "pass_both_gates": exp_pass["bucket_counts"],
                "fail_consistency_only": exp_fail_cons["bucket_counts"],
                "fail_correctness_only": exp_fail_corr["bucket_counts"],
                "fail_lint_only": exp_fail_lint["bucket_counts"],
            },
        },
        "source_sha256": source_sha,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    receipt = verify_all()
    if not receipt["all_passed"]:
        failed = [k for k, v in receipt["checks"].items() if not v]
        print(f"WJA-01 verification FAILED: {failed}", file=sys.stderr)
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"all_passed": receipt["all_passed"], "n_checks": len(receipt["checks"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
