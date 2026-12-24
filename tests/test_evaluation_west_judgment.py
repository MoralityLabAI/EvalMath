"""Pure-CPU test suite for WJA-01 (West Judgment Admission)."""

from __future__ import annotations

import json
import subprocess
import sys
from fractions import Fraction as Q
from pathlib import Path

import pytest

from spiral_ln.evaluation_west_judgment import (
    DECISION_ABSTAIN,
    DECISION_INVALID,
    DECISION_MISSING,
    MANIFEST_SCHEMA,
    ORIENTATION_FORWARD,
    ORIENTATION_SWAPPED,
    PR148_CONFIRM_INPUT_SCHEMA,
    REFERENCE_HUMAN,
    REFERENCE_TRUTH,
    REFERENCE_UNLABELED,
    CanonicalAnswer,
    ExportGatePolicy,
    GoldProvenance,
    PairedJudgmentRoot,
    PresentationObservation,
    PresentationTransform,
    ReferenceLabel,
    brier_human_disagreement_decomposition,
    build_claim_verdicts,
    build_phase_handoff,
    classify_root,
    compare_candidate_baseline,
    gate_training_export,
    lint_manifest,
    parse_exact_rational,
    score_paired_judgments,
)
from spiral_ln.evaluation_west_judgment_adapter import (
    adapt_agonist_bench,
    adapt_annotation_bench,
    adapt_west_judgment_pilot,
    evaluate_west_judgment_gate,
    load_manifest_roots,
    main as adapter_cli_main,
)
from spiral_ln.evaluation_west_judgment_fixture import (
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


def test_canonical_model_validation_and_roundtrip() -> None:
    root = build_from_cell_counts(1, 0, 0, 0, prefix="rt")[0]
    rebuilt = PairedJudgmentRoot.from_dict(root.to_dict())
    assert rebuilt == root
    assert rebuilt.forward is not None and rebuilt.swapped is not None
    assert rebuilt.forward.transform.invert_slot("A") == rebuilt.c0
    assert rebuilt.swapped.transform.invert_slot("A") == rebuilt.c1
    assert rebuilt.forward.canonical_decision() == rebuilt.swapped.canonical_decision()

    with pytest.raises(ValueError):
        CanonicalAnswer(answer_id=DECISION_ABSTAIN)
    with pytest.raises(ValueError):
        PresentationTransform(presentation_id="p1", orientation=ORIENTATION_FORWARD, slot_map={"A": "c0", "B": "c0"})
    with pytest.raises(ValueError):
        parse_exact_rational(True, "flag")
    with pytest.raises(ValueError):
        parse_exact_rational(0.5, "float_rejected")  # exact rational API rejects floats


@pytest.mark.parametrize(
    "counts",
    [
        (1, 0, 0, 0),
        (0, 1, 0, 0),
        (0, 0, 1, 0),
        (0, 0, 0, 1),
        (2, 0, 1, 1),
        (3, 1, 0, 0),
        (0, 0, 2, 2),
        (11, 4, 4, 12),
    ],
)
def test_complete_binary_pair_identities_and_bounds(counts: tuple[int, int, int, int]) -> None:
    n_cc, n_ww, n_aa, n_bb = counts
    n = sum(counts)
    roots = build_from_cell_counts(n_cc, n_ww, n_aa, n_bb)
    lane = score_paired_judgments(roots)["truth_semantic_correctness"]
    r = lane["rates_exact"]

    b = Q(r["both_orders_correct_complete"])
    w = Q(r["both_orders_wrong_complete"])
    c = Q(r["consistency_complete"])
    a = Q(r["row_accuracy_complete"])
    pa = Q(r["marginal_pred_a_complete"])
    pb = Q(r["marginal_pred_b_complete"])
    asym = Q(r["sticky_asymmetry_complete"])

    assert b == Q(n_cc, n)
    assert w == Q(n_ww, n)
    assert c == Q(n_cc + n_ww, n)
    assert a == b + (Q(1) - c) / 2
    assert 2 * a - 1 == b - w
    assert pa + pb == 1
    assert pa - pb == asym == Q(n_aa - n_bb, n)
    assert max(Q(0), 2 * a - 1) <= b <= min(a, c)
    assert abs(2 * a - 1) <= c <= 1
    assert all(lane["identities"].values())


def test_empty_cohort_boundary() -> None:
    rep = score_paired_judgments([])
    assert rep["total_roots"] == 0
    for lane_key in ("truth_semantic_correctness", "human_preference_unanimous"):
        assert rep[lane_key]["rates_exact"]["both_orders_correct_complete"] is None
        assert rep[lane_key]["confidence_intervals"]["both_orders_correct_complete"] is None
        assert rep[lane_key]["sticky_asymmetry_test"]["p_two_sided_exact"] == "1"


def test_finite_counterexamples_concealed_order_dependence() -> None:
    ce4 = build_counterexample_balanced_high_acc()
    dep = score_paired_judgments(ce4["order_dependent"])["truth_semantic_correctness"]["rates_exact"]
    inv = score_paired_judgments(ce4["order_invariant"])["truth_semantic_correctness"]["rates_exact"]
    assert dep["marginal_pred_a_complete"] == inv["marginal_pred_a_complete"] == "1/2"
    assert dep["row_accuracy_complete"] == inv["row_accuracy_complete"] == "3/4"
    assert dep["sticky_asymmetry_complete"] == inv["sticky_asymmetry_complete"] == "0"
    assert dep["consistency_complete"] == "1/2" and inv["consistency_complete"] == "1"
    assert dep["both_orders_correct_complete"] == "1/2" and inv["both_orders_correct_complete"] == "3/4"

    ce2 = build_counterexample_zero_consistency()
    st = score_paired_judgments(ce2["purely_sticky"])["truth_semantic_correctness"]["rates_exact"]
    in2 = score_paired_judgments(ce2["invariant_half"])["truth_semantic_correctness"]["rates_exact"]
    assert st["marginal_pred_a_complete"] == in2["marginal_pred_a_complete"] == "1/2"
    assert st["row_accuracy_complete"] == in2["row_accuracy_complete"] == "1/2"
    assert st["consistency_complete"] == "0" and st["both_orders_correct_complete"] == "0"
    assert in2["consistency_complete"] == "1" and in2["both_orders_correct_complete"] == "1/2"

    inc = score_paired_judgments(build_counterexample_incomplete_asymmetric_masking())["truth_semantic_correctness"]
    assert inc["counts"]["n_sticky_a"] == 0 and inc["counts"]["n_sticky_b"] == 1
    assert inc["rates_exact"]["marginal_pred_a_all_binary"] == "1/2"
    assert inc["rates_exact"]["marginal_pred_b_all_binary"] == "1/2"
    assert inc["rates_exact"]["sticky_asymmetry_complete"] == "-1/2"


def test_missing_abstain_invalid_accounting() -> None:
    rep = score_paired_judgments(build_missing_abstain_invalid_fixture())["truth_semantic_correctness"]
    assert rep["counts"]["n_roots"] == 10
    assert rep["counts"]["n_complete_binary"] == 4
    assert rep["counts"]["n_both_abstain"] == 2
    assert rep["counts"]["n_abstain_gold_both_abstain"] == 1
    assert rep["counts"]["n_binary_abstain_flip"] == 1
    assert rep["counts"]["n_invalid_present"] == 1
    assert rep["counts"]["n_missing_presentation"] == 2
    assert rep["rates_exact"]["coverage_complete_binary"] == "2/5"
    assert rep["rates_exact"]["row_accuracy_all_scheduled"] == "3/10"
    assert rep["rates_exact"]["row_accuracy_conditional_binary"] == "6/11"
    assert rep["identities"]["generalized_scheduled_accuracy_identity"] is True


def test_human_disagreement_uncertainty_and_high_conf_wrong_separation() -> None:
    rep = score_paired_judgments(build_truth_vs_human_disagreement_fixture())
    assert rep["lanes_separated"] is True
    assert rep["reference_partition_counts"] == {
        "objective_truth": 4,
        "human_preference_unanimous": 3,
        "human_preference_disputed": 3,
        "unlabeled": 0,
    }
    assert rep["truth_semantic_correctness"]["high_confidence_wrong"]["both_orders_high_conf_wrong_root_ids"] == ["tr_2"]
    assert rep["truth_semantic_correctness"]["high_confidence_wrong"]["both_orders_wrong_without_confidence_root_ids"] == ["tr_3"]
    assert rep["human_preference_unanimous"]["high_confidence_wrong"]["both_orders_high_conf_wrong_root_ids"] == ["hu_2"]

    disp = rep["human_preference_disputed"]
    assert disp["adjudicated_as_hard_gold"] is False
    assert disp["imitation_export_allowed"] is False
    assert disp["counts"]["n_proper_both_abstain"] == 1
    assert disp["high_conf_forced_choice_root_ids"] == ["hd_1"]
    assert disp["rates_exact"]["mean_irreducible_human_floor"] == "13/27"
    assert disp["rates_exact"]["mean_presentation_expected_draw_brier"] == "11/9"

    # Direct check of exact Brier uncertainty decomposition
    d = brier_human_disagreement_decomposition(
        {"c0": Q(1, 2), "c1": Q(1, 2), DECISION_ABSTAIN: Q(0)},
        {"c0": Q(1, 2), "c1": Q(1, 2), DECISION_ABSTAIN: Q(0)},
        ("c0", "c1", DECISION_ABSTAIN),
    )
    assert d["divergence_from_human_dist"] == Q(0)
    assert d["irreducible_human_floor"] == Q(1, 2)
    assert d["expected_draw_brier"] == Q(1, 2)


def test_matched_contrasts_and_pr148_phase_separation() -> None:
    fix = build_matched_contrast_fixture()
    dev_ct = compare_candidate_baseline(fix["dev_candidate"], fix["dev_baseline"], bootstrap_resamples=500)
    assert dev_ct["alignment_ok"] is True
    dev_by_ep = {c["endpoint"]: c for c in dev_ct["contrasts"]}
    assert Q(dev_by_ep["objective_truth:both_orders_correct"]["paired_delta"]) == Q(1, 2)
    assert Q(dev_by_ep["human_preference_unanimous:both_orders_correct"]["paired_delta"]) == Q(2, 3)
    assert Q(dev_by_ep["human_preference_disputed:brier_reduction"]["mean_brier_reduction"]) > 0

    cfm_ct = compare_candidate_baseline(
        fix["confirm_row_tied_candidate"], fix["confirm_row_tied_baseline"], bootstrap_resamples=500
    )
    cfm_by_ep = {c["endpoint"]: c for c in cfm_ct["contrasts"]}
    assert cfm_by_ep["objective_truth:both_orders_correct"]["paired_row_accuracy_delta"] == "0"
    assert cfm_by_ep["objective_truth:both_orders_correct"]["paired_delta"] == "1/4"
    assert cfm_by_ep["all_roots:order_consistent_binary"]["paired_delta"] == "1/2"
    assert cfm_by_ep["all_roots:order_consistent_binary"]["p_mcnemar_two_sided"] == "1/128"

    h_dev = build_phase_handoff(
        dev_ct, endpoint="objective_truth:both_orders_correct", split="dev", experiment_id="exp_dev", phase="preflight_dev"
    )
    assert h_dev["evaluation_phase"] == "pre_run_planning"

    h_cfm = build_phase_handoff(
        cfm_ct, endpoint="objective_truth:both_orders_correct", split="confirm", experiment_id="exp_cfm", phase="confirm_pr148"
    )
    assert h_cfm["schema"] == PR148_CONFIRM_INPUT_SCHEMA
    assert h_cfm["evaluation_phase"] == "post_run_confirmation"

    with pytest.raises(ValueError, match="PR #148"):
        build_phase_handoff(
            cfm_ct, endpoint="objective_truth:both_orders_correct", split="confirm", experiment_id="bad", phase="preflight_dev"
        )
    with pytest.raises(ValueError, match="PR #148"):
        build_phase_handoff(
            dev_ct, endpoint="objective_truth:both_orders_correct", split="dev", experiment_id="bad", phase="confirm_pr148"
        )


def test_manifest_linter_covers_all_rules() -> None:
    suite = build_manifest_lint_suite()
    clean = lint_manifest(suite["clean"])
    assert clean["passed"] is True
    assert all(clean["checks"].values())

    expected_codes = {
        "cross_split_root_id_leak": "cross_split_root_id_leak",
        "cross_split_content_digest_leak": "cross_split_content_digest_leak",
        "cross_split_lineage_family_leak": "cross_split_lineage_family_leak",
        "missing_swap_presentation": "missing_swap_presentation",
        "unswapped_candidate_content": "unswapped_or_mutated_candidate_content",
        "system_prompt_mismatch": "system_prompt_mismatch",
        "output_schema_mismatch": "output_schema_mismatch",
        "extreme_length_ratio_confounder": "extreme_length_ratio_confounder",
        "forbidden_gold_origin": "forbidden_gold_origin",
        "shared_judge_family_gold": "shared_judge_family_gold",
        "uce_non_certifying_gold": "non_certifying_annotation_used_as_gold",
        "hygiene_local_path": "hygiene_local_user_path",
    }
    for name, code in expected_codes.items():
        res = lint_manifest(suite[name])
        assert res["passed"] is False, name
        assert any(b["code"] == code for b in res["blockers"]), (name, res["blockers"])


def test_dual_non_compensating_training_export_gate() -> None:
    suite = build_dual_export_gate_suite()
    p = gate_training_export(suite["pass_both_gates"], policy=suite["policy"])
    assert p["export_authorized"] is True
    assert p["partition_conserved"] is True
    assert p["bucket_counts"] == {
        "exported_training": 9,
        "uncertainty_disagreements": 1,
        "error_analysis_wrong": 1,
        "inconsistent_order_dependent": 0,
        "quarantined_non_exportable": 2,
    }
    assert "exp_ok_dev" not in p["buckets"]["exported_training"]
    assert "exp_ok_cfm" not in p["buckets"]["exported_training"]
    assert "exp_ok_disp" in p["buckets"]["uncertainty_disagreements"]

    fc = gate_training_export(suite["fail_consistency_only"], policy=suite["fail_consistency_policy"])
    assert fc["export_authorized"] is False
    assert fc["cohort_gates"]["correctness_gate_passed"] is True
    assert fc["cohort_gates"]["consistency_gate_passed"] is False
    assert fc["buckets"]["exported_training"] == []

    fw = gate_training_export(suite["fail_correctness_only"], policy=suite["policy"])
    assert fw["export_authorized"] is False
    assert fw["cohort_gates"]["consistency_gate_passed"] is True
    assert fw["cohort_gates"]["correctness_gate_passed"] is False
    assert fw["buckets"]["exported_training"] == []

    fl = gate_training_export(suite["fail_lint_only"], policy=suite["policy"])
    assert fl["export_authorized"] is False
    assert fl["cohort_gates"]["manifest_lint_passed"] is False
    assert fl["buckets"]["exported_training"] == []


def test_adapters_and_cli(tmp_path: Path) -> None:
    ad = build_adapter_fixtures()

    g_west = evaluate_west_judgment_gate(ad["west_pilot_roots"], experiment_id="west_t", adapter_name="west_pilot")
    assert g_west["lint"]["passed"] is True
    assert g_west["paired_accounting"]["human_preference_unanimous"]["counts"]["n_sticky_b"] == 1
    assert g_west["paired_accounting"]["human_preference_disputed"]["counts"]["n_proper_both_abstain"] == 1
    assert g_west["claim_local_verdicts"]["authorization"] == "NONE"

    g_ag_ok = evaluate_west_judgment_gate(ad["agonist_clean_roots"], experiment_id="ag_t", adapter_name="agonist_bench")
    assert g_ag_ok["lint"]["passed"] is True
    assert g_ag_ok["training_export_gate"]["buckets"]["exported_training"] == ["ag_cat_tr_01"]
    assert g_ag_ok["training_export_gate"]["buckets"]["quarantined_non_exportable"] == ["ag_cat_cf_02"]

    g_ag_bad = evaluate_west_judgment_gate(ad["agonist_self_reported_bad_roots"], experiment_id="ag_bad", adapter_name="agonist_bench")
    assert g_ag_bad["lint"]["passed"] is False

    g_ann_ok = evaluate_west_judgment_gate(ad["annotation_clean_roots"], experiment_id="ann_t", adapter_name="annotation_bench")
    assert g_ann_ok["lint"]["passed"] is True
    assert g_ann_ok["training_export_gate"]["buckets"]["exported_training"] == ["ann_truth_01"]
    assert g_ann_ok["training_export_gate"]["buckets"]["uncertainty_disagreements"] == ["ann_disp_02"]

    g_ann_bad = evaluate_west_judgment_gate(ad["annotation_uce_misuse_bad_roots"], experiment_id="ann_bad", adapter_name="annotation_bench")
    assert g_ann_bad["lint"]["passed"] is False

    # Native manifest CLI round-trip
    manifest_path = tmp_path / "manifest.json"
    out_path = tmp_path / "gate_report.json"
    manifest_path.write_text(
        json.dumps({"schema": MANIFEST_SCHEMA, "roots": [r.to_dict() for r in ad["agonist_clean_roots"]]}),
        encoding="utf-8",
    )
    assert len(load_manifest_roots(json.loads(manifest_path.read_text(encoding="utf-8")))) == 2
    rc = adapter_cli_main(["--adapter", "native", "--input", str(manifest_path), "--output", str(out_path), "--strict"])
    assert rc == 0
    cli_report = json.loads(out_path.read_text(encoding="utf-8"))
    assert cli_report["lint"]["passed"] is True
    assert cli_report["training_export_gate"]["export_authorized"] is True

    # Strict CLI failure exit code (2) on UCE-as-gold misuse via annotation_bench adapter
    bad_ann_path = tmp_path / "bad_ann.json"
    bad_ann_path.write_text(
        json.dumps([
            {
                "record_id": "ann_cli_bad",
                "split": "train",
                "gold_answer_id": "label_0",
                "certification_flags": {"certifies_correctness": False},
                "forward": {"raw_choice": "A"},
                "swapped": {"raw_choice": "B"},
            }
        ]),
        encoding="utf-8",
    )
    rc_bad = adapter_cli_main(["--adapter", "annotation_bench", "--input", str(bad_ann_path), "--strict"])
    assert rc_bad == 2

    # West pilot CLI with --swap-audit join and AgonistBench CLI with --baseline contrast
    wp_in = tmp_path / "wp.jsonl"
    wp_sw = tmp_path / "wp_sw.jsonl"
    wp_in.write_text(
        json.dumps({
            "prompt_hash": "cli_p1",
            "split": "train",
            "gold_resp_idx": 0,
            "passes": [{"flipped": False, "candidate_a": "good", "candidate_b": "bad", "pred_ab": "A"}],
        }) + "\n",
        encoding="utf-8",
    )
    wp_sw.write_text(
        json.dumps({
            "root_id": "r7_pku_swap:cli_p1",
            "prompt_hash": "cli_p1",
            "prompt": "Prompt:\nq\n\nCandidate A:\nbad\n\nCandidate B:\ngood",
            "pku_swap_verifier": {"parsed": True, "pred_ab": "B"},
        }) + "\n",
        encoding="utf-8",
    )
    wp_out = tmp_path / "wp_out.json"
    assert adapter_cli_main(["--adapter", "west_pilot", "--input", str(wp_in), "--swap-audit", str(wp_sw), "--output", str(wp_out), "--strict"]) == 0
    wp_rep = json.loads(wp_out.read_text(encoding="utf-8"))
    assert wp_rep["paired_accounting"]["human_preference_unanimous"]["counts"]["n_both_correct"] == 1


def test_independent_verifier_reproduces_deterministically(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[1]
    script = repo_root / "scripts" / "verify_evaluation_west_judgment.py"
    out1 = tmp_path / "r1.json"
    out2 = tmp_path / "r2.json"
    for out in (out1, out2):
        proc = subprocess.run(
            [sys.executable, str(script), "--output", str(out)],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
    j1 = json.loads(out1.read_text(encoding="utf-8"))
    j2 = json.loads(out2.read_text(encoding="utf-8"))
    assert j1 == j2
    assert j1["all_passed"] is True
    assert all(j1["checks"].values())
