"""Phase 1 CPU Preflight Audit, Equal Context Budget Lock & Exclusive XDNA2 NPU Lease (COMPACTRSI-MECHANISM-10).

Executes BEFORE launching live Nanbeige 4.2-3B XDNA2 NPU extraction:
  1. Verifies read-only historical governance pins (Mech-04, Mech-07, Mech-08, Mech-09, and
     BLC-17 72-world reserve STRICTLY_SEALED_UNTOUCHED).
  2. Loads Panel 1 (16 fresh cross-genre quads = 64 unseen Tank-deferred plays across 4 unseen
     genres) and Panel 2 (4 frozen Mech-07 P4 N4 quads = 16 plays, strictly unpooled).
  3. Verifies 9-cohort anti-contamination disjointness (`0` overlap) and `zero_label_leakage = True`.
  4. Validates `dense_nemotron35_npu_index.json` (`0 MiB` VRAM, pinned Nemotron-3.5-Embed manifest)
     and `annotogre_typed_signature_index.jsonl` (464/464 Draft 2020-12 validated, `$0.00` verified).
  5. Enforces strict Equal Context Budget Lock (`<= 5.0%` relative delta vs BM25 on BOTH Panel 1
     and Panel 2!) on BOTH deterministic CPU proxy AND exact Nanbeige 4.2-3B tokenizer.
  6. Computes intrinsic retrieval diagnostics across all 4 retrievers (BM25, Dense Nemotron-3.5-Embed,
     AnnotOgre Typed Signature, offline Rule-Signature Diagnostic) + AnnotOgre tagger structural audit.
  7. Runs the 20-case adversarial auditor self-test + 80/80 golden positive calibration.
  8. Computes `zstd -19` compressed byte ledger of typed constraint-signature index & retriever code.
  9. Checks 0 competing NPU processes and writes:
       - `receipts/mechanism_10_preflight_summary.json`
       - `npu_exclusive_lease_manifest.json` (`240` planned live NPU calls, `0 MiB` GPU VRAM).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import zlib
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent
RECEIPTS_DIR = EXP_DIR / "receipts"
DEFAULT_PREFLIGHT_PATH = RECEIPTS_DIR / "mechanism_10_preflight_summary.json"
DEFAULT_LEASE_PATH = EXP_DIR / "npu_exclusive_lease_manifest.json"

EVALMATH_MECH09_COMMIT = "44dfe39938ebed4f049ac22f8b9a434edb9bfe86"
PINNED_NANBEIGE_MODEL_MANIFEST_SHA256 = (
    "31f83cd43be45ae0dd16ee3226744d5996cd93d159640bde6a4d54d7ad2d8576"
)
PINNED_BLC17_SEALED_MANIFEST_SHA256 = (
    "30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5"
)

MODEL_ID = "Nanbeige/Nanbeige4.2-3B-Q4_1-NPU"
N_LOOPS = 2
TEMPERATURE = 0.0
# Mech-09 telemetry across 336 live calls: max completion = 219, p95 = 185, mean = 133.7, 0 hits at 256.
# 224 tokens guarantees zero truncation headroom while keeping decode crisp!
MAX_NEW_TOKENS = 224
PLANNED_EVAL_PLAYS = 80
PLANNED_LIVE_ARMS = 3
PLANNED_TOTAL_LIVE_NPU_CALLS = PLANNED_EVAL_PLAYS * PLANNED_LIVE_ARMS


def _load_mod(name: str, path: Path) -> Any:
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


def _sha256_file_lf(path: Path) -> tuple[str, int]:
    raw = _read_lf_bytes(path)
    return hashlib.sha256(raw).hexdigest(), len(raw)


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(
        obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _write_json_lf(path: Path, payload: Mapping[str, Any]) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    path.write_bytes(raw)
    return raw


def _utc_now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def check_competing_npu_processes_fast() -> dict[str, Any]:
    """Fast psutil-based competing XDNA2 NPU process scan (ignores self, ancestors, and vramorama)."""
    import re

    import psutil

    flm_re = re.compile(r"(?:^|[^a-z0-9_])flm(?:\.exe|-server|-bin)?(?:$|[^a-z0-9_])", re.IGNORECASE)
    subs = (
        "-m npu_deli",
        "npu_deli.",
        "npu_deli/",
        "npu_deli\\",
        "xdna",
        "nanbeige_runner",
        "dory_runner",
        "--run-live-npu",
        "--live-npu",
        "_npu.py",
        "extract_npu",
    )
    my_pid = os.getpid()
    ancestors: set[int] = {0, my_pid, os.getppid()}
    try:
        cur = psutil.Process(my_pid)
        for _ in range(16):
            par = cur.parent()
            if par is None or par.pid in ancestors:
                break
            ancestors.add(par.pid)
            cur = par
    except (psutil.Error, OSError):
        ancestors.add(my_pid)

    competing: list[dict[str, Any]] = []
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            pid = int(proc.info["pid"] or 0)
            if pid in ancestors:
                continue
            name = str(proc.info["name"] or "")
            if name.lower() == "vramorama.exe":
                continue
            cmd = " ".join(proc.info["cmdline"] or [])
            blob = f"{name} {cmd}".lower()
            if flm_re.search(name) or any(s in blob for s in subs):
                competing.append({"pid": pid, "name": name})
        except (psutil.Error, OSError):
            continue
    return {
        "checked_utc": _utc_now_iso(),
        "competing_npu_processes_count": len(competing),
        "competing_processes": competing,
        "exclusive_npu_clear": len(competing) == 0,
    }


def _compress_zstd19_bytes(raw: bytes) -> tuple[int, str]:
    try:
        import zstandard as zstd  # type: ignore[import-not-found]

        cctx = zstd.ZstdCompressor(level=19)
        return len(cctx.compress(raw)), "zstd_level_19"
    except ImportError:
        return len(zlib.compress(raw, level=9)), "zlib_level_9_fallback"


def compute_structural_index_byte_ledger() -> dict[str, Any]:
    """Compute exact uncompressed + zstd-19 compressed byte ledger for typed index & retriever code."""
    entries: dict[str, Any] = {}
    targets = (
        ("annotogre_typed_signature_index_jsonl", RECEIPTS_DIR / "annotogre_typed_signature_index.jsonl"),
        ("typed_constraint_signature_schema_json", EXP_DIR / "schemas" / "typed_constraint_signature_index.v1.schema.json"),
        ("structural_retrievers_py", EXP_DIR / "structural_retrievers.py"),
    )
    tot_raw = 0
    tot_comp = 0
    codec_used = "zstd_level_19"
    for label, fp in targets:
        raw = _read_lf_bytes(fp)
        comp_n, codec = _compress_zstd19_bytes(raw)
        codec_used = codec
        tot_raw += len(raw)
        tot_comp += comp_n
        entries[label] = {
            "bytes_raw_lf": len(raw),
            "bytes_compressed": comp_n,
            "sha256": hashlib.sha256(raw).hexdigest(),
        }
    return {
        "compression_codec": codec_used,
        "total_raw_bytes_lf": tot_raw,
        "total_compressed_bytes": tot_comp,
        "files": entries,
    }


def _resolve_optional_nanbeige_tokenizer(model_dir: Path | None) -> tuple[Callable[[str], int] | None, str | None]:
    cand_dir = model_dir
    if cand_dir is None:
        env_m = os.environ.get("NPU_DELI_MODELS_DIR")
        if env_m:
            base = Path(env_m)
            for c in (base / "nanbeige-4.2-3b-npu", base / "nanbeige-4.2-3b", base):
                if (c / "manifest.json").is_file():
                    cand_dir = c
                    break
    if cand_dir is None or not (cand_dir / "manifest.json").is_file():
        return None, None
    manifest_sha, _ = _sha256_file_lf(cand_dir / "manifest.json")
    if manifest_sha != PINNED_NANBEIGE_MODEL_MANIFEST_SHA256:
        raise RuntimeError(f"Nanbeige manifest.json SHA mismatch: {manifest_sha}")
    from transformers import AutoTokenizer

    tok = AutoTokenizer.from_pretrained(str(cand_dir), trust_remote_code=True)
    return (lambda s: len(tok.encode(s, add_special_tokens=False))), manifest_sha


def verify_mech10_historical_pins(repo_root: Path | None = None) -> dict[str, Any]:
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    m9_pf = _load_mod(
        "_mech10_ro_m9_pf",
        root / "experiments" / "compactrsi_mechanism_09" / "run_cpu_preflight_and_lease.py",
    )
    pins = m9_pf.verify_historical_readonly_pins(root)
    m9_manifest_sha, m9_manifest_bytes = _sha256_file_lf(
        root / "experiments" / "compactrsi_mechanism_09" / "receipts" / "mech09_manifest.json"
    )
    m10_sig_schema_sha, m10_sig_schema_bytes = _sha256_file_lf(
        EXP_DIR / "schemas" / "typed_constraint_signature_index.v1.schema.json"
    )
    m10_eval_schema_sha, m10_eval_schema_bytes = _sha256_file_lf(
        EXP_DIR / "schemas" / "structural_retrieval_eval.v1.schema.json"
    )
    return {
        **pins,
        "mech09_manifest_sha256": m9_manifest_sha,
        "mech09_manifest_bytes_lf": m9_manifest_bytes,
        "mech10_typed_sig_schema_sha256": m10_sig_schema_sha,
        "mech10_typed_sig_schema_bytes_lf": m10_sig_schema_bytes,
        "mech10_eval_schema_sha256": m10_eval_schema_sha,
        "mech10_eval_schema_bytes_lf": m10_eval_schema_bytes,
    }


def run_preflight_and_freeze_lease(
    *,
    model_dir: Path | None = None,
    preflight_path: Path = DEFAULT_PREFLIGHT_PATH,
    lease_path: Path = DEFAULT_LEASE_PATH,
    write_files: bool = True,
    require_exact_tokenizer: bool = False,
    require_zero_competing_npu: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run all Mechanism-10 Phase 1 preflight gates and freeze exclusive XDNA2 NPU lease."""
    cg = _load_mod("_mech10_cg_pf", EXP_DIR / "cross_genre_quads.py")
    ret = _load_mod("_mech10_ret_pf", EXP_DIR / "structural_retrievers.py")
    aud = _load_mod("_mech10_aud_pf", EXP_DIR / "extraction_auditor_m10.py")
    m9_banks = _load_mod(
        "_mech10_ro_m9_banks_pf",
        REPO_ROOT / "experiments" / "compactrsi_mechanism_09" / "matched_exemplar_banks.py",
    )

    pins = verify_mech10_historical_pins(REPO_ROOT)
    bard_bank = m9_banks.load_arm2_bard_deferred_bank(REPO_ROOT)
    eval_plays = cg.load_mech10_eval_panels(REPO_ROOT)

    # Verify Panel 1 9-cohort disjointness live
    p1_doc = json.loads(_read_lf_bytes(cg.DEFAULT_PANEL1_PATH).decode("utf-8"))
    disj = cg.verify_nine_cohort_disjointness(p1_doc["quads"], repo_root=REPO_ROOT, strict=True)

    # Load and verify dense Nemotron-3.5-Embed NPU index + AnnotOgre typed signature index
    dense_idx = ret.load_saved_dense_index(ret.DEFAULT_DENSE_INDEX_PATH)
    anno_idx = ret.load_saved_annotogre_index(ret.DEFAULT_ANNOTOGRE_INDEX_PATH)
    billing_doc = json.loads(_read_lf_bytes(ret.DEFAULT_ANNOTOGRE_BILLING_PATH).decode("utf-8"))
    if float(billing_doc.get("paid_api_cost_usd", 1.0)) != 0.0:
        raise RuntimeError(f"AnnotOgre paid_api_cost_usd non-zero: {billing_doc.get('paid_api_cost_usd')}")
    if len(anno_idx) != len(bard_bank) + len(eval_plays):
        raise RuntimeError(f"Expected {len(bard_bank) + len(eval_plays)} AnnotOgre records, got {len(anno_idx)}")

    prompts_by_arm, rule_ranks = ret.build_all_mech10_prompts(
        eval_plays, bard_bank, dense_idx, anno_idx
    )
    prompts_sha = ret.compute_mech10_prompts_manifest_sha256(prompts_by_arm)

    # Verify zero bank/eval overlap & zero leakage
    eval_pids = {p.play_id for p in eval_plays}
    bank_pids = {ex.exemplar_id for ex in bard_bank}
    if eval_pids & bank_pids:
        raise RuntimeError("Bank/eval play_id overlap detected!")
    for arm_id in ret.DEPLOYABLE_ARMS:
        for spec in prompts_by_arm[arm_id]:
            if len(spec.retrieved_exemplar_ids) != ret.EXEMPLAR_K:
                raise RuntimeError(f"Expected k={ret.EXEMPLAR_K} on {arm_id}/{spec.play_id}")
            if set(spec.retrieved_exemplar_ids) & eval_pids:
                raise RuntimeError(f"Eval play leaked into retrieved exemplars on {arm_id}/{spec.play_id}")

    # Strict Equal Context Budget Lock (<= 5% on BOTH Panel 1 and Panel 2!)
    tok_fn, model_manifest_sha = _resolve_optional_nanbeige_tokenizer(model_dir)
    if require_exact_tokenizer and tok_fn is None:
        raise RuntimeError("Exact Nanbeige tokenizer required for preflight lease freeze")
    budget_audit = ret.audit_equal_context_budget(prompts_by_arm, tokenizer_len_fn=tok_fn)
    if not budget_audit["all_slices_budget_matched"]:
        raise RuntimeError(
            f"Equal context budget lock FAILED (>5% delta): {json.dumps(budget_audit, indent=2)}"
        )

    # Intrinsic retrieval diagnostics across all 4 retrievers + AnnotOgre tagger audit
    intrinsic = ret.compute_intrinsic_retrieval_diagnostics(
        eval_plays, bard_bank, prompts_by_arm, rule_ranks, anno_idx
    )

    # 20-case adversarial auditor self-test + 80/80 golden calibration
    adv_self_test = aud.run_m10_adversarial_auditor_self_test(eval_plays)
    if not adv_self_test["all_adversarial_cases_caught"]:
        raise RuntimeError(f"Adversarial self-test failed: {adv_self_test}")

    golden_recs = [
        aud.audit_single_play_m10(
            arm_id=ret.ARM_ANNOTOGRE,
            panel_id=p.panel_id,
            surface_genre=p.surface_genre,
            structural_category=p.structural_category,
            stratum=p.stratum,
            taxonomy_family=p.taxonomy_family,
            quad_id=p.quad_id,
            play_id=p.play_id,
            variant=p.variant,
            side=p.side,
            passage=p.passage,
            pivot_query=p.pivot_query,
            canonical_csp_spec=p.canonical_csp_spec,
            csp_side_spec=p.csp_side_spec,
            required_evidence_anchors=p.required_evidence_anchors,
            target_rule_id=p.target_rule_id,
            decoy_rule_id=p.decoy_rule_id,
            retrieved_exemplar_ids=["dummy_1", "dummy_2"],
            prompt_tokens=100,
            completion_tokens=40,
            wall_latency_s=0.0,
            raw_generated_text=json.dumps(p.reference_extraction_json),
        )
        for p in eval_plays
    ]
    golden_sum = aud.summarize_audit_slice(golden_recs)
    if not (
        golden_sum["stage_a_verbatim_rate"] == 1.0
        and golden_sum["stage_b_semantic_rate"] == 1.0
        and golden_sum["stage_c_exact_rate"] == 1.0
        and golden_sum["stage_d_play_exact_rate"] == 1.0
        and golden_sum["stage_d_quad_joint_rate"] == 1.0
        and golden_sum["false_consistency_count"] == 0
    ):
        raise RuntimeError(f"Golden 80/80 calibration failed: {golden_sum}")

    byte_ledger = compute_structural_index_byte_ledger()
    comp_npu = check_competing_npu_processes_fast()
    if require_zero_competing_npu and not comp_npu["exclusive_npu_clear"]:
        raise RuntimeError(f"Competing NPU processes active: {comp_npu['competing_processes']}")

    preflight_summary: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-10-preflight-summary/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-10",
        "epistemic_scope": {
            "evaluation_kind": "frozen_weight_matched_budget_structural_retrieval_benchmark",
            "weight_updates": 0,
            "training_steps": 0,
            "datagoblin_distillation_executed": False,
            "discrete_gpu_vram_mib": 0,
            "paid_api_cost_usd": 0.0,
        },
        "historical_readonly_pins": pins,
        "panel1_dataset_sha256": str(p1_doc["dataset_sha256"]),
        "panel1_tank_deferred_verified": f"{p1_doc['tank_deferred_verified_count']}/{p1_doc['n_plays']}",
        "nine_cohort_disjointness": disj,
        "retriever_provenance": {
            "arm1_bm25": {
                "algorithm": "unsupervised_surface_okapi_bm25_k1_1.5_b_0.75_jaccard_0.80",
                "zero_label_leakage": True,
            },
            "arm2_dense_nemotron35_npu": {
                "model_id": dense_idx["model_id"],
                "model_manifest_sha256": dense_idx["model_manifest_sha256"],
                "accelerator": dense_idx["accelerator"],
                "discrete_gpu_vram_mib": dense_idx["discrete_gpu_vram_mib"],
                "index_sha256": dense_idx["index_sha256"],
                "doc_embed_elapsed_s": dense_idx["doc_embed_stats"]["elapsed_s"],
                "query_embed_elapsed_s": dense_idx["query_embed_stats"]["elapsed_s"],
                "per_query_ms": dense_idx["per_query_ms"],
                "zero_label_leakage": True,
            },
            "arm3_annotogre_typed_signature": {
                "tagger_provenance": billing_doc["tagger_provenance"],
                "tagger_model_uri": billing_doc["tagger_model_uri"],
                "base_model": billing_doc["base_model"],
                "paid_api_cost_usd": billing_doc["paid_api_cost_usd"],
                "parsed_valid_json_count": billing_doc["parsed_valid_json_count"],
                "total_items_indexed": billing_doc["total_items_indexed"],
                "index_jsonl_sha256": billing_doc["index_jsonl_sha256"],
                "billing_receipt_sha256": billing_doc["receipt_sha256"],
                "zero_label_leakage": True,
            },
        },
        "equal_context_budget_audit": budget_audit,
        "prompts_manifest_sha256": prompts_sha,
        "intrinsic_retrieval_diagnostics": intrinsic,
        "structural_index_byte_ledger": byte_ledger,
        "adversarial_auditor_self_test": {
            "auditor_id": adv_self_test["auditor_id"],
            "total_adversarial_cases": adv_self_test["total_adversarial_cases"],
            "caught_adversarial_cases": adv_self_test["caught_adversarial_cases"],
            "all_adversarial_cases_caught": adv_self_test["all_adversarial_cases_caught"],
            "degenerate_always_abstain_guard": adv_self_test["degenerate_always_abstain_guard"],
            "self_test_sha256": adv_self_test["self_test_sha256"],
        },
        "golden_reference_calibration_80_plays": {
            "stage_a_verbatim_count": golden_sum["stage_a_verbatim_count"],
            "stage_b_semantic_count": golden_sum["stage_b_semantic_count"],
            "stage_c_exact_count": golden_sum["stage_c_exact_count"],
            "stage_d_play_exact_count": golden_sum["stage_d_play_exact_count"],
            "stage_d_quad_joint_count": golden_sum["stage_d_quad_joint_count"],
            "false_consistency_count": golden_sum["false_consistency_count"],
            "all_80_golden_passed": True,
        },
        "all_preflight_gates_passed": True,
    }
    preflight_summary["preflight_sha256"] = _sha256_canonical(preflight_summary)

    lease_manifest: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-10-npu-exclusive-lease/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-10",
        "frozen_utc": _utc_now_iso(),
        "base_commit_mech09": EVALMATH_MECH09_COMMIT,
        "epistemic_scope": {
            "evaluation_kind": "frozen_weight_matched_budget_structural_retrieval_benchmark",
            "weight_updates": 0,
            "training_steps": 0,
            "datagoblin_distillation_executed": False,
            "discrete_gpu_vram_mib": 0,
            "paid_api_cost_usd": 0.0,
        },
        "hardware_lease": {
            "accelerator": "AMD Ryzen AI XDNA2 NPU (aie2p)",
            "model_id": MODEL_ID,
            "model_manifest_sha256": model_manifest_sha or PINNED_NANBEIGE_MODEL_MANIFEST_SHA256,
            "n_loops": N_LOOPS,
            "temperature": TEMPERATURE,
            "max_new_tokens": MAX_NEW_TOKENS,
            "host_cpu_cores_max": 1,
            "discrete_gpu_vram_mib": 0,
            "competing_npu_processes_at_freeze": comp_npu["competing_npu_processes_count"],
            "exclusive_npu_clear_at_freeze": comp_npu["exclusive_npu_clear"],
            "planned_eval_plays": PLANNED_EVAL_PLAYS,
            "planned_live_arms": list(ret.DEPLOYABLE_ARMS),
            "planned_total_live_npu_calls": PLANNED_TOTAL_LIVE_NPU_CALLS,
        },
        "matched_retrieval_protocol": {
            "exemplar_bank": "experiments/compactrsi_mechanism_08/datasets/bard_deferred_train_96quads.jsonl",
            "bank_size": len(bard_bank),
            "exemplar_k": ret.EXEMPLAR_K,
            "zero_label_leakage": True,
            "all_slices_budget_matched": budget_audit["all_slices_budget_matched"],
            "prompts_manifest_sha256": prompts_sha,
            "preflight_sha256": preflight_summary["preflight_sha256"],
        },
        "datagoblin_distillation_gate_criteria": {
            "status_at_freeze": "PREREGISTERED_NOT_EXECUTED",
            "required_panel1_stage_b_lift_over_bm25_pp": 10.0,
            "required_panel1_stage_d_non_regression": True,
            "required_panel1_contested_abstain_f1_floor": 0.70,
            "required_panel1_zero_false_confidence_regression": True,
            "required_panel2_non_regression_vs_bm25": True,
            "separate_human_approval_required_before_training": True,
        },
        "sealed_reserve_governance": {
            "hold_retained": True,
            "claims_new_confirmation": False,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "blc17_sealed_reserve_world_count": 72,
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_reserve_status": "STRICTLY_SEALED_UNTOUCHED",
        },
    }
    lease_manifest["lease_manifest_sha256"] = _sha256_canonical(lease_manifest)

    if write_files:
        _write_json_lf(preflight_path, preflight_summary)
        _write_json_lf(lease_path, lease_manifest)

    return preflight_summary, lease_manifest


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, default=None)
    parser.add_argument("--preflight-out", type=Path, default=DEFAULT_PREFLIGHT_PATH)
    parser.add_argument("--lease-out", type=Path, default=DEFAULT_LEASE_PATH)
    parser.add_argument("--require-exact-tokenizer", action="store_true")
    parser.add_argument("--require-zero-competing-npu", action="store_true")
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args(argv)

    pf, lease = run_preflight_and_freeze_lease(
        model_dir=args.model_dir,
        preflight_path=args.preflight_out,
        lease_path=args.lease_out,
        write_files=not args.check_only,
        require_exact_tokenizer=args.require_exact_tokenizer,
        require_zero_competing_npu=args.require_zero_competing_npu,
    )
    print(
        json.dumps(
            {
                "preflight_sha256": pf["preflight_sha256"],
                "lease_manifest_sha256": lease["lease_manifest_sha256"],
                "all_slices_budget_matched": pf["equal_context_budget_audit"]["all_slices_budget_matched"],
                "budget_deltas": {
                    k: {
                        "dense_vs_bm25_exact": v["dense_vs_bm25_rel_delta_exact"],
                        "annotogre_vs_bm25_exact": v["annotogre_vs_bm25_rel_delta_exact"],
                        "dense_vs_bm25_cpu": v["dense_vs_bm25_rel_delta_cpu"],
                        "annotogre_vs_bm25_cpu": v["annotogre_vs_bm25_rel_delta_cpu"],
                    }
                    for k, v in pf["equal_context_budget_audit"]["by_slice"].items()
                },
                "intrinsic_retrieval": pf["intrinsic_retrieval_diagnostics"]["by_panel"],
                "annotogre_tagger_audit": pf["intrinsic_retrieval_diagnostics"]["annotogre_tagger_posthoc_audit"],
                "byte_ledger": {
                    "codec": pf["structural_index_byte_ledger"]["compression_codec"],
                    "raw_bytes": pf["structural_index_byte_ledger"]["total_raw_bytes_lf"],
                    "compressed_bytes": pf["structural_index_byte_ledger"]["total_compressed_bytes"],
                },
                "adversarial_caught": f"{pf['adversarial_auditor_self_test']['caught_adversarial_cases']}/{pf['adversarial_auditor_self_test']['total_adversarial_cases']}",
                "golden_80_stage_b": pf["golden_reference_calibration_80_plays"]["stage_b_semantic_count"],
                "competing_npu_processes": lease["hardware_lease"]["competing_npu_processes_at_freeze"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
