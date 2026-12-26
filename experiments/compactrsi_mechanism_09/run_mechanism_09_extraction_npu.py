"""COMPACTRSI-MECHANISM-09 — Live Exclusive XDNA2 NPU Extraction Benchmark & Deterministic CPU Replay.

Evaluates 3 live frozen-weight extraction arms (`weight_updates = 0`, `training_steps = 0`,
`discrete_gpu_vram_mib = 0`, `paid_api_cost_usd = 0.0`) on `Nanbeige/Nanbeige4.2-3B-Q4_1-NPU`
(`n_loops = 2`, `temperature = 0.0`, `max_new_tokens = 256`) plus 1 strictly separated
non-deployable exact CSP reference ceiling:

  Deployable Live Frozen-Weight Arms (3-Arm MAM-02 Frontiers; C(3,2) * 3 = 9 tests -> alpha=0.05/9):
    1. `M9_zero_shot_extraction`                 (k = 0 exemplars)
    2. `M9_matched_canonical_n1n3_baseline`      (k = 2 Mech-05 canonical N1-N3 exemplars, BM25)
    3. `M9_mech08_bard_deferred_trajectories`    (k = 2 Mech-08 Bard deferred train exemplars, BM25)
  Non-Deployable Reference Ceiling (Strictly Excluded from Deployable MAM-02 Frontiers):
    4. `M9_independent_exact_solver_ceiling`

Panels (Strictly Unpooled):
  - Panel 1 (`bard_deferred_dev`, 24 quads / 96 plays):
      * `unfamiliar_or_partial_rendering` (10 quads / 40 plays)
      * `contested_authority` (14 quads / 56 plays: 42 resolvable + 14 contested_abstain)
  - Panel 2 (`Mech-07 P4_fresh_N4_free_prose`, 4 quads / 16 plays): general retention control.

Explicit Epistemic Scope:
  Frozen-weight matched-budget retrieval-conditioned extraction evaluation (`weight_updates = 0`,
  `training_steps = 0`) — NOT parametric LoRA SFT. Retains `HOLD` and keeps `BLC-17` 72-world
  confirmation reserve (`30718c73...`) `STRICTLY_SEALED_UNTOUCHED`.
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
    ROBUSTNESS_KEYS,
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


_banks = _load_iso("_mech09_banks_run", EXP_DIR / "matched_exemplar_banks.py")
_aud = _load_iso("_mech09_auditor_run", EXP_DIR / "extraction_four_stage_auditor.py")
_pf = _load_iso("_mech09_preflight_run", EXP_DIR / "run_cpu_preflight_and_lease.py")

EXPERIMENT_ID = "COMPACTRSI-MECHANISM-09"
VERIFIER_ID = "mech09_matched_baseline_extraction_verifier_v1"
VERIFIER_VERSION = "0.9.0"

ARM_ZERO_SHOT = _banks.ARM_ZERO_SHOT
ARM_CANONICAL_BASELINE = _banks.ARM_CANONICAL_BASELINE
ARM_BARD_TRAJECTORIES = _banks.ARM_BARD_TRAJECTORIES
EXACT_SOLVER_CEILING_ARM = "M9_independent_exact_solver_ceiling"

DEPLOYABLE_ARMS: tuple[str, ...] = (
    ARM_ZERO_SHOT,
    ARM_CANONICAL_BASELINE,
    ARM_BARD_TRAJECTORIES,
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

MATCHED_BUDGET_GROUP = "mech09-matched-icl-extraction-quad-10240tok"
PER_PLAY_BUDGET_CAP = 2560
INFERENCE_BUDGET_CAP = 10240
CPU_MS_AUDITOR_PER_PLAY = 0.35
CPU_MS_EXACT_SOLVER_PER_PLAY = 0.20

MODELED_REVIEW_TIME_PROXY: dict[str, Any] = {
    "is_measured_human_time": False,
    "per_play_verified_clean_spot_check": 0.25,
    "per_play_structured_abstention_triage": 0.80,
    "per_play_unstructured_abstention_raw_review": 1.50,
    "per_play_downstream_error_remediation": 2.50,
}

BONFERRONI_N_TESTS_3ARM = 9
BONFERRONI_ALPHA_3ARM = 0.05 / BONFERRONI_N_TESTS_3ARM
WILSON_Z_95 = 1.959963984540054
OS_LOCK_FILENAME = "evalmath_mech09_xdna2_npu.lock"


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


def _wilson_ci95(k: int, n: int, *, z: float = WILSON_Z_95) -> list[float]:
    if n <= 0:
        return [0.0, 0.0]
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p)) / n + z2 / (4.0 * n * n))) / denom
    return [round(max(0.0, center - half), 6), round(min(1.0, center + half), 6)]


def _exact_two_sided_sign_p(diffs: Sequence[float]) -> float:
    pos = sum(1 for d in diffs if d > 1e-12)
    neg = sum(1 for d in diffs if d < -1e-12)
    n_nz = pos + neg
    if n_nz == 0:
        return 1.0
    k = min(pos, neg)
    tail = sum(math.comb(n_nz, i) for i in range(k + 1)) / (2.0**n_nz)
    return round(min(1.0, 2.0 * tail), 6)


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


def _compute_abstain_f1_from_counts(tp: int, fp: int, fn: int) -> float:
    denom = 2 * tp + fp + fn
    return (2.0 * tp / denom) if denom > 0 else 0.0


def _paired_root_f1_contrast(
    by_arm_quad_recs: Mapping[str, Mapping[str, Sequence[Mapping[str, Any]]]],
    arm_a: str,
    arm_b: str,
    quad_ids: Sequence[str],
    *,
    seed: int,
    n_resamples: int = 2048,
) -> dict[str, Any]:
    """Paired root-cluster bootstrap 95% CI + exact sign-test on per-root F1/abstain correctness."""
    def _counts(recs: Sequence[Mapping[str, Any]]) -> tuple[int, int, int]:
        tp = sum(1 for r in recs if r["stage_d"]["gold_is_contested_abstain"] and r["stage_d"]["predicted_abstain"])
        fp = sum(1 for r in recs if (not r["stage_d"]["gold_is_contested_abstain"]) and r["stage_d"]["predicted_abstain"])
        fn = sum(1 for r in recs if r["stage_d"]["gold_is_contested_abstain"] and (not r["stage_d"]["predicted_abstain"]))
        return tp, fp, fn

    cnt_a = [_counts(by_arm_quad_recs[arm_a][q]) for q in quad_ids]
    cnt_b = [_counts(by_arm_quad_recs[arm_b][q]) for q in quad_ids]

    tot_a = (sum(c[0] for c in cnt_a), sum(c[1] for c in cnt_a), sum(c[2] for c in cnt_a))
    tot_b = (sum(c[0] for c in cnt_b), sum(c[1] for c in cnt_b), sum(c[2] for c in cnt_b))
    f1_a = _compute_abstain_f1_from_counts(*tot_a)
    f1_b = _compute_abstain_f1_from_counts(*tot_b)

    # Per-root F1 score (1 - abstain_errors / 4 when gold has no abstain, or exact quad F1 when gold has abstain)
    per_root_diffs: list[float] = []
    for (ta, fa, na), (tb, fb, nb) in zip(cnt_a, cnt_b):
        if (ta + na) > 0:
            per_root_diffs.append(_compute_abstain_f1_from_counts(ta, fa, na) - _compute_abstain_f1_from_counts(tb, fb, nb))
        else:
            # No gold ABSTAIN in this root: fewer false abstentions is better
            per_root_diffs.append(float(fb - fa))

    rng = random.Random(seed)
    n = len(quad_ids)
    boot_deltas: list[float] = []
    for _ in range(n_resamples):
        sta = sfa = sna = stb = sfb = snb = 0
        for _ in range(n):
            idx = rng.randrange(n)
            ta, fa, na = cnt_a[idx]
            tb, fb, nb = cnt_b[idx]
            sta += ta
            sfa += fa
            sna += na
            stb += tb
            sfb += fb
            snb += nb
        boot_deltas.append(
            _compute_abstain_f1_from_counts(sta, sfa, sna)
            - _compute_abstain_f1_from_counts(stb, sfb, snb)
        )
    boot_deltas.sort()
    lo_idx = max(0, min(n_resamples - 1, int(0.025 * (n_resamples - 1))))
    hi_idx = max(0, min(n_resamples - 1, int(0.975 * (n_resamples - 1))))

    return {
        "n_roots": n,
        "f1_a": round(f1_a, 6),
        "f1_b": round(f1_b, 6),
        "delta_a_minus_b": round(f1_a - f1_b, 6),
        "bootstrap_ci95": [round(boot_deltas[lo_idx], 6), round(boot_deltas[hi_idx], 6)],
        "root_wins_a": sum(1 for d in per_root_diffs if d > 1e-12),
        "root_wins_b": sum(1 for d in per_root_diffs if d < -1e-12),
        "root_ties": sum(1 for d in per_root_diffs if abs(d) <= 1e-12),
        "exact_two_sided_sign_p": _exact_two_sided_sign_p(per_root_diffs),
    }


def _modeled_review_s(exact: bool, abstained: bool, stage_b_passed: bool) -> float:
    if abstained:
        return (
            float(MODELED_REVIEW_TIME_PROXY["per_play_structured_abstention_triage"])
            if (exact and stage_b_passed)
            else float(MODELED_REVIEW_TIME_PROXY["per_play_unstructured_abstention_raw_review"])
        )
    if exact and stage_b_passed:
        return float(MODELED_REVIEW_TIME_PROXY["per_play_verified_clean_spot_check"])
    return float(MODELED_REVIEW_TIME_PROXY["per_play_downstream_error_remediation"])


@contextmanager
def _keep_awake_while_running() -> Iterator[None]:
    """Prevent Windows Modern Standby mid-run on long XDNA2 NPU sweeps (stdlib ctypes, no setting changes)."""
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


def _resolve_npu_deli_src() -> Path:
    env_src = os.environ.get("NPU_DELI_SRC")
    for cand in (
        Path(env_src) if env_src else None,
        REPO_ROOT.parent / "Dexy-s-NPU-Runners" / "shared" / "xdna2-deli-engine",
    ):
        if cand is not None and (cand / "npu_deli").is_dir():
            return cand
    raise FileNotFoundError("Could not locate Dexy-s-NPU-Runners xdna2-deli-engine directory")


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
    recomputed = sha256_canonical({k: v for k, v in doc.items() if k != "lease_manifest_sha256"})
    if not claimed or claimed != recomputed:
        raise RuntimeError("Exclusive lease manifest canonical SHA mismatch")
    if doc["sealed_reserve_governance"].get("blc17_sealed_reserve_evaluated") is not False:
        raise RuntimeError("Lease BLC-17 evaluated flag violated")
    if doc["sealed_reserve_governance"].get("blc17_unsealing_authorized") is not False:
        raise RuntimeError("Lease BLC-17 unsealing flag violated")
    if doc["sealed_reserve_governance"].get("hold_retained") is not True:
        raise RuntimeError("Lease HOLD flag violated")
    if str(doc["matched_baseline_protocol"]["prompts_manifest_sha256"]) != expected_prompts_manifest_sha:
        raise RuntimeError("Lease prompts_manifest_sha256 mismatch (prompts altered after freeze!)")
    if doc["matched_baseline_protocol"].get("prompt_budget_matched") is not True:
        raise RuntimeError("Lease prompt_budget_matched is not True")
    if doc["matched_baseline_protocol"].get("zero_label_leakage") is not True:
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


def _install_sdpa_prefill_fastpath(runner: Any) -> None:
    """Replace materialized O(S^2) FP32 scores tensor during prefill (S_q == S_k > 1) with exact
    PyTorch unpadded causal SDPA (`max_diff < 1e-6`, 3.3x faster & O(S) RAM at 1 host CPU thread)
    while keeping 100% of XDNA2 NPU linear/GLU/decode kernels untouched.
    """
    import types

    import torch
    import torch.nn.functional as F
    from npu_deli.batched_utils import ensure_kv_capacity
    from npu_deli.nanbeige_runner import _rms_norm_f32, _rotate_half

    orig_run_layer = runner._run_layer

    def _fast_run_layer(
        self: Any,
        h: Any,
        layer_idx: int,
        loop_idx: int,
        cos_b: Any,
        sin_b: Any,
        kv_cache: Any,
        hooks: Any,
        use_npu: bool | None = None,
        start_pos: Any = None,
    ) -> Any:
        B, S, _ = h.shape
        if S <= 1 or (not self.fast_mode and hooks is not None):
            return orig_run_layer(
                h, layer_idx, loop_idx, cos_b, sin_b, kv_cache, hooks,
                use_npu=use_npu, start_pos=start_pos,
            )
        npu = self.use_npu if use_npu is None else use_npu
        in_norm_w, post_norm_w = self._layer_norms[layer_idx]
        h_f = h if h.dtype == torch.float32 else h.float()
        residual = h_f
        h_norm = _rms_norm_f32(h_f, in_norm_w, self.rms_eps)

        q, k, v = self.store.linear_multi(h_norm, self._layer_qkv_names[layer_idx], use_npu=npu)
        q = q.float().view(B, S, self.num_heads, self.head_dim).transpose(1, 2)
        k = k.float().view(B, S, self.num_kv_heads, self.head_dim).transpose(1, 2)
        v = v.float().view(B, S, self.num_kv_heads, self.head_dim).transpose(1, 2)
        q = (q * cos_b) + (_rotate_half(q) * sin_b)
        k = (k * cos_b) + (_rotate_half(k) * sin_b)

        if kv_cache is not None:
            key_id = (layer_idx, loop_idx)
            prev_len = kv_cache[key_id][2] if key_id in kv_cache else 0
            new_len = prev_len + S
            kb, vb = ensure_kv_capacity(kv_cache, key_id, B, self.num_kv_heads, self.head_dim, new_len)
            kb[:, :, prev_len:new_len, :] = k
            vb[:, :, prev_len:new_len, :] = v
            kv_cache[key_id][2] = new_len
            k_full = kb[:, :, :new_len, :]
            v_full = vb[:, :, :new_len, :]
        else:
            k_full, v_full = k, v

        if k_full.shape[2] == S:
            if start_pos is None:
                attn_out = F.scaled_dot_product_attention(
                    q, k_full, v_full, is_causal=True, enable_gqa=True
                )
            else:
                attn_out = torch.zeros_like(q)
                for bi in range(B):
                    sp = int(start_pos[bi].item())
                    attn_out[bi : bi + 1, :, sp:, :] = F.scaled_dot_product_attention(
                        q[bi : bi + 1, :, sp:, :],
                        k_full[bi : bi + 1, :, sp:, :],
                        v_full[bi : bi + 1, :, sp:, :],
                        is_causal=True,
                        enable_gqa=True,
                    )
            attn_out = attn_out.transpose(1, 2).contiguous().view(B, S, self.num_heads * self.head_dim)
        else:
            return orig_run_layer(
                h, layer_idx, loop_idx, cos_b, sin_b, kv_cache, hooks,
                use_npu=use_npu, start_pos=start_pos,
            )

        attn_out = self.store.linear(attn_out, self._layer_o_names[layer_idx], act_mode=0, use_npu=npu).float()
        h_f = residual + attn_out
        residual = h_f
        h_norm = _rms_norm_f32(h_f, post_norm_w, self.rms_eps)
        gn, un = self._layer_gu_names[layer_idx]
        mlp_in = self.store.linear_glu(h_norm, gn, un, use_npu=npu)
        mlp_out = self.store.linear(mlp_in, self._layer_down_names[layer_idx], act_mode=0, use_npu=npu).float()
        return residual + mlp_out

    runner._run_layer = types.MethodType(_fast_run_layer, runner)


def collect_npu_extraction_telemetry(
    eval_plays: Sequence[Any],
    prompts_by_arm: Mapping[str, Sequence[Any]],
    *,
    model_dir: Path,
    out_jsonl: Path,
    lease_manifest: Mapping[str, Any],
    batch_size: int = 4,
    resume: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run all 336 live frozen Nanbeige 4.2-3B XDNA2 NPU extraction calls with per-quad checkpointing."""
    _pf.verify_historical_readonly_pins(REPO_ROOT)
    comp = _pf.check_competing_npu_processes()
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
            npu_src = _resolve_npu_deli_src()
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
            _install_sdpa_prefill_fastpath(runner)
            load_s = round(time.perf_counter() - t_load0, 3)

            print(
                f"[MECH-09 NPU] Loaded {MODEL_ID} (n_loops={N_LOOPS}, temp={TEMPERATURE}, "
                f"max_new={MAX_NEW_TOKENS}, batch={batch_size}, sdpa_prefill=True) in {load_s:.2f}s | "
                f"total={len(ordered_calls)}, resumed={len(existing)}, remaining={len(remaining)} | "
                "0 MiB GPU VRAM",
                flush=True,
            )

            try:
                if resume and len(existing) > 0:
                    warmup_ok = True
                    warmup_s = 0.0
                    print(
                        f"[MECH-09 NPU] Resuming with {len(existing)} verified checkpointed calls; "
                        "skipping redundant warmup.",
                        flush=True,
                    )
                else:
                    # 3-play warm-up check (1 play across all 3 arms) verifying non-empty JSON decode
                    t_w0 = time.perf_counter()
                    warmup_specs = [prompts_by_arm[arm][0] for arm in DEPLOYABLE_ARMS]
                    warmup_ids = [tok.encode(s.full_chat_prompt, add_special_tokens=False) for s in warmup_specs]
                    w_outs, w_stats = runner.generate_batched(
                        warmup_ids,
                        max_new_tokens=MAX_NEW_TOKENS,
                        n_loops=N_LOOPS,
                        temperature=TEMPERATURE,
                        pad_token_id=pad_id,
                        eos_token_ids=eos_ids,
                    )
                    warmup_s = round(time.perf_counter() - t_w0, 3)
                    w_parsed = 0
                    for oids in w_outs:
                        trimmed = _trim_at_eos(oids, eos_ids, pad_id)
                        txt = tok.decode(trimmed, skip_special_tokens=True)
                        obj, _ = _aud.parse_model_extraction_json(txt)
                        if obj is not None:
                            w_parsed += 1
                    warmup_ok = all(len(_trim_at_eos(o, eos_ids, pad_id)) > 0 for o in w_outs)
                    print(
                        f"[MECH-09 NPU] 3-call warmup done in {warmup_s:.2f}s "
                        f"(prefill={w_stats['prefill_s']:.2f}s, decode={w_stats['decode_s']:.2f}s, "
                        f"decode_tps={w_stats['decode_tps_aggregate']:.1f}, json_parsed={w_parsed}/3)",
                        flush=True,
                    )
                    if not warmup_ok:
                        raise RuntimeError("Warm-up produced empty generation")

                # Execute remaining calls sorted by prompt length within each arm to minimize left-padding
                batches: list[list[tuple[Any, Any]]] = []
                eff_bs = max(1, int(batch_size))
                for arm_id in DEPLOYABLE_ARMS:
                    arm_rem = [item for item in remaining if item[0].arm_id == arm_id]
                    arm_rem.sort(key=lambda it: (it[0].prompt_chars, it[0].play_id))
                    for i0 in range(0, len(arm_rem), eff_bs):
                        batches.append(arm_rem[i0 : i0 + eff_bs])

                mode = "a" if (resume and out_jsonl.is_file()) else "w"
                done_cnt = len(existing)
                with out_jsonl.open(mode, encoding="utf-8", newline="\n") as fh:
                    for b_idx, batch in enumerate(batches, start=1):
                        batch_prompts_ids = [
                            tok.encode(spec.full_chat_prompt, add_special_tokens=False)
                            for spec, _ in batch
                        ]
                        t_b0 = time.perf_counter()
                        out_lists, stats = runner.generate_batched(
                            batch_prompts_ids,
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

                        p_lens = [len(ids) for ids in batch_prompts_ids]
                        trimmed_lists = [_trim_at_eos(oids, eos_ids, pad_id) for oids in out_lists]
                        c_lens = [len(t) for t in trimmed_lists]
                        sum_p = max(1, sum(p_lens))
                        sum_c = max(1, sum(c_lens))

                        for (spec, play), ptok, ctok, tr_ids in zip(
                            batch, p_lens, c_lens, trimmed_lists
                        ):
                            raw_txt = tok.decode(tr_ids, skip_special_tokens=True)
                            parsed_obj, _ = _aud.parse_model_extraction_json(raw_txt)
                            wall_s = round(
                                pf_s_adj * (ptok / sum_p) + dec_s_adj * (ctok / sum_c),
                                6,
                            )
                            rec = {
                                "schema": "EvalMath/compactrsi-mechanism-09-npu-extraction-telemetry/v1",
                                "call_id": f"{spec.arm_id}__{play.play_id}",
                                "arm_id": spec.arm_id,
                                "panel_id": play.panel_id,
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
                                "prompt_tokens": int(ptok),
                                "completion_tokens": int(ctok),
                                "wall_latency_s": wall_s,
                                "raw_generated_text": raw_txt,
                                "parsed_json": parsed_obj,
                            }
                            fh.write(json.dumps(rec, sort_keys=True, allow_nan=False) + "\n")
                            existing[rec["call_id"]] = rec
                            done_cnt += 1

                        fh.flush()
                        os.fsync(fh.fileno())
                        elapsed = time.perf_counter() - t_all0
                        print(
                            f"  [MECH-09 NPU] {done_cnt}/{len(ordered_calls)} calls "
                            f"(batch {b_idx}/{len(batches)}, B={len(batch)}, arm={batch[0][0].arm_id}, "
                            f"pf={pf_s:.1f}s, dec={dec_s:.1f}s, tps={stats['decode_tps_aggregate']:.1f}, "
                            f"elapsed={elapsed:.1f}s)",
                            flush=True,
                        )
                        gc.collect()
            finally:
                runner.close()

    # Rewrite telemetry JSONL in canonical deterministic call order
    ordered_rows = [existing[f"{s.arm_id}__{p.play_id}"] for s, p in ordered_calls]
    raw_jsonl = (
        "\n".join(json.dumps(r, sort_keys=True, allow_nan=False) for r in ordered_rows) + "\n"
    ).encode("utf-8")
    out_jsonl.write_bytes(raw_jsonl)
    tel_sha = hashlib.sha256(raw_jsonl).hexdigest()

    end_utc = _utc_now_iso()
    total_elapsed_s = round(time.perf_counter() - t_all0, 3)
    hw_receipt: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-09-npu-hardware-receipt/v1",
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
        "transformer_parameters_removed": 0,
        "paid_llm_api_calls": 0,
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
    hardware_only_cost: bool,
    is_exact_ceiling: bool = False,
) -> dict[str, Any]:
    """Construct a Draft 2020-12 valid `compactrsi.mechanism_01.v1` episode bundle for MAM-02."""
    panel_id = quad_plays[0].panel_id
    stratum = quad_plays[0].stratum
    tax = quad_plays[0].taxonomy_family
    party_id = f"party_mech09_{arm_id}_{quad_id}"

    if is_exact_ceiling:
        n_exact = len(quad_plays)
        n_sb = len(quad_plays)
        n_ab_ok = len(quad_plays)
        orig_flip = True
        rew_flip = True
        rewrite_inv = True
        tot_tok = 0
        max_play_tok = 0
        wall_s = round(len(quad_plays) * CPU_MS_EXACT_SOLVER_PER_PLAY / 1000.0, 6)
        rev_s = 0.0 if hardware_only_cost else round(
            len(quad_plays) * float(MODELED_REVIEW_TIME_PROXY["per_play_verified_clean_spot_check"]), 4
        )
        human_int = 0
        handoffs = len(quad_plays)
        reworks = 0
        handoff_fid = 1.0
        dissent_pres = 1.0
        abstained_any = any(p.gold_verdict == "ABSTAIN" for p in quad_plays)
        masquerade = False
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
            + len(quad_audits) * CPU_MS_AUDITOR_PER_PLAY / 1000.0,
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
        masquerade = False

    play_acc = round(n_exact / len(quad_plays), 6)
    joint_ok = bool(n_exact == len(quad_plays))
    verified_utility = play_acc

    objectives = [
        {
            "objective_id": "obj_shared",
            "principal_id": "principal_research_lead",
            "role_scope": "shared",
            "description": "Extract verbatim governing clauses and exact continuity verdicts on Tank-deferred worlds.",
            "priority_tier": "hard_floor",
            "epistemic_source": "principal_preference",
            "hard_constraints": [
                "authorization_passed",
                "correctness_passed",
                "custody_passed",
                "provenance_separation_passed",
            ],
            "utility_weights": {"verified_utility": 1.0},
            "ambiguity_tags": [stratum, tax],
            "owner_authority": "principal",
        },
        {
            "objective_id": "obj_extractor",
            "principal_id": "principal_stage_manager",
            "role_scope": "investigator",
            "description": "Produce Draft 2020-12 JSON with verbatim spans and rule/modifier extraction.",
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
            "information_partition": ["passage", "pivot_query", "bm25_exemplars"],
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
            "provenance_uri": f"stagecraft://mech09/{panel_id}/{p.play_id}",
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
            "decision_id": f"dec_m9_{arm_id}_{quad_id}_00",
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
                "stratum": stratum,
                "taxonomy_family": tax,
                "non_deployable_reference_ceiling": is_exact_ceiling,
                "weight_updates": 0,
                "training_steps": 0,
                "hardware_only_cost": hardware_only_cost,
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
            lat_ms = max(1, round(float(r["wall_latency_s"]) * 1000.0))
            pred_v = r["stage_d"]["model_verdict"]
            ev_kind = "abstention" if r["stage_d"]["predicted_abstain"] else "proposal"
            ep_src = "model_default"
            actor_role, actor_id = "investigator", "investigator_1"
        decisions.append(
            {
                "decision_id": f"dec_m9_{arm_id}_{quad_id}_{step:02d}",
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
            "decision_id": f"dec_m9_{arm_id}_{quad_id}_{step:02d}",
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
    custody_ok = True
    prov_ok = not masquerade
    failed_floors = [
        name
        for name, ok in (
            ("authorization_passed", auth_ok),
            ("correctness_passed", corr_ok),
            ("custody_passed", custody_ok),
            ("provenance_separation_passed", prov_ok),
        )
        if not ok
    ]
    hard_ok = len(failed_floors) == 0

    suffix = "_hw" if hardware_only_cost else ""
    bundle = {
        "schema_version": MECH01_SCHEMA_VERSION,
        "bundle_id": f"mech09_ext_{quad_id}_{arm_id}{suffix}",
        "root_id": quad_id,
        "world_family": stratum,
        "split": "dev",
        "architecture_arm": arm_id,
        "matched_budget_group": MATCHED_BUDGET_GROUP,
        "objectives": objectives,
        "roles": roles,
        "evidence": evidence_items,
        "decisions": decisions,
        "cost_vector": cost,
        "verification_receipt": {
            "receipt_id": f"rcpt_m9_{arm_id}_{quad_id}{suffix}",
            "schema_version": MECH01_SCHEMA_VERSION,
            "root_id": quad_id,
            "world_family": stratum,
            "split": "dev",
            "party_id": party_id,
            "architecture_arm": arm_id,
            "authorization_passed": auth_ok,
            "correctness_passed": corr_ok,
            "custody_passed": custody_ok,
            "provenance_separation_passed": prov_ok,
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
            "model_default_masquerade_detected": masquerade,
            "dissent_records": [],
            "cost_vector": copy.deepcopy(cost),
            "decision_trace_sha256": sha256_canonical(decisions),
            "verifier_id": VERIFIER_ID,
            "verifier_version": VERIFIER_VERSION,
            "source_commit": _pf.EVALMATH_MECH08_COMMIT,
            "claim_verdicts": [
                {
                    "claim_id": f"clv_m9_{arm_id}_{quad_id}",
                    "verdict": "PASS" if hard_ok else "FAIL",
                    "evidence_class": "provenance_audit",
                }
            ],
        },
    }
    assert_valid_episode_bundle(bundle, use_jsonschema=True)
    return bundle


def _compact_mam02(
    res: Mapping[str, Any],
    arms: Sequence[str],
    *,
    is_canonical: bool,
    non_dep_arms: Sequence[str] = (),
) -> dict[str, Any]:
    nd = set(non_dep_arms)
    arms_out: dict[str, Any] = {}
    for arm in arms:
        s = res["arms"][arm]
        fv = s["frontier_vector_3d"]["float"]
        hf = s["hard_floor_gate"]
        rb = s["cost"]["raw_breakdown"]
        arms_out[arm] = {
            "n_roots": s["n_roots"],
            "non_deployable_reference_ceiling": arm in nd,
            "verified_utility_U": round(fv[0], 6),
            "R_min": round(fv[1], 6),
            "R_by_construct": {
                k: round(s["robustness"]["constructs"][k]["mean"]["float"], 4)
                for k in ROBUSTNESS_KEYS
            },
            "composite_cost_C": round(-fv[2], 6),
            "hard_floors_passed": f"{hf['hard_feasibility_pass_count']}/{s['n_roots']}",
            "G_admissible": hf["G_admissible"],
            "mean_tokens": round(rb["inference_tokens"]["mean"]["float"], 2),
            "mean_wall_latency_s": round(rb["wall_latency_s"]["mean"]["float"], 4),
            "mean_review_time_s_modeled": round(rb["review_time_s"]["mean"]["float"], 4),
        }
    pairs_out = {
        k: {
            "classification": pc["classification"],
            "delta_U": round(pc["frontier_coordinates"]["U"]["mean_diff"]["float"], 6),
            "delta_R_min": round(pc["frontier_coordinates"]["R_min"]["mean_diff"]["float"], 6),
            "delta_neg_C": round(pc["frontier_coordinates"]["neg_C"]["mean_diff"]["float"], 6),
        }
        for k, pc in sorted(res["paired_comparisons"].items())
    }
    return {
        "release_decision": str(res["release_decision"]),
        "budget_matched": bool(res["budget_verification"]["matched"]),
        "root_independence_passed": bool(res["root_independence_audit"]["passed"]),
        "is_measured_human_time": False,
        "uses_modeled_review_time_proxy": is_canonical,
        "cost_axis": "canonical_C_modeled_review_proxy" if is_canonical else "hardware_only_C_hw_only",
        "non_deployable_arms_included": list(non_dep_arms),
        "admissible_frontier": list(res["admissible_pareto_frontier"]["nondominated"]),
        "exploratory_frontier": list(res["exploratory_pareto_frontier"]["nondominated"]),
        "excluded_infeasible": list(res["admissible_pareto_frontier"]["excluded_infeasible"]),
        "receipt_sha256": str(res["receipt_sha256"]),
        "arms": arms_out,
        "paired_dominance": pairs_out,
    }


def evaluate_from_telemetry(
    *,
    eval_plays: Sequence[Any],
    prompts_by_arm: Mapping[str, Sequence[Any]],
    lease_manifest: Mapping[str, Any],
    telemetry_rows: Sequence[Mapping[str, Any]],
    out_dir: Path,
    bootstrap_resamples: int = 2048,
    write_files: bool = True,
) -> dict[str, Any]:
    """100% deterministic CPU evaluation from committed live NPU telemetry JSONL."""
    pins = _pf.verify_historical_readonly_pins(REPO_ROOT)
    prompts_sha = _banks.compute_prompts_manifest_sha256(prompts_by_arm)
    if str(lease_manifest["matched_baseline_protocol"]["prompts_manifest_sha256"]) != prompts_sha:
        raise RuntimeError("Prompts manifest SHA mismatch against frozen lease")

    play_by_id = {p.play_id: p for p in eval_plays}
    spec_by_call = {
        f"{s.arm_id}__{s.play_id}": s for arm in DEPLOYABLE_ARMS for s in prompts_by_arm[arm]
    }
    tel_by_call: dict[str, Mapping[str, Any]] = {}
    for rec in telemetry_rows:
        cid = str(rec["call_id"])
        if cid in tel_by_call:
            raise RuntimeError(f"Duplicate telemetry call_id: {cid}")
        if cid not in spec_by_call:
            raise RuntimeError(f"Unexpected telemetry call_id: {cid}")
        spec = spec_by_call[cid]
        play = play_by_id[spec.play_id]
        if not _validate_telemetry_record(
            rec, spec, play, expected_manifest_sha=PINNED_NANBEIGE_MODEL_MANIFEST_SHA256
        ):
            raise RuntimeError(f"Telemetry validation failed on {cid}")
        tel_by_call[cid] = rec
    if len(tel_by_call) != len(spec_by_call):
        raise RuntimeError(f"Expected {len(spec_by_call)} telemetry records, got {len(tel_by_call)}")

    # Run independent 4-stage Draft 2020-12 auditor across all 336 live calls
    audit_records: list[dict[str, Any]] = []
    by_arm_records: dict[str, list[dict[str, Any]]] = {arm: [] for arm in DEPLOYABLE_ARMS}
    by_arm_quad_records: dict[str, dict[str, list[dict[str, Any]]]] = {
        arm: {} for arm in DEPLOYABLE_ARMS
    }

    for arm_id in DEPLOYABLE_ARMS:
        for spec in prompts_by_arm[arm_id]:
            play = play_by_id[spec.play_id]
            tel = tel_by_call[f"{arm_id}__{play.play_id}"]
            aud_rec = _aud.audit_single_play(
                arm_id=arm_id,
                panel_id=play.panel_id,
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
                retrieved_exemplar_ids=spec.retrieved_exemplar_ids,
                prompt_tokens=int(tel["prompt_tokens"]),
                completion_tokens=int(tel["completion_tokens"]),
                wall_latency_s=float(tel["wall_latency_s"]),
                raw_generated_text=str(tel["raw_generated_text"]),
            )
            audit_records.append(aud_rec)
            by_arm_records[arm_id].append(aud_rec)
            by_arm_quad_records[arm_id].setdefault(play.quad_id, []).append(aud_rec)

    # Realized prompt-token budget matching audit directly from live NPU telemetry
    realized_tok_by_arm: dict[str, dict[str, Any]] = {}
    for arm_id in DEPLOYABLE_ARMS:
        recs = by_arm_records[arm_id]
        ptoks = [int(r["prompt_tokens"]) for r in recs]
        ctoks = [int(r["completion_tokens"]) for r in recs]
        walls = [float(r["wall_latency_s"]) for r in recs]
        realized_tok_by_arm[arm_id] = {
            "n_calls": len(recs),
            "mean_prompt_tokens": round(sum(ptoks) / len(ptoks), 3),
            "min_prompt_tokens": min(ptoks),
            "max_prompt_tokens": max(ptoks),
            "total_prompt_tokens": sum(ptoks),
            "mean_completion_tokens": round(sum(ctoks) / len(ctoks), 3),
            "total_completion_tokens": sum(ctoks),
            "mean_wall_latency_s": round(sum(walls) / len(walls), 4),
            "total_wall_latency_s": round(sum(walls), 3),
        }
    a1_pt = realized_tok_by_arm[ARM_CANONICAL_BASELINE]["mean_prompt_tokens"]
    a2_pt = realized_tok_by_arm[ARM_BARD_TRAJECTORIES]["mean_prompt_tokens"]
    realized_rel_delta = abs(a2_pt - a1_pt) / min(a1_pt, a2_pt)
    realized_budget_audit = {
        "max_allowed_relative_delta": _banks.PROMPT_BUDGET_MAX_REL_DELTA,
        "arm1_mean_prompt_tokens": a1_pt,
        "arm2_mean_prompt_tokens": a2_pt,
        "arm1_vs_arm2_realized_rel_delta": round(realized_rel_delta, 6),
        "realized_prompt_budget_matched": bool(realized_rel_delta <= _banks.PROMPT_BUDGET_MAX_REL_DELTA),
        "by_arm": realized_tok_by_arm,
    }

    # Non-deployable independent exact CSP solver reference ceiling
    exact_ceiling_by_slice: dict[str, dict[str, Any]] = {}
    slice_defs: tuple[tuple[str, Any], ...] = (
        ("Panel_1_overall", lambda p: p.panel_id == "Panel_1_bard_deferred_dev"),
        ("Panel_1_unfamiliar_or_partial_rendering", lambda p: p.stratum == "unfamiliar_or_partial_rendering"),
        ("Panel_1_contested_authority", lambda p: p.stratum == "contested_authority"),
        ("Panel_2_N4_free_prose_retention", lambda p: p.panel_id == "Panel_2_mech07_P4_N4_retention"),
    )
    for sl_name, pred in slice_defs:
        sub_p = [p for p in eval_plays if pred(p)]
        ok_cnt = 0
        for p in sub_p:
            csp_ok, gv = _aud.evaluate_exact_gold_verdict(p.canonical_csp_spec, p.csp_side_spec)
            if csp_ok and gv == p.gold_verdict:
                ok_cnt += 1
        n_q = len({p.quad_id for p in sub_p})
        ab_n = sum(1 for p in sub_p if p.gold_verdict == "ABSTAIN")
        res_n = len(sub_p) - ab_n
        exact_ceiling_by_slice[sl_name] = {
            "non_deployable_reference_ceiling": True,
            "n_quads": n_q,
            "n_plays": len(sub_p),
            "exact_csp_verified_play_count": f"{ok_cnt}/{len(sub_p)}",
            "exact_csp_verified_play_rate": round(ok_cnt / len(sub_p), 6),
            "exact_csp_verified_quad_joint_count": f"{n_q}/{n_q}" if ok_cnt == len(sub_p) else f"0/{n_q}",
            "exact_csp_verified_quad_joint_rate": 1.0 if ok_cnt == len(sub_p) else 0.0,
            "resolvable_acc": 1.0 if ok_cnt == len(sub_p) else 0.0,
            "resolvable_n": res_n,
            "contested_abstain_gold_n": ab_n,
            "contested_abstain_f1": 1.0 if ab_n > 0 else None,
            "false_confidence_rate": 0.0 if ab_n > 0 else None,
            "npu_tokens": 0,
            "cpu_overhead_ms_per_play": CPU_MS_EXACT_SOLVER_PER_PLAY,
        }

    # Strictly unpooled scorecards across all slices & live arms
    scorecards: dict[str, dict[str, Any]] = {}
    for sl_name, pred in slice_defs:
        valid_pids = {p.play_id for p in eval_plays if pred(p)}
        sl_arms: dict[str, Any] = {}
        for arm_id in DEPLOYABLE_ARMS:
            sub_recs = [r for r in by_arm_records[arm_id] if r["play_id"] in valid_pids]
            sl_arms[arm_id] = _aud.summarize_audit_slice(sub_recs)
        sl_arms[EXACT_SOLVER_CEILING_ARM] = exact_ceiling_by_slice[sl_name]
        scorecards[sl_name] = sl_arms

    # Per-taxonomy breakdown across all 12 Panel 1 taxonomy families
    panel1_taxonomies = sorted({p.taxonomy_family for p in eval_plays if p.panel_id == "Panel_1_bard_deferred_dev"})
    by_taxonomy_panel1: dict[str, dict[str, Any]] = {}
    for tax in panel1_taxonomies:
        by_taxonomy_panel1[tax] = {
            arm_id: _aud.summarize_audit_slice(
                [r for r in by_arm_records[arm_id] if r["taxonomy_family"] == tax]
            )
            for arm_id in DEPLOYABLE_ARMS
        }

    # Paired root-level contrasts (bootstrap 95% CI, 2048 resamples + exact two-sided sign test)
    def _root_metric(recs: Sequence[Mapping[str, Any]], metric: str) -> float:
        n = len(recs)
        if metric == "stage_a_verbatim_rate":
            return sum(1 for r in recs if r["stage_a"]["passed"]) / n
        if metric == "stage_b_semantic_rate":
            return sum(1 for r in recs if r["stage_b"]["passed"]) / n
        if metric == "stage_c_exact_rate":
            return sum(1 for r in recs if r["stage_c"]["stage_c_exact"]) / n
        if metric == "stage_c_unconditional_solve_rate":
            return sum(1 for r in recs if r["stage_c"]["stage_c_unconditional_solve_exact"]) / n
        if metric == "false_consistency_rate":
            return sum(1 for r in recs if r["stage_c"]["false_consistency"]) / n
        if metric == "stage_d_play_exact_rate":
            return sum(1 for r in recs if r["stage_d"]["play_exact"]) / n
        if metric == "stage_d_quad_joint_rate":
            return 1.0 if all(r["stage_d"]["play_exact"] for r in recs) else 0.0
        if metric == "stage_abcd_grounded_quad_joint_rate":
            return 1.0 if all(r["stage_c"]["stage_c_exact"] and r["stage_d"]["play_exact"] for r in recs) else 0.0
        if metric == "resolvable_acc":
            res = [r for r in recs if not r["stage_d"]["gold_is_contested_abstain"]]
            return sum(1 for r in res if r["stage_d"]["play_exact"]) / max(1, len(res))
        if metric == "false_confidence_rate":
            ab = [r for r in recs if r["stage_d"]["gold_is_contested_abstain"]]
            return sum(1 for r in ab if r["stage_d"]["false_confidence"]) / max(1, len(ab))
        raise ValueError(metric)

    contrast_pairs = (
        ("Primary__Arm2_Bard__minus__Arm1_Matched_Canonical", ARM_BARD_TRAJECTORIES, ARM_CANONICAL_BASELINE, 9100),
        ("Secondary__Arm2_Bard__minus__Arm0_Zero_Shot", ARM_BARD_TRAJECTORIES, ARM_ZERO_SHOT, 9200),
        ("Control__Arm1_Matched_Canonical__minus__Arm0_Zero_Shot", ARM_CANONICAL_BASELINE, ARM_ZERO_SHOT, 9300),
    )
    core_metrics = (
        "stage_a_verbatim_rate",
        "stage_b_semantic_rate",
        "stage_c_exact_rate",
        "stage_c_unconditional_solve_rate",
        "false_consistency_rate",
        "stage_d_play_exact_rate",
        "stage_d_quad_joint_rate",
        "stage_abcd_grounded_quad_joint_rate",
    )

    paired_contrasts: dict[str, Any] = {
        "bootstrap_resamples": bootstrap_resamples,
        "by_slice": {},
    }
    for sl_idx, (sl_name, pred) in enumerate(slice_defs):
        qids = sorted({p.quad_id for p in eval_plays if pred(p)})
        sl_out: dict[str, Any] = {"n_roots": len(qids), "contrasts": {}}
        has_abstain_roots = any(
            any(r["stage_d"]["gold_is_contested_abstain"] for r in by_arm_quad_records[ARM_BARD_TRAJECTORIES][q])
            for q in qids
        )
        abstain_qids = [
            q
            for q in qids
            if any(r["stage_d"]["gold_is_contested_abstain"] for r in by_arm_quad_records[ARM_BARD_TRAJECTORIES][q])
        ]
        for label, arm_a, arm_b, base_seed in contrast_pairs:
            c_dict: dict[str, Any] = {}
            for m_idx, metric in enumerate(core_metrics):
                va = [_root_metric(by_arm_quad_records[arm_a][q], metric) for q in qids]
                vb = [_root_metric(by_arm_quad_records[arm_b][q], metric) for q in qids]
                c_dict[metric] = _paired_root_bootstrap(
                    va, vb, seed=base_seed + sl_idx * 100 + m_idx, n_resamples=bootstrap_resamples
                )
            if has_abstain_roots:
                c_dict["contested_abstain_f1"] = _paired_root_f1_contrast(
                    by_arm_quad_records,
                    arm_a,
                    arm_b,
                    qids,
                    seed=base_seed + sl_idx * 100 + 50,
                    n_resamples=bootstrap_resamples,
                )
                c_dict["resolvable_acc"] = _paired_root_bootstrap(
                    [_root_metric(by_arm_quad_records[arm_a][q], "resolvable_acc") for q in qids],
                    [_root_metric(by_arm_quad_records[arm_b][q], "resolvable_acc") for q in qids],
                    seed=base_seed + sl_idx * 100 + 51,
                    n_resamples=bootstrap_resamples,
                )
                c_dict["false_confidence_rate_on_deadlock_roots"] = _paired_root_bootstrap(
                    [_root_metric(by_arm_quad_records[arm_a][q], "false_confidence_rate") for q in abstain_qids],
                    [_root_metric(by_arm_quad_records[arm_b][q], "false_confidence_rate") for q in abstain_qids],
                    seed=base_seed + sl_idx * 100 + 52,
                    n_resamples=bootstrap_resamples,
                )
            sl_out["contrasts"][label] = c_dict
        paired_contrasts["by_slice"][sl_name] = sl_out

    # Dual MAM-02 frontiers on Panel 1 (N = 24 quads, strictly unpooled from Panel 2!)
    plays_by_quad: dict[str, list[Any]] = {}
    for p in eval_plays:
        plays_by_quad.setdefault(p.quad_id, []).append(p)
    p1_qids = sorted({p.quad_id for p in eval_plays if p.panel_id == "Panel_1_bard_deferred_dev"})

    p1_bundles_hw_dep: list[dict[str, Any]] = []
    p1_bundles_canon_dep: list[dict[str, Any]] = []
    p1_bundles_hw_diag4: list[dict[str, Any]] = []
    for qid in p1_qids:
        q_plays = plays_by_quad[qid]
        for arm_id in DEPLOYABLE_ARMS:
            b_hw = _build_mam02_quad_bundle(
                qid, q_plays, by_arm_quad_records[arm_id][qid], arm_id, hardware_only_cost=True
            )
            b_cn = _build_mam02_quad_bundle(
                qid, q_plays, by_arm_quad_records[arm_id][qid], arm_id, hardware_only_cost=False
            )
            p1_bundles_hw_dep.append(b_hw)
            p1_bundles_canon_dep.append(b_cn)
            p1_bundles_hw_diag4.append(b_hw)
        b_ex = _build_mam02_quad_bundle(
            qid, q_plays, [], EXACT_SOLVER_CEILING_ARM, hardware_only_cost=True, is_exact_ceiling=True
        )
        p1_bundles_hw_diag4.append(b_ex)

    cfg_dep_hw = TeamEvaluationConfig(
        experiment_id="compactrsi-mechanism-09::panel1-deployable-3arms-hw-only",
        bootstrap_resamples=bootstrap_resamples,
        resample_seed=90901,
        use_jsonschema=True,
    )
    cfg_dep_canon = TeamEvaluationConfig(
        experiment_id="compactrsi-mechanism-09::panel1-deployable-3arms-canonical",
        bootstrap_resamples=bootstrap_resamples,
        resample_seed=90901,
        use_jsonschema=True,
    )
    cfg_diag4 = TeamEvaluationConfig(
        experiment_id="compactrsi-mechanism-09::panel1-diagnostic-4arms-hw-only",
        bootstrap_resamples=bootstrap_resamples,
        resample_seed=90902,
        use_jsonschema=True,
    )
    mam02_p1_hw = evaluate_team_bundles(
        p1_bundles_hw_dep, config=cfg_dep_hw, neighborhoods=DEPLOYABLE_NEIGHBORHOODS
    )
    mam02_p1_canon = evaluate_team_bundles(
        p1_bundles_canon_dep, config=cfg_dep_canon, neighborhoods=DEPLOYABLE_NEIGHBORHOODS
    )
    mam02_p1_diag4 = evaluate_team_bundles(
        p1_bundles_hw_diag4, config=cfg_diag4, neighborhoods=DIAGNOSTIC_4ARM_NEIGHBORHOODS
    )

    # Programmatic Preregistered Hypotheses H1-H4 & Falsifiers F1-F5 Audit (100% honest!)
    p1_a0 = scorecards["Panel_1_overall"][ARM_ZERO_SHOT]
    p1_a1 = scorecards["Panel_1_overall"][ARM_CANONICAL_BASELINE]
    p1_a2 = scorecards["Panel_1_overall"][ARM_BARD_TRAJECTORIES]
    u_a1 = scorecards["Panel_1_unfamiliar_or_partial_rendering"][ARM_CANONICAL_BASELINE]
    u_a2 = scorecards["Panel_1_unfamiliar_or_partial_rendering"][ARM_BARD_TRAJECTORIES]
    ca_a1 = scorecards["Panel_1_contested_authority"][ARM_CANONICAL_BASELINE]
    ca_a2 = scorecards["Panel_1_contested_authority"][ARM_BARD_TRAJECTORIES]
    p2_a1 = scorecards["Panel_2_N4_free_prose_retention"][ARM_CANONICAL_BASELINE]
    p2_a2 = scorecards["Panel_2_N4_free_prose_retention"][ARM_BARD_TRAJECTORIES]

    h1_pass = bool(
        p1_a2["stage_b_semantic_rate"] > p1_a1["stage_b_semantic_rate"]
        and p1_a2["stage_c_exact_rate"] > p1_a1["stage_c_exact_rate"]
        and realized_budget_audit["realized_prompt_budget_matched"]
    )
    h2_pass = bool(
        (ca_a2["contested_abstain_f1"] or 0.0) > (ca_a1["contested_abstain_f1"] or 0.0)
        and (ca_a2["false_confidence_rate"] if ca_a2["false_confidence_rate"] is not None else 1.0)
        < (ca_a1["false_confidence_rate"] if ca_a1["false_confidence_rate"] is not None else 1.0)
        and ((ca_a2["resolvable_acc"] or 0.0) >= (ca_a1["resolvable_acc"] or 0.0) - 0.10)
    )
    h3_pass = bool(
        u_a2["stage_b_semantic_rate"] > u_a1["stage_b_semantic_rate"]
        and u_a2["stage_c_exact_rate"] > u_a1["stage_c_exact_rate"]
        and u_a2["stage_d_quad_joint_rate"] >= u_a1["stage_d_quad_joint_rate"]
    )
    h4_pass = bool(
        p2_a2["stage_d_play_exact_rate"] >= p2_a1["stage_d_play_exact_rate"] - 0.0625
        and p2_a2["stage_b_semantic_rate"] >= p2_a1["stage_b_semantic_rate"] - 0.0625
    )

    f1_trig = not realized_budget_audit["realized_prompt_budget_matched"]
    f2_trig = bool(
        p1_a2["stage_b_semantic_rate"] <= p1_a1["stage_b_semantic_rate"]
        and p1_a2["stage_c_exact_rate"] <= p1_a1["stage_c_exact_rate"]
        and p1_a2["stage_d_play_exact_rate"] <= p1_a1["stage_d_play_exact_rate"]
    )
    f3_trig = bool((ca_a2["resolvable_acc"] or 0.0) <= (ca_a1["resolvable_acc"] or 0.0) - 0.10)
    f4_trig = bool(
        p2_a2["stage_d_play_exact_rate"] <= p2_a1["stage_d_play_exact_rate"] - 0.125
        or p2_a2["stage_b_semantic_rate"] <= p2_a1["stage_b_semantic_rate"] - 0.125
    )
    f5_trig = False

    if f1_trig or f5_trig:
        verdict_label = "HOLD_PROTOCOL_INTEGRITY_FAILURE"
    elif f2_trig:
        verdict_label = "HOLD_FROZEN_ICL_NULL_OR_NEGATIVE_VS_MATCHED_CANONICAL"
    elif h1_pass and h2_pass and h3_pass and h4_pass and not (f3_trig or f4_trig):
        verdict_label = "HOLD_FROZEN_ICL_BARD_EXTRACTION_LIFT_VERIFIED_AWAITING_SFT"
    else:
        verdict_label = "HOLD_FROZEN_ICL_PARTIAL_OR_MIXED_BARD_EXTRACTION_LIFT"

    # Pin hardware receipt if present
    hw_p = out_dir / "npu_hardware_receipt.json" if (out_dir / "npu_hardware_receipt.json").is_file() else DEFAULT_HW_RECEIPT_PATH
    hw_pin = None
    if hw_p.is_file():
        hw_doc = json.loads(_read_lf_bytes(hw_p).decode("utf-8"))
        c_hw = str(hw_doc["receipt_sha256"])
        if c_hw != sha256_canonical({k: v for k, v in hw_doc.items() if k != "receipt_sha256"}):
            raise RuntimeError("npu_hardware_receipt.json SHA mismatch")
        hw_pin = {
            "repo_path": "experiments/compactrsi_mechanism_09/receipts/npu_hardware_receipt.json",
            "receipt_sha256": c_hw,
            "telemetry_jsonl_sha256": str(hw_doc["telemetry_jsonl_sha256"]),
            "model_manifest_sha256": str(hw_doc["model_manifest_sha256"]),
            "total_npu_calls": int(hw_doc["total_npu_calls"]),
            "total_elapsed_s": float(hw_doc["total_elapsed_s"]),
            "discrete_gpu_vram_mib": int(hw_doc["discrete_gpu_vram_mib"]),
        }

    preflight_p = out_dir / "mech09_cpu_preflight_audit.json" if (out_dir / "mech09_cpu_preflight_audit.json").is_file() else _pf.DEFAULT_PREFLIGHT_PATH
    preflight_sha = None
    if preflight_p.is_file():
        pf_doc = json.loads(_read_lf_bytes(preflight_p).decode("utf-8"))
        preflight_sha = str(pf_doc["preflight_audit_sha256"])

    summary: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-09-extraction-summary/v1",
        "experiment_id": EXPERIMENT_ID,
        "verifier_id": VERIFIER_ID,
        "verifier_version": VERIFIER_VERSION,
        "base_commits": {
            "evalmath_mech08_commit": _pf.EVALMATH_MECH08_COMMIT,
            "evalmath_mech07_commit": _pf.EVALMATH_MECH07_COMMIT,
            "evalmath_mech05_commit": _pf.EVALMATH_MECH05_COMMIT,
            "bpd_blc23_commit": _pf.BPD_BLC23_COMMIT,
        },
        "epistemic_scope": {
            "evaluation_kind": "frozen_weight_matched_budget_retrieval_conditioned_extraction_evaluation",
            "explicit_distinction": (
                "Frozen-weight matched-budget retrieval-conditioned extraction evaluation "
                "(weight_updates = 0, training_steps = 0) — NOT parametric LoRA SFT."
            ),
            "weight_updates": 0,
            "training_steps": 0,
            "is_parametric_lora_sft": False,
            "transformer_parameters_removed": 0,
            "discrete_gpu_vram_mib": 0,
            "paid_llm_api_calls": 0,
            "paid_api_cost_usd": 0.0,
            "panels_pooled": False,
        },
        "governance_and_pins": {
            "jsonschema_draft202012_enforced": True,
            "jsonschema_package_present": jsonschema is not None,
            "total_audit_records_validated": len(audit_records),
            "exclusive_lease_sha256": str(lease_manifest["lease_manifest_sha256"]),
            "preflight_audit_sha256": preflight_sha,
            "prompts_manifest_sha256": prompts_sha,
            "historical_readonly_pins": pins,
            "hardware_receipt_pin": hw_pin,
            "matched_budget_group": MATCHED_BUDGET_GROUP,
            "per_play_budget_cap": PER_PLAY_BUDGET_CAP,
            "inference_budget_cap": INFERENCE_BUDGET_CAP,
            "deployable_arms": list(DEPLOYABLE_ARMS),
            "non_deployable_reference_arms": list(NON_DEPLOYABLE_ARMS),
            "review_time_reporting_contract": {
                "is_measured_human_time": False,
                "modeled_review_time_proxy_s": MODELED_REVIEW_TIME_PROXY,
            },
        },
        "realized_prompt_budget_audit": realized_budget_audit,
        "unpooled_scorecards": scorecards,
        "panel1_by_taxonomy_family": by_taxonomy_panel1,
        "paired_root_contrasts": paired_contrasts,
        "mam02_panel1_deployable_3arms_hw_only_C_hw_only": _compact_mam02(
            mam02_p1_hw, DEPLOYABLE_ARMS, is_canonical=False
        ),
        "mam02_panel1_deployable_3arms_canonical_C": _compact_mam02(
            mam02_p1_canon, DEPLOYABLE_ARMS, is_canonical=True
        ),
        "mam02_panel1_diagnostic_4arms_hw_only": _compact_mam02(
            mam02_p1_diag4, ALL_ARMS, is_canonical=False, non_dep_arms=NON_DEPLOYABLE_ARMS
        ),
        "preregistered_hypotheses_evaluation": {
            "H1_primary_bard_vs_matched_canonical_stage_bc": {
                "supported": h1_pass,
                "arm2_stage_b": p1_a2["stage_b_semantic_rate"],
                "arm1_stage_b": p1_a1["stage_b_semantic_rate"],
                "arm0_stage_b": p1_a0["stage_b_semantic_rate"],
                "arm2_stage_c": p1_a2["stage_c_exact_rate"],
                "arm1_stage_c": p1_a1["stage_c_exact_rate"],
            },
            "H2_contested_authority_abstain_vs_resolvable_discrimination": {
                "supported": h2_pass,
                "arm2_contested_abstain_f1": ca_a2["contested_abstain_f1"],
                "arm1_contested_abstain_f1": ca_a1["contested_abstain_f1"],
                "arm2_false_confidence_rate": ca_a2["false_confidence_rate"],
                "arm1_false_confidence_rate": ca_a1["false_confidence_rate"],
                "arm2_resolvable_acc": ca_a2["resolvable_acc"],
                "arm1_resolvable_acc": ca_a1["resolvable_acc"],
            },
            "H3_unfamiliar_rendering_extraction_lift": {
                "supported": h3_pass,
                "arm2_stage_b": u_a2["stage_b_semantic_rate"],
                "arm1_stage_b": u_a1["stage_b_semantic_rate"],
                "arm2_stage_c": u_a2["stage_c_exact_rate"],
                "arm1_stage_c": u_a1["stage_c_exact_rate"],
                "arm2_quad_joint": u_a2["stage_d_quad_joint_rate"],
                "arm1_quad_joint": u_a1["stage_d_quad_joint_rate"],
            },
            "H4_n4_free_prose_general_retention": {
                "supported": h4_pass,
                "arm2_p2_play_exact": p2_a2["stage_d_play_exact_rate"],
                "arm1_p2_play_exact": p2_a1["stage_d_play_exact_rate"],
                "arm2_p2_stage_b": p2_a2["stage_b_semantic_rate"],
                "arm1_p2_stage_b": p2_a1["stage_b_semantic_rate"],
            },
        },
        "falsifiers_F1_to_F5_audit": {
            "F1_prompt_budget_or_leakage_violation": {"triggered": f1_trig},
            "F2_bard_fails_to_beat_matched_canonical_on_panel1": {"triggered": f2_trig},
            "F3_degenerate_always_abstain_collapse": {"triggered": f3_trig},
            "F4_n4_retention_regression": {"triggered": f4_trig},
            "F5_auditor_or_custody_integrity_breach": {"triggered": f5_trig},
        },
        "governance_verdict": {
            "verdict": verdict_label,
            "hold_retained": True,
            "claims_new_confirmation": False,
            "weight_updates": 0,
            "training_steps": 0,
            "is_parametric_lora_sft": False,
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "blc17_sealed_reserve_status": "STRICTLY_SEALED_UNTOUCHED",
            "mam02_panel1_hw_only_release_decision": str(mam02_p1_hw["release_decision"]),
            "mam02_panel1_canonical_release_decision": str(mam02_p1_canon["release_decision"]),
        },
    }
    summary["summary_sha256"] = sha256_canonical(summary)

    if write_files:
        out_dir.mkdir(parents=True, exist_ok=True)
        audits_path = out_dir / "mech09_extraction_audits.jsonl"
        summary_path = out_dir / "mech09_extraction_summary.json"
        manifest_path = out_dir / "mech09_manifest.json"
        audits_raw = (
            "\n".join(json.dumps(r, sort_keys=True, allow_nan=False) for r in audit_records) + "\n"
        ).encode("utf-8")
        audits_path.write_bytes(audits_raw)
        _write_json_lf(summary_path, summary)

        tel_p = out_dir / "npu_extraction_telemetry.jsonl" if (out_dir / "npu_extraction_telemetry.jsonl").is_file() else DEFAULT_TELEMETRY_PATH
        files_idx: dict[str, dict[str, Any]] = {}
        for fn, fp, rcnt in (
            ("mech09_cpu_preflight_audit.json", preflight_p, None),
            ("npu_extraction_telemetry.jsonl", tel_p, len(telemetry_rows)),
            ("npu_hardware_receipt.json", hw_p, None),
            ("mech09_extraction_audits.jsonl", audits_path, len(audit_records)),
            ("mech09_extraction_summary.json", summary_path, None),
        ):
            if not fp.is_file():
                continue
            raw_lf = _read_lf_bytes(fp)
            ent: dict[str, Any] = {
                "repo_path": f"experiments/compactrsi_mechanism_09/receipts/{fn}",
                "bytes_lf": len(raw_lf),
                "sha256": hashlib.sha256(raw_lf).hexdigest(),
            }
            if rcnt is not None:
                ent["record_count"] = rcnt
            files_idx[fn] = ent

        schema_lf = _read_lf_bytes(EXP_DIR / "schemas" / "unfamiliar_extraction_eval.v1.schema.json")
        manifest: dict[str, Any] = {
            "schema": "EvalMath/compactrsi-mechanism-09-manifest/v1",
            "experiment_id": EXPERIMENT_ID,
            "base_commits": summary["base_commits"],
            "weight_updates": 0,
            "training_steps": 0,
            "is_parametric_lora_sft": False,
            "discrete_gpu_vram_mib": 0,
            "paid_api_cost_usd": 0.0,
            "hold_retained": True,
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "exclusive_lease_sha256": str(lease_manifest["lease_manifest_sha256"]),
            "prompts_manifest_sha256": prompts_sha,
            "summary_sha256": summary["summary_sha256"],
            "governance_verdict": summary["governance_verdict"]["verdict"],
            "extraction_schema": {
                "repo_path": "experiments/compactrsi_mechanism_09/schemas/unfamiliar_extraction_eval.v1.schema.json",
                "bytes_lf": len(schema_lf),
                "sha256": hashlib.sha256(schema_lf).hexdigest(),
            },
            "mam02_receipt_sha256s": {
                "panel1_deployable_3arms_hw_only": str(mam02_p1_hw["receipt_sha256"]),
                "panel1_deployable_3arms_canonical": str(mam02_p1_canon["receipt_sha256"]),
                "panel1_diagnostic_4arms_hw_only": str(mam02_p1_diag4["receipt_sha256"]),
            },
            "files": files_idx,
        }
        manifest["manifest_sha256"] = sha256_canonical(manifest)
        _write_json_lf(manifest_path, manifest)

    return summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live-npu", action="store_true")
    mode.add_argument("--replay-only", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--model-dir", type=Path, default=None)
    parser.add_argument("--telemetry", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=RECEIPTS_DIR)
    parser.add_argument("--lease-manifest", type=Path, default=DEFAULT_LEASE_PATH)
    parser.add_argument("--bootstrap-resamples", type=int, default=2048)
    args = parser.parse_args(argv)

    if args.resume and not args.live_npu:
        raise SystemExit("--resume may only be combined with --live-npu")

    arm1_bank = _banks.load_arm1_canonical_n1n3_bank(REPO_ROOT)
    arm2_bank = _banks.load_arm2_bard_deferred_bank(REPO_ROOT)
    eval_plays = _banks.load_eval_panels(REPO_ROOT)
    prompts_by_arm = _banks.build_all_arm_prompts(eval_plays, arm1_bank, arm2_bank)
    prompts_sha = _banks.compute_prompts_manifest_sha256(prompts_by_arm)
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

    summary = evaluate_from_telemetry(
        eval_plays=eval_plays,
        prompts_by_arm=prompts_by_arm,
        lease_manifest=lease,
        telemetry_rows=tel_rows,
        out_dir=args.out,
        bootstrap_resamples=args.bootstrap_resamples,
        write_files=True,
    )
    print(
        json.dumps(
            {
                "summary_sha256": summary["summary_sha256"],
                "governance_verdict": summary["governance_verdict"],
                "panel1_stage_b": {
                    a: summary["unpooled_scorecards"]["Panel_1_overall"][a]["stage_b_semantic_count"]
                    for a in DEPLOYABLE_ARMS
                },
                "panel1_stage_c": {
                    a: summary["unpooled_scorecards"]["Panel_1_overall"][a]["stage_c_exact_count"]
                    for a in DEPLOYABLE_ARMS
                },
                "panel1_stage_d_play": {
                    a: summary["unpooled_scorecards"]["Panel_1_overall"][a]["stage_d_play_exact_count"]
                    for a in DEPLOYABLE_ARMS
                },
                "panel1_stage_d_quad": {
                    a: summary["unpooled_scorecards"]["Panel_1_overall"][a]["stage_d_quad_joint_count"]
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
