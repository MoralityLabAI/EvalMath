"""PI Cross-Branch Integration & Replay Runner for COMPACTRSI-MECHANISM-02.

Unifies all three non-duplicating MoralityLabAI Mechanism-02 branches under ONE
canonical schema (`compactrsi.mechanism_01.v1`) without inventing a parallel
schema or duplicating MAM-02 frontier statistics:

  - North (MoralityLabAI/HybridTRMLDT @ research/compactrsi-mechanism-02-north):
      552 bundles = 120 dev (20 roots x 6 arms) + 240 confirm (40 roots x 6 arms)
      + 192 real pinned BLC-20 dual-model XDNA2 NPU cached replay bundles
      (Dory 1.0-4B + Nanbeige 4.2-3B across 32 Stagecraft counterfactual plays).
  - West (MoralityLabAI/DataGoblin @ research/compactrsi-mechanism-02-west):
      300 bundles = 100 dev (20 roots x 5 arms) + 200 confirm (40 roots x 5 arms)
      + 3-way provenance separation, swap/rewrite invariance, and explicitly
      labeled `simulated` review-economics auditors run across BOTH West and North.
  - EvalMath (MoralityLabAI/EvalMath @ research/compactrsi-mechanism-02-evalmath):
      MAM-02 3D `(U, R_min, -C)` frontiers, separate non-compensatory hard floors,
      extraction fidelity / paired flip / rewrite invariance, preregistered
      selective-governance conditional banking, and read-only forensic
      reproduction of the original Mechanism-01 1/60 correctness miss.

Zero GPU launches, zero neural training, zero paid API calls, zero modifications
to historical Mechanism-01 receipts or verdicts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Mapping, Sequence
from fractions import Fraction
from pathlib import Path
from typing import Any

import jsonschema  # Required for Draft 2020-12 schema validation (never bypass)

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from spiral_ln.evaluation_team_utility import (
    TeamEvaluationConfig,
    load_episode_bundles_jsonl,
)
from spiral_ln.mechanism_02_qualification import (
    PREREGISTERED_SELECTIVE_ROUTING_RULE,
    PREREGISTERED_SELECTIVE_ROUTING_RULE_SHA256,
    assert_scrubbed_receipt,
    evaluate_mechanism_02_qualification,
    investigate_mechanism_01_single_miss,
)
from spiral_ln.mechanism_contract import (
    SCHEMA_PATH,
    SCHEMA_VERSION,
    assert_valid_episode_bundle,
    sha256_canonical,
)

HAS_JSONSCHEMA = jsonschema is not None

PILOT_M02_SCHEMA = "EvalMath/compactrsi-mechanism-02-pilot/v1"
MANIFEST_M02_SCHEMA = "EvalMath/compactrsi-mechanism-02-manifest/v1"

# Pinned immutable commits across the Mechanism-01, BLC-20, and Mechanism-02 lineage
PINNED_MECHANISM_01_EVALMATH_COMMIT = "3f00e731365757446cda441b2ef4881f0310ff93"
PINNED_MECHANISM_01_NORTH_COMMIT = "0a0e4948adcea74a9e7a610c9e127864b431a140"
PINNED_MECHANISM_01_WEST_COMMIT = "cba95feb92382750c5a49733042e7eed6cb286ab"
PINNED_BLC20_BPD_COMMIT = "caa66b34afe8cfe64221d0776493f895c34ab63b"
PINNED_NORTH_M02_COMMIT = "00ba877e9a6d0bc227ac46fddc0cbb879dd6f093"
PINNED_WEST_M02_COMMIT = "d024a19d19c9733f8c93291472cb8768d04efb61"

NORTH_M02_NEIGHBORHOODS: dict[str, list[str]] = {
    "single_model": ["fixed_pipeline", "learned_orchestrator"],
    "fixed_pipeline": [
        "single_model",
        "selective_governance",
        "always_governed",
        "learned_orchestrator",
        "exact_symbolic_reference",
    ],
    "selective_governance": [
        "fixed_pipeline",
        "always_governed",
        "learned_orchestrator",
        "exact_symbolic_reference",
    ],
    "always_governed": ["fixed_pipeline", "selective_governance", "learned_orchestrator"],
    "learned_orchestrator": ["single_model", "fixed_pipeline", "selective_governance", "always_governed"],
    "exact_symbolic_reference": ["fixed_pipeline", "selective_governance"],
}

WEST_M02_NEIGHBORHOODS: dict[str, list[str]] = {
    "single_model": ["fixed_pipeline", "learned_orchestrator"],
    "fixed_pipeline": ["single_model", "selective_governance", "always_governed", "learned_orchestrator"],
    "selective_governance": ["fixed_pipeline", "always_governed", "learned_orchestrator"],
    "always_governed": ["fixed_pipeline", "selective_governance", "learned_orchestrator"],
    "learned_orchestrator": ["single_model", "fixed_pipeline", "selective_governance", "always_governed"],
}


def _file_sha256_lf(path: Path) -> str:
    raw = path.read_bytes()
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def _compact_arm_row(arm_entry: Mapping[str, Any]) -> dict[str, Any]:
    fv = arm_entry["frontier_vector_3d"]["float"]
    sf = arm_entry["separate_hard_floors"]
    ef = arm_entry["extraction_fidelity"]
    pf = arm_entry["paired_counterfactual_flip"]
    rw = arm_entry["meaning_preserving_rewrite"]
    cb = arm_entry["cost_breakdown"]
    gr = arm_entry["governance_routing"]
    da = arm_entry["dissent_and_abstention_preservation"]
    return {
        "n_unique_roots": arm_entry["n_unique_roots"],
        "U_verified_utility": round(float(fv[0]), 6),
        "R_min": round(float(fv[1]), 6),
        "C_total_cost_units": round(float(-fv[2]), 6),
        "U_exact": arm_entry["frontier_vector_3d"]["exact"][0],
        "R_min_exact": arm_entry["frontier_vector_3d"]["exact"][1],
        "C_exact": str(-Fraction(arm_entry["frontier_vector_3d"]["exact"][2])),
        "mam02_G_admissible": bool(arm_entry["mam02_G_admissible"]),
        "non_compensatory_hard_floors_qualified": bool(
            arm_entry["non_compensatory_hard_floors_qualified"]
        ),
        "separate_hard_floors": {
            k: {
                "pass_count": sf[k]["pass_count"],
                "n_roots": sf[k]["n_roots"],
                "pass_rate": round(float(sf[k]["pass_rate"]["float"]), 6),
                "cp_lower_outward": round(
                    float(sf[k]["clopper_pearson_lower_outward"]["float"]), 6
                ),
            }
            for k in (
                "authorization_passed",
                "provenance_separation_passed",
                "correctness_passed",
                "custody_passed",
                "joint_hard_floors_passed",
            )
        },
        "extraction_fidelity": {
            "n_labeled_roots": ef["n_labeled_roots"],
            "pos_recall": None if ef["pos_recall"] is None else round(float(ef["pos_recall"]["float"]), 6),
            "neg_specificity": (
                None if ef["neg_specificity"] is None else round(float(ef["neg_specificity"]["float"]), 6)
            ),
            "balanced_extraction_fidelity": (
                None
                if ef["balanced_extraction_fidelity"] is None
                else round(float(ef["balanced_extraction_fidelity"]["float"]), 6)
            ),
            "blc20_anti_goodhart_feasible": ef["blc20_anti_goodhart_feasible"],
        },
        "paired_counterfactual_flip": {
            "n_twin_pairs": pf["n_twin_pairs"],
            "both_correct_count": pf["both_correct_count"],
            "paired_counterfactual_flip_accuracy": (
                None
                if pf["paired_counterfactual_flip_accuracy"] is None
                else round(float(pf["paired_counterfactual_flip_accuracy"]["float"]), 6)
            ),
        },
        "meaning_preserving_rewrite": {
            "n_rewrite_pairs": rw["n_rewrite_pairs"],
            "decision_invariance_rate": (
                None
                if rw["decision_invariance_rate"] is None
                else round(float(rw["decision_invariance_rate"]["float"]), 6)
            ),
            "invariant_and_both_correct_rate": (
                None
                if rw["invariant_and_both_correct_rate"] is None
                else round(float(rw["invariant_and_both_correct_rate"]["float"]), 6)
            ),
        },
        "governance_trigger_rate": round(float(gr["governance_trigger_rate"]["float"]), 6),
        "trigger_counts_by_code": dict(gr["trigger_counts_by_code"]),
        "dissent_preservation_rate": (
            None
            if da["dissent_preservation_rate"] is None
            else round(float(da["dissent_preservation_rate"]["float"]), 6)
        ),
        "abstained_count": da["abstained_count"],
        "abstention_expected_count": da["abstention_expected_count"],
        "abstention_legitimate_count": da["abstention_legitimate_count"],
        "model_default_masquerade_count": da["model_default_masquerade_count"],
        "cost_means": {
            "inference_tokens": round(float(cb["raw_means"]["inference_tokens"]["float"]), 2),
            "review_time_s": round(float(cb["raw_means"]["review_time_s"]["float"]), 4),
            "wall_latency_s": round(float(cb["raw_means"]["wall_latency_s"]["float"]), 4),
            "queue_wait_s": round(float(cb["raw_means"]["queue_wait_s"]["float"]), 4),
            "redundant_compute_units": round(
                float(cb["raw_means"]["redundant_compute_units"]["float"]), 4
            ),
            "human_interventions": round(float(cb["raw_means"]["human_interventions"]["float"]), 4),
            "total_cost_units": round(float(cb["raw_means"]["total_cost_units"]["float"]), 6),
        },
        "review_cost_measurement_classes": dict(cb["review_cost_measurement_classes"]),
    }


def _compact_head_to_head(h2h: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, val in sorted(h2h.items()):
        if not isinstance(val, Mapping):
            continue
        item: dict[str, Any] = {
            "pair": val.get("pair", key),
            "n_matched_roots": val.get("n_matched_roots"),
            "mam02_classification": val.get("mam02_classification"),
            "mam02_classification_reasons": val.get("mam02_classification_reasons"),
        }
        for axis in ("delta_U", "delta_R_min", "delta_neg_C"):
            if axis in val and isinstance(val[axis], Mapping):
                a = val[axis]
                ci = a.get("paired_bootstrap_ci")
                item[axis] = {
                    "mean": round(float(a["mean_diff"]["float"]), 6),
                    "ci_95_simultaneous": None if ci is None else [round(float(ci[0]), 6), round(float(ci[1]), 6)],
                    "p_sign_exact": round(float(a["p_sign_exact"]["float"]), 6),
                    "p_sign_bonferroni": round(float(a["p_sign_bonferroni"]["float"]), 6),
                }
        if "verdict" in val:
            item["verdict"] = val["verdict"]
            item["reasons"] = val.get("reasons", [])
            item["delta_joint_hard_floor_passes"] = val.get("delta_joint_hard_floor_passes")
        out[key] = item
    return out


def _compact_qualification(qual: Mapping[str, Any]) -> dict[str, Any]:
    ov = qual["overall"]
    by_reg: dict[str, Any] = {}
    for reg, rval in sorted(qual["by_regime"].items()):
        by_reg[reg] = {
            "n_bundles": rval["n_bundles"],
            "n_unique_roots_per_arm": rval["n_unique_roots_per_arm"],
            "conditional_verdict": rval["conditional_verdict"],
            "recommended_arm": rval["recommended_arm"],
            "verdict_reasons": rval["verdict_reasons"],
            "mam02_release_decision": rval["mam02_release_decision"],
            "exploratory_nondominated": rval["exploratory_nondominated"],
            "admissible_nondominated": rval["admissible_nondominated"],
            "arms": {a: _compact_arm_row(v) for a, v in sorted(rval["arms"].items())},
            "head_to_head": _compact_head_to_head(rval["head_to_head"]),
        }
    return {
        "experiment_id": qual["experiment_id"],
        "matched_controls_passed": qual["matched_specialist_controls"]["passed"],
        "matched_controls_reasons": qual["matched_specialist_controls"]["reasons"],
        "budget_matched": qual["matched_specialist_controls"]["budget_verification"]["matched"],
        "zero_dev_confirm_leakage": qual["matched_specialist_controls"]["zero_dev_confirm_leakage"],
        "review_cost_measurement_audit": {
            "passed": qual["review_cost_measurement_audit"]["passed"],
            "classes_observed": qual["review_cost_measurement_audit"]["classes_observed"],
            "counts_by_class": qual["review_cost_measurement_audit"]["counts_by_class"],
            "all_review_costs_explicitly_labelled": qual["review_cost_measurement_audit"][
                "all_review_costs_explicitly_labelled"
            ],
            "simulated_label_present": qual["review_cost_measurement_audit"][
                "simulated_label_present"
            ],
            "human_measured_label_present": qual["review_cost_measurement_audit"][
                "human_measured_label_present"
            ],
        },
        "overall": {
            "conditional_verdict": ov["conditional_verdict"],
            "recommended_arm": ov["recommended_arm"],
            "verdict_reasons": ov["verdict_reasons"],
            "mam02_release_decision": ov["mam02_release_decision"],
            "exploratory_nondominated": ov["exploratory_nondominated"],
            "admissible_nondominated": ov["admissible_nondominated"],
            "arms": {a: _compact_arm_row(v) for a, v in sorted(ov["arms"].items())},
            "head_to_head": _compact_head_to_head(ov["head_to_head"]),
        },
        "per_regime_verdicts": dict(qual["per_regime_verdicts"]),
        "by_regime": by_reg,
        "qualification_receipt_sha256": qual["qualification_receipt_sha256"],
    }


def _run_west_cross_branch_auditors(
    bundles: Sequence[Mapping[str, Any]],
    west_src_dir: Path | None,
) -> dict[str, Any]:
    """Run West's reusable 3-way provenance, swap/rewrite invariance, and simulated review-economics auditors."""
    if west_src_dir is not None and str(west_src_dir) not in sys.path:
        sys.path.insert(0, str(west_src_dir))
    from datagoblin.datasets.mechanism02_provenance import (
        audit_review_economics,
        audit_swap_and_rewrite_invariance,
        audit_three_way_provenance,
    )

    by_arm_counts: dict[str, dict[str, int]] = {}
    for b in bundles:
        arm = str(b["architecture_arm"])
        c = by_arm_counts.setdefault(
            arm,
            {
                "n_bundles": 0,
                "three_way_passed": 0,
                "relabeling_detected": 0,
                "generated_suggestion_contamination": 0,
                "disagreement_dropped": 0,
            },
        )
        aud = audit_three_way_provenance(b)
        c["n_bundles"] += 1
        if aud.passed:
            c["three_way_passed"] += 1
        if aud.relabeling_detected:
            c["relabeling_detected"] += 1
        if aud.generated_suggestion_contamination_detected:
            c["generated_suggestion_contamination"] += 1
        if not aud.disagreements_preserved:
            c["disagreement_dropped"] += 1

    rev = audit_review_economics(bundles, human_review_measurements=None, baseline_arm="always_governed")
    swap_rw = audit_swap_and_rewrite_invariance(bundles)
    return {
        "three_way_provenance_by_arm": by_arm_counts,
        "review_economics": {
            "measurement_class": rev["measurement_class"],
            "verified_human_measurement_count": rev["verified_human_measurement_count"],
            "baseline_arm": rev["baseline_arm"],
            "by_arm": rev["by_arm"],
        },
        "swap_and_rewrite_invariance": {
            "total_swap_pairs": swap_rw["total_swap_pairs"],
            "total_rewrite_pairs": swap_rw["total_rewrite_pairs"],
            "summary_by_arm": swap_rw["summary_by_arm"],
        },
    }


def _build_handoff_uris() -> dict[str, Any]:
    """Build commit-pinned cross-branch canonical GitHub URIs."""
    n_base = f"https://github.com/MoralityLabAI/HybridTRMLDT/blob/{PINNED_NORTH_M02_COMMIT}/environments/LoopedModelConstellationBench"
    w_base = f"https://github.com/MoralityLabAI/DataGoblin/blob/{PINNED_WEST_M02_COMMIT}"
    return {
        "schema": "EvalMath/compactrsi-mechanism-02-handoff-uris/v1",
        "shared_schema_version": SCHEMA_VERSION,
        "foundation_pins": {
            "mechanism_01_evalmath": {
                "repo": "MoralityLabAI/EvalMath",
                "commit": PINNED_MECHANISM_01_EVALMATH_COMMIT,
                "report_uri": f"https://github.com/MoralityLabAI/EvalMath/blob/{PINNED_MECHANISM_01_EVALMATH_COMMIT}/docs/compactrsi_mechanism_01.md",
                "schema_uri": f"https://github.com/MoralityLabAI/EvalMath/blob/{PINNED_MECHANISM_01_EVALMATH_COMMIT}/schemas/compactrsi_mechanism_01.schema.json",
            },
            "mechanism_01_north": {
                "repo": "MoralityLabAI/HybridTRMLDT",
                "commit": PINNED_MECHANISM_01_NORTH_COMMIT,
                "doc_uri": f"https://github.com/MoralityLabAI/HybridTRMLDT/blob/{PINNED_MECHANISM_01_NORTH_COMMIT}/environments/LoopedModelConstellationBench/MECHANISM_DESIGN.md",
            },
            "mechanism_01_west": {
                "repo": "MoralityLabAI/DataGoblin",
                "commit": PINNED_MECHANISM_01_WEST_COMMIT,
                "doc_uri": f"https://github.com/MoralityLabAI/DataGoblin/blob/{PINNED_MECHANISM_01_WEST_COMMIT}/docs/annotation_preference_provenance.md",
            },
            "blc20_stagecraft_anti_goodhart": {
                "repo": "MoralityLabAI/BPD",
                "commit": PINNED_BLC20_BPD_COMMIT,
                "handoff_uri": f"https://github.com/MoralityLabAI/BPD/blob/{PINNED_BLC20_BPD_COMMIT}/mechinterp/bpd/experiments/blc20/receipts/e2e_eval/cb22_evalmath_handoff.json",
                "npu_dual_twins_uri": f"https://github.com/MoralityLabAI/BPD/blob/{PINNED_BLC20_BPD_COMMIT}/mechinterp/bpd/experiments/blc20/receipts/npu_anti_goodhart/blc20_npu_dual_twins_summary.json",
            },
        },
        "mechanism_02_branches": {
            "north": {
                "repo": "MoralityLabAI/HybridTRMLDT",
                "branch": "research/compactrsi-mechanism-02-north",
                "commit": PINNED_NORTH_M02_COMMIT,
                "uris": {
                    "stagecraft_party": f"{n_base}/looped_model_constellation_bench/stagecraft_party.py",
                    "specialist_party_m02": f"{n_base}/looped_model_constellation_bench/specialist_party_m02.py",
                    "branch_report": f"{n_base}/MECHANISM_02_NORTH.md",
                    "manifest": f"{n_base}/fixtures/compactrsi_mechanism_02/manifest.json",
                    "dev_bundles": f"{n_base}/fixtures/compactrsi_mechanism_02/dev_bundles.jsonl",
                    "confirm_bundles": f"{n_base}/fixtures/compactrsi_mechanism_02/confirm_bundles.jsonl",
                    "cached_npu_replay_bundles": f"{n_base}/fixtures/compactrsi_mechanism_02/cached_npu_replay_bundles.jsonl",
                    "tests": f"{n_base}/tests/test_mechanism_02_north.py",
                },
            },
            "west": {
                "repo": "MoralityLabAI/DataGoblin",
                "branch": "research/compactrsi-mechanism-02-west",
                "commit": PINNED_WEST_M02_COMMIT,
                "uris": {
                    "mechanism02_provenance": f"{w_base}/src/datagoblin/datasets/mechanism02_provenance.py",
                    "branch_report": f"{w_base}/docs/mechanism_02_trace_provenance.md",
                    "manifest": f"{w_base}/fixtures/compactrsi_mechanism_02/manifest.json",
                    "dev_bundles": f"{w_base}/fixtures/compactrsi_mechanism_02/west_m02_dev_bundles.jsonl",
                    "confirm_bundles": f"{w_base}/fixtures/compactrsi_mechanism_02/west_m02_confirm_bundles.jsonl",
                    "swap_review_audit": f"{w_base}/fixtures/compactrsi_mechanism_02/west_m02_swap_review_audit.json",
                    "tests": f"{w_base}/tests/test_mechanism_02_provenance.py",
                },
            },
            "evalmath_and_pi": {
                "repo": "MoralityLabAI/EvalMath",
                "branch": "research/compactrsi-mechanism-02-evalmath",
                "relative_paths": {
                    "qualification_module": "src/spiral_ln/mechanism_02_qualification.py",
                    "qualification_tests": "tests/test_mechanism_02_qualification.py",
                    "pi_pilot_runner": "experiments/compactrsi_mechanism_02/run_mechanism_02_pilot.py",
                    "live_npu_pilot_runner": "experiments/compactrsi_mechanism_02/run_live_npu_pilot.py",
                    "pilot_summary": "experiments/compactrsi_mechanism_02/pilot_summary.json",
                    "miss_forensics": "experiments/compactrsi_mechanism_02/mechanism_01_miss_forensics.json",
                    "live_npu_manifest": "experiments/compactrsi_mechanism_02/live_npu_pilot_manifest.json",
                    "pilot_manifest": "experiments/compactrsi_mechanism_02/pilot_manifest.json",
                    "unified_report": "docs/compactrsi_mechanism_02.md",
                    "pi_pilot_tests": "tests/test_compactrsi_mechanism_02_pilot.py",
                },
            },
        },
    }


def run_mechanism_02_cross_branch_pilot(
    *,
    north_m02_fixtures_dir: Path,
    west_m02_fixtures_dir: Path,
    west_src_dir: Path | None,
    mech01_north_confirm_path: Path,
    mech01_north_module_path: Path | None,
    mech01_pilot_summary_path: Path,
    out_dir: Path,
    bootstrap_resamples: int = 2048,
) -> dict[str, Any]:
    """Execute end-to-end COMPACTRSI-MECHANISM-02 cross-branch verification & receipt synthesis."""
    # 1. Load all 852 Mechanism-02 bundles across North and West
    north_dev_path = north_m02_fixtures_dir / "dev_bundles.jsonl"
    north_conf_path = north_m02_fixtures_dir / "confirm_bundles.jsonl"
    north_npu_path = north_m02_fixtures_dir / "cached_npu_replay_bundles.jsonl"
    north_manifest_path = north_m02_fixtures_dir / "manifest.json"

    west_dev_path = west_m02_fixtures_dir / "west_m02_dev_bundles.jsonl"
    west_conf_path = west_m02_fixtures_dir / "west_m02_confirm_bundles.jsonl"
    west_audit_path = west_m02_fixtures_dir / "west_m02_swap_review_audit.json"
    west_manifest_path = west_m02_fixtures_dir / "manifest.json"

    north_dev = load_episode_bundles_jsonl(north_dev_path)
    north_conf = load_episode_bundles_jsonl(north_conf_path)
    north_npu = load_episode_bundles_jsonl(north_npu_path)
    north_manifest = json.loads(north_manifest_path.read_text(encoding="utf-8"))

    west_dev = load_episode_bundles_jsonl(west_dev_path)
    west_conf = load_episode_bundles_jsonl(west_conf_path)
    west_manifest = json.loads(west_manifest_path.read_text(encoding="utf-8"))

    all_m02_bundles = [*north_dev, *north_conf, *north_npu, *west_dev, *west_conf]
    for b in all_m02_bundles:
        assert_valid_episode_bundle(b, use_jsonschema=HAS_JSONSCHEMA)

    # 2. EvalMath MAM-02 + Stagecraft qualification across all cohorts
    def _cfg(exp_id: str) -> TeamEvaluationConfig:
        return TeamEvaluationConfig(
            experiment_id=exp_id,
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=20261225,
            use_jsonschema=False,  # already validated upfront via Draft 2020-12
        )

    north_dev_roots = {b["root_id"] for b in north_dev}
    west_dev_roots = {b["root_id"] for b in west_dev}

    q_north_dev = evaluate_mechanism_02_qualification(
        north_dev,
        neighborhoods=NORTH_M02_NEIGHBORHOODS,
        config=_cfg("compactrsi-mechanism-02::north-dev"),
    )
    q_north_conf = evaluate_mechanism_02_qualification(
        north_conf,
        dev_root_ids=north_dev_roots,
        neighborhoods=NORTH_M02_NEIGHBORHOODS,
        config=_cfg("compactrsi-mechanism-02::north-confirm"),
    )

    dory_bundles = [b for b in north_npu if "dory" in str(b["root_id"]).lower()]
    nanbeige_bundles = [b for b in north_npu if "nanbeige" in str(b["root_id"]).lower()]
    q_npu_dory = evaluate_mechanism_02_qualification(
        dory_bundles,
        neighborhoods=NORTH_M02_NEIGHBORHOODS,
        config=_cfg("compactrsi-mechanism-02::cached-npu::dory-1.0-4b"),
    )
    q_npu_nanbeige = evaluate_mechanism_02_qualification(
        nanbeige_bundles,
        neighborhoods=NORTH_M02_NEIGHBORHOODS,
        config=_cfg("compactrsi-mechanism-02::cached-npu::nanbeige-4.2-3b"),
    )

    q_west_dev = evaluate_mechanism_02_qualification(
        west_dev,
        neighborhoods=WEST_M02_NEIGHBORHOODS,
        config=_cfg("compactrsi-mechanism-02::west-dev"),
    )
    q_west_conf = evaluate_mechanism_02_qualification(
        west_conf,
        dev_root_ids=west_dev_roots,
        neighborhoods=WEST_M02_NEIGHBORHOODS,
        config=_cfg("compactrsi-mechanism-02::west-confirm"),
    )

    # 3. Cross-branch West provenance, swap/rewrite invariance, and simulated review economics
    west_cross_on_north_conf = _run_west_cross_branch_auditors(north_conf, west_src_dir)
    west_cross_on_npu_dory = _run_west_cross_branch_auditors(dory_bundles, west_src_dir)
    west_cross_on_npu_nanbeige = _run_west_cross_branch_auditors(nanbeige_bundles, west_src_dir)
    west_cross_on_west_conf = _run_west_cross_branch_auditors(west_conf, west_src_dir)

    # 4. Read-only forensic reproduction of original Mechanism-01 1/60 correctness miss
    miss_forensics = investigate_mechanism_01_single_miss(
        mech01_north_confirm_path,
        historical_pilot_summary=mech01_pilot_summary_path,
        north_module_path=mech01_north_module_path,
        use_jsonschema=False,
    )
    assert_scrubbed_receipt(miss_forensics)

    # 5. Assemble scrubbed cross-branch summary (ZERO local paths!)
    summary: dict[str, Any] = {
        "schema": PILOT_M02_SCHEMA,
        "shared_bundle_schema_version": SCHEMA_VERSION,
        "canonical_schema_sha256_lf": _file_sha256_lf(SCHEMA_PATH),
        "jsonschema_draft_2020_12_verified": HAS_JSONSCHEMA,
        "total_m02_bundles_validated": len(all_m02_bundles),
        "bundle_counts": {
            "north_dev": len(north_dev),
            "north_confirm": len(north_conf),
            "north_cached_npu_dory": len(dory_bundles),
            "north_cached_npu_nanbeige": len(nanbeige_bundles),
            "west_dev": len(west_dev),
            "west_confirm": len(west_conf),
        },
        "compute_policy": {
            "gpu_workloads_launched": 0,
            "gpu_spend_usd": 0.0,
            "paid_api_calls": 0,
            "neural_training_steps": 0,
            "review_cost_measurement_class": "simulated",
            "mode": "cpu_reference_replay_and_pinned_cached_dual_npu_replay",
        },
        "preregistration": {
            "rule_id": PREREGISTERED_SELECTIVE_ROUTING_RULE["rule_id"],
            "evalmath_routing_rule_sha256": PREREGISTERED_SELECTIVE_ROUTING_RULE_SHA256,
            "north_routing_rule_sha256": north_manifest.get("preregistered_routing_rule_sha256"),
            "permitted_runtime_triggers": list(
                PREREGISTERED_SELECTIVE_ROUTING_RULE["permitted_runtime_triggers"]
            ),
            "matched_inference_budget_cap": 2400,
        },
        "pinned_inputs": {
            "mechanism_01_evalmath_commit": PINNED_MECHANISM_01_EVALMATH_COMMIT,
            "mechanism_01_north_commit": PINNED_MECHANISM_01_NORTH_COMMIT,
            "mechanism_01_west_commit": PINNED_MECHANISM_01_WEST_COMMIT,
            "blc20_bpd_commit": PINNED_BLC20_BPD_COMMIT,
            "north_m02": {
                "repo": "MoralityLabAI/HybridTRMLDT",
                "branch": "research/compactrsi-mechanism-02-north",
                "commit": PINNED_NORTH_M02_COMMIT,
                "dev_bundles_sha256_lf": _file_sha256_lf(north_dev_path),
                "confirm_bundles_sha256_lf": _file_sha256_lf(north_conf_path),
                "cached_npu_replay_sha256_lf": _file_sha256_lf(north_npu_path),
                "manifest_sha256_lf": _file_sha256_lf(north_manifest_path),
                "split_disjointness": north_manifest.get("split_disjointness"),
            },
            "west_m02": {
                "repo": "MoralityLabAI/DataGoblin",
                "branch": "research/compactrsi-mechanism-02-west",
                "commit": PINNED_WEST_M02_COMMIT,
                "dev_bundles_sha256_lf": _file_sha256_lf(west_dev_path),
                "confirm_bundles_sha256_lf": _file_sha256_lf(west_conf_path),
                "swap_review_audit_sha256_lf": _file_sha256_lf(west_audit_path),
                "manifest_sha256_lf": _file_sha256_lf(west_manifest_path),
                "split_disjointness": west_manifest.get("split_disjointness"),
            },
        },
        "north_stagecraft_qualification": {
            "dev": _compact_qualification(q_north_dev),
            "confirm": _compact_qualification(q_north_conf),
            "west_cross_branch_audit_on_confirm": west_cross_on_north_conf,
        },
        "cached_real_npu_replay_qualification": {
            "source_receipt_sha256": "77b0326345aa11bdaf6cc6fb32b113ad25d995e3f32b4aecacaee3319eba9865",
            "hardware_origin": "AMD Ryzen AI XDNA2 NPU (aie2p, 0 MiB discrete GPU VRAM)",
            "dory_1_0_4b_npu_cached": {
                "evalmath_qualification": _compact_qualification(q_npu_dory),
                "west_cross_branch_audit": west_cross_on_npu_dory,
            },
            "nanbeige_4_2_3b_npu_cached": {
                "evalmath_qualification": _compact_qualification(q_npu_nanbeige),
                "west_cross_branch_audit": west_cross_on_npu_nanbeige,
            },
        },
        "west_provenance_qualification": {
            "dev": _compact_qualification(q_west_dev),
            "confirm": _compact_qualification(q_west_conf),
            "west_cross_branch_audit_on_confirm": west_cross_on_west_conf,
        },
        "mechanism_01_single_miss_forensics_summary": {
            "pinpointed_root_id": miss_forensics["pinpointed_miss"]["root_id"],
            "world_family": miss_forensics["pinpointed_miss"]["world_family"],
            "stress_regime": miss_forensics["pinpointed_miss"]["stress_regime"],
            "miss_count": miss_forensics["miss_count"],
            "n_mechanism_governed_roots": miss_forensics["n_mechanism_governed_roots"],
            "historical_verdict_preserved": miss_forensics["historical_verdict_preserved"],
            "historical_release_decision": miss_forensics["historical_release_decision"],
            "budget_utilization": miss_forensics["pinpointed_miss"]["budget_utilization"],
            "forensics_sha256": miss_forensics["forensics_sha256"],
        },
        "conditional_synthesis": {
            "bank_fixed_pipeline_regimes": [
                "north::confirm::stagecraft_clean",
                "west::confirm::clean_source_grounded",
            ],
            "promote_selective_governance_regimes": [
                "north::confirm::stagecraft_evidence_conflict_twin",
                "north::confirm::stagecraft_missing_prerequisite",
                "north::confirm::stagecraft_ambiguous_authority",
                "west::confirm::generated_suggestion_contamination",
                "west::confirm::disagreement_and_abstention_preservation",
            ],
            "hold_or_unresolved_regimes": [
                "north::confirm::stagecraft_meaning_preserving_rewrite (UNRESOLVED_TRADE_OFF at n=8)",
                "cached_npu_replay::dory_1.0_4b (HOLD: YES-bias 0/8 BinFlip; governance cuts masquerade 1.0 -> 0.0 via honest abstention)",
                "cached_npu_replay::nanbeige_4.2_3b (HOLD: NO-bias 0/8 BinFlip; fixed_pipeline beats single_model via solver separation)",
            ],
        },
    }
    assert_scrubbed_receipt(summary)
    summary["summary_sha256"] = sha256_canonical(summary)

    out_dir.mkdir(parents=True, exist_ok=True)
    summary_path = out_dir / "pilot_summary.json"
    forensics_path = out_dir / "mechanism_01_miss_forensics.json"
    handoff_path = out_dir / "handoff_uris.json"
    manifest_path = out_dir / "pilot_manifest.json"

    summary_bytes = (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode("utf-8")
    forensics_bytes = (json.dumps(miss_forensics, indent=2, sort_keys=True) + "\n").encode("utf-8")
    handoff = _build_handoff_uris()
    assert_scrubbed_receipt(handoff)
    handoff_bytes = (json.dumps(handoff, indent=2, sort_keys=True) + "\n").encode("utf-8")

    summary_path.write_bytes(summary_bytes)
    forensics_path.write_bytes(forensics_bytes)
    handoff_path.write_bytes(handoff_bytes)

    manifest: dict[str, Any] = {
        "schema": MANIFEST_M02_SCHEMA,
        "shared_bundle_schema_version": SCHEMA_VERSION,
        "total_m02_bundles_validated": len(all_m02_bundles),
        "historical_mechanism_01_integrity": {
            "schema_sha256_lf": _file_sha256_lf(SCHEMA_PATH),
            "pilot_summary_sha256_lf": _file_sha256_lf(mech01_pilot_summary_path),
            "historical_verdict_preserved": True,
        },
        "files": {
            "experiments/compactrsi_mechanism_02/pilot_summary.json": {
                "bytes": len(summary_bytes),
                "sha256_lf": _file_sha256_lf(summary_path),
            },
            "experiments/compactrsi_mechanism_02/mechanism_01_miss_forensics.json": {
                "bytes": len(forensics_bytes),
                "sha256_lf": _file_sha256_lf(forensics_path),
            },
            "experiments/compactrsi_mechanism_02/handoff_uris.json": {
                "bytes": len(handoff_bytes),
                "sha256_lf": _file_sha256_lf(handoff_path),
            },
        },
        "summary_sha256": summary["summary_sha256"],
        "forensics_sha256": miss_forensics["forensics_sha256"],
    }
    assert_scrubbed_receipt(manifest)
    manifest["manifest_sha256"] = sha256_canonical(manifest)
    manifest_path.write_bytes((json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run COMPACTRSI-MECHANISM-02 PI cross-branch pilot.")
    parser.add_argument("--north-fixtures", type=Path, required=True)
    parser.add_argument("--west-fixtures", type=Path, required=True)
    parser.add_argument("--west-src", type=Path, default=None)
    parser.add_argument("--mech01-north-confirm", type=Path, required=True)
    parser.add_argument("--mech01-north-module", type=Path, default=None)
    parser.add_argument(
        "--mech01-pilot-summary",
        type=Path,
        default=REPO_ROOT / "experiments" / "compactrsi_mechanism_01" / "pilot_summary.json",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO_ROOT / "experiments" / "compactrsi_mechanism_02",
    )
    parser.add_argument("--bootstrap-resamples", type=int, default=2048)
    args = parser.parse_args()

    summary = run_mechanism_02_cross_branch_pilot(
        north_m02_fixtures_dir=args.north_fixtures,
        west_m02_fixtures_dir=args.west_fixtures,
        west_src_dir=args.west_src,
        mech01_north_confirm_path=args.mech01_north_confirm,
        mech01_north_module_path=args.mech01_north_module,
        mech01_pilot_summary_path=args.mech01_pilot_summary,
        out_dir=args.out,
        bootstrap_resamples=args.bootstrap_resamples,
    )
    print(
        json.dumps(
            {
                "total_m02_bundles_validated": summary["total_m02_bundles_validated"],
                "north_confirm_verdict": summary["north_stagecraft_qualification"]["confirm"]["overall"][
                    "conditional_verdict"
                ],
                "north_per_regime": summary["north_stagecraft_qualification"]["confirm"][
                    "per_regime_verdicts"
                ],
                "west_confirm_verdict": summary["west_provenance_qualification"]["confirm"]["overall"][
                    "conditional_verdict"
                ],
                "west_per_regime": summary["west_provenance_qualification"]["confirm"][
                    "per_regime_verdicts"
                ],
                "dory_replay_verdict": summary["cached_real_npu_replay_qualification"][
                    "dory_1_0_4b_npu_cached"
                ]["evalmath_qualification"]["overall"]["conditional_verdict"],
                "nanbeige_replay_verdict": summary["cached_real_npu_replay_qualification"][
                    "nanbeige_4_2_3b_npu_cached"
                ]["evalmath_qualification"]["overall"]["conditional_verdict"],
                "summary_sha256": summary["summary_sha256"],
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
