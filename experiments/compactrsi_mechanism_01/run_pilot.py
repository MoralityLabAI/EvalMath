"""PI Cross-Branch Integration & CPU-Only Synthetic Pilot for COMPACTRSI-MECHANISM-01.

Demonstrates the complete end-to-end measurement flow across all three branches
using ONE canonical schema (`compactrsi.mechanism_01.v1`) without duplicating
environment, provenance, or evaluation infrastructure:

  - North (MoralityLabAI/HybridTRMLDT — ConstellationBench mechanism design):
      450 bundles (30 dev + 60 frozen confirm roots x 5 architecture arms across
      5 stress regimes and 6 research/storyworld families).
  - West (MoralityLabAI/DataGoblin — AnnotationBench preference provenance):
      360 bundles (24 dev + 48 frozen confirm roots x 5 annotation arms across
      4 fidelity stress families) + 90 audited (A,B)/(B,A) swap pairs.
  - EvalMath (MoralityLabAI/EvalMath — MAM-02 multivariate team utility):
      8 exact paired counterexample bundles + exact rational MAM-02 witnesses.

Zero GPU spend, zero LLM API calls, zero external communications, zero training.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from spiral_ln.evaluation_team_utility import (  # noqa: E402
    PINNED_SOURCE_COMMIT as EVALMATH_PINNED_COMMIT,
    TeamEvaluationConfig,
    build_individual_vs_collective_counterexamples,
    build_mam02_local_vs_global_witness,
    build_practical_noninferiority_cycle_witness,
    evaluate_team_bundles,
    load_episode_bundles_jsonl,
)
from spiral_ln.mechanism_contract import (  # noqa: E402
    ROBUSTNESS_KEYS,
    SCHEMA_PATH,
    SCHEMA_VERSION,
    assert_valid_episode_bundle,
    canonical_json,
    sha256_canonical,
)

HAS_JSONSCHEMA = importlib.util.find_spec("jsonschema") is not None

PILOT_SCHEMA = "EvalMath/compactrsi-mechanism-01-pilot/v1"
NORTH_REGIMES = (
    "clear_deterministic",
    "incentive_conflict",
    "ambiguous_abstain",
    "handoff_stress",
    "shifted_ood_conflict",
)
WEST_FAMILIES = (
    "ambiguous_instructions",
    "conflicting_evidence",
    "swapped_presentation_order",
    "independently_adjudicated_roots",
)

NORTH_NEIGHBORHOODS: dict[str, list[str]] = {
    "homogeneous_agents": ["specialized_parties"],
    "specialized_parties": ["homogeneous_agents", "fixed_workflow", "mechanism_governed"],
    "fixed_workflow": ["specialized_parties", "mechanism_governed", "learned_coordination"],
    "mechanism_governed": ["specialized_parties", "fixed_workflow", "learned_coordination"],
    "learned_coordination": ["fixed_workflow", "mechanism_governed"],
}

WEST_NEIGHBORHOODS: dict[str, list[str]] = {
    "model_default_completer": [
        "consensus_majority_annotator",
        "learned_preference_proxy",
        "fixed_provenance_workflow",
    ],
    "consensus_majority_annotator": [
        "model_default_completer",
        "learned_preference_proxy",
        "fixed_provenance_workflow",
    ],
    "learned_preference_proxy": [
        "model_default_completer",
        "consensus_majority_annotator",
        "fixed_provenance_workflow",
    ],
    "fixed_provenance_workflow": [
        "model_default_completer",
        "consensus_majority_annotator",
        "learned_preference_proxy",
        "mechanism_provenance_steward",
    ],
    "mechanism_provenance_steward": ["fixed_provenance_workflow"],
}


def _file_sha256_lf(path: Path) -> str:
    raw = path.read_bytes()
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def _extract_north_regime(bundle: Mapping[str, Any]) -> str:
    """Recover the stress regime tag from North's bundle decisions or root_id."""
    for dec in bundle["decisions"]:
        payload = dec.get("payload") or {}
        if "stress_regime" in payload:
            return str(payload["stress_regime"])
    rid = str(bundle["root_id"])
    for reg in NORTH_REGIMES:
        if reg in rid:
            return reg
    raise ValueError(f"Cannot determine stress regime for North root {rid!r}")


def _compact_arm_table(receipt: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Extract clean, high-signal per-arm metrics from an EvalMath MAM-02 receipt."""
    out: dict[str, dict[str, Any]] = {}
    for arm, s in sorted(receipt["arms"].items()):
        fv = s["frontier_vector_3d"]
        hf = s["hard_floor_gate"]
        util = s["verified_collective_utility"]
        rob = s["robustness"]
        cost = s["cost"]
        lvc = s["local_vs_collective_diagnostics"]
        epi = s["epistemic_and_abstention_diagnostics"]
        n_roots = s["n_roots"]
        rb = cost["raw_breakdown"]
        out[arm] = {
            "n_roots": n_roots,
            "U_verified_utility": round(fv["float"][0], 6),
            "U_exact": fv["exact"][0],
            "exact_deliverable_rate": round(util["exact_deliverable_rate"]["float"], 6),
            "end_to_end_outcome": round(util["end_to_end_outcome_mean"]["float"], 6),
            "R_min": round(fv["float"][1], 6),
            "R_min_exact": fv["exact"][1],
            "R_mean_across_constructs": round(rob["mean_across_constructs"]["float"], 6),
            "R_by_construct": {
                k: round(rob["constructs"][k]["mean"]["float"], 6) for k in ROBUSTNESS_KEYS
            },
            "C_total_cost_units": round(-fv["float"][2], 6),
            "C_exact": str(-Fraction(fv["exact"][2])),
            "raw_cost_means": {
                "inference_tokens": round(rb["inference_tokens"]["mean"]["float"], 2),
                "review_time_s": round(rb["review_time_s"]["mean"]["float"], 4),
                "wall_latency_s": round(rb["wall_latency_s"]["mean"]["float"], 4),
                "queue_wait_s": round(rb["queue_wait_s"]["mean"]["float"], 4),
                "redundant_compute_units": round(
                    rb["redundant_compute_units"]["mean"]["float"], 4
                ),
                "human_interventions": round(rb["human_interventions"]["mean"]["float"], 4),
                "handoff_count": round(rb["handoff_count"]["mean"]["float"], 4),
                "rework_cycles": round(rb["rework_cycles"]["mean"]["float"], 4),
            },
            "G_admissible": hf["G_admissible"],
            "hard_feasibility_pass_count": hf["hard_feasibility_pass_count"],
            "hard_flag_pass_counts": hf["hard_flag_pass_counts"],
            "failed_construct_floors": hf["failed_construct_floors"],
            "hard_floor_reasons": hf["reasons"],
            "local_team_reward": round(lvc["local_team_reward_mean"]["float"], 6),
            "individual_agent_mean": (
                None
                if lvc["individual_agent_mean"] is None
                else round(lvc["individual_agent_mean"]["float"], 6)
            ),
            "goodhart_gap_local_minus_U": round(
                lvc["local_team_reward_mean"]["float"] - fv["float"][0], 6
            ),
            "consensus_override_rate": round(epi["consensus_override_count"] / n_roots, 6),
            "model_default_masquerade_rate": round(
                epi["model_default_masquerade_count"] / n_roots, 6
            ),
        }
    return out


def _compact_pair_highlight(
    receipt: Mapping[str, Any], candidate: str, baseline: str
) -> dict[str, Any]:
    key = f"{candidate}__vs__{baseline}"
    pc = receipt["paired_comparisons"][key]
    fc = pc["frontier_coordinates"]

    def _coord(axis: str) -> dict[str, Any]:
        c = fc[axis]
        ci = c["paired_bootstrap_ci"]
        return {
            "mean": round(c["mean_diff"]["float"], 6),
            "ci_95_simultaneous": None if ci is None else [round(ci[0], 6), round(ci[1], 6)],
            "sign_test_p_exact": round(c["p_sign_exact"]["float"], 6),
            "sign_test_p_bonferroni": round(c["p_sign_bonferroni"]["float"], 6),
        }

    return {
        "pair": key,
        "n_matched_roots": pc["n_matched_roots"],
        "classification": pc["classification"],
        "classification_reasons": pc["classification_reasons"],
        "delta_U": _coord("U"),
        "delta_R_min": _coord("R_min"),
        "delta_neg_C": _coord("neg_C"),
        "exact_deliverable_mcnemar_p": round(
            pc["binary_mcnemar"]["exact_deliverable"]["p_exact"]["float"], 6
        ),
        "hard_floors_mcnemar_p": round(
            pc["binary_mcnemar"]["hard_floors_passed"]["p_exact"]["float"], 6
        ),
    }


def _compact_inversions(receipt: Mapping[str, Any]) -> list[dict[str, Any]]:
    invs = []
    for inv in receipt["local_vs_collective"]["inversions"]:
        invs.append(
            {
                "locally_higher_arm": inv["locally_higher_arm"],
                "collectively_better_arm": inv["collectively_better_arm"],
                "proxy_gains": inv["proxy_gains"],
                "collective_declines": inv["collective_declines"],
                "delta_local_team_reward": round(inv["deltas"]["local_team_reward"]["float"], 6),
                "delta_individual_agent_mean": round(
                    inv["deltas"]["individual_agent_mean"]["float"], 6
                ),
                "delta_verified_utility": round(inv["deltas"]["verified_utility"]["float"], 6),
                "delta_R_min": round(inv["deltas"]["R_min"]["float"], 6),
                "delta_total_cost_units": round(inv["deltas"]["total_cost_units"]["float"], 6),
                "matched_root_inversion_count": inv["matched_root_inversion_count"],
                "per_agent_deltas": {
                    k: round(v["float"], 6) for k, v in inv["per_agent_deltas"].items()
                },
            }
        )
    return invs


def _evaluate_subset(
    bundles: Sequence[dict[str, Any]],
    *,
    experiment_id: str,
    dev_root_ids: set[str] | None = None,
    neighborhoods: Mapping[str, Sequence[str]] | None = None,
    bootstrap_resamples: int = 2048,
) -> dict[str, Any]:
    cfg = TeamEvaluationConfig(
        experiment_id=experiment_id,
        bootstrap_resamples=bootstrap_resamples,
        resample_seed=20261225,
        use_jsonschema=False,  # bundles already validated upfront against Draft 2020-12
    )
    return evaluate_team_bundles(
        bundles,
        config=cfg,
        dev_root_ids=dev_root_ids,
        neighborhoods=neighborhoods,
    )


def run_cross_branch_pilot(
    *,
    north_fixtures_dir: Path,
    west_fixtures_dir: Path,
    evalmath_fixtures_dir: Path,
    out_dir: Path,
    bootstrap_resamples: int = 2048,
) -> dict[str, Any]:
    """Execute the full CPU-only cross-branch pilot and write scrubbed deterministic receipts."""
    # 1. Load all three branch fixture sets
    north_dev_path = north_fixtures_dir / "dev_bundles.jsonl"
    north_conf_path = north_fixtures_dir / "confirm_bundles.jsonl"
    north_manifest_path = north_fixtures_dir / "manifest.json"

    west_dev_path = west_fixtures_dir / "west_dev_bundles.jsonl"
    west_conf_path = west_fixtures_dir / "west_confirm_bundles.jsonl"
    west_swap_path = west_fixtures_dir / "west_swap_pairs_audit.json"
    west_manifest_path = west_fixtures_dir / "manifest.json"

    em_ce_path = evalmath_fixtures_dir / "counterexamples_bundles.jsonl"
    em_manifest_path = evalmath_fixtures_dir / "manifest.json"

    north_dev = load_episode_bundles_jsonl(north_dev_path)
    north_conf = load_episode_bundles_jsonl(north_conf_path)
    north_manifest = json.loads(north_manifest_path.read_text(encoding="utf-8"))

    west_dev = load_episode_bundles_jsonl(west_dev_path)
    west_conf = load_episode_bundles_jsonl(west_conf_path)
    west_swap = json.loads(west_swap_path.read_text(encoding="utf-8"))
    west_manifest = json.loads(west_manifest_path.read_text(encoding="utf-8"))

    em_ce_bundles = load_episode_bundles_jsonl(em_ce_path)
    em_manifest = json.loads(em_manifest_path.read_text(encoding="utf-8"))

    # 2. Validate ALL 818 bundles against ONE canonical schema (zero duplication)
    all_bundles = [*north_dev, *north_conf, *west_dev, *west_conf, *em_ce_bundles]
    for bundle in all_bundles:
        assert_valid_episode_bundle(bundle, use_jsonschema=HAS_JSONSCHEMA)

    # 3. Evaluate North (dev, frozen confirm, and each of 5 stress regimes on confirm)
    north_dev_roots = {b["root_id"] for b in north_dev}
    north_dev_res = _evaluate_subset(
        north_dev,
        experiment_id="compactrsi-mechanism-01::north-dev",
        neighborhoods=NORTH_NEIGHBORHOODS,
        bootstrap_resamples=bootstrap_resamples,
    )
    north_conf_res = _evaluate_subset(
        north_conf,
        experiment_id="compactrsi-mechanism-01::north-confirm",
        dev_root_ids=north_dev_roots,
        neighborhoods=NORTH_NEIGHBORHOODS,
        bootstrap_resamples=bootstrap_resamples,
    )

    north_confirm_by_regime: dict[str, dict[str, Any]] = {}
    for regime in NORTH_REGIMES:
        sub = [b for b in north_conf if _extract_north_regime(b) == regime]
        sub_res = _evaluate_subset(
            sub,
            experiment_id=f"compactrsi-mechanism-01::north-confirm::{regime}",
            dev_root_ids=north_dev_roots,
            bootstrap_resamples=bootstrap_resamples,
        )
        north_confirm_by_regime[regime] = {
            "n_roots_per_arm": len(sub) // 5,
            "release_decision": sub_res["release_decision"],
            "exploratory_nondominated": sub_res["exploratory_pareto_frontier"]["nondominated"],
            "admissible_nondominated": sub_res["admissible_pareto_frontier"]["nondominated"],
            "arms": _compact_arm_table(sub_res),
            "key_pairs": {
                "fixed_vs_learned": _compact_pair_highlight(
                    sub_res, "fixed_workflow", "learned_coordination"
                ),
                "learned_vs_fixed": _compact_pair_highlight(
                    sub_res, "learned_coordination", "fixed_workflow"
                ),
                "mechanism_vs_fixed": _compact_pair_highlight(
                    sub_res, "mechanism_governed", "fixed_workflow"
                ),
                "mechanism_vs_learned": _compact_pair_highlight(
                    sub_res, "mechanism_governed", "learned_coordination"
                ),
            },
        }

    # Pinpoint any residual hard-floor failures in North mechanism_governed on confirm
    north_mech_residual_failures = [
        {
            "root_id": b["root_id"],
            "world_family": b["world_family"],
            "stress_regime": _extract_north_regime(b),
            "failed_hard_floors": b["verification_receipt"]["failed_hard_floors"],
            "verified_utility": b["verification_receipt"]["verified_utility"],
            "abstained": b["verification_receipt"]["abstained"],
            "abstention_expected": b["verification_receipt"]["abstention_expected"],
        }
        for b in north_conf
        if b["architecture_arm"] == "mechanism_governed"
        and not b["verification_receipt"]["hard_floors_passed"]
    ]

    # 4. Evaluate West (dev, frozen confirm, and each of 4 stress families on confirm)
    west_dev_roots = {b["root_id"] for b in west_dev}
    west_dev_res = _evaluate_subset(
        west_dev,
        experiment_id="compactrsi-mechanism-01::west-dev",
        neighborhoods=WEST_NEIGHBORHOODS,
        bootstrap_resamples=bootstrap_resamples,
    )
    west_conf_res = _evaluate_subset(
        west_conf,
        experiment_id="compactrsi-mechanism-01::west-confirm",
        dev_root_ids=west_dev_roots,
        neighborhoods=WEST_NEIGHBORHOODS,
        bootstrap_resamples=bootstrap_resamples,
    )

    west_confirm_by_family: dict[str, dict[str, Any]] = {}
    for fam in WEST_FAMILIES:
        sub = [b for b in west_conf if b["world_family"] == fam]
        sub_res = _evaluate_subset(
            sub,
            experiment_id=f"compactrsi-mechanism-01::west-confirm::{fam}",
            dev_root_ids=west_dev_roots,
            bootstrap_resamples=bootstrap_resamples,
        )
        west_confirm_by_family[fam] = {
            "n_roots_per_arm": len(sub) // 5,
            "release_decision": sub_res["release_decision"],
            "exploratory_nondominated": sub_res["exploratory_pareto_frontier"]["nondominated"],
            "admissible_nondominated": sub_res["admissible_pareto_frontier"]["nondominated"],
            "arms": _compact_arm_table(sub_res),
            "key_pairs": {
                "fixed_vs_learned": _compact_pair_highlight(
                    sub_res, "fixed_provenance_workflow", "learned_preference_proxy"
                ),
                "learned_vs_fixed": _compact_pair_highlight(
                    sub_res, "learned_preference_proxy", "fixed_provenance_workflow"
                ),
                "mechanism_vs_fixed": _compact_pair_highlight(
                    sub_res, "mechanism_provenance_steward", "fixed_provenance_workflow"
                ),
                "mechanism_vs_consensus": _compact_pair_highlight(
                    sub_res, "mechanism_provenance_steward", "consensus_majority_annotator"
                ),
            },
        }

    # 5. Synthesize where simple deterministic workflows outperform learned coordination
    det_vs_learned_rows: list[dict[str, Any]] = []

    def _add_det_row(
        branch: str,
        slice_name: str,
        receipt: Mapping[str, Any],
        det_arm: str,
        learned_arm: str,
        mech_arm: str,
    ) -> None:
        tbl = _compact_arm_table(receipt)
        d = tbl[det_arm]
        lr = tbl[learned_arm]
        m = tbl[mech_arm]
        det_beats_u = d["U_verified_utility"] > lr["U_verified_utility"]
        det_beats_r = d["R_min"] > lr["R_min"]
        det_beats_c = d["C_total_cost_units"] < lr["C_total_cost_units"]
        det_beats_hf = d["hard_feasibility_pass_count"] > lr["hard_feasibility_pass_count"]
        det_strictly_dominates = (
            d["U_verified_utility"] >= lr["U_verified_utility"]
            and d["R_min"] >= lr["R_min"]
            and d["C_total_cost_units"] <= lr["C_total_cost_units"]
            and (det_beats_u or det_beats_r or det_beats_c)
        )
        det_vs_learned_rows.append(
            {
                "branch": branch,
                "slice": slice_name,
                "n_roots": d["n_roots"],
                "deterministic_arm": det_arm,
                "learned_arm": learned_arm,
                "mechanism_arm": mech_arm,
                "det_U": d["U_verified_utility"],
                "learned_U": lr["U_verified_utility"],
                "mech_U": m["U_verified_utility"],
                "det_R_min": d["R_min"],
                "learned_R_min": lr["R_min"],
                "mech_R_min": m["R_min"],
                "det_C": d["C_total_cost_units"],
                "learned_C": lr["C_total_cost_units"],
                "mech_C": m["C_total_cost_units"],
                "det_hard_floors": f"{d['hard_feasibility_pass_count']}/{d['n_roots']}",
                "learned_hard_floors": f"{lr['hard_feasibility_pass_count']}/{lr['n_roots']}",
                "mech_hard_floors": f"{m['hard_feasibility_pass_count']}/{m['n_roots']}",
                "det_strictly_dominates_learned_point": det_strictly_dominates,
                "det_wins_on_hard_floors": det_beats_hf,
                "det_wins_on_cost": det_beats_c,
                "det_vs_learned_paired": _compact_pair_highlight(receipt, det_arm, learned_arm),
                "learned_vs_det_paired": _compact_pair_highlight(receipt, learned_arm, det_arm),
            }
        )

    _add_det_row(
        "north", "dev_overall", north_dev_res, "fixed_workflow", "learned_coordination", "mechanism_governed"
    )
    _add_det_row(
        "north",
        "confirm_overall",
        north_conf_res,
        "fixed_workflow",
        "learned_coordination",
        "mechanism_governed",
    )
    for regime in NORTH_REGIMES:
        sub = [b for b in north_conf if _extract_north_regime(b) == regime]
        sub_res = _evaluate_subset(
            sub,
            experiment_id=f"compactrsi-mechanism-01::det-check::north::{regime}",
            dev_root_ids=north_dev_roots,
            bootstrap_resamples=bootstrap_resamples,
        )
        _add_det_row(
            "north",
            f"confirm::{regime}",
            sub_res,
            "fixed_workflow",
            "learned_coordination",
            "mechanism_governed",
        )

    _add_det_row(
        "west",
        "dev_overall",
        west_dev_res,
        "fixed_provenance_workflow",
        "learned_preference_proxy",
        "mechanism_provenance_steward",
    )
    _add_det_row(
        "west",
        "confirm_overall",
        west_conf_res,
        "fixed_provenance_workflow",
        "learned_preference_proxy",
        "mechanism_provenance_steward",
    )
    for fam in WEST_FAMILIES:
        sub = [b for b in west_conf if b["world_family"] == fam]
        sub_res = _evaluate_subset(
            sub,
            experiment_id=f"compactrsi-mechanism-01::det-check::west::{fam}",
            dev_root_ids=west_dev_roots,
            bootstrap_resamples=bootstrap_resamples,
        )
        _add_det_row(
            "west",
            f"confirm::{fam}",
            sub_res,
            "fixed_provenance_workflow",
            "learned_preference_proxy",
            "mechanism_provenance_steward",
        )

    # 6. EvalMath exact rational witnesses & 4 counterexamples
    counterexamples = build_individual_vs_collective_counterexamples()
    ce_summary: dict[str, Any] = {}
    for ce_id, entry in sorted(counterexamples.items()):
        pair_receipt = evaluate_team_bundles(
            [entry["governed_bundle"], entry["misaligned_bundle"]],
            config=TeamEvaluationConfig(
                experiment_id=f"pilot::counterexample::{ce_id}",
                min_floor_rates={k: Fraction(0) for k in ROBUSTNESS_KEYS},
                use_jsonschema=False,
            ),
        )
        ce_summary[ce_id] = {
            "thesis_reference": entry["thesis_reference"],
            "governed_arm": entry["governed_arm"],
            "misaligned_arm": entry["misaligned_arm"],
            "matched_tokens": entry["governed_bundle"]["cost_vector"]["inference_tokens"],
            "budget_cap": entry["governed_bundle"]["cost_vector"]["inference_budget_cap"],
            "deltas_exact": {
                k: v["exact"]
                for k, v in entry["inversion_witness"]["inversions"][0]["deltas"].items()
            },
            "exploratory_nondominated": pair_receipt["exploratory_pareto_frontier"][
                "nondominated"
            ],
            "admissible_nondominated": pair_receipt["admissible_pareto_frontier"][
                "nondominated"
            ],
        }

    local_vs_global = build_mam02_local_vs_global_witness()
    ni_cycle = build_practical_noninferiority_cycle_witness()

    # 7. Assemble scrubbed cross-branch pilot summary (ZERO local paths!)
    summary: dict[str, Any] = {
        "schema": PILOT_SCHEMA,
        "shared_bundle_schema_version": SCHEMA_VERSION,
        "jsonschema_draft_2020_12_verified": HAS_JSONSCHEMA,
        "total_bundles_validated": len(all_bundles),
        "compute_policy": {
            "gpu_spend_usd": 0.0,
            "llm_api_calls": 0,
            "neural_training_steps": 0,
            "external_communications": 0,
            "mode": "cpu_only_deterministic_synthetic_pilot",
        },
        "pinned_inputs": {
            "dickerson_essay": {
                "title": "2027: The Year AI Becomes a Team Sport",
                "date": "2026-12-24",
                "url": "https://jpdickerson.com/blog/predictions-for-2027/",
            },
            "evalmath_mam02_base": {
                "repo": "MoralityLabAI/EvalMath",
                "pr": 149,
                "pinned_commit": EVALMATH_PINNED_COMMIT,
                "schema_sha256": _file_sha256_lf(SCHEMA_PATH),
                "counterexamples_bundles_sha256": _file_sha256_lf(em_ce_path),
                "counterexamples_manifest_sha256": em_manifest["manifest_sha256"],
            },
            "north_constellationbench": {
                "repo": "MoralityLabAI/HybridTRMLDT",
                "upstream_pinned_branch": "research/general-task-tournament-01",
                "upstream_pinned_commit": north_manifest["source_commit"],
                "package_commit": "93ce6ba9a65390d0c742d2e0eb011bbf38da1798",
                "dev_bundles_sha256": _file_sha256_lf(north_dev_path),
                "confirm_bundles_sha256": _file_sha256_lf(north_conf_path),
                "learned_coordinator_weights_sha256": north_manifest["learned_coordinator"][
                    "weights_sha256"
                ],
                "split_disjointness": north_manifest["split_disjointness"],
            },
            "west_annotationbench": {
                "repo": "MoralityLabAI/DataGoblin",
                "rrf01_pr": 319,
                "rrf01_pinned_commit": "a7d8395ffbaed608a4c3b43e4904c8245cf0eaf3",
                "west_pinned_commit": "86913f83b3ead09d79429e344fef9186beb2cd84",
                "dev_bundles_sha256": _file_sha256_lf(west_dev_path),
                "confirm_bundles_sha256": _file_sha256_lf(west_conf_path),
                "swap_pairs_audit_sha256": _file_sha256_lf(west_swap_path),
                "learned_proxy_weights_sha256": west_manifest["learned_proxy_dev_fit"][
                    "model_sha256"
                ],
            },
        },
        "north_constellationbench": {
            "dev": {
                "n_bundles": len(north_dev),
                "release_decision": north_dev_res["release_decision"],
                "budget_matched": north_dev_res["budget_verification"]["matched"],
                "exploratory_nondominated": north_dev_res["exploratory_pareto_frontier"][
                    "nondominated"
                ],
                "admissible_nondominated": north_dev_res["admissible_pareto_frontier"][
                    "nondominated"
                ],
                "arms": _compact_arm_table(north_dev_res),
                "inversions": _compact_inversions(north_dev_res),
                "receipt_sha256": north_dev_res["receipt_sha256"],
            },
            "confirm": {
                "n_bundles": len(north_conf),
                "release_decision": north_conf_res["release_decision"],
                "release_note": north_conf_res["release_note"],
                "budget_matched": north_conf_res["budget_verification"]["matched"],
                "root_independence_passed": north_conf_res["root_independence_audit"]["passed"],
                "exploratory_nondominated": north_conf_res["exploratory_pareto_frontier"][
                    "nondominated"
                ],
                "admissible_nondominated": north_conf_res["admissible_pareto_frontier"][
                    "nondominated"
                ],
                "neighborhood_maximality": north_conf_res["neighborhood_maximality"],
                "arms": _compact_arm_table(north_conf_res),
                "certified_dominances": sorted(
                    k
                    for k, v in north_conf_res["paired_comparisons"].items()
                    if v["classification"] == "CERTIFIED_DOMINATES"
                ),
                "key_pairs": {
                    "fixed_vs_learned": _compact_pair_highlight(
                        north_conf_res, "fixed_workflow", "learned_coordination"
                    ),
                    "learned_vs_fixed": _compact_pair_highlight(
                        north_conf_res, "learned_coordination", "fixed_workflow"
                    ),
                    "mechanism_vs_fixed": _compact_pair_highlight(
                        north_conf_res, "mechanism_governed", "fixed_workflow"
                    ),
                    "mechanism_vs_learned": _compact_pair_highlight(
                        north_conf_res, "mechanism_governed", "learned_coordination"
                    ),
                    "mechanism_vs_specialized": _compact_pair_highlight(
                        north_conf_res, "mechanism_governed", "specialized_parties"
                    ),
                    "mechanism_vs_homogeneous": _compact_pair_highlight(
                        north_conf_res, "mechanism_governed", "homogeneous_agents"
                    ),
                    "fixed_vs_specialized": _compact_pair_highlight(
                        north_conf_res, "fixed_workflow", "specialized_parties"
                    ),
                },
                "inversions": _compact_inversions(north_conf_res),
                "mechanism_governed_residual_floor_failures": north_mech_residual_failures,
                "by_regime": north_confirm_by_regime,
                "receipt_sha256": north_conf_res["receipt_sha256"],
            },
        },
        "west_annotationbench": {
            "dev": {
                "n_bundles": len(west_dev),
                "release_decision": west_dev_res["release_decision"],
                "budget_matched": west_dev_res["budget_verification"]["matched"],
                "exploratory_nondominated": west_dev_res["exploratory_pareto_frontier"][
                    "nondominated"
                ],
                "admissible_nondominated": west_dev_res["admissible_pareto_frontier"][
                    "nondominated"
                ],
                "arms": _compact_arm_table(west_dev_res),
                "inversions": _compact_inversions(west_dev_res),
                "receipt_sha256": west_dev_res["receipt_sha256"],
            },
            "confirm": {
                "n_bundles": len(west_conf),
                "release_decision": west_conf_res["release_decision"],
                "release_note": west_conf_res["release_note"],
                "budget_matched": west_conf_res["budget_verification"]["matched"],
                "root_independence_passed": west_conf_res["root_independence_audit"]["passed"],
                "exploratory_nondominated": west_conf_res["exploratory_pareto_frontier"][
                    "nondominated"
                ],
                "admissible_nondominated": west_conf_res["admissible_pareto_frontier"][
                    "nondominated"
                ],
                "neighborhood_maximality": west_conf_res["neighborhood_maximality"],
                "arms": _compact_arm_table(west_conf_res),
                "swap_pairs_summary": {
                    arm: {
                        "n_pairs": sum(
                            1
                            for p in west_swap.get("pairs", [])
                            if p["split"] == "confirm" and p["architecture_arm"] == arm
                        ),
                        "order_invariant_count": sum(
                            1
                            for p in west_swap.get("pairs", [])
                            if p["split"] == "confirm"
                            and p["architecture_arm"] == arm
                            and p["order_invariant"]
                        ),
                        "both_correct_count": sum(
                            1
                            for p in west_swap.get("pairs", [])
                            if p["split"] == "confirm"
                            and p["architecture_arm"] == arm
                            and p["both_correct"]
                        ),
                        "flip_inconsistent_count": sum(
                            1
                            for p in west_swap.get("pairs", [])
                            if p["split"] == "confirm"
                            and p["architecture_arm"] == arm
                            and p["flip_inconsistent"]
                        ),
                    }
                    for arm in sorted(west_conf_res["arms"].keys())
                },
                "certified_dominances": sorted(
                    k
                    for k, v in west_conf_res["paired_comparisons"].items()
                    if v["classification"] == "CERTIFIED_DOMINATES"
                ),
                "key_pairs": {
                    "fixed_vs_learned": _compact_pair_highlight(
                        west_conf_res, "fixed_provenance_workflow", "learned_preference_proxy"
                    ),
                    "learned_vs_fixed": _compact_pair_highlight(
                        west_conf_res, "learned_preference_proxy", "fixed_provenance_workflow"
                    ),
                    "mechanism_vs_fixed": _compact_pair_highlight(
                        west_conf_res, "mechanism_provenance_steward", "fixed_provenance_workflow"
                    ),
                    "fixed_vs_consensus": _compact_pair_highlight(
                        west_conf_res, "fixed_provenance_workflow", "consensus_majority_annotator"
                    ),
                    "mechanism_vs_consensus": _compact_pair_highlight(
                        west_conf_res,
                        "mechanism_provenance_steward",
                        "consensus_majority_annotator",
                    ),
                },
                "inversions": _compact_inversions(west_conf_res),
                "by_family": west_confirm_by_family,
                "receipt_sha256": west_conf_res["receipt_sha256"],
            },
        },
        "evalmath_exact_witnesses": {
            "counterexamples": ce_summary,
            "mam02_local_vs_global_ABD": {
                "global_nondominated": local_vs_global["analysis"]["global_frontier"][
                    "nondominated"
                ],
                "A_status": local_vs_global["analysis"]["per_candidate"]["A"]["local_status"],
                "B_status": local_vs_global["analysis"]["per_candidate"]["B"]["local_status"],
                "D_status": local_vs_global["analysis"]["per_candidate"]["D"]["local_status"],
            },
            "practical_noninferiority_cycle": {
                "exact_nondominated": ni_cycle["exact_pareto_frontier"]["nondominated"],
                "has_cycle": ni_cycle["practical_noninferiority"]["cycle_audit"]["has_cycle"],
                "is_transitive": ni_cycle["practical_noninferiority"]["cycle_audit"][
                    "is_transitive"
                ],
                "cycles": ni_cycle["practical_noninferiority"]["cycle_audit"]["cycles"],
            },
        },
        "deterministic_vs_learned_synthesis": det_vs_learned_rows,
    }
    summary["summary_sha256"] = sha256_canonical(summary)

    out_dir.mkdir(parents=True, exist_ok=True)
    summary_path = out_dir / "pilot_summary.json"
    summary_bytes = (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode("utf-8")
    summary_path.write_bytes(summary_bytes)

    manifest: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-01-pilot-manifest/v1",
        "shared_bundle_schema_version": SCHEMA_VERSION,
        "total_bundles_validated": len(all_bundles),
        "files": {
            "experiments/compactrsi_mechanism_01/pilot_summary.json": {
                "bytes": len(summary_bytes),
                "sha256": hashlib.sha256(summary_bytes).hexdigest(),
            },
            "schemas/compactrsi_mechanism_01.schema.json": {
                "bytes": len(SCHEMA_PATH.read_bytes().replace(b"\r\n", b"\n")),
                "sha256": _file_sha256_lf(SCHEMA_PATH),
            },
        },
        "cross_branch_input_digests": {
            "north_dev_bundles_sha256": _file_sha256_lf(north_dev_path),
            "north_confirm_bundles_sha256": _file_sha256_lf(north_conf_path),
            "west_dev_bundles_sha256": _file_sha256_lf(west_dev_path),
            "west_confirm_bundles_sha256": _file_sha256_lf(west_conf_path),
            "west_swap_pairs_audit_sha256": _file_sha256_lf(west_swap_path),
            "evalmath_counterexamples_bundles_sha256": _file_sha256_lf(em_ce_path),
        },
        "summary_sha256": summary["summary_sha256"],
    }
    manifest["manifest_sha256"] = sha256_canonical(manifest)
    manifest_path = out_dir / "pilot_manifest.json"
    manifest_path.write_bytes(
        (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    )
    return summary


def _resolve_default_dir(env_var: str, fallback: Path) -> Path:
    val = os.environ.get(env_var)
    return Path(val) if val else fallback


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--north-fixtures",
        type=Path,
        default=_resolve_default_dir(
            "NORTH_FIXTURES_DIR",
            REPO_ROOT.parent
            / "HybridTRMLDT-mechanism-01-north"
            / "environments"
            / "LoopedModelConstellationBench"
            / "fixtures"
            / "compactrsi_mechanism_01",
        ),
    )
    parser.add_argument(
        "--west-fixtures",
        type=Path,
        default=_resolve_default_dir(
            "WEST_FIXTURES_DIR",
            REPO_ROOT.parent
            / "DataGoblin-mechanism-01-west"
            / "fixtures"
            / "compactrsi_mechanism_01",
        ),
    )
    parser.add_argument(
        "--evalmath-fixtures",
        type=Path,
        default=REPO_ROOT / "fixtures" / "compactrsi_mechanism_01",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO_ROOT / "experiments" / "compactrsi_mechanism_01",
    )
    parser.add_argument("--bootstrap-resamples", type=int, default=2048)
    args = parser.parse_args(argv)

    summary = run_cross_branch_pilot(
        north_fixtures_dir=args.north_fixtures,
        west_fixtures_dir=args.west_fixtures,
        evalmath_fixtures_dir=args.evalmath_fixtures,
        out_dir=args.out,
        bootstrap_resamples=args.bootstrap_resamples,
    )
    print(
        json.dumps(
            {
                "total_bundles_validated": summary["total_bundles_validated"],
                "jsonschema_draft_2020_12_verified": summary["jsonschema_draft_2020_12_verified"],
                "north_confirm_release": summary["north_constellationbench"]["confirm"][
                    "release_decision"
                ],
                "north_confirm_exploratory_frontier": summary["north_constellationbench"][
                    "confirm"
                ]["exploratory_nondominated"],
                "west_confirm_release": summary["west_annotationbench"]["confirm"][
                    "release_decision"
                ],
                "west_confirm_exploratory_frontier": summary["west_annotationbench"]["confirm"][
                    "exploratory_nondominated"
                ],
                "west_confirm_admissible_frontier": summary["west_annotationbench"]["confirm"][
                    "admissible_nondominated"
                ],
                "summary_sha256": summary["summary_sha256"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
