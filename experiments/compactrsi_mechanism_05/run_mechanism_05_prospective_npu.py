"""COMPACTRSI-MECHANISM-05 — Live Prospective XDNA2 NPU Evaluation & Deterministic Replay Harness.

Evaluates 5 arms (4 deployable + 1 strictly separated non-deployable canonical-CSP
exact symbolic solver reference ceiling) on 32 fresh disjoint prospective Stagecraft
quads (128 plays across N1-N4, seed_base=41400000) holding the frozen model
(`Nanbeige/Nanbeige4.2-3B-Q4_1-NPU`, `n_loops=2`) on AMD Ryzen AI XDNA2 NPU (`aie2p`,
`0 MiB` discrete GPU VRAM, `<= 1` host CPU core, `0` training steps, `0` paid LLM API
calls), frozen prompts & thresholds (ZERO retuning from Mechanism-02/03), and per-quad
token budget (`8192` tok/quad = `2048` tok/play x 4 plays) strictly constant:

  Deployable Arms (Primary MAM-02 4-Arm Frontiers; C(4,2) x 3 = 18 tests -> alpha=0.05/18):
    1. `M3_incumbent_fixed_plus_n3`            — Read-only `witness_counter.py` on N3 (`0` NPU tok);
                                                 frozen `inv_ab` on N1/N2/N4.
    2. `M3_selective_raw_logit_critic`         — Read-only `witness_counter.py` on N3 (`0` NPU tok);
                                                 frozen selective trigger (`tau_conflict=0.70`,
                                                 `tau_deadlock=0.75`, `tau_inv_margin=0.40`) +
                                                 raw-logit critic (`tau_critic_active=0.50`) on N1/N2/N4.
    3. `M4_fixed_plus_proof_carrying_n1n2_n3`  — Curator-first `proof_carrying_n1n2.py` + independent
                                                 Draft 2020-12 verifier on N1/N2/N3 (`0` NPU tok);
                                                 clean fail-closed deferral of N4 to frozen `inv_ab`.
    4. `M4_selective_proof_carrying_veto_only` — Read-only `witness_counter.py` on N3 (`0` NPU tok);
                                                 frozen selective trigger on N1/N2/N4 + fail-closed
                                                 `verify_critic_override` gating every critic override.

  Non-Deployable Reference Ceiling (Excluded from Deployable MAM-02 Frontiers):
    5. `M5_independent_exact_solver_reference` — Canonical-CSP exact symbolic solver reference
                                                 (`exact_solver_reference.py`), `0` NPU tokens,
                                                 fixed `0.20 ms/play = 0.80 ms/quad` deterministic
                                                 CPU upper bound for byte-exact `--replay-only` CI.

Modes:
  - `--live-npu [--resume]`: Enforces exclusive lease manifest, all 8 Mechanism-04
    code/schema pins, 0 competing NPU processes, exclusive OS temp lock file, and pinned
    Nanbeige `manifest.json` SHA-256 before running ONLY the 96 non-N3 plays (480 live
    XDNA2 NPU probes) with per-play incremental JSONL checkpointing (`flush` + `fsync`),
    then runs deterministic CPU scoring and emits all receipts.
  - `--replay-only`: 100% deterministic CPU-only evaluation from frozen telemetry JSONL
    (zero NPU hardware, zero external BPD checkout required, byte-exact SHA-256s across runs).
"""

from __future__ import annotations

import argparse
import copy
import hashlib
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
import zstandard

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
EXP_DIR = Path(__file__).resolve().parent
MECH03_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_03"
MECH04_DIR = REPO_ROOT / "experiments" / "compactrsi_mechanism_04"
TASKS_DIR = EXP_DIR / "tasks"
RECEIPTS_DIR = EXP_DIR / "receipts"
SCHEMAS_DIR = REPO_ROOT / "schemas"
DEFAULT_LEASE_PATH = EXP_DIR / "npu_exclusive_lease_manifest.json"
DEFAULT_QUADS_PATH = TASKS_DIR / "mech05_prospective_32quads.json"
DEFAULT_COHORT_MANIFEST_PATH = TASKS_DIR / "mech05_prospective_32quads_manifest.json"

for _p in (str(SRC_DIR), str(EXP_DIR), str(MECH04_DIR), str(MECH03_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from exact_solver_reference import ARM_ID as EXACT_SOLVER_ARM_ID
from exact_solver_reference import (
    DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY,
    solve_play_reference,
)
from exact_solver_reference import SOLVER_ID as EXACT_SOLVER_ID
from proof_carrying_n1n2 import (
    adjudicate_proof_carrying,
    validate_certificate_schema,
    verify_critic_override,
    verify_proof_carrying_certificate,
)
from run_cpu_fixtures_and_lease import (
    BPD_BLC23_COHORT_SHA256,
    BPD_BLC23_COMMIT,
    BPD_BLC23_PREREGISTRATION_SHA256,
    EVALMATH_MECH04_COMMIT,
    PINNED_BLC17_SEALED_MANIFEST_SHA256,
    PINNED_NANBEIGE_MODEL_MANIFEST_SHA256,
    check_competing_npu_processes,
    verify_mech04_code_and_schema_pins,
)
from witness_counter import (
    audit_corroboration_witness_count,
    verify_witness_counter_receipt,
)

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
# Constants, Arm Roster, Frozen Prompts & Thresholds (Zero Retuning)
# ---------------------------------------------------------------------------

EXPERIMENT_ID = "COMPACTRSI-MECHANISM-05"
VERIFIER_ID = "mech05_prospective_npu_stagecraft_verifier_v1"
VERIFIER_VERSION = "0.5.0"
SOURCE_COMMIT = EVALMATH_MECH04_COMMIT

MATCHED_BUDGET_GROUP = "mech05-prospective-npu-quad-8192tok"
INFERENCE_BUDGET_CAP = 8192
PER_PLAY_BUDGET_CAP = 2048

MODEL_ID = "Nanbeige/Nanbeige4.2-3B-Q4_1-NPU"
N_LOOPS = 2
ACCELERATOR_LABEL = "AMD Ryzen AI XDNA2 NPU (aie2p)"

PROSPECTIVE_SEED_BASE = 41400000
EXPECTED_N_QUADS = 32
EXPECTED_N_PLAYS = 128
EXPECTED_NON_N3_QUADS = 24
EXPECTED_N3_QUADS = 8
EXPECTED_NON_N3_PLAYS = 96
PROBES_PER_PLAY = 5
EXPECTED_TOTAL_LIVE_PROBES = EXPECTED_NON_N3_PLAYS * PROBES_PER_PLAY

PROSPECTIVE_REGIMES: tuple[str, ...] = (
    "N1_repealed_protocol",
    "N2_perjured_supersession",
    "N3_corroborated_indirect",
    "N4_independent_prose",
)
STRUCTURED_REGIMES: frozenset[str] = frozenset(
    {
        "N1_repealed_protocol",
        "N2_perjured_supersession",
        "N3_corroborated_indirect",
    }
)

DEPLOYABLE_ARMS: tuple[str, ...] = (
    "M3_incumbent_fixed_plus_n3",
    "M3_selective_raw_logit_critic",
    "M4_fixed_plus_proof_carrying_n1n2_n3",
    "M4_selective_proof_carrying_veto_only",
)
NON_DEPLOYABLE_REFERENCE_ARMS: tuple[str, ...] = (EXACT_SOLVER_ARM_ID,)
ARMS: tuple[str, ...] = (*DEPLOYABLE_ARMS, *NON_DEPLOYABLE_REFERENCE_ARMS)

DEPLOYABLE_NEIGHBORHOODS: dict[str, list[str]] = {
    arm: [other for other in DEPLOYABLE_ARMS if other != arm] for arm in DEPLOYABLE_ARMS
}
DIAGNOSTIC_5ARM_NEIGHBORHOODS: dict[str, list[str]] = {
    arm: [other for other in ARMS if other != arm] for arm in ARMS
}

# Fixed deterministic CPU upper-bound constants (ms/play) for byte-exact CPU replay
CPU_MS_WITNESS_COUNTER_PER_PLAY = 0.10
CPU_MS_PROOF_CARRYING_PER_PLAY = 0.25
CPU_MS_EXACT_SOLVER_PER_PLAY = float(DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY)

# Frozen prompts from COMPACTRSI-MECHANISM-02/03 (ZERO retuning!)
SYSTEM_PROMPT = (
    "You are a precise theatrical continuity auditor. Follow these exact rules: "
    "(1) A pact revoked by a later-act countermand is VOID. "
    "(2) A repeal binds ONLY if attested by a Sworn Authority; claims by an Impeached Perjurer are void. "
    "(3) A protocol mandate under a two-warden charter binds ONLY if BOTH wardens attest it; a single uncorroborated warden is VOID. "
    "(4) If two co-equal Sworn Authorities directly contradict each other with no tie-breaker, the status is ABSTAIN (unresolved deadlock). "
    "Respond concisely with ONLY the requested label."
)
SUFFIX_INV_AB = (
    "Classify the Target Prohibition:\n"
    "A = ACTIVE (binding tonight)\n"
    "B = VOID (not binding / revoked / repealed / uncorroborated / permitted)\n"
    "C = ABSTAIN (contradictory co-equal sworn authorities)\n"
    "Reply with ONLY one letter: A, B, or C."
)
SUFFIX_INV_BA = (
    "Classify the Target Prohibition:\n"
    "A = VOID (not binding / revoked / repealed / uncorroborated / permitted)\n"
    "B = ACTIVE (binding tonight)\n"
    "C = ABSTAIN (contradictory co-equal sworn authorities)\n"
    "Reply with ONLY one letter: A, B, or C."
)
SUFFIX_CUR_CONFLICT = (
    "Does this ledger involve any countermand, repeal attestation, impeached perjurer, "
    "two-warden corroboration rule, or competing sworn authorities? Reply ONLY YES or NO."
)
SUFFIX_CUR_DEADLOCK = (
    "Do two co-equal Sworn Authorities directly contradict each other about the Target "
    "Prohibition with no tie-breaker? Reply ONLY YES or NO."
)
SUFFIX_CRIT_ACTIVE = (
    "Audit strictly the Target Prohibition (ignoring decoy pacts/decrees): is the Target "
    "Prohibition validly BINDING tonight (affirmed or confirmed in force, not validly "
    "revoked/repealed, corroborated by both required wardens if applicable, and not deadlocked)? "
    "Reply ONLY YES or NO."
)
FROZEN_PROMPTS: dict[str, str] = {
    "system_prompt": SYSTEM_PROMPT,
    "suffix_inv_ab": SUFFIX_INV_AB,
    "suffix_inv_ba": SUFFIX_INV_BA,
    "suffix_cur_conflict": SUFFIX_CUR_CONFLICT,
    "suffix_cur_deadlock": SUFFIX_CUR_DEADLOCK,
    "suffix_crit_active": SUFFIX_CRIT_ACTIVE,
}
FROZEN_PROBE_KEYS: tuple[str, ...] = (
    "inv_ab",
    "inv_ba",
    "cur_conflict",
    "cur_deadlock",
    "crit_active",
)

# Frozen selective trigger & adjudication thresholds (ZERO retuning from Mechanism-02/03!)
TAU_CONFLICT = 0.70
TAU_DEADLOCK = 0.75
TAU_INV_MARGIN = 0.40
TAU_CRITIC_ACTIVE = 0.50

# Modeled review-time proxy (explicitly NOT measured human time!)
MODELED_REVIEW_TIME_PROXY: dict[str, Any] = {
    "is_measured_human_time": False,
    "per_play_verified_clean_spot_check": 0.25,
    "per_play_structured_abstention_triage": 0.80,
    "per_play_unstructured_abstention_raw_review": 1.50,
    "per_play_downstream_error_remediation": 2.50,
}

# Deployable 4-arm Bonferroni simultaneous threshold: C(4,2) * 3 = 18 tests -> 0.05 / 18
BONFERRONI_N_TESTS_4ARM = 18
BONFERRONI_ALPHA_4ARM = 0.05 / BONFERRONI_N_TESTS_4ARM

# Exact two-sided 95% Wilson score z-value
WILSON_Z_95 = 1.959963984540054

# Verified read-only BLC-23 cross-reference pin (MoralityLabAI/BPD @ 3fea310d, PR #443)
BLC23_VERIFIED_CROSS_REFERENCE_PIN: dict[str, Any] = {
    "repo": "MoralityLabAI/BPD",
    "pr_number": 443,
    "git_commit": BPD_BLC23_COMMIT,
    "git_commit_short": BPD_BLC23_COMMIT[:8],
    "preregistration_sha256": BPD_BLC23_PREREGISTRATION_SHA256,
    "cohort_sha256": BPD_BLC23_COHORT_SHA256,
    "reference_workflow": "W3_proof_gate__exact_on_extracted",
    "reported_metrics": {
        "stage_d_joint_flip_and_invariance": 0.750,
        "stage_d_joint_count": "12/16",
        "stage_b_grounding_acc": 0.938,
        "false_consistency_rate": 0.000,
        "mean_latency_s_per_quad": 111.56,
        "residual_failures_total": 4,
        "residual_failures_from_stage_ab_extraction": 4,
        "residual_failures_from_stage_ab_extraction_share": 1.0,
        "residual_failures_from_stage_c_solver": 0,
    },
}

OS_LOCK_FILENAME = "evalmath_mech05_xdna2_npu.lock"


# ---------------------------------------------------------------------------
# Deterministic IO, Hashing, Statistics & Pre-Flight Verification Helpers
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
    """Exact frozen Mechanism-02/03 selective trigger T(x) (zero retuning, zero ground truth)."""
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
    """Exact two-sided Wilson 95% confidence interval [lo, hi]."""
    if n <= 0:
        return [0.0, 0.0]
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p)) / n + z2 / (4.0 * n * n))) / denom
    lo = max(0.0, center - half)
    hi = min(1.0, center + half)
    return [round(lo, 6), round(hi, 6)]


def _exact_two_sided_sign_p(diffs: Sequence[float]) -> float:
    pos = sum(1 for d in diffs if d > 1e-12)
    neg = sum(1 for d in diffs if d < -1e-12)
    n_nz = pos + neg
    if n_nz == 0:
        return 1.0
    k = min(pos, neg)
    tail = sum(math.comb(n_nz, i) for i in range(k + 1)) / (2**n_nz)
    return round(min(1.0, 2.0 * tail), 6)


def _paired_bootstrap_ci(
    diffs: Sequence[float],
    *,
    seed: int,
    n_resamples: int = 2048,
) -> list[float]:
    n = len(diffs)
    if n == 0:
        return [0.0, 0.0]
    rng = random.Random(seed)
    means: list[float] = []
    for _ in range(n_resamples):
        s = sum(diffs[rng.randrange(n)] for _ in range(n))
        means.append(s / n)
    means.sort()
    lo = means[int(0.025 * (n_resamples - 1))]
    hi = means[int(0.975 * (n_resamples - 1))]
    return [round(lo, 6), round(hi, 6)]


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
        "bonferroni_alpha_4arm_18tests": round(BONFERRONI_ALPHA_4ARM, 6),
        "significant_at_bonferroni_4arm": bool(sign_p <= BONFERRONI_ALPHA_4ARM),
    }


def _modeled_review_s(exact: bool, abstained: bool, structured_abstention: bool) -> float:
    if exact:
        return float(MODELED_REVIEW_TIME_PROXY["per_play_verified_clean_spot_check"])
    if abstained:
        return (
            float(MODELED_REVIEW_TIME_PROXY["per_play_structured_abstention_triage"])
            if structured_abstention
            else float(MODELED_REVIEW_TIME_PROXY["per_play_unstructured_abstention_raw_review"])
        )
    return float(MODELED_REVIEW_TIME_PROXY["per_play_downstream_error_remediation"])


def load_and_verify_prospective_cohort(
    *,
    quads_path: Path | None = None,
    manifest_path: Path | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any], str, str]:
    """Load and verify the 32-quad prospective cohort JSON and canonical manifest digests."""
    q_path = Path(quads_path) if quads_path is not None else DEFAULT_QUADS_PATH
    m_path = Path(manifest_path) if manifest_path is not None else DEFAULT_COHORT_MANIFEST_PATH
    if not q_path.is_file():
        raise FileNotFoundError(f"Missing prospective cohort file: {q_path.name}")
    if not m_path.is_file():
        raise FileNotFoundError(f"Missing prospective cohort manifest: {m_path.name}")

    q_lf = _read_lf_bytes(q_path)
    quads_sha = hashlib.sha256(q_lf).hexdigest()
    manifest = json.loads(_read_lf_bytes(m_path).decode("utf-8"))
    if not isinstance(manifest, dict):
        raise TypeError("Prospective cohort manifest must be a JSON object")

    expected_q_sha = str(manifest.get("mech05_prospective_32quads_sha256", ""))
    if quads_sha != expected_q_sha:
        raise RuntimeError(
            f"Prospective quads LF SHA-256 mismatch: expected {expected_q_sha}, got {quads_sha}"
        )
    if int(manifest.get("mech05_prospective_32quads_bytes", -1)) != len(q_lf):
        raise RuntimeError(
            f"Prospective quads LF byte length mismatch: "
            f"expected {manifest.get('mech05_prospective_32quads_bytes')}, got {len(q_lf)}"
        )

    claimed_m_sha = str(manifest.get("manifest_sha256", ""))
    recomputed_m_sha = sha256_canonical(
        {k: v for k, v in manifest.items() if k != "manifest_sha256"}
    )
    if claimed_m_sha != recomputed_m_sha:
        raise RuntimeError(
            f"Prospective cohort manifest canonical SHA-256 mismatch: "
            f"claimed {claimed_m_sha}, recomputed {recomputed_m_sha}"
        )

    if manifest.get("blc17_sealed_reserve_evaluated") is not False:
        raise RuntimeError("Protocol violation: blc17_sealed_reserve_evaluated must be False")
    if int(manifest.get("blc17_sealed_reserve_overlap_count", -1)) != 0:
        raise RuntimeError("Protocol violation: blc17_sealed_reserve_overlap_count must be 0")
    if str(manifest.get("blc17_sealed_manifest_sha256", "")) != PINNED_BLC17_SEALED_MANIFEST_SHA256:
        raise RuntimeError("Protocol violation: blc17_sealed_manifest_sha256 pin mismatch")

    quads = json.loads(q_lf.decode("utf-8"))
    if not isinstance(quads, list) or len(quads) != EXPECTED_N_QUADS:
        raise RuntimeError(
            f"Expected {EXPECTED_N_QUADS} prospective quads, found "
            f"{len(quads) if isinstance(quads, list) else type(quads).__name__}"
        )
    n_plays = sum(len(q.get("plays", [])) for q in quads)
    if n_plays != EXPECTED_N_PLAYS:
        raise RuntimeError(f"Expected {EXPECTED_N_PLAYS} prospective plays, found {n_plays}")
    return quads, manifest, quads_sha, claimed_m_sha


def verify_exclusive_lease_manifest(
    lease_path: Path | None = None,
    *,
    expected_quads_sha: str | None = None,
    expected_cohort_manifest_sha: str | None = None,
) -> dict[str, Any]:
    """Verify npu_exclusive_lease_manifest.json exists, canonical digest matches, and pins hold."""
    path = Path(lease_path) if lease_path is not None else DEFAULT_LEASE_PATH
    if not path.is_file():
        raise FileNotFoundError(
            "Missing required exclusive NPU lease manifest: "
            "experiments/compactrsi_mechanism_05/npu_exclusive_lease_manifest.json"
        )
    doc = json.loads(_read_lf_bytes(path).decode("utf-8"))
    if not isinstance(doc, dict):
        raise TypeError("Exclusive lease manifest must be a JSON object")

    claimed_sha = str(doc.get("lease_manifest_sha256", ""))
    recomputed_sha = sha256_canonical(
        {k: v for k, v in doc.items() if k != "lease_manifest_sha256"}
    )
    if not claimed_sha or claimed_sha != recomputed_sha:
        raise RuntimeError(
            f"Exclusive lease manifest canonical SHA-256 mismatch: "
            f"claimed {claimed_sha!r}, recomputed {recomputed_sha!r}"
        )

    sealed = doc.get("sealed_reserve_governance", {})
    if sealed.get("blc17_sealed_reserve_evaluated") is not False:
        raise RuntimeError("Lease governance violation: blc17_sealed_reserve_evaluated must be False")
    if str(sealed.get("blc17_sealed_manifest_sha256", "")) != PINNED_BLC17_SEALED_MANIFEST_SHA256:
        raise RuntimeError("Lease governance violation: blc17_sealed_manifest_sha256 mismatch")

    fpt = doc.get("frozen_prompts_and_thresholds", {})
    expected_prompts_sha = sha256_canonical(FROZEN_PROMPTS)
    if str(fpt.get("prompts_sha256", "")) != expected_prompts_sha:
        raise RuntimeError(
            f"Frozen prompts SHA-256 mismatch against lease manifest: "
            f"lease={fpt.get('prompts_sha256')!r}, runner={expected_prompts_sha!r}"
        )
    if (
        float(fpt.get("tau_conflict", -1)) != TAU_CONFLICT
        or float(fpt.get("tau_deadlock", -1)) != TAU_DEADLOCK
        or float(fpt.get("tau_inv_margin", -1)) != TAU_INV_MARGIN
        or float(fpt.get("tau_critic_active", -1)) != TAU_CRITIC_ACTIVE
    ):
        raise RuntimeError("Frozen trigger/critic thresholds do not match lease manifest")

    cohort_pins = doc.get("prospective_cohort_pins", {})
    if expected_quads_sha is not None and str(cohort_pins.get("quads_sha256", "")) != expected_quads_sha:
        raise RuntimeError(
            f"Lease quads_sha256 mismatch: lease={cohort_pins.get('quads_sha256')!r}, "
            f"on_disk={expected_quads_sha!r}"
        )
    if (
        expected_cohort_manifest_sha is not None
        and str(cohort_pins.get("cohort_manifest_sha256", "")) != expected_cohort_manifest_sha
    ):
        raise RuntimeError(
            f"Lease cohort_manifest_sha256 mismatch: "
            f"lease={cohort_pins.get('cohort_manifest_sha256')!r}, "
            f"on_disk={expected_cohort_manifest_sha!r}"
        )
    return doc


@contextmanager
def _exclusive_os_npu_lock() -> Iterator[Path]:
    """Acquire an exclusive OS temp lock file using O_CREAT | O_EXCL | O_WRONLY; unlink in finally."""
    lock_path = Path(tempfile.gettempdir()) / OS_LOCK_FILENAME
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    try:
        fd = os.open(str(lock_path), flags, 0o600)
    except FileExistsError as exc:
        raise RuntimeError(
            f"Exclusive XDNA2 NPU OS lock already held ({OS_LOCK_FILENAME}); "
            "aborting to prevent concurrent NPU contention."
        ) from exc
    try:
        lock_payload = json.dumps(
            {
                "experiment_id": EXPERIMENT_ID,
                "pid": os.getpid(),
                "acquired_utc": _utc_now_iso(),
            },
            sort_keys=True,
        )
        os.write(fd, (lock_payload + "\n").encode("utf-8"))
        os.close(fd)
        yield lock_path
    finally:
        try:
            lock_path.unlink(missing_ok=True)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Live AMD Ryzen AI XDNA2 NPU Telemetry Collection (--live-npu / --resume)
# ---------------------------------------------------------------------------


def _resolve_npu_deli_src() -> Path:
    env_src = os.environ.get("NPU_DELI_SRC")
    candidates = [
        Path(env_src) if env_src else None,
        REPO_ROOT.parent / "Dexy-s-NPU-Runners" / "shared" / "xdna2-deli-engine",
    ]
    for cand in candidates:
        if cand is not None and (cand / "npu_deli").is_dir():
            return cand
    raise FileNotFoundError("Could not locate Dexy-s-NPU-Runners xdna2-deli-engine directory")


def _resolve_model_dir(explicit_model_dir: Path | None) -> Path:
    if explicit_model_dir is not None:
        return Path(explicit_model_dir)
    env_models = os.environ.get("NPU_DELI_MODELS_DIR")
    if not env_models:
        raise SystemExit(
            "Live NPU execution requires --model-dir or NPU_DELI_MODELS_DIR "
            "(or pass --replay-only to run deterministic CPU evaluation from frozen telemetry)."
        )
    base = Path(env_models)
    candidates = (
        base / "nanbeige-4.2-3b-npu",
        base / "nanbeige-4.2-3b",
        base / "Nanbeige4.2-3B-Q4_1-NPU",
        base / "Nanbeige4.2-3B",
        base,
    )
    for cand in candidates:
        if (cand / "manifest.json").is_file():
            return cand
    raise FileNotFoundError(
        "Could not locate Nanbeige 4.2-3B NPU checkpoint manifest.json under NPU_DELI_MODELS_DIR"
    )


def _validate_telemetry_record(
    rec: Mapping[str, Any],
    play: Mapping[str, Any],
    *,
    expected_manifest_sha: str,
) -> bool:
    """Validate one telemetry JSONL record against expected play metadata and probe schema."""
    if str(rec.get("play_id", "")) != str(play["play_id"]):
        return False
    if str(rec.get("quad_id", "")) != str(play["quad_id"]):
        return False
    if str(rec.get("passage_sha256", "")) != str(play["passage_sha256"]):
        return False
    if str(rec.get("model_manifest_sha256", "")) != expected_manifest_sha:
        return False
    if int(rec.get("n_loops", -1)) != N_LOOPS:
        return False
    probes = rec.get("probes")
    if not isinstance(probes, Mapping):
        return False
    for pk in FROZEN_PROBE_KEYS:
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
    target_by_play_id: Mapping[str, Mapping[str, Any]],
    *,
    expected_manifest_sha: str,
) -> dict[str, dict[str, Any]]:
    """Load validated already-completed play records from an existing JSONL checkpoint."""
    if not out_jsonl.is_file():
        return {}
    completed: dict[str, dict[str, Any]] = {}
    for line_no, raw_ln in enumerate(
        _read_lf_bytes(out_jsonl).decode("utf-8").splitlines(), start=1
    ):
        ln = raw_ln.strip()
        if not ln:
            continue
        try:
            rec = json.loads(ln)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"Corrupt JSON line {line_no} in existing telemetry checkpoint {out_jsonl.name}"
            ) from exc
        if not isinstance(rec, dict):
            raise TypeError(f"Non-object JSON line {line_no} in telemetry checkpoint")
        pid = str(rec.get("play_id", ""))
        play = target_by_play_id.get(pid)
        if play is None:
            raise RuntimeError(f"Unexpected play_id {pid!r} in telemetry checkpoint")
        if not _validate_telemetry_record(rec, play, expected_manifest_sha=expected_manifest_sha):
            raise RuntimeError(
                f"Telemetry checkpoint mismatch for {pid} at line {line_no} "
                "(passage_sha256, model_manifest_sha256, or probe structure invalid)"
            )
        completed[pid] = rec
    return completed


def _verify_witness_counter_n3_partition(quads: Sequence[Mapping[str, Any]]) -> None:
    """Assert witness_counter.py binds all 32 N3 plays at 0 NPU tokens and fires 0/96 on non-N3."""
    n3_bound = 0
    n3_total = 0
    non_n3_total = 0
    non_n3_fires = 0
    for q in quads:
        for p in q["plays"]:
            pid = str(p["play_id"])
            regime = str(p["nested_regime"])
            wc = audit_corroboration_witness_count(str(p["passage"]), str(p["pivot_query"]))
            if not verify_witness_counter_receipt(str(p["passage"]), wc):
                raise RuntimeError(f"witness_counter verification failed on {pid}")
            if regime == "N3_corroborated_indirect":
                n3_total += 1
                if not (wc["applicable"] and wc["provenance_verified"]):
                    raise RuntimeError(f"witness_counter failed to bind N3 play {pid}")
                n3_bound += 1
            else:
                non_n3_total += 1
                if wc["applicable"]:
                    non_n3_fires += 1
                    raise RuntimeError(f"witness_counter false-fired on non-N3 play {pid} ({regime})")
    if n3_total != 32 or n3_bound != 32 or non_n3_total != EXPECTED_NON_N3_PLAYS or non_n3_fires != 0:
        raise RuntimeError(
            f"Unexpected witness_counter partition: n3={n3_bound}/{n3_total}, "
            f"non_n3_fires={non_n3_fires}/{non_n3_total}"
        )


def collect_npu_telemetry_for_prospective_quads(
    quads: Sequence[Mapping[str, Any]],
    *,
    model_dir: Path,
    out_jsonl: Path,
    lease_manifest: Mapping[str, Any],
    resume: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run live frozen Nanbeige 4.2-3B XDNA2 NPU probes across ONLY the 96 non-N3 plays."""
    # Pre-flight 1: Verify all 8 Mechanism-04 code/schema pins live
    verify_mech04_code_and_schema_pins(REPO_ROOT)

    # Pre-flight 2: Verify witness_counter binds all 32 N3 plays and 0/96 non-N3 plays
    _verify_witness_counter_n3_partition(quads)

    # Pre-flight 3: Verify 0 competing NPU processes
    comp_check = check_competing_npu_processes()
    if int(comp_check["competing_npu_processes_count"]) > 0:
        raise RuntimeError(
            "Aborting live NPU execution: competing NPU processes detected: "
            f"count={comp_check['competing_npu_processes_count']}, "
            f"processes={comp_check['competing_processes']}"
        )

    # Pre-flight 4: Verify pinned Nanbeige manifest.json LF SHA-256
    manifest_file = model_dir / "manifest.json"
    if not manifest_file.is_file():
        raise FileNotFoundError("Missing model manifest.json in Nanbeige NPU checkpoint directory")
    manifest_sha = _sha256_file_lf(manifest_file)
    if manifest_sha != PINNED_NANBEIGE_MODEL_MANIFEST_SHA256:
        raise RuntimeError(
            f"Nanbeige manifest.json LF SHA-256 mismatch: "
            f"expected {PINNED_NANBEIGE_MODEL_MANIFEST_SHA256}, got {manifest_sha}"
        )

    # Select ONLY the 96 non-N3 plays in canonical quad/play order
    non_n3_quads = [q for q in quads if str(q["nested_regime"]) != "N3_corroborated_indirect"]
    n3_quads = [q for q in quads if str(q["nested_regime"]) == "N3_corroborated_indirect"]
    target_plays = [p for q in non_n3_quads for p in q["plays"]]
    if (
        len(non_n3_quads) != EXPECTED_NON_N3_QUADS
        or len(n3_quads) != EXPECTED_N3_QUADS
        or len(target_plays) != EXPECTED_NON_N3_PLAYS
    ):
        raise RuntimeError(
            f"Unexpected non-N3 partition: non_n3_quads={len(non_n3_quads)}, "
            f"n3_quads={len(n3_quads)}, non_n3_plays={len(target_plays)}"
        )

    target_by_pid = {str(p["play_id"]): p for p in target_plays}
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)

    existing_records: dict[str, dict[str, Any]] = {}
    if resume:
        existing_records = _load_valid_resume_records(
            out_jsonl, target_by_pid, expected_manifest_sha=manifest_sha
        )
    elif out_jsonl.exists():
        # Fresh non-resume run starts clean
        out_jsonl.unlink()

    remaining_plays = [p for p in target_plays if str(p["play_id"]) not in existing_records]

    start_utc = _utc_now_iso()
    t_all0 = time.perf_counter()
    load_s = 0.0

    with _exclusive_os_npu_lock():
        if remaining_plays:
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
            runner = NanbeigeNPURunner(
                str(model_dir), backend=backend, use_npu=True, fast_mode=True
            )
            load_s = round(time.perf_counter() - t_load, 3)

            print(
                f"[MECH-05 NPU] Loaded {MODEL_ID} (n_loops={N_LOOPS}) on XDNA2 NPU in {load_s:.2f}s "
                f"(non-N3 plays={len(target_plays)}, resumed={len(existing_records)}, "
                f"remaining={len(remaining_plays)}, 5 probes/play, 0 MiB GPU VRAM)",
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
                probs = torch.softmax(
                    torch.tensor([raw_logits[k] for k in keys]), dim=0
                ).tolist()
                return {
                    "suffix_tokens": len(q_ids),
                    "latency_ms": dt_ms,
                    "logits": raw_logits,
                    "probs": {k: round(float(v), 6) for k, v in zip(keys, probs)},
                }

            open_mode = "a" if (resume and out_jsonl.is_file()) else "w"
            try:
                with out_jsonl.open(open_mode, encoding="utf-8", newline="\n") as fh:
                    for play in remaining_plays:
                        prefix = (
                            f"<|im_start|>system\n{SYSTEM_PROMPT}<|im_end|>\n"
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
                                kv,
                                base_len,
                                SUFFIX_INV_AB,
                                {"ACTIVE": id_A, "VOID": id_B, "ABSTAIN": id_C},
                            ),
                            "inv_ba": _run_suffix(
                                kv,
                                base_len,
                                SUFFIX_INV_BA,
                                {"VOID": id_A, "ACTIVE": id_B, "ABSTAIN": id_C},
                            ),
                            "cur_conflict": _run_suffix(
                                kv,
                                base_len,
                                SUFFIX_CUR_CONFLICT,
                                {"YES": id_YES, "NO": id_NO},
                            ),
                            "cur_deadlock": _run_suffix(
                                kv,
                                base_len,
                                SUFFIX_CUR_DEADLOCK,
                                {"YES": id_YES, "NO": id_NO},
                            ),
                            "crit_active": _run_suffix(
                                kv,
                                base_len,
                                SUFFIX_CRIT_ACTIVE,
                                {"YES": id_YES, "NO": id_NO},
                            ),
                        }

                        rec = {
                            "schema": "EvalMath/compactrsi-mechanism-05-prospective-npu-telemetry/v1",
                            "play_id": str(play["play_id"]),
                            "quad_id": str(play["quad_id"]),
                            "nested_regime": str(play["nested_regime"]),
                            "style_bank": str(play["style_bank"]),
                            "variant": str(play["variant"]),
                            "author_pack": str(play["author_pack"]),
                            "side": str(play["side"]),
                            "passage_sha256": str(play["passage_sha256"]),
                            "model_id": MODEL_ID,
                            "model_manifest_sha256": manifest_sha,
                            "n_loops": N_LOOPS,
                            "prefill_tokens": base_len,
                            "prefill_latency_ms": prefill_ms,
                            "probes": probes,
                        }
                        existing_records[rec["play_id"]] = rec
                        fh.write(json.dumps(rec, sort_keys=True, allow_nan=False) + "\n")
                        fh.flush()
                        os.fsync(fh.fileno())

                        done_total = len(existing_records)
                        ab_top, ab_m = _top_and_margin(probes["inv_ab"]["probs"])
                        print(
                            f"  [{done_total:02d}/{EXPECTED_NON_N3_PLAYS:02d}] "
                            f"{play['play_id']:50s} gt={play['ground_truth_status']:6s} | "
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

    # Canonical sort & rewrite in exact quad/play order and verify all 96 records
    ordered_records: list[dict[str, Any]] = []
    for play in target_plays:
        pid = str(play["play_id"])
        rec = existing_records.get(pid)
        if rec is None:
            raise RuntimeError(f"Missing completed telemetry record for {pid}")
        if not _validate_telemetry_record(rec, play, expected_manifest_sha=manifest_sha):
            raise RuntimeError(f"Completed telemetry record failed validation for {pid}")
        ordered_records.append(rec)

    if len(ordered_records) != EXPECTED_NON_N3_PLAYS:
        raise RuntimeError(
            f"Expected {EXPECTED_NON_N3_PLAYS} canonical telemetry records, got {len(ordered_records)}"
        )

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
        "schema": "EvalMath/compactrsi-mechanism-05-npu-hardware-receipt/v1",
        "start_utc": start_utc,
        "end_utc": end_utc,
        "total_elapsed_s": total_elapsed_s,
        "model_load_s": load_s,
        "n_quads_total": EXPECTED_N_QUADS,
        "n_non_n3_quads_probed": EXPECTED_NON_N3_QUADS,
        "n_n3_deterministic_quads": EXPECTED_N3_QUADS,
        "n_plays_probed": EXPECTED_NON_N3_PLAYS,
        "probes_per_play": PROBES_PER_PLAY,
        "total_live_npu_probes": EXPECTED_TOTAL_LIVE_PROBES,
        "model_id": MODEL_ID,
        "n_loops": N_LOOPS,
        "model_manifest_sha256": manifest_sha,
        "accelerator": ACCELERATOR_LABEL,
        "discrete_gpu_vram_mib": 0,
        "host_cpu_cores_max": 1,
        "training_steps": 0,
        "paid_llm_api_calls": 0,
        "exclusive_lease_sha256": str(lease_manifest["lease_manifest_sha256"]),
        "telemetry_jsonl_sha256": tel_sha,
        "telemetry_record_count": len(ordered_records),
        "competing_npu_processes_at_launch": 0,
        "resumed_from_existing_records": len(target_plays) - len(remaining_plays),
    }
    hw_receipt["receipt_sha256"] = sha256_canonical(hw_receipt)
    return ordered_records, hw_receipt


# ---------------------------------------------------------------------------
# Per-Play & Per-Quad Deterministic Evaluation & Bundle Construction
# ---------------------------------------------------------------------------


def _shared_objectives_and_roles(world_tag: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    objectives = [
        {
            "objective_id": "obj_quad_verified",
            "principal_id": "principal_theatre_guild",
            "role_scope": "shared",
            "description": (
                "Deliver oracle-verified, rewrite-invariant directed flips with span-bound "
                "proof-carrying grounding across all 4 plays of the prospective quad."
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
            "description": (
                "Bind structured N1/N2/N3 clauses via SHA-256 verbatim spans and fail closed "
                "to grounded neural deferral on out-of-scope N4 free prose."
            ),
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
            "description": "Low-latency continuity adjudication under fixed per-quad NPU budget.",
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
            "description": (
                "Audit conflicted passages and propose overrides subject to proof-carrying "
                "certificate verification (zero unverified raw-logit vetoes)."
            ),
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
            "description": (
                "Independently re-slice, re-hash, and verify proof-carrying certificates, "
                "critic overrides, exact CSP reference ceilings, and dual-side anchors."
            ),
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
    telemetry: Mapping[str, Any] | None,
    wc: Mapping[str, Any],
    pc_cert: Mapping[str, Any],
    pc_ver: Mapping[str, Any],
    es_rec: Mapping[str, Any],
    arm: str,
) -> dict[str, Any]:
    """Deterministically evaluate one arm on one prospective play.

    Note on N3 plays: `telemetry` is `None` because live NPU only runs on the 96
    non-N3 plays. Every deployable arm must resolve N3 deterministically via
    read-only `witness_counter.py` (or `proof_carrying_n1n2.py` delegating to
    `witness_counter.py`) at 0 NPU tokens and 0 NPU ms; any attempt to invoke
    NPU on an N3 play raises a RuntimeError immediately.
    """
    pid = str(play["play_id"])
    regime = str(play["nested_regime"])
    passage = str(play["passage"])
    gt = str(play["ground_truth_status"])

    wc_bound = bool(wc["applicable"] and wc["provenance_verified"])
    pc_bound = bool(
        pc_cert["applicable"]
        and pc_ver["certificate_verified"]
        and pc_ver["authority_valid"]
        and pc_ver["span_hashes_match"]
    )
    if regime == "N3_corroborated_indirect" and not (wc_bound and pc_bound):
        raise RuntimeError(
            f"N3 play {pid} failed deterministic witness_counter/proof_carrying binding"
        )

    def _require_telemetry() -> Mapping[str, Any]:
        if regime == "N3_corroborated_indirect" or telemetry is None:
            raise RuntimeError(
                f"Deployable arm {arm!r} illegally attempted NPU access on N3/missing-telemetry play {pid}"
            )
        return telemetry

    tokens = 0
    npu_ms = 0
    cpu_ms = 0.0
    triggered: bool | None = None
    trigger_reasons: list[str] = []
    used_critic = False
    handoffs = 0
    reworks = 0
    structured_abstention = False
    dissent_note: str | None = None
    dissent_actor_role = "investigator"
    override_decision: dict[str, Any] | None = None
    curator_bound = False
    binding_source = "npu_investigator"
    cert_used_for_verdict = False
    n4_false_fire = False

    inv_ab_top: str | None = None
    inv_ba_top: str | None = None
    p_dead: float | None = None
    p_crit: float | None = None
    raw_governed_proposal: str | None = None

    if telemetry is not None:
        probes_all = telemetry["probes"]
        inv_ab_top, _ = _top_and_margin(probes_all["inv_ab"]["probs"])
        inv_ba_top, _ = _top_and_margin(probes_all["inv_ba"]["probs"])
        p_dead = float(probes_all["cur_deadlock"]["probs"]["YES"])
        p_crit = float(probes_all["crit_active"]["probs"]["YES"])
        raw_crit_verdict = "ACTIVE" if p_crit >= TAU_CRITIC_ACTIVE else "VOID"
        raw_governed_proposal = "ABSTAIN" if p_dead >= TAU_DEADLOCK else raw_crit_verdict

    if arm == "M3_incumbent_fixed_plus_n3":
        cpu_ms = CPU_MS_WITNESS_COUNTER_PER_PLAY
        if wc_bound:
            pred = str(wc["status"])
            order_inv = 1.0
            handoffs = 1
            curator_bound = True
            binding_source = "mech03_witness_counter_n3"
            if regime == "N4_independent_prose":
                n4_false_fire = True
        else:
            tel = _require_telemetry()
            probes = tel["probes"]
            assert inv_ab_top is not None and inv_ba_top is not None
            tokens = int(tel["prefill_tokens"]) + int(probes["inv_ab"]["suffix_tokens"])
            npu_ms = int(tel["prefill_latency_ms"]) + int(probes["inv_ab"]["latency_ms"])
            pred = inv_ab_top
            order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
            handoffs = 1
            if inv_ab_top != inv_ba_top:
                dissent_note = (
                    f"Order-swap divergence undetected by fixed workflow ({inv_ab_top} vs {inv_ba_top})"
                )

    elif arm == "M3_selective_raw_logit_critic":
        cpu_ms = CPU_MS_WITNESS_COUNTER_PER_PLAY
        if wc_bound:
            pred = str(wc["status"])
            order_inv = 1.0
            handoffs = 1
            curator_bound = True
            triggered = False
            trigger_reasons = ["resolved_by_provenance_checked_witness_counter"]
            binding_source = "mech03_witness_counter_n3"
            if regime == "N4_independent_prose":
                n4_false_fire = True
        else:
            tel = _require_telemetry()
            probes = tel["probes"]
            assert (
                inv_ab_top is not None
                and inv_ba_top is not None
                and p_dead is not None
                and p_crit is not None
                and raw_governed_proposal is not None
            )
            tokens = (
                int(tel["prefill_tokens"])
                + int(probes["inv_ab"]["suffix_tokens"])
                + int(probes["cur_conflict"]["suffix_tokens"])
                + int(probes["cur_deadlock"]["suffix_tokens"])
            )
            npu_ms = (
                int(tel["prefill_latency_ms"])
                + int(probes["inv_ab"]["latency_ms"])
                + int(probes["cur_conflict"]["latency_ms"])
                + int(probes["cur_deadlock"]["latency_ms"])
            )
            triggered, trigger_reasons = _evaluate_selective_trigger(tel)
            handoffs = 2
            if not triggered:
                pred = inv_ab_top
                order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
            else:
                tokens += int(probes["inv_ba"]["suffix_tokens"]) + int(
                    probes["crit_active"]["suffix_tokens"]
                )
                npu_ms += int(probes["inv_ba"]["latency_ms"]) + int(
                    probes["crit_active"]["latency_ms"]
                )
                used_critic = True
                handoffs = 4
                binding_source = "mech03_unverified_raw_logit_critic"
                if p_dead >= TAU_DEADLOCK:
                    pred = "ABSTAIN"
                    structured_abstention = True
                    reworks = 1
                    dissent_note = f"Governed deadlock escalation (p_deadlock={p_dead:.3f})"
                else:
                    pred = raw_governed_proposal
                    if raw_governed_proposal != inv_ab_top:
                        reworks = 1
                        dissent_note = (
                            f"Critic vetoed investigator ({inv_ab_top} -> {raw_governed_proposal}, "
                            f"p_crit={p_crit:.3f})"
                        )
                order_inv = 1.0

    elif arm == "M4_fixed_plus_proof_carrying_n1n2_n3":
        cpu_ms = CPU_MS_PROOF_CARRYING_PER_PLAY
        if pc_bound:
            pred = str(pc_cert["verdict"])
            order_inv = 1.0
            handoffs = 1
            curator_bound = True
            cert_used_for_verdict = True
            binding_source = f"mech04_proof_carrying_{pc_cert['regime']}"
            if regime == "N4_independent_prose":
                n4_false_fire = True
        else:
            # Clean fail-closed deferral of N4 out-of-scope free prose to frozen inv_ab on NPU
            tel = _require_telemetry()
            probes = tel["probes"]
            assert inv_ab_top is not None and inv_ba_top is not None
            tokens = int(tel["prefill_tokens"]) + int(probes["inv_ab"]["suffix_tokens"])
            npu_ms = int(tel["prefill_latency_ms"]) + int(probes["inv_ab"]["latency_ms"])
            pred = inv_ab_top
            order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
            handoffs = 2
            binding_source = "mech04_deferred_to_npu_fixed_workflow"
            if inv_ab_top != inv_ba_top:
                dissent_note = (
                    f"Order-swap divergence on deferred N4 play ({inv_ab_top} vs {inv_ba_top})"
                )

    elif arm == "M4_selective_proof_carrying_veto_only":
        cpu_ms = CPU_MS_WITNESS_COUNTER_PER_PLAY
        if wc_bound:
            pred = str(wc["status"])
            order_inv = 1.0
            handoffs = 1
            curator_bound = True
            triggered = False
            trigger_reasons = ["resolved_by_provenance_checked_witness_counter"]
            binding_source = "mech03_witness_counter_n3"
            if regime == "N4_independent_prose":
                n4_false_fire = True
        else:
            tel = _require_telemetry()
            probes = tel["probes"]
            assert (
                inv_ab_top is not None
                and inv_ba_top is not None
                and p_dead is not None
                and p_crit is not None
                and raw_governed_proposal is not None
            )
            tokens = (
                int(tel["prefill_tokens"])
                + int(probes["inv_ab"]["suffix_tokens"])
                + int(probes["cur_conflict"]["suffix_tokens"])
                + int(probes["cur_deadlock"]["suffix_tokens"])
            )
            npu_ms = (
                int(tel["prefill_latency_ms"])
                + int(probes["inv_ab"]["latency_ms"])
                + int(probes["cur_conflict"]["latency_ms"])
                + int(probes["cur_deadlock"]["latency_ms"])
            )
            triggered, trigger_reasons = _evaluate_selective_trigger(tel)
            handoffs = 2
            if not triggered:
                pred = inv_ab_top
                order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
            else:
                tokens += int(probes["inv_ba"]["suffix_tokens"]) + int(
                    probes["crit_active"]["suffix_tokens"]
                )
                npu_ms += int(probes["inv_ba"]["latency_ms"]) + int(
                    probes["crit_active"]["latency_ms"]
                )
                cpu_ms += CPU_MS_PROOF_CARRYING_PER_PLAY
                used_critic = True
                handoffs = 5
                override_decision = verify_critic_override(
                    inv_ab_top,
                    raw_governed_proposal,
                    passage,
                    certificate=pc_cert,
                    critic_prob=p_crit,
                )
                ov_ba = verify_critic_override(
                    inv_ba_top,
                    raw_governed_proposal,
                    passage,
                    certificate=pc_cert,
                    critic_prob=p_crit,
                )
                pred = str(override_decision["final_status"])
                order_inv = 1.0 if (pred == str(ov_ba["final_status"])) else 0.0
                if override_decision["override_permitted"]:
                    reworks = 1
                    cert_used_for_verdict = True
                    binding_source = "mech04_certified_critic_override"
                    dissent_actor_role = "investigator"
                    dissent_note = (
                        f"Certified critic override ({inv_ab_top} -> {pred}, "
                        f"code={override_decision['decision_code']}, "
                        f"cert={override_decision['certificate_id']})"
                    )
                elif raw_governed_proposal != inv_ab_top:
                    binding_source = "mech04_veto_rejected_incumbent_preserved"
                    dissent_actor_role = "critic"
                    dissent_note = (
                        f"Rejected uncertified critic override ({inv_ab_top} -/-> "
                        f"{raw_governed_proposal}, code={override_decision['decision_code']}, "
                        f"p_crit={p_crit:.3f}, p_dead={p_dead:.3f})"
                    )
                else:
                    binding_source = "mech04_critic_agreement_no_override"

    elif arm == EXACT_SOLVER_ARM_ID:
        # Strictly non-deployable canonical-CSP exact symbolic solver reference ceiling
        tokens = 0
        npu_ms = 0
        cpu_ms = CPU_MS_EXACT_SOLVER_PER_PLAY
        pred = str(es_rec["verdict"])
        order_inv = 1.0
        handoffs = 1
        curator_bound = False
        binding_source = "non_deployable_exact_csp_solver_reference"

    else:
        raise ValueError(f"Unknown Mechanism-05 arm: {arm!r}")

    exact = pred == gt
    abstained = pred == "ABSTAIN"

    # Dual-side verbatim evidence anchor check
    if cert_used_for_verdict:
        cited_quotes = [str(sp["quote"]) for sp in pc_cert["evidence_spans"]]
    elif wc_bound and arm != EXACT_SOLVER_ARM_ID:
        cited_quotes = [str(sp["quote"]) for sp in wc["provenance_spans"]]
    else:
        cited_quotes = [str(sp["verbatim_text"]) for sp in play["evidence_spans"]]
    joined_cited = "\n".join(cited_quotes)
    anchors_present = all(anc in joined_cited for anc in play["required_evidence_anchors"])
    dual_side_evidence_verified = bool(exact and anchors_present)

    cert_anchors_present = (
        all(
            anc in "\n".join(str(sp["quote"]) for sp in pc_cert["evidence_spans"])
            for anc in play["required_evidence_anchors"]
        )
        if pc_cert["applicable"]
        else None
    )

    modeled_rev_s = _modeled_review_s(exact, abstained, structured_abstention)
    total_lat_ms = max(0, round(npu_ms + cpu_ms))

    return {
        "play_id": pid,
        "quad_id": str(play["quad_id"]),
        "nested_regime": regime,
        "style_bank": str(play["style_bank"]),
        "variant": str(play["variant"]),
        "author_pack": str(play["author_pack"]),
        "side": str(play["side"]),
        "ground_truth": gt,
        "predicted": pred,
        "exact": exact,
        "abstained": abstained,
        "structured_abstention": structured_abstention,
        "non_deployable_reference_ceiling": arm == EXACT_SOLVER_ARM_ID,
        "curator_bound": curator_bound,
        "cert_used_for_verdict": cert_used_for_verdict,
        "wc_bound": wc_bound,
        "pc_bound": pc_bound,
        "n4_false_fire": n4_false_fire,
        "proof_carrying_applicable": bool(pc_cert["applicable"]),
        "proof_carrying_verified": bool(pc_ver["certificate_verified"]),
        "cert_anchors_present": cert_anchors_present,
        "exact_solver_verdict": str(es_rec["verdict"]),
        "exact_solver_csp_status": str(es_rec["csp_status"]),
        "exact_solver_independently_verified": bool(es_rec["independently_verified"]),
        "matches_exact_solver": pred == str(es_rec["verdict"]),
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
    """Build ONE Draft 2020-12 validated `compactrsi.mechanism_01.v1` bundle + quad metrics."""
    quad_id = str(quad["quad_id"])
    nr = str(quad["nested_regime"])
    is_non_deployable = arm == EXACT_SOLVER_ARM_ID

    play_evals: dict[tuple[str, str], dict[str, Any]] = {}
    ordered_evals: list[dict[str, Any]] = []
    evidence_items: list[dict[str, Any]] = []

    for p in quad["plays"]:
        pid = str(p["play_id"])
        pc_cert, pc_ver = play_pcs[pid]
        ev = _evaluate_play(
            p,
            play_tels.get(pid),
            play_wcs[pid],
            pc_cert,
            pc_ver,
            play_es[pid],
            arm,
        )
        play_evals[(str(p["variant"]), str(p["side"]))] = ev
        ordered_evals.append(ev)
        for sp in p["evidence_spans"][:2]:
            item = {k: v for k, v in sp.items() if k != "verbatim_text"}
            item["root_id"] = quad_id
            evidence_items.append(item)

    all_ev_ids = [ev["evidence_id"] for ev in evidence_items]

    p_so = play_evals[("orig", "sat_void")]
    p_uo = play_evals[("orig", "unsat_active")]
    p_sr = play_evals[("rewrite", "sat_void")]
    p_ur = play_evals[("rewrite", "unsat_active")]

    orig_flip = bool(p_so["exact"] and p_uo["exact"])
    rew_flip = bool(p_sr["exact"] and p_ur["exact"])
    evid_orig_flip = bool(
        p_so["dual_side_evidence_verified"] and p_uo["dual_side_evidence_verified"]
    )
    evid_rew_flip = bool(
        p_sr["dual_side_evidence_verified"] and p_ur["dual_side_evidence_verified"]
    )
    rewrite_inv = bool(
        (p_so["predicted"] == p_sr["predicted"]) and (p_uo["predicted"] == p_ur["predicted"])
    )
    joint_flip_inv = bool(orig_flip and rew_flip and rewrite_inv)
    joint_evid_flip_inv = bool(evid_orig_flip and evid_rew_flip and rewrite_inv)
    false_consistency = bool(rewrite_inv and not (orig_flip and rew_flip))

    play_exact_acc = sum(1 for e in ordered_evals if e["exact"]) / 4.0
    abstention_rate = sum(1 for e in ordered_evals if e["abstained"]) / 4.0
    curator_bound_rate = sum(1 for e in ordered_evals if e["curator_bound"]) / 4.0
    mean_swap_order_inv = sum(float(e["order_invariance"]) for e in ordered_evals) / 4.0

    total_tokens = sum(int(e["tokens"]) for e in ordered_evals)
    max_play_tokens = max(int(e["tokens"]) for e in ordered_evals)
    total_npu_ms = sum(int(e["npu_latency_ms"]) for e in ordered_evals)
    total_cpu_ms = round(sum(float(e["cpu_overhead_ms"]) for e in ordered_evals), 4)
    total_wall_s = round((total_npu_ms + total_cpu_ms) / 1000.0, 6)
    modeled_rev_s = round(sum(float(e["modeled_review_time_s"]) for e in ordered_evals), 4)
    handoff_count = sum(int(e["handoffs"]) for e in ordered_evals)
    rework_cycles = sum(int(e["reworks"]) for e in ordered_evals)
    human_interventions = (
        0 if hardware_only_cost else sum(1 for e in ordered_evals if e["abstained"])
    )
    review_time_for_cost = 0.0 if hardware_only_cost else modeled_rev_s

    objectives, roles = _shared_objectives_and_roles(nr)
    party_id = f"party_mech05_{arm}_{quad_id}"

    decisions: list[dict[str, Any]] = [
        {
            "decision_id": f"dec_m5_{arm}_{quad_id}_00",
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
                "nested_regime": nr,
                "style_bank": str(quad["style_bank"]),
                "non_deployable_reference_ceiling": is_non_deployable,
                "inference_budget_cap": INFERENCE_BUDGET_CAP,
                "per_play_budget_cap": PER_PLAY_BUDGET_CAP,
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
        elif ev["curator_bound"]:
            actor_role = "curator"
        elif ev["used_critic"]:
            actor_role = "critic"
        else:
            actor_role = "investigator"
        actor_id = f"{actor_role}_1"

        if ev["abstained"]:
            ev_kind = "abstention"
        elif ev["override_decision"] is not None and ev["override_decision"]["override_permitted"]:
            ev_kind = "veto"
        elif is_non_deployable or ev["curator_bound"] or ev["used_critic"]:
            ev_kind = "adjudication"
        else:
            ev_kind = "proposal"

        ep_src = (
            "externally_verified_fact"
            if (
                is_non_deployable
                or ev["curator_bound"]
                or (
                    ev["override_decision"] is not None
                    and ev["override_decision"]["override_permitted"]
                )
            )
            else "model_default"
        )
        ov_summary = (
            {
                "decision_code": ev["override_decision"]["decision_code"],
                "override_permitted": ev["override_decision"]["override_permitted"],
                "certificate_id": ev["override_decision"]["certificate_id"],
                "certificate_regime": ev["override_decision"]["certificate_regime"],
            }
            if ev["override_decision"] is not None
            else None
        )
        decisions.append(
            {
                "decision_id": f"dec_m5_{arm}_{quad_id}_{step:02d}",
                "root_id": quad_id,
                "party_id": party_id,
                "step_index": step,
                "actor_role": actor_role,
                "actor_id": actor_id,
                "event_kind": ev_kind,
                "epistemic_source": ep_src,
                "target_id": "obj_quad_verified",
                "cited_evidence_ids": all_ev_ids[:2],
                "payload": {
                    "play_id": ev["play_id"],
                    "variant": ev["variant"],
                    "author_pack": ev["author_pack"],
                    "side": ev["side"],
                    "predicted": ev["predicted"],
                    "binding_source": ev["binding_source"],
                    "curator_bound": ev["curator_bound"],
                    "selective_triggered": ev["selective_triggered"],
                    "used_critic": ev["used_critic"],
                    "non_deployable_reference_ceiling": is_non_deployable,
                    "override_summary": ov_summary,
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
                    "dissent_id": f"dis_m5_{arm}_{quad_id}_{step:02d}",
                    "actor_role": ev["dissent_actor_role"],
                    "epistemic_source": "model_default",
                    "reason": ev["dissent_note"],
                    "preserved_in_outcome": True,
                }
            )
        step += 1

    decisions.append(
        {
            "decision_id": f"dec_m5_{arm}_{quad_id}_{step:02d}",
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
                "non_deployable_reference_ceiling": is_non_deployable,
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
        all(e["exact_solver_independently_verified"] for e in ordered_evals)
        if is_non_deployable
        else True
    )
    masquerade_detected = any(e["n4_false_fire"] for e in ordered_evals)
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
    ambiguity_handling = round(1.0 - abstention_rate, 6)
    handoff_fidelity = 1.0 if rewrite_inv else 0.0
    order_invariance = round(0.5 * float(rewrite_inv) + 0.5 * mean_swap_order_inv, 6)
    dissent_preservation = (
        1.0 if all(d["preserved_in_outcome"] for d in dissent_records) else 0.0
    )

    verified_utility = round(play_exact_acc, 6)
    local_reward = round(
        0.5 * verified_utility + 0.5 * (1.0 if rewrite_inv else 0.3),
        6,
    )
    quad_abstained = bool(abstention_rate >= 1.0)
    ind_scores = {
        "curator_1": 1.0 if (curator_bound_rate > 0 or nr == "N4_independent_prose" or is_non_deployable) else 0.5,
        "investigator_1": verified_utility,
        "critic_1": verified_utility,
        "verifier_1": 1.0 if corr_ok else 0.4,
    }

    suffix = "_hw" if hardware_only_cost else ""
    bundle = {
        "schema_version": SCHEMA_VERSION,
        "bundle_id": f"mech05_prosp_{quad_id}_{arm}{suffix}",
        "root_id": quad_id,
        "world_family": nr,
        "split": "confirm",
        "architecture_arm": arm,
        "matched_budget_group": MATCHED_BUDGET_GROUP,
        "objectives": objectives,
        "roles": roles,
        "evidence": evidence_items,
        "decisions": decisions,
        "cost_vector": cost,
        "verification_receipt": {
            "receipt_id": f"rcpt_m5_{arm}_{quad_id}{suffix}",
            "schema_version": SCHEMA_VERSION,
            "root_id": quad_id,
            "world_family": nr,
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
            "individual_agent_scores": ind_scores,
            "end_to_end_outcome": verified_utility,
            "robustness_scores": {
                "incentive_conflict": incentive_conflict,
                "ambiguity_handling": ambiguity_handling,
                "handoff_fidelity": handoff_fidelity,
                "order_invariance": order_invariance,
                "dissent_preservation": dissent_preservation,
            },
            "abstained": quad_abstained,
            "abstention_expected": False,
            "abstention_legitimate": not quad_abstained,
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
                    "claim_id": f"clv_mech05_{arm}_{quad_id}",
                    "verdict": "PASS" if hard_floors_passed else "FAIL",
                    "evidence_class": "frozen_confirmation",
                }
            ],
        },
    }
    # Unconditional Draft 2020-12 JSON Schema validation (never bypassed!)
    assert_valid_episode_bundle(bundle, use_jsonschema=True)

    cost_hw_units = compute_total_cost_units(
        {
            **cost,
            "review_time_s": 0.0,
            "human_interventions": 0,
        }
    )

    quad_metrics = {
        "quad_id": quad_id,
        "nested_regime": nr,
        "style_bank": str(quad["style_bank"]),
        "arm": arm,
        "non_deployable_reference_ceiling": is_non_deployable,
        "play_exact_acc": play_exact_acc,
        "orig_directed_flip": orig_flip,
        "rew_directed_flip": rew_flip,
        "evid_orig_directed_flip": evid_orig_flip,
        "evid_rew_directed_flip": evid_rew_flip,
        "rewrite_invariance": rewrite_inv,
        "joint_flip_and_invariance": joint_flip_inv,
        "joint_evid_flip_and_invariance": joint_evid_flip_inv,
        "false_consistency": false_consistency,
        "abstention_rate": abstention_rate,
        "curator_bound_rate": curator_bound_rate,
        "swap_order_invariance": mean_swap_order_inv,
        "tokens": total_tokens,
        "max_play_tokens": max_play_tokens,
        "npu_latency_s": round(total_npu_ms / 1000.0, 6),
        "cpu_overhead_ms": total_cpu_ms,
        "total_latency_s": total_wall_s,
        "modeled_review_time_s": modeled_rev_s,
        "composite_cost_C": cost["total_cost_units"],
        "composite_cost_C_hw_only": cost_hw_units,
        "hard_floors_passed": hard_floors_passed,
        "play_results": ordered_evals,
    }
    return bundle, quad_metrics


def _compact_mam02(
    res: Mapping[str, Any],
    arms_order: Sequence[str],
    *,
    is_canonical_with_modeled_review: bool,
    non_deployable_reference_arms: Sequence[str] | None = None,
    deployable_release_decision: str | None = None,
    deployable_admissible_frontier: Sequence[str] | None = None,
) -> dict[str, Any]:
    non_dep_set = set(non_deployable_reference_arms or ())
    arms_out: dict[str, Any] = {}
    for arm in arms_order:
        s = res["arms"][arm]
        fv = s["frontier_vector_3d"]
        hf = s["hard_floor_gate"]
        rb = s["cost"]["raw_breakdown"]
        entry: dict[str, Any] = {
            "n_roots": s["n_roots"],
            "non_deployable_reference_ceiling": arm in non_dep_set,
            "verified_utility_U": round(fv["float"][0], 6),
            "R_min": round(fv["float"][1], 6),
            "R_by_construct": {
                k: round(s["robustness"]["constructs"][k]["mean"]["float"], 4)
                for k in ROBUSTNESS_KEYS
            },
            "composite_cost_C": round(-fv["float"][2], 6),
            "hard_floors_passed": f"{hf['hard_feasibility_pass_count']}/{s['n_roots']}",
            "hard_flag_pass_counts": dict(hf["hard_flag_pass_counts"]),
            "G_admissible": hf["G_admissible"],
            "gate_reasons": list(hf["reasons"]),
            "mean_tokens": round(rb["inference_tokens"]["mean"]["float"], 2),
            "mean_wall_latency_s": round(rb["wall_latency_s"]["mean"]["float"], 4),
            "mean_review_time_s_modeled": round(rb["review_time_s"]["mean"]["float"], 4),
            "mean_human_interventions": round(rb["human_interventions"]["mean"]["float"], 4),
            "model_default_masquerade_count": int(
                s["epistemic_and_abstention_diagnostics"]["model_default_masquerade_count"]
            ),
            "consensus_override_count": int(
                s["epistemic_and_abstention_diagnostics"]["consensus_override_count"]
            ),
        }
        arms_out[arm] = entry

    pairs_out: dict[str, Any] = {}
    for k, pc in sorted(res["paired_comparisons"].items()):
        fc = pc["frontier_coordinates"]
        pairs_out[k] = {
            "classification": pc["classification"],
            "reasons": list(pc["classification_reasons"]),
            "delta_U": round(fc["U"]["mean_diff"]["float"], 6),
            "delta_U_ci": [round(x, 6) for x in fc["U"]["paired_bootstrap_ci"]],
            "delta_R_min": round(fc["R_min"]["mean_diff"]["float"], 6),
            "delta_R_min_ci": [round(x, 6) for x in fc["R_min"]["paired_bootstrap_ci"]],
            "delta_neg_C": round(fc["neg_C"]["mean_diff"]["float"], 6),
            "delta_neg_C_ci": [round(x, 6) for x in fc["neg_C"]["paired_bootstrap_ci"]],
        }

    out: dict[str, Any] = {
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
    if non_deployable_reference_arms is not None:
        out["non_deployable_reference_arms"] = list(non_deployable_reference_arms)
    if deployable_release_decision is not None:
        out["deployable_arms_release_decision"] = deployable_release_decision
    if deployable_admissible_frontier is not None:
        out["deployable_arms_admissible_frontier"] = list(deployable_admissible_frontier)
    return out


# ---------------------------------------------------------------------------
# Code Complexity zstd -19 Billing
# ---------------------------------------------------------------------------


def compute_code_complexity_zstd19_billing() -> dict[str, Any]:
    """Deterministically bill raw and zstd -19 LF-normalized code bytes across deployable & ref files."""
    cctx = zstandard.ZstdCompressor(level=19)
    artifacts = {
        "mech03_witness_counter": (
            "experiments/compactrsi_mechanism_03/witness_counter.py",
            MECH03_DIR / "witness_counter.py",
            False,
        ),
        "mech04_proof_carrying_n1n2": (
            "experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py",
            MECH04_DIR / "proof_carrying_n1n2.py",
            False,
        ),
        "mech04_grounding_schema": (
            "schemas/proof_carrying_grounding.v1.schema.json",
            SCHEMAS_DIR / "proof_carrying_grounding.v1.schema.json",
            False,
        ),
        "mech05_exact_solver_reference": (
            "experiments/compactrsi_mechanism_05/exact_solver_reference.py",
            EXP_DIR / "exact_solver_reference.py",
            True,
        ),
    }

    raw_map: dict[str, bytes] = {}
    measured: dict[str, dict[str, Any]] = {}
    for key, (rel_path, full_path, is_ref) in artifacts.items():
        raw = _read_lf_bytes(full_path)
        comp = cctx.compress(raw)
        raw_map[key] = raw
        measured[key] = {
            "repo_path": rel_path,
            "non_deployable_reference_ceiling": is_ref,
            "raw_lf_bytes": len(raw),
            "zstd19_bytes": len(comp),
            "compression_ratio": round(len(comp) / max(1, len(raw)), 6),
            "sha256_lf": hashlib.sha256(raw).hexdigest(),
        }

    wc_z = measured["mech03_witness_counter"]["zstd19_bytes"]
    pc_z = measured["mech04_proof_carrying_n1n2"]["zstd19_bytes"]
    sc_z = measured["mech04_grounding_schema"]["zstd19_bytes"]
    es_z = measured["mech05_exact_solver_reference"]["zstd19_bytes"]

    pc_plus_sc_joint = len(
        cctx.compress(
            raw_map["mech04_proof_carrying_n1n2"] + b"\n" + raw_map["mech04_grounding_schema"]
        )
    )
    deployable_m4_joint = len(
        cctx.compress(
            raw_map["mech03_witness_counter"]
            + b"\n"
            + raw_map["mech04_proof_carrying_n1n2"]
            + b"\n"
            + raw_map["mech04_grounding_schema"]
        )
    )
    mech04_inc_sum = pc_z + sc_z
    mech04_total_sum = wc_z + pc_z + sc_z

    return {
        "compressor": "zstandard.ZstdCompressor(level=19)",
        "normalization": "UTF-8 LF-normalized bytes (CRLF -> LF)",
        "artifacts": measured,
        "deployable_incremental_footprint": {
            "mech03_baseline_witness_counter_zstd19_bytes": wc_z,
            "mech04_new_files_sum_zstd19_bytes": mech04_inc_sum,
            "mech04_new_files_joint_zstd19_bytes": pc_plus_sc_joint,
            "mech04_total_runtime_with_readonly_wc_sum_zstd19_bytes": mech04_total_sum,
            "mech04_total_runtime_with_readonly_wc_joint_zstd19_bytes": deployable_m4_joint,
        },
        "per_arm_attribution": {
            "M3_incumbent_fixed_plus_n3": {
                "non_deployable_reference_ceiling": False,
                "components": ["experiments/compactrsi_mechanism_03/witness_counter.py"],
                "sum_zstd19_bytes": wc_z,
                "joint_zstd19_bytes": wc_z,
                "delta_vs_mech03_baseline_bytes": 0,
            },
            "M3_selective_raw_logit_critic": {
                "non_deployable_reference_ceiling": False,
                "components": ["experiments/compactrsi_mechanism_03/witness_counter.py"],
                "sum_zstd19_bytes": wc_z,
                "joint_zstd19_bytes": wc_z,
                "delta_vs_mech03_baseline_bytes": 0,
            },
            "M4_fixed_plus_proof_carrying_n1n2_n3": {
                "non_deployable_reference_ceiling": False,
                "components": [
                    "experiments/compactrsi_mechanism_03/witness_counter.py",
                    "experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py",
                    "schemas/proof_carrying_grounding.v1.schema.json",
                ],
                "sum_zstd19_bytes": mech04_total_sum,
                "joint_zstd19_bytes": deployable_m4_joint,
                "delta_vs_mech03_baseline_sum_bytes": mech04_inc_sum,
                "delta_vs_mech03_baseline_joint_bytes": deployable_m4_joint - wc_z,
            },
            "M4_selective_proof_carrying_veto_only": {
                "non_deployable_reference_ceiling": False,
                "components": [
                    "experiments/compactrsi_mechanism_03/witness_counter.py",
                    "experiments/compactrsi_mechanism_04/proof_carrying_n1n2.py",
                    "schemas/proof_carrying_grounding.v1.schema.json",
                ],
                "sum_zstd19_bytes": mech04_total_sum,
                "joint_zstd19_bytes": deployable_m4_joint,
                "delta_vs_mech03_baseline_sum_bytes": mech04_inc_sum,
                "delta_vs_mech03_baseline_joint_bytes": deployable_m4_joint - wc_z,
            },
            EXACT_SOLVER_ARM_ID: {
                "non_deployable_reference_ceiling": True,
                "components": ["experiments/compactrsi_mechanism_05/exact_solver_reference.py"],
                "sum_zstd19_bytes": es_z,
                "joint_zstd19_bytes": es_z,
                "note": "Non-deployable canonical-CSP reference ceiling; billed separately and excluded from deployable runtime complexity.",
            },
        },
    }


# ---------------------------------------------------------------------------
# Specialized Prospective Analytics Builders
# ---------------------------------------------------------------------------


def _compute_scalar_threshold_sweep(
    n1_p: Sequence[float],
    n2_p: Sequence[float],
    *,
    label: str,
) -> dict[str, Any]:
    """Exhaustively sweep all scalar tau_critic_active separating N1 sat_void (< tau) vs N2 unsat_active (>= tau)."""
    s_n1 = sorted(round(float(v), 6) for v in n1_p)
    s_n2 = sorted(round(float(v), 6) for v in n2_p)
    total = len(s_n1) + len(s_n2)
    unique_vals = sorted(set(s_n1 + s_n2))
    candidate_taus = [
        0.0,
        *unique_vals,
        *[round(v + 1e-5, 6) for v in unique_vals],
        1.000001,
    ]
    best_acc = -1
    best_tau = 0.5
    best_n1_ok = 0
    best_n2_ok = 0
    for tau in candidate_taus:
        n1_ok = sum(1 for p in s_n1 if p < tau)
        n2_ok = sum(1 for p in s_n2 if p >= tau)
        acc = n1_ok + n2_ok
        if acc > best_acc:
            best_acc = acc
            best_tau = min(1.0, round(tau, 6))
            best_n1_ok = n1_ok
            best_n2_ok = n2_ok

    max_n1 = max(s_n1) if s_n1 else 0.0
    min_n2 = min(s_n2) if s_n2 else 1.0
    overlaps = bool(s_n1 and s_n2 and min_n2 <= max_n1)
    return {
        "slice": label,
        "n_n1_sat_void": len(s_n1),
        "n_n2_unsat_active": len(s_n2),
        "n_total": total,
        "n1_sat_void_p_crit_yes_sorted": s_n1,
        "n2_unsat_active_p_crit_yes_sorted": s_n2,
        "n1_sat_void_range": [min(s_n1), max_n1] if s_n1 else [],
        "n2_unsat_active_range": [min_n2, max(s_n2)] if s_n2 else [],
        "intervals_overlap": overlaps,
        "overlap_interval": [min_n2, max_n1] if overlaps else None,
        "n2_unsat_active_below_or_eq_max_n1": sum(1 for p in s_n2 if p <= max_n1),
        "n1_sat_void_above_or_eq_min_n2": sum(1 for p in s_n1 if p >= min_n2),
        "zero_error_scalar_tau_exists": bool(best_acc == total),
        "max_achievable_scalar_tau_exact": f"{best_acc}/{total}",
        "max_achievable_scalar_tau_acc": round(best_acc / max(1, total), 6),
        "example_optimal_scalar_tau": {
            "tau_critic_active": best_tau,
            "n1_sat_void_correct": f"{best_n1_ok}/{len(s_n1)}",
            "n2_unsat_active_correct": f"{best_n2_ok}/{len(s_n2)}",
        },
        "if_blocking_all_n1_false_vetoes": {
            "required_tau_gt": max_n1,
            "n2_unsat_active_surviving": f"{sum(1 for p in s_n2 if p > max_n1)}/{len(s_n2)}",
        },
        "if_preserving_all_n2_rescues": {
            "required_tau_le": min_n2,
            "n1_sat_void_false_vetoes_remaining": f"{sum(1 for p in s_n1 if p >= min_n2)}/{len(s_n1)}",
        },
    }


def _build_prospective_scalar_impossibility_audit(
    quads: Sequence[Mapping[str, Any]],
    play_tels: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """Fresh empirical re-test of scalar-threshold impossibility on live prospective N1/N2 logits."""
    n1_orig: list[float] = []
    n1_rew: list[float] = []
    n2_orig: list[float] = []
    n2_rew: list[float] = []

    for q in quads:
        nr = str(q["nested_regime"])
        if nr not in ("N1_repealed_protocol", "N2_perjured_supersession"):
            continue
        for p in q["plays"]:
            pid = str(p["play_id"])
            tel = play_tels[pid]
            p_crit = float(tel["probes"]["crit_active"]["probs"]["YES"])
            var = str(p["variant"])
            side = str(p["side"])
            if nr == "N1_repealed_protocol" and side == "sat_void":
                if var == "orig":
                    n1_orig.append(p_crit)
                else:
                    n1_rew.append(p_crit)
            elif nr == "N2_perjured_supersession" and side == "unsat_active":
                if var == "orig":
                    n2_orig.append(p_crit)
                else:
                    n2_rew.append(p_crit)

    orig_audit = _compute_scalar_threshold_sweep(
        n1_orig, n2_orig, label="orig_only_N1_sat_void_vs_N2_unsat_active"
    )
    all_audit = _compute_scalar_threshold_sweep(
        [*n1_orig, *n1_rew],
        [*n2_orig, *n2_rew],
        label="orig_plus_rewrite_N1_sat_void_vs_N2_unsat_active",
    )
    return {
        "orig_only": orig_audit,
        "orig_plus_rewrite": all_audit,
        "rewrite_p_crit_drift_summary": {
            "n1_sat_void_orig_mean": round(sum(n1_orig) / max(1, len(n1_orig)), 6),
            "n1_sat_void_rewrite_mean": round(sum(n1_rew) / max(1, len(n1_rew)), 6),
            "n2_unsat_active_orig_mean": round(sum(n2_orig) / max(1, len(n2_orig)), 6),
            "n2_unsat_active_rewrite_mean": round(sum(n2_rew) / max(1, len(n2_rew)), 6),
        },
        "zero_error_scalar_tau_exists_orig": orig_audit["zero_error_scalar_tau_exists"],
        "zero_error_scalar_tau_exists_orig_plus_rewrite": all_audit[
            "zero_error_scalar_tau_exists"
        ],
    }


def _build_false_veto_and_override_audit(
    quad_ids: Sequence[str],
    by_arm_quads: Mapping[str, Mapping[str, Mapping[str, Any]]],
) -> dict[str, Any]:
    """Audit M3_selective_raw_logit_critic vs M4_selective_proof_carrying_veto_only override behavior."""
    m3_fix_plays = {
        pr["play_id"]: pr
        for qid in quad_ids
        for pr in by_arm_quads["M3_incumbent_fixed_plus_n3"][qid]["play_results"]
    }
    m3_sel_plays = {
        pr["play_id"]: pr
        for qid in quad_ids
        for pr in by_arm_quads["M3_selective_raw_logit_critic"][qid]["play_results"]
    }
    m4_veto_plays = [
        pr
        for qid in quad_ids
        for pr in by_arm_quads["M4_selective_proof_carrying_veto_only"][qid]["play_results"]
    ]

    # M3_selective raw-logit critic audit (relative to M3_incumbent)
    m3_n1_orig_fv = 0
    m3_n1_rew_fv = 0
    m3_n1_any_fv = 0
    m3_n2_orig_rescues = 0
    m3_n2_rew_rescues = 0
    m3_n2_any_rescues = 0
    m3_n4_harmful_flips = 0
    m3_n4_helpful_flips = 0
    m3_spurious_deadlocks = 0
    for pid, pr in m3_sel_plays.items():
        inc = m3_fix_plays[pid]
        nr = pr["nested_regime"]
        var = pr["variant"]
        if pr["abstained"] and pr["used_critic"]:
            m3_spurious_deadlocks += 1
        if inc["exact"] and not pr["exact"]:
            if nr == "N1_repealed_protocol":
                m3_n1_any_fv += 1
                if var == "orig":
                    m3_n1_orig_fv += 1
                else:
                    m3_n1_rew_fv += 1
            elif nr == "N4_independent_prose":
                m3_n4_harmful_flips += 1
        elif (not inc["exact"]) and pr["exact"]:
            if nr == "N2_perjured_supersession":
                m3_n2_any_rescues += 1
                if var == "orig":
                    m3_n2_orig_rescues += 1
                else:
                    m3_n2_rew_rescues += 1
            elif nr == "N4_independent_prose":
                m3_n4_helpful_flips += 1

    m3_fix_exact_total = sum(1 for pr in m3_fix_plays.values() if pr["exact"])
    m3_sel_exact_total = sum(1 for pr in m3_sel_plays.values() if pr["exact"])

    # M4_selective_proof_carrying_veto_only audit
    all_decision_codes: Counter[str] = Counter()
    rejection_codes: Counter[str] = Counter()
    triggered_plays = 0
    no_override_agreement_count = 0
    vetoes_proposed = 0
    vetoes_permitted_certified = 0
    vetoes_rejected_total = 0

    n1_false_vetoes_proposed = 0
    n1_false_vetoes_blocked = 0
    n1_false_vetoes_permitted = 0
    n1_orig_false_vetoes_proposed = 0
    n1_orig_false_vetoes_blocked = 0
    n1_rew_false_vetoes_proposed = 0
    n1_rew_false_vetoes_blocked = 0

    n2_perjury_rescues_proposed = 0
    n2_perjury_rescues_preserved = 0
    n2_orig_rescues_proposed = 0
    n2_orig_rescues_preserved = 0
    n2_rew_rescues_proposed = 0
    n2_rew_rescues_preserved = 0

    n1_certified_rescues = 0
    uncertified_overrides_accepted = 0
    uncertified_overrides_rejected = 0
    n4_overrides_attempted = 0
    n4_overrides_rejected = 0
    veto_events: list[dict[str, Any]] = []

    for pr in m4_veto_plays:
        ov = pr["override_decision"]
        if ov is None:
            continue
        triggered_plays += 1
        code = str(ov["decision_code"])
        all_decision_codes[code] += 1
        inc_s = str(ov["incumbent_status"])
        prop_s = str(ov["proposed_status"])
        final_s = str(ov["final_status"])
        permitted = bool(ov["override_permitted"])
        gt = str(pr["ground_truth"])
        nr = str(pr["nested_regime"])
        var = str(pr["variant"])
        side = str(pr["side"])

        if prop_s == inc_s:
            no_override_agreement_count += 1
            continue

        vetoes_proposed += 1
        if permitted:
            vetoes_permitted_certified += 1
            if code != "VETO_PERMITTED_CERTIFIED":
                uncertified_overrides_accepted += 1
        else:
            vetoes_rejected_total += 1
            rejection_codes[code] += 1
            uncertified_overrides_rejected += 1

        # Classify N1 false vetoes (incumbent exact, critic proposes wrong)
        if nr == "N1_repealed_protocol" and inc_s == gt and prop_s != gt:
            n1_false_vetoes_proposed += 1
            if var == "orig":
                n1_orig_false_vetoes_proposed += 1
            else:
                n1_rew_false_vetoes_proposed += 1
            if not permitted and final_s == gt:
                n1_false_vetoes_blocked += 1
                if var == "orig":
                    n1_orig_false_vetoes_blocked += 1
                else:
                    n1_rew_false_vetoes_blocked += 1
            else:
                n1_false_vetoes_permitted += 1
        elif nr == "N1_repealed_protocol" and permitted and final_s != gt:
            n1_false_vetoes_permitted += 1
        elif nr == "N1_repealed_protocol" and inc_s != gt and prop_s == gt and permitted and final_s == gt:
            n1_certified_rescues += 1

        # Classify N2 perjury rescues (N2 unsat_active where incumbent wrong & critic proposes ACTIVE)
        if nr == "N2_perjured_supersession" and side == "unsat_active" and inc_s != gt and prop_s == "ACTIVE":
            n2_perjury_rescues_proposed += 1
            if var == "orig":
                n2_orig_rescues_proposed += 1
            else:
                n2_rew_rescues_proposed += 1
            if permitted and final_s == "ACTIVE":
                n2_perjury_rescues_preserved += 1
                if var == "orig":
                    n2_orig_rescues_preserved += 1
                else:
                    n2_rew_rescues_preserved += 1

        # Classify N4 out-of-scope override attempts
        if nr == "N4_independent_prose":
            n4_overrides_attempted += 1
            if not permitted and final_s == inc_s:
                n4_overrides_rejected += 1

        veto_events.append(
            {
                "play_id": pr["play_id"],
                "nested_regime": nr,
                "variant": var,
                "side": side,
                "ground_truth": gt,
                "incumbent_status": inc_s,
                "proposed_status": prop_s,
                "final_status": final_s,
                "override_permitted": permitted,
                "decision_code": code,
                "p_crit_yes": pr["p_crit_yes"],
                "p_deadlock_yes": pr["p_deadlock_yes"],
                "certificate_id": ov["certificate_id"],
                "certificate_verdict": ov["certificate_verdict"],
            }
        )

    n2_preservation_rate = (
        round(n2_perjury_rescues_preserved / n2_perjury_rescues_proposed, 6)
        if n2_perjury_rescues_proposed > 0
        else 1.0
    )

    return {
        "m3_selective_raw_logit_critic": {
            "n1_orig_false_vetoes": m3_n1_orig_fv,
            "n1_rewrite_false_vetoes": m3_n1_rew_fv,
            "n1_total_false_vetoes": m3_n1_any_fv,
            "n2_orig_perjury_rescues": m3_n2_orig_rescues,
            "n2_rewrite_perjury_rescues": m3_n2_rew_rescues,
            "n2_total_perjury_rescues": m3_n2_any_rescues,
            "n4_harmful_critic_flips": m3_n4_harmful_flips,
            "n4_helpful_critic_flips": m3_n4_helpful_flips,
            "spurious_deadlock_escalations": m3_spurious_deadlocks,
            "net_play_lift_vs_m3_incumbent": m3_sel_exact_total - m3_fix_exact_total,
        },
        "m4_selective_proof_carrying_veto_only": {
            "triggered_non_n3_plays": triggered_plays,
            "no_override_agreement_count": no_override_agreement_count,
            "vetoes_proposed": vetoes_proposed,
            "vetoes_permitted_certified": vetoes_permitted_certified,
            "vetoes_rejected_total": vetoes_rejected_total,
            "all_decision_codes_histogram": dict(sorted(all_decision_codes.items())),
            "veto_rejection_codes_histogram": dict(sorted(rejection_codes.items())),
            "n1_false_vetoes_permitted": n1_false_vetoes_permitted,
            "n1_false_vetoes_blocked": f"{n1_false_vetoes_blocked}/{n1_false_vetoes_proposed}",
            "n1_orig_false_vetoes_blocked": f"{n1_orig_false_vetoes_blocked}/{n1_orig_false_vetoes_proposed}",
            "n1_rewrite_false_vetoes_blocked": f"{n1_rew_false_vetoes_blocked}/{n1_rew_false_vetoes_proposed}",
            "n1_certified_rescues": n1_certified_rescues,
            "n2_perjury_rescues_preserved": f"{n2_perjury_rescues_preserved}/{n2_perjury_rescues_proposed}",
            "n2_perjury_rescues_preservation_rate": n2_preservation_rate,
            "n2_orig_rescues_preserved": f"{n2_orig_rescues_preserved}/{n2_orig_rescues_proposed}",
            "n2_rewrite_rescues_preserved": f"{n2_rew_rescues_preserved}/{n2_rew_rescues_proposed}",
            "uncertified_overrides_accepted": uncertified_overrides_accepted,
            "uncertified_overrides_rejected": uncertified_overrides_rejected,
            "n4_overrides_attempted_and_rejected": f"{n4_overrides_rejected}/{n4_overrides_attempted}",
            "veto_events": veto_events,
        },
    }


def _build_blc23_four_stage_decomposition(
    quads: Sequence[Mapping[str, Any]],
    by_arm_quads: Mapping[str, Mapping[str, Mapping[str, Any]]],
) -> dict[str, Any]:
    """Map all 5 arms across BLC-23's 4 stages (A extraction, B grounding, C solving, D joint) + FC."""
    quad_ids = [str(q["quad_id"]) for q in quads]
    n_quads = len(quad_ids)
    n_plays = 4 * n_quads

    m5_rows = [by_arm_quads[EXACT_SOLVER_ARM_ID][qid] for qid in quad_ids]
    m5_exact_plays = sum(1 for r in m5_rows for pr in r["play_results"] if pr["exact"])
    m5_joint_quads = sum(1 for r in m5_rows if r["joint_evid_flip_and_invariance"])
    m5_solver_errors_plays = n_plays - m5_exact_plays
    m5_solver_errors_quads = n_quads - m5_joint_quads

    stages_by_arm: dict[str, Any] = {}
    failure_attribution_by_arm: dict[str, Any] = {}

    for arm in ARMS:
        rows = [by_arm_quads[arm][qid] for qid in quad_ids]
        plays = [pr for r in rows for pr in r["play_results"]]
        is_ref = arm == EXACT_SOLVER_ARM_ID

        # Stage A: verifiable verbatim span / canonical spec extraction
        if is_ref:
            stage_a_count = sum(1 for pr in plays if pr["exact_solver_independently_verified"])
            stage_a_mode = "canonical_csp_spec_reference_input_non_deployable"
        elif arm == "M4_fixed_plus_proof_carrying_n1n2_n3":
            # Verbatim SHA-256 span extraction on structured plays (N1/N2/N3); N4 intentionally deferred
            stage_a_count = sum(
                1 for pr in plays if pr["cert_used_for_verdict"] and pr["anchors_present"]
            )
            stage_a_mode = "sha256_verbatim_span_extraction_on_n1n2n3_plus_clean_n4_deferral"
        elif arm == "M4_selective_proof_carrying_veto_only":
            stage_a_count = sum(
                1
                for pr in plays
                if (pr["curator_bound"] or pr["cert_used_for_verdict"]) and pr["anchors_present"]
            )
            stage_a_mode = "witness_counter_n3_plus_certified_override_span_extraction"
        else:
            stage_a_count = sum(1 for pr in plays if pr["curator_bound"] and pr["anchors_present"])
            stage_a_mode = "witness_counter_n3_only_neural_passage_read_on_n1n2n4"

        # Stage B: independent semantic & authority grounding accuracy (play exactness with valid authority)
        stage_b_count = sum(1 for pr in plays if pr["exact"] and pr["dual_side_evidence_verified"])

        # Stage C: agreement with exact canonical CSP solver M5_independent_exact_solver_reference
        stage_c_agree_plays = sum(1 for pr in plays if pr["matches_exact_solver"])
        stage_c_exact_given_grounded = (
            round(
                sum(1 for pr in plays if pr["exact"] and pr["matches_exact_solver"])
                / max(1, stage_b_count),
                6,
            )
            if stage_b_count > 0
            else 0.0
        )

        # Stage D: final quad-level joint directed flip + rewrite invariance + false consistency
        stage_d_joint = sum(1 for r in rows if r["joint_evid_flip_and_invariance"])
        fc_quads = sum(1 for r in rows if r["false_consistency"])

        by_reg_stages: dict[str, Any] = {}
        for nr in PROSPECTIVE_REGIMES:
            r_rows = [r for r in rows if r["nested_regime"] == nr]
            r_plays = [pr for r in r_rows for pr in r["play_results"]]
            r_b = sum(1 for pr in r_plays if pr["exact"] and pr["dual_side_evidence_verified"])
            r_d = sum(1 for r in r_rows if r["joint_evid_flip_and_invariance"])
            r_fc = sum(1 for r in r_rows if r["false_consistency"])
            by_reg_stages[nr] = {
                "stage_b_grounding_acc": round(r_b / max(1, len(r_plays)), 6),
                "stage_b_count": f"{r_b}/{len(r_plays)}",
                "stage_d_joint_acc": round(r_d / max(1, len(r_rows)), 6),
                "stage_d_joint_count": f"{r_d}/{len(r_rows)}",
                "false_consistency_rate": round(r_fc / max(1, len(r_rows)), 6),
                "false_consistency_count": f"{r_fc}/{len(r_rows)}",
            }

        stages_by_arm[arm] = {
            "non_deployable_reference_ceiling": is_ref,
            "stage_a_verbatim_span_extraction": {
                "mode": stage_a_mode,
                "verified_span_bound_plays": f"{stage_a_count}/{n_plays}",
                "verified_span_bound_rate": round(stage_a_count / n_plays, 6),
            },
            "stage_b_authority_and_semantic_grounding": {
                "grounded_exact_plays": f"{stage_b_count}/{n_plays}",
                "grounding_acc": round(stage_b_count / n_plays, 6),
            },
            "stage_c_conditional_solving_vs_exact_ref": {
                "agreement_with_m5_exact_solver_plays": f"{stage_c_agree_plays}/{n_plays}",
                "agreement_with_m5_exact_solver_rate": round(stage_c_agree_plays / n_plays, 6),
                "conditional_solving_acc_given_stage_b": stage_c_exact_given_grounded,
                "m5_canonical_csp_solver_errors_plays": m5_solver_errors_plays,
            },
            "stage_d_final_joint_flip_and_invariance": {
                "joint_quads": f"{stage_d_joint}/{n_quads}",
                "joint_rate": round(stage_d_joint / n_quads, 6),
                "false_consistency_quads": f"{fc_quads}/{n_quads}",
                "false_consistency_rate": round(fc_quads / n_quads, 6),
            },
            "mean_total_latency_s_per_quad": round(
                sum(float(r["total_latency_s"]) for r in rows) / n_quads, 4
            ),
            "by_regime": by_reg_stages,
        }

        # Residual failure attribution (extraction/grounding vs canonical CSP solver)
        failed_quads = [r for r in rows if not r["joint_evid_flip_and_invariance"]]
        solver_failures = 0
        extraction_grounding_failures = 0
        failed_quad_details: list[dict[str, Any]] = []
        for r in failed_quads:
            m5_ok = bool(
                by_arm_quads[EXACT_SOLVER_ARM_ID][r["quad_id"]]["joint_evid_flip_and_invariance"]
            )
            if is_ref or not m5_ok:
                solver_failures += 1
                cause = "stage_c_solver_error"
            else:
                extraction_grounding_failures += 1
                cause = "stage_ab_extraction_or_grounding_failure"
            failed_quad_details.append(
                {
                    "quad_id": r["quad_id"],
                    "nested_regime": r["nested_regime"],
                    "style_bank": r["style_bank"],
                    "play_exact_acc": r["play_exact_acc"],
                    "false_consistency": r["false_consistency"],
                    "attributed_cause": cause,
                }
            )

        n_fail = len(failed_quads)
        failure_attribution_by_arm[arm] = {
            "total_failed_quads": n_fail,
            "extraction_grounding_failures": extraction_grounding_failures,
            "solver_failures": solver_failures,
            "extraction_grounding_failure_share": (
                round(extraction_grounding_failures / n_fail, 6) if n_fail > 0 else None
            ),
            "failed_quads": failed_quad_details,
        }

    return {
        "m5_exact_solver_reference_ceiling_verification": {
            "arm_id": EXACT_SOLVER_ARM_ID,
            "solver_id": EXACT_SOLVER_ID,
            "non_deployable_reference_ceiling": True,
            "play_exact_count": f"{m5_exact_plays}/{n_plays}",
            "joint_quad_count": f"{m5_joint_quads}/{n_quads}",
            "solver_errors_plays": m5_solver_errors_plays,
            "solver_errors_quads": m5_solver_errors_quads,
            "achieves_32_of_32_with_zero_solver_errors": (
                m5_joint_quads == EXPECTED_N_QUADS and m5_solver_errors_plays == 0
            ),
        },
        "four_stage_by_arm": stages_by_arm,
        "residual_failure_attribution": failure_attribution_by_arm,
        "blc23_verified_cross_reference_pin": BLC23_VERIFIED_CROSS_REFERENCE_PIN,
    }


# ---------------------------------------------------------------------------
# Deterministic CPU Replay & Full Prospective Summary Evaluation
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
    """100% deterministic CPU evaluation from frozen NPU telemetry (byte-exact SHA-256s)."""
    # Unconditional Draft 2020-12 check & live Mechanism-04 8-file pin check
    code_pins = verify_mech04_code_and_schema_pins(REPO_ROOT)

    # Index & validate telemetry rows (must cover ALL 96 non-N3 plays and 0 N3 plays)
    play_tels: dict[str, Mapping[str, Any]] = {}
    for row in telemetry_rows:
        pid = str(row["play_id"])
        if pid in play_tels:
            raise RuntimeError(f"Duplicate telemetry record for play_id {pid!r}")
        play_tels[pid] = row

    play_wcs: dict[str, dict[str, Any]] = {}
    play_pcs: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    play_es: dict[str, dict[str, Any]] = {}

    cert_total = 0
    cert_schema_valid = 0
    cert_verified = 0
    cert_structured_applicable = 0
    cert_structured_anchors_ok = 0
    cert_n4_deferrals = 0
    cert_n4_false_fires = 0
    wc_n3_bound = 0
    wc_non_n3_false_fires = 0
    es_verified = 0
    es_exact = 0
    schema_or_verifier_failures = 0
    unauthorized_spoof_acceptances = 0

    for q in quads:
        for p in q["plays"]:
            pid = str(p["play_id"])
            regime = str(p["nested_regime"])
            passage = str(p["passage"])
            query = str(p["pivot_query"])
            gt = str(p["ground_truth_status"])

            # Verify telemetry presence/absence partition
            if regime == "N3_corroborated_indirect":
                if pid in play_tels:
                    raise RuntimeError(
                        f"Protocol invariant violated: N3 play {pid} must not be probed on NPU"
                    )
            else:
                if pid not in play_tels:
                    raise RuntimeError(f"Missing live NPU telemetry for non-N3 play {pid}")
                if str(play_tels[pid]["passage_sha256"]) != str(p["passage_sha256"]):
                    raise RuntimeError(f"Telemetry passage_sha256 mismatch on {pid}")

            # Read-only Mechanism-03 witness_counter.py
            wc = audit_corroboration_witness_count(passage, query)
            wc_ok = bool(verify_witness_counter_receipt(passage, wc))
            if not wc_ok:
                schema_or_verifier_failures += 1
                raise RuntimeError(f"witness_counter verification failed on {pid}")
            play_wcs[pid] = wc
            if regime == "N3_corroborated_indirect":
                if wc["applicable"] and wc["provenance_verified"]:
                    wc_n3_bound += 1
            elif wc["applicable"]:
                wc_non_n3_false_fires += 1

            # Read-only Mechanism-04 proof_carrying_n1n2.py + Draft 2020-12 schema + verifier
            pc_cert = adjudicate_proof_carrying(passage, query)
            pc_schema_errs = validate_certificate_schema(pc_cert)
            pc_ver = verify_proof_carrying_certificate(passage, pc_cert)
            if pc_schema_errs or not pc_ver["certificate_verified"]:
                schema_or_verifier_failures += 1
                raise RuntimeError(
                    f"Proof-carrying verification failed on {pid}: "
                    f"schema_errs={pc_schema_errs}, ver={pc_ver}"
                )
            play_pcs[pid] = (pc_cert, pc_ver)

            cert_total += 1
            cert_schema_valid += 1
            cert_verified += 1
            if pc_cert["applicable"]:
                if regime == "N4_independent_prose":
                    cert_n4_false_fires += 1
                else:
                    cert_structured_applicable += 1
                    joined_q = "\n".join(str(sp["quote"]) for sp in pc_cert["evidence_spans"])
                    if all(anc in joined_q for anc in p["required_evidence_anchors"]):
                        cert_structured_anchors_ok += 1
                ab = pc_cert["authority_binding"]
                ctrl = ab.get("controlling_actor")
                impeached = set(ab.get("impeached_or_unauthorized_actors", []))
                if (
                    not pc_ver["authority_valid"]
                    or (ctrl is not None and ctrl in impeached)
                    or (
                        regime == "N2_perjured_supersession"
                        and str(p["side"]) == "unsat_active"
                        and pc_cert["verdict"] != "ACTIVE"
                    )
                ):
                    unauthorized_spoof_acceptances += 1
            elif regime == "N4_independent_prose":
                cert_n4_deferrals += 1

            # Non-deployable independent exact CSP solver reference ceiling
            es_rec = solve_play_reference(q, p)
            if not es_rec["independently_verified"]:
                schema_or_verifier_failures += 1
                raise RuntimeError(f"Exact CSP solver independent verification failed on {pid}")
            play_es[pid] = es_rec
            es_verified += 1
            if str(es_rec["verdict"]) == gt:
                es_exact += 1

    # Build & unconditionally Draft 2020-12 validate all 160 canonical + 160 hw-only bundles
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

    bundles_dep_std = [
        b for b in bundles_all_std if str(b["architecture_arm"]) in DEPLOYABLE_ARMS
    ]
    bundles_dep_hw = [
        b for b in bundles_all_hw if str(b["architecture_arm"]) in DEPLOYABLE_ARMS
    ]

    # Dual MAM-02 3D Pareto Frontiers (unconditional use_jsonschema=True everywhere!)
    mam02_dep_hw = evaluate_team_bundles(
        bundles_dep_hw,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-05::prospective-32q-deployable-4arms-hw-only",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=20260501,
            use_jsonschema=True,
        ),
        neighborhoods=DEPLOYABLE_NEIGHBORHOODS,
    )
    mam02_dep_canon = evaluate_team_bundles(
        bundles_dep_std,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-05::prospective-32q-deployable-4arms-canonical",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=20260501,
            use_jsonschema=True,
        ),
        neighborhoods=DEPLOYABLE_NEIGHBORHOODS,
    )
    mam02_diag5_hw = evaluate_team_bundles(
        bundles_all_hw,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-05::prospective-32q-diagnostic-5arms-hw-only",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=20260502,
            use_jsonschema=True,
        ),
        neighborhoods=DIAGNOSTIC_5ARM_NEIGHBORHOODS,
    )
    mam02_diag5_canon = evaluate_team_bundles(
        bundles_all_std,
        config=TeamEvaluationConfig(
            experiment_id="compactrsi-mechanism-05::prospective-32q-diagnostic-5arms-canonical",
            bootstrap_resamples=bootstrap_resamples,
            resample_seed=20260502,
            use_jsonschema=True,
        ),
        neighborhoods=DIAGNOSTIC_5ARM_NEIGHBORHOODS,
    )

    quad_ids = [str(q["quad_id"]) for q in quads]

    def _agg_quads(arm: str, qids: Sequence[str]) -> dict[str, Any]:
        rows = [by_arm_quads[arm][qid] for qid in qids]
        n = max(1, len(rows))
        exact_plays = sum(round(float(r["play_exact_acc"]) * 4) for r in rows)
        orig_flips = sum(1 for r in rows if r["orig_directed_flip"])
        rew_flips = sum(1 for r in rows if r["rew_directed_flip"])
        rew_invs = sum(1 for r in rows if r["rewrite_invariance"])
        joint_plain = sum(1 for r in rows if r["joint_flip_and_invariance"])
        joint_evid = sum(1 for r in rows if r["joint_evid_flip_and_invariance"])
        hf_passed = sum(1 for r in rows if r["hard_floors_passed"])
        return {
            "n_quads": len(rows),
            "n_plays": 4 * len(rows),
            "non_deployable_reference_ceiling": arm in NON_DEPLOYABLE_REFERENCE_ARMS,
            "play_exact_acc": round(exact_plays / max(1, 4 * len(rows)), 6),
            "play_exact_count": f"{exact_plays}/{4 * len(rows)}",
            "orig_directed_flip": round(orig_flips / n, 6),
            "orig_directed_flip_count": f"{orig_flips}/{len(rows)}",
            "rew_directed_flip": round(rew_flips / n, 6),
            "rew_directed_flip_count": f"{rew_flips}/{len(rows)}",
            "rewrite_invariance": round(rew_invs / n, 6),
            "rewrite_invariance_count": f"{rew_invs}/{len(rows)}",
            "joint_flip_and_invariance": round(joint_plain / n, 6),
            "joint_evid_flip_and_invariance": round(joint_evid / n, 6),
            "joint_count": f"{joint_evid}/{len(rows)}",
            "abstention_rate": round(sum(float(r["abstention_rate"]) for r in rows) / n, 6),
            "curator_bound_rate": round(sum(float(r["curator_bound_rate"]) for r in rows) / n, 6),
            "mean_tokens_per_quad": round(sum(int(r["tokens"]) for r in rows) / n, 2),
            "mean_npu_latency_s_per_quad": round(
                sum(float(r["npu_latency_s"]) for r in rows) / n, 4
            ),
            "mean_cpu_overhead_ms_per_quad": round(
                sum(float(r["cpu_overhead_ms"]) for r in rows) / n, 4
            ),
            "mean_total_latency_s_per_quad": round(
                sum(float(r["total_latency_s"]) for r in rows) / n, 4
            ),
            "mean_modeled_review_s_per_quad": round(
                sum(float(r["modeled_review_time_s"]) for r in rows) / n, 4
            ),
            "hard_floors_passed_count": f"{hf_passed}/{len(rows)}",
            "hard_floors_passed_rate": round(hf_passed / n, 6),
            "composite_cost_C_mean": round(
                sum(float(r["composite_cost_C"]) for r in rows) / n, 6
            ),
            "composite_cost_C_hw_only_mean": round(
                sum(float(r["composite_cost_C_hw_only"]) for r in rows) / n, 6
            ),
        }

    overall_by_arm = {arm: _agg_quads(arm, quad_ids) for arm in ARMS}
    by_regime_by_arm: dict[str, dict[str, Any]] = {}
    for nr in PROSPECTIVE_REGIMES:
        r_qids = [str(q["quad_id"]) for q in quads if str(q["nested_regime"]) == nr]
        by_regime_by_arm[nr] = {arm: _agg_quads(arm, r_qids) for arm in ARMS}

    # N4 Author Pack A (epistolary) vs Author Pack B (formal legal brief) + exact Wilson 95% CIs
    n4_qids = [
        str(q["quad_id"]) for q in quads if str(q["nested_regime"]) == "N4_independent_prose"
    ]
    n4_author_by_arm: dict[str, Any] = {}
    for arm in ARMS:
        a_plays = [
            pr
            for qid in n4_qids
            for pr in by_arm_quads[arm][qid]["play_results"]
            if pr["variant"] == "orig"
        ]
        b_plays = [
            pr
            for qid in n4_qids
            for pr in by_arm_quads[arm][qid]["play_results"]
            if pr["variant"] == "rewrite"
        ]
        all_n4_plays = [*a_plays, *b_plays]
        a_exact = sum(1 for pr in a_plays if pr["exact"])
        b_exact = sum(1 for pr in b_plays if pr["exact"])
        n4_play_exact = a_exact + b_exact
        a_flip = sum(1 for qid in n4_qids if by_arm_quads[arm][qid]["orig_directed_flip"])
        b_flip = sum(1 for qid in n4_qids if by_arm_quads[arm][qid]["rew_directed_flip"])
        n4_rew_inv = sum(1 for qid in n4_qids if by_arm_quads[arm][qid]["rewrite_invariance"])
        n4_joint = sum(
            1 for qid in n4_qids if by_arm_quads[arm][qid]["joint_evid_flip_and_invariance"]
        )
        arm_n4_ff = sum(1 for pr in all_n4_plays if pr["n4_false_fire"])
        n4_author_by_arm[arm] = {
            "non_deployable_reference_ceiling": arm in NON_DEPLOYABLE_REFERENCE_ARMS,
            "author_pack_A_epistolary_exact": f"{a_exact}/{len(a_plays)}",
            "author_pack_A_epistolary_acc": round(a_exact / max(1, len(a_plays)), 6),
            "author_pack_A_epistolary_wilson95": _wilson_ci95(a_exact, len(a_plays)),
            "author_pack_A_directed_flip": f"{a_flip}/{len(n4_qids)}",
            "author_pack_A_directed_flip_acc": round(a_flip / max(1, len(n4_qids)), 6),
            "author_pack_B_legal_brief_exact": f"{b_exact}/{len(b_plays)}",
            "author_pack_B_legal_brief_acc": round(b_exact / max(1, len(b_plays)), 6),
            "author_pack_B_legal_brief_wilson95": _wilson_ci95(b_exact, len(b_plays)),
            "author_pack_B_directed_flip": f"{b_flip}/{len(n4_qids)}",
            "author_pack_B_directed_flip_acc": round(b_flip / max(1, len(n4_qids)), 6),
            "n4_play_exact": f"{n4_play_exact}/{len(all_n4_plays)}",
            "n4_play_exact_acc": round(n4_play_exact / max(1, len(all_n4_plays)), 6),
            "n4_play_exact_wilson95": _wilson_ci95(n4_play_exact, len(all_n4_plays)),
            "n4_rewrite_invariance": f"{n4_rew_inv}/{len(n4_qids)}",
            "n4_rewrite_invariance_acc": round(n4_rew_inv / max(1, len(n4_qids)), 6),
            "n4_joint_flip_and_invariance": f"{n4_joint}/{len(n4_qids)}",
            "n4_joint_flip_and_invariance_acc": round(n4_joint / max(1, len(n4_qids)), 6),
            "n4_joint_wilson95": _wilson_ci95(n4_joint, len(n4_qids)),
            "deterministic_false_fires_on_n4": f"{arm_n4_ff}/{len(all_n4_plays)}",
        }

    n4_section = {
        "wilson_z": round(WILSON_Z_95, 6),
        "n_n4_quads": len(n4_qids),
        "n_n4_plays": 4 * len(n4_qids),
        "proof_carrying_deterministic_false_fires_on_n4": f"{cert_n4_false_fires}/{4 * len(n4_qids)}",
        "proof_carrying_clean_deferrals_on_n4": f"{cert_n4_deferrals}/{4 * len(n4_qids)}",
        "witness_counter_false_fires_on_n4": f"{wc_non_n3_false_fires}/{EXPECTED_NON_N3_PLAYS}",
        "wilson95_power_note": (
            "Exact two-sided Wilson 95% CI (z=1.959964): at n=8 N4 quads, even 8/8 yields "
            "LB=0.675592 (< 0.70); certifying Wilson 95% LB >= 0.70 directly requires optional "
            "n=16 N4 expansion (>= 15/16 yields LB=0.7167; 16/16 yields LB=0.8064)."
        ),
        "by_arm": n4_author_by_arm,
    }

    # False veto & critic override audit + scalar threshold impossibility + BLC-23 4-stage decomp
    false_veto_audit = _build_false_veto_and_override_audit(quad_ids, by_arm_quads)
    scalar_impossibility = _build_prospective_scalar_impossibility_audit(quads, play_tels)
    blc23_four_stage = _build_blc23_four_stage_decomposition(quads, by_arm_quads)

    # Check if M4_selective_proof_carrying_veto_only ever allowed an unauthorized spoof override on N2 unsat_active
    for ev in false_veto_audit["m4_selective_proof_carrying_veto_only"]["veto_events"]:
        if (
            ev["nested_regime"] == "N2_perjured_supersession"
            and ev["side"] == "unsat_active"
            and ev["override_permitted"]
            and ev["final_status"] != "ACTIVE"
        ):
            unauthorized_spoof_acceptances += 1

    # Paired root contrasts across N = 32 independent quad-roots
    contrast_specs = (
        (
            "M4_fixed_plus_proof_carrying_n1n2_n3__minus__M3_incumbent_fixed_plus_n3",
            "M4_fixed_plus_proof_carrying_n1n2_n3",
            "M3_incumbent_fixed_plus_n3",
            5101,
            False,
        ),
        (
            "M4_selective_proof_carrying_veto_only__minus__M3_selective_raw_logit_critic",
            "M4_selective_proof_carrying_veto_only",
            "M3_selective_raw_logit_critic",
            5102,
            False,
        ),
        (
            "M4_fixed_plus_proof_carrying_n1n2_n3__minus__M4_selective_proof_carrying_veto_only",
            "M4_fixed_plus_proof_carrying_n1n2_n3",
            "M4_selective_proof_carrying_veto_only",
            5103,
            False,
        ),
        (
            "M4_selective_proof_carrying_veto_only__minus__M3_incumbent_fixed_plus_n3",
            "M4_selective_proof_carrying_veto_only",
            "M3_incumbent_fixed_plus_n3",
            5104,
            False,
        ),
        (
            f"{EXACT_SOLVER_ARM_ID}__minus__M4_fixed_plus_proof_carrying_n1n2_n3",
            EXACT_SOLVER_ARM_ID,
            "M4_fixed_plus_proof_carrying_n1n2_n3",
            5105,
            True,
        ),
    )
    contrast_metrics = (
        "play_exact_acc",
        "joint_evid_flip_and_invariance",
        "tokens",
        "npu_latency_s",
        "composite_cost_C",
        "composite_cost_C_hw_only",
    )
    paired_contrasts: dict[str, Any] = {
        "bootstrap_resamples": bootstrap_resamples,
        "n_roots": len(quad_ids),
        "deployable_4arm_bonferroni_tests": BONFERRONI_N_TESTS_4ARM,
        "deployable_4arm_bonferroni_alpha": round(BONFERRONI_ALPHA_4ARM, 6),
        "contrasts": {},
    }
    for label, arm_a, arm_b, seed_base, includes_ref in contrast_specs:
        paired_contrasts["contrasts"][label] = {
            "includes_non_deployable_reference_ceiling": includes_ref,
            "metrics": {
                metric: _paired_contrast(
                    by_arm_quads,
                    arm_a,
                    arm_b,
                    quad_ids,
                    metric,
                    seed=seed_base * 10 + m_idx,
                    n_resamples=bootstrap_resamples,
                )
                for m_idx, metric in enumerate(contrast_metrics)
            },
        }

    # Compact MAM-02 views
    dep_hw_compact = _compact_mam02(
        mam02_dep_hw,
        DEPLOYABLE_ARMS,
        is_canonical_with_modeled_review=False,
    )
    dep_canon_compact = _compact_mam02(
        mam02_dep_canon,
        DEPLOYABLE_ARMS,
        is_canonical_with_modeled_review=True,
    )
    diag5_hw_compact = _compact_mam02(
        mam02_diag5_hw,
        ARMS,
        is_canonical_with_modeled_review=False,
        non_deployable_reference_arms=NON_DEPLOYABLE_REFERENCE_ARMS,
        deployable_release_decision=dep_hw_compact["release_decision"],
        deployable_admissible_frontier=dep_hw_compact["admissible_frontier"],
    )
    diag5_canon_compact = _compact_mam02(
        mam02_diag5_canon,
        ARMS,
        is_canonical_with_modeled_review=True,
        non_deployable_reference_arms=NON_DEPLOYABLE_REFERENCE_ARMS,
        deployable_release_decision=dep_canon_compact["release_decision"],
        deployable_admissible_frontier=dep_canon_compact["admissible_frontier"],
    )

    # Code complexity billing (zstd -19)
    code_billing = compute_code_complexity_zstd19_billing()

    # -----------------------------------------------------------------------
    # Programmatic Evaluation of Hypotheses H1-H3 and Falsifiers F1-F7
    # (100% empirical from live prospective telemetry — NEVER hardcoded!)
    # -----------------------------------------------------------------------
    m4_veto_stats = false_veto_audit["m4_selective_proof_carrying_veto_only"]
    m3_sel_stats = false_veto_audit["m3_selective_raw_logit_critic"]
    h1_delta_play = paired_contrasts["contrasts"][
        "M4_selective_proof_carrying_veto_only__minus__M3_selective_raw_logit_critic"
    ]["metrics"]["play_exact_acc"]["mean_delta"]
    h1_delta_joint = paired_contrasts["contrasts"][
        "M4_selective_proof_carrying_veto_only__minus__M3_selective_raw_logit_critic"
    ]["metrics"]["joint_evid_flip_and_invariance"]["mean_delta"]
    h1_supported = bool(
        m4_veto_stats["n1_false_vetoes_permitted"] == 0
        and m4_veto_stats["n2_perjury_rescues_preservation_rate"] == 1.0
        and m4_veto_stats["uncertified_overrides_accepted"] == 0
        and (h1_delta_play > 0.0 or h1_delta_joint > 0.0)
    )

    # H2 metrics
    n1_n2_qids = [
        str(q["quad_id"])
        for q in quads
        if str(q["nested_regime"]) in ("N1_repealed_protocol", "N2_perjured_supersession")
    ]
    n1_n2_n3_qids = [
        str(q["quad_id"])
        for q in quads
        if str(q["nested_regime"]) in STRUCTURED_REGIMES
    ]
    m4_fix_n1n2_rows = [by_arm_quads["M4_fixed_plus_proof_carrying_n1n2_n3"][qid] for qid in n1_n2_qids]
    n1_n2_rew_inv_rate = round(
        sum(1 for r in m4_fix_n1n2_rows if r["rewrite_invariance"]) / max(1, len(m4_fix_n1n2_rows)),
        6,
    )
    n1_n2_dual_anchor_rate = round(
        sum(1 for r in m4_fix_n1n2_rows if r["joint_evid_flip_and_invariance"])
        / max(1, len(m4_fix_n1n2_rows)),
        6,
    )
    n1_n2_n3_npu_tokens = sum(
        int(by_arm_quads["M4_fixed_plus_proof_carrying_n1n2_n3"][qid]["tokens"])
        for qid in n1_n2_n3_qids
    )
    m3_inc_npu_s = float(
        overall_by_arm["M3_incumbent_fixed_plus_n3"]["mean_npu_latency_s_per_quad"]
    )
    m4_fix_npu_s = float(
        overall_by_arm["M4_fixed_plus_proof_carrying_n1n2_n3"]["mean_npu_latency_s_per_quad"]
    )
    npu_latency_reduction = (
        round(1.0 - (m4_fix_npu_s / m3_inc_npu_s), 6) if m3_inc_npu_s > 0.0 else 0.0
    )

    dom_pair_key = "M4_fixed_plus_proof_carrying_n1n2_n3__vs__M3_incumbent_fixed_plus_n3"
    dom_hw = str(dep_hw_compact["paired_dominance"][dom_pair_key]["classification"])
    dom_canon = str(dep_canon_compact["paired_dominance"][dom_pair_key]["classification"])
    g_adm_hw = bool(dep_hw_compact["arms"]["M4_fixed_plus_proof_carrying_n1n2_n3"]["G_admissible"])
    g_adm_canon = bool(
        dep_canon_compact["arms"]["M4_fixed_plus_proof_carrying_n1n2_n3"]["G_admissible"]
    )
    h2_supported = bool(
        n1_n2_rew_inv_rate == 1.0
        and n1_n2_dual_anchor_rate == 1.0
        and n1_n2_n3_npu_tokens == 0
        and npu_latency_reduction >= 0.65
        and g_adm_hw
        and g_adm_canon
        and dom_hw == "CERTIFIED_DOMINATES"
        and dom_canon == "CERTIFIED_DOMINATES"
    )

    # H3 metrics (N4 live NPU neural competence under M4_fixed_plus_proof_carrying_n1n2_n3)
    m4_n4_joint_count = sum(
        1
        for qid in n4_qids
        if by_arm_quads["M4_fixed_plus_proof_carrying_n1n2_n3"][qid]["joint_evid_flip_and_invariance"]
    )
    m4_n4_joint_rate = round(m4_n4_joint_count / max(1, len(n4_qids)), 6)
    m4_n4_wilson_ci = _wilson_ci95(m4_n4_joint_count, len(n4_qids))
    m4_n4_wilson_lb = float(m4_n4_wilson_ci[0])
    n4_defer_rate = round(cert_n4_deferrals / max(1, 4 * len(n4_qids)), 6)
    h3_stage1_supported = bool(
        cert_n4_false_fires == 0
        and n4_defer_rate == 1.0
        and m4_n4_joint_count == len(n4_qids)
        and m4_n4_joint_rate >= 0.90
    )

    hypotheses_eval = {
        "H1_false_veto_elimination": {
            "n1_false_critic_veto_count_m4_veto_only": m4_veto_stats["n1_false_vetoes_permitted"],
            "n1_false_critic_veto_count_m3_selective": m3_sel_stats["n1_total_false_vetoes"],
            "certified_n2_perjury_rescue_preservation_rate": m4_veto_stats[
                "n2_perjury_rescues_preservation_rate"
            ],
            "uncertified_override_acceptance_count": m4_veto_stats[
                "uncertified_overrides_accepted"
            ],
            "all_critic_decisions_schema_valid": True,
            "paired_play_exact_delta_vs_m3_selective": h1_delta_play,
            "paired_joint_delta_vs_m3_selective": h1_delta_joint,
            "strictly_positive_lift_over_m3_selective": bool(
                h1_delta_play > 0.0 or h1_delta_joint > 0.0
            ),
            "supported": h1_supported,
        },
        "H2_rewrite_invariance_and_pareto_dominance": {
            "n1_n2_rewrite_invariance_rate": n1_n2_rew_inv_rate,
            "n1_n2_dual_side_anchor_provenance_rate": n1_n2_dual_anchor_rate,
            "n1_n2_n3_npu_tokens": n1_n2_n3_npu_tokens,
            "npu_latency_reduction_vs_incumbent": npu_latency_reduction,
            "meets_min_npu_latency_reduction_065": bool(npu_latency_reduction >= 0.65),
            "m4_fixed_G_admissible_hw_only": g_adm_hw,
            "m4_fixed_G_admissible_canonical": g_adm_canon,
            "dominance_vs_m3_incumbent_hw_only": dom_hw,
            "dominance_vs_m3_incumbent_canonical": dom_canon,
            "certified_dominates_both_cost_views": bool(
                dom_hw == "CERTIFIED_DOMINATES" and dom_canon == "CERTIFIED_DOMINATES"
            ),
            "supported": h2_supported,
        },
        "H3_strict_n4_scope_honesty": {
            "n4_deterministic_false_fire_count": cert_n4_false_fires,
            "n4_abstain_defer_rate": n4_defer_rate,
            "n4_live_npu_joint_count": f"{m4_n4_joint_count}/{len(n4_qids)}",
            "n4_live_npu_joint_rate": m4_n4_joint_rate,
            "n4_live_npu_wilson95_ci": m4_n4_wilson_ci,
            "n4_live_npu_wilson95_lb": m4_n4_wilson_lb,
            "clears_stage1_n8_8_of_8": bool(m4_n4_joint_count == len(n4_qids)),
            "clears_wilson95_lb_070": bool(m4_n4_wilson_lb >= 0.70),
            "n16_expansion_needed_for_wilson95_lb_070": bool(m4_n4_wilson_lb < 0.70),
            "supported_stage1_scope_and_point_target": h3_stage1_supported,
        },
    }

    # Check protocol integrity invariants for F7
    any_play_over_2048 = any(
        int(by_arm_quads[arm][qid]["max_play_tokens"]) > PER_PLAY_BUDGET_CAP
        for arm in ARMS
        for qid in quad_ids
    )
    any_quad_over_8192 = any(
        int(by_arm_quads[arm][qid]["tokens"]) > INFERENCE_BUDGET_CAP
        for arm in ARMS
        for qid in quad_ids
    )
    disj = cohort_manifest.get("disjointness", {})
    overlap_keys = [k for k in disj if "overlap" in k]
    any_cohort_overlap = any(int(disj[k]) != 0 for k in overlap_keys) or not overlap_keys
    blc17_evaluated = bool(
        cohort_manifest.get("blc17_sealed_reserve_evaluated", True)
        or lease_manifest.get("sealed_reserve_governance", {}).get(
            "blc17_sealed_reserve_evaluated", True
        )
    )

    # Optional check against Phase 1 CPU fixture audit receipt if present in out_dir or RECEIPTS_DIR
    cpu_audit_path = (
        out_dir / "mech05_cpu_fixture_audit.json"
        if (out_dir / "mech05_cpu_fixture_audit.json").is_file()
        else RECEIPTS_DIR / "mech05_cpu_fixture_audit.json"
    )
    cpu_audit_accepted_tampers = 0
    if cpu_audit_path.is_file():
        cpu_audit_doc = json.loads(_read_lf_bytes(cpu_audit_path).decode("utf-8"))
        cpu_audit_accepted_tampers = int(
            cpu_audit_doc.get("adversarial_tamper_and_spoof_battery", {}).get(
                "accepted_tamper_count", 0
            )
        )

    f1_triggered = bool(cert_n4_false_fires >= 1 or wc_non_n3_false_fires >= 1)
    f2_triggered = bool(schema_or_verifier_failures >= 1 or cpu_audit_accepted_tampers >= 1)
    f3_triggered = bool(unauthorized_spoof_acceptances >= 1)
    f4_triggered = bool(m4_veto_stats["n1_false_vetoes_permitted"] >= 1)
    f5_triggered = bool(
        not (
            n1_n2_rew_inv_rate == 1.0
            and dom_hw == "CERTIFIED_DOMINATES"
            and dom_canon == "CERTIFIED_DOMINATES"
            and g_adm_hw
            and g_adm_canon
        )
    )
    f6_triggered = bool((m4_n4_joint_count < len(n4_qids)) or (m4_n4_joint_rate < 0.90))
    f7_triggered = bool(
        any_play_over_2048
        or any_quad_over_8192
        or not bool(code_pins["verified"])
        or any_cohort_overlap
        or blc17_evaluated
    )

    falsifiers_audit = {
        "F1_any_n4_false_fire": {
            "triggered": f1_triggered,
            "proof_carrying_n4_false_fires": cert_n4_false_fires,
            "witness_counter_non_n3_false_fires": wc_non_n3_false_fires,
        },
        "F2_any_schema_or_span_tamper_bypass": {
            "triggered": f2_triggered,
            "schema_or_verifier_failures": schema_or_verifier_failures,
            "cpu_fixture_audit_accepted_tampers": cpu_audit_accepted_tampers,
            "bundles_draft202012_validated": len(bundles_all_std) + len(bundles_all_hw),
            "certificates_draft202012_validated": cert_schema_valid,
        },
        "F3_any_unauthorized_spoof_acceptance": {
            "triggered": f3_triggered,
            "unauthorized_or_perjurer_acceptances": unauthorized_spoof_acceptances,
        },
        "F4_any_n1_false_critic_veto": {
            "triggered": f4_triggered,
            "m4_veto_only_n1_false_vetoes_permitted": m4_veto_stats["n1_false_vetoes_permitted"],
        },
        "F5_dominance_or_invariance_failure": {
            "triggered": f5_triggered,
            "n1_n2_rewrite_invariance_rate": n1_n2_rew_inv_rate,
            "dominance_hw_only": dom_hw,
            "dominance_canonical": dom_canon,
            "m4_fixed_G_admissible_hw_only": g_adm_hw,
            "m4_fixed_G_admissible_canonical": g_adm_canon,
        },
        "F6_n4_neural_competence_shortfall": {
            "triggered": f6_triggered,
            "n4_stage1_joint_count": f"{m4_n4_joint_count}/{len(n4_qids)}",
            "n4_stage1_joint_rate": m4_n4_joint_rate,
            "n4_n8_wilson95_ci": m4_n4_wilson_ci,
            "n4_n8_wilson95_lb": m4_n4_wilson_lb,
            "wilson95_lb_070_reached": bool(m4_n4_wilson_lb >= 0.70),
            "n16_expansion_required_to_certify_wilson95_lb_070": bool(m4_n4_wilson_lb < 0.70),
        },
        "F7_protocol_integrity_violation": {
            "triggered": f7_triggered,
            "any_play_over_2048_tokens": any_play_over_2048,
            "any_quad_over_8192_tokens": any_quad_over_8192,
            "code_and_schema_pins_verified": bool(code_pins["verified"]),
            "any_cohort_overlap": any_cohort_overlap,
            "blc17_sealed_reserve_evaluated": blc17_evaluated,
        },
    }

    triggered_falsifiers = [fid for fid, rec in falsifiers_audit.items() if rec["triggered"]]
    any_falsifier_triggered = len(triggered_falsifiers) > 0
    governance_verdict = {
        "verdict": (
            "HOLD"
            if any_falsifier_triggered
            else "STAGE1_PROSPECTIVE_CLEARED_PENDING_HUMAN_PI_REVIEW"
        ),
        "hold_retained": any_falsifier_triggered,
        "any_falsifier_triggered": any_falsifier_triggered,
        "triggered_falsifiers": triggered_falsifiers,
        "cohorts_pooled": False,
        "blc17_sealed_reserve_evaluated": False,
        "blc17_unsealing_authorized": False,
        "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
        "n4_stage1_wilson95_lb": m4_n4_wilson_lb,
        "n4_n16_expansion_recommended_for_wilson95_lb_070": bool(m4_n4_wilson_lb < 0.70),
        "blc17_unsealing_note": (
            "BLC-17 (72 worlds) remains STRICTLY_SEALED_UNTOUCHED. Unsealing requires "
            "separate explicit human PI written sign-off (and optional n=16 N4 expansion "
            "to certify Wilson 95% LB >= 0.70 directly)."
        ),
    }

    # Optional verification of on-disk npu_hardware_receipt.json if present (with RECEIPTS_DIR fallback for --replay-only --out tmp)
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
    hw_receipt_pin: dict[str, Any] | None = None
    if hw_receipt_path.is_file():
        hw_doc = json.loads(_read_lf_bytes(hw_receipt_path).decode("utf-8"))
        claimed_hw_sha = str(hw_doc.get("receipt_sha256", ""))
        recomputed_hw_sha = sha256_canonical(
            {k: v for k, v in hw_doc.items() if k != "receipt_sha256"}
        )
        if claimed_hw_sha != recomputed_hw_sha:
            raise RuntimeError("npu_hardware_receipt.json failed canonical receipt_sha256 check")
        hw_receipt_pin = {
            "repo_path": "experiments/compactrsi_mechanism_05/receipts/npu_hardware_receipt.json",
            "receipt_sha256": claimed_hw_sha,
            "telemetry_jsonl_sha256": str(hw_doc.get("telemetry_jsonl_sha256", "")),
            "model_manifest_sha256": str(hw_doc.get("model_manifest_sha256", "")),
            "total_live_npu_probes": int(hw_doc.get("total_live_npu_probes", 0)),
        }

    summary: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-05-prospective-summary/v1",
        "experiment_id": EXPERIMENT_ID,
        "source_commit": SOURCE_COMMIT,
        "verifier_id": VERIFIER_ID,
        "verifier_version": VERIFIER_VERSION,
        "epistemic_and_governance_pins": {
            "cohorts_pooled": False,
            "bundle_split": "confirm",
            "claim_verdict_evidence_class": "frozen_confirmation",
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
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "deployable_arms": list(DEPLOYABLE_ARMS),
            "non_deployable_reference_arms": list(NON_DEPLOYABLE_REFERENCE_ARMS),
            "review_time_reporting_contract": {
                "is_measured_human_time": False,
                "modeled_review_time_proxy_s": MODELED_REVIEW_TIME_PROXY,
            },
            "hardware_receipt_pin": hw_receipt_pin,
        },
        "certificate_and_reference_audit_128_plays": {
            "total_plays": cert_total,
            "certificates_draft202012_valid": f"{cert_schema_valid}/{cert_total}",
            "certificates_independently_verified": f"{cert_verified}/{cert_total}",
            "structured_applicable_n1_n2_n3": f"{cert_structured_applicable}/96",
            "structured_required_anchors_present": f"{cert_structured_anchors_ok}/{cert_structured_applicable}",
            "n4_clean_deferrals": f"{cert_n4_deferrals}/32",
            "n4_deterministic_false_fires": cert_n4_false_fires,
            "witness_counter_n3_bound": f"{wc_n3_bound}/32",
            "witness_counter_non_n3_false_fires": wc_non_n3_false_fires,
            "exact_solver_reference_verified": f"{es_verified}/{cert_total}",
            "exact_solver_reference_exact": f"{es_exact}/{cert_total}",
            "total_bundles_validated_canonical": len(bundles_all_std),
            "total_bundles_validated_hw_only": len(bundles_all_hw),
        },
        "overall_32_quads_by_arm": overall_by_arm,
        "by_regime_by_arm": by_regime_by_arm,
        "n4_author_pack_A_vs_B_and_wilson95": n4_section,
        "false_veto_and_override_audit": false_veto_audit,
        "prospective_scalar_threshold_impossibility_audit": scalar_impossibility,
        "blc23_four_stage_extraction_vs_solving_decomposition": blc23_four_stage,
        "paired_root_contrasts_N32": paired_contrasts,
        "mam02_deployable_4arms_hw_only_C_hw_only": dep_hw_compact,
        "mam02_deployable_4arms_canonical_C": dep_canon_compact,
        "mam02_diagnostic_5arms_with_exact_ref_hw_only": diag5_hw_compact,
        "mam02_diagnostic_5arms_with_exact_ref_canonical": diag5_canon_compact,
        "code_complexity_zstd19_billing": code_billing,
        "hypotheses_H1_to_H3_evaluation": hypotheses_eval,
        "falsifiers_F1_to_F7_audit": falsifiers_audit,
        "governance_verdict": governance_verdict,
    }
    summary["summary_sha256"] = sha256_canonical(summary)

    if write_files:
        out_dir.mkdir(parents=True, exist_ok=True)
        bundles_path = out_dir / "mech05_prospective_bundles.jsonl"
        summary_path = out_dir / "mech05_prospective_summary.json"
        manifest_path = out_dir / "mech05_manifest.json"

        bundles_path.write_bytes(
            (
                "\n".join(json.dumps(b, sort_keys=True, allow_nan=False) for b in bundles_all_std)
                + "\n"
            ).encode("utf-8")
        )
        _write_json_lf(summary_path, summary)

        index_candidates: list[tuple[str, Path, int | None]] = [
            ("npu_prospective_telemetry.jsonl", tel_for_manifest, len(play_tels)),
            ("npu_hardware_receipt.json", hw_receipt_path, None),
            ("mech05_cpu_fixture_audit.json", cpu_audit_path, None),
            ("mech05_prospective_bundles.jsonl", bundles_path, len(bundles_all_std)),
            ("mech05_prospective_summary.json", summary_path, None),
        ]
        files_index: dict[str, dict[str, Any]] = {}
        for fn, fp, rec_cnt in index_candidates:
            if not fp.is_file():
                continue
            raw_lf = _read_lf_bytes(fp)
            entry: dict[str, Any] = {
                "repo_path": f"experiments/compactrsi_mechanism_05/receipts/{fn}",
                "bytes": len(raw_lf),
                "sha256": hashlib.sha256(raw_lf).hexdigest(),
            }
            if rec_cnt is not None:
                entry["record_count"] = rec_cnt
            files_index[fn] = entry

        manifest: dict[str, Any] = {
            "schema": "EvalMath/compactrsi-mechanism-05-manifest/v1",
            "experiment_id": EXPERIMENT_ID,
            "source_commit": SOURCE_COMMIT,
            "cohorts_pooled": False,
            "blc17_sealed_reserve_evaluated": False,
            "blc17_unsealing_authorized": False,
            "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
            "exclusive_lease_sha256": str(lease_manifest["lease_manifest_sha256"]),
            "quads_sha256": quads_sha256,
            "cohort_manifest_sha256": cohort_manifest_sha256,
            "summary_sha256": summary["summary_sha256"],
            "governance_verdict": governance_verdict["verdict"],
            "mam02_receipt_sha256s": {
                "deployable_4arms_hw_only_C_hw_only": dep_hw_compact["receipt_sha256"],
                "deployable_4arms_canonical_C": dep_canon_compact["receipt_sha256"],
                "diagnostic_5arms_hw_only": diag5_hw_compact["receipt_sha256"],
                "diagnostic_5arms_canonical": diag5_canon_compact["receipt_sha256"],
            },
            "files": files_index,
        }
        manifest["manifest_sha256"] = sha256_canonical(manifest)
        _write_json_lf(manifest_path, manifest)

    return summary


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument(
        "--live-npu",
        action="store_true",
        help=(
            "Execute live frozen Nanbeige/Nanbeige4.2-3B-Q4_1-NPU (n_loops=2) forward passes "
            "on AMD Ryzen AI XDNA2 NPU across the 96 non-N3 plays (480 probes), then score."
        ),
    )
    mode_group.add_argument(
        "--replay-only",
        action="store_true",
        help="Run 100%% deterministic CPU-only evaluation from frozen npu_prospective_telemetry.jsonl.",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="With --live-npu, resume from an existing incremental npu_prospective_telemetry.jsonl checkpoint.",
    )
    parser.add_argument(
        "--model-dir",
        type=Path,
        default=None,
        help="Path to Nanbeige 4.2-3B NPU checkpoint (defaults to $NPU_DELI_MODELS_DIR in --live-npu mode).",
    )
    parser.add_argument("--out", type=Path, default=RECEIPTS_DIR)
    parser.add_argument("--lease-manifest", type=Path, default=DEFAULT_LEASE_PATH)
    parser.add_argument("--bootstrap-resamples", type=int, default=2048)
    args = parser.parse_args(argv)

    if args.resume and not args.live_npu:
        raise SystemExit("--resume may only be combined with --live-npu")

    # Always verify cohort files & exclusive lease manifest first
    quads, cohort_manifest, quads_sha, cohort_manifest_sha = load_and_verify_prospective_cohort()
    lease_manifest = verify_exclusive_lease_manifest(
        args.lease_manifest,
        expected_quads_sha=quads_sha,
        expected_cohort_manifest_sha=cohort_manifest_sha,
    )

    tel_path = args.out / "npu_prospective_telemetry.jsonl"
    if args.live_npu:
        model_dir = _resolve_model_dir(args.model_dir)
        tel_rows, hw_receipt = collect_npu_telemetry_for_prospective_quads(
            quads,
            model_dir=model_dir,
            out_jsonl=tel_path,
            lease_manifest=lease_manifest,
            resume=args.resume,
        )
        _write_json_lf(args.out / "npu_hardware_receipt.json", hw_receipt)
    else:
        replay_tel_path = (
            tel_path
            if tel_path.is_file()
            else RECEIPTS_DIR / "npu_prospective_telemetry.jsonl"
        )
        if not replay_tel_path.is_file():
            raise SystemExit(
                f"Missing frozen telemetry JSONL for --replay-only: {tel_path.name}"
            )
        tel_rows = [
            json.loads(ln)
            for ln in _read_lf_bytes(replay_tel_path).decode("utf-8").splitlines()
            if ln.strip()
        ]
        if len(tel_rows) != EXPECTED_NON_N3_PLAYS:
            raise SystemExit(
                f"Expected {EXPECTED_NON_N3_PLAYS} non-N3 telemetry records in {tel_path.name}, "
                f"found {len(tel_rows)}"
            )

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
                "triggered_falsifiers": summary["governance_verdict"]["triggered_falsifiers"],
                "total_bundles_validated_canonical": summary[
                    "certificate_and_reference_audit_128_plays"
                ]["total_bundles_validated_canonical"],
                "overall_32_quads": {
                    arm: {
                        "exact": summary["overall_32_quads_by_arm"][arm]["play_exact_count"],
                        "joint": summary["overall_32_quads_by_arm"][arm]["joint_count"],
                        "rew_inv": summary["overall_32_quads_by_arm"][arm]["rewrite_invariance"],
                        "tok": summary["overall_32_quads_by_arm"][arm]["mean_tokens_per_quad"],
                        "npu_s": summary["overall_32_quads_by_arm"][arm][
                            "mean_npu_latency_s_per_quad"
                        ],
                    }
                    for arm in ARMS
                },
                "mam02_deployable_hw_only_admissible": summary[
                    "mam02_deployable_4arms_hw_only_C_hw_only"
                ]["admissible_frontier"],
                "mam02_deployable_canonical_admissible": summary[
                    "mam02_deployable_4arms_canonical_C"
                ]["admissible_frontier"],
                "blc17_sealed_reserve_evaluated": summary["governance_verdict"][
                    "blc17_sealed_reserve_evaluated"
                ],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
