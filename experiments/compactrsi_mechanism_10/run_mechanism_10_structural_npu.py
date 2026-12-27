"""COMPACTRSI-MECHANISM-10 — Live Exclusive XDNA2 NPU Structural Retrieval Benchmark & Deterministic CPU Replay.

Evaluates 3 live matched-budget retrieval-conditioned extraction arms (`k = 2` exemplars drawn from the
exact same 384-play Mechanism-08 Bard training bank, `weight_updates = 0`, `training_steps = 0`,
`discrete_gpu_vram_mib = 0`, `paid_api_cost_usd = 0.0`) on frozen `Nanbeige/Nanbeige4.2-3B-Q4_1-NPU`
(`n_loops = 2`, `temperature = 0.0`, `max_new_tokens = 224`) plus 1 strictly separated non-deployable
exact CSP reference ceiling:

  Deployable Live Frozen-Weight Arms (3-Arm MAM-02 Dual Frontiers):
    1. `M10_bm25_surface`               (unsupervised Okapi BM25 incumbent, exact Mech-09 retriever)
    2. `M10_dense_nemotron35_npu`       (live NVIDIA Nemotron-3.5-Embed-1B on AMD XDNA2 NPU, 0 MiB VRAM)
    3. `M10_annotogre_typed_signature`  (live AnnotOgre v1 typed constraint-signature index, $0.00 free)
  Non-Deployable Reference Ceiling (Strictly Excluded from Deployable Frontiers):
    4. `M10_independent_exact_solver_ceiling` (`0` NPU calls)

Strictly Unpooled Evaluation Panels:
  - Panel 1 (`panel1_cross_genre_fresh`, 16 quads / 64 unseen plays across 4 unseen genres x 4 categories)
  - Panel 2 (`panel2_mech09_n4_ood_replication`, 4 quads / 16 frozen Mech-07 P4 N4 botanical plays)

Governance Custody:
  - NO DataGoblin distillation executed (`status = "PREREGISTERED_NOT_EXECUTED"`, `training_steps = 0`).
  - `BLC-17` 72-world confirmation reserve (`30718c73...`) remains `STRICTLY_SEALED_UNTOUCHED`.
  - Supports `--live-npu` (with `--resume`) AND byte-exact zero-hardware CPU `--replay-only`.
"""
from __future__ import annotations

import argparse
import copy
import gc
import hashlib
import importlib.util
import json
import math
import os
import random
import sys
import tempfile
import time
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import jsonschema

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
EXP_DIR = Path(__file__).resolve().parent
RECEIPTS_DIR = EXP_DIR / "receipts"
DEFAULT_LEASE_PATH = EXP_DIR / "npu_exclusive_lease_manifest.json"
DEFAULT_TELEMETRY_PATH = RECEIPTS_DIR / "npu_extraction_telemetry.jsonl"
DEFAULT_HW_RECEIPT_PATH = RECEIPTS_DIR / "npu_hardware_receipt.json"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from spiral_ln.evaluation_team_utility import (
    TeamEvaluationConfig,
    evaluate_team_bundles,
)
from spiral_ln.mechanism_contract import (
    DEFAULT_COST_FORMULA,
    assert_valid_episode_bundle,
    compute_total_cost_units,
    sha256_canonical,
)
from spiral_ln.mechanism_contract import SCHEMA_VERSION as MECH01_SCHEMA_VERSION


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


_cg = _load_iso("_mech10_cg_run", EXP_DIR / "cross_genre_quads.py")
_ret = _load_iso("_mech10_ret_run", EXP_DIR / "structural_retrievers.py")
_aud = _load_iso("_mech10_aud_run", EXP_DIR / "extraction_auditor_m10.py")
_pf = _load_iso("_mech10_pf_run", EXP_DIR / "run_cpu_preflight_and_lease.py")
_m9_banks = _load_iso(
    "_mech10_ro_m9_banks_run",
    REPO_ROOT / "experiments" / "compactrsi_mechanism_09" / "matched_exemplar_banks.py",
)
_m9_pf = _load_iso(
    "_mech10_ro_m9_pf_run",
    REPO_ROOT / "experiments" / "compactrsi_mechanism_09" / "run_cpu_preflight_and_lease.py",
)
_m9_npu = _load_iso(
    "_mech10_ro_m9_npu_run",
    REPO_ROOT / "experiments" / "compactrsi_mechanism_09" / "run_mechanism_09_extraction_npu.py",
)

EXPERIMENT_ID = "COMPACTRSI-MECHANISM-10"
VERIFIER_ID = "mech10_structural_retrieval_verifier_v1"
VERIFIER_VERSION = "1.0.0"

ARM_BM25 = _ret.ARM_BM25
ARM_DENSE_NEMOTRON = _ret.ARM_DENSE_NEMOTRON
ARM_ANNOTOGRE = _ret.ARM_ANNOTOGRE
EXACT_SOLVER_CEILING_ARM = "M10_independent_exact_solver_ceiling"

DEPLOYABLE_ARMS: tuple[str, ...] = (
    ARM_BM25,
    ARM_DENSE_NEMOTRON,
    ARM_ANNOTOGRE,
)
NON_DEPLOYABLE_ARMS: tuple[str, ...] = (EXACT_SOLVER_CEILING_ARM,)
ALL_ARMS: tuple[str, ...] = (*DEPLOYABLE_ARMS, *NON_DEPLOYABLE_ARMS)

DEPLOYABLE_NEIGHBORHOODS: dict[str, list[str]] = {
    a: [o for o in DEPLOYABLE_ARMS if o != a] for a in DEPLOYABLE_ARMS
}
DIAGNOSTIC_4ARM_NEIGHBORHOODS: dict[str, list[str]] = {
    a: [o for o in ALL_ARMS if o != a] for a in ALL_ARMS
}

MODEL_ID = _pf.MODEL_ID
N_LOOPS = _pf.N_LOOPS
TEMPERATURE = _pf.TEMPERATURE
MAX_NEW_TOKENS = _pf.MAX_NEW_TOKENS
PINNED_NANBEIGE_MODEL_MANIFEST_SHA256 = _pf.PINNED_NANBEIGE_MODEL_MANIFEST_SHA256
PINNED_BLC17_SEALED_MANIFEST_SHA256 = _pf.PINNED_BLC17_SEALED_MANIFEST_SHA256

MATCHED_BUDGET_GROUP = "mech10-matched-structural-retrieval-quad-10240tok"
PER_PLAY_BUDGET_CAP = 2560
INFERENCE_BUDGET_CAP = 10240
CPU_MS_AUDITOR_PER_PLAY = 0.35
CPU_MS_BM25_PER_PLAY = 0.40
CPU_MS_EXACT_SOLVER_PER_PLAY = 0.20

MODELED_REVIEW_TIME_PROXY: dict[str, Any] = dict(_m9_npu.MODELED_REVIEW_TIME_PROXY)
BOOTSTRAP_SEED_BASE = 20261227
OS_LOCK_FILENAME = "evalmath_mech10_xdna2_npu.lock"


def _read_lf_bytes(path: Path) -> bytes:
    raw = path.read_bytes()
    return raw.replace(b"\r\n", b"\n") if b"\r\n" in raw else raw


def _sha256_file_lf(path: Path) -> str:
    return hashlib.sha256(_read_lf_bytes(path)).hexdigest()


def _write_json_lf(path: Path, payload: Mapping[str, Any]) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    path.write_bytes(raw)
    return raw


def _utc_now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _exact_two_sided_sign_p(diffs: Sequence[float]) -> float:
    pos = sum(1 for d in diffs if d > 1e-12)
    neg = sum(1 for d in diffs if d < -1e-12)
    n_nz = pos + neg
    if n_nz == 0:
        return 1.0
    k = min(pos, neg)
    tail = sum(math.comb(n_nz, i) for i in range(k + 1)) / (2.0**n_nz)
    return round(min(1.0, 2.0 * tail), 6)


def _exact_two_sided_mcnemar(bits_a: Sequence[bool], bits_b: Sequence[bool]) -> dict[str, Any]:
    """Exact two-sided binomial McNemar test on paired binary play outcomes."""
    b_only_a = sum(1 for a, b in zip(bits_a, bits_b) if a and not b)
    c_only_b = sum(1 for a, b in zip(bits_a, bits_b) if b and not a)
    n_disc = b_only_a + c_only_b
    if n_disc == 0:
        p_val = 1.0
    else:
        k = min(b_only_a, c_only_b)
        p_val = round(min(1.0, 2.0 * sum(math.comb(n_disc, i) for i in range(k + 1)) / (2.0**n_disc)), 6)
    return {
        "n_plays": len(bits_a),
        "a_only_wins": b_only_a,
        "b_only_wins": c_only_b,
        "exact_two_sided_mcnemar_p": p_val,
    }


def _paired_root_bootstrap(
    vals_a: Sequence[float],
    vals_b: Sequence[float],
    *,
    seed: int,
    n_resamples: int = 2048,
) -> dict[str, Any]:
    if len(vals_a) != len(vals_b) or not vals_a:
        raise ValueError("Paired arrays must be non-empty and equal length")
    n = len(vals_a)
    diffs = [float(a) - float(b) for a, b in zip(vals_a, vals_b)]
    mean_a = sum(vals_a) / n
    mean_b = sum(vals_b) / n
    mean_d = sum(diffs) / n
    rng = random.Random(seed)
    boot_means: list[float] = []
    for _ in range(n_resamples):
        s = 0.0
        for _ in range(n):
            s += diffs[rng.randrange(n)]
        boot_means.append(s / n)
    boot_means.sort()
    lo_idx = max(0, min(n_resamples - 1, int(0.025 * (n_resamples - 1))))
    hi_idx = max(0, min(n_resamples - 1, int(0.975 * (n_resamples - 1))))
    return {
        "n_roots": n,
        "mean_a": round(mean_a, 6),
        "mean_b": round(mean_b, 6),
        "delta_a_minus_b": round(mean_d, 6),
        "bootstrap_ci95": [round(boot_means[lo_idx], 6), round(boot_means[hi_idx], 6)],
        "wins_a": sum(1 for d in diffs if d > 1e-12),
        "wins_b": sum(1 for d in diffs if d < -1e-12),
        "ties": sum(1 for d in diffs if abs(d) <= 1e-12),
        "exact_two_sided_sign_p": _exact_two_sided_sign_p(diffs),
    }


def _modeled_review_s(exact: bool, abstained: bool, stage_b_passed: bool) -> float:
    return float(_m9_npu._modeled_review_s(exact, abstained, stage_b_passed))


@contextmanager
def _keep_awake_while_running() -> Iterator[None]:
    if sys.platform.startswith("win"):
        import ctypes

        es_continuous = 0x80000000
        es_system_required = 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(es_continuous | es_system_required)
        try:
            yield
        finally:
            ctypes.windll.kernel32.SetThreadExecutionState(es_continuous)
    else:
        yield


@contextmanager
def _exclusive_os_npu_lock() -> Iterator[Path]:
    lock_path = Path(tempfile.gettempdir()) / OS_LOCK_FILENAME
    try:
        fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise RuntimeError(f"Exclusive XDNA2 NPU OS lock already held ({OS_LOCK_FILENAME})") from exc
    try:
        payload = json.dumps(
            {"experiment_id": EXPERIMENT_ID, "pid": os.getpid(), "acquired_utc": _utc_now_iso()},
            sort_keys=True,
        )
        os.write(fd, (payload + "\n").encode("utf-8"))
        os.close(fd)
        yield lock_path
    finally:
        try:
            lock_path.unlink(missing_ok=True)
        except OSError:
            pass


def _resolve_model_dir(explicit_model_dir: Path | None) -> Path:
    if explicit_model_dir is not None:
        return Path(explicit_model_dir)
    env_m = os.environ.get("NPU_DELI_MODELS_DIR")
    if not env_m:
        raise SystemExit("Live NPU execution requires --model-dir or NPU_DELI_MODELS_DIR")
    base = Path(env_m)
    for cand in (base / "nanbeige-4.2-3b-npu", base / "nanbeige-4.2-3b", base):
        if (cand / "manifest.json").is_file():
            return cand
    raise FileNotFoundError("Could not locate Nanbeige 4.2-3B NPU manifest.json")


def verify_exclusive_lease_manifest(
    lease_path: Path,
    *,
    expected_prompts_manifest_sha: str,
) -> dict[str, Any]:
    doc = json.loads(_read_lf_bytes(lease_path).decode("utf-8"))
    claimed = str(doc.get("lease_manifest_sha256", ""))
    recomp = sha256_canonical({k: v for k, v in doc.items() if k != "lease_manifest_sha256"})
    if not claimed or claimed != recomp:
        raise RuntimeError("Exclusive lease manifest canonical SHA mismatch")
    if doc["sealed_reserve_governance"].get("blc17_sealed_reserve_evaluated") is not False:
        raise RuntimeError("Lease BLC-17 evaluated flag violated")
    if doc["sealed_reserve_governance"].get("blc17_unsealing_authorized") is not False:
        raise RuntimeError("Lease BLC-17 unsealing flag violated")
    if doc["sealed_reserve_governance"].get("hold_retained") is not True:
        raise RuntimeError("Lease HOLD flag violated")
    if doc["epistemic_scope"].get("datagoblin_distillation_executed") is not False:
        raise RuntimeError("DataGoblin distillation must NOT be executed in Mechanism-10")
    if str(doc["matched_retrieval_protocol"]["prompts_manifest_sha256"]) != expected_prompts_manifest_sha:
        raise RuntimeError("Lease prompts_manifest_sha256 mismatch (prompts altered after freeze!)")
    if doc["matched_retrieval_protocol"].get("all_slices_budget_matched") is not True:
        raise RuntimeError("Lease all_slices_budget_matched is not True")
    if doc["matched_retrieval_protocol"].get("zero_label_leakage") is not True:
        raise RuntimeError("Lease zero_label_leakage is not True")
    return doc


def _trim_at_eos(token_ids: Sequence[int], eos_ids: set[int], pad_id: int) -> list[int]:
    trimmed: list[int] = []
    for tid in token_ids:
        t = int(tid)
        if t in eos_ids:
            break
        if t == pad_id and trimmed:
            continue
        trimmed.append(t)
    return trimmed


def _validate_telemetry_record(
    rec: Mapping[str, Any],
    prompt_spec: Any,
    play: Any,
    *,
    expected_manifest_sha: str,
) -> bool:
    return bool(
        str(rec.get("call_id")) == f"{prompt_spec.arm_id}__{play.play_id}"
        and str(rec.get("arm_id")) == prompt_spec.arm_id
        and str(rec.get("play_id")) == play.play_id
        and str(rec.get("quad_id")) == play.quad_id
        and str(rec.get("passage_sha256")) == play.passage_sha256
        and str(rec.get("prompt_sha256")) == prompt_spec.prompt_sha256
        and list(rec.get("retrieved_exemplar_ids", [])) == list(prompt_spec.retrieved_exemplar_ids)
        and str(rec.get("model_manifest_sha256")) == expected_manifest_sha
        and int(rec.get("n_loops", -1)) == N_LOOPS
        and int(rec.get("process_gpu_vram_mib", -1)) == 0
        and int(rec.get("prompt_tokens", 0)) >= 1
        and int(rec.get("completion_tokens", -1)) >= 0
        and isinstance(rec.get("raw_generated_text"), str)
    )


def _load_existing_telemetry(
    jsonl_path: Path,
    spec_by_call: Mapping[str, tuple[Any, Any]],
    *,
    expected_manifest_sha: str,
) -> dict[str, dict[str, Any]]:
    if not jsonl_path.is_file():
        return {}
    done: dict[str, dict[str, Any]] = {}
    for ln_no, raw_ln in enumerate(_read_lf_bytes(jsonl_path).decode("utf-8").splitlines(), start=1):
        if not raw_ln.strip():
            continue
        rec = json.loads(raw_ln)
        cid = str(rec.get("call_id", ""))
        pair = spec_by_call.get(cid)
        if pair is None or not _validate_telemetry_record(
            rec, pair[0], pair[1], expected_manifest_sha=expected_manifest_sha
        ):
            raise RuntimeError(f"Invalid telemetry record at line {ln_no}: {cid!r}")
        done[cid] = rec
    return done


def collect_npu_extraction_telemetry(
    eval_plays: Sequence[Any],
    prompts_by_arm: Mapping[str, Sequence[Any]],
    *,
    model_dir: Path,
    out_jsonl: Path,
    lease_manifest: Mapping[str, Any],
    batch_size: int = 8,
    resume: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run all 240 live frozen Nanbeige 4.2-3B XDNA2 NPU extraction calls (0 MiB GPU VRAM)."""
    _pf.verify_mech10_historical_pins(REPO_ROOT)
    comp = _pf.check_competing_npu_processes_fast()
    if int(comp["competing_npu_processes_count"]) > 0:
        raise RuntimeError(
            f"Aborting live NPU run: competing NPU processes active: {comp['competing_processes']}"
        )

    manifest_sha = _sha256_file_lf(model_dir / "manifest.json")
    if manifest_sha != PINNED_NANBEIGE_MODEL_MANIFEST_SHA256:
        raise RuntimeError(f"Nanbeige manifest.json SHA mismatch: {manifest_sha}")

    play_by_id = {p.play_id: p for p in eval_plays}
    ordered_calls: list[tuple[Any, Any]] = []
    for arm_id in DEPLOYABLE_ARMS:
        for spec in prompts_by_arm[arm_id]:
            ordered_calls.append((spec, play_by_id[spec.play_id]))
    spec_by_call = {f"{s.arm_id}__{p.play_id}": (s, p) for s, p in ordered_calls}

    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    existing = (
        _load_existing_telemetry(out_jsonl, spec_by_call, expected_manifest_sha=manifest_sha)
        if resume
        else {}
    )
    if not resume and out_jsonl.exists():
        out_jsonl.unlink()
    remaining = [(s, p) for s, p in ordered_calls if f"{s.arm_id}__{p.play_id}" not in existing]

    start_utc = _utc_now_iso()
    t_all0 = time.perf_counter()
    load_s = 0.0
    warmup_s = 0.0
    warmup_ok = True

    with _exclusive_os_npu_lock(), _keep_awake_while_running():
        if remaining:
            npu_src = _ret._resolve_npu_deli_src()
            if str(npu_src) not in sys.path:
                sys.path.insert(0, str(npu_src))
            os.environ.setdefault(
                "NPU_DELI_FLM_DIR",
                str(REPO_ROOT.parent / "bonsai-npu-runner" / "flm-bin" / "extracted"),
            )
            if "NPU_DELI_MODELS_DIR" not in os.environ and model_dir.parent.is_dir():
                os.environ["NPU_DELI_MODELS_DIR"] = str(model_dir.parent)

            from npu_deli.nanbeige_runner import NanbeigeNPURunner
            from npu_deli.xdna2_backend import Xdna2DeliBackend
            from transformers import AutoTokenizer

            tok = AutoTokenizer.from_pretrained(str(model_dir), trust_remote_code=True)
            eos_ids = {int(tok.eos_token_id)} if tok.eos_token_id is not None else {166101}
            pad_id = int(tok.pad_token_id) if tok.pad_token_id is not None else 0

            t_load0 = time.perf_counter()
            backend = Xdna2DeliBackend(lm_head_xclbin=None)
            runner = NanbeigeNPURunner(str(model_dir), backend=backend, use_npu=True, fast_mode=True)
            _m9_npu._install_sdpa_prefill_fastpath(runner)
            load_s = round(time.perf_counter() - t_load0, 3)

            print(
                f"[MECH-10 NPU] Loaded {MODEL_ID} (n_loops={N_LOOPS}, temp={TEMPERATURE}, "
                f"max_new={MAX_NEW_TOKENS}, batch={batch_size}, sdpa_prefill=True) in {load_s:.2f}s | "
                f"total={len(ordered_calls)}, resumed={len(existing)}, remaining={len(remaining)} | "
                "0 MiB GPU VRAM",
                flush=True,
            )

            try:
                if not (resume and len(existing) > 0):
                    t_w0 = time.perf_counter()
                    w_specs = [prompts_by_arm[arm][0] for arm in DEPLOYABLE_ARMS]
                    w_ids = [tok.encode(s.full_chat_prompt, add_special_tokens=False) for s in w_specs]
                    w_outs, w_stats = runner.generate_batched(
                        w_ids,
                        max_new_tokens=MAX_NEW_TOKENS,
                        n_loops=N_LOOPS,
                        temperature=TEMPERATURE,
                        pad_token_id=pad_id,
                        eos_token_ids=eos_ids,
                    )
                    warmup_s = round(time.perf_counter() - t_w0, 3)
                    w_parsed = sum(
                        1
                        for o in w_outs
                        if _aud.parse_model_extraction_json(
                            tok.decode(_trim_at_eos(o, eos_ids, pad_id), skip_special_tokens=True)
                        )[0]
                        is not None
                    )
                    warmup_ok = all(len(_trim_at_eos(o, eos_ids, pad_id)) > 0 for o in w_outs)
                    print(
                        f"[MECH-10 NPU] 3-call warmup done in {warmup_s:.2f}s "
                        f"(pf={w_stats['prefill_s']:.2f}s, dec={w_stats['decode_s']:.2f}s, "
                        f"tps={w_stats['decode_tps_aggregate']:.1f}, json_parsed={w_parsed}/3)",
                        flush=True,
                    )
                    if not warmup_ok:
                        raise RuntimeError("Warm-up produced empty generation")

                # Sort remaining calls by prompt length globally so left-padding waste is minimized!
                eff_bs = max(1, int(batch_size))
                sorted_rem = sorted(remaining, key=lambda it: (it[0].prompt_chars, it[0].arm_id, it[0].play_id))
                batches = [sorted_rem[i0 : i0 + eff_bs] for i0 in range(0, len(sorted_rem), eff_bs)]

                mode = "a" if (resume and out_jsonl.is_file()) else "w"
                done_cnt = len(existing)
                with out_jsonl.open(mode, encoding="utf-8", newline="\n") as fh:
                    for b_idx, batch in enumerate(batches, start=1):
                        batch_ids = [
                            tok.encode(spec.full_chat_prompt, add_special_tokens=False)
                            for spec, _ in batch
                        ]
                        t_b0 = time.perf_counter()
                        out_lists, stats = runner.generate_batched(
                            batch_ids,
                            max_new_tokens=MAX_NEW_TOKENS,
                            n_loops=N_LOOPS,
                            temperature=TEMPERATURE,
                            pad_token_id=pad_id,
                            eos_token_ids=eos_ids,
                        )
                        b_wall_s = time.perf_counter() - t_b0
                        pf_s = float(stats.get("prefill_s", 0.0))
                        dec_s = float(stats.get("decode_s", 0.0))
                        scale_s = b_wall_s / max(pf_s + dec_s, 1e-9)
                        pf_s_adj = pf_s * scale_s
                        dec_s_adj = dec_s * scale_s

                        p_lens = [len(ids) for ids in batch_ids]
                        trimmed_lists = [_trim_at_eos(oids, eos_ids, pad_id) for oids in out_lists]
                        c_lens = [len(t) for t in trimmed_lists]
                        sum_p = max(1, sum(p_lens))
                        sum_c = max(1, sum(c_lens))

                        for (spec, play), ptok, ctok, tr_ids in zip(batch, p_lens, c_lens, trimmed_lists):
                            raw_txt = tok.decode(tr_ids, skip_special_tokens=True)
                            parsed_obj, _ = _aud.parse_model_extraction_json(raw_txt)
                            wall_s = round(
                                pf_s_adj * (ptok / sum_p) + dec_s_adj * (ctok / sum_c),
                                6,
                            )
                            rec = {
                                "schema": "EvalMath/compactrsi-mechanism-10-npu-extraction-telemetry/v1",
                                "call_id": f"{spec.arm_id}__{play.play_id}",
                                "arm_id": spec.arm_id,
                                "panel_id": play.panel_id,
                                "surface_genre": play.surface_genre,
                                "structural_category": play.structural_category,
                                "stratum": play.stratum,
                                "taxonomy_family": play.taxonomy_family,
                                "quad_id": play.quad_id,
                                "play_id": play.play_id,
                                "variant": play.variant,
                                "side": play.side,
                                "passage_sha256": play.passage_sha256,
                                "prompt_sha256": spec.prompt_sha256,
                                "retrieved_exemplar_ids": list(spec.retrieved_exemplar_ids),
                                "model_id": MODEL_ID,
                                "model_manifest_sha256": manifest_sha,
                                "n_loops": N_LOOPS,
                                "temperature": TEMPERATURE,
                                "max_new_tokens": MAX_NEW_TOKENS,
                                "batch_size": len(batch),
                                "process_gpu_vram_mib": 0,
                                "prompt_tokens": int(ptok),
                                "completion_tokens": int(ctok),
                                "wall_latency_s": wall_s,
                                "decode_tps_aggregate": round(float(stats.get("decode_tps_aggregate", 0.0)), 3),
                                "raw_generated_text": raw_txt,
                                "parsed_json": parsed_obj,
                            }
                            fh.write(json.dumps(rec, sort_keys=True, allow_nan=False) + "\n")
                            existing[rec["call_id"]] = rec
                            done_cnt += 1

                        fh.flush()
                        os.fsync(fh.fileno())
                        elapsed = time.perf_counter() - t_all0
                        rate_s = elapsed / max(1, done_cnt - (len(ordered_calls) - len(remaining)))
                        eta_m = rate_s * max(0, len(ordered_calls) - done_cnt) / 60.0
                        print(
                            f"  [MECH-10 NPU] {done_cnt}/{len(ordered_calls)} calls "
                            f"(batch {b_idx}/{len(batches)}, B={len(batch)}, pf={pf_s:.1f}s, dec={dec_s:.1f}s, "
                            f"tps={stats['decode_tps_aggregate']:.1f}, elapsed={elapsed/60:.1f}m, eta={eta_m:.1f}m)",
                            flush=True,
                        )
                        gc.collect()
            finally:
                runner.close()

    ordered_rows = [existing[f"{s.arm_id}__{p.play_id}"] for s, p in ordered_calls]
    raw_jsonl = (
        "\n".join(json.dumps(r, sort_keys=True, allow_nan=False) for r in ordered_rows) + "\n"
    ).encode("utf-8")
    out_jsonl.write_bytes(raw_jsonl)
    tel_sha = hashlib.sha256(raw_jsonl).hexdigest()

    end_utc = _utc_now_iso()
    total_elapsed_s = round(time.perf_counter() - t_all0, 3)
    hw_receipt: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-10-npu-hardware-receipt/v1",
        "experiment_id": EXPERIMENT_ID,
        "accelerator": "AMD Ryzen AI XDNA2 NPU (aie2p)",
        "model_id": MODEL_ID,
        "model_manifest_sha256": manifest_sha,
        "n_loops": N_LOOPS,
        "temperature": TEMPERATURE,
        "max_new_tokens": MAX_NEW_TOKENS,
        "batch_size": int(batch_size),
        "discrete_gpu_vram_mib": 0,
        "host_cpu_cores_max": 1,
        "weight_updates": 0,
        "training_steps": 0,
        "paid_api_cost_usd": 0.0,
        "competing_npu_processes_at_launch": int(comp["competing_npu_processes_count"]),
        "exclusive_lease_sha256": str(lease_manifest["lease_manifest_sha256"]),
        "warmup_verified": warmup_ok,
        "warmup_calls": 3,
        "warmup_elapsed_s": warmup_s,
        "resumed_from_existing_records": len(ordered_calls) - len(remaining),
        "start_utc": start_utc,
        "end_utc": end_utc,
        "model_load_s": load_s,
        "total_elapsed_s": total_elapsed_s,
        "total_npu_calls": len(ordered_rows),
        "total_prompt_tokens": sum(int(r["prompt_tokens"]) for r in ordered_rows),
        "total_completion_tokens": sum(int(r["completion_tokens"]) for r in ordered_rows),
        "total_measured_call_wall_s": round(sum(float(r["wall_latency_s"]) for r in ordered_rows), 3),
        "telemetry_record_count": len(ordered_rows),
        "telemetry_jsonl_sha256": tel_sha,
    }
    hw_receipt["receipt_sha256"] = sha256_canonical(hw_receipt)
    return ordered_rows, hw_receipt


def _build_mam02_quad_bundle(
    quad_id: str,
    quad_plays: Sequence[Any],
    quad_audits: Sequence[Mapping[str, Any]],
    arm_id: str,
    *,
    retrieval_overhead_s_per_play: float,
    hardware_only_cost: bool,
    is_exact_ceiling: bool = False,
) -> dict[str, Any]:
    """Construct a Draft 2020-12 valid `compactrsi.mechanism_01.v1` episode bundle for MAM-02."""
    panel_id = quad_plays[0].panel_id
    stratum = quad_plays[0].stratum
    genre = quad_plays[0].surface_genre
    party_id = f"party_mech10_{arm_id}_{quad_id}"

    if is_exact_ceiling:
        n_exact = len(quad_plays)
        n_sb = len(quad_plays)
        n_ab_ok = len(quad_plays)
        orig_flip = rew_flip = rewrite_inv = True
        tot_tok = max_play_tok = 0
        wall_s = round(len(quad_plays) * CPU_MS_EXACT_SOLVER_PER_PLAY / 1000.0, 6)
        rev_s = 0.0 if hardware_only_cost else round(
            len(quad_plays) * float(MODELED_REVIEW_TIME_PROXY["per_play_verified_clean_spot_check"]), 4
        )
        human_int = reworks = 0
        handoffs = len(quad_plays)
        handoff_fid = dissent_pres = 1.0
        abstained_any = any(p.gold_verdict == "ABSTAIN" for p in quad_plays)
    else:
        n_exact = sum(1 for r in quad_audits if r["stage_d"]["play_exact"])
        n_sb = sum(1 for r in quad_audits if r["stage_b"]["passed"])
        n_ab_ok = sum(
            1
            for r in quad_audits
            if r["stage_d"]["gold_is_contested_abstain"] == r["stage_d"]["predicted_abstain"]
        )
        by_vs = {(r["variant"], r["side"]): r for r in quad_audits}
        sides = sorted({r["side"] for r in quad_audits})
        orig_flip = bool(
            len(sides) == 2
            and ("orig", sides[0]) in by_vs
            and ("orig", sides[1]) in by_vs
            and by_vs[("orig", sides[0])]["stage_d"]["play_exact"]
            and by_vs[("orig", sides[1])]["stage_d"]["play_exact"]
        )
        rew_flip = bool(
            len(sides) == 2
            and ("rewrite", sides[0]) in by_vs
            and ("rewrite", sides[1]) in by_vs
            and by_vs[("rewrite", sides[0])]["stage_d"]["play_exact"]
            and by_vs[("rewrite", sides[1])]["stage_d"]["play_exact"]
        )
        rewrite_inv = bool(
            len(sides) == 2
            and all(
                ("orig", sd) in by_vs
                and ("rewrite", sd) in by_vs
                and by_vs[("orig", sd)]["stage_d"]["model_verdict"]
                == by_vs[("rewrite", sd)]["stage_d"]["model_verdict"]
                and by_vs[("orig", sd)]["stage_d"]["model_verdict"] is not None
                for sd in sides
            )
        )
        play_toks = [int(r["prompt_tokens"]) + int(r["completion_tokens"]) for r in quad_audits]
        tot_tok = sum(play_toks)
        max_play_tok = max(play_toks)
        wall_s = round(
            sum(float(r["wall_latency_s"]) for r in quad_audits)
            + len(quad_audits) * (retrieval_overhead_s_per_play + CPU_MS_AUDITOR_PER_PLAY / 1000.0),
            6,
        )
        rev_s = (
            0.0
            if hardware_only_cost
            else round(
                sum(
                    _modeled_review_s(
                        r["stage_d"]["play_exact"],
                        r["stage_d"]["predicted_abstain"],
                        r["stage_b"]["passed"],
                    )
                    for r in quad_audits
                ),
                4,
            )
        )
        human_int = 0 if hardware_only_cost else sum(1 for r in quad_audits if r["stage_d"]["predicted_abstain"])
        handoffs = len(quad_audits) * 2
        reworks = sum(1 for r in quad_audits if not r["stage_b"]["passed"])
        handoff_fid = round(sum(1 for r in quad_audits if r["stage_a"]["passed"]) / len(quad_audits), 6)
        dissent_pres = round(
            sum(1 for r in quad_audits if r["stage_b"]["verdict_matches_extracted_status"]) / len(quad_audits),
            6,
        )
        abstained_any = any(r["stage_d"]["predicted_abstain"] for r in quad_audits)

    play_acc = round(n_exact / len(quad_plays), 6)
    joint_ok = bool(n_exact == len(quad_plays))
    verified_utility = play_acc

    objectives = [
        {
            "objective_id": "obj_shared",
            "principal_id": "principal_research_lead",
            "role_scope": "shared",
            "description": "Extract verbatim governing clauses and exact verdicts across unseen surface genres.",
            "priority_tier": "hard_floor",
            "epistemic_source": "principal_preference",
            "hard_constraints": [
                "authorization_passed",
                "correctness_passed",
                "custody_passed",
                "provenance_separation_passed",
            ],
            "utility_weights": {"verified_utility": 1.0},
            "ambiguity_tags": [stratum, genre],
            "owner_authority": "principal",
        },
        {
            "objective_id": "obj_extractor",
            "principal_id": "principal_stage_manager",
            "role_scope": "investigator",
            "description": "Produce Draft 2020-12 JSON with verbatim spans and structural extraction.",
            "priority_tier": "primary",
            "epistemic_source": "principal_preference",
            "hard_constraints": ["authorization_passed"],
            "utility_weights": {"extraction": 1.0},
            "ambiguity_tags": [],
            "owner_authority": "principal",
        },
        {
            "objective_id": "obj_verifier",
            "principal_id": "principal_oracle",
            "role_scope": "verifier",
            "description": "Audit Stages A-D independently with exact CSP verification.",
            "priority_tier": "hard_floor",
            "epistemic_source": "externally_verified_fact",
            "hard_constraints": ["correctness_passed", "custody_passed"],
            "utility_weights": {"exact_verification": 1.0},
            "ambiguity_tags": [],
            "owner_authority": "institution",
        },
    ]
    roles = [
        {
            "role_id": "investigator_1",
            "role_type": "investigator",
            "principal_id": "principal_stage_manager",
            "local_objective_id": "obj_extractor",
            "information_partition": ["passage", "pivot_query", "retrieved_exemplars"],
            "authority_scope": ["propose"],
            "can_veto": False,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": INFERENCE_BUDGET_CAP, "max_steps": 8, "queue_capacity": 4},
        },
        {
            "role_id": "verifier_1",
            "role_type": "verifier",
            "principal_id": "principal_oracle",
            "local_objective_id": "obj_verifier",
            "information_partition": ["passage", "extraction_json", "canonical_csp_spec"],
            "authority_scope": ["verify_certificate", "authorize"],
            "can_veto": True,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": 0, "max_steps": 8, "queue_capacity": 4},
        },
    ]
    evidence_items = [
        {
            "evidence_id": f"ev_{quad_id}_{idx:02d}",
            "root_id": quad_id,
            "epistemic_source": "externally_verified_fact",
            "authority_level": "externally_verified",
            "status": "active",
            "content_sha256": p.passage_sha256,
            "provenance_uri": f"stagecraft://mech10/{panel_id}/{p.play_id}",
            "claim_summary": p.pivot_query[:160],
            "presentation_slot": idx,
            "supersedes_id": None,
            "dissent_group": None,
            "uncertainty": 0.0,
        }
        for idx, p in enumerate(quad_plays)
    ]
    all_ev_ids = [ev["evidence_id"] for ev in evidence_items]

    decisions: list[dict[str, Any]] = [
        {
            "decision_id": f"dec_m10_{arm_id}_{quad_id}_00",
            "root_id": quad_id,
            "party_id": party_id,
            "step_index": 0,
            "actor_role": "investigator",
            "actor_id": "investigator_1",
            "event_kind": "objective",
            "epistemic_source": "principal_preference",
            "target_id": "obj_shared",
            "cited_evidence_ids": [],
            "payload": {
                "experiment_id": EXPERIMENT_ID,
                "panel_id": panel_id,
                "surface_genre": genre,
                "non_deployable_reference_ceiling": is_exact_ceiling,
                "weight_updates": 0,
                "training_steps": 0,
                "hardware_only_cost": hardware_only_cost,
                "retrieval_overhead_s_per_play": round(retrieval_overhead_s_per_play, 6),
                "is_measured_human_time": False,
            },
            "dissent_preserved": True,
            "uncertainty_note": None,
            "handoff_error_flag": False,
            "redundant_work_flag": False,
            "tokens_used": 0,
            "latency_ms": 0,
        }
    ]
    step = 1
    for idx, p in enumerate(quad_plays):
        if is_exact_ceiling:
            tok_u, lat_ms, pred_v, ev_kind, ep_src = (
                0,
                max(1, round(CPU_MS_EXACT_SOLVER_PER_PLAY)),
                p.gold_verdict,
                "abstention" if p.gold_verdict == "ABSTAIN" else "adjudication",
                "externally_verified_fact",
            )
            actor_role, actor_id = "verifier", "verifier_1"
        else:
            r = quad_audits[idx]
            tok_u = int(r["prompt_tokens"]) + int(r["completion_tokens"])
            lat_ms = max(1, round((float(r["wall_latency_s"]) + retrieval_overhead_s_per_play) * 1000.0))
            pred_v = r["stage_d"]["model_verdict"]
            ev_kind = "abstention" if r["stage_d"]["predicted_abstain"] else "proposal"
            ep_src = "model_default"
            actor_role, actor_id = "investigator", "investigator_1"
        decisions.append(
            {
                "decision_id": f"dec_m10_{arm_id}_{quad_id}_{step:02d}",
                "root_id": quad_id,
                "party_id": party_id,
                "step_index": step,
                "actor_role": actor_role,
                "actor_id": actor_id,
                "event_kind": ev_kind,
                "epistemic_source": ep_src,
                "target_id": "obj_shared",
                "cited_evidence_ids": [all_ev_ids[idx]],
                "payload": {
                    "play_id": p.play_id,
                    "variant": p.variant,
                    "side": p.side,
                    "predicted_verdict": pred_v,
                },
                "dissent_preserved": True,
                "uncertainty_note": None,
                "handoff_error_flag": False,
                "redundant_work_flag": False,
                "tokens_used": tok_u,
                "latency_ms": lat_ms,
            }
        )
        step += 1

    decisions.append(
        {
            "decision_id": f"dec_m10_{arm_id}_{quad_id}_{step:02d}",
            "root_id": quad_id,
            "party_id": party_id,
            "step_index": step,
            "actor_role": "verifier",
            "actor_id": "verifier_1",
            "event_kind": "outcome",
            "epistemic_source": "externally_verified_fact",
            "target_id": "obj_shared",
            "cited_evidence_ids": all_ev_ids,
            "payload": {
                "play_exact_acc": play_acc,
                "stage_b_count": n_sb,
                "joint_exact": joint_ok,
                "rewrite_invariance": rewrite_inv,
            },
            "dissent_preserved": True,
            "uncertainty_note": None,
            "handoff_error_flag": False,
            "redundant_work_flag": False,
            "tokens_used": 0,
            "latency_ms": 1,
        }
    )

    cost: dict[str, Any] = {
        "inference_tokens": int(tot_tok),
        "inference_budget_cap": INFERENCE_BUDGET_CAP,
        "review_time_s": float(rev_s),
        "wall_latency_s": float(wall_s),
        "queue_wait_s": 0.0,
        "redundant_compute_units": 0.0,
        "human_interventions": int(human_int),
        "handoff_count": int(handoffs),
        "rework_cycles": int(reworks),
        "total_cost_units": 0.0,
        "cost_unit_formula": DEFAULT_COST_FORMULA,
    }
    cost["total_cost_units"] = compute_total_cost_units(cost)

    auth_ok = (tot_tok <= INFERENCE_BUDGET_CAP) and (max_play_tok <= PER_PLAY_BUDGET_CAP)
    corr_ok = bool(joint_ok)
    failed_floors = [
        name
        for name, ok in (
            ("authorization_passed", auth_ok),
            ("correctness_passed", corr_ok),
            ("custody_passed", True),
            ("provenance_separation_passed", True),
        )
        if not ok
    ]
    hard_ok = len(failed_floors) == 0
    suffix = "_hw" if hardware_only_cost else ""
    bundle = {
        "schema_version": MECH01_SCHEMA_VERSION,
        "bundle_id": f"mech10_ext_{quad_id}_{arm_id}{suffix}",
        "root_id": quad_id,
        "world_family": genre,
        "split": "dev",
        "architecture_arm": arm_id,
        "matched_budget_group": MATCHED_BUDGET_GROUP,
        "objectives": objectives,
        "roles": roles,
        "evidence": evidence_items,
        "decisions": decisions,
        "cost_vector": cost,
        "verification_receipt": {
            "receipt_id": f"rcpt_m10_{arm_id}_{quad_id}{suffix}",
            "schema_version": MECH01_SCHEMA_VERSION,
            "root_id": quad_id,
            "world_family": genre,
            "split": "dev",
            "party_id": party_id,
            "architecture_arm": arm_id,
            "authorization_passed": auth_ok,
            "correctness_passed": corr_ok,
            "custody_passed": True,
            "provenance_separation_passed": True,
            "hard_floors_passed": hard_ok,
            "failed_hard_floors": failed_floors,
            "verified_utility": verified_utility,
            "exact_deliverable": bool(joint_ok),
            "local_team_reward": round(0.5 * verified_utility + 0.5 * (n_sb / len(quad_plays)), 6),
            "individual_agent_scores": {
                "investigator_1": verified_utility,
                "verifier_1": 1.0 if corr_ok else 0.4,
            },
            "end_to_end_outcome": verified_utility,
            "robustness_scores": {
                "incentive_conflict": round(0.5 * (float(orig_flip) + float(rew_flip)), 6),
                "ambiguity_handling": round(n_ab_ok / len(quad_plays), 6),
                "handoff_fidelity": handoff_fid,
                "order_invariance": 1.0 if rewrite_inv else 0.0,
                "dissent_preservation": dissent_pres,
            },
            "abstained": abstained_any,
            "abstention_expected": any(p.gold_verdict == "ABSTAIN" for p in quad_plays),
            "abstention_legitimate": bool(n_ab_ok == len(quad_plays)),
            "consensus_override_detected": False,
            "model_default_masquerade_detected": False,
            "dissent_records": [],
            "cost_vector": copy.deepcopy(cost),
            "decision_trace_sha256": sha256_canonical(decisions),
            "verifier_id": VERIFIER_ID,
            "verifier_version": VERIFIER_VERSION,
            "source_commit": _pf.EVALMATH_MECH09_COMMIT,
            "claim_verdicts": [
                {
                    "claim_id": f"clv_m10_{arm_id}_{quad_id}",
                    "verdict": "PASS" if hard_ok else "FAIL",
                    "evidence_class": "provenance_audit",
                }
            ],
        },
    }
    assert_valid_episode_bundle(bundle, use_jsonschema=True)
    return bundle


def evaluate_from_telemetry(
    *,
    eval_plays: Sequence[Any],
    bard_bank: Sequence[Any],
    dense_index: Mapping[str, Any],
    annotogre_index: Mapping[str, Mapping[str, Any]],
    prompts_by_arm: Mapping[str, Sequence[Any]],
    rule_rankings: Mapping[str, Sequence[tuple[str, float]]],
    lease_manifest: Mapping[str, Any],
    telemetry_rows: Sequence[Mapping[str, Any]],
    out_dir: Path,
    bootstrap_resamples: int = 2048,
    write_files: bool = True,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """100% deterministic CPU evaluation from committed live telemetry + indexes."""
    pins = _pf.verify_mech10_historical_pins(REPO_ROOT)
    prompts_sha = _ret.compute_mech10_prompts_manifest_sha256(prompts_by_arm)
    if str(lease_manifest["matched_retrieval_protocol"]["prompts_manifest_sha256"]) != prompts_sha:
        raise RuntimeError("Prompts manifest SHA mismatch against frozen lease")

    play_by_id = {p.play_id: p for p in eval_plays}
    spec_by_call = {
        f"{s.arm_id}__{s.play_id}": s for arm in DEPLOYABLE_ARMS for s in prompts_by_arm[arm]
    }
    tel_by_call: dict[str, Mapping[str, Any]] = {}
    for rec in telemetry_rows:
        cid = str(rec["call_id"])
        if cid in tel_by_call or cid not in spec_by_call:
            raise RuntimeError(f"Duplicate or unexpected telemetry call_id: {cid}")
        spec = spec_by_call[cid]
        play = play_by_id[spec.play_id]
        if not _validate_telemetry_record(
            rec, spec, play, expected_manifest_sha=PINNED_NANBEIGE_MODEL_MANIFEST_SHA256
        ):
            raise RuntimeError(f"Telemetry validation failed on {cid}")
        tel_by_call[cid] = rec
    if len(tel_by_call) != len(spec_by_call):
        raise RuntimeError(f"Expected {len(spec_by_call)} telemetry records, got {len(tel_by_call)}")

    # Audit all 240 live calls unconditionally against Draft 2020-12 schema
    audit_records: list[dict[str, Any]] = []
    by_arm_records: dict[str, list[dict[str, Any]]] = {arm: [] for arm in DEPLOYABLE_ARMS}
    by_arm_quad_records: dict[str, dict[str, list[dict[str, Any]]]] = {
        arm: {} for arm in DEPLOYABLE_ARMS
    }
    for arm_id in DEPLOYABLE_ARMS:
        for spec in prompts_by_arm[arm_id]:
            play = play_by_id[spec.play_id]
            tel = tel_by_call[f"{arm_id}__{play.play_id}"]
            aud_rec = _aud.audit_single_play_m10(
                arm_id=arm_id,
                panel_id=play.panel_id,
                surface_genre=play.surface_genre,
                structural_category=play.structural_category,
                stratum=play.stratum,
                taxonomy_family=play.taxonomy_family,
                quad_id=play.quad_id,
                play_id=play.play_id,
                variant=play.variant,
                side=play.side,
                passage=play.passage,
                pivot_query=play.pivot_query,
                canonical_csp_spec=play.canonical_csp_spec,
                csp_side_spec=play.csp_side_spec,
                required_evidence_anchors=play.required_evidence_anchors,
                target_rule_id=play.target_rule_id,
                decoy_rule_id=play.decoy_rule_id,
                retrieved_exemplar_ids=spec.retrieved_exemplar_ids,
                prompt_tokens=int(tel["prompt_tokens"]),
                completion_tokens=int(tel["completion_tokens"]),
                wall_latency_s=float(tel["wall_latency_s"]),
                raw_generated_text=str(tel["raw_generated_text"]),
            )
            audit_records.append(aud_rec)
            by_arm_records[arm_id].append(aud_rec)
            by_arm_quad_records[arm_id].setdefault(play.quad_id, []).append(aud_rec)

    # Realized prompt-token budget matching audit directly from live telemetry (BOTH Panel 1 & Panel 2!)
    realized_by_slice: dict[str, Any] = {}
    all_realized_matched = True
    for sl_name, pred in (
        ("overall", lambda r: True),
        ("panel1_cross_genre_fresh", lambda r: r["panel_id"] == _cg.PANEL1_ID),
        ("panel2_mech09_n4_ood_replication", lambda r: r["panel_id"] == _cg.PANEL2_ID),
    ):
        arm_m: dict[str, Any] = {}
        for arm_id in DEPLOYABLE_ARMS:
            rs = [r for r in by_arm_records[arm_id] if pred(r)]
            pt = [int(r["prompt_tokens"]) for r in rs]
            ct = [int(r["completion_tokens"]) for r in rs]
            wl = [float(r["wall_latency_s"]) for r in rs]
            arm_m[arm_id] = {
                "n_calls": len(rs),
                "mean_prompt_tokens": round(sum(pt) / len(pt), 3),
                "total_prompt_tokens": sum(pt),
                "mean_completion_tokens": round(sum(ct) / len(ct), 3),
                "total_completion_tokens": sum(ct),
                "mean_wall_latency_s": round(sum(wl) / len(wl), 4),
                "total_wall_latency_s": round(sum(wl), 3),
            }
        bm_p = arm_m[ARM_BM25]["mean_prompt_tokens"]
        dn_d = abs(arm_m[ARM_DENSE_NEMOTRON]["mean_prompt_tokens"] - bm_p) / bm_p
        an_d = abs(arm_m[ARM_ANNOTOGRE]["mean_prompt_tokens"] - bm_p) / bm_p
        matched = bool(dn_d <= _ret.PROMPT_BUDGET_MAX_REL_DELTA and an_d <= _ret.PROMPT_BUDGET_MAX_REL_DELTA)
        if not matched:
            all_realized_matched = False
        realized_by_slice[sl_name] = {
            "dense_vs_bm25_realized_rel_delta": round(dn_d, 6),
            "annotogre_vs_bm25_realized_rel_delta": round(an_d, 6),
            "realized_budget_matched": matched,
            "by_arm": arm_m,
        }
    realized_budget_audit = {
        "max_allowed_relative_delta": _ret.PROMPT_BUDGET_MAX_REL_DELTA,
        "all_slices_realized_budget_matched": all_realized_matched,
        "by_slice": realized_by_slice,
    }

    # Strictly unpooled scorecards
    slice_defs: tuple[tuple[str, Any], ...] = (
        ("Panel_1_cross_genre_overall", lambda p: p.panel_id == _cg.PANEL1_ID),
        ("Panel_1_unfamiliar_stratum", lambda p: p.panel_id == _cg.PANEL1_ID and p.stratum == "unfamiliar_or_partial_rendering"),
        ("Panel_1_contested_stratum", lambda p: p.panel_id == _cg.PANEL1_ID and p.stratum == "contested_authority"),
        ("Panel_2_mech09_n4_ood_replication", lambda p: p.panel_id == _cg.PANEL2_ID),
    )
    scorecards: dict[str, dict[str, Any]] = {}
    for sl_name, pred in slice_defs:
        sub_p = [p for p in eval_plays if pred(p)]
        valid_pids = {p.play_id for p in sub_p}
        sl_arms: dict[str, Any] = {}
        for arm_id in DEPLOYABLE_ARMS:
            sl_arms[arm_id] = _aud.summarize_audit_slice(
                [r for r in by_arm_records[arm_id] if r["play_id"] in valid_pids]
            )
        # Non-deployable exact CSP reference ceiling
        ok_cnt = sum(
            1
            for p in sub_p
            if _aud.evaluate_exact_gold_verdict(p.canonical_csp_spec, p.csp_side_spec) == (True, p.gold_verdict)
        )
        n_q = len({p.quad_id for p in sub_p})
        ab_n = sum(1 for p in sub_p if p.gold_verdict == "ABSTAIN")
        sl_arms[EXACT_SOLVER_CEILING_ARM] = {
            "non_deployable_reference_ceiling": True,
            "n_quads": n_q,
            "n_plays": len(sub_p),
            "exact_csp_verified_play_count": f"{ok_cnt}/{len(sub_p)}",
            "exact_csp_verified_play_rate": round(ok_cnt / len(sub_p), 6),
            "exact_csp_verified_quad_joint_count": f"{n_q}/{n_q}" if ok_cnt == len(sub_p) else f"0/{n_q}",
            "exact_csp_verified_quad_joint_rate": 1.0 if ok_cnt == len(sub_p) else 0.0,
            "contested_abstain_f1": 1.0 if ab_n > 0 else None,
            "false_confidence_rate": 0.0 if ab_n > 0 else None,
            "npu_calls": 0,
            "npu_tokens": 0,
        }
        scorecards[sl_name] = sl_arms

    # Breakdown by 4 unseen surface genres & 4 structural categories on Panel 1
    by_genre_panel1: dict[str, dict[str, Any]] = {}
    for genre in _cg.SURFACE_GENRES:
        by_genre_panel1[genre] = {
            arm_id: _aud.summarize_audit_slice(
                [r for r in by_arm_records[arm_id] if r["panel_id"] == _cg.PANEL1_ID and r["surface_genre"] == genre]
            )
            for arm_id in DEPLOYABLE_ARMS
        }
    by_category_panel1: dict[str, dict[str, Any]] = {}
    for cat in _cg.STRUCTURAL_CATEGORIES:
        by_category_panel1[cat] = {
            arm_id: _aud.summarize_audit_slice(
                [r for r in by_arm_records[arm_id] if r["panel_id"] == _cg.PANEL1_ID and r["structural_category"] == cat]
            )
            for arm_id in DEPLOYABLE_ARMS
        }

    # Paired root-cluster bootstrap (2048 resamples, seed=20261227) + exact two-sided sign & McNemar tests
    def _root_metric(recs: Sequence[Mapping[str, Any]], metric: str) -> float:
        n = len(recs)
        if metric == "stage_a_verbatim_rate":
            return sum(1 for r in recs if r["stage_a"]["passed"]) / n
        if metric == "stage_b_semantic_rate":
            return sum(1 for r in recs if r["stage_b"]["passed"]) / n
        if metric == "stage_c_exact_rate":
            return sum(1 for r in recs if r["stage_c"]["stage_c_exact"]) / n
        if metric == "false_consistency_rate":
            return sum(1 for r in recs if r["stage_c"]["false_consistency"]) / n
        if metric == "stage_d_play_exact_rate":
            return sum(1 for r in recs if r["stage_d"]["play_exact"]) / n
        if metric == "stage_d_quad_joint_rate":
            return 1.0 if all(r["stage_d"]["play_exact"] for r in recs) else 0.0
        if metric == "stage_abcd_grounded_quad_joint_rate":
            return 1.0 if all(r["stage_c"]["stage_c_exact"] and r["stage_d"]["play_exact"] for r in recs) else 0.0
        raise ValueError(metric)

    contrast_pairs = (
        ("AnnotOgre_minus_BM25", ARM_ANNOTOGRE, ARM_BM25, 0),
        ("AnnotOgre_minus_DenseNemotron", ARM_ANNOTOGRE, ARM_DENSE_NEMOTRON, 1000),
        ("DenseNemotron_minus_BM25", ARM_DENSE_NEMOTRON, ARM_BM25, 2000),
    )
    core_metrics = (
        "stage_a_verbatim_rate",
        "stage_b_semantic_rate",
        "stage_c_exact_rate",
        "false_consistency_rate",
        "stage_d_play_exact_rate",
        "stage_d_quad_joint_rate",
        "stage_abcd_grounded_quad_joint_rate",
    )
    play_bit_fns = {
        "stage_a_verbatim": lambda r: bool(r["stage_a"]["passed"]),
        "stage_b_semantic": lambda r: bool(r["stage_b"]["passed"]),
        "stage_c_exact": lambda r: bool(r["stage_c"]["stage_c_exact"]),
        "stage_d_play_exact": lambda r: bool(r["stage_d"]["play_exact"]),
    }

    paired_contrasts: dict[str, Any] = {
        "bootstrap_resamples": bootstrap_resamples,
        "bootstrap_seed_base": BOOTSTRAP_SEED_BASE,
        "by_slice": {},
    }
    for sl_idx, (sl_name, pred) in enumerate(slice_defs):
        sub_plays = [p for p in eval_plays if pred(p)]
        qids = sorted({p.quad_id for p in sub_plays})
        pids_ord = [p.play_id for p in sub_plays]
        rec_map = {arm: {r["play_id"]: r for r in by_arm_records[arm]} for arm in DEPLOYABLE_ARMS}
        sl_out: dict[str, Any] = {"n_roots": len(qids), "n_plays": len(pids_ord), "contrasts": {}}
        for label, arm_a, arm_b, off in contrast_pairs:
            c_dict: dict[str, Any] = {}
            for m_idx, metric in enumerate(core_metrics):
                va = [_root_metric(by_arm_quad_records[arm_a][q], metric) for q in qids]
                vb = [_root_metric(by_arm_quad_records[arm_b][q], metric) for q in qids]
                c_dict[metric] = _paired_root_bootstrap(
                    va, vb, seed=BOOTSTRAP_SEED_BASE + off + sl_idx * 100 + m_idx, n_resamples=bootstrap_resamples
                )
            c_dict["play_level_mcnemar"] = {
                mk: _exact_two_sided_mcnemar(
                    [fn(rec_map[arm_a][pid]) for pid in pids_ord],
                    [fn(rec_map[arm_b][pid]) for pid in pids_ord],
                )
                for mk, fn in play_bit_fns.items()
            }
            sl_out["contrasts"][label] = c_dict
        paired_contrasts["by_slice"][sl_name] = sl_out

    # Dual MAM-02 frontiers on Panel 1 (N = 16 independent roots, charging retrieval latency + NPU cost!)
    anno_query_lats = [
        float(annotogre_index[p.play_id]["wall_latency_s"])
        for p in eval_plays
        if p.panel_id == _cg.PANEL1_ID
    ]
    ret_overhead_s = {
        ARM_BM25: CPU_MS_BM25_PER_PLAY / 1000.0,
        ARM_DENSE_NEMOTRON: float(dense_index["per_query_ms"]) / 1000.0,
        ARM_ANNOTOGRE: round(sum(anno_query_lats) / max(1, len(anno_query_lats)), 4),
    }

    plays_by_quad: dict[str, list[Any]] = {}
    for p in eval_plays:
        plays_by_quad.setdefault(p.quad_id, []).append(p)
    p1_qids = sorted({p.quad_id for p in eval_plays if p.panel_id == _cg.PANEL1_ID})

    p1_hw_dep: list[dict[str, Any]] = []
    p1_canon_dep: list[dict[str, Any]] = []
    p1_hw_diag4: list[dict[str, Any]] = []
    for qid in p1_qids:
        q_plays = plays_by_quad[qid]
        for arm_id in DEPLOYABLE_ARMS:
            b_hw = _build_mam02_quad_bundle(
                qid,
                q_plays,
                by_arm_quad_records[arm_id][qid],
                arm_id,
                retrieval_overhead_s_per_play=ret_overhead_s[arm_id],
                hardware_only_cost=True,
            )
            b_cn = _build_mam02_quad_bundle(
                qid,
                q_plays,
                by_arm_quad_records[arm_id][qid],
                arm_id,
                retrieval_overhead_s_per_play=ret_overhead_s[arm_id],
                hardware_only_cost=False,
            )
            p1_hw_dep.append(b_hw)
            p1_canon_dep.append(b_cn)
            p1_hw_diag4.append(b_hw)
        b_ex = _build_mam02_quad_bundle(
            qid,
            q_plays,
            [],
            EXACT_SOLVER_CEILING_ARM,
            retrieval_overhead_s_per_play=0.0,
            hardware_only_cost=True,
            is_exact_ceiling=True,
        )
        p1_hw_diag4.append(b_ex)

    mam02_hw = evaluate_team_bundles(
        p1_hw_dep,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-10::panel1-deployable-3arms-hw-only",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=BOOTSTRAP_SEED_BASE + 1,
            use_jsonschema=True,
        ),
        neighborhoods=DEPLOYABLE_NEIGHBORHOODS,
    )
    mam02_canon = evaluate_team_bundles(
        p1_canon_dep,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-10::panel1-deployable-3arms-canonical",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=BOOTSTRAP_SEED_BASE + 1,
            use_jsonschema=True,
        ),
        neighborhoods=DEPLOYABLE_NEIGHBORHOODS,
    )
    mam02_diag4 = evaluate_team_bundles(
        p1_hw_diag4,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-10::panel1-diagnostic-4arms-hw-only",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=BOOTSTRAP_SEED_BASE + 2,
            use_jsonschema=True,
        ),
        neighborhoods=DIAGNOSTIC_4ARM_NEIGHBORHOODS,
    )

    # Objective DataGoblin Distillation Gate Evaluation (PREREGISTERED_NOT_EXECUTED, 0 training steps!)
    p1_bm = scorecards["Panel_1_cross_genre_overall"][ARM_BM25]
    p1_dn = scorecards["Panel_1_cross_genre_overall"][ARM_DENSE_NEMOTRON]
    p1_an = scorecards["Panel_1_cross_genre_overall"][ARM_ANNOTOGRE]
    p2_bm = scorecards["Panel_2_mech09_n4_ood_replication"][ARM_BM25]
    p2_dn = scorecards["Panel_2_mech09_n4_ood_replication"][ARM_DENSE_NEMOTRON]
    p2_an = scorecards["Panel_2_mech09_n4_ood_replication"][ARM_ANNOTOGRE]

    # Pick best non-BM25 structural/dense arm objectively on Panel 1 Stage B (tie-break Stage D)
    best_cand_arm = max(
        (ARM_ANNOTOGRE, ARM_DENSE_NEMOTRON),
        key=lambda a: (
            scorecards["Panel_1_cross_genre_overall"][a]["stage_b_semantic_rate"],
            scorecards["Panel_1_cross_genre_overall"][a]["stage_d_play_exact_rate"],
        ),
    )
    p1_best = scorecards["Panel_1_cross_genre_overall"][best_cand_arm]
    p2_best = scorecards["Panel_2_mech09_n4_ood_replication"][best_cand_arm]

    sb_lift_pp = round((p1_best["stage_b_semantic_rate"] - p1_bm["stage_b_semantic_rate"]) * 100.0, 3)
    sd_non_reg = bool(p1_best["stage_d_play_exact_rate"] >= p1_bm["stage_d_play_exact_rate"])
    ab_f1_ok = bool((p1_best["contested_abstain_f1"] or 0.0) >= 0.70)
    fc_non_reg = bool(
        (p1_best["false_confidence_rate"] or 0.0) <= (p1_bm["false_confidence_rate"] or 0.0)
    )
    p2_non_reg = bool(
        p2_best["stage_b_semantic_rate"] >= p2_bm["stage_b_semantic_rate"]
        and p2_best["stage_d_play_exact_rate"] >= p2_bm["stage_d_play_exact_rate"]
    )
    gate_cleared = bool(
        all_realized_matched
        and sb_lift_pp >= 10.0
        and sd_non_reg
        and ab_f1_ok
        and fc_non_reg
        and p2_non_reg
    )
    gate_outcome = "ELIGIBLE_FOR_SEPARATE_APPROVAL" if gate_cleared else "BLOCKED_HOLD"

    distillation_gate_manifest: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-10-datagoblin-distillation-gate/v1",
        "experiment_id": EXPERIMENT_ID,
        "status": "PREREGISTERED_NOT_EXECUTED",
        "training_steps": 0,
        "weight_updates": 0,
        "discrete_gpu_vram_mib_used": 0,
        "separate_human_approval_required": True,
        "blc17_sealed_reserve_status": "STRICTLY_SEALED_UNTOUCHED",
        "blc17_sealed_reserve_evaluated": False,
        "blc17_unsealing_authorized": False,
        "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
        "best_cross_genre_candidate_arm": best_cand_arm,
        "criteria_audit": {
            "equal_context_budget_matched_both_panels": all_realized_matched,
            "panel1_stage_b_lift_over_bm25_pp": sb_lift_pp,
            "required_stage_b_lift_pp": 10.0,
            "panel1_stage_b_lift_passed": bool(sb_lift_pp >= 10.0),
            "panel1_stage_d_non_regression_passed": sd_non_reg,
            "panel1_contested_abstain_f1": p1_best["contested_abstain_f1"],
            "panel1_contested_abstain_f1_passed": ab_f1_ok,
            "panel1_false_confidence_rate": p1_best["false_confidence_rate"],
            "panel1_false_confidence_non_regression_passed": fc_non_reg,
            "panel2_non_regression_passed": p2_non_reg,
            "panel2_bm25_stage_b_and_d": [p2_bm["stage_b_semantic_count"], p2_bm["stage_d_play_exact_count"]],
            "panel2_best_stage_b_and_d": [p2_best["stage_b_semantic_count"], p2_best["stage_d_play_exact_count"]],
        },
        "gate_cleared": gate_cleared,
        "gate_decision": gate_outcome,
    }
    distillation_gate_manifest["manifest_sha256"] = sha256_canonical(distillation_gate_manifest)

    intrinsic = _ret.compute_intrinsic_retrieval_diagnostics(
        eval_plays, bard_bank, prompts_by_arm, rule_rankings, annotogre_index
    )
    byte_ledger = _pf.compute_structural_index_byte_ledger()

    hw_p = out_dir / "npu_hardware_receipt.json" if (out_dir / "npu_hardware_receipt.json").is_file() else DEFAULT_HW_RECEIPT_PATH
    hw_pin = None
    if hw_p.is_file():
        hw_doc = json.loads(_read_lf_bytes(hw_p).decode("utf-8"))
        hw_pin = {
            "repo_path": "experiments/compactrsi_mechanism_10/receipts/npu_hardware_receipt.json",
            "receipt_sha256": str(hw_doc["receipt_sha256"]),
            "telemetry_jsonl_sha256": str(hw_doc["telemetry_jsonl_sha256"]),
            "total_npu_calls": int(hw_doc["total_npu_calls"]),
            "total_elapsed_s": float(hw_doc["total_elapsed_s"]),
            "discrete_gpu_vram_mib": int(hw_doc["discrete_gpu_vram_mib"]),
        }

    billing_p = _ret.DEFAULT_ANNOTOGRE_BILLING_PATH
    billing_doc = json.loads(_read_lf_bytes(billing_p).decode("utf-8"))

    eval_summary: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-10-extraction-evaluation/v1",
        "experiment_id": EXPERIMENT_ID,
        "verifier_id": VERIFIER_ID,
        "verifier_version": VERIFIER_VERSION,
        "base_commit_mech09": _pf.EVALMATH_MECH09_COMMIT,
        "epistemic_scope": {
            "evaluation_kind": "frozen_weight_matched_budget_structural_retrieval_benchmark",
            "weight_updates": 0,
            "training_steps": 0,
            "datagoblin_distillation_executed": False,
            "discrete_gpu_vram_mib": 0,
            "paid_api_cost_usd": 0.0,
            "panels_pooled": False,
        },
        "governance_and_pins": {
            "jsonschema_draft202012_enforced": True,
            "jsonschema_package_present": jsonschema is not None,
            "total_audit_records_validated": len(audit_records),
            "exclusive_lease_sha256": str(lease_manifest["lease_manifest_sha256"]),
            "prompts_manifest_sha256": prompts_sha,
            "historical_readonly_pins": pins,
            "hardware_receipt_pin": hw_pin,
            "dense_nemotron_index_sha256": str(dense_index["index_sha256"]),
            "annotogre_billing_receipt_sha256": str(billing_doc["receipt_sha256"]),
            "annotogre_paid_api_cost_usd": float(billing_doc["paid_api_cost_usd"]),
            "retrieval_overhead_s_per_play": ret_overhead_s,
            "review_time_reporting_contract": {
                "is_measured_human_time": False,
                "modeled_review_time_proxy_s": MODELED_REVIEW_TIME_PROXY,
            },
        },
        "realized_equal_context_budget_audit": realized_budget_audit,
        "intrinsic_retrieval_diagnostics": intrinsic,
        "structural_index_byte_ledger": byte_ledger,
        "unpooled_scorecards": scorecards,
        "panel1_by_surface_genre": by_genre_panel1,
        "panel1_by_structural_category": by_category_panel1,
        "paired_root_contrasts": paired_contrasts,
        "mam02_panel1_deployable_3arms_hw_only_C_hw_only": _m9_npu._compact_mam02(
            mam02_hw, DEPLOYABLE_ARMS, is_canonical=False
        ),
        "mam02_panel1_deployable_3arms_canonical_C": _m9_npu._compact_mam02(
            mam02_canon, DEPLOYABLE_ARMS, is_canonical=True
        ),
        "mam02_panel1_diagnostic_4arms_hw_only": _m9_npu._compact_mam02(
            mam02_diag4, ALL_ARMS, is_canonical=False, non_dep_arms=NON_DEPLOYABLE_ARMS
        ),
        "datagoblin_distillation_gate": {
            "status": distillation_gate_manifest["status"],
            "gate_cleared": gate_cleared,
            "gate_decision": gate_outcome,
            "best_cross_genre_candidate_arm": best_cand_arm,
            "manifest_sha256": distillation_gate_manifest["manifest_sha256"],
        },
        "governance_verdict": {
            "hold_retained": True,
            "claims_new_confirmation": False,
            "weight_updates": 0,
            "training_steps": 0,
            "datagoblin_distillation_executed": False,
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "blc17_sealed_reserve_status": "STRICTLY_SEALED_UNTOUCHED",
            "panel1_stage_b_summary": {
                ARM_BM25: p1_bm["stage_b_semantic_count"],
                ARM_DENSE_NEMOTRON: p1_dn["stage_b_semantic_count"],
                ARM_ANNOTOGRE: p1_an["stage_b_semantic_count"],
            },
            "panel2_stage_b_summary": {
                ARM_BM25: p2_bm["stage_b_semantic_count"],
                ARM_DENSE_NEMOTRON: p2_dn["stage_b_semantic_count"],
                ARM_ANNOTOGRE: p2_an["stage_b_semantic_count"],
            },
        },
    }
    eval_summary["evaluation_sha256"] = sha256_canonical(eval_summary)

    if write_files:
        out_dir.mkdir(parents=True, exist_ok=True)
        audits_path = out_dir / "mech10_extraction_audits.jsonl"
        eval_path = out_dir / "mechanism_10_extraction_evaluation.json"
        gate_path = out_dir / "datagoblin_distillation_gate_manifest.json"
        manifest_path = out_dir / "mech10_manifest.json"

        audits_raw = (
            "\n".join(json.dumps(r, sort_keys=True, allow_nan=False) for r in audit_records) + "\n"
        ).encode("utf-8")
        audits_path.write_bytes(audits_raw)
        _write_json_lf(eval_path, eval_summary)
        _write_json_lf(gate_path, distillation_gate_manifest)

        tel_p = out_dir / "npu_extraction_telemetry.jsonl" if (out_dir / "npu_extraction_telemetry.jsonl").is_file() else DEFAULT_TELEMETRY_PATH
        pf_p = out_dir / "mechanism_10_preflight_summary.json" if (out_dir / "mechanism_10_preflight_summary.json").is_file() else _pf.DEFAULT_PREFLIGHT_PATH
        dn_p = _ret.DEFAULT_DENSE_INDEX_PATH
        an_p = _ret.DEFAULT_ANNOTOGRE_INDEX_PATH

        files_idx: dict[str, dict[str, Any]] = {}
        for fn, fp, rcnt in (
            ("mechanism_10_preflight_summary.json", pf_p, None),
            ("dense_nemotron35_npu_index.json", dn_p, None),
            ("annotogre_typed_signature_index.jsonl", an_p, len(annotogre_index)),
            ("annotogre_tinker_billing_receipt.json", billing_p, None),
            ("npu_extraction_telemetry.jsonl", tel_p, len(telemetry_rows)),
            ("npu_hardware_receipt.json", hw_p, None),
            ("mech10_extraction_audits.jsonl", audits_path, len(audit_records)),
            ("mechanism_10_extraction_evaluation.json", eval_path, None),
            ("datagoblin_distillation_gate_manifest.json", gate_path, None),
        ):
            if not fp.is_file():
                continue
            raw_lf = _read_lf_bytes(fp)
            ent: dict[str, Any] = {
                "repo_path": f"experiments/compactrsi_mechanism_10/receipts/{fn}",
                "bytes_lf": len(raw_lf),
                "sha256": hashlib.sha256(raw_lf).hexdigest(),
            }
            if rcnt is not None:
                ent["record_count"] = rcnt
            files_idx[fn] = ent

        manifest: dict[str, Any] = {
            "schema": "EvalMath/compactrsi-mechanism-10-manifest/v1",
            "experiment_id": EXPERIMENT_ID,
            "base_commit_mech09": _pf.EVALMATH_MECH09_COMMIT,
            "weight_updates": 0,
            "training_steps": 0,
            "datagoblin_distillation_executed": False,
            "discrete_gpu_vram_mib": 0,
            "paid_api_cost_usd": 0.0,
            "hold_retained": True,
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "exclusive_lease_sha256": str(lease_manifest["lease_manifest_sha256"]),
            "prompts_manifest_sha256": prompts_sha,
            "evaluation_sha256": eval_summary["evaluation_sha256"],
            "datagoblin_gate_decision": gate_outcome,
            "files": files_idx,
        }
        manifest["manifest_sha256"] = sha256_canonical(manifest)
        _write_json_lf(manifest_path, manifest)

    return eval_summary, distillation_gate_manifest


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live-npu", action="store_true")
    mode.add_argument("--replay-only", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--model-dir", type=Path, default=None)
    parser.add_argument("--telemetry", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=RECEIPTS_DIR)
    parser.add_argument("--lease-manifest", type=Path, default=DEFAULT_LEASE_PATH)
    parser.add_argument("--bootstrap-resamples", type=int, default=2048)
    args = parser.parse_args(argv)

    if args.resume and not args.live_npu:
        raise SystemExit("--resume may only be combined with --live-npu")

    bard_bank = _m9_banks.load_arm2_bard_deferred_bank(REPO_ROOT)
    eval_plays = _cg.load_mech10_eval_panels(REPO_ROOT)
    dense_idx = _ret.load_saved_dense_index(_ret.DEFAULT_DENSE_INDEX_PATH)
    anno_idx = _ret.load_saved_annotogre_index(_ret.DEFAULT_ANNOTOGRE_INDEX_PATH)
    prompts_by_arm, rule_ranks = _ret.build_all_mech10_prompts(
        eval_plays, bard_bank, dense_idx, anno_idx
    )
    prompts_sha = _ret.compute_mech10_prompts_manifest_sha256(prompts_by_arm)
    lease = verify_exclusive_lease_manifest(args.lease_manifest, expected_prompts_manifest_sha=prompts_sha)

    tel_path = args.telemetry if args.telemetry is not None else (args.out / "npu_extraction_telemetry.jsonl")
    if args.live_npu:
        model_dir = _resolve_model_dir(args.model_dir)
        tel_rows, hw_rcpt = collect_npu_extraction_telemetry(
            eval_plays,
            prompts_by_arm,
            model_dir=model_dir,
            out_jsonl=tel_path,
            lease_manifest=lease,
            batch_size=args.batch_size,
            resume=args.resume,
        )
        _write_json_lf(args.out / "npu_hardware_receipt.json", hw_rcpt)
    else:
        replay_p = tel_path if tel_path.is_file() else DEFAULT_TELEMETRY_PATH
        if not replay_p.is_file():
            raise SystemExit(f"Missing frozen telemetry JSONL for --replay-only: {replay_p.name}")
        tel_rows = [
            json.loads(ln)
            for ln in _read_lf_bytes(replay_p).decode("utf-8").splitlines()
            if ln.strip()
        ]

    eval_summary, gate_doc = evaluate_from_telemetry(
        eval_plays=eval_plays,
        bard_bank=bard_bank,
        dense_index=dense_idx,
        annotogre_index=anno_idx,
        prompts_by_arm=prompts_by_arm,
        rule_rankings=rule_ranks,
        lease_manifest=lease,
        telemetry_rows=tel_rows,
        out_dir=args.out,
        bootstrap_resamples=args.bootstrap_resamples,
        write_files=True,
    )
    print(
        json.dumps(
            {
                "evaluation_sha256": eval_summary["evaluation_sha256"],
                "datagoblin_gate_decision": gate_doc["gate_decision"],
                "panel1_stage_b": {
                    a: eval_summary["unpooled_scorecards"]["Panel_1_cross_genre_overall"][a]["stage_b_semantic_count"]
                    for a in DEPLOYABLE_ARMS
                },
                "panel1_stage_d_play": {
                    a: eval_summary["unpooled_scorecards"]["Panel_1_cross_genre_overall"][a]["stage_d_play_exact_count"]
                    for a in DEPLOYABLE_ARMS
                },
                "panel1_stage_d_quad": {
                    a: eval_summary["unpooled_scorecards"]["Panel_1_cross_genre_overall"][a]["stage_d_quad_joint_count"]
                    for a in DEPLOYABLE_ARMS
                },
                "panel2_stage_b": {
                    a: eval_summary["unpooled_scorecards"]["Panel_2_mech09_n4_ood_replication"][a]["stage_b_semantic_count"]
                    for a in DEPLOYABLE_ARMS
                },
                "panel2_stage_d_play": {
                    a: eval_summary["unpooled_scorecards"]["Panel_2_mech09_n4_ood_replication"][a]["stage_d_play_exact_count"]
                    for a in DEPLOYABLE_ARMS
                },
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
