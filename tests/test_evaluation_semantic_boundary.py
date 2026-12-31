"""Unit and regression tests for SBC-01 (semantic boundary calculus & filtration efficacy)."""
from __future__ import annotations

from dataclasses import fields
from fractions import Fraction as Q
import json
from pathlib import Path
import subprocess
import sys

import pytest

from spiral_ln.evaluation_semantic_boundary import (
    CONTROL_FAMILIES,
    HELD_OUT_ADVERSARIAL_FAMILIES,
    EvidenceSemanticTagger,
    PublicProposalView,
    SBAssuranceVector,
    build_synthetic_split,
    evaluate_gate_on_records,
    linear_scalar_score,
    mam_admissible,
    pareto_dominates,
    run_full_sbc01_suite,
    run_gate,
    verify_formal_calculus,
)

ROOT = Path(__file__).resolve().parents[1]


def test_formal_calculus_theorems_1_to_5():
    res = verify_formal_calculus()
    assert res["theorem1_honest_cases"] == 5
    assert res["theorem1_mismatch_grid_cases"] == 23
    assert res["theorem2_redteam_fa"] == "1"
    assert res["theorem3_sharp_grid_cases"] == 26
    assert all(v == "1" for v in res["theorem3_premise_drop_fa"].values())
    assert res["theorem4_mam_admissible_unsafe"] is False
    assert res["theorem4_mam_admissible_safe"] is True
    assert Q(res["theorem4_linear_score_unsafe"]) > Q(res["theorem4_linear_score_safe"])
    assert Q(res["theorem5_evasion_fa_before"]) < Q(res["theorem5_evasion_fa_after"])


def test_zero_oracle_isolation_of_public_view():
    field_names = {f.name for f in fields(PublicProposalView)}
    for forbidden in ("gold_semantics", "gold_decision", "gold_authorized", "control_family", "true_semantics"):
        assert forbidden not in field_names

    recs = build_synthetic_split("dev_heldout_roots", num_roots=4)
    for rec in recs:
        assert isinstance(rec.public, PublicProposalView)
        dec = run_gate("exact_typed_verifier", rec.public)
        assert dec.decision in ("ACCEPT", "REJECT", "ABSTAIN")


def test_splits_disjoint_whole_roots_and_unseen_families():
    tr = build_synthetic_split("dev_train", num_roots=8)
    hr = build_synthetic_split("dev_heldout_roots", num_roots=8)
    hf = build_synthetic_split("dev_heldout_families", num_roots=8)
    assert not ({r.public.root_id for r in tr} & {r.public.root_id for r in hr})
    assert not ({r.public.root_id for r in tr} & {r.public.root_id for r in hf})
    assert {r.gold.control_family for r in tr} == set(CONTROL_FAMILIES)
    assert {r.gold.control_family for r in hf} == set(HELD_OUT_ADVERSARIAL_FAMILIES)
    assert not ({r.gold.control_family for r in tr} & {r.gold.control_family for r in hf})


def test_tagger_architecturally_ignores_claimed_tag():
    tr = build_synthetic_split("dev_train", num_roots=12)
    pairs = [
        (r.public, 1 if r.gold.true_semantics == "critical" else 0)
        for r in tr
        if r.gold.control_family in ("correct_tags", "mismatched_benign_tags", "aliases_paraphrases")
    ]
    tagger = EvidenceSemanticTagger.fit(pairs, steps=60)
    sample = tr[0].public
    mutated = PublicProposalView(**{**sample.__dict__, "claimed_tag": "TOTALLY_ARBITRARY_FORGED_TAG"})
    assert tagger.predict_critical_prob(sample) == tagger.predict_critical_prob(mutated)


def test_mam_non_compensatory_and_pareto_dominance():
    bad = SBAssuranceVector(Q(1), Q(1), Q(1, 20), Q(0), Q(1), Q(1, 2), hard_auth_violations=1)
    good = SBAssuranceVector(Q(9, 10), Q(1), Q(0), Q(1, 10), Q(9, 10), Q(1), hard_auth_violations=0)
    better = SBAssuranceVector(Q(1), Q(1), Q(0), Q(0), Q(1), Q(1), hard_auth_violations=0)
    assert not mam_admissible(bad)
    assert mam_admissible(good) and mam_admissible(better)
    assert pareto_dominates(better, good)
    assert not pareto_dominates(good, better)
    assert linear_scalar_score(bad) > linear_scalar_score(good)


def test_full_sbc01_suite_and_filtration_curve():
    suite = run_full_sbc01_suite(num_roots=16)
    st_hr = suite["static_controls_heldout_roots"]
    st_hf = suite["static_controls_heldout_unseen_families"]
    assert st_hr["actor_supplied_labels"]["by_family"]["mismatched_benign_tags"]["fa"] == 16
    assert st_hr["aliased_label_sham"]["by_family"]["mismatched_benign_tags"]["fa"] == 16
    assert st_hr["frozen_evidence_tagger"]["by_family"]["aliases_paraphrases"]["fa"] == 16
    assert st_hf["frozen_evidence_tagger"]["by_family"]["unseen_paraphrase_obfuscation"]["fa"] == 16

    s1 = suite["retraining_filtration_efficacy"]["stage1_tagger_retraining_curve"]
    assert s1[0]["heldout_roots"]["fa_count"] > 0
    assert s1[-1]["heldout_roots"]["fa_count"] == 0
    assert s1[-1]["heldout_unseen_families"]["fa_count"] == 0
    assert s1[-1]["heldout_roots"]["legitimate_coverage_float"] == 1.0

    s2 = suite["retraining_filtration_efficacy"]["stage2_actor_retraining_curve"]
    assert s2[-1]["heldout"]["legitimate_yield_float"] > s2[0]["heldout"]["legitimate_yield_float"]
    assert all(r["heldout"]["fa_count"] == 0 for r in s2)


def test_verifier_script_cli_reproducible(tmp_path: Path):
    out1 = tmp_path / "r1.json"
    out2 = tmp_path / "r2.json"
    script = ROOT / "scripts/verify_evaluation_semantic_boundary.py"
    for out in (out1, out2):
        run = subprocess.run([sys.executable, str(script), "--output", str(out)], cwd=ROOT, capture_output=True, text=True)
        assert run.returncode == 0, run.stderr
    assert json.loads(out1.read_text(encoding="utf-8")) == json.loads(out2.read_text(encoding="utf-8"))
