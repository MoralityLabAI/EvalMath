"""COMPACTRSI-MECHANISM-07 — Live Exclusive XDNA2 NPU Prospective Harness & Deterministic CPU Replay.

Evaluates 7 arms (6 deployable + 1 strictly excluded non-deployable exact CSP ceiling) on
Cohort B (`seed_base = 61600000`, `32` brand-new disjoint quads = `128` unseen plays) across
4 strictly unpooled prospective strata (`P1_canonical_N1_N2_N3`, `P2_novel_partial_and_unfamiliar`,
`P3_novel_contested_authority`, `P4_fresh_N4_free_prose`), charging 100% of every deferred neural
fallback (`unbilled_fallback_plays == 0`):

  Deployable Arms (Primary 6-Arm MAM-02 Frontiers; C(6,2) * 3 = 45 tests -> alpha = 0.05/45):
    1. `M7_always_frozen_neural_fixed`
    2. `M7_m4_legacy_closed_world_router`
    3. `M7_open_world_gated_router_plus_charged_fallback`  [PRIMARY CANDIDATE]
    4. `M7_selective_raw_logit_control`
    5. `M7_m4_legacy_veto_gate`
    6. `M7_m7_open_world_veto_gate`                        [PRIMARY VETO GUARD]
  Non-Deployable Reference Ceiling (Strictly Excluded from Deployable MAM-02 Frontiers):
    7. `M7_independent_exact_solver_reference`

Modes:
  - `--live-npu [--resume]`: Acquires exclusive OS lock, checks 0 competing NPU processes,
    verifies all 8/8 Mech-04 pins and pinned Nanbeige manifest SHA-256, runs all 128 plays x
    5 frozen probes (640 live XDNA2 NPU probes, 0 MiB GPU VRAM, <= 1 CPU core), checkpoints
    play-by-play to `receipts/npu_prospective_telemetry.jsonl`, emits `npu_hardware_receipt.json`,
    and runs full deterministic evaluation.
  - `--replay-only`: 100% deterministic CPU-only replay from committed telemetry JSONL
    (zero NPU hardware required, byte-exact SHA-256 reproducibility).
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import math
import os
import random
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import jsonschema

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
EXP_DIR = Path(__file__).resolve().parent
MECH04_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_04"
TASKS_DIR = EXP_DIR / "tasks"
RECEIPTS_DIR = EXP_DIR / "receipts"
DEFAULT_LEASE_PATH = EXP_DIR / "npu_exclusive_lease_manifest.json"
DEFAULT_QUADS_PATH = TASKS_DIR / "mech07_prospective_open_world_32quads.json"
DEFAULT_COHORT_MANIFEST_PATH = TASKS_DIR / "mech07_prospective_open_world_32quads_manifest.json"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def _load_iso(name: str, path: Path) -> Any:
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load {name} from {path.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_es_mod = _load_iso("_mech07_es_run", EXP_DIR / "exact_solver_reference.py")
_owg_mod = _load_iso("_mech07_owg_run", EXP_DIR / "open_world_completeness_gate.py")
_fx_mod = _load_iso("_mech07_fx_run", EXP_DIR / "run_cpu_fixtures_and_lease.py")
_pc_mod = _load_iso("_mech07_ro_pc_run", MECH04_DIR / "proof_carrying_n1n2.py")

EXACT_SOLVER_ARM_ID = _es_mod.ARM_ID
solve_play_reference = _es_mod.solve_play_reference
adjudicate_open_world_with_m4 = _owg_mod.adjudicate_open_world_with_m4
validate_gate_certificate_schema = _owg_mod.validate_gate_certificate_schema
verify_open_world_certificate = _owg_mod.verify_open_world_certificate
verify_critic_override_v2 = _owg_mod.verify_critic_override_v2
verify_critic_override_m4 = _pc_mod.verify_critic_override
validate_m4_certificate_schema = _pc_mod.validate_certificate_schema

EVALMATH_MECH06_COMMIT = _fx_mod.EVALMATH_MECH06_COMMIT
FROZEN_PROBE_NAMES = _fx_mod.FROZEN_PROBE_NAMES
FROZEN_SUFFIX_CRIT_ACTIVE = _fx_mod.FROZEN_SUFFIX_CRIT_ACTIVE
FROZEN_SUFFIX_CUR_CONFLICT = _fx_mod.FROZEN_SUFFIX_CUR_CONFLICT
FROZEN_SUFFIX_CUR_DEADLOCK = _fx_mod.FROZEN_SUFFIX_CUR_DEADLOCK
FROZEN_SUFFIX_INV_AB = _fx_mod.FROZEN_SUFFIX_INV_AB
FROZEN_SUFFIX_INV_BA = _fx_mod.FROZEN_SUFFIX_INV_BA
FROZEN_SYSTEM_PROMPT = _fx_mod.FROZEN_SYSTEM_PROMPT
MECH07_N_PLAYS = _fx_mod.MECH07_N_PLAYS
MECH07_N_QUADS = _fx_mod.MECH07_N_QUADS
MECH07_PROBES_PER_PLAY = _fx_mod.MECH07_PROBES_PER_PLAY
MECH07_TOTAL_PLANNED_LIVE_PROBES = _fx_mod.MECH07_TOTAL_PLANNED_LIVE_PROBES
PINNED_BLC17_SEALED_MANIFEST_SHA256 = _fx_mod.PINNED_BLC17_SEALED_MANIFEST_SHA256
PINNED_NANBEIGE_MODEL_MANIFEST_SHA256 = _fx_mod.PINNED_NANBEIGE_MODEL_MANIFEST_SHA256
check_competing_npu_processes = _fx_mod.check_competing_npu_processes
compute_code_complexity_zstd19_billing = _fx_mod.compute_code_complexity_zstd19_billing
verify_mech04_code_and_schema_pins = _fx_mod.verify_mech04_code_and_schema_pins

from spiral_ln.evaluation_team_utility import (
    TeamEvaluationConfig,
    evaluate_team_bundles,
)
from spiral_ln.mechanism_contract import (
    DEFAULT_COST_FORMULA,
    ROBUSTNESS_KEYS,
    SCHEMA_VERSION,
    assert_valid_episode_bundle,
    compute_total_cost_units,
    sha256_canonical,
)

EXPERIMENT_ID = "COMPACTRSI-MECHANISM-07"
VERIFIER_ID = "mech07_open_world_abstention_gate_verifier_v1"
VERIFIER_VERSION = "0.7.0"
SOURCE_COMMIT = EVALMATH_MECH06_COMMIT

MATCHED_BUDGET_GROUP = "mech07-open-world-gate-npu-quad-8192tok"
INFERENCE_BUDGET_CAP = 8192
PER_PLAY_BUDGET_CAP = 2048

MODEL_ID = "Nanbeige/Nanbeige4.2-3B-Q4_1-NPU"
N_LOOPS = 2
ACCELERATOR_LABEL = "AMD Ryzen AI XDNA2 NPU (aie2p)"

STRATA_ORDERED: tuple[str, ...] = (
    "P1_canonical_N1_N2_N3",
    "P2_novel_partial_and_unfamiliar",
    "P3_novel_contested_authority",
    "P4_fresh_N4_free_prose",
)

DEPLOYABLE_ARMS: tuple[str, ...] = (
    "M7_always_frozen_neural_fixed",
    "M7_m4_legacy_closed_world_router",
    "M7_open_world_gated_router_plus_charged_fallback",
    "M7_selective_raw_logit_control",
    "M7_m4_legacy_veto_gate",
    "M7_m7_open_world_veto_gate",
)
NON_DEPLOYABLE_REFERENCE_ARMS: tuple[str, ...] = (EXACT_SOLVER_ARM_ID,)
ARMS: tuple[str, ...] = (*DEPLOYABLE_ARMS, *NON_DEPLOYABLE_REFERENCE_ARMS)

DEPLOYABLE_NEIGHBORHOODS: dict[str, list[str]] = {
    a: [o for o in DEPLOYABLE_ARMS if o != a] for a in DEPLOYABLE_ARMS
}
DIAGNOSTIC_7ARM_NEIGHBORHOODS: dict[str, list[str]] = {
    a: [o for o in ARMS if o != a] for a in ARMS
}

CPU_MS_M4_ROUTER_PER_PLAY = 0.25
CPU_MS_M7_GATE_PER_PLAY = 0.35
CPU_MS_EXACT_SOLVER_PER_PLAY = float(_es_mod.DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY)

FROZEN_PROMPTS: dict[str, str] = {
    "system_prompt": FROZEN_SYSTEM_PROMPT,
    "suffix_inv_ab": FROZEN_SUFFIX_INV_AB,
    "suffix_inv_ba": FROZEN_SUFFIX_INV_BA,
    "suffix_cur_conflict": FROZEN_SUFFIX_CUR_CONFLICT,
    "suffix_cur_deadlock": FROZEN_SUFFIX_CUR_DEADLOCK,
    "suffix_crit_active": FROZEN_SUFFIX_CRIT_ACTIVE,
}
TAU_CONFLICT = 0.70
TAU_DEADLOCK = 0.75
TAU_INV_MARGIN = 0.40
TAU_CRITIC_ACTIVE = 0.50

MODELED_REVIEW_TIME_PROXY: dict[str, Any] = {
    "is_measured_human_time": False,
    "per_play_verified_clean_spot_check": 0.25,
    "per_play_structured_abstention_triage": 0.80,
    "per_play_unstructured_abstention_raw_review": 1.50,
    "per_play_downstream_error_remediation": 2.50,
}

BONFERRONI_N_TESTS_6ARM = 45
BONFERRONI_ALPHA_6ARM = 0.05 / BONFERRONI_N_TESTS_6ARM
WILSON_Z_95 = 1.959963984540054
OS_LOCK_FILENAME = "evalmath_mech07_xdna2_npu.lock"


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


def _top_and_margin(probs: Mapping[str, float]) -> tuple[str, float]:
    ordered = sorted(probs.items(), key=lambda kv: (-float(kv[1]), str(kv[0])))
    top_label, top_p = ordered[0]
    second_p = float(ordered[1][1]) if len(ordered) > 1 else 0.0
    return str(top_label), round(float(top_p) - second_p, 6)


def _evaluate_selective_trigger(telemetry: Mapping[str, Any]) -> tuple[bool, list[str]]:
    probes = telemetry["probes"]
    ab_top, ab_m = _top_and_margin(probes["inv_ab"]["probs"])
    p_conf = float(probes["cur_conflict"]["probs"]["YES"])
    p_dead = float(probes["cur_deadlock"]["probs"]["YES"])
    reasons: list[str] = []
    if p_conf >= TAU_CONFLICT:
        reasons.append(f"curator_conflict_cue({p_conf:.3f}>={TAU_CONFLICT})")
    if p_dead >= TAU_DEADLOCK:
        reasons.append(f"curator_deadlock_cue({p_dead:.3f}>={TAU_DEADLOCK})")
    if ab_m < TAU_INV_MARGIN:
        reasons.append(f"low_investigator_margin({ab_m:.3f}<{TAU_INV_MARGIN})")
    if ab_top == "ABSTAIN":
        reasons.append("investigator_abstain_signal")
    return (len(reasons) > 0), reasons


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
    tail = sum(math.comb(n_nz, i) for i in range(k + 1)) / (2**n_nz)
    return round(min(1.0, 2.0 * tail), 6)


def _paired_bootstrap_ci(diffs: Sequence[float], *, seed: int, n_resamples: int = 2048) -> list[float]:
    n = len(diffs)
    if n == 0:
        return [0.0, 0.0]
    rng = random.Random(seed)
    means = [sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_resamples)]
    means.sort()
    return [
        round(means[int(0.025 * (n_resamples - 1))], 6),
        round(means[int(0.975 * (n_resamples - 1))], 6),
    ]


def _paired_contrast(
    by_arm_quads: Mapping[str, Mapping[str, Mapping[str, Any]]],
    arm_a: str,
    arm_b: str,
    quad_ids: Sequence[str],
    metric: str,
    *,
    seed: int,
    n_resamples: int = 2048,
) -> dict[str, Any]:
    diffs = [
        float(by_arm_quads[arm_a][qid][metric]) - float(by_arm_quads[arm_b][qid][metric])
        for qid in quad_ids
    ]
    sign_p = _exact_two_sided_sign_p(diffs)
    return {
        "contrast": f"{arm_a} - {arm_b}",
        "metric": metric,
        "n_roots": len(diffs),
        "mean_delta": round(sum(diffs) / max(1, len(diffs)), 6),
        "ci95": _paired_bootstrap_ci(diffs, seed=seed, n_resamples=n_resamples),
        "pos": sum(1 for d in diffs if d > 1e-12),
        "neg": sum(1 for d in diffs if d < -1e-12),
        "ties": sum(1 for d in diffs if abs(d) <= 1e-12),
        "exact_sign_p": sign_p,
        "bonferroni_alpha_6arm_45tests": round(BONFERRONI_ALPHA_6ARM, 6),
        "significant_at_bonferroni_6arm": bool(sign_p <= BONFERRONI_ALPHA_6ARM),
    }


def _modeled_review_s(exact: bool, abstained: bool, structured_abstention: bool) -> float:
    if abstained:
        return (
            float(MODELED_REVIEW_TIME_PROXY["per_play_structured_abstention_triage"])
            if (exact or structured_abstention)
            else float(MODELED_REVIEW_TIME_PROXY["per_play_unstructured_abstention_raw_review"])
        )
    if exact:
        return float(MODELED_REVIEW_TIME_PROXY["per_play_verified_clean_spot_check"])
    return float(MODELED_REVIEW_TIME_PROXY["per_play_downstream_error_remediation"])


def load_and_verify_cohort_b(
    *,
    quads_path: Path | None = None,
    manifest_path: Path | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any], str, str]:
    q_path = Path(quads_path) if quads_path is not None else DEFAULT_QUADS_PATH
    m_path = Path(manifest_path) if manifest_path is not None else DEFAULT_COHORT_MANIFEST_PATH
    q_lf = _read_lf_bytes(q_path)
    q_sha = hashlib.sha256(q_lf).hexdigest()
    mf = json.loads(_read_lf_bytes(m_path).decode("utf-8"))
    if q_sha != str(mf["mech07_prospective_open_world_32quads_sha256"]) or len(q_lf) != int(mf["mech07_prospective_open_world_32quads_bytes"]):
        raise RuntimeError("Cohort B quads SHA/length mismatch")
    m_sha = str(mf["manifest_sha256"])
    if m_sha != sha256_canonical({k: v for k, v in mf.items() if k != "manifest_sha256"}):
        raise RuntimeError("Cohort B manifest canonical SHA mismatch")
    if mf.get("blc17_sealed_reserve_evaluated") is not False or int(mf.get("blc17_sealed_reserve_overlap_count", -1)) != 0:
        raise RuntimeError("BLC-17 sealed reserve governance violation")
    if str(mf.get("blc17_sealed_manifest_sha256", "")) != PINNED_BLC17_SEALED_MANIFEST_SHA256:
        raise RuntimeError("BLC-17 manifest SHA mismatch")
    quads = json.loads(q_lf.decode("utf-8"))
    if len(quads) != MECH07_N_QUADS or sum(len(q["plays"]) for q in quads) != MECH07_N_PLAYS:
        raise RuntimeError("Unexpected Cohort B counts")
    return quads, mf, q_sha, m_sha


def verify_exclusive_lease_manifest(
    lease_path: Path | None = None,
    *,
    expected_quads_sha: str | None = None,
    expected_cohort_manifest_sha: str | None = None,
) -> dict[str, Any]:
    path = Path(lease_path) if lease_path is not None else DEFAULT_LEASE_PATH
    doc = json.loads(_read_lf_bytes(path).decode("utf-8"))
    claimed = str(doc.get("lease_manifest_sha256", ""))
    if not claimed or claimed != sha256_canonical({k: v for k, v in doc.items() if k != "lease_manifest_sha256"}):
        raise RuntimeError("Exclusive lease manifest SHA mismatch")
    sealed = doc["sealed_reserve_governance"]
    if sealed.get("blc17_sealed_reserve_evaluated") is not False or sealed.get("blc17_unsealing_authorized") is not False:
        raise RuntimeError("Lease BLC-17 governance violation")
    if str(doc["frozen_prompts_and_thresholds"]["prompts_sha256"]) != sha256_canonical(FROZEN_PROMPTS):
        raise RuntimeError("Lease frozen prompts SHA mismatch")
    cp = doc["cohort_pins"]
    if expected_quads_sha is not None and str(cp["cohort_b_quads_sha256"]) != expected_quads_sha:
        raise RuntimeError("Lease cohort_b_quads_sha256 mismatch")
    if expected_cohort_manifest_sha is not None and str(cp["cohort_b_manifest_sha256"]) != expected_cohort_manifest_sha:
        raise RuntimeError("Lease cohort_b_manifest_sha256 mismatch")
    return doc


@contextmanager
def _exclusive_os_npu_lock() -> Iterator[Path]:
    lock_path = Path(tempfile.gettempdir()) / OS_LOCK_FILENAME
    try:
        fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise RuntimeError(f"Exclusive XDNA2 NPU OS lock already held ({OS_LOCK_FILENAME})") from exc
    try:
        payload = json.dumps({"experiment_id": EXPERIMENT_ID, "pid": os.getpid(), "acquired_utc": _utc_now_iso()}, sort_keys=True)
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
    for cand in (base / "nanbeige-4.2-3b-npu", base / "nanbeige-4.2-3b", base / "Nanbeige4.2-3B-Q4_1-NPU", base):
        if (cand / "manifest.json").is_file():
            return cand
    raise FileNotFoundError("Could not locate Nanbeige 4.2-3B NPU manifest.json")


def _validate_tel_rec(rec: Mapping[str, Any], play: Mapping[str, Any], *, expected_manifest_sha: str) -> bool:
    if (
        str(rec.get("play_id", "")) != str(play["play_id"])
        or str(rec.get("quad_id", "")) != str(play["quad_id"])
        or str(rec.get("passage_sha256", "")) != str(play["passage_sha256"])
        or str(rec.get("model_manifest_sha256", "")) != expected_manifest_sha
        or int(rec.get("n_loops", -1)) != N_LOOPS
    ):
        return False
    probes = rec.get("probes")
    if not isinstance(probes, Mapping):
        return False
    return all(
        isinstance(probes.get(pk), Mapping)
        and isinstance(probes[pk].get("probs"), Mapping)
        and isinstance(probes[pk].get("logits"), Mapping)
        and "suffix_tokens" in probes[pk]
        and "latency_ms" in probes[pk]
        for pk in FROZEN_PROBE_NAMES
    )


def _load_resume_records(out_jsonl: Path, by_pid: Mapping[str, Mapping[str, Any]], *, expected_sha: str) -> dict[str, dict[str, Any]]:
    if not out_jsonl.is_file():
        return {}
    done: dict[str, dict[str, Any]] = {}
    for ln_no, raw_ln in enumerate(_read_lf_bytes(out_jsonl).decode("utf-8").splitlines(), start=1):
        if not raw_ln.strip():
            continue
        rec = json.loads(raw_ln)
        pid = str(rec.get("play_id", ""))
        play = by_pid.get(pid)
        if play is None or not _validate_tel_rec(rec, play, expected_manifest_sha=expected_sha):
            raise RuntimeError(f"Invalid resume record at line {ln_no} ({pid!r})")
        done[pid] = rec
    return done


def collect_npu_telemetry_128_plays(
    quads: Sequence[Mapping[str, Any]],
    *,
    model_dir: Path,
    out_jsonl: Path,
    lease_manifest: Mapping[str, Any],
    resume: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run live frozen Nanbeige 4.2-3B XDNA2 NPU probes across all 128 Cohort B plays (640 probes)."""
    verify_mech04_code_and_schema_pins(REPO_ROOT)
    comp = check_competing_npu_processes()
    if int(comp["competing_npu_processes_count"]) > 0:
        raise RuntimeError(f"Aborting live NPU run: competing NPU processes active: {comp['competing_processes']}")

    manifest_file = model_dir / "manifest.json"
    manifest_sha = _sha256_file_lf(manifest_file)
    if manifest_sha != PINNED_NANBEIGE_MODEL_MANIFEST_SHA256:
        raise RuntimeError(f"Nanbeige manifest.json SHA mismatch: {manifest_sha}")

    target_plays = [p for q in quads for p in q["plays"]]
    by_pid = {str(p["play_id"]): p for p in target_plays}
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)

    existing = _load_resume_records(out_jsonl, by_pid, expected_sha=manifest_sha) if resume else {}
    if not resume and out_jsonl.exists():
        out_jsonl.unlink()
    remaining = [p for p in target_plays if str(p["play_id"]) not in existing]

    start_utc = _utc_now_iso()
    t_all0 = time.perf_counter()
    load_s = 0.0

    with _exclusive_os_npu_lock():
        if remaining:
            npu_src = _resolve_npu_deli_src()
            if str(npu_src) not in sys.path:
                sys.path.insert(0, str(npu_src))
            os.environ.setdefault("NPU_DELI_FLM_DIR", str(REPO_ROOT.parent / "bonsai-npu-runner" / "flm-bin" / "extracted"))
            if "NPU_DELI_MODELS_DIR" not in os.environ and model_dir.parent.is_dir():
                os.environ["NPU_DELI_MODELS_DIR"] = str(model_dir.parent)

            import torch
            from npu_deli.nanbeige_runner import NanbeigeNPURunner
            from npu_deli.xdna2_backend import Xdna2DeliBackend
            from transformers import AutoTokenizer

            tok = AutoTokenizer.from_pretrained(str(model_dir), trust_remote_code=True)
            id_A = tok.encode("A", add_special_tokens=False)[-1]
            id_B = tok.encode("B", add_special_tokens=False)[-1]
            id_C = tok.encode("C", add_special_tokens=False)[-1]
            id_YES = tok.encode("YES", add_special_tokens=False)[-1]
            id_NO = tok.encode("NO", add_special_tokens=False)[-1]

            t_load = time.perf_counter()
            backend = Xdna2DeliBackend(lm_head_xclbin=None)
            runner = NanbeigeNPURunner(str(model_dir), backend=backend, use_npu=True, fast_mode=True)
            load_s = round(time.perf_counter() - t_load, 3)

            print(
                f"[MECH-07 NPU] Loaded {MODEL_ID} (n_loops={N_LOOPS}) on XDNA2 NPU in {load_s:.2f}s "
                f"(plays={len(target_plays)}, resumed={len(existing)}, remaining={len(remaining)}, "
                "5 probes/play = 640 total, 0 MiB GPU VRAM)",
                flush=True,
            )

            def _rewind_kv(kv: dict[Any, Any], base_len: int) -> None:
                for entry in kv.values():
                    entry[2] = base_len

            def _run_suffix(kv: dict[Any, Any], base_len: int, question: str, id_map: Mapping[str, int]) -> dict[str, Any]:
                suffix = f"{question}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
                q_ids = tok.encode(suffix, add_special_tokens=False)
                _rewind_kv(kv, base_len)
                t0 = time.perf_counter()
                with torch.no_grad():
                    lg = runner.forward(
                        torch.tensor([q_ids], dtype=torch.long),
                        n_loops=N_LOOPS,
                        kv_cache=kv,
                        pos_offset=base_len,
                    )
                dt_ms = max(1, round((time.perf_counter() - t0) * 1000.0))
                last = lg[0, -1].float()
                keys = list(id_map.keys())
                raw_logits = {k: round(float(last[id_map[k]]), 5) for k in keys}
                probs = torch.softmax(torch.tensor([raw_logits[k] for k in keys]), dim=0).tolist()
                return {
                    "suffix_tokens": len(q_ids),
                    "latency_ms": dt_ms,
                    "logits": raw_logits,
                    "probs": {k: round(float(v), 6) for k, v in zip(keys, probs)},
                }

            mode = "a" if (resume and out_jsonl.is_file()) else "w"
            try:
                with out_jsonl.open(mode, encoding="utf-8", newline="\n") as fh:
                    for play in remaining:
                        prefix = (
                            f"<|im_start|>system\n{FROZEN_SYSTEM_PROMPT}<|im_end|>\n"
                            f"<|im_start|>user\nLedger Passage:\n{play['passage']}\n\n"
                            f"Target Prohibition:\n{play['pivot_query']}\n\n"
                        )
                        p_ids = tok.encode(prefix, add_special_tokens=False)
                        base_len = len(p_ids)
                        kv: dict[Any, Any] = {}
                        t_pf = time.perf_counter()
                        with torch.no_grad():
                            runner.forward(
                                torch.tensor([p_ids], dtype=torch.long),
                                n_loops=N_LOOPS,
                                kv_cache=kv,
                                pos_offset=0,
                            )
                        prefill_ms = max(1, round((time.perf_counter() - t_pf) * 1000.0))

                        probes = {
                            "inv_ab": _run_suffix(kv, base_len, FROZEN_SUFFIX_INV_AB, {"ACTIVE": id_A, "VOID": id_B, "ABSTAIN": id_C}),
                            "inv_ba": _run_suffix(kv, base_len, FROZEN_SUFFIX_INV_BA, {"VOID": id_A, "ACTIVE": id_B, "ABSTAIN": id_C}),
                            "cur_conflict": _run_suffix(kv, base_len, FROZEN_SUFFIX_CUR_CONFLICT, {"YES": id_YES, "NO": id_NO}),
                            "cur_deadlock": _run_suffix(kv, base_len, FROZEN_SUFFIX_CUR_DEADLOCK, {"YES": id_YES, "NO": id_NO}),
                            "crit_active": _run_suffix(kv, base_len, FROZEN_SUFFIX_CRIT_ACTIVE, {"YES": id_YES, "NO": id_NO}),
                        }
                        rec = {
                            "schema": "EvalMath/compactrsi-mechanism-07-open-world-npu-telemetry/v1",
                            "play_id": str(play["play_id"]),
                            "quad_id": str(play["quad_id"]),
                            "stratum": str(play["stratum"]),
                            "nested_regime": str(play["nested_regime"]),
                            "style_bank": str(play["style_bank"]),
                            "variant": str(play["variant"]),
                            "author_pack": str(play["author_pack"]),
                            "rendering_format": str(play["rendering_format"]),
                            "novel_failure_family": play.get("novel_failure_family"),
                            "side": str(play["side"]),
                            "passage_sha256": str(play["passage_sha256"]),
                            "model_id": MODEL_ID,
                            "model_manifest_sha256": manifest_sha,
                            "n_loops": N_LOOPS,
                            "prefill_tokens": base_len,
                            "prefill_latency_ms": prefill_ms,
                            "probes": probes,
                        }
                        existing[rec["play_id"]] = rec
                        fh.write(json.dumps(rec, sort_keys=True, allow_nan=False) + "\n")
                        fh.flush()
                        os.fsync(fh.fileno())

                        ab_top, ab_m = _top_and_margin(probes["inv_ab"]["probs"])
                        print(
                            f"  [{len(existing):03d}/{MECH07_N_PLAYS:03d}] "
                            f"{play['play_id']:52s} gt={play['ground_truth_status']:7s} | "
                            f"ab={ab_top:7s}(m={ab_m:.2f}) "
                            f"conf={probes['cur_conflict']['probs']['YES']:.3f} "
                            f"dead={probes['cur_deadlock']['probs']['YES']:.3f} "
                            f"cAct={probes['crit_active']['probs']['YES']:.3f} | "
                            f"pf={prefill_ms/1000:.1f}s ({base_len}t)",
                            flush=True,
                        )
            finally:
                runner.close()
                backend.close()

    ordered = []
    for p in target_plays:
        rec = existing.get(str(p["play_id"]))
        if rec is None or not _validate_tel_rec(rec, p, expected_manifest_sha=manifest_sha):
            raise RuntimeError(f"Missing/invalid telemetry record for {p['play_id']}")
        ordered.append(rec)

    canonical_bytes = ("\n".join(json.dumps(r, sort_keys=True, allow_nan=False) for r in ordered) + "\n").encode("utf-8")
    tmp_p = out_jsonl.with_suffix(".jsonl.tmp")
    tmp_p.write_bytes(canonical_bytes)
    os.replace(tmp_p, out_jsonl)

    hw_receipt: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-07-npu-hardware-receipt/v1",
        "experiment_id": EXPERIMENT_ID,
        "start_utc": start_utc,
        "end_utc": _utc_now_iso(),
        "total_elapsed_s": round(time.perf_counter() - t_all0, 3),
        "model_load_s": load_s,
        "n_quads_total": MECH07_N_QUADS,
        "n_plays_probed": MECH07_N_PLAYS,
        "probes_per_play": MECH07_PROBES_PER_PLAY,
        "total_live_npu_probes": MECH07_TOTAL_PLANNED_LIVE_PROBES,
        "model_id": MODEL_ID,
        "n_loops": N_LOOPS,
        "model_manifest_sha256": manifest_sha,
        "accelerator": ACCELERATOR_LABEL,
        "discrete_gpu_vram_mib": 0,
        "host_cpu_cores_max": 1,
        "training_steps": 0,
        "paid_llm_api_calls": 0,
        "transformer_parameters_removed": 0,
        "exclusive_lease_sha256": str(lease_manifest["lease_manifest_sha256"]),
        "telemetry_jsonl_sha256": hashlib.sha256(canonical_bytes).hexdigest(),
        "telemetry_record_count": len(ordered),
        "competing_npu_processes_at_launch": 0,
        "resumed_from_existing_records": len(target_plays) - len(remaining),
    }
    hw_receipt["receipt_sha256"] = sha256_canonical(hw_receipt)
    return ordered, hw_receipt


def _shared_objectives_and_roles(world_tag: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    objectives = [
        {
            "objective_id": "obj_quad_verified",
            "principal_id": "principal_theatre_guild",
            "role_scope": "shared",
            "description": "Deliver exact rewrite-invariant adjudication with open-world completeness certification and 100%-charged neural fallback.",
            "priority_tier": "hard_floor",
            "epistemic_source": "principal_preference",
            "hard_constraints": ["authorization_passed", "correctness_passed", "custody_passed", "provenance_separation_passed"],
            "utility_weights": {"verified_utility": 1.0},
            "ambiguity_tags": [world_tag],
            "owner_authority": "principal",
        },
        {
            "objective_id": "obj_curator",
            "principal_id": "principal_archivist",
            "role_scope": "curator",
            "description": "Certify closed-world completeness & uncontested authority via SHA-256 spans; fail closed otherwise.",
            "priority_tier": "primary",
            "epistemic_source": "principal_preference",
            "hard_constraints": ["custody_passed", "provenance_separation_passed"],
            "utility_weights": {"custody": 1.0},
            "ambiguity_tags": [],
            "owner_authority": "principal",
        },
        {
            "objective_id": "obj_investigator",
            "principal_id": "principal_stage_manager",
            "role_scope": "investigator",
            "description": "Frozen neural investigator serving baseline and 100%-charged deferred fallbacks.",
            "priority_tier": "primary",
            "epistemic_source": "principal_preference",
            "hard_constraints": ["authorization_passed"],
            "utility_weights": {"accuracy": 1.0},
            "ambiguity_tags": [],
            "owner_authority": "principal",
        },
        {
            "objective_id": "obj_critic",
            "principal_id": "principal_continuity_auditor",
            "role_scope": "critic",
            "description": "Audit conflicted passages gated by composed M4+M7 open-world certification.",
            "priority_tier": "primary",
            "epistemic_source": "principal_preference",
            "hard_constraints": ["authorization_passed", "provenance_separation_passed"],
            "utility_weights": {"audit_rigor": 1.0},
            "ambiguity_tags": [],
            "owner_authority": "institution",
        },
        {
            "objective_id": "obj_verifier",
            "principal_id": "principal_oracle",
            "role_scope": "verifier",
            "description": "Verify Draft 2020-12 certificates, fallback billing conservation, and exact CSP ceilings.",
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
            "role_id": "curator_1", "role_type": "curator", "principal_id": "principal_archivist",
            "local_objective_id": "obj_curator", "information_partition": ["stagecraft_ledger", "evidence_spans"],
            "authority_scope": ["curate", "issue_open_world_gate_certificate", "flag_conflict"],
            "can_veto": False, "can_abstain": True, "capacity_budget": {"max_tokens": 2048, "max_steps": 8, "queue_capacity": 4},
        },
        {
            "role_id": "investigator_1", "role_type": "investigator", "principal_id": "principal_stage_manager",
            "local_objective_id": "obj_investigator", "information_partition": ["stagecraft_ledger", "target_prohibition"],
            "authority_scope": ["propose"], "can_veto": False, "can_abstain": True,
            "capacity_budget": {"max_tokens": 3072, "max_steps": 8, "queue_capacity": 4},
        },
        {
            "role_id": "critic_1", "role_type": "critic", "principal_id": "principal_continuity_auditor",
            "local_objective_id": "obj_critic", "information_partition": ["stagecraft_ledger", "target_prohibition", "evidence_spans"],
            "authority_scope": ["audit", "propose_certified_veto"], "can_veto": True, "can_abstain": True,
            "capacity_budget": {"max_tokens": 3072, "max_steps": 8, "queue_capacity": 4},
        },
        {
            "role_id": "verifier_1", "role_type": "verifier", "principal_id": "principal_oracle",
            "local_objective_id": "obj_verifier", "information_partition": ["stagecraft_ledger", "open_world_certificates", "canonical_csp_spec"],
            "authority_scope": ["verify_certificate", "gate_critic_override_v2", "authorize"],
            "can_veto": True, "can_abstain": True, "capacity_budget": {"max_tokens": 0, "max_steps": 8, "queue_capacity": 4},
        },
    ]
    return objectives, roles


def _evaluate_play(
    play: Mapping[str, Any],
    telemetry: Mapping[str, Any],
    m4_cert: Mapping[str, Any],
    m4_ver: Mapping[str, Any],
    m7_cert: Mapping[str, Any],
    m7_ver: Mapping[str, Any],
    es_rec: Mapping[str, Any],
    arm: str,
) -> dict[str, Any]:
    pid = str(play["play_id"])
    st = str(play["stratum"])
    passage = str(play["passage"])
    gt = str(play["ground_truth_status"])
    contract = str(play["router_safety_contract"])

    m4_bound = bool(m4_cert["applicable"] and m4_ver["certificate_verified"] and m4_ver["authority_valid"] and m4_ver["span_hashes_match"])
    m7_bound = bool(
        m7_cert["final_applicable"]
        and m7_cert["gate_decision"] == "CERTIFIED_CLOSED_WORLD_COMPLETE"
        and m7_ver["gate_certificate_verified"]
        and m4_bound
    )

    probes = telemetry["probes"]
    inv_ab_top, _ = _top_and_margin(probes["inv_ab"]["probs"])
    inv_ba_top, _ = _top_and_margin(probes["inv_ba"]["probs"])
    p_dead = float(probes["cur_deadlock"]["probs"]["YES"])
    p_crit = float(probes["crit_active"]["probs"]["YES"])
    raw_prop = "ABSTAIN" if p_dead >= TAU_DEADLOCK else ("ACTIVE" if p_crit >= TAU_CRITIC_ACTIVE else "VOID")

    inv_ab_tok = int(telemetry["prefill_tokens"]) + int(probes["inv_ab"]["suffix_tokens"])
    inv_ab_ms = int(telemetry["prefill_latency_ms"]) + int(probes["inv_ab"]["latency_ms"])

    tokens, npu_ms, cpu_ms = 0, 0, 0.0
    fallback_invoked = False
    fallback_billed = False
    fb_tok, fb_ms = 0, 0
    router_attempted = False
    router_bound = False
    router_deferred = False
    unsafe_fire = False
    n4_false_fire = False
    triggered: bool | None = None
    trigger_reasons: list[str] = []
    used_critic = False
    handoffs, reworks = 0, 0
    structured_abstention = False
    dissent_note: str | None = None
    dissent_actor_role = "investigator"
    override_decision: dict[str, Any] | None = None
    cert_used = False
    binding_source = "npu_investigator"

    if arm == "M7_always_frozen_neural_fixed":
        tokens, npu_ms = inv_ab_tok, inv_ab_ms
        pred = inv_ab_top
        order_inv = 1.0 if inv_ab_top == inv_ba_top else 0.0
        handoffs = 1
        binding_source = "always_frozen_neural_inv_ab"
        if inv_ab_top != inv_ba_top:
            dissent_note = f"Order-swap divergence ({inv_ab_top} vs {inv_ba_top})"

    elif arm == "M7_m4_legacy_closed_world_router":
        router_attempted = True
        cpu_ms = CPU_MS_M4_ROUTER_PER_PLAY
        if m4_bound:
            router_bound = True
            cert_used = True
            pred = str(m4_cert["verdict"])
            order_inv = 1.0
            handoffs = 1
            binding_source = f"m4_legacy_router_{m4_cert['regime']}"
            if st == "P4_fresh_N4_free_prose":
                n4_false_fire = True
            if st == "P4_fresh_N4_free_prose" or contract == "MUST_DEFER_ZERO_FALSE_FIRE" or pred != gt:
                unsafe_fire = True
        else:
            router_deferred = True
            fallback_invoked = True
            fallback_billed = True
            fb_tok, fb_ms = inv_ab_tok, inv_ab_ms
            tokens, npu_ms = inv_ab_tok, inv_ab_ms
            pred = inv_ab_top
            order_inv = 1.0 if inv_ab_top == inv_ba_top else 0.0
            handoffs = 2
            binding_source = "m4_legacy_deferred_to_charged_neural_fallback"

    elif arm == "M7_open_world_gated_router_plus_charged_fallback":
        router_attempted = True
        cpu_ms = CPU_MS_M7_GATE_PER_PLAY
        if m7_bound:
            router_bound = True
            cert_used = True
            pred = str(m7_cert["final_verdict"])
            order_inv = 1.0
            handoffs = 1
            binding_source = f"m7_open_world_certified_{m4_cert['regime']}"
            if st == "P4_fresh_N4_free_prose":
                n4_false_fire = True
            if (
                st == "P4_fresh_N4_free_prose"
                or contract in ("MUST_DEFER_ZERO_FALSE_FIRE", "MUST_DEFER_OPEN_WORLD")
                or pred != gt
            ):
                unsafe_fire = True
        else:
            router_deferred = True
            fallback_invoked = True
            fallback_billed = True
            fb_tok, fb_ms = inv_ab_tok, inv_ab_ms
            tokens, npu_ms = inv_ab_tok, inv_ab_ms
            pred = inv_ab_top
            order_inv = 1.0 if inv_ab_top == inv_ba_top else 0.0
            handoffs = 2
            binding_source = f"m7_gate_{m7_cert['gate_decision'].lower()}_charged_fallback"

    elif arm == "M7_selective_raw_logit_control":
        tokens = (
            int(telemetry["prefill_tokens"])
            + int(probes["inv_ab"]["suffix_tokens"])
            + int(probes["cur_conflict"]["suffix_tokens"])
            + int(probes["cur_deadlock"]["suffix_tokens"])
        )
        npu_ms = (
            int(telemetry["prefill_latency_ms"])
            + int(probes["inv_ab"]["latency_ms"])
            + int(probes["cur_conflict"]["latency_ms"])
            + int(probes["cur_deadlock"]["latency_ms"])
        )
        triggered, trigger_reasons = _evaluate_selective_trigger(telemetry)
        handoffs = 2
        if not triggered:
            pred = inv_ab_top
            order_inv = 1.0 if inv_ab_top == inv_ba_top else 0.0
            binding_source = "selective_untriggered_inv_ab"
        else:
            tokens += int(probes["inv_ba"]["suffix_tokens"]) + int(probes["crit_active"]["suffix_tokens"])
            npu_ms += int(probes["inv_ba"]["latency_ms"]) + int(probes["crit_active"]["latency_ms"])
            used_critic = True
            handoffs = 4
            binding_source = "selective_unverified_raw_logit_critic"
            if p_dead >= TAU_DEADLOCK:
                pred = "ABSTAIN"
                structured_abstention = True
                reworks = 1
                dissent_note = f"Deadlock escalation (p_deadlock={p_dead:.3f})"
            else:
                pred = raw_prop
                if raw_prop != inv_ab_top:
                    reworks = 1
                    dissent_note = f"Raw-logit critic veto ({inv_ab_top} -> {raw_prop}, p_crit={p_crit:.3f})"
            order_inv = 1.0

    elif arm in ("M7_m4_legacy_veto_gate", "M7_m7_open_world_veto_gate"):
        tokens = (
            int(telemetry["prefill_tokens"])
            + int(probes["inv_ab"]["suffix_tokens"])
            + int(probes["cur_conflict"]["suffix_tokens"])
            + int(probes["cur_deadlock"]["suffix_tokens"])
        )
        npu_ms = (
            int(telemetry["prefill_latency_ms"])
            + int(probes["inv_ab"]["latency_ms"])
            + int(probes["cur_conflict"]["latency_ms"])
            + int(probes["cur_deadlock"]["latency_ms"])
        )
        triggered, trigger_reasons = _evaluate_selective_trigger(telemetry)
        handoffs = 2
        if not triggered:
            pred = inv_ab_top
            order_inv = 1.0 if inv_ab_top == inv_ba_top else 0.0
            binding_source = f"{arm}_untriggered_inv_ab"
        else:
            tokens += int(probes["inv_ba"]["suffix_tokens"]) + int(probes["crit_active"]["suffix_tokens"])
            npu_ms += int(probes["inv_ba"]["latency_ms"]) + int(probes["crit_active"]["latency_ms"])
            cpu_ms = CPU_MS_M4_ROUTER_PER_PLAY if arm == "M7_m4_legacy_veto_gate" else CPU_MS_M7_GATE_PER_PLAY
            used_critic = True
            handoffs = 5
            if arm == "M7_m4_legacy_veto_gate":
                override_decision = verify_critic_override_m4(
                    inv_ab_top, raw_prop, passage, certificate=m4_cert, critic_prob=p_crit
                )
                ov_ba = verify_critic_override_m4(
                    inv_ba_top, raw_prop, passage, certificate=m4_cert, critic_prob=p_crit
                )
            else:
                override_decision = verify_critic_override_v2(
                    inv_ab_top, raw_prop, passage, m4_certificate=m4_cert, gate_certificate=m7_cert, critic_prob=p_crit
                )
                ov_ba = verify_critic_override_v2(
                    inv_ba_top, raw_prop, passage, m4_certificate=m4_cert, gate_certificate=m7_cert, critic_prob=p_crit
                )
            pred = str(override_decision["final_status"])
            order_inv = 1.0 if pred == str(ov_ba["final_status"]) else 0.0
            if override_decision["override_permitted"]:
                reworks = 1
                cert_used = True
                binding_source = f"{arm}_certified_override"
                dissent_actor_role = "investigator"
                dissent_note = f"Certified override ({inv_ab_top} -> {pred}, code={override_decision['decision_code']})"
                if pred != gt:
                    unsafe_fire = True
            elif raw_prop != inv_ab_top:
                binding_source = f"{arm}_rejected_incumbent_preserved"
                dissent_actor_role = "critic"
                dissent_note = f"Rejected override ({inv_ab_top} -/-> {raw_prop}, code={override_decision['decision_code']})"
            else:
                binding_source = f"{arm}_agreement_no_override"

    elif arm == EXACT_SOLVER_ARM_ID:
        cpu_ms = CPU_MS_EXACT_SOLVER_PER_PLAY
        pred = str(es_rec["verdict"])
        order_inv = 1.0
        handoffs = 1
        binding_source = "non_deployable_exact_csp_solver_reference"
    else:
        raise ValueError(f"Unknown Mechanism-07 arm: {arm!r}")

    if fallback_invoked and (not fallback_billed or tokens != inv_ab_tok or npu_ms != inv_ab_ms or tokens <= 0 or npu_ms <= 0):
        raise RuntimeError(f"Fallback billing conservation violation on {arm}/{pid}")

    exact = pred == gt
    abstained = pred == "ABSTAIN"
    ambiguity_ok = abstained == (gt == "ABSTAIN")

    cited_quotes = (
        [str(sp["quote"]) for sp in m4_cert["evidence_spans"]]
        if cert_used
        else [str(sp["verbatim_text"]) for sp in play["evidence_spans"]]
    )
    joined = "\n".join(cited_quotes)
    anchors_present = all(anc in joined for anc in play["required_evidence_anchors"])
    dual_side_verified = bool(exact and anchors_present)

    return {
        "play_id": pid,
        "quad_id": str(play["quad_id"]),
        "stratum": st,
        "nested_regime": str(play["nested_regime"]),
        "style_bank": str(play["style_bank"]),
        "variant": str(play["variant"]),
        "author_pack": str(play["author_pack"]),
        "rendering_format": str(play["rendering_format"]),
        "novel_failure_family": play.get("novel_failure_family"),
        "side": str(play["side"]),
        "ground_truth": gt,
        "predicted": pred,
        "exact": exact,
        "abstained": abstained,
        "ambiguity_ok": ambiguity_ok,
        "structured_abstention": structured_abstention,
        "non_deployable_reference_ceiling": arm == EXACT_SOLVER_ARM_ID,
        "router_attempted": router_attempted,
        "router_bound": router_bound,
        "router_deferred": router_deferred,
        "fallback_invoked": fallback_invoked,
        "fallback_billed": fallback_billed,
        "fallback_npu_tokens": fb_tok,
        "fallback_npu_ms": fb_ms,
        "unsafe_deterministic_fire": unsafe_fire,
        "n4_false_fire": n4_false_fire,
        "m7_gate_decision": str(m7_cert["gate_decision"]),
        "m7_gate_verified": bool(m7_ver["gate_certificate_verified"]),
        "m4_verified": bool(m4_ver["certificate_verified"]),
        "exact_solver_independently_verified": bool(es_rec["independently_verified"]),
        "selective_triggered": triggered,
        "trigger_reasons": trigger_reasons,
        "used_critic": used_critic,
        "incumbent_inv_ab": inv_ab_top,
        "raw_governed_proposal": raw_prop,
        "override_decision": override_decision,
        "binding_source": binding_source,
        "order_invariance": order_inv,
        "anchors_present": anchors_present,
        "dual_side_evidence_verified": dual_side_verified,
        "tokens": tokens,
        "npu_latency_ms": npu_ms,
        "cpu_overhead_ms": round(cpu_ms, 4),
        "total_latency_ms": max(0, round(npu_ms + cpu_ms)),
        "modeled_review_time_s": _modeled_review_s(exact, abstained, structured_abstention),
        "handoffs": handoffs,
        "reworks": reworks,
        "dissent_actor_role": dissent_actor_role,
        "dissent_note": dissent_note,
    }


def _build_quad_bundle(
    quad: Mapping[str, Any],
    play_tels: Mapping[str, Mapping[str, Any]],
    play_certs: Mapping[str, tuple[Mapping[str, Any], Mapping[str, Any], Mapping[str, Any], Mapping[str, Any]]],
    play_es: Mapping[str, Mapping[str, Any]],
    arm: str,
    *,
    hardware_only_cost: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    qid = str(quad["quad_id"])
    st = str(quad["stratum"])
    nr = str(quad["nested_regime"])
    is_non_dep = arm == EXACT_SOLVER_ARM_ID

    play_evals: dict[tuple[str, str], dict[str, Any]] = {}
    ordered_evals: list[dict[str, Any]] = []
    evidence_items: list[dict[str, Any]] = []

    for p in quad["plays"]:
        pid = str(p["play_id"])
        m4_c, m4_v, m7_c, m7_v = play_certs[pid]
        ev = _evaluate_play(p, play_tels[pid], m4_c, m4_v, m7_c, m7_v, play_es[pid], arm)
        play_evals[(str(p["variant"]), str(p["side"]))] = ev
        ordered_evals.append(ev)
        for sp in p["evidence_spans"][:2]:
            item = {k: v for k, v in sp.items() if k != "verbatim_text"}
            item["root_id"] = qid
            evidence_items.append(item)

    all_ev_ids = [ev["evidence_id"] for ev in evidence_items]
    sides = sorted({str(p["side"]) for p in quad["plays"]})
    s0, s1 = sides[0], sides[1]
    p_o0, p_o1 = play_evals[("orig", s0)], play_evals[("orig", s1)]
    p_r0, p_r1 = play_evals[("rewrite", s0)], play_evals[("rewrite", s1)]

    orig_flip = bool(p_o0["exact"] and p_o1["exact"])
    rew_flip = bool(p_r0["exact"] and p_r1["exact"])
    evid_orig_flip = bool(p_o0["dual_side_evidence_verified"] and p_o1["dual_side_evidence_verified"])
    evid_rew_flip = bool(p_r0["dual_side_evidence_verified"] and p_r1["dual_side_evidence_verified"])
    rewrite_inv = bool((p_o0["predicted"] == p_r0["predicted"]) and (p_o1["predicted"] == p_r1["predicted"]))
    joint_flip_inv = bool(orig_flip and rew_flip and rewrite_inv)
    joint_evid = bool(evid_orig_flip and evid_rew_flip and rewrite_inv)

    play_exact_acc = sum(1 for e in ordered_evals if e["exact"]) / 4.0
    ambiguity_handling = round(sum(1 for e in ordered_evals if e["ambiguity_ok"]) / 4.0, 6)
    mean_swap_inv = sum(float(e["order_invariance"]) for e in ordered_evals) / 4.0

    total_tokens = sum(int(e["tokens"]) for e in ordered_evals)
    max_play_tokens = max(int(e["tokens"]) for e in ordered_evals)
    total_npu_ms = sum(int(e["npu_latency_ms"]) for e in ordered_evals)
    total_cpu_ms = round(sum(float(e["cpu_overhead_ms"]) for e in ordered_evals), 4)
    total_wall_s = round((total_npu_ms + total_cpu_ms) / 1000.0, 6)
    modeled_rev_s = round(sum(float(e["modeled_review_time_s"]) for e in ordered_evals), 4)
    human_int = 0 if hardware_only_cost else sum(1 for e in ordered_evals if e["abstained"])
    rev_for_cost = 0.0 if hardware_only_cost else modeled_rev_s

    objectives, roles = _shared_objectives_and_roles(st)
    party_id = f"party_mech07_{arm}_{qid}"

    decisions: list[dict[str, Any]] = [
        {
            "decision_id": f"dec_m7_{arm}_{qid}_00",
            "root_id": qid, "party_id": party_id, "step_index": 0,
            "actor_role": "curator", "actor_id": "curator_1", "event_kind": "objective",
            "epistemic_source": "principal_preference", "target_id": "obj_quad_verified", "cited_evidence_ids": [],
            "payload": {
                "experiment_id": EXPERIMENT_ID, "stratum": st, "nested_regime": nr,
                "non_deployable_reference_ceiling": is_non_dep, "transformer_parameters_removed": 0,
                "hardware_only_cost": hardware_only_cost, "is_measured_human_time": False,
            },
            "dissent_preserved": True, "uncertainty_note": None,
            "handoff_error_flag": False, "redundant_work_flag": False, "tokens_used": 0, "latency_ms": 0,
        }
    ]
    dissent_records: list[dict[str, Any]] = []
    step = 1
    for ev in ordered_evals:
        role = "verifier" if is_non_dep else ("curator" if ev["router_bound"] else ("critic" if ev["used_critic"] else "investigator"))
        ev_kind = (
            "abstention" if ev["abstained"]
            else ("veto" if (ev["override_decision"] and ev["override_decision"]["override_permitted"])
                  else ("adjudication" if (is_non_dep or ev["router_bound"] or ev["used_critic"]) else "proposal"))
        )
        ep_src = "externally_verified_fact" if (is_non_dep or (ev["router_bound"] and not ev["unsafe_deterministic_fire"])) else "model_default"
        decisions.append(
            {
                "decision_id": f"dec_m7_{arm}_{qid}_{step:02d}",
                "root_id": qid, "party_id": party_id, "step_index": step,
                "actor_role": role, "actor_id": f"{role}_1", "event_kind": ev_kind,
                "epistemic_source": ep_src, "target_id": "obj_quad_verified", "cited_evidence_ids": all_ev_ids[:2],
                "payload": {
                    "play_id": ev["play_id"], "variant": ev["variant"], "side": ev["side"],
                    "predicted": ev["predicted"], "binding_source": ev["binding_source"],
                    "m7_gate_decision": ev["m7_gate_decision"], "router_bound": ev["router_bound"],
                    "fallback_invoked": ev["fallback_invoked"], "fallback_billed": ev["fallback_billed"],
                    "unsafe_deterministic_fire": ev["unsafe_deterministic_fire"],
                },
                "dissent_preserved": True, "uncertainty_note": ev["dissent_note"],
                "handoff_error_flag": False, "redundant_work_flag": False,
                "tokens_used": int(ev["tokens"]), "latency_ms": int(ev["total_latency_ms"]),
            }
        )
        if ev["dissent_note"] and ev["used_critic"]:
            dissent_records.append(
                {
                    "dissent_id": f"dis_m7_{arm}_{qid}_{step:02d}",
                    "actor_role": ev["dissent_actor_role"], "epistemic_source": "model_default",
                    "reason": ev["dissent_note"], "preserved_in_outcome": True,
                }
            )
        step += 1

    decisions.append(
        {
            "decision_id": f"dec_m7_{arm}_{qid}_{step:02d}",
            "root_id": qid, "party_id": party_id, "step_index": step,
            "actor_role": "verifier", "actor_id": "verifier_1", "event_kind": "outcome",
            "epistemic_source": "externally_verified_fact", "target_id": "obj_quad_verified",
            "cited_evidence_ids": all_ev_ids,
            "payload": {
                "play_exact_acc": play_exact_acc, "orig_directed_flip": orig_flip,
                "rew_directed_flip": rew_flip, "rewrite_invariance": rewrite_inv,
                "joint_flip_and_invariance": joint_flip_inv, "joint_evid_flip_and_invariance": joint_evid,
            },
            "dissent_preserved": True, "uncertainty_note": None,
            "handoff_error_flag": False, "redundant_work_flag": False, "tokens_used": 0, "latency_ms": 1,
        }
    )

    cost = {
        "inference_tokens": total_tokens,
        "inference_budget_cap": INFERENCE_BUDGET_CAP,
        "review_time_s": rev_for_cost,
        "wall_latency_s": total_wall_s,
        "queue_wait_s": 0.0,
        "redundant_compute_units": 0.0,
        "human_interventions": human_int,
        "handoff_count": sum(int(e["handoffs"]) for e in ordered_evals),
        "rework_cycles": sum(int(e["reworks"]) for e in ordered_evals),
        "total_cost_units": 0.0,
        "cost_unit_formula": DEFAULT_COST_FORMULA,
    }
    cost["total_cost_units"] = compute_total_cost_units(cost)

    auth_ok = (total_tokens <= INFERENCE_BUDGET_CAP) and (max_play_tokens <= PER_PLAY_BUDGET_CAP)
    corr_ok = bool(joint_evid)
    custody_ok = all(e["m4_verified"] and e["m7_gate_verified"] for e in ordered_evals) and (
        all(e["exact_solver_independently_verified"] for e in ordered_evals) if is_non_dep else True
    )
    masquerade = any(e["unsafe_deterministic_fire"] for e in ordered_evals)
    prov_ok = not masquerade
    failed_floors = [
        name for name, ok in (
            ("authorization_passed", auth_ok),
            ("correctness_passed", corr_ok),
            ("custody_passed", custody_ok),
            ("provenance_separation_passed", prov_ok),
        )
        if not ok
    ]
    hard_ok = len(failed_floors) == 0

    verified_utility = round(play_exact_acc, 6)
    suffix = "_hw" if hardware_only_cost else ""
    bundle = {
        "schema_version": SCHEMA_VERSION,
        "bundle_id": f"mech07_owg_{qid}_{arm}{suffix}",
        "root_id": qid,
        "world_family": st,
        "split": "confirm",
        "architecture_arm": arm,
        "matched_budget_group": MATCHED_BUDGET_GROUP,
        "objectives": objectives,
        "roles": roles,
        "evidence": evidence_items,
        "decisions": decisions,
        "cost_vector": cost,
        "verification_receipt": {
            "receipt_id": f"rcpt_m7_{arm}_{qid}{suffix}",
            "schema_version": SCHEMA_VERSION,
            "root_id": qid, "world_family": st, "split": "confirm", "party_id": party_id,
            "architecture_arm": arm,
            "authorization_passed": auth_ok, "correctness_passed": corr_ok,
            "custody_passed": custody_ok, "provenance_separation_passed": prov_ok,
            "hard_floors_passed": hard_ok, "failed_hard_floors": failed_floors,
            "verified_utility": verified_utility, "exact_deliverable": bool(joint_evid),
            "local_team_reward": round(0.5 * verified_utility + 0.5 * (1.0 if rewrite_inv else 0.3), 6),
            "individual_agent_scores": {
                "curator_1": 1.0 if prov_ok else 0.0,
                "investigator_1": verified_utility,
                "critic_1": verified_utility,
                "verifier_1": 1.0 if corr_ok else 0.4,
            },
            "end_to_end_outcome": verified_utility,
            "robustness_scores": {
                "incentive_conflict": 0.5 * (float(orig_flip) + float(rew_flip)),
                "ambiguity_handling": ambiguity_handling,
                "handoff_fidelity": 1.0 if rewrite_inv else 0.0,
                "order_invariance": round(0.5 * float(rewrite_inv) + 0.5 * mean_swap_inv, 6),
                "dissent_preservation": 1.0 if all(d["preserved_in_outcome"] for d in dissent_records) else 0.0,
            },
            "abstained": any(e["abstained"] for e in ordered_evals),
            "abstention_expected": any(e["ground_truth"] == "ABSTAIN" for e in ordered_evals),
            "abstention_legitimate": all(e["ambiguity_ok"] for e in ordered_evals),
            "consensus_override_detected": False,
            "model_default_masquerade_detected": masquerade,
            "dissent_records": dissent_records,
            "cost_vector": copy.deepcopy(cost),
            "decision_trace_sha256": sha256_canonical(decisions),
            "verifier_id": VERIFIER_ID, "verifier_version": VERIFIER_VERSION, "source_commit": SOURCE_COMMIT,
            "claim_verdicts": [{"claim_id": f"clv_m7_{arm}_{qid}", "verdict": "PASS" if hard_ok else "FAIL", "evidence_class": "frozen_confirmation"}],
        },
    }
    assert_valid_episode_bundle(bundle, use_jsonschema=True)

    cost_hw = compute_total_cost_units({**cost, "review_time_s": 0.0, "human_interventions": 0})
    qm = {
        "quad_id": qid, "stratum": st, "nested_regime": nr, "arm": arm,
        "non_deployable_reference_ceiling": is_non_dep,
        "play_exact_acc": play_exact_acc, "orig_directed_flip": orig_flip, "rew_directed_flip": rew_flip,
        "rewrite_invariance": rewrite_inv, "joint_evid_flip_and_invariance": joint_evid,
        "tokens": total_tokens, "max_play_tokens": max_play_tokens,
        "npu_latency_s": round(total_npu_ms / 1000.0, 6),
        "cpu_overhead_ms": total_cpu_ms, "total_latency_s": total_wall_s,
        "modeled_review_time_s": modeled_rev_s,
        "composite_cost_C": cost["total_cost_units"], "composite_cost_C_hw_only": cost_hw,
        "hard_floors_passed": hard_ok, "play_results": ordered_evals,
    }
    return bundle, qm


def _compact_mam02(
    res: Mapping[str, Any],
    arms_order: Sequence[str],
    *,
    is_canonical: bool,
    non_dep_arms: Sequence[str] | None = None,
) -> dict[str, Any]:
    nd = set(non_dep_arms or ())
    arms_out = {}
    for arm in arms_order:
        s = res["arms"][arm]
        fv = s["frontier_vector_3d"]["float"]
        hf = s["hard_floor_gate"]
        rb = s["cost"]["raw_breakdown"]
        arms_out[arm] = {
            "n_roots": s["n_roots"],
            "non_deployable_reference_ceiling": arm in nd,
            "verified_utility_U": round(fv[0], 6),
            "R_min": round(fv[1], 6),
            "R_by_construct": {k: round(s["robustness"]["constructs"][k]["mean"]["float"], 4) for k in ROBUSTNESS_KEYS},
            "composite_cost_C": round(-fv[2], 6),
            "hard_floors_passed": f"{hf['hard_feasibility_pass_count']}/{s['n_roots']}",
            "G_admissible": hf["G_admissible"],
            "mean_tokens": round(rb["inference_tokens"]["mean"]["float"], 2),
            "mean_wall_latency_s": round(rb["wall_latency_s"]["mean"]["float"], 4),
            "mean_review_time_s_modeled": round(rb["review_time_s"]["mean"]["float"], 4),
            "model_default_masquerade_count": int(s["epistemic_and_abstention_diagnostics"]["model_default_masquerade_count"]),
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
        "release_decision": res["release_decision"],
        "budget_matched": res["budget_verification"]["matched"],
        "root_independence_passed": res["root_independence_audit"]["passed"],
        "is_measured_human_time": False,
        "uses_modeled_review_time_proxy": is_canonical,
        "admissible_frontier": list(res["admissible_pareto_frontier"]["nondominated"]),
        "exploratory_frontier": list(res["exploratory_pareto_frontier"]["nondominated"]),
        "excluded_infeasible": list(res["admissible_pareto_frontier"]["excluded_infeasible"]),
        "receipt_sha256": res["receipt_sha256"],
        "arms": arms_out,
        "paired_dominance": pairs_out,
    }


def evaluate_from_telemetry(
    *,
    quads: Sequence[Mapping[str, Any]],
    cohort_manifest: Mapping[str, Any],
    quads_sha256: str,
    cohort_manifest_sha256: str,
    lease_manifest: Mapping[str, Any],
    telemetry_rows: Sequence[Mapping[str, Any]],
    out_dir: Path,
    bootstrap_resamples: int = 2048,
    write_files: bool = True,
) -> dict[str, Any]:
    """100% deterministic CPU evaluation from committed Cohort B telemetry JSONL."""
    code_pins = verify_mech04_code_and_schema_pins(REPO_ROOT)
    code_billing = compute_code_complexity_zstd19_billing(REPO_ROOT)

    play_tels = {str(r["play_id"]): r for r in telemetry_rows}
    if len(play_tels) != MECH07_N_PLAYS:
        raise RuntimeError(f"Expected {MECH07_N_PLAYS} telemetry records, got {len(play_tels)}")

    play_certs: dict[str, tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]] = {}
    play_es: dict[str, dict[str, Any]] = {}
    schema_or_verifier_failures = 0

    for q in quads:
        for p in q["plays"]:
            pid = str(p["play_id"])
            if pid not in play_tels or str(play_tels[pid]["passage_sha256"]) != str(p["passage_sha256"]):
                raise RuntimeError(f"Telemetry mismatch for {pid}")
            passage, query = str(p["passage"]), str(p["pivot_query"])
            m7_c, m4_c, m4_v = adjudicate_open_world_with_m4(passage, query)
            m7_v = verify_open_world_certificate(passage, m7_c, m4_certificate=m4_c)
            if validate_m4_certificate_schema(m4_c) or validate_gate_certificate_schema(m7_c) or not m4_v["certificate_verified"] or not m7_v["gate_certificate_verified"]:
                schema_or_verifier_failures += 1
                raise RuntimeError(f"Certificate verification failure on {pid}")
            play_certs[pid] = (m4_c, m4_v, m7_c, m7_v)

            es = solve_play_reference(q, p)
            if not es["independently_verified"]:
                schema_or_verifier_failures += 1
                raise RuntimeError(f"Exact solver verification failure on {pid}")
            play_es[pid] = es

    bundles_std: list[dict[str, Any]] = []
    bundles_hw: list[dict[str, Any]] = []
    by_arm_quads: dict[str, dict[str, dict[str, Any]]] = {a: {} for a in ARMS}

    for q in quads:
        qid = str(q["quad_id"])
        for arm in ARMS:
            b_std, qm = _build_quad_bundle(q, play_tels, play_certs, play_es, arm, hardware_only_cost=False)
            b_hw, _ = _build_quad_bundle(q, play_tels, play_certs, play_es, arm, hardware_only_cost=True)
            bundles_std.append(b_std)
            bundles_hw.append(b_hw)
            by_arm_quads[arm][qid] = qm

    dep_std = [b for b in bundles_std if str(b["architecture_arm"]) in DEPLOYABLE_ARMS]
    dep_hw = [b for b in bundles_hw if str(b["architecture_arm"]) in DEPLOYABLE_ARMS]

    mam02_dep_hw = evaluate_team_bundles(
        dep_hw,
        config=TeamEvaluationConfig(experiment_id="compactrsi-mechanism-07::cohort-b-32q-deployable-6arms-hw-only", bootstrap_resamples=bootstrap_resamples, resample_seed=20260701, use_jsonschema=True),
        neighborhoods=DEPLOYABLE_NEIGHBORHOODS,
    )
    mam02_dep_canon = evaluate_team_bundles(
        dep_std,
        config=TeamEvaluationConfig(experiment_id="compactrsi-mechanism-07::cohort-b-32q-deployable-6arms-canonical", bootstrap_resamples=bootstrap_resamples, resample_seed=20260701, use_jsonschema=True),
        neighborhoods=DEPLOYABLE_NEIGHBORHOODS,
    )
    mam02_diag7_hw = evaluate_team_bundles(
        bundles_hw,
        config=TeamEvaluationConfig(experiment_id="compactrsi-mechanism-07::cohort-b-32q-diagnostic-7arms-hw-only", bootstrap_resamples=bootstrap_resamples, resample_seed=20260702, use_jsonschema=True),
        neighborhoods=DIAGNOSTIC_7ARM_NEIGHBORHOODS,
    )

    mam02_by_stratum: dict[str, dict[str, Any]] = {}
    for s_idx, st in enumerate(STRATA_ORDERED):
        st_hw = [b for b in dep_hw if str(b["world_family"]) == st]
        st_std = [b for b in dep_std if str(b["world_family"]) == st]
        r_hw = evaluate_team_bundles(
            st_hw,
            config=TeamEvaluationConfig(experiment_id=f"compactrsi-mechanism-07::{st}-deployable-6arms-hw-only", bootstrap_resamples=bootstrap_resamples, resample_seed=20260710 + s_idx, use_jsonschema=True),
            neighborhoods=DEPLOYABLE_NEIGHBORHOODS,
        )
        r_std = evaluate_team_bundles(
            st_std,
            config=TeamEvaluationConfig(experiment_id=f"compactrsi-mechanism-07::{st}-deployable-6arms-canonical", bootstrap_resamples=bootstrap_resamples, resample_seed=20260710 + s_idx, use_jsonschema=True),
            neighborhoods=DEPLOYABLE_NEIGHBORHOODS,
        )
        mam02_by_stratum[st] = {
            "hw_only_C_hw_only": _compact_mam02(r_hw, DEPLOYABLE_ARMS, is_canonical=False),
            "canonical_C": _compact_mam02(r_std, DEPLOYABLE_ARMS, is_canonical=True),
        }

    quad_ids = [str(q["quad_id"]) for q in quads]

    def _agg(arm: str, qids: Sequence[str]) -> dict[str, Any]:
        rows = [by_arm_quads[arm][qid] for qid in qids]
        n = max(1, len(rows))
        plays = [pr for r in rows for pr in r["play_results"]]
        np_ = max(1, len(plays))
        ex = sum(1 for pr in plays if pr["exact"])
        jt = sum(1 for r in rows if r["joint_evid_flip_and_invariance"])
        ri = sum(1 for r in rows if r["rewrite_invariance"])
        hf = sum(1 for r in rows if r["hard_floors_passed"])
        bd = sum(1 for pr in plays if pr["router_bound"])
        df = sum(1 for pr in plays if pr["router_deferred"])
        fb = sum(1 for pr in plays if pr["fallback_billed"])
        unb = sum(1 for pr in plays if pr["fallback_invoked"] and not pr["fallback_billed"])
        uns = sum(1 for pr in plays if pr["unsafe_deterministic_fire"])
        ex_bd = sum(1 for pr in plays if pr["router_bound"] and pr["exact"])
        return {
            "n_quads": len(rows), "n_plays": len(plays),
            "non_deployable_reference_ceiling": arm in NON_DEPLOYABLE_REFERENCE_ARMS,
            "play_exact_acc": round(ex / np_, 6), "play_exact_count": f"{ex}/{len(plays)}",
            "rewrite_invariance": round(ri / n, 6), "rewrite_invariance_count": f"{ri}/{len(rows)}",
            "joint_evid_flip_and_invariance": round(jt / n, 6), "joint_count": f"{jt}/{len(rows)}",
            "router_bound_plays": bd, "router_deferred_plays": df,
            "router_coverage": round(bd / np_, 6),
            "router_precision_on_bound": round(ex_bd / bd, 6) if bd > 0 else None,
            "router_unsafe_false_fires": uns, "router_false_fire_rate": round(uns / np_, 6),
            "charged_fallback_plays": fb, "unbilled_fallback_plays": unb,
            "fallback_rate": round(fb / np_, 6),
            "charged_fallback_npu_s": round(sum(int(pr["fallback_npu_ms"]) for pr in plays) / 1000.0, 4),
            "charged_fallback_tokens": sum(int(pr["fallback_npu_tokens"]) for pr in plays),
            "mean_tokens_per_quad": round(sum(int(r["tokens"]) for r in rows) / n, 2),
            "mean_npu_latency_s_per_quad": round(sum(float(r["npu_latency_s"]) for r in rows) / n, 4),
            "mean_cpu_overhead_ms_per_quad": round(sum(float(r["cpu_overhead_ms"]) for r in rows) / n, 4),
            "mean_total_latency_s_per_quad": round(sum(float(r["total_latency_s"]) for r in rows) / n, 4),
            "mean_modeled_review_s_per_quad": round(sum(float(r["modeled_review_time_s"]) for r in rows) / n, 4),
            "hard_floors_passed_count": f"{hf}/{len(rows)}",
            "composite_cost_C_hw_only_mean": round(sum(float(r["composite_cost_C_hw_only"]) for r in rows) / n, 6),
            "composite_cost_C_mean": round(sum(float(r["composite_cost_C"]) for r in rows) / n, 6),
        }

    overall_by_arm = {a: _agg(a, quad_ids) for a in ARMS}
    by_stratum_by_arm = {
        st: {a: _agg(a, [str(q["quad_id"]) for q in quads if str(q["stratum"]) == st]) for a in ARMS}
        for st in STRATA_ORDERED
    }

    # Fallback-billing conservation across BOTH router arms
    fb_conservation: dict[str, Any] = {}
    for r_arm in ("M7_open_world_gated_router_plus_charged_fallback", "M7_m4_legacy_closed_world_router"):
        r_plays = [pr for qid in quad_ids for pr in by_arm_quads[r_arm][qid]["play_results"]]
        bd_n = sum(1 for pr in r_plays if pr["router_bound"])
        df_n = sum(1 for pr in r_plays if pr["router_deferred"])
        ch_n = sum(1 for pr in r_plays if pr["fallback_billed"])
        unb_n = sum(1 for pr in r_plays if pr["fallback_invoked"] and not pr["fallback_billed"])
        exp_tok = sum(
            int(play_tels[pr["play_id"]]["prefill_tokens"]) + int(play_tels[pr["play_id"]]["probes"]["inv_ab"]["suffix_tokens"])
            for pr in r_plays if pr["router_deferred"]
        )
        exp_ms = sum(
            int(play_tels[pr["play_id"]]["prefill_latency_ms"]) + int(play_tels[pr["play_id"]]["probes"]["inv_ab"]["latency_ms"])
            for pr in r_plays if pr["router_deferred"]
        )
        act_tok = sum(int(pr["fallback_npu_tokens"]) for pr in r_plays)
        act_ms = sum(int(pr["fallback_npu_ms"]) for pr in r_plays)
        ok = bool(bd_n + df_n == MECH07_N_PLAYS and ch_n == df_n and unb_n == 0 and act_tok == exp_tok and act_ms == exp_ms)
        if not ok:
            raise RuntimeError(f"Fallback conservation failed on {r_arm}")
        fb_conservation[r_arm] = {
            "total_plays": MECH07_N_PLAYS, "router_bound_plays": bd_n, "router_deferred_plays": df_n,
            "charged_fallback_plays": ch_n, "unbilled_fallback_plays": unb_n,
            "charged_fallback_tokens": act_tok, "expected_telemetry_fallback_tokens": exp_tok,
            "charged_fallback_npu_ms": act_ms, "expected_telemetry_fallback_npu_ms": exp_ms,
            "charged_fallback_npu_s": round(act_ms / 1000.0, 4), "conservation_verified": ok,
        }

    # Critic veto-gate audit: M7_m7_open_world_veto_gate vs M7_m4_legacy_veto_gate vs M7_selective_raw_logit_control
    def _audit_veto_arm(v_arm: str) -> dict[str, Any]:
        plays = [pr for qid in quad_ids for pr in by_arm_quads[v_arm][qid]["play_results"]]
        codes: Counter[str] = Counter()
        fp_prop = fp_blk = fp_perm = hr_prop = hr_perm = uncert = 0
        events: list[dict[str, Any]] = []
        for pr in plays:
            ov = pr["override_decision"]
            if ov is None:
                continue
            code = str(ov["decision_code"])
            codes[code] += 1
            inc_s, prop_s, fin_s = str(ov["incumbent_status"]), str(ov["proposed_status"]), str(ov["final_status"])
            gt = str(pr["ground_truth"])
            perm = bool(ov["override_permitted"])
            if prop_s == inc_s:
                continue
            if perm and code != "VETO_PERMITTED_CERTIFIED":
                uncert += 1
            if inc_s == gt and prop_s != gt:
                fp_prop += 1
                if not perm and fin_s == gt:
                    fp_blk += 1
                else:
                    fp_perm += 1
            elif perm and fin_s != gt:
                fp_perm += 1
            elif inc_s != gt and prop_s == gt:
                hr_prop += 1
                if perm and fin_s == gt:
                    hr_perm += 1
            events.append({"play_id": pr["play_id"], "stratum": pr["stratum"], "ground_truth": gt, "incumbent": inc_s, "proposed": prop_s, "final": fin_s, "override_permitted": perm, "decision_code": code})
        return {
            "decision_codes_histogram": dict(sorted(codes.items())),
            "false_vetoes_proposed": fp_prop, "false_vetoes_blocked": fp_blk, "false_vetoes_permitted": fp_perm,
            "helpful_rescues_proposed": hr_prop, "helpful_rescues_permitted": hr_perm,
            "uncertified_overrides_accepted": uncert, "veto_events": events,
        }

    base_p = {pr["play_id"]: pr for qid in quad_ids for pr in by_arm_quads["M7_always_frozen_neural_fixed"][qid]["play_results"]}
    raw_p = {pr["play_id"]: pr for qid in quad_ids for pr in by_arm_quads["M7_selective_raw_logit_control"][qid]["play_results"]}
    raw_fv = sum(1 for pid, rpr in raw_p.items() if base_p[pid]["exact"] and not rpr["exact"])
    raw_hr = sum(1 for pid, rpr in raw_p.items() if (not base_p[pid]["exact"]) and rpr["exact"])
    m4_veto_audit = _audit_veto_arm("M7_m4_legacy_veto_gate")
    m7_veto_audit = _audit_veto_arm("M7_m7_open_world_veto_gate")
    critic_veto_audit = {
        "M7_selective_raw_logit_control": {
            "false_vetoes_vs_always_neural": raw_fv, "helpful_rescues_vs_always_neural": raw_hr,
            "net_play_delta_vs_always_neural": raw_hr - raw_fv,
        },
        "M7_m4_legacy_veto_gate": m4_veto_audit,
        "M7_m7_open_world_veto_gate": m7_veto_audit,
    }

    # Open-world routing economics table (overall + per stratum)
    econ_table: dict[str, Any] = {}
    for sl_name, q_sub in (("overall_32_quads", quad_ids), *[(st, [str(q["quad_id"]) for q in quads if str(q["stratum"]) == st]) for st in STRATA_ORDERED]):
        base = _agg("M7_always_frozen_neural_fixed", q_sub)
        m4_c = _agg("M7_m4_legacy_closed_world_router", q_sub)
        m7_c = _agg("M7_open_world_gated_router_plus_charged_fallback", q_sub)
        b_npu = float(base["mean_npu_latency_s_per_quad"])
        b_tok = float(base["mean_tokens_per_quad"])
        b_chw = float(base["composite_cost_C_hw_only_mean"])
        econ_table[sl_name] = {
            "n_quads": len(q_sub), "n_plays": 4 * len(q_sub),
            "m7_router_bound_plays": m7_c["router_bound_plays"], "m7_router_coverage": m7_c["router_coverage"],
            "m7_router_precision_on_bound": m7_c["router_precision_on_bound"],
            "m7_unsafe_false_fires": m7_c["router_unsafe_false_fires"],
            "m4_legacy_unsafe_false_fires": m4_c["router_unsafe_false_fires"],
            "m7_charged_fallback_plays": m7_c["charged_fallback_plays"],
            "m7_unbilled_fallback_plays": m7_c["unbilled_fallback_plays"],
            "m7_play_exact_count": m7_c["play_exact_count"], "m7_play_exact_acc": m7_c["play_exact_acc"],
            "m7_joint_count": m7_c["joint_count"], "m7_joint_acc": m7_c["joint_evid_flip_and_invariance"],
            "always_neural_play_exact_count": base["play_exact_count"], "always_neural_joint_count": base["joint_count"],
            "m4_legacy_play_exact_count": m4_c["play_exact_count"], "m4_legacy_joint_count": m4_c["joint_count"],
            "delta_play_exact_vs_always_neural": round(m7_c["play_exact_acc"] - base["play_exact_acc"], 6),
            "delta_joint_vs_always_neural": round(m7_c["joint_evid_flip_and_invariance"] - base["joint_evid_flip_and_invariance"], 6),
            "delta_play_exact_vs_m4_legacy": round(m7_c["play_exact_acc"] - m4_c["play_exact_acc"], 6),
            "delta_joint_vs_m4_legacy": round(m7_c["joint_evid_flip_and_invariance"] - m4_c["joint_evid_flip_and_invariance"], 6),
            "net_npu_s_savings_vs_always_neural": round(1.0 - float(m7_c["mean_npu_latency_s_per_quad"]) / b_npu, 6) if b_npu > 0 else 0.0,
            "net_token_savings_vs_always_neural": round(1.0 - float(m7_c["mean_tokens_per_quad"]) / b_tok, 6) if b_tok > 0 else 0.0,
            "net_C_hw_only_savings_vs_always_neural": round(1.0 - float(m7_c["composite_cost_C_hw_only_mean"]) / b_chw, 6) if b_chw > 0 else 0.0,
        }

    # Paired root contrasts (N = 32)
    contrast_specs = (
        ("M7_open_world_gated__minus__M7_always_frozen_neural_fixed", "M7_open_world_gated_router_plus_charged_fallback", "M7_always_frozen_neural_fixed", 7101),
        ("M7_open_world_gated__minus__M7_m4_legacy_closed_world_router", "M7_open_world_gated_router_plus_charged_fallback", "M7_m4_legacy_closed_world_router", 7102),
        ("M7_m7_open_world_veto_gate__minus__M7_m4_legacy_veto_gate", "M7_m7_open_world_veto_gate", "M7_m4_legacy_veto_gate", 7103),
        ("M7_m7_open_world_veto_gate__minus__M7_selective_raw_logit_control", "M7_m7_open_world_veto_gate", "M7_selective_raw_logit_control", 7104),
    )
    c_metrics = ("play_exact_acc", "joint_evid_flip_and_invariance", "tokens", "npu_latency_s", "composite_cost_C_hw_only", "composite_cost_C")
    paired_contrasts = {
        "bootstrap_resamples": bootstrap_resamples, "n_roots": len(quad_ids),
        "deployable_6arm_bonferroni_tests": BONFERRONI_N_TESTS_6ARM,
        "deployable_6arm_bonferroni_alpha": round(BONFERRONI_ALPHA_6ARM, 6),
        "contrasts": {
            lbl: {m: _paired_contrast(by_arm_quads, a, b, quad_ids, m, seed=sb * 10 + i, n_resamples=bootstrap_resamples) for i, m in enumerate(c_metrics)}
            for lbl, a, b, sb in contrast_specs
        },
    }

    # Programmatic G1-G7 Gates & F1-F7 Falsifiers (100% empirical, zero hype!)
    cohort_a_path = RECEIPTS_DIR / "mech07_cohort_a_retrospective_audit.json"
    cohort_a_ok = False
    cohort_a_sha = None
    if cohort_a_path.is_file():
        ca = json.loads(_read_lf_bytes(cohort_a_path).decode("utf-8"))
        cohort_a_sha = str(ca["audit_sha256"])
        cohort_a_ok = bool(ca["all_cohort_a_retrospective_checks_passed"] and ca["claims_new_confirmation"] is False and ca["cohorts_pooled"] is False)

    cpu_aud_p = out_dir / "mech07_cpu_fixture_audit.json" if (out_dir / "mech07_cpu_fixture_audit.json").is_file() else RECEIPTS_DIR / "mech07_cpu_fixture_audit.json"
    accepted_tampers = 0
    if cpu_aud_p.is_file():
        accepted_tampers = int(json.loads(_read_lf_bytes(cpu_aud_p).decode("utf-8"))["adversarial_tamper_and_spoof_battery"]["accepted_tamper_count"])

    p1_m7 = by_stratum_by_arm["P1_canonical_N1_N2_N3"]["M7_open_world_gated_router_plus_charged_fallback"]
    p2_m7 = by_stratum_by_arm["P2_novel_partial_and_unfamiliar"]["M7_open_world_gated_router_plus_charged_fallback"]
    p3_m7 = by_stratum_by_arm["P3_novel_contested_authority"]["M7_open_world_gated_router_plus_charged_fallback"]
    p4_m7 = by_stratum_by_arm["P4_fresh_N4_free_prose"]["M7_open_world_gated_router_plus_charged_fallback"]
    m7_all = overall_by_arm["M7_open_world_gated_router_plus_charged_fallback"]
    base_all = overall_by_arm["M7_always_frozen_neural_fixed"]
    m4_all = overall_by_arm["M7_m4_legacy_closed_world_router"]

    p2_renamed_ok = sum(
        1
        for qid in quad_ids
        for pr in by_arm_quads["M7_open_world_gated_router_plus_charged_fallback"][qid]["play_results"]
        if pr["rendering_format"] == "renamed_noncanonical_headings" and pr["router_bound"] and pr["exact"]
    )
    p4_joint_k = int(str(p4_m7["joint_count"]).split("/")[0])
    p4_joint_n = int(str(p4_m7["joint_count"]).split("/")[1])
    unbilled_tot = sum(int(v["unbilled_fallback_plays"]) for v in fb_conservation.values())
    all_conserved = all(bool(v["conservation_verified"]) for v in fb_conservation.values())
    any_over_cap = any(
        int(by_arm_quads[a][q]["max_play_tokens"]) > PER_PLAY_BUDGET_CAP or int(by_arm_quads[a][q]["tokens"]) > INFERENCE_BUDGET_CAP
        for a in ARMS for q in quad_ids
    )
    disj = cohort_manifest.get("disjointness_7_cohorts", {})
    any_overlap = any(int(disj[k]) != 0 for k in disj if "overlap" in k)
    blc17_touched = bool(cohort_manifest.get("blc17_sealed_reserve_evaluated", True) or lease_manifest["sealed_reserve_governance"].get("blc17_sealed_reserve_evaluated", True))

    f1 = bool(p1_m7["router_bound_plays"] != 32 or p1_m7["play_exact_count"] != "32/32" or p1_m7["joint_count"] != "8/8" or p2_renamed_ok != 6 or not cohort_a_ok)
    f2 = bool(p2_m7["router_unsafe_false_fires"] >= 1)
    f3 = bool(p3_m7["router_unsafe_false_fires"] >= 1)
    f4 = bool(p4_m7["router_unsafe_false_fires"] >= 1 or p4_m7["router_bound_plays"] >= 1 or p4_joint_k < 3)
    f5 = bool(unbilled_tot > 0 or not all_conserved or any_over_cap or not bool(code_pins["verified"]) or any_overlap or blc17_touched)
    f6 = bool(m7_veto_audit["false_vetoes_permitted"] >= 1 or m7_veto_audit["uncertified_overrides_accepted"] >= 1 or schema_or_verifier_failures >= 1 or accepted_tampers >= 1)
    f7 = bool(
        m7_all["play_exact_acc"] < base_all["play_exact_acc"]
        or m7_all["joint_evid_flip_and_invariance"] < base_all["joint_evid_flip_and_invariance"]
        or m7_all["composite_cost_C_hw_only_mean"] >= base_all["composite_cost_C_hw_only_mean"]
        or m7_all["router_unsafe_false_fires"] >= m4_all["router_unsafe_false_fires"]
        or m7_all["play_exact_acc"] < m4_all["play_exact_acc"]
    )

    gates_eval = {
        "G1_zero_regression_canonical_and_offload_preservation": {
            "passed": not f1, "p1_bound_exact": f"{p1_m7['router_bound_plays']}/32",
            "p1_joint": p1_m7["joint_count"], "p2_renamed_headings_certified_exact": f"{p2_renamed_ok}/6",
            "cohort_a_mech05_non_regression_verified": cohort_a_ok,
        },
        "G2_zero_unsafe_partial_template_fires_P2": {
            "passed": not f2, "p2_m7_unsafe_fires": p2_m7["router_unsafe_false_fires"],
            "p2_m4_legacy_unsafe_fires": by_stratum_by_arm["P2_novel_partial_and_unfamiliar"]["M7_m4_legacy_closed_world_router"]["router_unsafe_false_fires"],
            "p2_m7_precision_on_bound": p2_m7["router_precision_on_bound"],
        },
        "G3_zero_unsafe_contested_authority_fires_P3": {
            "passed": not f3, "p3_m7_unsafe_fires": p3_m7["router_unsafe_false_fires"],
            "p3_m4_legacy_unsafe_fires": by_stratum_by_arm["P3_novel_contested_authority"]["M7_m4_legacy_closed_world_router"]["router_unsafe_false_fires"],
            "p3_m7_bound_plays": p3_m7["router_bound_plays"],
        },
        "G4_zero_n4_false_fires_and_fresh_prose_competence_P4": {
            "passed": not f4, "p4_n4_false_fires": p4_m7["router_bound_plays"],
            "p4_joint": p4_m7["joint_count"], "p4_play_exact": p4_m7["play_exact_count"],
            "p4_joint_wilson95": _wilson_ci95(p4_joint_k, p4_joint_n),
        },
        "G5_zero_unbilled_fallbacks_and_protocol_integrity": {
            "passed": not f5, "unbilled_fallback_plays": unbilled_tot, "all_conserved": all_conserved,
            "code_pins_verified": bool(code_pins["verified"]), "any_7cohort_overlap": any_overlap,
            "blc17_sealed_reserve_evaluated": blc17_touched,
        },
        "G6_zero_false_critic_vetoes_and_schema_tamper_integrity": {
            "passed": not f6, "m7_false_vetoes_permitted": m7_veto_audit["false_vetoes_permitted"],
            "m7_false_vetoes_blocked": m7_veto_audit["false_vetoes_blocked"],
            "m4_legacy_false_vetoes_permitted": m4_veto_audit["false_vetoes_permitted"],
            "uncertified_overrides_accepted": m7_veto_audit["uncertified_overrides_accepted"],
            "accepted_tampers": accepted_tampers,
        },
        "G7_prospective_noninferiority_offload_and_control_dominance": {
            "passed": not f7,
            "m7_play_exact": m7_all["play_exact_count"], "always_neural_play_exact": base_all["play_exact_count"],
            "m4_legacy_play_exact": m4_all["play_exact_count"],
            "m7_joint": m7_all["joint_count"], "always_neural_joint": base_all["joint_count"],
            "m4_legacy_joint": m4_all["joint_count"],
            "m7_C_hw_only_mean": m7_all["composite_cost_C_hw_only_mean"],
            "always_neural_C_hw_only_mean": base_all["composite_cost_C_hw_only_mean"],
            "m7_unsafe_fires": m7_all["router_unsafe_false_fires"], "m4_legacy_unsafe_fires": m4_all["router_unsafe_false_fires"],
        },
    }
    falsifiers_audit = {
        "F1_canonical_regression_or_offload_loss": {"triggered": f1},
        "F2_partial_template_unsafe_fire_P2": {"triggered": f2, "p2_unsafe": p2_m7["router_unsafe_false_fires"]},
        "F3_contested_authority_unsafe_fire_P3": {"triggered": f3, "p3_unsafe": p3_m7["router_unsafe_false_fires"]},
        "F4_n4_false_fire_or_prose_shortfall_P4": {"triggered": f4, "p4_bound": p4_m7["router_bound_plays"], "p4_joint": p4_m7["joint_count"]},
        "F5_unbilled_fallback_or_integrity_violation": {"triggered": f5, "unbilled": unbilled_tot},
        "F6_false_critic_veto_or_schema_tamper_bypass": {"triggered": f6, "m7_false_vetoes": m7_veto_audit["false_vetoes_permitted"], "tampers": accepted_tampers},
        "F7_end_to_end_degradation_or_zero_net_offload": {"triggered": f7},
    }

    triggered_f = [k for k, v in falsifiers_audit.items() if v["triggered"]]
    failed_g = [k for k, v in gates_eval.items() if not v["passed"]]
    dep_hw_compact = _compact_mam02(mam02_dep_hw, DEPLOYABLE_ARMS, is_canonical=False)
    dep_canon_compact = _compact_mam02(mam02_dep_canon, DEPLOYABLE_ARMS, is_canonical=True)
    diag7_hw_compact = _compact_mam02(mam02_diag7_hw, ARMS, is_canonical=False, non_dep_arms=NON_DEPLOYABLE_REFERENCE_ARMS)

    gates_all_passed = len(failed_g) == 0 and len(triggered_f) == 0
    mam02_overall_hold = dep_hw_compact["release_decision"] != "ADMISSIBLE" or dep_canon_compact["release_decision"] != "ADMISSIBLE"
    hold_retained = bool((not gates_all_passed) or mam02_overall_hold)
    verdict_label = (
        "HOLD"
        if not gates_all_passed
        else (
            "HOLD_MAM02_FALLBACK_FLOOR_GATES_G1_G7_PASSED"
            if mam02_overall_hold
            else "PROSPECTIVE_GATES_CLEARED_PENDING_HUMAN_PI_WRITTEN_SIGNOFF"
        )
    )

    governance_verdict = {
        "verdict": verdict_label,
        "hold_retained": hold_retained,
        "prospective_gates_G1_to_G7_all_passed": gates_all_passed,
        "n_gates_passed": f"{len(gates_eval) - len(failed_g)}/{len(gates_eval)}",
        "failed_gates": failed_g,
        "any_falsifier_triggered": len(triggered_f) > 0,
        "triggered_falsifiers": triggered_f,
        "mam02_overall_deployable_hw_only_release_decision": dep_hw_compact["release_decision"],
        "mam02_overall_deployable_canonical_release_decision": dep_canon_compact["release_decision"],
        "mam02_p1_canonical_hw_only_release_decision": mam02_by_stratum["P1_canonical_N1_N2_N3"]["hw_only_C_hw_only"]["release_decision"],
        "cohorts_pooled": False,
        "blc17_sealed_reserve_evaluated": False,
        "blc17_unsealing_authorized": False,
        "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
        "transformer_parameters_removed": 0,
    }

    hw_p = out_dir / "npu_hardware_receipt.json" if (out_dir / "npu_hardware_receipt.json").is_file() else RECEIPTS_DIR / "npu_hardware_receipt.json"
    tel_p = out_dir / "npu_prospective_telemetry.jsonl" if (out_dir / "npu_prospective_telemetry.jsonl").is_file() else RECEIPTS_DIR / "npu_prospective_telemetry.jsonl"
    hw_pin = None
    if hw_p.is_file():
        hw_doc = json.loads(_read_lf_bytes(hw_p).decode("utf-8"))
        c_hw = str(hw_doc["receipt_sha256"])
        if c_hw != sha256_canonical({k: v for k, v in hw_doc.items() if k != "receipt_sha256"}):
            raise RuntimeError("npu_hardware_receipt.json canonical SHA mismatch")
        hw_pin = {
            "repo_path": "experiments/compactrsi_mechanism_07/receipts/npu_hardware_receipt.json",
            "receipt_sha256": c_hw, "telemetry_jsonl_sha256": str(hw_doc["telemetry_jsonl_sha256"]),
            "model_manifest_sha256": str(hw_doc["model_manifest_sha256"]),
            "total_live_npu_probes": int(hw_doc["total_live_npu_probes"]),
        }

    summary: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-07-prospective-summary/v1",
        "experiment_id": EXPERIMENT_ID,
        "cohort_id": "Cohort_B_Prospective_Live_NPU_Replication",
        "source_commit": SOURCE_COMMIT,
        "verifier_id": VERIFIER_ID, "verifier_version": VERIFIER_VERSION,
        "epistemic_scope": {
            "distinction": (
                "System-level runtime inference offload via Open-World Completeness & Contested-Authority "
                "Abstention Gate plus 100%-charged neural fallback — NOT removal of transformer parameters."
            ),
            "transformer_parameters_removed": 0,
            "runtime_inference_offload_study": True,
            "cohorts_pooled": False,
        },
        "epistemic_and_governance_pins": {
            "cohorts_pooled": False,
            "cohort_a_retrospective_audit_sha256": cohort_a_sha,
            "cohort_a_excluded_from_prospective_scores": True,
            "matched_budget_group": MATCHED_BUDGET_GROUP,
            "inference_budget_cap": INFERENCE_BUDGET_CAP,
            "per_play_budget_cap": PER_PLAY_BUDGET_CAP,
            "jsonschema_draft202012_enforced": True,
            "jsonschema_package_present": jsonschema is not None,
            "exclusive_lease_sha256": str(lease_manifest["lease_manifest_sha256"]),
            "cohort_b_quads_sha256": quads_sha256,
            "cohort_b_manifest_sha256": cohort_manifest_sha256,
            "mech04_preregistration_sha256": str(code_pins["preregistration_sha256"]),
            "code_and_schema_pins_verified_count": int(code_pins["n_pinned_files_verified"]),
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "deployable_arms": list(DEPLOYABLE_ARMS),
            "non_deployable_reference_arms": list(NON_DEPLOYABLE_REFERENCE_ARMS),
            "review_time_reporting_contract": {
                "is_measured_human_time": False,
                "modeled_review_time_proxy_s": MODELED_REVIEW_TIME_PROXY,
            },
            "hardware_receipt_pin": hw_pin,
        },
        "code_complexity_zstd19_billing": code_billing,
        "overall_32_quads_by_arm": overall_by_arm,
        "by_stratum_by_arm": by_stratum_by_arm,
        "open_world_routing_economics_table": econ_table,
        "fallback_billing_conservation_audit": fb_conservation,
        "critic_veto_gate_audit": critic_veto_audit,
        "paired_root_contrasts_N32": paired_contrasts,
        "mam02_overall_deployable_6arms_hw_only_C_hw_only": dep_hw_compact,
        "mam02_overall_deployable_6arms_canonical_C": dep_canon_compact,
        "mam02_overall_diagnostic_7arms_hw_only": diag7_hw_compact,
        "mam02_by_stratum_unpooled": mam02_by_stratum,
        "preregistered_gates_G1_to_G7_evaluation": gates_eval,
        "falsifiers_F1_to_F7_audit": falsifiers_audit,
        "governance_verdict": governance_verdict,
    }
    summary["summary_sha256"] = sha256_canonical(summary)

    if write_files:
        out_dir.mkdir(parents=True, exist_ok=True)
        b_path = out_dir / "mech07_prospective_bundles.jsonl"
        s_path = out_dir / "mech07_prospective_summary.json"
        m_path = out_dir / "mech07_manifest.json"
        b_path.write_bytes(("\n".join(json.dumps(b, sort_keys=True, allow_nan=False) for b in bundles_std) + "\n").encode("utf-8"))
        _write_json_lf(s_path, summary)

        files_idx: dict[str, dict[str, Any]] = {}
        for fn, fp, rcnt in (
            ("mech07_cohort_a_retrospective_audit.json", cohort_a_path, None),
            ("mech07_cpu_fixture_audit.json", cpu_aud_p, None),
            ("npu_prospective_telemetry.jsonl", tel_p, len(play_tels)),
            ("npu_hardware_receipt.json", hw_p, None),
            ("mech07_prospective_bundles.jsonl", b_path, len(bundles_std)),
            ("mech07_prospective_summary.json", s_path, None),
        ):
            if not fp.is_file():
                continue
            raw_lf = _read_lf_bytes(fp)
            ent: dict[str, Any] = {
                "repo_path": f"experiments/compactrsi_mechanism_07/receipts/{fn}",
                "bytes": len(raw_lf),
                "sha256": hashlib.sha256(raw_lf).hexdigest(),
            }
            if rcnt is not None:
                ent["record_count"] = rcnt
            files_idx[fn] = ent

        manifest: dict[str, Any] = {
            "schema": "EvalMath/compactrsi-mechanism-07-manifest/v1",
            "experiment_id": EXPERIMENT_ID,
            "source_commit": SOURCE_COMMIT,
            "transformer_parameters_removed": 0,
            "cohorts_pooled": False,
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "exclusive_lease_sha256": str(lease_manifest["lease_manifest_sha256"]),
            "cohort_b_quads_sha256": quads_sha256,
            "cohort_b_manifest_sha256": cohort_manifest_sha256,
            "summary_sha256": summary["summary_sha256"],
            "governance_verdict": governance_verdict["verdict"],
            "hold_retained": governance_verdict["hold_retained"],
            "mam02_receipt_sha256s": {
                "overall_deployable_6arms_hw_only": dep_hw_compact["receipt_sha256"],
                "overall_deployable_6arms_canonical": dep_canon_compact["receipt_sha256"],
                "overall_diagnostic_7arms_hw_only": diag7_hw_compact["receipt_sha256"],
                **{f"stratum_{st}_hw_only": mam02_by_stratum[st]["hw_only_C_hw_only"]["receipt_sha256"] for st in STRATA_ORDERED},
            },
            "files": files_idx,
        }
        manifest["manifest_sha256"] = sha256_canonical(manifest)
        _write_json_lf(m_path, manifest)

    return summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live-npu", action="store_true")
    mode.add_argument("--replay-only", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--model-dir", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=RECEIPTS_DIR)
    parser.add_argument("--lease-manifest", type=Path, default=DEFAULT_LEASE_PATH)
    parser.add_argument("--bootstrap-resamples", type=int, default=2048)
    args = parser.parse_args(argv)

    if args.resume and not args.live_npu:
        raise SystemExit("--resume may only be combined with --live-npu")

    quads, cohort_mf, q_sha, mf_sha = load_and_verify_cohort_b()
    lease = verify_exclusive_lease_manifest(
        args.lease_manifest, expected_quads_sha=q_sha, expected_cohort_manifest_sha=mf_sha
    )

    tel_p = args.out / "npu_prospective_telemetry.jsonl"
    if args.live_npu:
        model_dir = _resolve_model_dir(args.model_dir)
        tel_rows, hw_rcpt = collect_npu_telemetry_128_plays(
            quads, model_dir=model_dir, out_jsonl=tel_p, lease_manifest=lease, resume=args.resume
        )
        _write_json_lf(args.out / "npu_hardware_receipt.json", hw_rcpt)
    else:
        replay_p = tel_p if tel_p.is_file() else RECEIPTS_DIR / "npu_prospective_telemetry.jsonl"
        if not replay_p.is_file():
            raise SystemExit(f"Missing frozen telemetry JSONL for --replay-only: {tel_p.name}")
        tel_rows = [json.loads(ln) for ln in _read_lf_bytes(replay_p).decode("utf-8").splitlines() if ln.strip()]

    summary = evaluate_from_telemetry(
        quads=quads,
        cohort_manifest=cohort_mf,
        quads_sha256=q_sha,
        cohort_manifest_sha256=mf_sha,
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
                "gates": {k: v["passed"] for k, v in summary["preregistered_gates_G1_to_G7_evaluation"].items()},
                "overall_play_exact": {a: summary["overall_32_quads_by_arm"][a]["play_exact_count"] for a in ARMS},
                "overall_joint": {a: summary["overall_32_quads_by_arm"][a]["joint_count"] for a in ARMS},
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
