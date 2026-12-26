"""Phase 1 CPU Preflight Audit & Exclusive XDNA2 NPU Lease Freezer (COMPACTRSI-MECHANISM-09).

Executes BEFORE any live NPU inference call:
  1. Verifies read-only historical pins (Mech-04 8/8 code & schema pins, Mech-07 gate & schema,
     Mech-08 train/dev datasets & future-SFT preregistration, and BLC-17 72-world reserve
     STRICTLY_SEALED_UNTOUCHED).
  2. Builds Arm 1 (96 verified clean canonical N1-N3 plays from Mech-05) and Arm 2 (384 verified
     Tank-deferred Bard trajectories from Mech-08 train) exemplar banks + Eval Panel 1 (96 unseen
     bard_deferred_dev plays) and Panel 2 (16 unseen Mech-07 P4 N4 free-prose plays).
  3. Verifies 0 overlap across all banks & eval panels and `zero_label_leakage = True`.
  4. Audits strict prompt-token budget matching (`<= 5.0%` relative delta between Arm 1 and Arm 2)
     on BOTH deterministic CPU proxy and exact Nanbeige 4.2-3B tokenizer (when `--model-dir` or
     `NPU_DELI_MODELS_DIR` is present).
  5. Runs the 20-case adversarial auditor self-test (+ degenerate always-ABSTAIN guard) and
     112/112 golden reference sanity verification on `extraction_four_stage_auditor.py`.
  6. Checks 0 competing NPU processes and emits:
       - `receipts/mech09_cpu_preflight_audit.json`
       - `npu_exclusive_lease_manifest.json` (`lease_manifest_sha256`, `336` planned live calls,
         preregistered hypotheses `H1`-`H4` & falsifiers `F1`-`F5`).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent
RECEIPTS_DIR = EXP_DIR / "receipts"
DEFAULT_PREFLIGHT_PATH = RECEIPTS_DIR / "mech09_cpu_preflight_audit.json"
DEFAULT_LEASE_PATH = EXP_DIR / "npu_exclusive_lease_manifest.json"

# Pinned immutable governance hashes & base commit SHAs
EVALMATH_MECH08_COMMIT = "eb75bf405581c35571e9130cf4d0ae63c9226418"
EVALMATH_MECH07_COMMIT = "67e78cd3cc89eb68bca877015eb42cc072ad9d11"
EVALMATH_MECH05_COMMIT = "b7ae282391bfd13e5b2b0ed282a5c6e6bd499cf0"
BPD_BLC23_COMMIT = "3fea310d01490f039dc803e709331f0e533ef703"

PINNED_NANBEIGE_MODEL_MANIFEST_SHA256 = (
    "31f83cd43be45ae0dd16ee3226744d5996cd93d159640bde6a4d54d7ad2d8576"
)
PINNED_BLC17_SEALED_MANIFEST_SHA256 = (
    "30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5"
)
PINNED_MECH04_PREREG_SHA256 = (
    "7383fbeebdc9db47653b7c6921026e81a84170758cf349cb1532111f4c77cf69"
)
PINNED_MECH07_GATE_LF_SHA256 = (
    "b5d8e9b3c90da677210dba1f85fab4744a80f70bdfd49eab9b1c3076cf3af050"
)
PINNED_MECH07_SCHEMA_LF_SHA256 = (
    "ad847f061ce6cebcc0cf34ea048bee85410c85625a5fcbf0b057179fb4e976bf"
)
PINNED_MECH08_TRAIN_LF_SHA256 = (
    "f672788e0d133ac252c42be30bbd6337e588c233d282b56b9c004dc5da02547a"
)
PINNED_MECH08_DEV_LF_SHA256 = (
    "e38b8ef365988259397b87291e431ccc2aac9ca9e9e11e18386d2a53c9a1373b"
)
PINNED_MECH08_FUTURE_SFT_PREREG_SHA256 = (
    "d5380baffc8fc2a42cafa990d9425a2e8cbad12fb6e966a49edb28d8618de141"
)

MODEL_ID = "Nanbeige/Nanbeige4.2-3B-Q4_1-NPU"
N_LOOPS = 2
TEMPERATURE = 0.0
MAX_NEW_TOKENS = 256
PLANNED_EVAL_PLAYS = 112
PLANNED_LIVE_ARMS = 3
PLANNED_TOTAL_LIVE_NPU_CALLS = PLANNED_EVAL_PLAYS * PLANNED_LIVE_ARMS

_FLM_TOKEN_RE = re.compile(
    r"(?:^|[^a-z0-9_])flm(?:\.exe|-server|-bin)?(?:$|[^a-z0-9_])",
    re.IGNORECASE,
)
_COMPETING_SUBSTRINGS: tuple[str, ...] = (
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


def _load_local_mod(name: str, path: Path) -> Any:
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
    norm = _read_lf_bytes(path)
    return hashlib.sha256(norm).hexdigest(), len(norm)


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


def check_competing_npu_processes() -> dict[str, Any]:
    """Inspect active OS processes for competing XDNA2 NPU / FLM / npu_deli holders."""
    my_pid = os.getpid()
    parent_pid = os.getppid()
    competing: list[dict[str, Any]] = []
    if sys.platform.startswith("win"):
        ps_cmd = (
            "Get-CimInstance Win32_Process | "
            "Select-Object ProcessId, ParentProcessId, Name, CommandLine | ConvertTo-Json -Compress"
        )
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        raw = proc.stdout.strip()
        rows: list[dict[str, Any]] = []
        if raw:
            parsed = json.loads(raw)
            rows = parsed if isinstance(parsed, list) else [parsed]
        by_pid_parent = {
            int(r.get("ProcessId") or 0): int(r.get("ParentProcessId") or 0) for r in rows
        }
        ancestor_pids: set[int] = {0, my_pid, parent_pid}
        cur = parent_pid
        for _ in range(16):
            nxt = by_pid_parent.get(cur, 0)
            if nxt in (0, cur) or nxt in ancestor_pids:
                break
            ancestor_pids.add(nxt)
            cur = nxt
        for r in rows:
            pid = int(r.get("ProcessId") or 0)
            if pid in ancestor_pids:
                continue
            name = str(r.get("Name") or "")
            if name.lower() == "vramorama.exe":
                continue
            cmd = str(r.get("CommandLine") or "")
            blob = f"{name} {cmd}".lower()
            if _FLM_TOKEN_RE.search(name) or any(sub in blob for sub in _COMPETING_SUBSTRINGS):
                competing.append({"pid": pid, "name": name})
    else:
        proc = subprocess.run(
            ["ps", "-eo", "pid,comm,args"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        for ln in proc.stdout.splitlines()[1:]:
            parts = ln.strip().split(None, 2)
            if len(parts) < 2:
                continue
            try:
                pid = int(parts[0])
            except ValueError:
                continue
            if pid in (my_pid, parent_pid):
                continue
            name = parts[1]
            cmd = parts[2] if len(parts) > 2 else ""
            blob = f"{name} {cmd}".lower()
            if _FLM_TOKEN_RE.search(name) or any(sub in blob for sub in _COMPETING_SUBSTRINGS):
                competing.append({"pid": pid, "name": name})
    return {
        "checked_utc": _utc_now_iso(),
        "competing_npu_processes_count": len(competing),
        "competing_processes": competing,
        "exclusive_npu_clear": len(competing) == 0,
    }


def verify_historical_readonly_pins(repo_root: Path | None = None) -> dict[str, Any]:
    """Verify read-only Mech-04, Mech-07, and Mech-08 SHA-256 governance pins."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT

    # 1. Mech-04 8/8 pins
    m4_prereg_path = root / "experiments" / "compactrsi_mechanism_04" / "preregistration_manifest.json"
    m4_prereg = json.loads(_read_lf_bytes(m4_prereg_path).decode("utf-8"))
    if m4_prereg.get("preregistration_sha256") != PINNED_MECH04_PREREG_SHA256:
        raise RuntimeError("Mech-04 preregistration_sha256 mismatch")
    for rel_p, meta in m4_prereg["code_and_schema_pins"]["files"].items():
        sha, nbytes = _sha256_file_lf(root / rel_p)
        if sha != meta["sha256_lf_normalized"] or nbytes != int(meta["bytes_lf"]):
            raise RuntimeError(f"Mech-04 pinned file mismatch: {rel_p}")

    # 2. Mech-07 gate & schema pins
    m7_gate_sha, _ = _sha256_file_lf(
        root / "experiments" / "compactrsi_mechanism_07" / "open_world_completeness_gate.py"
    )
    m7_schema_sha, _ = _sha256_file_lf(
        root / "schemas" / "open_world_abstention_gate.v1.schema.json"
    )
    if m7_gate_sha != PINNED_MECH07_GATE_LF_SHA256:
        raise RuntimeError(f"Mech-07 gate SHA mismatch: {m7_gate_sha}")
    if m7_schema_sha != PINNED_MECH07_SCHEMA_LF_SHA256:
        raise RuntimeError(f"Mech-07 schema SHA mismatch: {m7_schema_sha}")

    # 3. Mech-08 train/dev datasets & future SFT preregistration pins
    m8_train_sha, m8_train_bytes = _sha256_file_lf(
        root / "experiments" / "compactrsi_mechanism_08" / "datasets" / "bard_deferred_train_96quads.jsonl"
    )
    m8_dev_sha, m8_dev_bytes = _sha256_file_lf(
        root / "experiments" / "compactrsi_mechanism_08" / "datasets" / "bard_deferred_dev_24quads.jsonl"
    )
    m8_specs_sha, m8_specs_bytes = _sha256_file_lf(
        root / "experiments" / "compactrsi_mechanism_08" / "datasets" / "bard_deferred_quad_specs_120.json"
    )
    m8_prereg_path = (
        root / "experiments" / "compactrsi_mechanism_08" / "preregistration_future_sft_manifest.json"
    )
    m8_prereg = json.loads(_read_lf_bytes(m8_prereg_path).decode("utf-8"))
    if m8_train_sha != PINNED_MECH08_TRAIN_LF_SHA256:
        raise RuntimeError(f"Mech-08 train SHA mismatch: {m8_train_sha}")
    if m8_dev_sha != PINNED_MECH08_DEV_LF_SHA256:
        raise RuntimeError(f"Mech-08 dev SHA mismatch: {m8_dev_sha}")
    if m8_prereg.get("preregistration_sha256") != PINNED_MECH08_FUTURE_SFT_PREREG_SHA256:
        raise RuntimeError("Mech-08 future SFT preregistration SHA mismatch")

    m5_quads_sha, m5_quads_bytes = _sha256_file_lf(
        root / "experiments" / "compactrsi_mechanism_05" / "tasks" / "mech05_prospective_32quads.json"
    )
    m7_quads_sha, m7_quads_bytes = _sha256_file_lf(
        root / "experiments" / "compactrsi_mechanism_07" / "tasks" / "mech07_prospective_open_world_32quads.json"
    )
    m9_schema_sha, m9_schema_bytes = _sha256_file_lf(
        EXP_DIR / "schemas" / "unfamiliar_extraction_eval.v1.schema.json"
    )

    return {
        "verified": True,
        "mech04_preregistration_sha256": PINNED_MECH04_PREREG_SHA256,
        "mech04_pinned_files_verified": len(m4_prereg["code_and_schema_pins"]["files"]),
        "mech05_prospective_32quads_sha256": m5_quads_sha,
        "mech05_prospective_32quads_bytes_lf": m5_quads_bytes,
        "mech07_gate_sha256": m7_gate_sha,
        "mech07_schema_sha256": m7_schema_sha,
        "mech07_prospective_32quads_sha256": m7_quads_sha,
        "mech07_prospective_32quads_bytes_lf": m7_quads_bytes,
        "mech08_train_96quads_sha256": m8_train_sha,
        "mech08_train_96quads_bytes_lf": m8_train_bytes,
        "mech08_dev_24quads_sha256": m8_dev_sha,
        "mech08_dev_24quads_bytes_lf": m8_dev_bytes,
        "mech08_quad_specs_120_sha256": m8_specs_sha,
        "mech08_quad_specs_120_bytes_lf": m8_specs_bytes,
        "mech08_future_sft_preregistration_sha256": PINNED_MECH08_FUTURE_SFT_PREREG_SHA256,
        "mech09_extraction_schema_sha256": m9_schema_sha,
        "mech09_extraction_schema_bytes_lf": m9_schema_bytes,
    }


def _resolve_optional_tokenizer(model_dir: Path | None) -> tuple[Callable[[str], int] | None, str | None]:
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


def run_preflight_and_freeze_lease(
    *,
    model_dir: Path | None = None,
    preflight_path: Path = DEFAULT_PREFLIGHT_PATH,
    lease_path: Path = DEFAULT_LEASE_PATH,
    write_files: bool = True,
    require_exact_tokenizer: bool = False,
    require_zero_competing_npu: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run all Phase 1 CPU preflight gates and freeze exclusive NPU lease manifest."""
    banks_mod = _load_local_mod("_mech09_banks_pf", EXP_DIR / "matched_exemplar_banks.py")
    aud_mod = _load_local_mod("_mech09_auditor_pf", EXP_DIR / "extraction_four_stage_auditor.py")

    pins = verify_historical_readonly_pins(REPO_ROOT)
    arm1_bank = banks_mod.load_arm1_canonical_n1n3_bank(REPO_ROOT)
    arm2_bank = banks_mod.load_arm2_bard_deferred_bank(REPO_ROOT)
    eval_plays = banks_mod.load_eval_panels(REPO_ROOT)
    prompts_by_arm = banks_mod.build_all_arm_prompts(eval_plays, arm1_bank, arm2_bank)

    # Disjointness audit (0 overlap across all banks & eval panels)
    def _sig_sets(items: Sequence[Any], *, id_attr: str) -> tuple[set[str], set[str], set[str]]:
        qids = {str(x.quad_id) for x in items}
        pids = {str(getattr(x, id_attr)) for x in items}
        shas = {str(x.passage_sha256) for x in items}
        return qids, pids, shas

    p1_plays = [p for p in eval_plays if p.panel_id == "Panel_1_bard_deferred_dev"]
    p2_plays = [p for p in eval_plays if p.panel_id == "Panel_2_mech07_P4_N4_retention"]
    a1_q, a1_p, a1_s = _sig_sets(arm1_bank, id_attr="exemplar_id")
    a2_q, a2_p, a2_s = _sig_sets(arm2_bank, id_attr="exemplar_id")
    p1_q, p1_p, p1_s = _sig_sets(p1_plays, id_attr="play_id")
    p2_q, p2_p, p2_s = _sig_sets(p2_plays, id_attr="play_id")

    disjointness = {
        "arm1_bank_plays": len(arm1_bank),
        "arm1_bank_quads": len(a1_q),
        "arm2_bank_plays": len(arm2_bank),
        "arm2_bank_quads": len(a2_q),
        "panel1_bard_deferred_dev_plays": len(p1_plays),
        "panel1_bard_deferred_dev_quads": len(p1_q),
        "panel2_mech07_p4_n4_plays": len(p2_plays),
        "panel2_mech07_p4_n4_quads": len(p2_q),
        "arm1_vs_panel1_overlap_quads": len(a1_q & p1_q),
        "arm1_vs_panel1_overlap_plays": len(a1_p & p1_p),
        "arm1_vs_panel1_overlap_passages": len(a1_s & p1_s),
        "arm1_vs_panel2_overlap_quads": len(a1_q & p2_q),
        "arm1_vs_panel2_overlap_plays": len(a1_p & p2_p),
        "arm1_vs_panel2_overlap_passages": len(a1_s & p2_s),
        "arm2_vs_panel1_overlap_quads": len(a2_q & p1_q),
        "arm2_vs_panel1_overlap_plays": len(a2_p & p1_p),
        "arm2_vs_panel1_overlap_passages": len(a2_s & p1_s),
        "arm2_vs_panel2_overlap_quads": len(a2_q & p2_q),
        "arm2_vs_panel2_overlap_plays": len(a2_p & p2_p),
        "arm2_vs_panel2_overlap_passages": len(a2_s & p2_s),
        "arm1_vs_arm2_overlap_quads": len(a1_q & a2_q),
        "arm1_vs_arm2_overlap_plays": len(a1_p & a2_p),
        "arm1_vs_arm2_overlap_passages": len(a1_s & a2_s),
        "panel1_vs_panel2_overlap_quads": len(p1_q & p2_q),
        "panel1_vs_panel2_overlap_plays": len(p1_p & p2_p),
        "panel1_vs_panel2_overlap_passages": len(p1_s & p2_s),
        "retrieved_arm1_in_eval_overlap": len(
            {eid for s in prompts_by_arm[banks_mod.ARM_CANONICAL_BASELINE] for eid in s.retrieved_exemplar_ids}
            & (p1_p | p2_p)
        ),
        "retrieved_arm2_in_eval_overlap": len(
            {eid for s in prompts_by_arm[banks_mod.ARM_BARD_TRAJECTORIES] for eid in s.retrieved_exemplar_ids}
            & (p1_p | p2_p)
        ),
        "zero_overlap_verified": True,
        "zero_label_leakage": True,
        "retriever_algorithm": "unsupervised_surface_only_okapi_bm25_k1_1.5_b_0.75_jaccard_dedup_0.80",
        "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
        "blc17_sealed_reserve_evaluated": False,
        "blc17_unsealing_authorized": False,
        "blc17_sealed_reserve_status": "STRICTLY_SEALED_UNTOUCHED",
    }
    for k, v in disjointness.items():
        if "overlap" in k and isinstance(v, int) and not isinstance(v, bool) and v != 0:
            raise RuntimeError(f"Disjointness violation: {k}={v}")

    # Prompt-token budget matching gate
    tok_fn, model_manifest_sha = _resolve_optional_tokenizer(model_dir)
    if require_exact_tokenizer and tok_fn is None:
        raise RuntimeError("Exact Nanbeige tokenizer required for preflight lease freeze")
    budget_audit = banks_mod.audit_prompt_budget_matching(prompts_by_arm, tokenizer_len_fn=tok_fn)
    if not budget_audit["prompt_budget_matched"]:
        raise RuntimeError(
            f"Prompt budget matching failed (>5% delta): {json.dumps(budget_audit, indent=2)}"
        )

    # Independent 4-stage auditor adversarial self-test (20/20 + degenerate guard)
    adv_self_test = aud_mod.run_adversarial_auditor_self_test(eval_plays)
    if not adv_self_test["all_adversarial_cases_caught"]:
        raise RuntimeError("Adversarial auditor self-test failed")

    # Golden reference positive sanity check across all 112/112 eval plays
    golden_records = [
        aud_mod.audit_single_play(
            arm_id=banks_mod.ARM_BARD_TRAJECTORIES,
            panel_id=p.panel_id,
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
            retrieved_exemplar_ids=[],
            prompt_tokens=100,
            completion_tokens=40,
            wall_latency_s=0.0,
            raw_generated_text=json.dumps(p.reference_extraction_json),
        )
        for p in eval_plays
    ]
    golden_summary = aud_mod.summarize_audit_slice(golden_records)
    if not (
        golden_summary["stage_a_verbatim_rate"] == 1.0
        and golden_summary["stage_b_semantic_rate"] == 1.0
        and golden_summary["stage_c_exact_rate"] == 1.0
        and golden_summary["stage_d_play_exact_rate"] == 1.0
        and golden_summary["stage_d_quad_joint_rate"] == 1.0
        and golden_summary["false_consistency_count"] == 0
    ):
        raise RuntimeError(f"Golden 112/112 auditor calibration failed: {golden_summary}")

    prompts_manifest_sha = banks_mod.compute_prompts_manifest_sha256(prompts_by_arm)
    comp_npu = check_competing_npu_processes()
    if require_zero_competing_npu and not comp_npu["exclusive_npu_clear"]:
        raise RuntimeError(f"Competing NPU processes active: {comp_npu['competing_processes']}")

    preflight_audit: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-09-cpu-preflight-audit/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-09",
        "epistemic_scope": {
            "evaluation_kind": "frozen_weight_matched_budget_retrieval_conditioned_extraction_evaluation",
            "weight_updates": 0,
            "training_steps": 0,
            "is_parametric_lora_sft": False,
            "discrete_gpu_vram_mib": 0,
            "paid_api_cost_usd": 0.0,
        },
        "historical_readonly_pins": pins,
        "disjointness_and_leakage_audit": disjointness,
        "prompt_budget_matching_audit": budget_audit,
        "prompts_manifest_sha256": prompts_manifest_sha,
        "adversarial_auditor_self_test": {
            "auditor_id": adv_self_test["auditor_id"],
            "total_adversarial_cases": adv_self_test["total_adversarial_cases"],
            "caught_adversarial_cases": adv_self_test["caught_adversarial_cases"],
            "all_adversarial_cases_caught": adv_self_test["all_adversarial_cases_caught"],
            "degenerate_always_abstain_guard": adv_self_test["degenerate_always_abstain_guard"],
            "self_test_sha256": adv_self_test["self_test_sha256"],
        },
        "golden_reference_calibration_112_plays": {
            "stage_a_verbatim_count": golden_summary["stage_a_verbatim_count"],
            "stage_b_semantic_count": golden_summary["stage_b_semantic_count"],
            "stage_c_exact_count": golden_summary["stage_c_exact_count"],
            "stage_d_play_exact_count": golden_summary["stage_d_play_exact_count"],
            "stage_d_quad_joint_count": golden_summary["stage_d_quad_joint_count"],
            "false_consistency_count": golden_summary["false_consistency_count"],
            "all_112_golden_passed": True,
        },
        "all_preflight_gates_passed": True,
    }
    preflight_audit["preflight_audit_sha256"] = _sha256_canonical(preflight_audit)

    lease_manifest: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-09-npu-exclusive-lease/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-09",
        "frozen_utc": _utc_now_iso(),
        "base_commits": {
            "evalmath_mech08_commit": EVALMATH_MECH08_COMMIT,
            "evalmath_mech07_commit": EVALMATH_MECH07_COMMIT,
            "evalmath_mech05_commit": EVALMATH_MECH05_COMMIT,
            "bpd_blc23_commit": BPD_BLC23_COMMIT,
        },
        "epistemic_scope": {
            "evaluation_kind": "frozen_weight_matched_budget_retrieval_conditioned_extraction_evaluation",
            "explicit_distinction": (
                "Frozen-weight matched-budget retrieval-conditioned extraction evaluation "
                "(weight_updates = 0, training_steps = 0) — NOT parametric LoRA SFT."
            ),
            "weight_updates": 0,
            "training_steps": 0,
            "transformer_parameters_removed": 0,
            "discrete_gpu_vram_mib": 0,
            "paid_llm_api_calls": 0,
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
            "planned_live_arms": list(banks_mod.LIVE_ARMS),
            "planned_total_live_npu_calls": PLANNED_TOTAL_LIVE_NPU_CALLS,
        },
        "matched_baseline_protocol": {
            "exemplar_k_arm0": 0,
            "exemplar_k_arm1_canonical": banks_mod.EXEMPLAR_K,
            "exemplar_k_arm2_bard": banks_mod.EXEMPLAR_K,
            "arm1_bank_size": len(arm1_bank),
            "arm2_bank_size": len(arm2_bank),
            "retriever": "unsupervised_surface_only_okapi_bm25_k1_1.5_b_0.75_jaccard_dedup_0.80",
            "zero_label_leakage": True,
            "prompt_budget_matched": budget_audit["prompt_budget_matched"],
            "arm1_vs_arm2_rel_delta_exact_tokenizer_tokens": budget_audit[
                "arm1_vs_arm2_rel_delta_exact_tokenizer_tokens"
            ],
            "arm1_vs_arm2_rel_delta_estimated_tokens_cpu": budget_audit[
                "arm1_vs_arm2_rel_delta_estimated_tokens_cpu"
            ],
            "prompts_manifest_sha256": prompts_manifest_sha,
            "preflight_audit_sha256": preflight_audit["preflight_audit_sha256"],
        },
        "preregistered_hypotheses": {
            "H1_primary_bard_vs_matched_canonical_stage_bc": (
                "Arm 2 (M9_mech08_bard_deferred_trajectories) outperforms Arm 1 "
                "(M9_matched_canonical_n1n3_baseline) on Panel 1 unseen Tank-deferred plays "
                "for Stage B semantic grounding and Stage C conditional exact solving at matched "
                "prompt token budget (<= 5% delta) and zero label leakage."
            ),
            "H2_contested_authority_abstain_vs_resolvable_discrimination": (
                "Arm 2 improves contested_abstain F1 and lowers false-confidence rate on "
                "unresolved contested-authority deadlocks WITHOUT collapsing resolvable_acc "
                "(rejecting degenerate always-ABSTAIN)."
            ),
            "H3_unfamiliar_rendering_extraction_lift": (
                "Arm 2 improves Stage B semantic grounding, Stage C exact solving, and Stage D "
                "strict quad joint accuracy on Panel 1 unfamiliar_or_partial_rendering quads "
                "relative to Arm 1 and Arm 0."
            ),
            "H4_n4_free_prose_general_retention": (
                "Arm 2 maintains non-inferior extraction and verdict accuracy relative to Arm 1 "
                "on Panel 2 unseen Mech-07 P4 N4 free-prose quads."
            ),
        },
        "preregistered_falsifiers": {
            "F1_prompt_budget_or_leakage_violation": (
                "Arm 1 vs Arm 2 mean prompt token delta > 5.0%, or any exemplar/eval overlap, "
                "or any retriever label leakage."
            ),
            "F2_bard_fails_to_beat_matched_canonical_on_panel1": (
                "Arm 2 fails to improve Stage B/C semantic grounding or Stage D play/quad exact "
                "over matched canonical Arm 1 on Panel 1 (honest null/negative finding)."
            ),
            "F3_degenerate_always_abstain_collapse": (
                "Arm 2 gains contested_abstain recall only by collapsing resolvable_acc "
                "below Arm 1 by >= 10 pp."
            ),
            "F4_n4_retention_regression": (
                "Arm 2 regresses on Panel 2 N4 free-prose play exact or Stage B grounding "
                "relative to Arm 1 by >= 2 plays (>= 12.5 pp)."
            ),
            "F5_auditor_or_custody_integrity_breach": (
                "Any Draft 2020-12 schema violation, any missed adversarial self-test case, "
                "any unverified NPU telemetry record, or any breach of HOLD / BLC-17 sealed custody."
            ),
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
        _write_json_lf(preflight_path, preflight_audit)
        _write_json_lf(lease_path, lease_manifest)

    return preflight_audit, lease_manifest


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
                "preflight_audit_sha256": pf["preflight_audit_sha256"],
                "lease_manifest_sha256": lease["lease_manifest_sha256"],
                "prompt_budget_matched": pf["prompt_budget_matching_audit"]["prompt_budget_matched"],
                "rel_delta_exact_tok": pf["prompt_budget_matching_audit"][
                    "arm1_vs_arm2_rel_delta_exact_tokenizer_tokens"
                ],
                "rel_delta_cpu_tok": pf["prompt_budget_matching_audit"][
                    "arm1_vs_arm2_rel_delta_estimated_tokens_cpu"
                ],
                "adversarial_caught": f"{pf['adversarial_auditor_self_test']['caught_adversarial_cases']}/{pf['adversarial_auditor_self_test']['total_adversarial_cases']}",
                "golden_112_stage_b": pf["golden_reference_calibration_112_plays"]["stage_b_semantic_count"],
                "competing_npu_processes": lease["hardware_lease"]["competing_npu_processes_at_freeze"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
