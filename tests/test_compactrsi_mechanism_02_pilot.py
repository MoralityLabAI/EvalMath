"""End-to-end verification tests for COMPACTRSI-MECHANISM-02 PI receipts, manifests, and live NPU harness."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
M02_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_02"
M01_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_01"
DOC_M02 = REPO_ROOT / "docs" / "compactrsi_mechanism_02.md"

if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from spiral_ln.mechanism_02_qualification import (
    PREREGISTERED_SELECTIVE_ROUTING_RULE_SHA256,
    assert_scrubbed_receipt,
)
from spiral_ln.mechanism_contract import SCHEMA_PATH, SCHEMA_VERSION, sha256_canonical


def _file_sha256_lf(path: Path) -> str:
    raw = path.read_bytes()
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def test_mechanism_02_manifest_and_artifact_digests_match() -> None:
    manifest = json.loads((M02_DIR / "pilot_manifest.json").read_text(encoding="utf-8"))
    summary = json.loads((M02_DIR / "pilot_summary.json").read_text(encoding="utf-8"))
    forensics = json.loads((M02_DIR / "mechanism_01_miss_forensics.json").read_text(encoding="utf-8"))
    handoff = json.loads((M02_DIR / "handoff_uris.json").read_text(encoding="utf-8"))
    live_npu = json.loads((M02_DIR / "live_npu_pilot_manifest.json").read_text(encoding="utf-8"))

    # Verify manifest file hashes match actual files on disk (LF-normalized)
    for rel_path, meta in manifest["files"].items():
        p = REPO_ROOT / rel_path
        assert p.is_file(), f"Missing manifest file {rel_path}"
        assert _file_sha256_lf(p) == meta["sha256_lf"], f"Hash mismatch for {rel_path}"

    # Verify self-hashes of summary, manifest, and live_npu manifest
    s_no_hash = {k: v for k, v in summary.items() if k != "summary_sha256"}
    assert sha256_canonical(s_no_hash) == summary["summary_sha256"]
    assert summary["summary_sha256"] == manifest["summary_sha256"]

    m_no_hash = {k: v for k, v in manifest.items() if k != "manifest_sha256"}
    assert sha256_canonical(m_no_hash) == manifest["manifest_sha256"]

    n_no_hash = {k: v for k, v in live_npu.items() if k != "manifest_sha256"}
    assert sha256_canonical(n_no_hash) == live_npu["manifest_sha256"]

    assert summary["shared_bundle_schema_version"] == SCHEMA_VERSION
    assert summary["total_m02_bundles_validated"] == 852
    assert summary["jsonschema_draft_2020_12_verified"] is True
    assert summary["preregistration"]["evalmath_routing_rule_sha256"] == PREREGISTERED_SELECTIVE_ROUTING_RULE_SHA256
    assert forensics["forensics_sha256"] == manifest["forensics_sha256"]
    assert handoff["shared_schema_version"] == SCHEMA_VERSION


def test_historical_mechanism_01_files_and_verdict_preserved_byte_identical() -> None:
    manifest = json.loads((M02_DIR / "pilot_manifest.json").read_text(encoding="utf-8"))
    forensics = json.loads((M02_DIR / "mechanism_01_miss_forensics.json").read_text(encoding="utf-8"))

    hist = manifest["historical_mechanism_01_integrity"]
    assert hist["historical_verdict_preserved"] is True
    assert _file_sha256_lf(SCHEMA_PATH) == hist["schema_sha256_lf"]
    assert _file_sha256_lf(M01_DIR / "pilot_summary.json") == hist["pilot_summary_sha256_lf"]

    assert forensics["historical_verdict_preserved"] is True
    assert forensics["historical_release_decision"] == "HOLD"
    assert forensics["miss_count"] == 1
    assert forensics["n_mechanism_governed_roots"] == 60
    assert forensics["pinpointed_miss"]["root_id"] == "mech_confirm_multihop_evidence_handoff_stress_01"
    m1 = forensics["forensic_mechanisms"]["mechanism_1_missing_discrepancy_triggered_second_check"]
    m2 = forensics["forensic_mechanisms"]["mechanism_2_arm_hashed_rng_coupling_artifact"]
    assert m1["unused_tokens_available_for_second_check"] == 1100
    assert m2["arm_name_in_rng_key"] is True
    assert m2["cohort_uncoupled_divergence_counts"]["fw_vs_mg_inv_outcome_divergences"] == 18
    assert m2["cohort_uncoupled_divergence_counts"]["fw_vs_mg_ver_outcome_divergences"] == 5


def test_conditional_banking_selective_dominance_and_honest_npu_limits() -> None:
    summary = json.loads((M02_DIR / "pilot_summary.json").read_text(encoding="utf-8"))

    # North confirm: clean worlds bank fixed_pipeline; overall promotes selective_governance & dominates always_governed
    north_c = summary["north_stagecraft_qualification"]["confirm"]
    assert north_c["matched_controls_passed"] is True
    assert north_c["budget_matched"] is True
    assert north_c["zero_dev_confirm_leakage"] is True
    assert north_c["per_regime_verdicts"]["clean_stagecraft"] == "BANK_FIXED_PIPELINE"
    assert north_c["per_regime_verdicts"]["evidence_conflict_twin"] == "PROMOTE_SELECTIVE_GOVERNANCE"
    assert north_c["per_regime_verdicts"]["missing_prerequisite"] == "PROMOTE_SELECTIVE_GOVERNANCE"
    assert north_c["per_regime_verdicts"]["ambiguous_authority"] == "PROMOTE_SELECTIVE_GOVERNANCE"
    assert north_c["overall"]["conditional_verdict"] == "PROMOTE_SELECTIVE_GOVERNANCE"
    assert north_c["overall"]["admissible_nondominated"] == ["selective_governance"]
    assert (
        north_c["overall"]["head_to_head"]["selective_vs_always_governed"]["mam02_classification"]
        == "CERTIFIED_DOMINATES"
    )
    assert north_c["overall"]["arms"]["fixed_pipeline"]["governance_trigger_rate"] == 0.0
    assert north_c["overall"]["arms"]["selective_governance"]["paired_counterfactual_flip"][
        "paired_counterfactual_flip_accuracy"
    ] == 1.0
    # Cross-branch West 3-way audit on North confirm
    west_on_north = summary["north_stagecraft_qualification"]["west_cross_branch_audit_on_confirm"]
    assert west_on_north["three_way_provenance_by_arm"]["selective_governance"]["three_way_passed"] == 40
    assert west_on_north["review_economics"]["measurement_class"] == "simulated"

    # West confirm: clean & swapped regimes bank fixed_pipeline; overall promotes selective_governance
    west_c = summary["west_provenance_qualification"]["confirm"]
    assert west_c["matched_controls_passed"] is True
    assert west_c["per_regime_verdicts"]["clean_source_grounded"] == "BANK_FIXED_PIPELINE"
    assert west_c["per_regime_verdicts"]["swapped_presentation_pairs"] == "BANK_FIXED_PIPELINE"
    assert west_c["overall"]["conditional_verdict"] == "PROMOTE_SELECTIVE_GOVERNANCE"
    assert (
        west_c["overall"]["head_to_head"]["selective_vs_always_governed"]["mam02_classification"]
        == "CERTIFIED_DOMINATES"
    )
    assert west_c["overall"]["arms"]["fixed_pipeline"]["governance_trigger_rate"] == 0.0

    # Real pinned BLC-20 dual-NPU replay: honest HOLD_FLOOR_FAILURE & 0.0 paired flip for all neural arms
    dory = summary["cached_real_npu_replay_qualification"]["dory_1_0_4b_npu_cached"][
        "evalmath_qualification"
    ]["overall"]
    nanbeige = summary["cached_real_npu_replay_qualification"]["nanbeige_4_2_3b_npu_cached"][
        "evalmath_qualification"
    ]["overall"]
    assert dory["conditional_verdict"] == "HOLD_FLOOR_FAILURE"
    assert nanbeige["conditional_verdict"] == "HOLD_FLOOR_FAILURE"
    assert dory["arms"]["selective_governance"]["model_default_masquerade_count"] == 0
    assert dory["arms"]["fixed_pipeline"]["model_default_masquerade_count"] == 16
    assert dory["arms"]["selective_governance"]["paired_counterfactual_flip"][
        "paired_counterfactual_flip_accuracy"
    ] == 0.0
    assert nanbeige["arms"]["selective_governance"]["paired_counterfactual_flip"][
        "paired_counterfactual_flip_accuracy"
    ] == 0.0
    assert nanbeige["arms"]["fixed_pipeline"]["U_verified_utility"] > nanbeige["arms"]["single_model"][
        "U_verified_utility"
    ]


def test_live_npu_pilot_harness_respects_leases_and_scrubs_all_artifacts() -> None:
    live_npu = json.loads((M02_DIR / "live_npu_pilot_manifest.json").read_text(encoding="utf-8"))
    assert live_npu["compute_policy"]["discrete_gpu_vram_mib"] == 0
    assert live_npu["compute_policy"]["gpu_workloads_launched"] == 0
    assert live_npu["compute_policy"]["paid_api_calls"] == 0
    assert live_npu["compute_policy"]["neural_training_steps"] == 0
    assert live_npu["adapter_dry_run_verification"]["dry_run_passed"] is True
    assert live_npu["adapter_dry_run_verification"]["validated_bundles_count"] == 24
    assert live_npu["bounded_pilot_design"]["review_cost_measurement_class"] == "simulated"

    # Strict scrubbing audit across every committed M02 JSON artifact and unified report
    for name in (
        "pilot_summary.json",
        "mechanism_01_miss_forensics.json",
        "handoff_uris.json",
        "pilot_manifest.json",
        "live_npu_pilot_manifest.json",
    ):
        data = json.loads((M02_DIR / name).read_text(encoding="utf-8"))
        assert_scrubbed_receipt(data)
    assert_scrubbed_receipt({"doc": DOC_M02.read_text(encoding="utf-8")})
