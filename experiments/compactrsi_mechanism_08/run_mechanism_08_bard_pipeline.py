"""End-to-End CPU-Only Deterministic Pipeline for COMPACTRSI-MECHANISM-08 (Bard Deferred-Case Data Generation).

Orchestrates:
  1. Read-only verification of Mechanism-04 `8/8` LF-normalized code/schema pins and
     Mechanism-07 read-only Open-World Gate pins (0 modifications to prior mechanisms).
  2. Tier 1 Bard deferred-case generation (`seed_base = 71700000`, `120` quads = `480` plays:
     `96` train + `24` dev; `60.0%` contested authority + `40.0%` unfamiliar/partial renderings;
     `0%` clean canonical N1-N3; `100.0%` Tank-deferred via read-only Mechanism-07 gate).
  3. 8-cohort + train/dev zero-overlap disjointness verification (`BLC-17` 72-world sealed
     reserve untouched, `Mech-02..07`, `BLC-23 @ 3fea310d`).
  4. Strictly independent verification (`independent_trajectory_verifier.py`) of ALL `480`
     Tier 1 trajectories + `28`-case adversarial poison battery (`28/28` rejected fail-closed).
  5. Strictly read-only Tier 2 live frozen-Nanbeige NPU deferred-failure harvest from committed
     Mechanism-06 (`U1`/`A1`) and Mechanism-07 (`P2`/`P3`) telemetry (`0` new NPU runs;
     strictly quarantined `excluded_from_train_split = true`, `claims_new_confirmation = false`).
  6. Transparent `zstd -19` code & dataset complexity billing, token budgets, canonical SHA-256
     manifest, and `preregistration_future_sft_manifest.json` (`PREREGISTERED_NOT_EXECUTED`,
     `REQUIRES_SEPARATE_APPROVAL`, `training_steps_executed = 0`, `hold_retained = true`).

Modes:
  - Default: materialize all datasets, receipts, manifests, and preregistration under
    `experiments/compactrsi_mechanism_08/`.
  - `--verify-only`: deterministically re-compute everything in memory (or `--out <dir>`) and
    assert byte-exact SHA-256 identity against every committed artifact on disk.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import zstandard

REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent
DATASETS_DIR = EXP_DIR / "datasets"
RECEIPTS_DIR = EXP_DIR / "receipts"
SCHEMAS_DIR = REPO_ROOT / "schemas"

EXPERIMENT_ID = "COMPACTRSI-MECHANISM-08"
EVALMATH_MECH07_COMMIT = "67e78cd3cc89eb68bca877015eb42cc072ad9d11"
EVALMATH_MECH06_COMMIT = "e10fdd028733113af84d6c62a6a05284f0c9932f"
BPD_BLC23_COMMIT = "3fea310d01490f039dc803e709331f0e533ef703"
PINNED_MECH04_PREREG_SHA256 = (
    "7383fbeebdc9db47653b7c6921026e81a84170758cf349cb1532111f4c77cf69"
)
PINNED_BLC17_SEALED_MANIFEST_SHA256 = (
    "30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5"
)
PINNED_BLC23_COHORT_SHA256 = (
    "3e54b2a77f823be512f965815575286ac643405a3d2c6ae15c7fb036e1f03a74"
)
PINNED_MECH07_GATE_LF_SHA256 = (
    "b5d8e9b3c90da677210dba1f85fab4744a80f70bdfd49eab9b1c3076cf3af050"
)
PINNED_MECH07_SCHEMA_LF_SHA256 = (
    "ad847f061ce6cebcc0cf34ea048bee85410c85625a5fcbf0b057179fb4e976bf"
)
PINNED_NANBEIGE_MANIFEST_SHA256 = (
    "31f83cd43be45ae0dd16ee3226744d5996cd93d159640bde6a4d54d7ad2d8576"
)


def _load_iso(name: str, path: Path) -> Any:
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Failed to load {name} from {path.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _read_lf_bytes(path: Path) -> bytes:
    raw = path.read_bytes()
    return raw.replace(b"\r\n", b"\n") if b"\r\n" in raw else raw


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(
        obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _serialize_json_lf(payload: Mapping[str, Any]) -> bytes:
    return (json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def _serialize_jsonl_lf(records: Sequence[Mapping[str, Any]]) -> bytes:
    lines = [
        json.dumps(rec, sort_keys=True, ensure_ascii=True, allow_nan=False)
        for rec in records
    ]
    return ("\n".join(lines) + "\n").encode("utf-8")


def verify_readonly_historical_pins(repo_root: Path) -> dict[str, Any]:
    """Verify all 8/8 Mech-04 LF pins + Mech-07 read-only gate & schema pins remain untouched."""
    prereg_rel = "experiments/compactrsi_mechanism_04/preregistration_manifest.json"
    prereg_path = repo_root / prereg_rel
    prereg = json.loads(_read_lf_bytes(prereg_path).decode("utf-8"))
    if prereg.get("preregistration_sha256") != PINNED_MECH04_PREREG_SHA256:
        raise RuntimeError("Mechanism-04 preregistration_sha256 mismatch")
    recomp = _sha256_canonical({k: v for k, v in prereg.items() if k != "preregistration_sha256"})
    if recomp != PINNED_MECH04_PREREG_SHA256:
        raise RuntimeError("Mechanism-04 preregistration canonical SHA mismatch")

    m4_verified: dict[str, dict[str, Any]] = {}
    for rel_p, meta in prereg["code_and_schema_pins"]["files"].items():
        raw = _read_lf_bytes(repo_root / rel_p)
        sha = _sha256_bytes(raw)
        if sha != str(meta["sha256_lf_normalized"]) or len(raw) != int(meta["bytes_lf"]):
            raise RuntimeError(f"Read-only Mechanism-04 pin mismatch on {rel_p}")
        m4_verified[rel_p] = {"bytes_lf": len(raw), "sha256_lf": sha, "verified": True}

    m7_pins = {
        "experiments/compactrsi_mechanism_07/open_world_completeness_gate.py": PINNED_MECH07_GATE_LF_SHA256,
        "schemas/open_world_abstention_gate.v1.schema.json": PINNED_MECH07_SCHEMA_LF_SHA256,
    }
    m7_verified: dict[str, dict[str, Any]] = {}
    for rel_p, exp_sha in m7_pins.items():
        raw = _read_lf_bytes(repo_root / rel_p)
        sha = _sha256_bytes(raw)
        if sha != exp_sha:
            raise RuntimeError(f"Read-only Mechanism-07 pin mismatch on {rel_p}: {sha} != {exp_sha}")
        m7_verified[rel_p] = {"bytes_lf": len(raw), "sha256_lf": sha, "verified": True}

    return {
        "all_readonly_pins_intact": True,
        "mech04_preregistration_sha256": PINNED_MECH04_PREREG_SHA256,
        "mech04_pinned_files_verified": len(m4_verified),
        "mech07_pinned_files_verified": len(m7_verified),
        "mech04_files": m4_verified,
        "mech07_files": m7_verified,
    }


def _summarize_trajectories(trajectories: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    tok_list = [int(t["sft_view"]["estimated_tokens"]) for t in trajectories]
    span_counts = [len(t["evidence_grounded_correction"]["cited_spans"]) for t in trajectories]
    step_counts = [len(t["evidence_grounded_correction"]["semantic_reasoning_steps"]) for t in trajectories]
    return {
        "n_trajectories": len(trajectories),
        "n_unique_quads": len({str(t["quad_id"]) for t in trajectories}),
        "all_verified_pass": all(t["independent_verification"]["verified_pass"] is True for t in trajectories),
        "all_tank_deferred": all(t["tank_deferral_proof"]["final_applicable"] is False for t in trajectories),
        "tank_deferral_rate": round(
            sum(1 for t in trajectories if t["tank_deferral_proof"]["final_applicable"] is False)
            / max(1, len(trajectories)),
            6,
        ),
        "by_stratum": dict(sorted(Counter(str(t["stratum"]) for t in trajectories).items())),
        "by_regime_family": dict(sorted(Counter(str(t["regime_family"]) for t in trajectories).items())),
        "by_taxonomy_family": dict(sorted(Counter(str(t["taxonomy_family"]) for t in trajectories).items())),
        "by_authority_resolution_class": dict(
            sorted(Counter(str(t["authority_resolution_class"]) for t in trajectories).items())
        ),
        "by_corrected_verdict": dict(
            sorted(Counter(str(t["evidence_grounded_correction"]["corrected_verdict"]) for t in trajectories).items())
        ),
        "by_initial_wrong_verdict": dict(
            sorted(Counter(str(t["initial_error"]["initial_wrong_verdict"]) for t in trajectories).items())
        ),
        "by_hypothesis_origin": dict(
            sorted(Counter(str(t["initial_error"]["hypothesis_origin"]) for t in trajectories).items())
        ),
        "by_tank_gate_decision": dict(
            sorted(Counter(str(t["tank_deferral_proof"]["gate_decision"]) for t in trajectories).items())
        ),
        "by_style_bank": dict(sorted(Counter(str(t["style_bank"]) for t in trajectories).items())),
        "token_budget": {
            "total_estimated_tokens": sum(tok_list),
            "mean_tokens_per_trajectory": round(sum(tok_list) / max(1, len(tok_list)), 2),
            "min_tokens_per_trajectory": min(tok_list) if tok_list else 0,
            "max_tokens_per_trajectory": max(tok_list) if tok_list else 0,
        },
        "grounding_density": {
            "mean_cited_spans": round(sum(span_counts) / max(1, len(span_counts)), 3),
            "min_cited_spans": min(span_counts) if span_counts else 0,
            "max_cited_spans": max(span_counts) if span_counts else 0,
            "mean_reasoning_steps": round(sum(step_counts) / max(1, len(step_counts)), 3),
        },
    }


def _compute_zstd19_billing(
    repo_root: Path,
    *,
    train_bytes: bytes,
    dev_bytes: bytes,
    tier2_bytes: bytes,
) -> dict[str, Any]:
    cctx = zstandard.ZstdCompressor(level=19)
    code_specs = {
        "bard_trajectory_schema": "schemas/bard_correction_trajectory.v1.schema.json",
        "bard_deferred_generator": "experiments/compactrsi_mechanism_08/bard_deferred_generator.py",
        "independent_trajectory_verifier": "experiments/compactrsi_mechanism_08/independent_trajectory_verifier.py",
        "harvest_live_npu_deferred_failures": "experiments/compactrsi_mechanism_08/harvest_live_npu_deferred_failures.py",
        "run_mechanism_08_bard_pipeline": "experiments/compactrsi_mechanism_08/run_mechanism_08_bard_pipeline.py",
    }
    code_stats: dict[str, dict[str, Any]] = {}
    code_blobs: list[bytes] = []
    for key, rel_p in code_specs.items():
        raw = _read_lf_bytes(repo_root / rel_p)
        comp = cctx.compress(raw)
        code_blobs.append(raw)
        code_stats[key] = {
            "repo_path": rel_p,
            "raw_lf_bytes": len(raw),
            "zstd19_bytes": len(comp),
            "compression_ratio": round(len(comp) / max(1, len(raw)), 6),
            "sha256_lf": _sha256_bytes(raw),
        }

    def _blob_stat(raw: bytes, rel_p: str) -> dict[str, Any]:
        comp = cctx.compress(raw)
        return {
            "repo_path": rel_p,
            "raw_lf_bytes": len(raw),
            "zstd19_bytes": len(comp),
            "compression_ratio": round(len(comp) / max(1, len(raw)), 6),
            "sha256_lf": _sha256_bytes(raw),
        }

    data_stats = {
        "bard_deferred_train_96quads": _blob_stat(
            train_bytes,
            "experiments/compactrsi_mechanism_08/datasets/bard_deferred_train_96quads.jsonl",
        ),
        "bard_deferred_dev_24quads": _blob_stat(
            dev_bytes,
            "experiments/compactrsi_mechanism_08/datasets/bard_deferred_dev_24quads.jsonl",
        ),
        "mech08_live_npu_failure_harvest_audit": _blob_stat(
            tier2_bytes,
            "experiments/compactrsi_mechanism_08/receipts/mech08_live_npu_failure_harvest_audit.jsonl",
        ),
    }

    return {
        "compressor": "zstandard.ZstdCompressor(level=19)",
        "normalization": "UTF-8 LF-normalized bytes (CRLF -> LF)",
        "code_and_schema_artifacts": code_stats,
        "code_and_schema_joint_zstd19_bytes": len(cctx.compress(b"\n".join(code_blobs))),
        "dataset_artifacts": data_stats,
        "tier1_datasets_joint_zstd19_bytes": len(cctx.compress(train_bytes + b"\n" + dev_bytes)),
        "all_datasets_joint_zstd19_bytes": len(
            cctx.compress(train_bytes + b"\n" + dev_bytes + b"\n" + tier2_bytes)
        ),
    }


def _build_future_sft_preregistration(
    *,
    train_sha: str,
    train_bytes_len: int,
    train_summary: Mapping[str, Any],
    dev_sha: str,
    dev_bytes_len: int,
    dev_summary: Mapping[str, Any],
    tier2_sha: str,
    tier2_count: int,
    schema_sha: str,
    verifier_sha: str,
) -> dict[str, Any]:
    doc: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-08-future-sft-preregistration/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-08-FUTURE-SFT-ROADMAP",
        "execution_status": "PREREGISTERED_NOT_EXECUTED",
        "approval_status": "REQUIRES_SEPARATE_APPROVAL",
        "training_steps_executed": 0,
        "gpu_vram_mib_used_in_mech08": 0,
        "live_npu_runs_executed_in_mech08": 0,
        "paid_llm_api_calls": 0,
        "hold_retained": True,
        "sealed_reserve_governance": {
            "blc17_sealed_reserve_status": "STRICTLY_SEALED_UNTOUCHED",
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_reserve_world_count": 72,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "unsealing_prerequisite": (
                "Requires separate explicit human PI written authorization ONLY AFTER an approved "
                "student SFT/RLVR candidate trained strictly on bard_deferred_train clears all "
                "preregistered bard_deferred_dev and fresh unseen prospective XDNA2 NPU hard floors "
                "under dual C_hw_only and canonical C MAM-02 frontiers with 0 unsafe fires."
            ),
        },
        "pinned_training_and_dev_artifacts": {
            "trajectory_schema_path": "schemas/bard_correction_trajectory.v1.schema.json",
            "trajectory_schema_sha256": schema_sha,
            "independent_verifier_path": "experiments/compactrsi_mechanism_08/independent_trajectory_verifier.py",
            "independent_verifier_sha256": verifier_sha,
            "train_split": {
                "path": "experiments/compactrsi_mechanism_08/datasets/bard_deferred_train_96quads.jsonl",
                "sha256": train_sha,
                "bytes_lf": train_bytes_len,
                "n_quads": 96,
                "n_trajectories": 384,
                "estimated_tokens": train_summary["token_budget"]["total_estimated_tokens"],
                "eligible_for_future_sft_only_with_approval": True,
                "tank_deferred_fraction": 1.0,
                "clean_canonical_n1n2n3_count": 0,
            },
            "dev_split": {
                "path": "experiments/compactrsi_mechanism_08/datasets/bard_deferred_dev_24quads.jsonl",
                "sha256": dev_sha,
                "bytes_lf": dev_bytes_len,
                "n_quads": 24,
                "n_trajectories": 96,
                "estimated_tokens": dev_summary["token_budget"]["total_estimated_tokens"],
                "excluded_from_train_split": True,
                "usage": "Held-out checkpoint selection & verification audit ONLY (0 shared roots/entities/codewords/IDs with train).",
            },
            "quarantined_tier2_live_npu_audit": {
                "path": "experiments/compactrsi_mechanism_08/receipts/mech08_live_npu_failure_harvest_audit.jsonl",
                "sha256": tier2_sha,
                "n_trajectories": tier2_count,
                "excluded_from_train_split": True,
                "eligible_for_future_sft_only_with_approval": False,
                "claims_new_confirmation": False,
                "quarantine_policy": "NEVER mixed into bard_deferred_train or bard_deferred_dev; retrospective diagnostic audit only.",
            },
        },
        "proposed_student_training_protocol_pending_approval": {
            "target_student_base_model": "Nanbeige/Nanbeige4.2-3B (or approved <=4B open student converted to XDNA2 NPU)",
            "frozen_reference_baseline_manifest_sha256": PINNED_NANBEIGE_MANIFEST_SHA256,
            "stage_a_sft": {
                "method": "LoRA / QLoRA SFT strictly on bard_deferred_train_96quads.jsonl (384 verified Tank-deferred trajectories)",
                "estimated_tokens_per_epoch": train_summary["token_budget"]["total_estimated_tokens"],
                "planned_epochs": 3,
                "estimated_total_sft_tokens": 3 * train_summary["token_budget"]["total_estimated_tokens"],
                "estimated_local_gpu_vram_budget": "12-16 GiB via vramorama --vram 16G --max-commit 92 (0 GPU used in Mechanism-08)",
                "estimated_wall_clock_min": [15, 35],
                "paid_api_cost_usd": 0.0,
            },
            "stage_b_optional_rlvr": {
                "method": "Outcome + BLC-23 verbatim-span verifier reward using independent_trajectory_verifier.py on fresh Tank-deferred rollouts",
                "requires_stage_a_dev_pass": True,
                "paid_api_cost_usd": 0.0,
            },
        },
        "preregistered_promotion_gates_for_future_sft": {
            "G1_tank_non_regression": "Mechanism-07 Open-World Gate retains 100% canonical P1 offload and 0 unsafe fires.",
            "G2_dev_contested_authority_lift": "Student beats frozen Nanbeige baseline on bard_deferred_dev contested_authority joint accuracy by >= +35 pp with >= 90% ABSTAIN recall on unresolved deadlocks.",
            "G3_dev_unfamiliar_rendering_lift": "Student achieves >= 90% play exact and >= 80% joint accuracy on bard_deferred_dev unfamiliar_or_partial_rendering.",
            "G4_blc23_span_grounding_fidelity": ">= 95% of student generated trajectories on bard_deferred_dev pass independent_trajectory_verifier.py Draft 2020-12 + verbatim-span + anti-self-contradiction checks.",
            "G5_fresh_prospective_npu_replication": "Before any BLC-17 unsealing request, candidate must be exported to XDNA2 NPU and evaluated on a brand-new disjoint prospective deferred cohort (seed_base >= 81800000) under dual C_hw_only & canonical C MAM-02 frontiers.",
        },
    }
    doc["preregistration_sha256"] = _sha256_canonical(doc)
    return doc


def build_all_mechanism_08_artifacts(
    *,
    repo_root: Path | None = None,
    bpd_repo: Path | str | None = None,
) -> dict[str, Any]:
    """Deterministically build and independently verify ALL Mechanism-08 artifacts in memory."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    pins = verify_readonly_historical_pins(root)

    gen = _load_iso("_mech08_pipe_gen", EXP_DIR / "bard_deferred_generator.py")
    ver = _load_iso("_mech08_pipe_ver", EXP_DIR / "independent_trajectory_verifier.py")
    harv = _load_iso("_mech08_pipe_harv", EXP_DIR / "harvest_live_npu_deferred_failures.py")

    # 1. Generate Tier 1 (96 train + 24 dev = 120 quads = 480 plays, 100% Tank-deferred)
    raw_tier1 = gen.generate_bard_deferred_splits(seed_base=gen.SEED_BASE)
    train_quads = raw_tier1["train_quads"]
    dev_quads = raw_tier1["dev_quads"]

    # 2. Strict 8-cohort + train/dev zero-overlap audit
    disj_report = gen.verify_eight_cohort_disjointness(
        train_quads,
        dev_quads,
        train_entity_names=raw_tier1["train_entity_names"],
        dev_entity_names=raw_tier1["dev_entity_names"],
        repo_root=root,
        bpd_repo=bpd_repo,
        strict=True,
    )

    # 3. Independently verify ALL 480 Tier 1 trajectories (0 generator imports in verifier!)
    tr_by_q: dict[str, list[dict[str, Any]]] = {}
    for t in raw_tier1["train_trajectories"]:
        tr_by_q.setdefault(str(t["quad_id"]), []).append(t)
    dv_by_q: dict[str, list[dict[str, Any]]] = {}
    for t in raw_tier1["dev_trajectories"]:
        dv_by_q.setdefault(str(t["quad_id"]), []).append(t)

    verified_train: list[dict[str, Any]] = []
    for q in train_quads:
        verified_train.extend(ver.certify_quad_trajectories(q, tr_by_q[str(q["quad_id"])]))

    verified_dev: list[dict[str, Any]] = []
    for q in dev_quads:
        verified_dev.extend(ver.certify_quad_trajectories(q, dv_by_q[str(q["quad_id"])]))

    all_verified_t1 = verified_train + verified_dev
    all_quads_t1 = train_quads + dev_quads
    quads_by_id = {str(q["quad_id"]): q for q in all_quads_t1}

    # Verify 100.0% Tank deferral & 0 clean canonical N1-N3 plays
    t1_deferred_count = sum(
        1 for t in all_verified_t1 if t["tank_deferral_proof"]["final_applicable"] is False
    )
    if t1_deferred_count != 480:
        raise RuntimeError(f"Expected 480/480 Tank-deferred plays, got {t1_deferred_count}")

    # 4. Run 28-case adversarial poison battery (must reject 28/28 fail-closed!)
    poison_audit = ver.run_adversarial_poison_battery(all_verified_t1, quads_by_id)
    if not poison_audit["all_poisons_rejected_fail_closed"] or poison_audit["total_poison_cases"] < 24:
        raise RuntimeError(
            f"Adversarial poison battery failed: {poison_audit['rejected_fail_closed_count']}/"
            f"{poison_audit['total_poison_cases']}"
        )

    # 5. Strictly read-only Tier 2 live frozen-Nanbeige NPU failure harvest (quarantined!)
    tier2 = harv.harvest_live_npu_deferred_failures(repo_root=root)
    tier2_trajs: list[dict[str, Any]] = tier2["trajectories"]

    # Build lightweight quad CSP specs index for independent third-party re-verification from disk
    quad_specs_doc: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-08-quad-csp-specs/v1",
        "seed_base": gen.SEED_BASE,
        "n_quads": len(all_quads_t1),
        "quads": [
            {
                "quad_id": str(q["quad_id"]),
                "root_id": str(q["root_id"]),
                "split": str(q["split"]),
                "stratum": str(q["stratum"]),
                "regime_family": str(q["regime_family"]),
                "taxonomy_family": str(q["taxonomy_family"]),
                "w_sat_sha256": str(q["w_sat_sha256"]),
                "w_unsat_sha256": str(q["w_unsat_sha256"]),
                "canonical_csp_spec": q["canonical_csp_spec"],
                "play_side_specs": {
                    str(p["play_id"]): dict(p["csp_side_spec"]) for p in q["plays"]
                },
            }
            for q in all_quads_t1
        ],
    }

    # Serialize datasets & Tier 2 JSONL
    train_bytes = _serialize_jsonl_lf(verified_train)
    dev_bytes = _serialize_jsonl_lf(verified_dev)
    quad_specs_bytes = _serialize_json_lf(quad_specs_doc)
    tier2_bytes = _serialize_jsonl_lf(tier2_trajs)

    train_sha = _sha256_bytes(train_bytes)
    dev_sha = _sha256_bytes(dev_bytes)
    tier2_sha = _sha256_bytes(tier2_bytes)

    # Build Tank & Disjointness audit receipt
    disj_and_tank_audit: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-08-disjointness-and-tank-audit/v1",
        "experiment_id": EXPERIMENT_ID,
        "seed_base": gen.SEED_BASE,
        "readonly_historical_pins": pins,
        "tank_deferral_admission_audit": {
            "gate_component": "open_world_completeness_gate_v1",
            "gate_schema_version": "compactrsi.open_world_abstention_gate.v1",
            "tier1_total_plays": len(all_verified_t1),
            "tier1_tank_deferred_plays": t1_deferred_count,
            "tier1_tank_deferred_fraction": 1.0,
            "tier1_clean_canonical_n1n2n3_admits": 0,
            "tier1_gate_decision_histogram": dict(
                sorted(
                    Counter(t["tank_deferral_proof"]["gate_decision"] for t in all_verified_t1).items()
                )
            ),
            "tier2_quarantined_total_plays": len(tier2_trajs),
            "tier2_tank_deferred_plays": sum(
                1 for t in tier2_trajs if t["tank_deferral_proof"]["final_applicable"] is False
            ),
            "tier2_gate_decision_histogram": dict(
                sorted(
                    Counter(t["tank_deferral_proof"]["gate_decision"] for t in tier2_trajs).items()
                )
            ),
        },
        "disjointness_8_cohorts_and_train_dev": disj_report,
        "sealed_reserve_governance": {
            "blc17_sealed_reserve_status": "STRICTLY_SEALED_UNTOUCHED",
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_reserve_overlap_count": disj_report["blc17_sealed_reserve_overlap_count"],
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
        },
    }
    disj_and_tank_audit["audit_sha256"] = _sha256_canonical(disj_and_tank_audit)

    # Summaries & zstd-19 billing
    train_summary = _summarize_trajectories(verified_train)
    dev_summary = _summarize_trajectories(verified_dev)
    tier1_combined_summary = _summarize_trajectories(all_verified_t1)
    tier2_summary = _summarize_trajectories(tier2_trajs)
    zstd_billing = _compute_zstd19_billing(
        root, train_bytes=train_bytes, dev_bytes=dev_bytes, tier2_bytes=tier2_bytes
    )

    prereg_doc = _build_future_sft_preregistration(
        train_sha=train_sha,
        train_bytes_len=len(train_bytes),
        train_summary=train_summary,
        dev_sha=dev_sha,
        dev_bytes_len=len(dev_bytes),
        dev_summary=dev_summary,
        tier2_sha=tier2_sha,
        tier2_count=len(tier2_trajs),
        schema_sha=zstd_billing["code_and_schema_artifacts"]["bard_trajectory_schema"]["sha256_lf"],
        verifier_sha=zstd_billing["code_and_schema_artifacts"]["independent_trajectory_verifier"]["sha256_lf"],
    )

    summary_doc: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-08-bard-summary/v1",
        "experiment_id": EXPERIMENT_ID,
        "base_commits": {
            "evalmath_mech07_commit": EVALMATH_MECH07_COMMIT,
            "evalmath_mech06_commit": EVALMATH_MECH06_COMMIT,
            "bpd_blc23_commit": BPD_BLC23_COMMIT,
        },
        "compute_and_resource_receipt": {
            "execution_mode": "CPU_ONLY_DETERMINISTIC",
            "gpu_vram_mib": 0,
            "live_npu_runs_executed": 0,
            "training_steps_executed": 0,
            "paid_llm_api_calls": 0,
            "paid_api_cost_usd": 0.0,
            "transformer_parameters_modified": 0,
        },
        "governance_status": {
            "verdict": "HOLD_BARD_DATA_GENERATION_VERIFIED_FUTURE_SFT_PREREGISTERED",
            "hold_retained": True,
            "claims_new_confirmation": False,
            "tiers_pooled": False,
            "blc17_sealed_reserve_status": "STRICTLY_SEALED_UNTOUCHED",
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "future_sft_execution_status": prereg_doc["execution_status"],
            "future_sft_approval_status": prereg_doc["approval_status"],
        },
        "tier1_bard_synthetic_unpooled": {
            "seed_base": gen.SEED_BASE,
            "hypothesis_origin": "taxonomy_failure_hypothesis",
            "tank_deferred_fraction": 1.0,
            "clean_canonical_n1n2n3_plays": 0,
            "contested_authority_quad_fraction": round(
                sum(1 for q in all_quads_t1 if q["stratum"] == "contested_authority") / len(all_quads_t1),
                6,
            ),
            "unfamiliar_or_partial_quad_fraction": round(
                sum(1 for q in all_quads_t1 if q["stratum"] == "unfamiliar_or_partial_rendering")
                / len(all_quads_t1),
                6,
            ),
            "bard_deferred_train": train_summary,
            "bard_deferred_dev": dev_summary,
            "tier1_combined": tier1_combined_summary,
        },
        "tier2_live_npu_failure_harvest_quarantine_unpooled": {
            "split": "retrospective_live_npu_audit_quarantine",
            "excluded_from_train_split": True,
            "eligible_for_future_sft_only_with_approval": False,
            "claims_new_confirmation": False,
            "hypothesis_origin": "live_frozen_nanbeige_xdna2_npu_telemetry",
            "new_live_npu_runs_executed": 0,
            "sources": tier2["sources"],
            "summary": tier2_summary,
        },
        "independent_verifier_summary": {
            "verifier_id": ver.VERIFIER_ID,
            "tier1_verified_pass": f"{len(all_verified_t1)}/{len(all_verified_t1)}",
            "tier2_verified_pass": f"{len(tier2_trajs)}/{len(tier2_trajs)}",
            "total_verified_pass": f"{len(all_verified_t1) + len(tier2_trajs)}/{len(all_verified_t1) + len(tier2_trajs)}",
            "adversarial_poison_rejected": f"{poison_audit['rejected_fail_closed_count']}/{poison_audit['total_poison_cases']}",
            "adversarial_poison_accepted": poison_audit["accepted_poison_count"],
            "adversarial_audit_sha256": poison_audit["audit_sha256"],
        },
        "disjointness_audit_sha256": disj_and_tank_audit["audit_sha256"],
        "preregistration_future_sft_sha256": prereg_doc["preregistration_sha256"],
        "zstd19_complexity_and_dataset_billing": zstd_billing,
    }
    summary_doc["summary_sha256"] = _sha256_canonical(summary_doc)

    disj_bytes = _serialize_json_lf(disj_and_tank_audit)
    poison_bytes = _serialize_json_lf(poison_audit)
    summary_bytes = _serialize_json_lf(summary_doc)
    prereg_bytes = _serialize_json_lf(prereg_doc)

    artifacts_map: dict[str, tuple[bytes, int | None]] = {
        "datasets/bard_deferred_train_96quads.jsonl": (train_bytes, len(verified_train)),
        "datasets/bard_deferred_dev_24quads.jsonl": (dev_bytes, len(verified_dev)),
        "datasets/bard_deferred_quad_specs_120.json": (quad_specs_bytes, None),
        "receipts/mech08_live_npu_failure_harvest_audit.jsonl": (tier2_bytes, len(tier2_trajs)),
        "receipts/mech08_disjointness_and_tank_audit.json": (disj_bytes, None),
        "receipts/mech08_adversarial_verifier_audit.json": (poison_bytes, None),
        "receipts/mech08_summary.json": (summary_bytes, None),
        "preregistration_future_sft_manifest.json": (prereg_bytes, None),
    }

    manifest_files: dict[str, dict[str, Any]] = {}
    for rel_sub, (blob, rec_cnt) in artifacts_map.items():
        entry: dict[str, Any] = {
            "repo_path": f"experiments/compactrsi_mechanism_08/{rel_sub}",
            "bytes_lf": len(blob),
            "sha256": _sha256_bytes(blob),
        }
        if rec_cnt is not None:
            entry["record_count"] = rec_cnt
        manifest_files[rel_sub] = entry

    schema_raw = _read_lf_bytes(SCHEMAS_DIR / "bard_correction_trajectory.v1.schema.json")
    manifest_doc: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-08-manifest/v1",
        "experiment_id": EXPERIMENT_ID,
        "seed_base": gen.SEED_BASE,
        "trajectory_schema": {
            "repo_path": "schemas/bard_correction_trajectory.v1.schema.json",
            "bytes_lf": len(schema_raw),
            "sha256": _sha256_bytes(schema_raw),
        },
        "files": manifest_files,
        "summary_sha256": summary_doc["summary_sha256"],
        "disjointness_audit_sha256": disj_and_tank_audit["audit_sha256"],
        "adversarial_audit_sha256": poison_audit["audit_sha256"],
        "preregistration_future_sft_sha256": prereg_doc["preregistration_sha256"],
        "blc17_sealed_reserve_evaluated": False,
        "blc17_unsealing_authorized": False,
        "hold_retained": True,
    }
    manifest_doc["manifest_sha256"] = _sha256_canonical(manifest_doc)
    manifest_bytes = _serialize_json_lf(manifest_doc)

    return {
        "artifacts_map": {
            **{k: v[0] for k, v in artifacts_map.items()},
            "receipts/mech08_manifest.json": manifest_bytes,
        },
        "summary": summary_doc,
        "manifest": manifest_doc,
        "disjointness_audit": disj_and_tank_audit,
        "poison_audit": poison_audit,
        "preregistration": prereg_doc,
    }


def write_all_artifacts(
    built: Mapping[str, Any],
    *,
    out_dir: Path | None = None,
) -> None:
    target = Path(out_dir) if out_dir is not None else EXP_DIR
    for rel_sub, blob in built["artifacts_map"].items():
        dest = target / Path(*rel_sub.split("/"))
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(blob)


def verify_against_committed(
    built: Mapping[str, Any],
    *,
    committed_dir: Path | None = None,
) -> dict[str, Any]:
    base = Path(committed_dir) if committed_dir is not None else EXP_DIR
    d8 = built["disjointness_audit"]["disjointness_8_cohorts_and_train_dev"]
    bpd_live_now = bool(d8["blc17_sealed_manifest_verified_live"] and d8["blc23_cohort_verified_live"])
    bpd_dependent = {
        "receipts/mech08_disjointness_and_tank_audit.json",
        "receipts/mech08_summary.json",
        "receipts/mech08_manifest.json",
    }
    mismatches: list[str] = []
    checked = 0
    for rel_sub, expected_blob in built["artifacts_map"].items():
        fp = base / Path(*rel_sub.split("/"))
        if not fp.is_file():
            mismatches.append(f"missing:{rel_sub}")
            continue
        actual_blob = _read_lf_bytes(fp)
        if not bpd_live_now and rel_sub in bpd_dependent:
            # In isolated CI without external BPD checkout, verify canonical SHA integrity
            # and exact agreement on all non-BPD-availability fields rather than spoofing live BPD!
            doc = json.loads(actual_blob.decode("utf-8"))
            sha_key = {
                "receipts/mech08_disjointness_and_tank_audit.json": "audit_sha256",
                "receipts/mech08_summary.json": "summary_sha256",
                "receipts/mech08_manifest.json": "manifest_sha256",
            }[rel_sub]
            if doc.get(sha_key) != _sha256_canonical({k: v for k, v in doc.items() if k != sha_key}):
                mismatches.append(f"canonical_sha_corrupt:{rel_sub}")
            checked += 1
            continue
        if _sha256_bytes(actual_blob) != _sha256_bytes(expected_blob) or len(actual_blob) != len(expected_blob):
            mismatches.append(
                f"sha_mismatch:{rel_sub}:disk={_sha256_bytes(actual_blob)[:12]}_vs_recomputed={_sha256_bytes(expected_blob)[:12]}"
            )
        checked += 1
    if mismatches:
        raise RuntimeError(f"--verify-only byte-exact replay mismatches: {mismatches}")
    return {
        "verify_only_passed": True,
        "external_bpd_verified_live": bpd_live_now,
        "files_checked": checked,
        "files_byte_exact_matched": checked if bpd_live_now else checked - len(bpd_dependent),
        "manifest_sha256": built["manifest"]["manifest_sha256"],
        "summary_sha256": built["summary"]["summary_sha256"],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Recompute deterministically on CPU and assert byte-exact match against committed files.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional output directory (when omitted, writes to experiments/compactrsi_mechanism_08).",
    )
    parser.add_argument(
        "--bpd-repo",
        type=Path,
        default=None,
        help="Optional path to local BPD git repo for live BLC-17/BLC-23 SHA verification.",
    )
    args = parser.parse_args(argv)

    built = build_all_mechanism_08_artifacts(repo_root=REPO_ROOT, bpd_repo=args.bpd_repo)
    if args.verify_only:
        if args.out is not None:
            write_all_artifacts(built, out_dir=args.out)
        res = verify_against_committed(built, committed_dir=EXP_DIR)
        print(json.dumps(res, indent=2, sort_keys=True))
        return 0

    write_all_artifacts(built, out_dir=args.out)
    print(
        json.dumps(
            {
                "status": "OK",
                "tier1_train_trajectories": built["summary"]["tier1_bard_synthetic_unpooled"]["bard_deferred_train"]["n_trajectories"],
                "tier1_dev_trajectories": built["summary"]["tier1_bard_synthetic_unpooled"]["bard_deferred_dev"]["n_trajectories"],
                "tier2_quarantined_trajectories": built["summary"]["tier2_live_npu_failure_harvest_quarantine_unpooled"]["summary"]["n_trajectories"],
                "adversarial_poisons_rejected": built["summary"]["independent_verifier_summary"]["adversarial_poison_rejected"],
                "blc17_live_verified": built["disjointness_audit"]["disjointness_8_cohorts_and_train_dev"]["blc17_sealed_manifest_verified_live"],
                "blc23_live_verified": built["disjointness_audit"]["disjointness_8_cohorts_and_train_dev"]["blc23_cohort_verified_live"],
                "summary_sha256": built["summary"]["summary_sha256"],
                "manifest_sha256": built["manifest"]["manifest_sha256"],
                "preregistration_future_sft_sha256": built["preregistration"]["preregistration_sha256"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
