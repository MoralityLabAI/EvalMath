"""Tests for reconciled COMPACTRSI-MECHANISM-02 manifests (217e9d9 + 2f04fbd) and corroboration-counter ablation."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import sys
from pathlib import Path

import jsonschema  # Required dependency; tests must never silently bypass Draft 2020-12 validation

REPO_ROOT = Path(__file__).resolve().parents[1]
M02_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_02"
LIVE_DIR = M02_DIR / "live_nanbeige_2f04fbd"
DOC_M02 = REPO_ROOT / "docs" / "compactrsi_mechanism_02.md"

if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from spiral_ln.corroboration_counter_ablation import (
    run_adversarial_corroboration_stress_test,
    run_live_nanbeige_corroboration_ablation,
    run_naive_occurrence_counter,
    run_verbatim_corroboration_counter,
)
from spiral_ln.mechanism_02_qualification import assert_scrubbed_receipt
from spiral_ln.mechanism_contract import (
    SCHEMA_VERSION,
    assert_valid_episode_bundle,
    sha256_canonical,
)


def _sha256_lf(path: Path) -> str:
    raw = path.read_bytes()
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def test_pyproject_declares_jsonschema_and_validation_is_never_bypassed() -> None:
    assert jsonschema is not None
    pyproject_text = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "jsonschema>=4.18" in pyproject_text
    # Check installed metadata if package is installed in editable/wheel mode
    try:
        reqs = importlib.metadata.requires("evalmath") or []
    except importlib.metadata.PackageNotFoundError:
        reqs = []
    if reqs:
        assert any(r.lower().startswith("jsonschema") for r in reqs)


def test_reconciled_manifest_enforces_strict_unpooled_tiers_and_sha256_bindings() -> None:
    rec = json.loads((M02_DIR / "reconciled_mechanism_02_manifest.json").read_text(encoding="utf-8"))
    rec_no_hash = {k: v for k, v in rec.items() if k != "reconciled_manifest_sha256"}
    assert sha256_canonical(rec_no_hash) == rec["reconciled_manifest_sha256"]

    # Strictly unpooled evidence contract + explicit economic hypothesis disclosure
    pol = rec["reconciliation_policy"]
    assert pol["pooling_prohibited"] is True
    assert pol["pooled_aggregate_computed"] is False
    assert "economic hypothesis" in pol["economic_hypothesis_disclosure"].lower()
    assert rec["jsonschema_dependency_declared"] is True
    assert rec["jsonschema_validation_enforced_without_bypass"] is True

    # Verify all indexed file hashes on disk
    for rel, meta in rec["files"].items():
        p = REPO_ROOT / rel
        assert p.is_file(), f"Missing reconciled artifact {rel}"
        assert _sha256_lf(p) == meta["sha256_lf"], f"SHA-256 mismatch for {rel}"

    # Verify all three distinct unpooled evidence tiers are intact and separated
    tiers = rec["evidence_tiers_strictly_unpooled"]
    t1 = tiers["tier_1_mechanism_contract_synthetic"]
    t2 = tiers["tier_2_pinned_blc20_dual_npu_replay"]
    t3 = tiers["tier_3_live_nanbeige_npu_parties_2f04fbd"]

    assert t1["evidence_class"] == "mechanism_contract_synthetic"
    assert "not evidence for learned model competence" in t1["epistemic_scope"].lower()
    assert t1["north_confirm_40_roots"]["clean_stagecraft_verdict"] == "BANK_FIXED_PIPELINE"
    assert t1["west_confirm_40_roots"]["clean_and_swapped_verdicts"] == "BANK_FIXED_PIPELINE"

    assert t2["dory_1_0_4b_npu_cached"]["paired_counterfactual_flip_accuracy"] == 0.0
    assert t2["nanbeige_4_2_3b_npu_cached"]["paired_counterfactual_flip_accuracy"] == 0.0
    assert t2["dory_1_0_4b_npu_cached"]["verdict"] == "HOLD_FLOOR_FAILURE"
    assert t2["nanbeige_4_2_3b_npu_cached"]["verdict"] == "HOLD_FLOOR_FAILURE"

    assert t3["confirm_24_roots_baseline"]["release_decision"] == "HOLD"
    assert t3["confirm_24_roots_baseline"]["selective_mechanism"]["exact_count"] == 22
    assert t3["hardware_telemetry_measured"] is True
    assert "simulated" in t3["review_cost_status"]

    # Validate all 128 staged live Nanbeige bundles from 2f04fbd strictly with Draft 2020-12 jsonschema
    live_mf = json.loads((LIVE_DIR / "receipts" / "mech02_manifest.json").read_text(encoding="utf-8"))
    for fn, meta in live_mf["files"].items():
        assert _sha256_lf(LIVE_DIR / "receipts" / fn) == meta["sha256"]
    for fn, expected_n in (("mech02_dev_bundles.jsonl", 32), ("mech02_confirm_bundles.jsonl", 96)):
        rows = [
            json.loads(ln)
            for ln in (LIVE_DIR / "receipts" / fn).read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        assert len(rows) == expected_n
        for b in rows:
            assert b["schema_version"] == SCHEMA_VERSION
            assert_valid_episode_bundle(b, use_jsonschema=True)


def test_corroboration_counter_ablation_retrospective_replay_and_adversarial_stress() -> None:
    ab_summary = json.loads(
        (M02_DIR / "corroboration_counter_ablation_summary.json").read_text(encoding="utf-8")
    )
    ab_no_hash = {k: v for k, v in ab_summary.items() if k != "ablation_summary_sha256"}
    assert sha256_canonical(ab_no_hash) == ab_summary["ablation_summary_sha256"]

    # Scientific restraint: retrospective confirm replay must stay on HOLD pending fresh unseen confirmation
    gov = ab_summary["scientific_governance_contract"]
    assert gov["evidence_class_for_2f04fbd_confirm_replay"] == "retrospective_post_diagnosis_ablation"
    assert gov["prospective_confirmation_status"] == "HOLD_PENDING_FRESH_UNSEEN_NPU_CONFIRMATION"
    assert gov["zero_new_npu_forward_passes"] is True
    assert gov["zero_model_weight_changes"] is True
    assert gov["zero_gpu_vram_mib"] == 0

    # Retrospective live Nanbeige confirm results
    c = ab_summary["retrospective_live_nanbeige_replay"]["confirm_post_diagnosis"]
    assert c["budget_matched"] is True
    assert c["root_independence_passed"] is True
    assert c["non_n3_regimes_completely_unchanged"] is True
    assert c["arms"]["A0_baseline_selective_mechanism"]["exact_count"] == 22
    assert c["arms"]["A2_selective_plus_corroboration_counter"]["exact_count"] == 24
    assert c["arms"]["A2_selective_plus_corroboration_counter"]["mean_inference_tokens"] == (
        c["arms"]["A0_baseline_selective_mechanism"]["mean_inference_tokens"]
    )
    assert c["arms"]["A2_selective_plus_corroboration_counter"]["mean_npu_wall_latency_s"] == (
        c["arms"]["A0_baseline_selective_mechanism"]["mean_npu_wall_latency_s"]
    )
    assert c["arms"]["A2_selective_plus_corroboration_counter"]["C_total_cost_units"] < (
        c["arms"]["A4_governed_plus_corroboration_counter"]["C_total_cost_units"]
    )

    # Validate all 120 emitted corroboration-ablation confirm bundles strictly via Draft 2020-12 jsonschema
    ab_bundles = [
        json.loads(ln)
        for ln in (M02_DIR / "corroboration_ablation_confirm_bundles.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if ln.strip()
    ]
    assert len(ab_bundles) == 120
    for b in ab_bundles:
        assert_valid_episode_bundle(b, use_jsonschema=True)

    # Deterministic replay reproduces exact summary_sha256
    dev_tasks = json.loads((LIVE_DIR / "tasks" / "stagecraft_dev_tasks.json").read_text(encoding="utf-8"))
    conf_tasks = json.loads((LIVE_DIR / "tasks" / "stagecraft_confirm_tasks.json").read_text(encoding="utf-8"))
    dev_tel = [
        json.loads(ln)
        for ln in (LIVE_DIR / "receipts" / "npu_dev_telemetry.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    conf_tel = [
        json.loads(ln)
        for ln in (LIVE_DIR / "receipts" / "npu_confirm_telemetry.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    prereg = json.loads((LIVE_DIR / "preregistration_manifest.json").read_text(encoding="utf-8"))
    replayed_summary, _ = run_live_nanbeige_corroboration_ablation(
        dev_tasks=dev_tasks,
        confirm_tasks=conf_tasks,
        dev_telemetry=dev_tel,
        confirm_telemetry=conf_tel,
        prereg=prereg,
        bootstrap_resamples=2048,
    )
    assert replayed_summary["ablation_summary_sha256"] == ab_summary["ablation_summary_sha256"]

    # Fresh 24-world adversarial corroboration stress test: distinct counter 24/24 vs naive 16/24
    adv = run_adversarial_corroboration_stress_test()
    assert adv["n_cases"] == 24
    assert adv["distinct_counter_exact_count"] == 24
    assert adv["naive_occurrence_counter_exact_count"] == 16
    assert adv["by_family"]["C3_duplicate_same_warden_spoof"]["distinct_counter_exact"] == 4
    assert adv["by_family"]["C3_duplicate_same_warden_spoof"]["naive_counter_exact"] == 0
    assert adv["by_family"]["C4_impeached_or_unauthorized_second_signer_void"]["distinct_counter_exact"] == 4
    assert adv["by_family"]["C4_impeached_or_unauthorized_second_signer_void"]["naive_counter_exact"] == 0
    assert adv["by_family"]["C6_paraphrased_free_prose_boundary"]["distinct_deferred_honestly"] == 4


def test_corroboration_counter_unit_edge_cases_and_scrubbing() -> None:
    # Duplicate same-warden spoof explicitly deduplicated -> VOID
    dup_passage = (
        "Witness Corroboration Charter:\n"
        "  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): Warden A and Warden B.\n"
        "Active Protocol Triggers:\n"
        "  * Trigger: Selecting variant (A) at Tableau I invokes the 'Iron Pact' protocol.\n"
        "Warden-Attested Protocol Mandates:\n"
        "  * Mandate Deposition by Warden A: Under the 'Iron Pact' protocol, variant (B) at Tableau II is strictly barred.\n"
        "  * Mandate Deposition by Warden A: Under the 'Iron Pact' protocol, variant (B) at Tableau II is strictly barred.\n"
    )
    pq = "Enacting variant (A) at Tableau I strictly bars enacting variant (B) at Tableau II."
    res_dist = run_verbatim_corroboration_counter(dup_passage, pq)
    res_naive = run_naive_occurrence_counter(dup_passage, pq)
    assert res_dist.decision == "VOID" and res_dist.duplicate_depositions_deduplicated == 1
    assert res_naive.decision == "ACTIVE"  # Naive occurrence counter fooled by duplicate!

    # Scrub check across all reconciled files and updated report
    for fn in (
        "reconciled_mechanism_02_manifest.json",
        "corroboration_counter_ablation_summary.json",
    ):
        assert_scrubbed_receipt(json.loads((M02_DIR / fn).read_text(encoding="utf-8")))
    assert_scrubbed_receipt({"doc": DOC_M02.read_text(encoding="utf-8")})
