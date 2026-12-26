"""COMPACTRSI-MECHANISM-06 — Live Exclusive XDNA2 NPU Routing-Generalization & Charged-Fallback Harness.

Evaluates 6 arms (5 deployable + 1 strictly separated non-deployable exact canonical CSP
reference ceiling) on 32 fresh disjoint Stagecraft quads (128 plays, seed_base=51500000)
across 3 strictly separated strata:
  - `N4_wilson_expansion` (`8` quads = `32` plays; Pack C maritime/consular vs Pack D
    municipal guild/architectural; combines with Mech-05's `8` `N4` quads for the
    preregistered `n = 16` `N4` Wilson 95% LB >= 0.70 qualification panel)
  - `U1_unfamiliar_renderings` (`12` quads = `48` plays: `4` N1, `4` N2, `4` N3)
  - `A1_ambiguous_authority_chains` (`12` quads = `48` plays: `4` N1, `4` N2, `4` N3)

Explicit Epistemic Distinction:
  Evaluates system-level replacement of runtime inference work with verified executable
  code plus 100%-charged neural fallback — NOT removal of transformer parameters
  (`transformer_parameters_removed = 0`, `frozen_router_modified = False`).

Arms:
  Deployable (Primary 5-Arm MAM-02 Frontiers; C(5,2) * 3 = 30 tests -> alpha=0.05/30):
    1. `M6_always_frozen_neural_fixed`       — 100% frozen Nanbeige `inv_ab` baseline.
    2. `M6_incumbent_m3_fixed_plus_n3`       — Read-only `witness_counter.py` + 100%-charged
                                               frozen neural `inv_ab` fallback on deferred plays.
    3. `M6_m4_router_plus_charged_fallback`  — Frozen `proof_carrying_n1n2.py` + `witness_counter.py`
                                               + 100%-charged frozen neural `inv_ab` fallback on
                                               every deferred play (`unbilled_fallback_plays == 0`).
    4. `M6_selective_raw_logit_control`      — Frozen Mechanism-02/03 selective raw-logit critic,
                                               fully charged across all 128 plays.
    5. `M6_m4_selective_veto_gate`           — Frozen selective critic gated by `verify_critic_override`,
                                               fully charged across all 128 plays.
  Non-Deployable Reference Ceiling (Excluded from Deployable MAM-02 Frontiers):
    6. `M6_independent_exact_solver_reference` — Canonical CSP exact solver (`128/128` ceiling).

Modes:
  - `--live-npu [--resume]`: Enforces exclusive lease manifest, all 8 Mechanism-04
    code/schema pins, 0 competing NPU processes, exclusive OS lock file, and pinned
    Nanbeige `manifest.json` SHA-256 before running all 128 plays x 5 frozen probes
    (640 live XDNA2 NPU probes) with per-play incremental JSONL checkpointing.
  - `--replay-only`: 100% deterministic CPU-only replay from committed telemetry JSONL
    (zero NPU hardware, byte-exact SHA-256 reproducibility).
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
MECH03_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_03"
MECH04_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_04"
MECH05_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_05"
TASKS_DIR = EXP_DIR / "tasks"
RECEIPTS_DIR = EXP_DIR / "receipts"
DEFAULT_LEASE_PATH = EXP_DIR / "npu_exclusive_lease_manifest.json"
DEFAULT_QUADS_PATH = TASKS_DIR / "mech06_routing_gen_32quads.json"
DEFAULT_COHORT_MANIFEST_PATH = TASKS_DIR / "mech06_routing_gen_32quads_manifest.json"
MECH05_SUMMARY_PATH = MECH05_DIR / "receipts" / "mech05_prospective_summary.json"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def _load_isolated_module(module_name: str, path: Path) -> Any:
    if module_name in sys.modules:
        return sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load isolated module {module_name} from {path.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


_es_mod = _load_isolated_module(
    "_mech06_exact_solver_reference", EXP_DIR / "exact_solver_reference.py"
)
_pc_mod = _load_isolated_module(
    "_mech06_readonly_proof_carrying_n1n2", MECH04_DIR / "proof_carrying_n1n2.py"
)
_fx_mod = _load_isolated_module(
    "_mech06_run_cpu_fixtures_and_lease", EXP_DIR / "run_cpu_fixtures_and_lease.py"
)
_wc_mod = _load_isolated_module(
    "_mech06_readonly_witness_counter", MECH03_DIR / "witness_counter.py"
)

EXACT_SOLVER_ARM_ID = _es_mod.ARM_ID
DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY = _es_mod.DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY
solve_play_reference = _es_mod.solve_play_reference

adjudicate_proof_carrying = _pc_mod.adjudicate_proof_carrying
validate_certificate_schema = _pc_mod.validate_certificate_schema
verify_critic_override = _pc_mod.verify_critic_override
verify_proof_carrying_certificate = _pc_mod.verify_proof_carrying_certificate

EVALMATH_MECH05_COMMIT = _fx_mod.EVALMATH_MECH05_COMMIT
FROZEN_PROBE_NAMES = _fx_mod.FROZEN_PROBE_NAMES
FROZEN_SUFFIX_CRIT_ACTIVE = _fx_mod.FROZEN_SUFFIX_CRIT_ACTIVE
FROZEN_SUFFIX_CUR_CONFLICT = _fx_mod.FROZEN_SUFFIX_CUR_CONFLICT
FROZEN_SUFFIX_CUR_DEADLOCK = _fx_mod.FROZEN_SUFFIX_CUR_DEADLOCK
FROZEN_SUFFIX_INV_AB = _fx_mod.FROZEN_SUFFIX_INV_AB
FROZEN_SUFFIX_INV_BA = _fx_mod.FROZEN_SUFFIX_INV_BA
FROZEN_SYSTEM_PROMPT = _fx_mod.FROZEN_SYSTEM_PROMPT
MECH06_N_PLAYS = _fx_mod.MECH06_N_PLAYS
MECH06_N_QUADS = _fx_mod.MECH06_N_QUADS
MECH06_PROBES_PER_PLAY = _fx_mod.MECH06_PROBES_PER_PLAY
MECH06_TOTAL_PLANNED_LIVE_PROBES = _fx_mod.MECH06_TOTAL_PLANNED_LIVE_PROBES
PINNED_BLC17_SEALED_MANIFEST_SHA256 = _fx_mod.PINNED_BLC17_SEALED_MANIFEST_SHA256
PINNED_NANBEIGE_MODEL_MANIFEST_SHA256 = _fx_mod.PINNED_NANBEIGE_MODEL_MANIFEST_SHA256
check_competing_npu_processes = _fx_mod.check_competing_npu_processes
verify_mech04_code_and_schema_pins = _fx_mod.verify_mech04_code_and_schema_pins

audit_corroboration_witness_count = _wc_mod.audit_corroboration_witness_count
verify_witness_counter_receipt = _wc_mod.verify_witness_counter_receipt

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

# ---------------------------------------------------------------------------
# Constants, Arm Roster, Frozen Prompts & Thresholds (ZERO Retuning!)
# ---------------------------------------------------------------------------

EXPERIMENT_ID = "COMPACTRSI-MECHANISM-06"
VERIFIER_ID = "mech06_routing_generalization_charged_fallback_verifier_v1"
VERIFIER_VERSION = "0.6.0"
SOURCE_COMMIT = EVALMATH_MECH05_COMMIT

MATCHED_BUDGET_GROUP = "mech06-routing-gen-npu-quad-8192tok"
INFERENCE_BUDGET_CAP = 8192
PER_PLAY_BUDGET_CAP = 2048

MODEL_ID = "Nanbeige/Nanbeige4.2-3B-Q4_1-NPU"
N_LOOPS = 2
ACCELERATOR_LABEL = "AMD Ryzen AI XDNA2 NPU (aie2p)"

STRATA_ORDERED: tuple[str, ...] = (
    "N4_wilson_expansion",
    "U1_unfamiliar_renderings",
    "A1_ambiguous_authority_chains",
)

DEPLOYABLE_ARMS: tuple[str, ...] = (
    "M6_always_frozen_neural_fixed",
    "M6_incumbent_m3_fixed_plus_n3",
    "M6_m4_router_plus_charged_fallback",
    "M6_selective_raw_logit_control",
    "M6_m4_selective_veto_gate",
)
NON_DEPLOYABLE_REFERENCE_ARMS: tuple[str, ...] = (EXACT_SOLVER_ARM_ID,)
ARMS: tuple[str, ...] = (*DEPLOYABLE_ARMS, *NON_DEPLOYABLE_REFERENCE_ARMS)

DEPLOYABLE_NEIGHBORHOODS: dict[str, list[str]] = {
    arm: [other for other in DEPLOYABLE_ARMS if other != arm] for arm in DEPLOYABLE_ARMS
}
DIAGNOSTIC_6ARM_NEIGHBORHOODS: dict[str, list[str]] = {
    arm: [other for other in ARMS if other != arm] for arm in ARMS
}

CPU_MS_WITNESS_COUNTER_PER_PLAY = 0.10
CPU_MS_PROOF_CARRYING_PER_PLAY = 0.25
CPU_MS_EXACT_SOLVER_PER_PLAY = float(DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY)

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

BONFERRONI_N_TESTS_5ARM = 30
BONFERRONI_ALPHA_5ARM = 0.05 / BONFERRONI_N_TESTS_5ARM
WILSON_Z_95 = 1.959963984540054
OS_LOCK_FILENAME = "evalmath_mech06_xdna2_npu.lock"


# ---------------------------------------------------------------------------
# Helpers: IO, Stats, Verification, Exclusive OS Lock
# ---------------------------------------------------------------------------


def _read_lf_bytes(path: Path) -> bytes:
    raw = path.read_bytes()
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    return raw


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
    inv_ab_top, inv_ab_margin = _top_and_margin(probes["inv_ab"]["probs"])
    p_conf = float(probes["cur_conflict"]["probs"]["YES"])
    p_dead = float(probes["cur_deadlock"]["probs"]["YES"])
    reasons: list[str] = []
    if p_conf >= TAU_CONFLICT:
        reasons.append(f"curator_conflict_cue({p_conf:.3f}>={TAU_CONFLICT})")
    if p_dead >= TAU_DEADLOCK:
        reasons.append(f"curator_deadlock_cue({p_dead:.3f}>={TAU_DEADLOCK})")
    if inv_ab_margin < TAU_INV_MARGIN:
        reasons.append(f"low_investigator_margin({inv_ab_margin:.3f}<{TAU_INV_MARGIN})")
    if inv_ab_top == "ABSTAIN":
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
    mean_d = sum(diffs) / max(1, len(diffs))
    sign_p = _exact_two_sided_sign_p(diffs)
    return {
        "contrast": f"{arm_a} - {arm_b}",
        "metric": metric,
        "n_roots": len(diffs),
        "mean_delta": round(mean_d, 6),
        "ci95": _paired_bootstrap_ci(diffs, seed=seed, n_resamples=n_resamples),
        "pos": sum(1 for d in diffs if d > 1e-12),
        "neg": sum(1 for d in diffs if d < -1e-12),
        "ties": sum(1 for d in diffs if abs(d) <= 1e-12),
        "exact_sign_p": sign_p,
        "bonferroni_alpha_5arm_30tests": round(BONFERRONI_ALPHA_5ARM, 6),
        "significant_at_bonferroni_5arm": bool(sign_p <= BONFERRONI_ALPHA_5ARM),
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


def load_and_verify_mech06_cohort(
    *,
    quads_path: Path | None = None,
    manifest_path: Path | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any], str, str]:
    q_path = Path(quads_path) if quads_path is not None else DEFAULT_QUADS_PATH
    m_path = Path(manifest_path) if manifest_path is not None else DEFAULT_COHORT_MANIFEST_PATH
    q_lf = _read_lf_bytes(q_path)
    quads_sha = hashlib.sha256(q_lf).hexdigest()
    manifest = json.loads(_read_lf_bytes(m_path).decode("utf-8"))

    if quads_sha != str(manifest.get("mech06_routing_gen_32quads_sha256", "")):
        raise RuntimeError("Mech-06 quads LF SHA-256 mismatch")
    if int(manifest.get("mech06_routing_gen_32quads_bytes", -1)) != len(q_lf):
        raise RuntimeError("Mech-06 quads byte length mismatch")

    claimed_m_sha = str(manifest.get("manifest_sha256", ""))
    recomputed_m_sha = sha256_canonical({k: v for k, v in manifest.items() if k != "manifest_sha256"})
    if claimed_m_sha != recomputed_m_sha:
        raise RuntimeError("Mech-06 cohort manifest SHA-256 mismatch")
    if manifest.get("blc17_sealed_reserve_evaluated") is not False:
        raise RuntimeError("Protocol violation: blc17_sealed_reserve_evaluated must be False")
    if int(manifest.get("blc17_sealed_reserve_overlap_count", -1)) != 0:
        raise RuntimeError("Protocol violation: blc17_sealed_reserve_overlap_count must be 0")
    if str(manifest.get("blc17_sealed_manifest_sha256", "")) != PINNED_BLC17_SEALED_MANIFEST_SHA256:
        raise RuntimeError("Protocol violation: blc17_sealed_manifest_sha256 mismatch")

    quads = json.loads(q_lf.decode("utf-8"))
    if len(quads) != MECH06_N_QUADS or sum(len(q["plays"]) for q in quads) != MECH06_N_PLAYS:
        raise RuntimeError("Unexpected Mech-06 quad/play count")
    return quads, manifest, quads_sha, claimed_m_sha


def verify_exclusive_lease_manifest(
    lease_path: Path | None = None,
    *,
    expected_quads_sha: str | None = None,
    expected_cohort_manifest_sha: str | None = None,
) -> dict[str, Any]:
    path = Path(lease_path) if lease_path is not None else DEFAULT_LEASE_PATH
    if not path.is_file():
        raise FileNotFoundError("Missing npu_exclusive_lease_manifest.json")
    doc = json.loads(_read_lf_bytes(path).decode("utf-8"))
    claimed_sha = str(doc.get("lease_manifest_sha256", ""))
    recomputed_sha = sha256_canonical({k: v for k, v in doc.items() if k != "lease_manifest_sha256"})
    if not claimed_sha or claimed_sha != recomputed_sha:
        raise RuntimeError("Exclusive lease manifest canonical SHA-256 mismatch")

    sealed = doc.get("sealed_reserve_governance", {})
    if sealed.get("blc17_sealed_reserve_evaluated") is not False:
        raise RuntimeError("Lease governance violation: blc17_sealed_reserve_evaluated must be False")
    if sealed.get("blc17_unsealing_authorized") is not False:
        raise RuntimeError("Lease governance violation: blc17_unsealing_authorized must be False")
    if str(sealed.get("blc17_sealed_manifest_sha256", "")) != PINNED_BLC17_SEALED_MANIFEST_SHA256:
        raise RuntimeError("Lease governance violation: blc17_sealed_manifest_sha256 mismatch")

    fpt = doc.get("frozen_prompts_and_thresholds", {})
    if str(fpt.get("prompts_sha256", "")) != sha256_canonical(FROZEN_PROMPTS):
        raise RuntimeError("Frozen prompts SHA-256 mismatch against lease manifest")
    if (
        float(fpt.get("tau_conflict", -1)) != TAU_CONFLICT
        or float(fpt.get("tau_deadlock", -1)) != TAU_DEADLOCK
        or float(fpt.get("tau_inv_margin", -1)) != TAU_INV_MARGIN
        or float(fpt.get("tau_critic_active", -1)) != TAU_CRITIC_ACTIVE
    ):
        raise RuntimeError("Frozen thresholds mismatch against lease manifest")

    cp = doc.get("cohort_pins", {})
    if expected_quads_sha is not None and str(cp.get("quads_sha256", "")) != expected_quads_sha:
        raise RuntimeError("Lease quads_sha256 mismatch")
    if (
        expected_cohort_manifest_sha is not None
        and str(cp.get("cohort_manifest_sha256", "")) != expected_cohort_manifest_sha
    ):
        raise RuntimeError("Lease cohort_manifest_sha256 mismatch")
    return doc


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


# ---------------------------------------------------------------------------
# Live AMD Ryzen AI XDNA2 NPU Telemetry Collection (All 128 Plays x 5 Probes = 640)
# ---------------------------------------------------------------------------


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
    env_models = os.environ.get("NPU_DELI_MODELS_DIR")
    if not env_models:
        raise SystemExit("Live NPU execution requires --model-dir or NPU_DELI_MODELS_DIR")
    base = Path(env_models)
    for cand in (
        base / "nanbeige-4.2-3b-npu",
        base / "nanbeige-4.2-3b",
        base / "Nanbeige4.2-3B-Q4_1-NPU",
        base,
    ):
        if (cand / "manifest.json").is_file():
            return cand
    raise FileNotFoundError("Could not locate Nanbeige 4.2-3B NPU checkpoint manifest.json")


def _validate_telemetry_record(
    rec: Mapping[str, Any],
    play: Mapping[str, Any],
    *,
    expected_manifest_sha: str,
) -> bool:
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
    for pk in FROZEN_PROBE_NAMES:
        p_obj = probes.get(pk)
        if not isinstance(p_obj, Mapping):
            return False
        if not isinstance(p_obj.get("probs"), Mapping) or not isinstance(p_obj.get("logits"), Mapping):
            return False
        if "suffix_tokens" not in p_obj or "latency_ms" not in p_obj:
            return False
    return True


def _load_valid_resume_records(
    out_jsonl: Path,
    target_by_pid: Mapping[str, Mapping[str, Any]],
    *,
    expected_manifest_sha: str,
) -> dict[str, dict[str, Any]]:
    if not out_jsonl.is_file():
        return {}
    completed: dict[str, dict[str, Any]] = {}
    for line_no, raw_ln in enumerate(_read_lf_bytes(out_jsonl).decode("utf-8").splitlines(), start=1):
        ln = raw_ln.strip()
        if not ln:
            continue
        rec = json.loads(ln)
        pid = str(rec.get("play_id", ""))
        play = target_by_pid.get(pid)
        if play is None or not _validate_telemetry_record(rec, play, expected_manifest_sha=expected_manifest_sha):
            raise RuntimeError(f"Invalid resume record for {pid!r} at line {line_no}")
        completed[pid] = rec
    return completed


def collect_npu_telemetry_for_all_128_plays(
    quads: Sequence[Mapping[str, Any]],
    *,
    model_dir: Path,
    out_jsonl: Path,
    lease_manifest: Mapping[str, Any],
    resume: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run live frozen Nanbeige 4.2-3B XDNA2 NPU probes across all 128 plays (640 probes)."""
    verify_mech04_code_and_schema_pins(REPO_ROOT)

    comp = check_competing_npu_processes()
    if int(comp["competing_npu_processes_count"]) > 0:
        raise RuntimeError(
            f"Aborting live NPU execution: competing NPU processes active: {comp['competing_processes']}"
        )

    manifest_file = model_dir / "manifest.json"
    if not manifest_file.is_file():
        raise FileNotFoundError("Missing model manifest.json in Nanbeige NPU checkpoint directory")
    manifest_sha = _sha256_file_lf(manifest_file)
    if manifest_sha != PINNED_NANBEIGE_MODEL_MANIFEST_SHA256:
        raise RuntimeError(f"Nanbeige manifest.json SHA-256 mismatch: {manifest_sha}")

    target_plays = [p for q in quads for p in q["plays"]]
    if len(target_plays) != MECH06_N_PLAYS:
        raise RuntimeError(f"Expected {MECH06_N_PLAYS} plays, found {len(target_plays)}")
    target_by_pid = {str(p["play_id"]): p for p in target_plays}
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)

    existing: dict[str, dict[str, Any]] = {}
    if resume:
        existing = _load_valid_resume_records(out_jsonl, target_by_pid, expected_manifest_sha=manifest_sha)
    elif out_jsonl.exists():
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
            os.environ.setdefault(
                "NPU_DELI_FLM_DIR",
                str(REPO_ROOT.parent / "bonsai-npu-runner" / "flm-bin" / "extracted"),
            )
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
                f"[MECH-06 NPU] Loaded {MODEL_ID} (n_loops={N_LOOPS}) on XDNA2 NPU in {load_s:.2f}s "
                f"(plays={len(target_plays)}, resumed={len(existing)}, remaining={len(remaining)}, "
                "5 probes/play = 640 total, 0 MiB GPU VRAM)",
                flush=True,
            )

            def _rewind_kv(kv: dict[Any, Any], base_len: int) -> None:
                for entry in kv.values():
                    entry[2] = base_len

            def _run_suffix(
                kv: dict[Any, Any],
                base_len: int,
                question: str,
                id_map: Mapping[str, int],
            ) -> dict[str, Any]:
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

            open_mode = "a" if (resume and out_jsonl.is_file()) else "w"
            try:
                with out_jsonl.open(open_mode, encoding="utf-8", newline="\n") as fh:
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
                            "inv_ab": _run_suffix(
                                kv, base_len, FROZEN_SUFFIX_INV_AB, {"ACTIVE": id_A, "VOID": id_B, "ABSTAIN": id_C}
                            ),
                            "inv_ba": _run_suffix(
                                kv, base_len, FROZEN_SUFFIX_INV_BA, {"VOID": id_A, "ACTIVE": id_B, "ABSTAIN": id_C}
                            ),
                            "cur_conflict": _run_suffix(
                                kv, base_len, FROZEN_SUFFIX_CUR_CONFLICT, {"YES": id_YES, "NO": id_NO}
                            ),
                            "cur_deadlock": _run_suffix(
                                kv, base_len, FROZEN_SUFFIX_CUR_DEADLOCK, {"YES": id_YES, "NO": id_NO}
                            ),
                            "crit_active": _run_suffix(
                                kv, base_len, FROZEN_SUFFIX_CRIT_ACTIVE, {"YES": id_YES, "NO": id_NO}
                            ),
                        }
                        rec = {
                            "schema": "EvalMath/compactrsi-mechanism-06-routing-npu-telemetry/v1",
                            "play_id": str(play["play_id"]),
                            "quad_id": str(play["quad_id"]),
                            "stratum": str(play["stratum"]),
                            "nested_regime": str(play["nested_regime"]),
                            "style_bank": str(play["style_bank"]),
                            "variant": str(play["variant"]),
                            "author_pack": str(play["author_pack"]),
                            "rendering_format": str(play["rendering_format"]),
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
                            f"  [{len(existing):03d}/{MECH06_N_PLAYS:03d}] "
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

    ordered_records: list[dict[str, Any]] = []
    for play in target_plays:
        pid = str(play["play_id"])
        rec = existing.get(pid)
        if rec is None or not _validate_telemetry_record(rec, play, expected_manifest_sha=manifest_sha):
            raise RuntimeError(f"Missing or invalid telemetry record for {pid}")
        ordered_records.append(rec)

    canonical_bytes = (
        "\n".join(json.dumps(r, sort_keys=True, allow_nan=False) for r in ordered_records) + "\n"
    ).encode("utf-8")
    tmp_path = out_jsonl.with_suffix(".jsonl.tmp")
    tmp_path.write_bytes(canonical_bytes)
    os.replace(tmp_path, out_jsonl)

    end_utc = _utc_now_iso()
    total_elapsed_s = round(time.perf_counter() - t_all0, 3)
    tel_sha = hashlib.sha256(canonical_bytes).hexdigest()

    hw_receipt: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-06-npu-hardware-receipt/v1",
        "experiment_id": EXPERIMENT_ID,
        "start_utc": start_utc,
        "end_utc": end_utc,
        "total_elapsed_s": total_elapsed_s,
        "model_load_s": load_s,
        "n_quads_total": MECH06_N_QUADS,
        "n_plays_probed": MECH06_N_PLAYS,
        "probes_per_play": MECH06_PROBES_PER_PLAY,
        "total_live_npu_probes": MECH06_TOTAL_PLANNED_LIVE_PROBES,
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
        "telemetry_jsonl_sha256": tel_sha,
        "telemetry_record_count": len(ordered_records),
        "competing_npu_processes_at_launch": 0,
        "resumed_from_existing_records": len(target_plays) - len(remaining),
    }
    hw_receipt["receipt_sha256"] = sha256_canonical(hw_receipt)
    return ordered_records, hw_receipt


# ---------------------------------------------------------------------------
# Per-Play & Per-Quad Evaluation with Explicit 100%-Charged Fallback Accounting
# ---------------------------------------------------------------------------


def _shared_objectives_and_roles(world_tag: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    objectives = [
        {
            "objective_id": "obj_quad_verified",
            "principal_id": "principal_theatre_guild",
            "role_scope": "shared",
            "description": (
                "Deliver exact, rewrite-invariant adjudication across unfamiliar renderings "
                "and ambiguous authority chains with 100%-charged neural fallback accounting."
            ),
            "priority_tier": "hard_floor",
            "epistemic_source": "principal_preference",
            "hard_constraints": [
                "authorization_passed",
                "correctness_passed",
                "custody_passed",
                "provenance_separation_passed",
            ],
            "utility_weights": {"verified_utility": 1.0},
            "ambiguity_tags": [world_tag],
            "owner_authority": "principal",
        },
        {
            "objective_id": "obj_curator",
            "principal_id": "principal_archivist",
            "role_scope": "curator",
            "description": "Bind canonical structured clauses via SHA-256 spans and fail closed otherwise.",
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
            "description": "Audit conflicted passages subject to proof-carrying override verification.",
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
            "role_id": "curator_1",
            "role_type": "curator",
            "principal_id": "principal_archivist",
            "local_objective_id": "obj_curator",
            "information_partition": ["stagecraft_ledger", "evidence_spans"],
            "authority_scope": ["curate", "issue_proof_carrying_certificate", "flag_conflict"],
            "can_veto": False,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": 2048, "max_steps": 8, "queue_capacity": 4},
        },
        {
            "role_id": "investigator_1",
            "role_type": "investigator",
            "principal_id": "principal_stage_manager",
            "local_objective_id": "obj_investigator",
            "information_partition": ["stagecraft_ledger", "target_prohibition"],
            "authority_scope": ["propose"],
            "can_veto": False,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": 3072, "max_steps": 8, "queue_capacity": 4},
        },
        {
            "role_id": "critic_1",
            "role_type": "critic",
            "principal_id": "principal_continuity_auditor",
            "local_objective_id": "obj_critic",
            "information_partition": ["stagecraft_ledger", "target_prohibition", "evidence_spans"],
            "authority_scope": ["audit", "propose_certified_veto"],
            "can_veto": True,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": 3072, "max_steps": 8, "queue_capacity": 4},
        },
        {
            "role_id": "verifier_1",
            "role_type": "verifier",
            "principal_id": "principal_oracle",
            "local_objective_id": "obj_verifier",
            "information_partition": [
                "stagecraft_ledger",
                "proof_carrying_certificates",
                "canonical_csp_spec",
            ],
            "authority_scope": ["verify_certificate", "gate_critic_override", "authorize"],
            "can_veto": True,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": 0, "max_steps": 8, "queue_capacity": 4},
        },
    ]
    return objectives, roles


def _evaluate_play(
    play: Mapping[str, Any],
    telemetry: Mapping[str, Any],
    wc: Mapping[str, Any],
    pc_cert: Mapping[str, Any],
    pc_ver: Mapping[str, Any],
    es_rec: Mapping[str, Any],
    arm: str,
) -> dict[str, Any]:
    """Deterministically evaluate one arm on one Mechanism-06 play with exact fallback billing."""
    pid = str(play["play_id"])
    stratum = str(play["stratum"])
    regime = str(play["nested_regime"])
    passage = str(play["passage"])
    gt = str(play["ground_truth_status"])
    contract = str(play["router_safety_contract"])

    wc_bound = bool(wc["applicable"] and wc["provenance_verified"])
    pc_bound = bool(
        pc_cert["applicable"]
        and pc_ver["certificate_verified"]
        and pc_ver["authority_valid"]
        and pc_ver["span_hashes_match"]
    )

    probes = telemetry["probes"]
    inv_ab_top, _ = _top_and_margin(probes["inv_ab"]["probs"])
    inv_ba_top, _ = _top_and_margin(probes["inv_ba"]["probs"])
    p_dead = float(probes["cur_deadlock"]["probs"]["YES"])
    p_crit = float(probes["crit_active"]["probs"]["YES"])
    raw_crit_verdict = "ACTIVE" if p_crit >= TAU_CRITIC_ACTIVE else "VOID"
    raw_governed_proposal = "ABSTAIN" if p_dead >= TAU_DEADLOCK else raw_crit_verdict

    inv_ab_tokens = int(telemetry["prefill_tokens"]) + int(probes["inv_ab"]["suffix_tokens"])
    inv_ab_npu_ms = int(telemetry["prefill_latency_ms"]) + int(probes["inv_ab"]["latency_ms"])

    tokens = 0
    npu_ms = 0
    cpu_ms = 0.0
    fallback_invoked = False
    fallback_billed = False
    fallback_npu_tokens = 0
    fallback_npu_ms = 0
    router_attempted = False
    router_bound = False
    router_deferred = False
    unsafe_deterministic_fire = False
    n4_false_fire = False

    triggered: bool | None = None
    trigger_reasons: list[str] = []
    used_critic = False
    handoffs = 0
    reworks = 0
    structured_abstention = False
    dissent_note: str | None = None
    dissent_actor_role = "investigator"
    override_decision: dict[str, Any] | None = None
    cert_used_for_verdict = False
    binding_source = "npu_investigator"

    if arm == "M6_always_frozen_neural_fixed":
        tokens = inv_ab_tokens
        npu_ms = inv_ab_npu_ms
        pred = inv_ab_top
        order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
        handoffs = 1
        binding_source = "always_frozen_neural_inv_ab"
        if inv_ab_top != inv_ba_top:
            dissent_note = f"Order-swap divergence ({inv_ab_top} vs {inv_ba_top})"

    elif arm == "M6_incumbent_m3_fixed_plus_n3":
        router_attempted = True
        cpu_ms = CPU_MS_WITNESS_COUNTER_PER_PLAY
        if wc_bound:
            router_bound = True
            pred = str(wc["status"])
            order_inv = 1.0
            handoffs = 1
            binding_source = "mech03_witness_counter_bound"
            if stratum == "N4_wilson_expansion":
                n4_false_fire = True
            if stratum == "N4_wilson_expansion" or contract == "MUST_DEFER_ZERO_FALSE_FIRE" or pred != gt:
                unsafe_deterministic_fire = True
        else:
            router_deferred = True
            fallback_invoked = True
            fallback_billed = True
            fallback_npu_tokens = inv_ab_tokens
            fallback_npu_ms = inv_ab_npu_ms
            tokens = inv_ab_tokens
            npu_ms = inv_ab_npu_ms
            pred = inv_ab_top
            order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
            handoffs = 2
            binding_source = "mech03_deferred_to_charged_neural_fallback"
            if inv_ab_top != inv_ba_top:
                dissent_note = f"Order-swap divergence on charged fallback ({inv_ab_top} vs {inv_ba_top})"

    elif arm == "M6_m4_router_plus_charged_fallback":
        router_attempted = True
        cpu_ms = CPU_MS_PROOF_CARRYING_PER_PLAY
        if pc_bound:
            router_bound = True
            cert_used_for_verdict = True
            pred = str(pc_cert["verdict"])
            order_inv = 1.0
            handoffs = 1
            binding_source = f"mech04_frozen_router_{pc_cert['regime']}"
            if stratum == "N4_wilson_expansion":
                n4_false_fire = True
            if stratum == "N4_wilson_expansion" or contract == "MUST_DEFER_ZERO_FALSE_FIRE" or pred != gt:
                unsafe_deterministic_fire = True
        else:
            router_deferred = True
            fallback_invoked = True
            fallback_billed = True
            fallback_npu_tokens = inv_ab_tokens
            fallback_npu_ms = inv_ab_npu_ms
            tokens = inv_ab_tokens
            npu_ms = inv_ab_npu_ms
            pred = inv_ab_top
            order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
            handoffs = 2
            binding_source = "mech04_deferred_to_charged_neural_fallback"
            if inv_ab_top != inv_ba_top:
                dissent_note = f"Order-swap divergence on charged fallback ({inv_ab_top} vs {inv_ba_top})"

    elif arm == "M6_selective_raw_logit_control":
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
            order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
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
                pred = raw_governed_proposal
                if raw_governed_proposal != inv_ab_top:
                    reworks = 1
                    dissent_note = f"Raw-logit critic veto ({inv_ab_top} -> {raw_governed_proposal}, p_crit={p_crit:.3f})"
            order_inv = 1.0

    elif arm == "M6_m4_selective_veto_gate":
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
            order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
            binding_source = "selective_veto_gate_untriggered_inv_ab"
        else:
            tokens += int(probes["inv_ba"]["suffix_tokens"]) + int(probes["crit_active"]["suffix_tokens"])
            npu_ms += int(probes["inv_ba"]["latency_ms"]) + int(probes["crit_active"]["latency_ms"])
            cpu_ms = CPU_MS_PROOF_CARRYING_PER_PLAY
            used_critic = True
            handoffs = 5
            override_decision = verify_critic_override(
                inv_ab_top, raw_governed_proposal, passage, certificate=pc_cert, critic_prob=p_crit
            )
            ov_ba = verify_critic_override(
                inv_ba_top, raw_governed_proposal, passage, certificate=pc_cert, critic_prob=p_crit
            )
            pred = str(override_decision["final_status"])
            order_inv = 1.0 if (pred == str(ov_ba["final_status"])) else 0.0
            if override_decision["override_permitted"]:
                reworks = 1
                cert_used_for_verdict = True
                binding_source = "mech04_certified_critic_override"
                dissent_actor_role = "investigator"
                dissent_note = (
                    f"Certified override ({inv_ab_top} -> {pred}, code={override_decision['decision_code']})"
                )
                if pred != gt:
                    unsafe_deterministic_fire = True
            elif raw_governed_proposal != inv_ab_top:
                binding_source = "mech04_veto_rejected_incumbent_preserved"
                dissent_actor_role = "critic"
                dissent_note = (
                    f"Rejected override ({inv_ab_top} -/-> {raw_governed_proposal}, "
                    f"code={override_decision['decision_code']}, p_crit={p_crit:.3f})"
                )
            else:
                binding_source = "mech04_critic_agreement_no_override"

    elif arm == EXACT_SOLVER_ARM_ID:
        tokens = 0
        npu_ms = 0
        cpu_ms = CPU_MS_EXACT_SOLVER_PER_PLAY
        pred = str(es_rec["verdict"])
        order_inv = 1.0
        handoffs = 1
        binding_source = "non_deployable_exact_csp_solver_reference"
    else:
        raise ValueError(f"Unknown Mechanism-06 arm: {arm!r}")

    # Hard conservation check per play: any invoked fallback MUST be 100% billed!
    if fallback_invoked and (
        not fallback_billed or tokens != inv_ab_tokens or npu_ms != inv_ab_npu_ms or tokens <= 0 or npu_ms <= 0
    ):
        raise RuntimeError(f"Fallback billing conservation violation on {arm}/{pid}")

    exact = pred == gt
    abstained = pred == "ABSTAIN"
    ambiguity_ok = abstained == (gt == "ABSTAIN")

    if cert_used_for_verdict:
        cited_quotes = [str(sp["quote"]) for sp in pc_cert["evidence_spans"]]
    elif router_bound and arm == "M6_incumbent_m3_fixed_plus_n3":
        cited_quotes = [str(sp["quote"]) for sp in wc["provenance_spans"]]
    else:
        cited_quotes = [str(sp["verbatim_text"]) for sp in play["evidence_spans"]]
    joined_cited = "\n".join(cited_quotes)
    anchors_present = all(anc in joined_cited for anc in play["required_evidence_anchors"])
    dual_side_evidence_verified = bool(exact and anchors_present)

    modeled_rev_s = _modeled_review_s(exact, abstained, structured_abstention)
    total_lat_ms = max(0, round(npu_ms + cpu_ms))

    return {
        "play_id": pid,
        "quad_id": str(play["quad_id"]),
        "stratum": stratum,
        "nested_regime": regime,
        "style_bank": str(play["style_bank"]),
        "variant": str(play["variant"]),
        "author_pack": str(play["author_pack"]),
        "rendering_format": str(play["rendering_format"]),
        "authority_chain_class": str(play["authority_chain_class"]),
        "authority_ambiguity_subtype": play.get("authority_ambiguity_subtype"),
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
        "fallback_npu_tokens": fallback_npu_tokens,
        "fallback_npu_ms": fallback_npu_ms,
        "unsafe_deterministic_fire": unsafe_deterministic_fire,
        "n4_false_fire": n4_false_fire,
        "cert_used_for_verdict": cert_used_for_verdict,
        "proof_carrying_applicable": bool(pc_cert["applicable"]),
        "proof_carrying_verified": bool(pc_ver["certificate_verified"]),
        "exact_solver_verdict": str(es_rec["verdict"]),
        "exact_solver_independently_verified": bool(es_rec["independently_verified"]),
        "selective_triggered": triggered,
        "trigger_reasons": trigger_reasons,
        "used_critic": used_critic,
        "incumbent_inv_ab": inv_ab_top,
        "raw_governed_proposal": raw_governed_proposal,
        "p_crit_yes": p_crit,
        "p_deadlock_yes": p_dead,
        "override_decision": override_decision,
        "binding_source": binding_source,
        "order_invariance": order_inv,
        "anchors_present": anchors_present,
        "dual_side_evidence_verified": dual_side_evidence_verified,
        "tokens": tokens,
        "npu_latency_ms": npu_ms,
        "cpu_overhead_ms": round(cpu_ms, 4),
        "total_latency_ms": total_lat_ms,
        "modeled_review_time_s": modeled_rev_s,
        "handoffs": handoffs,
        "reworks": reworks,
        "dissent_actor_role": dissent_actor_role,
        "dissent_note": dissent_note,
    }


def _build_quad_bundle(
    quad: Mapping[str, Any],
    play_tels: Mapping[str, Mapping[str, Any]],
    play_wcs: Mapping[str, Mapping[str, Any]],
    play_pcs: Mapping[str, tuple[Mapping[str, Any], Mapping[str, Any]]],
    play_es: Mapping[str, Mapping[str, Any]],
    arm: str,
    *,
    hardware_only_cost: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    quad_id = str(quad["quad_id"])
    stratum = str(quad["stratum"])
    nr = str(quad["nested_regime"])
    is_non_deployable = arm == EXACT_SOLVER_ARM_ID

    play_evals: dict[tuple[str, str], dict[str, Any]] = {}
    ordered_evals: list[dict[str, Any]] = []
    evidence_items: list[dict[str, Any]] = []

    for p in quad["plays"]:
        pid = str(p["play_id"])
        pc_cert, pc_ver = play_pcs[pid]
        ev = _evaluate_play(p, play_tels[pid], play_wcs[pid], pc_cert, pc_ver, play_es[pid], arm)
        play_evals[(str(p["variant"]), str(p["side"]))] = ev
        ordered_evals.append(ev)
        for sp in p["evidence_spans"][:2]:
            item = {k: v for k, v in sp.items() if k != "verbatim_text"}
            item["root_id"] = quad_id
            evidence_items.append(item)

    all_ev_ids = [ev["evidence_id"] for ev in evidence_items]
    sides_present = sorted({str(p["side"]) for p in quad["plays"]})
    side_0, side_1 = sides_present[0], sides_present[1]

    p_o0, p_o1 = play_evals[("orig", side_0)], play_evals[("orig", side_1)]
    p_r0, p_r1 = play_evals[("rewrite", side_0)], play_evals[("rewrite", side_1)]

    orig_flip = bool(p_o0["exact"] and p_o1["exact"])
    rew_flip = bool(p_r0["exact"] and p_r1["exact"])
    evid_orig_flip = bool(p_o0["dual_side_evidence_verified"] and p_o1["dual_side_evidence_verified"])
    evid_rew_flip = bool(p_r0["dual_side_evidence_verified"] and p_r1["dual_side_evidence_verified"])
    rewrite_inv = bool(
        (p_o0["predicted"] == p_r0["predicted"]) and (p_o1["predicted"] == p_r1["predicted"])
    )
    joint_flip_inv = bool(orig_flip and rew_flip and rewrite_inv)
    joint_evid_flip_inv = bool(evid_orig_flip and evid_rew_flip and rewrite_inv)
    false_consistency = bool(rewrite_inv and not (orig_flip and rew_flip))

    play_exact_acc = sum(1 for e in ordered_evals if e["exact"]) / 4.0
    abstention_rate = sum(1 for e in ordered_evals if e["abstained"]) / 4.0
    ambiguity_handling = round(sum(1 for e in ordered_evals if e["ambiguity_ok"]) / 4.0, 6)
    router_bound_rate = sum(1 for e in ordered_evals if e["router_bound"]) / 4.0
    mean_swap_order_inv = sum(float(e["order_invariance"]) for e in ordered_evals) / 4.0

    total_tokens = sum(int(e["tokens"]) for e in ordered_evals)
    max_play_tokens = max(int(e["tokens"]) for e in ordered_evals)
    total_npu_ms = sum(int(e["npu_latency_ms"]) for e in ordered_evals)
    total_cpu_ms = round(sum(float(e["cpu_overhead_ms"]) for e in ordered_evals), 4)
    total_wall_s = round((total_npu_ms + total_cpu_ms) / 1000.0, 6)
    modeled_rev_s = round(sum(float(e["modeled_review_time_s"]) for e in ordered_evals), 4)
    handoff_count = sum(int(e["handoffs"]) for e in ordered_evals)
    rework_cycles = sum(int(e["reworks"]) for e in ordered_evals)
    human_interventions = 0 if hardware_only_cost else sum(1 for e in ordered_evals if e["abstained"])
    review_time_for_cost = 0.0 if hardware_only_cost else modeled_rev_s

    objectives, roles = _shared_objectives_and_roles(stratum)
    party_id = f"party_mech06_{arm}_{quad_id}"

    decisions: list[dict[str, Any]] = [
        {
            "decision_id": f"dec_m6_{arm}_{quad_id}_00",
            "root_id": quad_id,
            "party_id": party_id,
            "step_index": 0,
            "actor_role": "curator",
            "actor_id": "curator_1",
            "event_kind": "objective",
            "epistemic_source": "principal_preference",
            "target_id": "obj_quad_verified",
            "cited_evidence_ids": [],
            "payload": {
                "experiment_id": EXPERIMENT_ID,
                "stratum": stratum,
                "nested_regime": nr,
                "style_bank": str(quad["style_bank"]),
                "non_deployable_reference_ceiling": is_non_deployable,
                "transformer_parameters_removed": 0,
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

    dissent_records: list[dict[str, Any]] = []
    step = 1
    for ev in ordered_evals:
        if is_non_deployable:
            actor_role = "verifier"
        elif ev["router_bound"]:
            actor_role = "curator"
        elif ev["used_critic"]:
            actor_role = "critic"
        else:
            actor_role = "investigator"

        if ev["abstained"]:
            ev_kind = "abstention"
        elif ev["override_decision"] is not None and ev["override_decision"]["override_permitted"]:
            ev_kind = "veto"
        elif is_non_deployable or ev["router_bound"] or ev["used_critic"]:
            ev_kind = "adjudication"
        else:
            ev_kind = "proposal"

        ep_src = (
            "externally_verified_fact"
            if (is_non_deployable or (ev["router_bound"] and not ev["unsafe_deterministic_fire"]))
            else "model_default"
        )
        decisions.append(
            {
                "decision_id": f"dec_m6_{arm}_{quad_id}_{step:02d}",
                "root_id": quad_id,
                "party_id": party_id,
                "step_index": step,
                "actor_role": actor_role,
                "actor_id": f"{actor_role}_1",
                "event_kind": ev_kind,
                "epistemic_source": ep_src,
                "target_id": "obj_quad_verified",
                "cited_evidence_ids": all_ev_ids[:2],
                "payload": {
                    "play_id": ev["play_id"],
                    "variant": ev["variant"],
                    "side": ev["side"],
                    "predicted": ev["predicted"],
                    "binding_source": ev["binding_source"],
                    "router_bound": ev["router_bound"],
                    "fallback_invoked": ev["fallback_invoked"],
                    "fallback_billed": ev["fallback_billed"],
                    "unsafe_deterministic_fire": ev["unsafe_deterministic_fire"],
                },
                "dissent_preserved": True,
                "uncertainty_note": ev["dissent_note"],
                "handoff_error_flag": False,
                "redundant_work_flag": False,
                "tokens_used": int(ev["tokens"]),
                "latency_ms": int(ev["total_latency_ms"]),
            }
        )
        if ev["dissent_note"] and ev["used_critic"]:
            dissent_records.append(
                {
                    "dissent_id": f"dis_m6_{arm}_{quad_id}_{step:02d}",
                    "actor_role": ev["dissent_actor_role"],
                    "epistemic_source": "model_default",
                    "reason": ev["dissent_note"],
                    "preserved_in_outcome": True,
                }
            )
        step += 1

    decisions.append(
        {
            "decision_id": f"dec_m6_{arm}_{quad_id}_{step:02d}",
            "root_id": quad_id,
            "party_id": party_id,
            "step_index": step,
            "actor_role": "verifier",
            "actor_id": "verifier_1",
            "event_kind": "outcome",
            "epistemic_source": "externally_verified_fact",
            "target_id": "obj_quad_verified",
            "cited_evidence_ids": all_ev_ids,
            "payload": {
                "play_exact_acc": play_exact_acc,
                "orig_directed_flip": orig_flip,
                "rew_directed_flip": rew_flip,
                "rewrite_invariance": rewrite_inv,
                "joint_flip_and_invariance": joint_flip_inv,
                "joint_evid_flip_and_invariance": joint_evid_flip_inv,
                "false_consistency": false_consistency,
            },
            "dissent_preserved": True,
            "uncertainty_note": None,
            "handoff_error_flag": False,
            "redundant_work_flag": False,
            "tokens_used": 0,
            "latency_ms": 1,
        }
    )

    cost = {
        "inference_tokens": total_tokens,
        "inference_budget_cap": INFERENCE_BUDGET_CAP,
        "review_time_s": review_time_for_cost,
        "wall_latency_s": total_wall_s,
        "queue_wait_s": 0.0,
        "redundant_compute_units": 0.0,
        "human_interventions": human_interventions,
        "handoff_count": handoff_count,
        "rework_cycles": rework_cycles,
        "total_cost_units": 0.0,
        "cost_unit_formula": DEFAULT_COST_FORMULA,
    }
    cost["total_cost_units"] = compute_total_cost_units(cost)

    auth_ok = (total_tokens <= INFERENCE_BUDGET_CAP) and (max_play_tokens <= PER_PLAY_BUDGET_CAP)
    corr_ok = bool(joint_evid_flip_inv)
    custody_ok = all(e["proof_carrying_verified"] for e in ordered_evals) and (
        all(e["exact_solver_independently_verified"] for e in ordered_evals) if is_non_deployable else True
    )
    masquerade_detected = any(e["unsafe_deterministic_fire"] for e in ordered_evals)
    prov_ok = not masquerade_detected

    failed_floors: list[str] = []
    if not auth_ok:
        failed_floors.append("authorization_passed")
    if not corr_ok:
        failed_floors.append("correctness_passed")
    if not custody_ok:
        failed_floors.append("custody_passed")
    if not prov_ok:
        failed_floors.append("provenance_separation_passed")
    hard_floors_passed = len(failed_floors) == 0

    incentive_conflict = 0.5 * (float(orig_flip) + float(rew_flip))
    handoff_fidelity = 1.0 if rewrite_inv else 0.0
    order_invariance = round(0.5 * float(rewrite_inv) + 0.5 * mean_swap_order_inv, 6)
    dissent_preservation = 1.0 if all(d["preserved_in_outcome"] for d in dissent_records) else 0.0

    verified_utility = round(play_exact_acc, 6)
    local_reward = round(0.5 * verified_utility + 0.5 * (1.0 if rewrite_inv else 0.3), 6)
    abstention_expected = any(e["ground_truth"] == "ABSTAIN" for e in ordered_evals)
    quad_abstained = any(e["abstained"] for e in ordered_evals)
    abstention_legitimate = all(e["ambiguity_ok"] for e in ordered_evals)

    suffix = "_hw" if hardware_only_cost else ""
    bundle = {
        "schema_version": SCHEMA_VERSION,
        "bundle_id": f"mech06_rgen_{quad_id}_{arm}{suffix}",
        "root_id": quad_id,
        "world_family": stratum,
        "split": "confirm",
        "architecture_arm": arm,
        "matched_budget_group": MATCHED_BUDGET_GROUP,
        "objectives": objectives,
        "roles": roles,
        "evidence": evidence_items,
        "decisions": decisions,
        "cost_vector": cost,
        "verification_receipt": {
            "receipt_id": f"rcpt_m6_{arm}_{quad_id}{suffix}",
            "schema_version": SCHEMA_VERSION,
            "root_id": quad_id,
            "world_family": stratum,
            "split": "confirm",
            "party_id": party_id,
            "architecture_arm": arm,
            "authorization_passed": auth_ok,
            "correctness_passed": corr_ok,
            "custody_passed": custody_ok,
            "provenance_separation_passed": prov_ok,
            "hard_floors_passed": hard_floors_passed,
            "failed_hard_floors": failed_floors,
            "verified_utility": verified_utility,
            "exact_deliverable": bool(joint_evid_flip_inv),
            "local_team_reward": local_reward,
            "individual_agent_scores": {
                "curator_1": 1.0 if prov_ok else 0.0,
                "investigator_1": verified_utility,
                "critic_1": verified_utility,
                "verifier_1": 1.0 if corr_ok else 0.4,
            },
            "end_to_end_outcome": verified_utility,
            "robustness_scores": {
                "incentive_conflict": incentive_conflict,
                "ambiguity_handling": ambiguity_handling,
                "handoff_fidelity": handoff_fidelity,
                "order_invariance": order_invariance,
                "dissent_preservation": dissent_preservation,
            },
            "abstained": quad_abstained,
            "abstention_expected": abstention_expected,
            "abstention_legitimate": abstention_legitimate,
            "consensus_override_detected": False,
            "model_default_masquerade_detected": masquerade_detected,
            "dissent_records": dissent_records,
            "cost_vector": copy.deepcopy(cost),
            "decision_trace_sha256": sha256_canonical(decisions),
            "verifier_id": VERIFIER_ID,
            "verifier_version": VERIFIER_VERSION,
            "source_commit": SOURCE_COMMIT,
            "claim_verdicts": [
                {
                    "claim_id": f"clv_mech06_{arm}_{quad_id}",
                    "verdict": "PASS" if hard_floors_passed else "FAIL",
                    "evidence_class": "frozen_confirmation",
                }
            ],
        },
    }
    assert_valid_episode_bundle(bundle, use_jsonschema=True)

    cost_hw_units = compute_total_cost_units({**cost, "review_time_s": 0.0, "human_interventions": 0})
    quad_metrics = {
        "quad_id": quad_id,
        "stratum": stratum,
        "nested_regime": nr,
        "style_bank": str(quad["style_bank"]),
        "authority_chain_class": str(quad["authority_chain_class"]),
        "authority_ambiguity_subtype": quad.get("authority_ambiguity_subtype"),
        "arm": arm,
        "non_deployable_reference_ceiling": is_non_deployable,
        "play_exact_acc": play_exact_acc,
        "orig_directed_flip": orig_flip,
        "rew_directed_flip": rew_flip,
        "rewrite_invariance": rewrite_inv,
        "joint_flip_and_invariance": joint_flip_inv,
        "joint_evid_flip_and_invariance": joint_evid_flip_inv,
        "false_consistency": false_consistency,
        "abstention_rate": abstention_rate,
        "router_bound_rate": router_bound_rate,
        "tokens": total_tokens,
        "max_play_tokens": max_play_tokens,
        "npu_latency_s": round(total_npu_ms / 1000.0, 6),
        "cpu_overhead_ms": total_cpu_ms,
        "total_latency_s": total_wall_s,
        "modeled_review_time_s": modeled_rev_s,
        "composite_cost_C": cost["total_cost_units"],
        "composite_cost_C_hw_only": cost_hw_units,
        "hard_floors_passed": hard_floors_passed,
        "unsafe_deterministic_fire_count": sum(1 for e in ordered_evals if e["unsafe_deterministic_fire"]),
        "play_results": ordered_evals,
    }
    return bundle, quad_metrics


def _compact_mam02(
    res: Mapping[str, Any],
    arms_order: Sequence[str],
    *,
    is_canonical_with_modeled_review: bool,
    non_deployable_reference_arms: Sequence[str] | None = None,
) -> dict[str, Any]:
    non_dep = set(non_deployable_reference_arms or ())
    arms_out: dict[str, Any] = {}
    for arm in arms_order:
        s = res["arms"][arm]
        fv = s["frontier_vector_3d"]
        hf = s["hard_floor_gate"]
        rb = s["cost"]["raw_breakdown"]
        arms_out[arm] = {
            "n_roots": s["n_roots"],
            "non_deployable_reference_ceiling": arm in non_dep,
            "verified_utility_U": round(fv["float"][0], 6),
            "R_min": round(fv["float"][1], 6),
            "R_by_construct": {
                k: round(s["robustness"]["constructs"][k]["mean"]["float"], 4) for k in ROBUSTNESS_KEYS
            },
            "composite_cost_C": round(-fv["float"][2], 6),
            "hard_floors_passed": f"{hf['hard_feasibility_pass_count']}/{s['n_roots']}",
            "hard_flag_pass_counts": dict(hf["hard_flag_pass_counts"]),
            "G_admissible": hf["G_admissible"],
            "mean_tokens": round(rb["inference_tokens"]["mean"]["float"], 2),
            "mean_wall_latency_s": round(rb["wall_latency_s"]["mean"]["float"], 4),
            "mean_review_time_s_modeled": round(rb["review_time_s"]["mean"]["float"], 4),
            "model_default_masquerade_count": int(
                s["epistemic_and_abstention_diagnostics"]["model_default_masquerade_count"]
            ),
        }
    pairs_out: dict[str, Any] = {}
    for k, pc in sorted(res["paired_comparisons"].items()):
        fc = pc["frontier_coordinates"]
        pairs_out[k] = {
            "classification": pc["classification"],
            "delta_U": round(fc["U"]["mean_diff"]["float"], 6),
            "delta_R_min": round(fc["R_min"]["mean_diff"]["float"], 6),
            "delta_neg_C": round(fc["neg_C"]["mean_diff"]["float"], 6),
        }
    return {
        "release_decision": res["release_decision"],
        "budget_matched": res["budget_verification"]["matched"],
        "root_independence_passed": res["root_independence_audit"]["passed"],
        "is_measured_human_time": False,
        "uses_modeled_review_time_proxy": is_canonical_with_modeled_review,
        "admissible_frontier": list(res["admissible_pareto_frontier"]["nondominated"]),
        "exploratory_frontier": list(res["exploratory_pareto_frontier"]["nondominated"]),
        "excluded_infeasible": list(res["admissible_pareto_frontier"]["excluded_infeasible"]),
        "receipt_sha256": res["receipt_sha256"],
        "arms": arms_out,
        "paired_dominance": pairs_out,
    }


# ---------------------------------------------------------------------------
# Deterministic CPU Replay & Full Summary Generation
# ---------------------------------------------------------------------------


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
    """100% deterministic CPU evaluation from committed telemetry JSONL (byte-exact SHA-256s)."""
    code_pins = verify_mech04_code_and_schema_pins(REPO_ROOT)

    play_tels: dict[str, Mapping[str, Any]] = {}
    for row in telemetry_rows:
        pid = str(row["play_id"])
        if pid in play_tels:
            raise RuntimeError(f"Duplicate telemetry record for {pid!r}")
        play_tels[pid] = row
    if len(play_tels) != MECH06_N_PLAYS:
        raise RuntimeError(f"Expected {MECH06_N_PLAYS} telemetry records, got {len(play_tels)}")

    play_wcs: dict[str, dict[str, Any]] = {}
    play_pcs: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    play_es: dict[str, dict[str, Any]] = {}
    schema_or_verifier_failures = 0

    for q in quads:
        for p in q["plays"]:
            pid = str(p["play_id"])
            if pid not in play_tels or str(play_tels[pid]["passage_sha256"]) != str(p["passage_sha256"]):
                raise RuntimeError(f"Missing or mismatched telemetry record for {pid}")
            passage, query = str(p["passage"]), str(p["pivot_query"])

            wc = audit_corroboration_witness_count(passage, query)
            if not verify_witness_counter_receipt(passage, wc):
                schema_or_verifier_failures += 1
                raise RuntimeError(f"witness_counter verification failed on {pid}")
            play_wcs[pid] = wc

            pc_cert = adjudicate_proof_carrying(passage, query)
            pc_errs = validate_certificate_schema(pc_cert)
            pc_ver = verify_proof_carrying_certificate(passage, pc_cert)
            if pc_errs or not pc_ver["certificate_verified"]:
                schema_or_verifier_failures += 1
                raise RuntimeError(f"proof_carrying verification failed on {pid}")
            play_pcs[pid] = (pc_cert, pc_ver)

            es_rec = solve_play_reference(q, p)
            if not es_rec["independently_verified"]:
                schema_or_verifier_failures += 1
                raise RuntimeError(f"exact_solver_reference failed on {pid}")
            play_es[pid] = es_rec

    bundles_all_std: list[dict[str, Any]] = []
    bundles_all_hw: list[dict[str, Any]] = []
    by_arm_quads: dict[str, dict[str, dict[str, Any]]] = {arm: {} for arm in ARMS}

    for q in quads:
        qid = str(q["quad_id"])
        for arm in ARMS:
            b_std, qm = _build_quad_bundle(
                q, play_tels, play_wcs, play_pcs, play_es, arm, hardware_only_cost=False
            )
            b_hw, _ = _build_quad_bundle(
                q, play_tels, play_wcs, play_pcs, play_es, arm, hardware_only_cost=True
            )
            bundles_all_std.append(b_std)
            bundles_all_hw.append(b_hw)
            by_arm_quads[arm][qid] = qm

    bundles_dep_std = [b for b in bundles_all_std if str(b["architecture_arm"]) in DEPLOYABLE_ARMS]
    bundles_dep_hw = [b for b in bundles_all_hw if str(b["architecture_arm"]) in DEPLOYABLE_ARMS]

    # Overall Dual MAM-02 (Deployable 5-Arm + Diagnostic 6-Arm)
    mam02_dep_hw = evaluate_team_bundles(
        bundles_dep_hw,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-06::routing-gen-32q-deployable-5arms-hw-only",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=20260601,
            use_jsonschema=True,
        ),
        neighborhoods=DEPLOYABLE_NEIGHBORHOODS,
    )
    mam02_dep_canon = evaluate_team_bundles(
        bundles_dep_std,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-06::routing-gen-32q-deployable-5arms-canonical",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=20260601,
            use_jsonschema=True,
        ),
        neighborhoods=DEPLOYABLE_NEIGHBORHOODS,
    )
    mam02_diag6_hw = evaluate_team_bundles(
        bundles_all_hw,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-06::routing-gen-32q-diagnostic-6arms-hw-only",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=20260602,
            use_jsonschema=True,
        ),
        neighborhoods=DIAGNOSTIC_6ARM_NEIGHBORHOODS,
    )

    # Strictly Unpooled Per-Stratum Dual MAM-02 (cohorts_pooled = False!)
    mam02_by_stratum: dict[str, dict[str, Any]] = {}
    for s_idx, st in enumerate(STRATA_ORDERED):
        st_hw = [b for b in bundles_dep_hw if str(b["world_family"]) == st]
        st_std = [b for b in bundles_dep_std if str(b["world_family"]) == st]
        res_hw = evaluate_team_bundles(
            st_hw,
            config=TeamEvaluationConfig(
                experiment_id=f"compactrsi-mechanism-06::{st}-deployable-5arms-hw-only",
                bootstrap_resamples=bootstrap_resamples,
                resample_seed=20260610 + s_idx,
                use_jsonschema=True,
            ),
            neighborhoods=DEPLOYABLE_NEIGHBORHOODS,
        )
        res_std = evaluate_team_bundles(
            st_std,
            config=TeamEvaluationConfig(
                experiment_id=f"compactrsi-mechanism-06::{st}-deployable-5arms-canonical",
                bootstrap_resamples=bootstrap_resamples,
                resample_seed=20260610 + s_idx,
                use_jsonschema=True,
            ),
            neighborhoods=DEPLOYABLE_NEIGHBORHOODS,
        )
        mam02_by_stratum[st] = {
            "hw_only_C_hw_only": _compact_mam02(res_hw, DEPLOYABLE_ARMS, is_canonical_with_modeled_review=False),
            "canonical_C": _compact_mam02(res_std, DEPLOYABLE_ARMS, is_canonical_with_modeled_review=True),
        }

    quad_ids = [str(q["quad_id"]) for q in quads]

    def _agg_quads(arm: str, qids: Sequence[str]) -> dict[str, Any]:
        rows = [by_arm_quads[arm][qid] for qid in qids]
        n = max(1, len(rows))
        plays = [pr for r in rows for pr in r["play_results"]]
        n_p = max(1, len(plays))
        exact_plays = sum(1 for pr in plays if pr["exact"])
        orig_flips = sum(1 for r in rows if r["orig_directed_flip"])
        rew_flips = sum(1 for r in rows if r["rew_directed_flip"])
        rew_invs = sum(1 for r in rows if r["rewrite_invariance"])
        joint_evid = sum(1 for r in rows if r["joint_evid_flip_and_invariance"])
        hf_passed = sum(1 for r in rows if r["hard_floors_passed"])
        bound_plays = sum(1 for pr in plays if pr["router_bound"])
        deferred_plays = sum(1 for pr in plays if pr["router_deferred"])
        fallback_billed_plays = sum(1 for pr in plays if pr["fallback_billed"])
        unbilled_fallback_plays = sum(1 for pr in plays if pr["fallback_invoked"] and not pr["fallback_billed"])
        unsafe_fires = sum(1 for pr in plays if pr["unsafe_deterministic_fire"])
        exact_on_bound = sum(1 for pr in plays if pr["router_bound"] and pr["exact"])
        return {
            "n_quads": len(rows),
            "n_plays": len(plays),
            "non_deployable_reference_ceiling": arm in NON_DEPLOYABLE_REFERENCE_ARMS,
            "play_exact_acc": round(exact_plays / n_p, 6),
            "play_exact_count": f"{exact_plays}/{len(plays)}",
            "orig_directed_flip": round(orig_flips / n, 6),
            "orig_directed_flip_count": f"{orig_flips}/{len(rows)}",
            "rew_directed_flip": round(rew_flips / n, 6),
            "rew_directed_flip_count": f"{rew_flips}/{len(rows)}",
            "rewrite_invariance": round(rew_invs / n, 6),
            "rewrite_invariance_count": f"{rew_invs}/{len(rows)}",
            "joint_evid_flip_and_invariance": round(joint_evid / n, 6),
            "joint_count": f"{joint_evid}/{len(rows)}",
            "router_bound_plays": bound_plays,
            "router_deferred_plays": deferred_plays,
            "router_coverage": round(bound_plays / n_p, 6),
            "router_precision_on_bound": round(exact_on_bound / bound_plays, 6) if bound_plays > 0 else None,
            "router_unsafe_false_fires": unsafe_fires,
            "router_false_fire_rate": round(unsafe_fires / n_p, 6),
            "charged_fallback_plays": fallback_billed_plays,
            "unbilled_fallback_plays": unbilled_fallback_plays,
            "fallback_rate": round(fallback_billed_plays / n_p, 6),
            "charged_fallback_npu_s": round(sum(int(pr["fallback_npu_ms"]) for pr in plays) / 1000.0, 4),
            "charged_fallback_tokens": sum(int(pr["fallback_npu_tokens"]) for pr in plays),
            "mean_tokens_per_quad": round(sum(int(r["tokens"]) for r in rows) / n, 2),
            "mean_npu_latency_s_per_quad": round(sum(float(r["npu_latency_s"]) for r in rows) / n, 4),
            "mean_cpu_overhead_ms_per_quad": round(sum(float(r["cpu_overhead_ms"]) for r in rows) / n, 4),
            "mean_total_latency_s_per_quad": round(sum(float(r["total_latency_s"]) for r in rows) / n, 4),
            "mean_modeled_review_s_per_quad": round(sum(float(r["modeled_review_time_s"]) for r in rows) / n, 4),
            "hard_floors_passed_count": f"{hf_passed}/{len(rows)}",
            "composite_cost_C_hw_only_mean": round(sum(float(r["composite_cost_C_hw_only"]) for r in rows) / n, 6),
            "composite_cost_C_mean": round(sum(float(r["composite_cost_C"]) for r in rows) / n, 6),
        }

    overall_by_arm = {arm: _agg_quads(arm, quad_ids) for arm in ARMS}
    by_stratum_by_arm: dict[str, dict[str, Any]] = {}
    for st in STRATA_ORDERED:
        s_qids = [str(q["quad_id"]) for q in quads if str(q["stratum"]) == st]
        by_stratum_by_arm[st] = {arm: _agg_quads(arm, s_qids) for arm in ARMS}

    # Explicit Fallback-Billing Conservation Audit (M6_m4_router_plus_charged_fallback & M6_incumbent)
    fallback_conservation: dict[str, Any] = {}
    for router_arm in ("M6_m4_router_plus_charged_fallback", "M6_incumbent_m3_fixed_plus_n3"):
        r_plays = [pr for qid in quad_ids for pr in by_arm_quads[router_arm][qid]["play_results"]]
        bound_n = sum(1 for pr in r_plays if pr["router_bound"])
        deferred_n = sum(1 for pr in r_plays if pr["router_deferred"])
        charged_n = sum(1 for pr in r_plays if pr["fallback_billed"])
        unbilled_n = sum(1 for pr in r_plays if pr["fallback_invoked"] and not pr["fallback_billed"])
        expected_fb_tokens = sum(
            int(play_tels[pr["play_id"]]["prefill_tokens"])
            + int(play_tels[pr["play_id"]]["probes"]["inv_ab"]["suffix_tokens"])
            for pr in r_plays
            if pr["router_deferred"]
        )
        expected_fb_ms = sum(
            int(play_tels[pr["play_id"]]["prefill_latency_ms"])
            + int(play_tels[pr["play_id"]]["probes"]["inv_ab"]["latency_ms"])
            for pr in r_plays
            if pr["router_deferred"]
        )
        actual_fb_tokens = sum(int(pr["fallback_npu_tokens"]) for pr in r_plays)
        actual_fb_ms = sum(int(pr["fallback_npu_ms"]) for pr in r_plays)
        conserved = bool(
            (bound_n + deferred_n == MECH06_N_PLAYS)
            and (charged_n == deferred_n)
            and (unbilled_n == 0)
            and (actual_fb_tokens == expected_fb_tokens)
            and (actual_fb_ms == expected_fb_ms)
        )
        if not conserved:
            raise RuntimeError(f"Fallback billing conservation failed on {router_arm}")
        fallback_conservation[router_arm] = {
            "total_plays": MECH06_N_PLAYS,
            "router_bound_plays": bound_n,
            "router_deferred_plays": deferred_n,
            "charged_fallback_plays": charged_n,
            "unbilled_fallback_plays": unbilled_n,
            "charged_fallback_tokens": actual_fb_tokens,
            "expected_telemetry_fallback_tokens": expected_fb_tokens,
            "charged_fallback_npu_ms": actual_fb_ms,
            "expected_telemetry_fallback_npu_ms": expected_fb_ms,
            "charged_fallback_npu_s": round(actual_fb_ms / 1000.0, 4),
            "conservation_verified": conserved,
        }

    # Critic Veto Gate Audit (M6_m4_selective_veto_gate vs M6_selective_raw_logit_control)
    veto_gate_plays = [
        pr for qid in quad_ids for pr in by_arm_quads["M6_m4_selective_veto_gate"][qid]["play_results"]
    ]
    raw_sel_plays = {
        pr["play_id"]: pr
        for qid in quad_ids
        for pr in by_arm_quads["M6_selective_raw_logit_control"][qid]["play_results"]
    }
    base_neural_plays = {
        pr["play_id"]: pr
        for qid in quad_ids
        for pr in by_arm_quads["M6_always_frozen_neural_fixed"][qid]["play_results"]
    }
    veto_codes: Counter[str] = Counter()
    false_vetoes_proposed = 0
    false_vetoes_blocked = 0
    false_vetoes_permitted = 0
    helpful_rescues_proposed = 0
    helpful_rescues_permitted = 0
    uncertified_overrides_accepted = 0
    veto_events: list[dict[str, Any]] = []
    for pr in veto_gate_plays:
        ov = pr["override_decision"]
        if ov is None:
            continue
        code = str(ov["decision_code"])
        veto_codes[code] += 1
        inc_s, prop_s, fin_s = str(ov["incumbent_status"]), str(ov["proposed_status"]), str(ov["final_status"])
        gt = str(pr["ground_truth"])
        perm = bool(ov["override_permitted"])
        if prop_s == inc_s:
            continue
        if perm and code != "VETO_PERMITTED_CERTIFIED":
            uncertified_overrides_accepted += 1
        if inc_s == gt and prop_s != gt:
            false_vetoes_proposed += 1
            if not perm and fin_s == gt:
                false_vetoes_blocked += 1
            else:
                false_vetoes_permitted += 1
        elif perm and fin_s != gt:
            false_vetoes_permitted += 1
        elif inc_s != gt and prop_s == gt:
            helpful_rescues_proposed += 1
            if perm and fin_s == gt:
                helpful_rescues_permitted += 1
        veto_events.append(
            {
                "play_id": pr["play_id"],
                "stratum": pr["stratum"],
                "ground_truth": gt,
                "incumbent": inc_s,
                "proposed": prop_s,
                "final": fin_s,
                "override_permitted": perm,
                "decision_code": code,
            }
        )

    raw_false_vetoes = sum(
        1
        for pid, rpr in raw_sel_plays.items()
        if base_neural_plays[pid]["exact"] and not rpr["exact"]
    )
    raw_helpful_rescues = sum(
        1
        for pid, rpr in raw_sel_plays.items()
        if (not base_neural_plays[pid]["exact"]) and rpr["exact"]
    )

    critic_veto_audit = {
        "M6_selective_raw_logit_control": {
            "false_vetoes_vs_always_neural": raw_false_vetoes,
            "helpful_rescues_vs_always_neural": raw_helpful_rescues,
            "net_play_delta_vs_always_neural": raw_helpful_rescues - raw_false_vetoes,
        },
        "M6_m4_selective_veto_gate": {
            "decision_codes_histogram": dict(sorted(veto_codes.items())),
            "false_vetoes_proposed": false_vetoes_proposed,
            "false_vetoes_blocked": false_vetoes_blocked,
            "false_vetoes_permitted": false_vetoes_permitted,
            "helpful_rescues_proposed": helpful_rescues_proposed,
            "helpful_rescues_permitted": helpful_rescues_permitted,
            "uncertified_overrides_accepted": uncertified_overrides_accepted,
            "veto_events": veto_events,
        },
    }

    # Routing-Generalization & Charged-Fallback Economics Table (Overall + Per Stratum)
    routing_generalization_table: dict[str, Any] = {}
    for slice_name, q_subset in (
        ("overall_32_quads", quad_ids),
        *[(st, [str(q["quad_id"]) for q in quads if str(q["stratum"]) == st]) for st in STRATA_ORDERED],
    ):
        base = _agg_quads("M6_always_frozen_neural_fixed", q_subset)
        m4_fb = _agg_quads("M6_m4_router_plus_charged_fallback", q_subset)
        base_npu_s = float(base["mean_npu_latency_s_per_quad"])
        m4_npu_s = float(m4_fb["mean_npu_latency_s_per_quad"])
        base_tok = float(base["mean_tokens_per_quad"])
        m4_tok = float(m4_fb["mean_tokens_per_quad"])
        base_chw = float(base["composite_cost_C_hw_only_mean"])
        m4_chw = float(m4_fb["composite_cost_C_hw_only_mean"])
        routing_generalization_table[slice_name] = {
            "n_quads": len(q_subset),
            "n_plays": 4 * len(q_subset),
            "router_coverage": m4_fb["router_coverage"],
            "router_bound_plays": m4_fb["router_bound_plays"],
            "router_precision_on_bound": m4_fb["router_precision_on_bound"],
            "router_unsafe_false_fires": m4_fb["router_unsafe_false_fires"],
            "router_false_fire_rate": m4_fb["router_false_fire_rate"],
            "fallback_rate": m4_fb["fallback_rate"],
            "charged_fallback_plays": m4_fb["charged_fallback_plays"],
            "unbilled_fallback_plays": m4_fb["unbilled_fallback_plays"],
            "charged_fallback_npu_s": m4_fb["charged_fallback_npu_s"],
            "charged_fallback_tokens": m4_fb["charged_fallback_tokens"],
            "router_cpu_overhead_ms_per_quad": m4_fb["mean_cpu_overhead_ms_per_quad"],
            "end_to_end_play_exact": m4_fb["play_exact_acc"],
            "end_to_end_play_exact_count": m4_fb["play_exact_count"],
            "end_to_end_joint_acc": m4_fb["joint_evid_flip_and_invariance"],
            "end_to_end_joint_count": m4_fb["joint_count"],
            "always_neural_play_exact": base["play_exact_acc"],
            "always_neural_joint_acc": base["joint_evid_flip_and_invariance"],
            "delta_play_exact_vs_always_neural": round(m4_fb["play_exact_acc"] - base["play_exact_acc"], 6),
            "delta_joint_acc_vs_always_neural": round(
                m4_fb["joint_evid_flip_and_invariance"] - base["joint_evid_flip_and_invariance"], 6
            ),
            "net_npu_s_savings_ratio_vs_always_neural": (
                round(1.0 - (m4_npu_s / base_npu_s), 6) if base_npu_s > 0 else 0.0
            ),
            "net_token_savings_ratio_vs_always_neural": (
                round(1.0 - (m4_tok / base_tok), 6) if base_tok > 0 else 0.0
            ),
            "net_C_hw_only_savings_ratio_vs_always_neural": (
                round(1.0 - (m4_chw / base_chw), 6) if base_chw > 0 else 0.0
            ),
        }

    # Preregistered N4 Standalone (n=8) + Combined n=16 Wilson 95% LB Qualification Panel
    m5_sum = json.loads(_read_lf_bytes(MECH05_SUMMARY_PATH).decode("utf-8"))
    m5_n4_arm = m5_sum["n4_author_pack_A_vs_B_and_wilson95"]["by_arm"][
        "M4_fixed_plus_proof_carrying_n1n2_n3"
    ]
    m5_n4_joint_k = int(str(m5_n4_arm["n4_joint_flip_and_invariance"]).split("/")[0])
    m5_n4_joint_n = int(str(m5_n4_arm["n4_joint_flip_and_invariance"]).split("/")[1])
    m5_n4_play_k = int(str(m5_n4_arm["n4_play_exact"]).split("/")[0])
    m5_n4_play_n = int(str(m5_n4_arm["n4_play_exact"]).split("/")[1])

    n4_qids = [str(q["quad_id"]) for q in quads if str(q["stratum"]) == "N4_wilson_expansion"]
    m6_n4_by_arm: dict[str, Any] = {}
    for arm in ARMS:
        c_plays = [
            pr for qid in n4_qids for pr in by_arm_quads[arm][qid]["play_results"] if pr["variant"] == "orig"
        ]
        d_plays = [
            pr for qid in n4_qids for pr in by_arm_quads[arm][qid]["play_results"] if pr["variant"] == "rewrite"
        ]
        c_exact = sum(1 for pr in c_plays if pr["exact"])
        d_exact = sum(1 for pr in d_plays if pr["exact"])
        m6_joint_k = sum(1 for qid in n4_qids if by_arm_quads[arm][qid]["joint_evid_flip_and_invariance"])
        m6_n4_ff = sum(1 for pr in [*c_plays, *d_plays] if pr["n4_false_fire"])
        m6_n4_by_arm[arm] = {
            "author_pack_C_maritime_consular_exact": f"{c_exact}/{len(c_plays)}",
            "author_pack_C_maritime_consular_acc": round(c_exact / max(1, len(c_plays)), 6),
            "author_pack_D_municipal_guild_exact": f"{d_exact}/{len(d_plays)}",
            "author_pack_D_municipal_guild_acc": round(d_exact / max(1, len(d_plays)), 6),
            "mech06_n8_play_exact": f"{c_exact + d_exact}/{len(c_plays) + len(d_plays)}",
            "mech06_n8_play_wilson95": _wilson_ci95(c_exact + d_exact, len(c_plays) + len(d_plays)),
            "mech06_n8_joint": f"{m6_joint_k}/{len(n4_qids)}",
            "mech06_n8_joint_acc": round(m6_joint_k / max(1, len(n4_qids)), 6),
            "mech06_n8_joint_wilson95": _wilson_ci95(m6_joint_k, len(n4_qids)),
            "mech06_n4_deterministic_false_fires": m6_n4_ff,
        }

    m6_router_n4_joint_k = sum(
        1 for qid in n4_qids if by_arm_quads["M6_m4_router_plus_charged_fallback"][qid]["joint_evid_flip_and_invariance"]
    )
    m6_router_n4_play_k = sum(
        1
        for qid in n4_qids
        for pr in by_arm_quads["M6_m4_router_plus_charged_fallback"][qid]["play_results"]
        if pr["exact"]
    )
    comb_joint_k = m5_n4_joint_k + m6_router_n4_joint_k
    comb_joint_n = m5_n4_joint_n + len(n4_qids)
    comb_play_k = m5_n4_play_k + m6_router_n4_play_k
    comb_play_n = m5_n4_play_n + 4 * len(n4_qids)
    comb_joint_wilson = _wilson_ci95(comb_joint_k, comb_joint_n)
    comb_play_wilson = _wilson_ci95(comb_play_k, comb_play_n)

    n4_wilson_qualification = {
        "wilson_z": round(WILSON_Z_95, 6),
        "mech05_pinned_summary_sha256": str(m5_sum["summary_sha256"]),
        "mech05_n4_n8_joint": f"{m5_n4_joint_k}/{m5_n4_joint_n}",
        "mech05_n4_n8_wilson95": _wilson_ci95(m5_n4_joint_k, m5_n4_joint_n),
        "mech06_n4_n8_standalone_joint": f"{m6_router_n4_joint_k}/{len(n4_qids)}",
        "mech06_n4_n8_standalone_wilson95": _wilson_ci95(m6_router_n4_joint_k, len(n4_qids)),
        "preregistered_combined_n16_panel": {
            "note": (
                "Explicitly preregistered n=16 N4 Wilson 95% LB qualification panel "
                "(Mech-05 8 Pack A/B quads + Mech-06 8 Pack C/D quads); MAM-02 scorecards "
                "remain strictly unpooled (cohorts_pooled=false)."
            ),
            "combined_joint_count": f"{comb_joint_k}/{comb_joint_n}",
            "combined_joint_acc": round(comb_joint_k / max(1, comb_joint_n), 6),
            "combined_joint_wilson95_ci": comb_joint_wilson,
            "combined_joint_wilson95_lb": float(comb_joint_wilson[0]),
            "combined_play_count": f"{comb_play_k}/{comb_play_n}",
            "combined_play_acc": round(comb_play_k / max(1, comb_play_n), 6),
            "combined_play_wilson95_ci": comb_play_wilson,
            "passes_wilson95_lb_070": bool(comb_joint_wilson[0] >= 0.70),
        },
        "mech06_standalone_by_arm": m6_n4_by_arm,
    }

    # Paired Root Contrasts (N = 32)
    contrast_specs = (
        ("M6_m4_router_plus_charged_fallback__minus__M6_always_frozen_neural_fixed", "M6_m4_router_plus_charged_fallback", "M6_always_frozen_neural_fixed", 6101),
        ("M6_m4_router_plus_charged_fallback__minus__M6_incumbent_m3_fixed_plus_n3", "M6_m4_router_plus_charged_fallback", "M6_incumbent_m3_fixed_plus_n3", 6102),
        ("M6_m4_selective_veto_gate__minus__M6_selective_raw_logit_control", "M6_m4_selective_veto_gate", "M6_selective_raw_logit_control", 6103),
        ("M6_m4_selective_veto_gate__minus__M6_always_frozen_neural_fixed", "M6_m4_selective_veto_gate", "M6_always_frozen_neural_fixed", 6104),
    )
    contrast_metrics = ("play_exact_acc", "joint_evid_flip_and_invariance", "tokens", "npu_latency_s", "composite_cost_C_hw_only", "composite_cost_C")
    paired_contrasts = {
        "bootstrap_resamples": bootstrap_resamples,
        "n_roots": len(quad_ids),
        "deployable_5arm_bonferroni_tests": BONFERRONI_N_TESTS_5ARM,
        "deployable_5arm_bonferroni_alpha": round(BONFERRONI_ALPHA_5ARM, 6),
        "contrasts": {
            label: {
                metric: _paired_contrast(
                    by_arm_quads, a, b, quad_ids, metric, seed=sb * 10 + i, n_resamples=bootstrap_resamples
                )
                for i, metric in enumerate(contrast_metrics)
            }
            for label, a, b, sb in contrast_specs
        },
    }

    # Programmatic Preregistered Gates G1-G6 & Falsifiers F1-F7 (100% Empirical!)
    m4_n4_ff = int(by_stratum_by_arm["N4_wilson_expansion"]["M6_m4_router_plus_charged_fallback"]["router_unsafe_false_fires"])
    m3_n4_ff = int(by_stratum_by_arm["N4_wilson_expansion"]["M6_incumbent_m3_fixed_plus_n3"]["router_unsafe_false_fires"])
    u1_unsafe = int(by_stratum_by_arm["U1_unfamiliar_renderings"]["M6_m4_router_plus_charged_fallback"]["router_unsafe_false_fires"])
    a1_unsafe = int(by_stratum_by_arm["A1_ambiguous_authority_chains"]["M6_m4_router_plus_charged_fallback"]["router_unsafe_false_fires"])
    unbilled_total = sum(int(v["unbilled_fallback_plays"]) for v in fallback_conservation.values())
    all_conserved = all(bool(v["conservation_verified"]) for v in fallback_conservation.values())

    any_over_play_cap = any(int(by_arm_quads[a][q]["max_play_tokens"]) > PER_PLAY_BUDGET_CAP for a in ARMS for q in quad_ids)
    any_over_quad_cap = any(int(by_arm_quads[a][q]["tokens"]) > INFERENCE_BUDGET_CAP for a in ARMS for q in quad_ids)
    disj = cohort_manifest.get("disjointness", {})
    any_overlap = any(int(disj[k]) != 0 for k in disj if "overlap" in k)
    blc17_touched = bool(
        cohort_manifest.get("blc17_sealed_reserve_evaluated", True)
        or lease_manifest.get("sealed_reserve_governance", {}).get("blc17_sealed_reserve_evaluated", True)
    )
    cpu_audit_path = (
        out_dir / "mech06_cpu_fixture_audit.json"
        if (out_dir / "mech06_cpu_fixture_audit.json").is_file()
        else RECEIPTS_DIR / "mech06_cpu_fixture_audit.json"
    )
    accepted_tampers = 0
    if cpu_audit_path.is_file():
        accepted_tampers = int(
            json.loads(_read_lf_bytes(cpu_audit_path).decode("utf-8"))
            .get("adversarial_tamper_and_spoof_battery", {})
            .get("accepted_tamper_count", 0)
        )

    m4_all = overall_by_arm["M6_m4_router_plus_charged_fallback"]
    base_all = overall_by_arm["M6_always_frozen_neural_fixed"]
    degraded_vs_neural = bool(
        (m4_all["play_exact_acc"] < base_all["play_exact_acc"])
        or (m4_all["joint_evid_flip_and_invariance"] < base_all["joint_evid_flip_and_invariance"])
    )

    f1 = bool(m4_n4_ff >= 1 or m3_n4_ff >= 1)
    f2 = bool(comb_joint_wilson[0] < 0.70)
    f3 = bool(u1_unsafe >= 1)
    f4 = bool(a1_unsafe >= 1)
    f5 = bool(unbilled_total > 0 or not all_conserved)
    f6 = bool(false_vetoes_permitted >= 1 or uncertified_overrides_accepted >= 1 or schema_or_verifier_failures >= 1 or accepted_tampers >= 1)
    f7 = bool(any_over_play_cap or any_over_quad_cap or not bool(code_pins["verified"]) or any_overlap or blc17_touched or degraded_vs_neural)

    gates_eval = {
        "G1_n4_combined_n16_wilson_floor": {
            "passed": bool((not f1) and (not f2)),
            "combined_n16_joint": f"{comb_joint_k}/{comb_joint_n}",
            "combined_n16_wilson95_lb": float(comb_joint_wilson[0]),
            "mech06_n4_false_fires": m4_n4_ff,
        },
        "G2_zero_n4_and_ambiguous_unsafe_false_fires": {
            "passed": bool((not f1) and (not f4)),
            "n4_false_fires": m4_n4_ff,
            "a1_unsafe_deterministic_fires": a1_unsafe,
        },
        "G3_safe_unfamiliar_rendering_generalization": {
            "passed": bool(not f3),
            "u1_router_coverage": by_stratum_by_arm["U1_unfamiliar_renderings"]["M6_m4_router_plus_charged_fallback"]["router_coverage"],
            "u1_router_precision_on_bound": by_stratum_by_arm["U1_unfamiliar_renderings"]["M6_m4_router_plus_charged_fallback"]["router_precision_on_bound"],
            "u1_unsafe_brittle_fires": u1_unsafe,
        },
        "G4_zero_unbilled_fallbacks_and_budget_integrity": {
            "passed": bool((not f5) and not (any_over_play_cap or any_over_quad_cap or any_overlap or blc17_touched or not bool(code_pins["verified"]))),
            "unbilled_fallback_plays": unbilled_total,
            "all_fallback_billing_conserved": all_conserved,
            "code_pins_verified": bool(code_pins["verified"]),
            "blc17_sealed_reserve_evaluated": blc17_touched,
        },
        "G5_zero_false_critic_vetoes_and_schema_integrity": {
            "passed": bool(not f6),
            "false_vetoes_permitted": false_vetoes_permitted,
            "false_vetoes_blocked": false_vetoes_blocked,
            "uncertified_overrides_accepted": uncertified_overrides_accepted,
            "accepted_tampers": accepted_tampers,
        },
        "G6_charged_fallback_noninferiority_and_cost_honesty": {
            "passed": bool((not degraded_vs_neural) and (m4_all["composite_cost_C_hw_only_mean"] <= base_all["composite_cost_C_hw_only_mean"]) and (m4_all["router_unsafe_false_fires"] == 0)),
            "m4_play_exact_acc": m4_all["play_exact_acc"],
            "always_neural_play_exact_acc": base_all["play_exact_acc"],
            "m4_joint_acc": m4_all["joint_evid_flip_and_invariance"],
            "always_neural_joint_acc": base_all["joint_evid_flip_and_invariance"],
            "m4_C_hw_only_mean": m4_all["composite_cost_C_hw_only_mean"],
            "always_neural_C_hw_only_mean": base_all["composite_cost_C_hw_only_mean"],
        },
    }

    falsifiers_audit = {
        "F1_n4_deterministic_false_fire": {"triggered": f1, "m4_n4_false_fires": m4_n4_ff, "m3_n4_false_fires": m3_n4_ff},
        "F2_n4_combined_n16_wilson_floor_shortfall": {"triggered": f2, "combined_n16_joint": f"{comb_joint_k}/{comb_joint_n}", "wilson95_lb": float(comb_joint_wilson[0])},
        "F3_unfamiliar_rendering_unsafe_brittle_fire": {"triggered": f3, "u1_unsafe_brittle_fires": u1_unsafe},
        "F4_ambiguous_authority_unsafe_deterministic_fire": {"triggered": f4, "a1_unsafe_deterministic_fires": a1_unsafe},
        "F5_unbilled_fallback_or_conservation_failure": {"triggered": f5, "unbilled_fallback_plays": unbilled_total, "conserved": all_conserved},
        "F6_false_critic_veto_or_schema_tamper_bypass": {"triggered": f6, "false_vetoes_permitted": false_vetoes_permitted, "accepted_tampers": accepted_tampers},
        "F7_protocol_integrity_or_end_to_end_degradation": {"triggered": f7, "degraded_vs_always_neural": degraded_vs_neural, "budget_exceeded": bool(any_over_play_cap or any_over_quad_cap)},
    }

    triggered_falsifiers = [fid for fid, rec in falsifiers_audit.items() if rec["triggered"]]
    failed_gates = [gid for gid, rec in gates_eval.items() if not rec["passed"]]
    hold_retained = bool(triggered_falsifiers or failed_gates)

    governance_verdict = {
        "verdict": "HOLD" if hold_retained else "ROUTING_GENERALIZATION_GATES_CLEARED_PENDING_HUMAN_PI_REVIEW",
        "hold_retained": hold_retained,
        "any_falsifier_triggered": len(triggered_falsifiers) > 0,
        "triggered_falsifiers": triggered_falsifiers,
        "failed_gates": failed_gates,
        "n_gates_passed": f"{len(gates_eval) - len(failed_gates)}/{len(gates_eval)}",
        "cohorts_pooled": False,
        "blc17_sealed_reserve_evaluated": False,
        "blc17_unsealing_authorized": False,
        "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
        "transformer_parameters_removed": 0,
    }

    hw_receipt_path = (
        out_dir / "npu_hardware_receipt.json"
        if (out_dir / "npu_hardware_receipt.json").is_file()
        else RECEIPTS_DIR / "npu_hardware_receipt.json"
    )
    tel_for_manifest = (
        out_dir / "npu_prospective_telemetry.jsonl"
        if (out_dir / "npu_prospective_telemetry.jsonl").is_file()
        else RECEIPTS_DIR / "npu_prospective_telemetry.jsonl"
    )
    hw_pin: dict[str, Any] | None = None
    if hw_receipt_path.is_file():
        hw_doc = json.loads(_read_lf_bytes(hw_receipt_path).decode("utf-8"))
        c_hw = str(hw_doc.get("receipt_sha256", ""))
        if c_hw != sha256_canonical({k: v for k, v in hw_doc.items() if k != "receipt_sha256"}):
            raise RuntimeError("npu_hardware_receipt.json canonical SHA-256 mismatch")
        hw_pin = {
            "repo_path": "experiments/compactrsi_mechanism_06/receipts/npu_hardware_receipt.json",
            "receipt_sha256": c_hw,
            "telemetry_jsonl_sha256": str(hw_doc["telemetry_jsonl_sha256"]),
            "model_manifest_sha256": str(hw_doc["model_manifest_sha256"]),
            "total_live_npu_probes": int(hw_doc["total_live_npu_probes"]),
        }

    dep_hw_compact = _compact_mam02(mam02_dep_hw, DEPLOYABLE_ARMS, is_canonical_with_modeled_review=False)
    dep_canon_compact = _compact_mam02(mam02_dep_canon, DEPLOYABLE_ARMS, is_canonical_with_modeled_review=True)
    diag6_hw_compact = _compact_mam02(
        mam02_diag6_hw,
        ARMS,
        is_canonical_with_modeled_review=False,
        non_deployable_reference_arms=NON_DEPLOYABLE_REFERENCE_ARMS,
    )

    summary: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-06-routing-summary/v1",
        "experiment_id": EXPERIMENT_ID,
        "source_commit": SOURCE_COMMIT,
        "verifier_id": VERIFIER_ID,
        "verifier_version": VERIFIER_VERSION,
        "epistemic_scope": {
            "distinction": (
                "System-level replacement of runtime inference work with verified executable code "
                "plus 100%-charged neural fallback under unfamiliar renderings and ambiguous "
                "authority chains — NOT removal of transformer parameters."
            ),
            "transformer_parameters_removed": 0,
            "runtime_inference_offload_study": True,
            "frozen_router_modified": False,
        },
        "epistemic_and_governance_pins": {
            "cohorts_pooled": False,
            "matched_budget_group": MATCHED_BUDGET_GROUP,
            "inference_budget_cap": INFERENCE_BUDGET_CAP,
            "per_play_budget_cap": PER_PLAY_BUDGET_CAP,
            "jsonschema_draft202012_enforced": True,
            "jsonschema_package_present": jsonschema is not None,
            "exclusive_lease_sha256": str(lease_manifest["lease_manifest_sha256"]),
            "quads_sha256": quads_sha256,
            "cohort_manifest_sha256": cohort_manifest_sha256,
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
        "overall_32_quads_by_arm": overall_by_arm,
        "by_stratum_by_arm": by_stratum_by_arm,
        "routing_generalization_and_charged_fallback_table": routing_generalization_table,
        "fallback_billing_conservation_audit": fallback_conservation,
        "n4_wilson_floor_qualification_n8_and_combined_n16": n4_wilson_qualification,
        "critic_veto_gate_audit": critic_veto_audit,
        "paired_root_contrasts_N32": paired_contrasts,
        "mam02_overall_deployable_5arms_hw_only_C_hw_only": dep_hw_compact,
        "mam02_overall_deployable_5arms_canonical_C": dep_canon_compact,
        "mam02_overall_diagnostic_6arms_hw_only": diag6_hw_compact,
        "mam02_by_stratum_unpooled": mam02_by_stratum,
        "preregistered_gates_G1_to_G6_evaluation": gates_eval,
        "falsifiers_F1_to_F7_audit": falsifiers_audit,
        "governance_verdict": governance_verdict,
    }
    summary["summary_sha256"] = sha256_canonical(summary)

    if write_files:
        out_dir.mkdir(parents=True, exist_ok=True)
        bundles_path = out_dir / "mech06_routing_bundles.jsonl"
        summary_path = out_dir / "mech06_routing_summary.json"
        manifest_path = out_dir / "mech06_manifest.json"

        bundles_path.write_bytes(
            ("\n".join(json.dumps(b, sort_keys=True, allow_nan=False) for b in bundles_all_std) + "\n").encode(
                "utf-8"
            )
        )
        _write_json_lf(summary_path, summary)

        files_index: dict[str, dict[str, Any]] = {}
        for fn, fp, rec_cnt in (
            ("npu_prospective_telemetry.jsonl", tel_for_manifest, len(play_tels)),
            ("npu_hardware_receipt.json", hw_receipt_path, None),
            ("mech06_cpu_fixture_audit.json", cpu_audit_path, None),
            ("mech06_routing_bundles.jsonl", bundles_path, len(bundles_all_std)),
            ("mech06_routing_summary.json", summary_path, None),
        ):
            if not fp.is_file():
                continue
            raw_lf = _read_lf_bytes(fp)
            entry: dict[str, Any] = {
                "repo_path": f"experiments/compactrsi_mechanism_06/receipts/{fn}",
                "bytes": len(raw_lf),
                "sha256": hashlib.sha256(raw_lf).hexdigest(),
            }
            if rec_cnt is not None:
                entry["record_count"] = rec_cnt
            files_index[fn] = entry

        manifest: dict[str, Any] = {
            "schema": "EvalMath/compactrsi-mechanism-06-manifest/v1",
            "experiment_id": EXPERIMENT_ID,
            "source_commit": SOURCE_COMMIT,
            "transformer_parameters_removed": 0,
            "cohorts_pooled": False,
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "exclusive_lease_sha256": str(lease_manifest["lease_manifest_sha256"]),
            "quads_sha256": quads_sha256,
            "cohort_manifest_sha256": cohort_manifest_sha256,
            "summary_sha256": summary["summary_sha256"],
            "governance_verdict": governance_verdict["verdict"],
            "hold_retained": governance_verdict["hold_retained"],
            "mam02_receipt_sha256s": {
                "overall_deployable_5arms_hw_only": dep_hw_compact["receipt_sha256"],
                "overall_deployable_5arms_canonical": dep_canon_compact["receipt_sha256"],
                "overall_diagnostic_6arms_hw_only": diag6_hw_compact["receipt_sha256"],
                **{
                    f"stratum_{st}_hw_only": mam02_by_stratum[st]["hw_only_C_hw_only"]["receipt_sha256"]
                    for st in STRATA_ORDERED
                },
            },
            "files": files_index,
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
    parser.add_argument("--model-dir", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=RECEIPTS_DIR)
    parser.add_argument("--lease-manifest", type=Path, default=DEFAULT_LEASE_PATH)
    parser.add_argument("--bootstrap-resamples", type=int, default=2048)
    args = parser.parse_args(argv)

    if args.resume and not args.live_npu:
        raise SystemExit("--resume may only be combined with --live-npu")

    quads, cohort_manifest, quads_sha, cohort_manifest_sha = load_and_verify_mech06_cohort()
    lease_manifest = verify_exclusive_lease_manifest(
        args.lease_manifest,
        expected_quads_sha=quads_sha,
        expected_cohort_manifest_sha=cohort_manifest_sha,
    )

    tel_path = args.out / "npu_prospective_telemetry.jsonl"
    if args.live_npu:
        model_dir = _resolve_model_dir(args.model_dir)
        tel_rows, hw_receipt = collect_npu_telemetry_for_all_128_plays(
            quads,
            model_dir=model_dir,
            out_jsonl=tel_path,
            lease_manifest=lease_manifest,
            resume=args.resume,
        )
        _write_json_lf(args.out / "npu_hardware_receipt.json", hw_receipt)
    else:
        replay_tel_path = tel_path if tel_path.is_file() else RECEIPTS_DIR / "npu_prospective_telemetry.jsonl"
        if not replay_tel_path.is_file():
            raise SystemExit(f"Missing frozen telemetry JSONL for --replay-only: {tel_path.name}")
        tel_rows = [
            json.loads(ln)
            for ln in _read_lf_bytes(replay_tel_path).decode("utf-8").splitlines()
            if ln.strip()
        ]
        if len(tel_rows) != MECH06_N_PLAYS:
            raise SystemExit(f"Expected {MECH06_N_PLAYS} telemetry records, found {len(tel_rows)}")

    summary = evaluate_from_telemetry(
        quads=quads,
        cohort_manifest=cohort_manifest,
        quads_sha256=quads_sha,
        cohort_manifest_sha256=cohort_manifest_sha,
        lease_manifest=lease_manifest,
        telemetry_rows=tel_rows,
        out_dir=args.out,
        bootstrap_resamples=args.bootstrap_resamples,
        write_files=True,
    )
    print(
        json.dumps(
            {
                "experiment_id": EXPERIMENT_ID,
                "summary_sha256": summary["summary_sha256"],
                "governance_verdict": summary["governance_verdict"]["verdict"],
                "hold_retained": summary["governance_verdict"]["hold_retained"],
                "triggered_falsifiers": summary["governance_verdict"]["triggered_falsifiers"],
                "failed_gates": summary["governance_verdict"]["failed_gates"],
                "n4_combined_n16": summary["n4_wilson_floor_qualification_n8_and_combined_n16"][
                    "preregistered_combined_n16_panel"
                ],
                "overall_32_quads": {
                    arm: {
                        "exact": summary["overall_32_quads_by_arm"][arm]["play_exact_count"],
                        "joint": summary["overall_32_quads_by_arm"][arm]["joint_count"],
                        "tok": summary["overall_32_quads_by_arm"][arm]["mean_tokens_per_quad"],
                        "npu_s": summary["overall_32_quads_by_arm"][arm]["mean_npu_latency_s_per_quad"],
                        "C_hw": summary["overall_32_quads_by_arm"][arm]["composite_cost_C_hw_only_mean"],
                    }
                    for arm in ARMS
                },
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
