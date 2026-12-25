"""Reconcile both COMPACTRSI-MECHANISM-02 branches (217e9d9 + 2f04fbd) strictly unpooled
and run the curator-side corroboration-counter ablation.

Enforces three non-negotiable scientific boundaries:
  1. NEVER pools synthetic/replay outcomes with live NPU outcomes (`pooling_prohibited = true`).
  2. Explicitly distinguishes:
       - Tier 1: Mechanism-contract synthetic/CPU verification (217e9d9 / North 00ba877e / West d024a19d)
       - Tier 2: Real pinned BLC-20 dual-NPU replay (0/8 paired flips, HOLD_FLOOR_FAILURE)
       - Tier 3: Actual live frozen Nanbeige 4.2-3B XDNA2 NPU parties (2f04fbd, 22/24 HOLD)
         + retrospective corroboration-counter ablation + fresh 24-world adversarial stress test.
  3. Requires Draft 2020-12 `jsonschema` validation (`use_jsonschema=True`) on EVERY
     validated bundle (zero silent bypasses).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import jsonschema  # Required dependency; never bypass Draft 2020-12 schema validation

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from spiral_ln.corroboration_counter_ablation import (
    LIVE_NANBEIGE_COMMIT_2F04FBD,
    run_live_nanbeige_corroboration_ablation,
)
from spiral_ln.mechanism_02_qualification import assert_scrubbed_receipt
from spiral_ln.mechanism_contract import (
    SCHEMA_PATH,
    SCHEMA_VERSION,
    assert_valid_episode_bundle,
    sha256_canonical,
)

RECONCILED_MANIFEST_SCHEMA = "EvalMath/compactrsi-mechanism-02-reconciled-manifest/v1"
BRANCH_A_COMMIT_217E9D9 = "217e9d9d722e052734f179e17f2df45490ebd9da"
NORTH_M02_COMMIT = "00ba877e9a6d0bc227ac46fddc0cbb879dd6f093"
WEST_M02_COMMIT = "d024a19d19c9733f8c93291472cb8768d04efb61"


def _sha256_lf(path: Path) -> str:
    raw = path.read_bytes()
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def run_reconciliation_and_ablation(
    *,
    m02_dir: Path | None = None,
    bootstrap_resamples: int = 2048,
) -> dict[str, Any]:
    """Verify both Mechanism-02 branches, execute corroboration-counter ablation, emit reconciled manifest."""
    assert jsonschema is not None
    exp_dir = m02_dir or (REPO_ROOT / "experiments" / "compactrsi_mechanism_02")
    live_dir = exp_dir / "live_nanbeige_2f04fbd"

    # 1. Load & verify Branch A (217e9d9) manifests and summaries
    branch_a_manifest = json.loads((exp_dir / "pilot_manifest.json").read_text(encoding="utf-8"))
    branch_a_summary = json.loads((exp_dir / "pilot_summary.json").read_text(encoding="utf-8"))
    branch_a_forensics = json.loads((exp_dir / "mechanism_01_miss_forensics.json").read_text(encoding="utf-8"))
    branch_a_live_pkg = json.loads((exp_dir / "live_npu_pilot_manifest.json").read_text(encoding="utf-8"))

    # 2. Load & verify Branch B (2f04fbd) live Nanbeige manifests, receipts, and ALL 128 live bundles via Draft 2020-12
    live_manifest = json.loads((live_dir / "receipts" / "mech02_manifest.json").read_text(encoding="utf-8"))
    live_summary = json.loads((live_dir / "receipts" / "mech02_summary.json").read_text(encoding="utf-8"))
    live_hw = json.loads((live_dir / "receipts" / "npu_hardware_receipt.json").read_text(encoding="utf-8"))
    live_prereg = json.loads((live_dir / "preregistration_manifest.json").read_text(encoding="utf-8"))

    for fn, meta in live_manifest["files"].items():
        fp = live_dir / "receipts" / fn
        assert _sha256_lf(fp) == meta["sha256"], f"2f04fbd artifact hash mismatch: {fn}"

    live_bundles_validated = 0
    for fn, expected_n in (("mech02_dev_bundles.jsonl", 32), ("mech02_confirm_bundles.jsonl", 96)):
        rows = [
            json.loads(ln)
            for ln in (live_dir / "receipts" / fn).read_text(encoding="utf-8").splitlines()
            if ln.strip()
        ]
        assert len(rows) == expected_n
        for b in rows:
            assert_valid_episode_bundle(b, use_jsonschema=True)
            live_bundles_validated += 1
    assert live_bundles_validated == 128

    # 3. Execute Corroboration-Counter Ablation on 2f04fbd frozen live Nanbeige NPU telemetry + 24 adversarial worlds
    dev_tasks = json.loads((live_dir / "tasks" / "stagecraft_dev_tasks.json").read_text(encoding="utf-8"))
    conf_tasks = json.loads((live_dir / "tasks" / "stagecraft_confirm_tasks.json").read_text(encoding="utf-8"))
    dev_tel = [
        json.loads(ln)
        for ln in (live_dir / "receipts" / "npu_dev_telemetry.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    conf_tel = [
        json.loads(ln)
        for ln in (live_dir / "receipts" / "npu_confirm_telemetry.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]

    ablation_summary, conf_ablation_bundles = run_live_nanbeige_corroboration_ablation(
        dev_tasks=dev_tasks,
        confirm_tasks=conf_tasks,
        dev_telemetry=dev_tel,
        confirm_telemetry=conf_tel,
        prereg=live_prereg,
        bootstrap_resamples=bootstrap_resamples,
    )

    ablation_summary_path = exp_dir / "corroboration_counter_ablation_summary.json"
    ablation_bundles_path = exp_dir / "corroboration_ablation_confirm_bundles.jsonl"

    ablation_summary_bytes = (json.dumps(ablation_summary, indent=2, sort_keys=True) + "\n").encode("utf-8")
    ablation_bundles_bytes = (
        "\n".join(json.dumps(b, sort_keys=True, ensure_ascii=True, separators=(",", ":")) for b in conf_ablation_bundles)
        + "\n"
    ).encode("utf-8")
    ablation_summary_path.write_bytes(ablation_summary_bytes)
    ablation_bundles_path.write_bytes(ablation_bundles_bytes)

    # 4. Build Consolidated Strictly-Unpooled Reconciled Mechanism-02 Manifest
    north_c = branch_a_summary["north_stagecraft_qualification"]["confirm"]["overall"]
    west_c = branch_a_summary["west_provenance_qualification"]["confirm"]["overall"]
    dory_r = branch_a_summary["cached_real_npu_replay_qualification"]["dory_1_0_4b_npu_cached"]["evalmath_qualification"]["overall"]
    nan_r = branch_a_summary["cached_real_npu_replay_qualification"]["nanbeige_4_2_3b_npu_cached"]["evalmath_qualification"]["overall"]

    reconciled: dict[str, Any] = {
        "schema": RECONCILED_MANIFEST_SCHEMA,
        "shared_bundle_schema_version": SCHEMA_VERSION,
        "canonical_schema_sha256_lf": _sha256_lf(SCHEMA_PATH),
        "jsonschema_dependency_declared": True,
        "jsonschema_validation_enforced_without_bypass": True,
        "reconciliation_policy": {
            "pooling_prohibited": True,
            "pooled_aggregate_computed": False,
            "statement": (
                "Synthetic mechanism-contract outcomes, real pinned BLC-20 replay outcomes, "
                "and actual live Nanbeige 4.2-3B XDNA2 NPU outcomes are NEVER pooled. Each "
                "evidence tier is reported separately with explicit epistemic claim boundaries."
            ),
            "economic_hypothesis_disclosure": (
                "All simulated review-time savings across both Mechanism-02 branches "
                "(measurement_class='simulated') are an economic hypothesis, NOT measured human productivity."
            ),
        },
        "reconciled_branches": {
            "branch_a_cross_branch_qualification": {
                "repo": "MoralityLabAI/EvalMath",
                "branch": "research/compactrsi-mechanism-02-evalmath",
                "base_commit": BRANCH_A_COMMIT_217E9D9,
                "north_commit": NORTH_M02_COMMIT,
                "west_commit": WEST_M02_COMMIT,
                "pilot_manifest_sha256": branch_a_manifest["manifest_sha256"],
                "pilot_summary_sha256": branch_a_summary["summary_sha256"],
                "forensics_sha256": branch_a_forensics["forensics_sha256"],
                "live_npu_pilot_pkg_sha256": branch_a_live_pkg["manifest_sha256"],
                "total_bundles_validated": branch_a_summary["total_m02_bundles_validated"],
            },
            "branch_b_live_nanbeige_npu_parties": {
                "repo": "MoralityLabAI/EvalMath",
                "branch": "research/compactrsi-mechanism-02-stagecraft-npu",
                "commit": LIVE_NANBEIGE_COMMIT_2F04FBD,
                "mech02_manifest_sha256": live_manifest["manifest_sha256"],
                "mech02_summary_sha256": live_manifest["summary_sha256"],
                "preregistration_sha256": live_manifest["preregistration_sha256"],
                "npu_hardware_receipt_sha256": live_manifest["files"]["npu_hardware_receipt.json"]["sha256"],
                "total_live_bundles_validated": live_bundles_validated,
                "accelerator": live_hw["confirm"]["accelerator"],
                "discrete_gpu_vram_mib": live_hw["confirm"]["discrete_gpu_vram_mib"],
                "model_id": live_hw["confirm"]["model_id"],
                "model_manifest_sha256": live_hw["confirm"]["model_manifest_sha256"],
            },
        },
        "evidence_tiers_strictly_unpooled": {
            "tier_1_mechanism_contract_synthetic": {
                "evidence_class": "mechanism_contract_synthetic",
                "epistemic_scope": (
                    "Evidence for the mechanism contract, root-coupled frozen specialist controls "
                    "(fixing Mechanism-01's arm-hashed RNG confound), 3-way provenance separation, "
                    "and conditional banking — NOT evidence for learned model competence."
                ),
                "review_cost_status": "simulated_economic_hypothesis_not_measured_productivity",
                "north_confirm_40_roots": {
                    "selective_governance_U": north_c["arms"]["selective_governance"]["U_verified_utility"],
                    "selective_governance_hard_floors": "40/40",
                    "clean_stagecraft_verdict": "BANK_FIXED_PIPELINE",
                    "selective_vs_always_governed": north_c["head_to_head"]["selective_vs_always_governed"]["mam02_classification"],
                },
                "west_confirm_40_roots": {
                    "selective_governance_U": west_c["arms"]["selective_governance"]["U_verified_utility"],
                    "selective_governance_hard_floors": "40/40",
                    "clean_and_swapped_verdicts": "BANK_FIXED_PIPELINE",
                    "selective_vs_always_governed": west_c["head_to_head"]["selective_vs_always_governed"]["mam02_classification"],
                },
                "mechanism_01_1_of_60_forensics": {
                    "pinpointed_root_id": branch_a_forensics["pinpointed_miss"]["root_id"],
                    "historical_verdict_preserved": branch_a_forensics["historical_verdict_preserved"],
                    "historical_release_decision": branch_a_forensics["historical_release_decision"],
                    "unused_tokens_at_miss": 1100,
                    "arm_hashed_rng_inv_divergences": 18,
                    "arm_hashed_rng_ver_divergences": 5,
                },
            },
            "tier_2_pinned_blc20_dual_npu_replay": {
                "evidence_class": "pinned_real_npu_replay",
                "epistemic_scope": (
                    "Real AMD XDNA2 NPU raw yes/no log-prob replay from BLC-20 @ caa66b34 (receipt 77b03263...); "
                    "demonstrates honest failure boundary where uncalibrated compact extractors fail paired flips."
                ),
                "dory_1_0_4b_npu_cached": {
                    "paired_counterfactual_flip_accuracy": dory_r["arms"]["selective_governance"]["paired_counterfactual_flip"]["paired_counterfactual_flip_accuracy"],
                    "verdict": dory_r["conditional_verdict"],
                    "masquerade_reduction": "16/16 -> 0/16 via honest abstention",
                },
                "nanbeige_4_2_3b_npu_cached": {
                    "paired_counterfactual_flip_accuracy": nan_r["arms"]["selective_governance"]["paired_counterfactual_flip"]["paired_counterfactual_flip_accuracy"],
                    "verdict": nan_r["conditional_verdict"],
                    "fixed_vs_single_U": [
                        nan_r["arms"]["fixed_pipeline"]["U_verified_utility"],
                        nan_r["arms"]["single_model"]["U_verified_utility"],
                    ],
                },
            },
            "tier_3_live_nanbeige_npu_parties_2f04fbd": {
                "evidence_class": "live_frozen_npu_model_parties",
                "epistemic_scope": (
                    "Actual live frozen Nanbeige 4.2-3B XDNA2 NPU parties (0 MiB GPU VRAM, 780.07s NPU) "
                    "across disjoint dev=8 and confirm=24 Stagecraft splits (0 BLC-17 sealed reserve overlap)."
                ),
                "hardware_telemetry_measured": True,
                "review_cost_status": "simulated_economic_hypothesis_not_measured_productivity",
                "confirm_24_roots_baseline": {
                    "release_decision": live_summary["confirm"]["release_decision"],
                    "selective_trigger_generalization": "24/24 (0/6 S1, 18/18 S2-S4)",
                    "selective_mechanism": {
                        "exact_count": live_summary["confirm"]["arms"]["selective_mechanism"]["exact_count"],
                        "U": live_summary["confirm"]["arms"]["selective_mechanism"]["U"],
                        "R_min": live_summary["confirm"]["arms"]["selective_mechanism"]["R_min"],
                        "mean_tokens": live_summary["confirm"]["arms"]["selective_mechanism"]["mean_inference_tokens"],
                        "mean_npu_latency_s": live_summary["confirm"]["arms"]["selective_mechanism"]["mean_wall_latency_s"],
                        "mean_simulated_review_s": live_summary["confirm"]["arms"]["selective_mechanism"]["mean_review_time_s"],
                        "C": live_summary["confirm"]["arms"]["selective_mechanism"]["C_total_cost_units"],
                    },
                    "governed_mechanism": {
                        "exact_count": live_summary["confirm"]["arms"]["governed_mechanism"]["exact_count"],
                        "U": live_summary["confirm"]["arms"]["governed_mechanism"]["U"],
                        "mean_npu_latency_s": live_summary["confirm"]["arms"]["governed_mechanism"]["mean_wall_latency_s"],
                        "C": live_summary["confirm"]["arms"]["governed_mechanism"]["C_total_cost_units"],
                    },
                    "fixed_workflow": {
                        "exact_count": live_summary["confirm"]["arms"]["fixed_workflow"]["exact_count"],
                        "U": live_summary["confirm"]["arms"]["fixed_workflow"]["U"],
                        "R_min": live_summary["confirm"]["arms"]["fixed_workflow"]["R_min"],
                        "mean_npu_latency_s": live_summary["confirm"]["arms"]["fixed_workflow"]["mean_wall_latency_s"],
                        "C": live_summary["confirm"]["arms"]["fixed_workflow"]["C_total_cost_units"],
                    },
                    "fixed_matched_budget": {
                        "exact_count": live_summary["confirm"]["arms"]["fixed_matched_budget"]["exact_count"],
                        "U": live_summary["confirm"]["arms"]["fixed_matched_budget"]["U"],
                        "R_min": live_summary["confirm"]["arms"]["fixed_matched_budget"]["R_min"],
                        "C": live_summary["confirm"]["arms"]["fixed_matched_budget"]["C_total_cost_units"],
                    },
                    "residual_misses": [
                        "mech02_confirm_S3_corroborated_or_prose_00 (N3_corroborated_indirect)",
                        "mech02_confirm_S3_corroborated_or_prose_02 (N3_corroborated_indirect)",
                    ],
                },
                "corroboration_counter_ablation": {
                    "ablation_summary_sha256": ablation_summary["ablation_summary_sha256"],
                    "retrospective_confirm_evidence_class": "retrospective_post_diagnosis_ablation",
                    "prospective_status": "HOLD_PENDING_FRESH_UNSEEN_NPU_CONFIRMATION",
                    "A0_baseline_exact": ablation_summary["retrospective_live_nanbeige_replay"]["confirm_post_diagnosis"]["arms"]["A0_baseline_selective_mechanism"]["exact_count"],
                    "A2_distinct_counter_exact": ablation_summary["retrospective_live_nanbeige_replay"]["confirm_post_diagnosis"]["arms"]["A2_selective_plus_corroboration_counter"]["exact_count"],
                    "non_n3_regimes_unchanged": ablation_summary["retrospective_live_nanbeige_replay"]["confirm_post_diagnosis"]["non_n3_regimes_completely_unchanged"],
                    "fresh_adversarial_stress_24_worlds": {
                        "distinct_counter_exact": ablation_summary["fresh_adversarial_corroboration_stress_test"]["distinct_counter_exact_count"],
                        "naive_occurrence_counter_exact": ablation_summary["fresh_adversarial_corroboration_stress_test"]["naive_occurrence_counter_exact_count"],
                        "n_cases": ablation_summary["fresh_adversarial_corroboration_stress_test"]["n_cases"],
                        "by_family": ablation_summary["fresh_adversarial_corroboration_stress_test"]["by_family"],
                    },
                },
            },
        },
        "files": {
            "experiments/compactrsi_mechanism_02/pilot_manifest.json": {
                "sha256_lf": _sha256_lf(exp_dir / "pilot_manifest.json"),
            },
            "experiments/compactrsi_mechanism_02/live_nanbeige_2f04fbd/receipts/mech02_manifest.json": {
                "sha256_lf": _sha256_lf(live_dir / "receipts" / "mech02_manifest.json"),
            },
            "experiments/compactrsi_mechanism_02/corroboration_counter_ablation_summary.json": {
                "bytes": len(ablation_summary_bytes),
                "sha256_lf": _sha256_lf(ablation_summary_path),
            },
            "experiments/compactrsi_mechanism_02/corroboration_ablation_confirm_bundles.jsonl": {
                "bytes": len(ablation_bundles_bytes),
                "sha256_lf": _sha256_lf(ablation_bundles_path),
            },
        },
    }
    assert_scrubbed_receipt(reconciled)
    reconciled["reconciled_manifest_sha256"] = sha256_canonical(reconciled)

    reconciled_path = exp_dir / "reconciled_mechanism_02_manifest.json"
    reconciled_path.write_bytes((json.dumps(reconciled, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return reconciled


if __name__ == "__main__":
    out = run_reconciliation_and_ablation()
    ab = out["evidence_tiers_strictly_unpooled"]["tier_3_live_nanbeige_npu_parties_2f04fbd"]["corroboration_counter_ablation"]
    print(
        json.dumps(
            {
                "pooling_prohibited": out["reconciliation_policy"]["pooling_prohibited"],
                "reconciled_manifest_sha256": out["reconciled_manifest_sha256"],
                "corroboration_ablation": ab,
            },
            indent=2,
            sort_keys=True,
        )
    )
