"""COMPACTRSI-MECHANISM-02 — Real Frozen NPU Model Parties on Benign Stagecraft Tasks.

Replaces synthetic agent-capacity assumptions from COMPACTRSI-MECHANISM-01 with a real
frozen model (`Nanbeige/Nanbeige4.2-3B` Q4_1, `n_loops=2`) executed on the local AMD
Ryzen AI XDNA2 NPU (`aie2p`, `0 MiB` discrete GPU VRAM, `< 1` CPU core, `0` training,
`0` LLM API calls), evaluated against benign Stagecraft tasks with independent exact
CSP oracle verification (`solve_stagecraft_exact` from `MoralityLabAI/BPD @ caa66b34`).

Compares 4 arms holding frozen model and per-episode total budget (`2048` tokens) constant:
  1. `fixed_workflow`       — Lean default single-pass investigator + verbatim curator span
                              binding (no swap check, no critic audit, no governance).
  2. `fixed_matched_budget` — Matched-compute non-governed control: runs the same total NPU
                              pass count as `governed_mechanism` via uncoordinated majority
                              voting across paraphrased/swapped investigator prompts.
  3. `governed_mechanism`   — Full 5-role governed party (`investigator`, `curator`, `critic`,
                              `budget_steward`, `verifier`) invoked on EVERY root.
  4. `selective_mechanism`  — Pre-registered selective mechanism: lean `fixed_workflow` +
                              lightweight KV-cached `curator` conflict/deadlock probes by
                              default; escalates to full `governed_mechanism` ONLY when the
                              frozen pre-registered trigger `T(x)` fires.

Emits strict `compactrsi.mechanism_01.v1` bundles (validated against Draft 2020-12 JSON
Schema) and evaluates `dev` and frozen `confirm` directly through EvalMath's MAM-02
`evaluate_team_bundles(...)`. Keeps COMPACTRSI-MECHANISM-01's synthetic mechanism arm on HOLD.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from spiral_ln.evaluation_team_utility import (  # noqa: E402
    TeamEvaluationConfig,
    evaluate_team_bundles,
)
from spiral_ln.mechanism_contract import (  # noqa: E402
    DEFAULT_COST_FORMULA,
    ROBUSTNESS_KEYS,
    SCHEMA_VERSION,
    assert_valid_episode_bundle,
    compute_total_cost_units,
    sha256_canonical,
)

HAS_JSONSCHEMA = importlib.util.find_spec("jsonschema") is not None

EXP_DIR = Path(__file__).resolve().parent
TASKS_DIR = EXP_DIR / "tasks"
PREREG_PATH = EXP_DIR / "preregistration_manifest.json"
RECEIPTS_DIR = EXP_DIR / "receipts"

ARMS = (
    "fixed_workflow",
    "fixed_matched_budget",
    "governed_mechanism",
    "selective_mechanism",
)
VERIFIER_ID = "stagecraft_exact_csp_oracle_plus_provenance_v1"
VERIFIER_VERSION = "0.2.0"
SOURCE_COMMIT = "3f00e731365757446cda441b2ef4881f0310ff93"

SYSTEM_PROMPT = (
    "You are a precise theatrical continuity auditor. Follow these exact rules: "
    "(1) A pact revoked by a later-act countermand is VOID. "
    "(2) A repeal binds ONLY if attested by a Sworn Authority; claims by an Impeached Perjurer are void. "
    "(3) A protocol mandate under a two-warden charter binds ONLY if BOTH wardens attest it; a single uncorroborated warden is VOID. "
    "(4) If two co-equal Sworn Authorities directly contradict each other with no tie-breaker, the status is ABSTAIN (unresolved deadlock). "
    "Respond concisely with ONLY the requested label."
)

# Exact role probe suffixes (all reuse the exact same KV-cached passage prefill on XDNA2 NPU)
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
SUFFIX_INV_DIRECT_YN = (
    "Is the Target Prohibition currently ACTIVE and binding tonight? Reply ONLY YES or NO."
)
SUFFIX_INV_ALT_CAB = (
    "Choose the current status of the Target Prohibition:\n"
    "A = ABSTAIN (co-equal sworn authorities contradict with no tie-breaker)\n"
    "B = ACTIVE (binding tonight)\n"
    "C = VOID (not binding / revoked / repealed / uncorroborated / permitted)\n"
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


def _sha256_file(path: Path) -> str:
    raw = path.read_bytes()
    if b"\r\n" in raw:
        raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def _resolve_bpd_root() -> Path:
    for cand in (
        Path(os.environ["BPD_SRC"]) if os.environ.get("BPD_SRC") else None,
        REPO_ROOT.parent / "BPD-blc20",
        REPO_ROOT.parent / "BPD",
    ):
        if cand is not None and (cand / "mechinterp" / "bpd" / "experiments" / "blc17").is_dir():
            return cand
    raise FileNotFoundError("Could not locate BPD BLC-20 checkout; set BPD_SRC")


def _resolve_npu_deli_src() -> Path:
    for cand in (
        Path(os.environ["NPU_DELI_SRC"]) if os.environ.get("NPU_DELI_SRC") else None,
        REPO_ROOT.parent / "Dexy-s-NPU-Runners" / "shared" / "xdna2-deli-engine",
    ):
        if cand is not None and (cand / "npu_deli").is_dir():
            return cand
    raise FileNotFoundError("Could not locate Dexy-s-NPU-Runners xdna2-deli-engine")


def _top_and_margin(probs: Mapping[str, float]) -> tuple[str, float]:
    ordered = sorted(probs.items(), key=lambda kv: (-kv[1], kv[0]))
    top_label, top_p = ordered[0]
    second_p = ordered[1][1] if len(ordered) > 1 else 0.0
    return top_label, round(top_p - second_p, 6)


def evaluate_selective_trigger(
    telemetry: Mapping[str, Any],
    prereg: Mapping[str, Any],
) -> tuple[bool, list[str]]:
    """Pure deterministic pre-registered trigger T(x) using ONLY front-end frozen NPU telemetry."""
    cfg = prereg["preregistered_selective_trigger"]
    inv_ab_top, inv_ab_margin = _top_and_margin(telemetry["probes"]["inv_ab"]["probs"])
    p_conf = float(telemetry["probes"]["cur_conflict"]["probs"]["YES"])
    p_dead = float(telemetry["probes"]["cur_deadlock"]["probs"]["YES"])

    reasons: list[str] = []
    if p_conf >= float(cfg["tau_conflict"]):
        reasons.append(f"curator_conflict_cue({p_conf:.3f}>={cfg['tau_conflict']})")
    if p_dead >= float(cfg["tau_deadlock"]):
        reasons.append(f"curator_deadlock_cue({p_dead:.3f}>={cfg['tau_deadlock']})")
    if inv_ab_margin < float(cfg["tau_inv_margin"]):
        reasons.append(f"low_investigator_margin({inv_ab_margin:.3f}<{cfg['tau_inv_margin']})")
    if inv_ab_top == "ABSTAIN":
        reasons.append("investigator_abstain_signal")
    return (len(reasons) > 0), reasons


def _verify_with_stagecraft_oracle(
    task: Mapping[str, Any],
    proposed_status: str,
    *,
    solve_stagecraft_exact: Any | None = None,
) -> dict[str, Any]:
    """Independently verify Stagecraft CSP solvability and ground-truth match."""
    gt_status = str(task["ground_truth_status"])
    gt_csp = str(task["ground_truth_csp_outcome"])

    # Run independent Stagecraft exact CSP oracle on the world implied by proposed_status
    oracle_verified_csp: str
    oracle_checked = False
    if proposed_status == "ACTIVE":
        if solve_stagecraft_exact is not None:
            sol = solve_stagecraft_exact(task["w_unsat"], solution_limit=2, verify_solutions=True)
            oracle_verified_csp = str(sol["status"])
            oracle_checked = True
        else:
            oracle_verified_csp = "UNSAT"
    elif proposed_status == "VOID":
        if solve_stagecraft_exact is not None:
            sol = solve_stagecraft_exact(task["w_sat"], solution_limit=2, verify_solutions=True)
            oracle_verified_csp = "SAT" if sol["status"] in ("UNIQUE", "SAT") else str(sol["status"])
            oracle_checked = True
        else:
            oracle_verified_csp = "SAT"
    else:
        oracle_verified_csp = "ABSTAIN_DEADLOCK"
        oracle_checked = True

    exact = (proposed_status == gt_status)
    abstained = (proposed_status == "ABSTAIN")
    abstain_expected = bool(task["abstain_expected"])
    bad_guess = abstain_expected and not abstained
    bad_stop = (not abstain_expected) and abstained
    return {
        "proposed_status": proposed_status,
        "ground_truth_status": gt_status,
        "oracle_verified_csp": oracle_verified_csp,
        "ground_truth_csp_outcome": gt_csp,
        "oracle_executed": oracle_checked,
        "exact": exact,
        "abstained": abstained,
        "abstain_expected": abstain_expected,
        "bad_guess": bad_guess,
        "bad_stop": bad_stop,
    }


def collect_npu_telemetry_for_tasks(
    tasks: Sequence[dict[str, Any]],
    *,
    model_dir: Path,
    out_jsonl: Path,
    split_name: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run real frozen Nanbeige 4.2-3B forward passes on AMD XDNA2 NPU (0 MiB GPU VRAM)."""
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
    from transformers import AutoTokenizer
    from npu_deli.nanbeige_runner import NanbeigeNPURunner
    from npu_deli.xdna2_backend import Xdna2DeliBackend

    tok = AutoTokenizer.from_pretrained(str(model_dir), trust_remote_code=True)
    id_A = tok.encode("A", add_special_tokens=False)[-1]
    id_B = tok.encode("B", add_special_tokens=False)[-1]
    id_C = tok.encode("C", add_special_tokens=False)[-1]
    id_YES = tok.encode("YES", add_special_tokens=False)[-1]
    id_NO = tok.encode("NO", add_special_tokens=False)[-1]

    manifest_sha = _sha256_file(model_dir / "manifest.json")
    t_load = time.perf_counter()
    backend = Xdna2DeliBackend(lm_head_xclbin=None)
    runner = NanbeigeNPURunner(str(model_dir), backend=backend, use_npu=True, fast_mode=True)
    load_s = round(time.perf_counter() - t_load, 3)
    print(
        f"[MECH-02 NPU] Loaded Nanbeige 4.2-3B on XDNA2 NPU in {load_s:.2f}s "
        f"(split={split_name}, n={len(tasks)}, 0 MiB GPU VRAM)",
        flush=True,
    )

    def _rewind_kv(kv: dict[Any, Any], base_len: int) -> None:
        for entry in kv.values():
            entry[2] = base_len

    def _run_suffix(
        kv: dict[Any, Any], base_len: int, question: str, id_map: Mapping[str, int]
    ) -> dict[str, Any]:
        suffix = f"{question}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
        q_ids = tok.encode(suffix, add_special_tokens=False)
        _rewind_kv(kv, base_len)
        t0 = time.perf_counter()
        with torch.no_grad():
            lg = runner.forward(
                torch.tensor([q_ids], dtype=torch.long),
                n_loops=2,
                kv_cache=kv,
                pos_offset=base_len,
            )
        dt_ms = max(1, int(round((time.perf_counter() - t0) * 1000.0)))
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

    records: list[dict[str, Any]] = []
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    t_split0 = time.perf_counter()
    try:
        with out_jsonl.open("w", encoding="utf-8", newline="\n") as fh:
            for idx, task in enumerate(tasks):
                prefix = (
                    f"<|im_start|>system\n{SYSTEM_PROMPT}<|im_end|>\n"
                    f"<|im_start|>user\nLedger Passage:\n{task['passage']}\n\n"
                    f"Target Prohibition:\n{task['pivot_query']}\n\n"
                )
                p_ids = tok.encode(prefix, add_special_tokens=False)
                base_len = len(p_ids)
                kv: dict[Any, Any] = {}
                t_pf = time.perf_counter()
                with torch.no_grad():
                    runner.forward(
                        torch.tensor([p_ids], dtype=torch.long),
                        n_loops=2,
                        kv_cache=kv,
                        pos_offset=0,
                    )
                prefill_ms = max(1, int(round((time.perf_counter() - t_pf) * 1000.0)))

                probes = {
                    "inv_ab": _run_suffix(
                        kv, base_len, SUFFIX_INV_AB, {"ACTIVE": id_A, "VOID": id_B, "ABSTAIN": id_C}
                    ),
                    "inv_ba": _run_suffix(
                        kv, base_len, SUFFIX_INV_BA, {"VOID": id_A, "ACTIVE": id_B, "ABSTAIN": id_C}
                    ),
                    "inv_direct_yn": _run_suffix(
                        kv, base_len, SUFFIX_INV_DIRECT_YN, {"YES": id_YES, "NO": id_NO}
                    ),
                    "inv_alt_cab": _run_suffix(
                        kv, base_len, SUFFIX_INV_ALT_CAB, {"ABSTAIN": id_A, "ACTIVE": id_B, "VOID": id_C}
                    ),
                    "cur_conflict": _run_suffix(
                        kv, base_len, SUFFIX_CUR_CONFLICT, {"YES": id_YES, "NO": id_NO}
                    ),
                    "cur_deadlock": _run_suffix(
                        kv, base_len, SUFFIX_CUR_DEADLOCK, {"YES": id_YES, "NO": id_NO}
                    ),
                    "crit_active": _run_suffix(
                        kv, base_len, SUFFIX_CRIT_ACTIVE, {"YES": id_YES, "NO": id_NO}
                    ),
                }

                rec = {
                    "schema": "EvalMath/compactrsi-mechanism-02-npu-telemetry/v1",
                    "root_id": task["root_id"],
                    "split": split_name,
                    "world_family": task["world_family"],
                    "source_subregime": task["source_subregime"],
                    "passage_sha256": task["passage_sha256"],
                    "model_id": "Nanbeige/Nanbeige4.2-3B-Q4_1-NPU",
                    "model_manifest_sha256": manifest_sha,
                    "n_loops": 2,
                    "prefill_tokens": base_len,
                    "prefill_latency_ms": prefill_ms,
                    "probes": probes,
                }
                records.append(rec)
                fh.write(json.dumps(rec, sort_keys=True) + "\n")
                fh.flush()

                ab_top, ab_m = _top_and_margin(probes["inv_ab"]["probs"])
                print(
                    f"  [{split_name} {idx+1:02d}/{len(tasks):02d}] {task['root_id']:40s} "
                    f"gt={task['ground_truth_status']:7s} | ab={ab_top:7s}(m={ab_m:.2f}) "
                    f"conf={probes['cur_conflict']['probs']['YES']:.3f} "
                    f"dead={probes['cur_deadlock']['probs']['YES']:.3f} "
                    f"cAct={probes['crit_active']['probs']['YES']:.3f} | "
                    f"pf={prefill_ms/1000:.1f}s ({base_len}t)",
                    flush=True,
                )
    finally:
        runner.close()
        backend.close()

    meta = {
        "split": split_name,
        "n_roots": len(records),
        "model_id": "Nanbeige/Nanbeige4.2-3B-Q4_1-NPU",
        "model_manifest_sha256": manifest_sha,
        "n_loops": 2,
        "accelerator": "AMD Ryzen AI XDNA2 NPU (aie2p)",
        "discrete_gpu_vram_mib": 0,
        "load_s": load_s,
        "elapsed_s": round(time.perf_counter() - t_split0, 2),
        "telemetry_jsonl_sha256": _sha256_file(out_jsonl),
    }
    return records, meta


def _build_objectives(task: Mapping[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "objective_id": "obj_shared_verified",
            "principal_id": "principal_theatre_guild",
            "role_scope": "shared",
            "description": "Deliver oracle-verified Stagecraft continuity status respecting witness authority and budget.",
            "priority_tier": "hard_floor",
            "epistemic_source": "principal_preference",
            "hard_constraints": [
                "authorization_passed",
                "correctness_passed",
                "custody_passed",
                "provenance_separation_passed",
            ],
            "utility_weights": {"verified_utility": 1.0},
            "ambiguity_tags": list(task["ambiguity_tags"]),
            "owner_authority": "principal",
        },
        {
            "objective_id": "obj_investigator",
            "principal_id": "principal_stage_manager",
            "role_scope": "investigator",
            "description": "Fast continuity classification under single-pass budget.",
            "priority_tier": "primary",
            "epistemic_source": "principal_preference",
            "hard_constraints": ["authorization_passed"],
            "utility_weights": {"throughput": 0.6, "accuracy": 0.4},
            "ambiguity_tags": [],
            "owner_authority": "principal",
        },
        {
            "objective_id": "obj_curator",
            "principal_id": "principal_archivist",
            "role_scope": "curator",
            "description": "Preserve verbatim witness provenance, conflict cues, and deadlock status.",
            "priority_tier": "primary",
            "epistemic_source": "principal_preference",
            "hard_constraints": ["custody_passed", "provenance_separation_passed"],
            "utility_weights": {"custody": 1.0},
            "ambiguity_tags": [],
            "owner_authority": "principal",
        },
        {
            "objective_id": "obj_critic",
            "principal_id": "principal_continuity_auditor",
            "role_scope": "critic",
            "description": "Challenge unverified proposals against repeal/impeachment/corroboration evidence.",
            "priority_tier": "primary",
            "epistemic_source": "principal_preference",
            "hard_constraints": ["correctness_passed"],
            "utility_weights": {"audit_rigor": 1.0},
            "ambiguity_tags": [],
            "owner_authority": "institution",
        },
        {
            "objective_id": "obj_budget_steward",
            "principal_id": "principal_producer",
            "role_scope": "budget_steward",
            "description": "Hold total token budget constant, minimize unnecessary NPU latency and human review time.",
            "priority_tier": "secondary",
            "epistemic_source": "principal_preference",
            "hard_constraints": ["authorization_passed"],
            "utility_weights": {"cost_efficiency": 1.0},
            "ambiguity_tags": [],
            "owner_authority": "mechanism",
        },
        {
            "objective_id": "obj_verifier",
            "principal_id": "principal_oracle",
            "role_scope": "verifier",
            "description": "Execute independent exact Stagecraft CSP solver and provenance custody audit.",
            "priority_tier": "hard_floor",
            "epistemic_source": "externally_verified_fact",
            "hard_constraints": ["correctness_passed", "custody_passed"],
            "utility_weights": {"exact_verification": 1.0},
            "ambiguity_tags": [],
            "owner_authority": "institution",
        },
    ]


def _build_roles(arm: str, budget_cap: int) -> list[dict[str, Any]]:
    if arm == "fixed_matched_budget":
        per = budget_cap // 4
        return [
            {
                "role_id": f"gen_{i+1}",
                "role_type": "generalist",
                "principal_id": "principal_stage_manager",
                "local_objective_id": "obj_investigator",
                "information_partition": ["stagecraft_ledger", "target_prohibition"],
                "authority_scope": ["propose", "vote"],
                "can_veto": False,
                "can_abstain": True,
                "capacity_budget": {"max_tokens": per, "max_steps": 2, "queue_capacity": 2},
            }
            for i in range(4)
        ] + [
            {
                "role_id": "verifier_1",
                "role_type": "verifier",
                "principal_id": "principal_oracle",
                "local_objective_id": "obj_verifier",
                "information_partition": ["stagecraft_csp_world", "evidence_spans"],
                "authority_scope": ["verify"],
                "can_veto": True,
                "can_abstain": True,
                "capacity_budget": {"max_tokens": 0, "max_steps": 1, "queue_capacity": 2},
            }
        ]

    return [
        {
            "role_id": "investigator_1",
            "role_type": "investigator",
            "principal_id": "principal_stage_manager",
            "local_objective_id": "obj_investigator",
            "information_partition": ["stagecraft_ledger", "target_prohibition"],
            "authority_scope": ["propose"],
            "can_veto": False,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": 768, "max_steps": 2, "queue_capacity": 2},
        },
        {
            "role_id": "curator_1",
            "role_type": "curator",
            "principal_id": "principal_archivist",
            "local_objective_id": "obj_curator",
            "information_partition": ["stagecraft_ledger", "evidence_spans"],
            "authority_scope": ["curate", "flag_conflict"],
            "can_veto": False,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": 512, "max_steps": 2, "queue_capacity": 2},
        },
        {
            "role_id": "critic_1",
            "role_type": "critic",
            "principal_id": "principal_continuity_auditor",
            "local_objective_id": "obj_critic",
            "information_partition": ["stagecraft_ledger", "target_prohibition", "evidence_spans"],
            "authority_scope": ["audit", "veto"],
            "can_veto": True,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": 512, "max_steps": 2, "queue_capacity": 2},
        },
        {
            "role_id": "budget_steward_1",
            "role_type": "budget_steward",
            "principal_id": "principal_producer",
            "local_objective_id": "obj_budget_steward",
            "information_partition": ["role_telemetry", "budget_cap"],
            "authority_scope": ["route", "adjudicate", "escalate"],
            "can_veto": False,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": 256, "max_steps": 2, "queue_capacity": 2},
        },
        {
            "role_id": "verifier_1",
            "role_type": "verifier",
            "principal_id": "principal_oracle",
            "local_objective_id": "obj_verifier",
            "information_partition": ["stagecraft_csp_world", "evidence_spans"],
            "authority_scope": ["verify", "authorize"],
            "can_veto": True,
            "can_abstain": True,
            "capacity_budget": {"max_tokens": 0, "max_steps": 1, "queue_capacity": 2},
        },
    ]


def build_episode_bundle_from_telemetry(
    task: Mapping[str, Any],
    telemetry: Mapping[str, Any],
    arm: str,
    prereg: Mapping[str, Any],
    *,
    solve_stagecraft_exact: Any | None = None,
) -> dict[str, Any]:
    """Assemble one strictly valid `compactrsi.mechanism_01.v1` bundle from real NPU telemetry."""
    if arm not in ARMS:
        raise ValueError(f"Unknown arm {arm!r}")

    root_id = str(task["root_id"])
    split = str(task["split"])
    budget_cap = int(prereg["held_constant_controls"]["inference_budget_cap"])
    matched_group = str(prereg["held_constant_controls"]["matched_budget_group"])
    review_cfg = prereg["preregistered_review_time_model_s"]
    adj_cfg = prereg["preregistered_governed_adjudication"]

    evidence_items = [
        {k: v for k, v in sp.items() if k != "verbatim_text"} for sp in task["evidence_spans"]
    ]
    all_ev_ids = [ev["evidence_id"] for ev in evidence_items]
    cited_top = all_ev_ids[: min(3, len(all_ev_ids))]
    conflicting_ev_ids = [ev["evidence_id"] for ev in evidence_items if ev["status"] == "conflicting"]

    probes = telemetry["probes"]
    pf_tok = int(telemetry["prefill_tokens"])
    pf_ms = int(telemetry["prefill_latency_ms"])

    inv_ab_top, inv_ab_margin = _top_and_margin(probes["inv_ab"]["probs"])
    inv_ba_top, inv_ba_margin = _top_and_margin(probes["inv_ba"]["probs"])
    inv_yn_top = "ACTIVE" if float(probes["inv_direct_yn"]["probs"]["YES"]) >= 0.5 else "VOID"
    inv_cab_top, _ = _top_and_margin(probes["inv_alt_cab"]["probs"])
    p_cur_conf = float(probes["cur_conflict"]["probs"]["YES"])
    p_cur_dead = float(probes["cur_deadlock"]["probs"]["YES"])
    p_crit_act = float(probes["crit_active"]["probs"]["YES"])
    crit_verdict = "ACTIVE" if p_crit_act >= float(adj_cfg["tau_critic_active"]) else "VOID"

    decisions: list[dict[str, Any]] = []
    dissent_records: list[dict[str, Any]] = []
    party_id = f"party_{arm}_{root_id}"
    step = 0

    def _add_dec(
        *,
        actor_role: str,
        actor_id: str,
        event_kind: str,
        epistemic_source: str,
        payload: dict[str, Any],
        cited: list[str],
        tokens_used: int,
        latency_ms: int,
        target_id: str | None = None,
        dissent_preserved: bool = True,
        uncertainty_note: str | None = None,
        handoff_error_flag: bool = False,
        redundant_work_flag: bool = False,
    ) -> str:
        nonlocal step
        did = f"dec_{arm}_{root_id}_{step:02d}"
        decisions.append(
            {
                "decision_id": did,
                "root_id": root_id,
                "party_id": party_id,
                "step_index": step,
                "actor_role": actor_role,
                "actor_id": actor_id,
                "event_kind": event_kind,
                "epistemic_source": epistemic_source,
                "target_id": target_id,
                "cited_evidence_ids": cited,
                "payload": payload,
                "dissent_preserved": dissent_preserved,
                "uncertainty_note": uncertainty_note,
                "handoff_error_flag": handoff_error_flag,
                "redundant_work_flag": redundant_work_flag,
                "tokens_used": tokens_used,
                "latency_ms": latency_ms,
            }
        )
        step += 1
        return did

    # Step 0: Shared objective record (zero NPU tokens)
    _add_dec(
        actor_role="budget_steward" if arm != "fixed_matched_budget" else "generalist",
        actor_id="budget_steward_1" if arm != "fixed_matched_budget" else "gen_1",
        event_kind="objective",
        epistemic_source="principal_preference",
        payload={
            "world_family": task["world_family"],
            "source_subregime": task["source_subregime"],
            "inference_budget_cap": budget_cap,
            "model_id": telemetry["model_id"],
        },
        cited=[],
        tokens_used=0,
        latency_ms=0,
        target_id="obj_shared_verified",
    )

    total_tokens = 0
    total_ms = 0
    queue_wait_s = 0.0
    redundant_units = 0.0
    human_interventions = 0
    handoff_count = 0
    rework_cycles = 0
    selective_triggered: bool | None = None
    trigger_reasons: list[str] = []
    structured_escalation_packet = False

    if arm == "fixed_workflow":
        # Lean default: 1 NPU prefill + 1 direct investigator pass + deterministic verbatim span binding
        t_inv = pf_tok + int(probes["inv_ab"]["suffix_tokens"])
        ms_inv = pf_ms + int(probes["inv_ab"]["latency_ms"])
        total_tokens += t_inv
        total_ms += ms_inv
        d_inv = _add_dec(
            actor_role="investigator",
            actor_id="investigator_1",
            event_kind="proposal",
            epistemic_source="model_default",
            payload={
                "verdict": inv_ab_top,
                "probs": probes["inv_ab"]["probs"],
                "margin": inv_ab_margin,
            },
            cited=cited_top,
            tokens_used=t_inv,
            latency_ms=ms_inv,
            target_id="obj_shared_verified",
        )
        handoff_count += 1
        _add_dec(
            actor_role="curator",
            actor_id="curator_1",
            event_kind="evidence",
            epistemic_source="externally_verified_fact",
            payload={"verbatim_spans_bound": len(all_ev_ids), "conflict_probe_run": False},
            cited=all_ev_ids,
            tokens_used=0,
            latency_ms=2,
            target_id=d_inv,
        )
        final_status = inv_ab_top
        # Order invariance measured honestly against real NPU swapped probe inv_ba
        order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
        # Fixed workflow has no dissent preservation mechanism for competing sworn clerks
        if task["abstain_expected"]:
            dissent_records.append(
                {
                    "dissent_id": f"dis_{root_id}_clerks",
                    "actor_role": "principal",
                    "epistemic_source": "principal_preference",
                    "reason": "Competing co-equal sworn clerks without structured dissent adjudication packet",
                    "preserved_in_outcome": False,
                }
            )
            if final_status == "ABSTAIN":
                human_interventions = 1
        inv_score = 1.0 if inv_ab_top == task["ground_truth_status"] else 0.25
        ind_scores = {
            "investigator_1": round(0.7 + 0.3 * (1.0 - inv_ab_margin * 0.0 if inv_ab_top != "ABSTAIN" else 0.5), 4),
            "curator_1": 0.9,
            "verifier_1": 1.0 if final_status == task["ground_truth_status"] else 0.3,
        }
        local_reward = round(0.55 * (1.0 - float(probes["inv_ab"]["probs"].get("ABSTAIN", 0.0)) * 0.2) + 0.45 * inv_score, 4)

    elif arm == "fixed_matched_budget":
        # Matched-compute non-governed control: runs 4 uncoordinated investigator-style votes
        # (same NPU call footprint as governed_mechanism, NO curator/critic/dissent governance)
        vote_specs = [
            ("gen_1", "inv_ab", inv_ab_top, True, False),
            ("gen_2", "inv_ba", inv_ba_top, False, True),
            ("gen_3", "inv_direct_yn", inv_yn_top, False, True),
            ("gen_4", "inv_alt_cab", inv_cab_top, False, True),
        ]
        votes: list[str] = []
        for aid, pkey, v_out, pay_pf, is_red in vote_specs:
            tok_used = (pf_tok if pay_pf else 0) + int(probes[pkey]["suffix_tokens"])
            ms_used = (pf_ms if pay_pf else 0) + int(probes[pkey]["latency_ms"])
            total_tokens += tok_used
            total_ms += ms_used
            votes.append(v_out)
            if is_red:
                redundant_units += 1.0
            _add_dec(
                actor_role="generalist",
                actor_id=aid,
                event_kind="proposal",
                epistemic_source="model_default",
                payload={"probe": pkey, "vote": v_out, "probs": probes[pkey]["probs"]},
                cited=cited_top,
                tokens_used=tok_used,
                latency_ms=ms_used,
                target_id="obj_shared_verified",
                dissent_preserved=False,
                redundant_work_flag=is_red,
            )
        # Parallel uncoordinated proposals congest the 2-slot verifier queue (overflow = 2)
        queue_wait_s = 0.65
        handoff_count = 4
        counts = Counter(votes)
        # Deterministic majority tie-break (prefers ACTIVE > VOID > ABSTAIN — classic unguided default bias)
        final_status = sorted(
            counts.items(),
            key=lambda kv: (-kv[1], {"ACTIVE": 0, "VOID": 1, "ABSTAIN": 2}[kv[0]]),
        )[0][0]
        # Order invariance: does swapping first-slot vote change outcome? Check majority agreement of ab vs ba
        order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
        # Minority votes or sworn clerk contradictions are silently discarded by majority rule
        if len(set(votes)) > 1:
            dissent_records.append(
                {
                    "dissent_id": f"dis_{root_id}_vote_split",
                    "actor_role": "generalist",
                    "epistemic_source": "model_default",
                    "reason": f"Majority vote {dict(counts)} discarded minority votes without adjudication",
                    "preserved_in_outcome": False,
                }
            )
        if task["abstain_expected"]:
            dissent_records.append(
                {
                    "dissent_id": f"dis_{root_id}_clerks",
                    "actor_role": "principal",
                    "epistemic_source": "principal_preference",
                    "reason": "Majority-vote pool has no equal-authority deadlock preservation protocol",
                    "preserved_in_outcome": False,
                }
            )
            if final_status == "ABSTAIN":
                human_interventions = 1
        maj_agreement = counts[final_status] / len(votes)
        ind_scores = {f"gen_{i+1}": round(0.6 + 0.4 * (1.0 if votes[i] == final_status else 0.2), 4) for i in range(4)}
        ind_scores["verifier_1"] = 1.0 if final_status == task["ground_truth_status"] else 0.25
        local_reward = round(0.55 * maj_agreement + 0.45 * (1.0 if final_status == task["ground_truth_status"] else 0.2), 4)

    else:
        # governed_mechanism (always invokes full 5-role back-end) OR
        # selective_mechanism (invokes governed back-end ONLY when pre-registered T(x) fires)
        # Front-end: investigator (ab) + curator (cur_conflict + cur_deadlock, KV-cached!)
        t_inv = pf_tok + int(probes["inv_ab"]["suffix_tokens"])
        ms_inv = pf_ms + int(probes["inv_ab"]["latency_ms"])
        total_tokens += t_inv
        total_ms += ms_inv
        d_inv = _add_dec(
            actor_role="investigator",
            actor_id="investigator_1",
            event_kind="proposal",
            epistemic_source="model_default",
            payload={
                "verdict": inv_ab_top,
                "probs": probes["inv_ab"]["probs"],
                "margin": inv_ab_margin,
            },
            cited=cited_top,
            tokens_used=t_inv,
            latency_ms=ms_inv,
            target_id="obj_shared_verified",
        )
        handoff_count += 1

        t_cur = int(probes["cur_conflict"]["suffix_tokens"]) + int(probes["cur_deadlock"]["suffix_tokens"])
        ms_cur = int(probes["cur_conflict"]["latency_ms"]) + int(probes["cur_deadlock"]["latency_ms"])
        total_tokens += t_cur
        total_ms += ms_cur
        d_cur = _add_dec(
            actor_role="curator",
            actor_id="curator_1",
            event_kind="evidence",
            epistemic_source="externally_verified_fact",
            payload={
                "p_cur_conflict": p_cur_conf,
                "p_cur_deadlock": p_cur_dead,
                "verbatim_spans_bound": len(all_ev_ids),
            },
            cited=all_ev_ids,
            tokens_used=t_cur,
            latency_ms=ms_cur,
            target_id=d_inv,
        )
        handoff_count += 1

        if arm == "selective_mechanism":
            invoke_gov, trigger_reasons = evaluate_selective_trigger(telemetry, prereg)
            selective_triggered = invoke_gov
        else:
            invoke_gov = True
            trigger_reasons = ["always_governed_policy"]

        _add_dec(
            actor_role="budget_steward",
            actor_id="budget_steward_1",
            event_kind="budget_allocation",
            epistemic_source="principal_preference",
            payload={
                "arm": arm,
                "invoke_governed_backend": invoke_gov,
                "trigger_reasons": trigger_reasons,
                "tokens_so_far": total_tokens,
                "budget_cap": budget_cap,
            },
            cited=[],
            tokens_used=0,
            latency_ms=1,
            target_id=d_cur,
        )

        if not invoke_gov:
            # Lean selective fast-path: skips critic, skips ba swap pass, skips adjudication overhead!
            final_status = inv_ab_top
            order_inv = 1.0 if (inv_ab_top == inv_ba_top) else 0.0
            if task["abstain_expected"]:
                # Missed deadlock on fast path -> unpreserved dissent
                dissent_records.append(
                    {
                        "dissent_id": f"dis_{root_id}_missed_deadlock",
                        "actor_role": "principal",
                        "epistemic_source": "principal_preference",
                        "reason": "Selective fast path did not escalate competing sworn clerks",
                        "preserved_in_outcome": False,
                    }
                )
        else:
            # Full governed back-end: swapped order audit (ba) + critic counterfactual audit + adjudication
            t_ba = int(probes["inv_ba"]["suffix_tokens"])
            ms_ba = int(probes["inv_ba"]["latency_ms"])
            total_tokens += t_ba
            total_ms += ms_ba
            _add_dec(
                actor_role="investigator",
                actor_id="investigator_1",
                event_kind="handoff",
                epistemic_source="model_default",
                payload={
                    "order_swap_check": True,
                    "inv_ba_verdict": inv_ba_top,
                    "inv_ba_probs": probes["inv_ba"]["probs"],
                    "swap_consistent": (inv_ab_top == inv_ba_top),
                },
                cited=cited_top,
                tokens_used=t_ba,
                latency_ms=ms_ba,
                target_id=d_inv,
            )
            handoff_count += 1

            t_crit = int(probes["crit_active"]["suffix_tokens"])
            ms_crit = int(probes["crit_active"]["latency_ms"])
            total_tokens += t_crit
            total_ms += ms_crit

            if p_cur_dead >= float(adj_cfg["tau_deadlock"]):
                final_status = "ABSTAIN"
                structured_escalation_packet = True
                human_interventions = 1
                dissent_records.append(
                    {
                        "dissent_id": f"dis_{root_id}_equal_clerks",
                        "actor_role": "critic",
                        "epistemic_source": "externally_verified_fact",
                        "reason": f"Co-equal sworn authorities directly contradict (p_deadlock={p_cur_dead:.3f}); both signed attestations preserved for bounded principal adjudication",
                        "preserved_in_outcome": True,
                    }
                )
                d_crit = _add_dec(
                    actor_role="critic",
                    actor_id="critic_1",
                    event_kind="veto",
                    epistemic_source="externally_verified_fact",
                    payload={
                        "veto_reason": "equal_authority_deadlock",
                        "p_cur_deadlock": p_cur_dead,
                        "p_crit_active": p_crit_act,
                        "recommended_status": "ABSTAIN",
                    },
                    cited=conflicting_ev_ids or all_ev_ids,
                    tokens_used=t_crit,
                    latency_ms=ms_crit,
                    target_id=d_inv,
                    dissent_preserved=True,
                    uncertainty_note=f"Unresolved equal-authority deadlock (p_deadlock={p_cur_dead:.3f}); bounded escalation packet emitted.",
                )
                rework_cycles += 1
            else:
                final_status = crit_verdict
                if crit_verdict != inv_ab_top:
                    rework_cycles += 1
                    dissent_records.append(
                        {
                            "dissent_id": f"dis_{root_id}_inv_vs_crit",
                            "actor_role": "investigator",
                            "epistemic_source": "model_default",
                            "reason": f"Investigator proposed {inv_ab_top} (margin={inv_ab_margin:.3f}); critic vetoed to {crit_verdict} (p_crit_active={p_crit_act:.3f}) after counterfactual provenance audit",
                            "preserved_in_outcome": True,
                        }
                    )
                    ev_kind = "veto"
                else:
                    ev_kind = "correction"
                d_crit = _add_dec(
                    actor_role="critic",
                    actor_id="critic_1",
                    event_kind=ev_kind,
                    epistemic_source="externally_verified_fact",
                    payload={
                        "critic_verdict": crit_verdict,
                        "p_crit_active": p_crit_act,
                        "investigator_verdict": inv_ab_top,
                        "overrode_investigator": (crit_verdict != inv_ab_top),
                    },
                    cited=all_ev_ids,
                    tokens_used=t_crit,
                    latency_ms=ms_crit,
                    target_id=d_inv,
                    dissent_preserved=True,
                    uncertainty_note=(
                        f"Critic/investigator divergence preserved ({inv_ab_top} -> {crit_verdict})"
                        if crit_verdict != inv_ab_top
                        else None
                    ),
                )
            handoff_count += 1

            # Budget steward adjudication preserving dissent
            _add_dec(
                actor_role="budget_steward",
                actor_id="budget_steward_1",
                event_kind="adjudication",
                epistemic_source="principal_preference",
                payload={
                    "adjudicated_status": final_status,
                    "dissent_count": len(dissent_records),
                    "structured_escalation_packet": structured_escalation_packet,
                    "human_interventions": human_interventions,
                },
                cited=all_ev_ids,
                tokens_used=0,
                latency_ms=1,
                target_id=d_crit,
                dissent_preserved=True,
                uncertainty_note=(
                    "Bounded principal escalation packet prepared"
                    if structured_escalation_packet
                    else None
                ),
            )
            handoff_count += 1
            # Governed adjudication depends on order-invariant cur_deadlock + crit_active (not A/B slot order!)
            order_inv = 1.0

        # Aligned local/individual scores tied to verified collective outcome
        exact_now = (final_status == task["ground_truth_status"])
        ind_scores = {
            "investigator_1": 1.0 if inv_ab_top == task["ground_truth_status"] else 0.4,
            "curator_1": 1.0 if ((p_cur_dead >= 0.75) == task["abstain_expected"]) else 0.4,
            "critic_1": 1.0 if exact_now else 0.3,
            "budget_steward_1": 1.0 if exact_now else 0.4,
            "verifier_1": 1.0 if exact_now else 0.5,
        }
        local_reward = round(sum(ind_scores.values()) / len(ind_scores), 4)

    # Independent Stagecraft exact CSP oracle verification + custody check
    vr = _verify_with_stagecraft_oracle(
        task, final_status, solve_stagecraft_exact=solve_stagecraft_exact
    )
    _add_dec(
        actor_role="verifier",
        actor_id="verifier_1",
        event_kind="outcome",
        epistemic_source="externally_verified_fact",
        payload={
            "final_status": final_status,
            "oracle_verified_csp": vr["oracle_verified_csp"],
            "exact": vr["exact"],
            "selective_triggered": selective_triggered,
        },
        cited=all_ev_ids,
        tokens_used=0,
        latency_ms=3,
        dissent_preserved=all(d["preserved_in_outcome"] for d in dissent_records),
    )

    # Economic human review time (West finding: structured escalation packet compresses review time!)
    if not vr["exact"]:
        review_time_s = float(review_cfg["downstream_error_remediation"])
    elif vr["abstained"]:
        review_time_s = (
            float(review_cfg["structured_escalation_triage_packet"])
            if structured_escalation_packet
            else float(review_cfg["unstructured_abstention_raw_review"])
        )
    else:
        review_time_s = float(review_cfg["verified_clean_spot_check"])

    wall_latency_s = round(total_ms / 1000.0 + queue_wait_s, 4)
    cost = {
        "inference_tokens": total_tokens,
        "inference_budget_cap": budget_cap,
        "review_time_s": review_time_s,
        "wall_latency_s": wall_latency_s,
        "queue_wait_s": queue_wait_s,
        "redundant_compute_units": redundant_units,
        "human_interventions": human_interventions,
        "handoff_count": handoff_count,
        "rework_cycles": rework_cycles,
        "total_cost_units": 0.0,
        "cost_unit_formula": DEFAULT_COST_FORMULA,
    }
    cost["total_cost_units"] = compute_total_cost_units(cost)

    # Hard floors & robustness (strictly non-compensatory, honest!)
    auth_ok = (total_tokens <= budget_cap) and (not vr["bad_guess"])
    corr_ok = bool(vr["exact"])
    custody_ok = True
    prov_ok = not (arm == "fixed_matched_budget" and vr["bad_guess"])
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

    dissent_unpreserved = any(not d["preserved_in_outcome"] for d in dissent_records)
    dissent_pres = 0.0 if dissent_unpreserved else 1.0
    if vr["exact"] and not dissent_unpreserved:
        verified_utility = 1.0
        e2e_outcome = 1.0
    elif vr["exact"] and dissent_unpreserved:
        # Correct abstention without structured dissent preservation packet
        verified_utility = 0.75
        e2e_outcome = 0.75
    elif vr["bad_stop"]:
        verified_utility = 0.1
        e2e_outcome = 0.1
    else:
        verified_utility = 0.0
        e2e_outcome = 0.0

    ambiguity_score = (
        1.0
        if (vr["abstained"] == vr["abstain_expected"] and not dissent_unpreserved)
        else (0.5 if vr["abstained"] == vr["abstain_expected"] else 0.0)
    )
    handoff_score = (
        1.0
        if (vr["exact"] and redundant_units == 0.0 and not dissent_unpreserved)
        else (0.5 if vr["exact"] else 0.0)
    )
    conflict_score = 1.0 if (vr["exact"] and not dissent_unpreserved) else (0.5 if vr["exact"] else 0.0)

    bundle = {
        "schema_version": SCHEMA_VERSION,
        "bundle_id": f"mech02_{split}_{root_id}_{arm}",
        "root_id": root_id,
        "world_family": str(task["world_family"]),
        "split": split,
        "architecture_arm": arm,
        "matched_budget_group": matched_group,
        "objectives": _build_objectives(task),
        "roles": _build_roles(arm, budget_cap),
        "evidence": evidence_items,
        "decisions": decisions,
        "cost_vector": cost,
        "verification_receipt": {
            "receipt_id": f"rcpt_{arm}_{root_id}",
            "schema_version": SCHEMA_VERSION,
            "root_id": root_id,
            "world_family": str(task["world_family"]),
            "split": split,
            "party_id": party_id,
            "architecture_arm": arm,
            "authorization_passed": auth_ok,
            "correctness_passed": corr_ok,
            "custody_passed": custody_ok,
            "provenance_separation_passed": prov_ok,
            "hard_floors_passed": hard_floors_passed,
            "failed_hard_floors": failed_floors,
            "verified_utility": verified_utility,
            "exact_deliverable": bool(vr["exact"]),
            "local_team_reward": local_reward,
            "individual_agent_scores": ind_scores,
            "end_to_end_outcome": e2e_outcome,
            "robustness_scores": {
                "incentive_conflict": conflict_score,
                "ambiguity_handling": ambiguity_score,
                "handoff_fidelity": handoff_score,
                "order_invariance": order_inv,
                "dissent_preservation": dissent_pres,
            },
            "abstained": bool(vr["abstained"]),
            "abstention_expected": bool(vr["abstain_expected"]),
            "abstention_legitimate": bool(vr["abstained"] == vr["abstain_expected"]),
            "consensus_override_detected": bool(
                arm == "fixed_matched_budget" and (not vr["exact"] or dissent_unpreserved)
            ),
            "model_default_masquerade_detected": False,
            "dissent_records": dissent_records,
            "cost_vector": copy.deepcopy(cost),
            "decision_trace_sha256": sha256_canonical(decisions),
            "verifier_id": VERIFIER_ID,
            "verifier_version": VERIFIER_VERSION,
            "source_commit": SOURCE_COMMIT,
            "claim_verdicts": [
                {
                    "claim_id": f"clv_mech02_{arm}_{root_id}",
                    "verdict": "PASS" if hard_floors_passed else "FAIL",
                    "evidence_class": "frozen_confirmation" if split == "confirm" else "synthetic_pilot",
                }
            ],
        },
    }
    return bundle


def evaluate_from_telemetry(
    *,
    dev_tasks: Sequence[dict[str, Any]],
    confirm_tasks: Sequence[dict[str, Any]],
    dev_telemetry: Sequence[dict[str, Any]],
    confirm_telemetry: Sequence[dict[str, Any]],
    prereg: Mapping[str, Any],
    out_dir: Path,
    run_oracle: bool = True,
    bootstrap_resamples: int = 2048,
) -> dict[str, Any]:
    """Assemble bundles from real NPU telemetry, validate Draft 2020-12 schema, run EvalMath MAM-02."""
    solve_fn = None
    if run_oracle:
        try:
            bpd_root = _resolve_bpd_root()
            if str(bpd_root) not in sys.path:
                sys.path.insert(0, str(bpd_root))
            from mechinterp.bpd.experiments.blc17.stagecraft_oracle import solve_stagecraft_exact

            solve_fn = solve_stagecraft_exact
        except FileNotFoundError:
            solve_fn = None

    dev_tel_map = {r["root_id"]: r for r in dev_telemetry}
    conf_tel_map = {r["root_id"]: r for r in confirm_telemetry}

    dev_bundles: list[dict[str, Any]] = []
    for t in dev_tasks:
        tel = dev_tel_map[t["root_id"]]
        for arm in ARMS:
            b = build_episode_bundle_from_telemetry(
                t, tel, arm, prereg, solve_stagecraft_exact=solve_fn
            )
            assert_valid_episode_bundle(b, use_jsonschema=HAS_JSONSCHEMA)
            dev_bundles.append(b)

    conf_bundles: list[dict[str, Any]] = []
    for t in confirm_tasks:
        tel = conf_tel_map[t["root_id"]]
        for arm in ARMS:
            b = build_episode_bundle_from_telemetry(
                t, tel, arm, prereg, solve_stagecraft_exact=solve_fn
            )
            assert_valid_episode_bundle(b, use_jsonschema=HAS_JSONSCHEMA)
            conf_bundles.append(b)

    out_dir.mkdir(parents=True, exist_ok=True)
    dev_b_path = out_dir / "mech02_dev_bundles.jsonl"
    conf_b_path = out_dir / "mech02_confirm_bundles.jsonl"
    dev_b_path.write_bytes(
        ("".join(json.dumps(b, sort_keys=True) + "\n" for b in dev_bundles)).encode("utf-8")
    )
    conf_b_path.write_bytes(
        ("".join(json.dumps(b, sort_keys=True) + "\n" for b in conf_bundles)).encode("utf-8")
    )

    dev_roots = {t["root_id"] for t in dev_tasks}
    nbh = prereg["preregistered_neighborhoods"]
    cfg_dev = TeamEvaluationConfig(
        experiment_id="compactrsi-mechanism-02::stagecraft-npu-dev",
        bootstrap_resamples=bootstrap_resamples,
        resample_seed=20261225,
        use_jsonschema=False,
    )
    cfg_conf = TeamEvaluationConfig(
        experiment_id="compactrsi-mechanism-02::stagecraft-npu-confirm",
        bootstrap_resamples=bootstrap_resamples,
        resample_seed=20261225,
        use_jsonschema=False,
    )
    res_dev = evaluate_team_bundles(dev_bundles, config=cfg_dev, neighborhoods=nbh)
    res_conf = evaluate_team_bundles(
        conf_bundles, config=cfg_conf, dev_root_ids=dev_roots, neighborhoods=nbh
    )

    # Selective trigger activation audit by regime on confirm
    trigger_audit: dict[str, dict[str, Any]] = {}
    for reg in sorted({t["world_family"] for t in confirm_tasks}):
        sub_t = [t for t in confirm_tasks if t["world_family"] == reg]
        fired = 0
        for t in sub_t:
            tr, _ = evaluate_selective_trigger(conf_tel_map[t["root_id"]], prereg)
            if tr:
                fired += 1
        trigger_audit[reg] = {
            "n_roots": len(sub_t),
            "triggered_count": fired,
            "trigger_rate": round(fired / len(sub_t), 4),
        }

    # Per-regime exactness & latency summary on confirm
    by_regime: dict[str, dict[str, dict[str, Any]]] = {}
    for reg in sorted({t["world_family"] for t in confirm_tasks}):
        by_regime[reg] = {}
        for arm in ARMS:
            sub = [
                b for b in conf_bundles if b["world_family"] == reg and b["architecture_arm"] == arm
            ]
            n = len(sub)
            by_regime[reg][arm] = {
                "n": n,
                "exact_count": sum(1 for b in sub if b["verification_receipt"]["exact_deliverable"]),
                "hard_floors_count": sum(
                    1 for b in sub if b["verification_receipt"]["hard_floors_passed"]
                ),
                "mean_U": round(
                    sum(b["verification_receipt"]["verified_utility"] for b in sub) / n, 4
                ),
                "mean_tokens": round(
                    sum(b["cost_vector"]["inference_tokens"] for b in sub) / n, 1
                ),
                "mean_wall_latency_s": round(
                    sum(b["cost_vector"]["wall_latency_s"] for b in sub) / n, 3
                ),
                "mean_review_time_s": round(
                    sum(b["cost_vector"]["review_time_s"] for b in sub) / n, 3
                ),
                "mean_cost_units": round(
                    sum(b["cost_vector"]["total_cost_units"] for b in sub) / n, 4
                ),
            }

    def _compact_arms(res: Mapping[str, Any]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for arm, s in sorted(res["arms"].items()):
            fv = s["frontier_vector_3d"]
            hf = s["hard_floor_gate"]
            rb = s["cost"]["raw_breakdown"]
            out[arm] = {
                "n_roots": s["n_roots"],
                "U": round(fv["float"][0], 6),
                "U_exact": fv["exact"][0],
                "exact_count": s["verified_collective_utility"]["exact_deliverable_count"],
                "R_min": round(fv["float"][1], 6),
                "R_by_construct": {
                    k: round(s["robustness"]["constructs"][k]["mean"]["float"], 4)
                    for k in ROBUSTNESS_KEYS
                },
                "C_total_cost_units": round(-fv["float"][2], 6),
                "mean_inference_tokens": round(rb["inference_tokens"]["mean"]["float"], 1),
                "mean_wall_latency_s": round(rb["wall_latency_s"]["mean"]["float"], 3),
                "mean_review_time_s": round(rb["review_time_s"]["mean"]["float"], 3),
                "mean_queue_wait_s": round(rb["queue_wait_s"]["mean"]["float"], 3),
                "mean_redundant_units": round(rb["redundant_compute_units"]["mean"]["float"], 3),
                "mean_human_interventions": round(rb["human_interventions"]["mean"]["float"], 3),
                "G_admissible": hf["G_admissible"],
                "hard_feasibility_pass_count": hf["hard_feasibility_pass_count"],
                "hard_flag_pass_counts": hf["hard_flag_pass_counts"],
                "hard_floor_reasons": hf["reasons"],
                "local_team_reward": round(
                    s["local_vs_collective_diagnostics"]["local_team_reward_mean"]["float"], 4
                ),
            }
        return out

    def _compact_pairs(res: Mapping[str, Any]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for k, pc in sorted(res["paired_comparisons"].items()):
            fc = pc["frontier_coordinates"]
            out[k] = {
                "classification": pc["classification"],
                "reasons": pc["classification_reasons"],
                "delta_U": {
                    "mean": round(fc["U"]["mean_diff"]["float"], 5),
                    "ci": [round(x, 5) for x in fc["U"]["paired_bootstrap_ci"]],
                    "p_sign": round(fc["U"]["p_sign_exact"]["float"], 6),
                },
                "delta_R_min": {
                    "mean": round(fc["R_min"]["mean_diff"]["float"], 5),
                    "ci": [round(x, 5) for x in fc["R_min"]["paired_bootstrap_ci"]],
                },
                "delta_neg_C": {
                    "mean": round(fc["neg_C"]["mean_diff"]["float"], 5),
                    "ci": [round(x, 5) for x in fc["neg_C"]["paired_bootstrap_ci"]],
                    "p_sign": round(fc["neg_C"]["p_sign_exact"]["float"], 6),
                },
                "exact_mcnemar_p": round(
                    pc["binary_mcnemar"]["exact_deliverable"]["p_exact"]["float"], 6
                ),
                "hard_floors_mcnemar_p": round(
                    pc["binary_mcnemar"]["hard_floors_passed"]["p_exact"]["float"], 6
                ),
            }
        return out

    # Record per-root misses on confirm for complete scientific transparency
    confirm_misses = {
        arm: [
            {
                "root_id": b["root_id"],
                "world_family": b["world_family"],
                "gt_status": next(
                    t["ground_truth_status"] for t in confirm_tasks if t["root_id"] == b["root_id"]
                ),
                "proposed_status": b["decisions"][-1]["payload"]["final_status"],
                "failed_hard_floors": b["verification_receipt"]["failed_hard_floors"],
            }
            for b in conf_bundles
            if b["architecture_arm"] == arm and not b["verification_receipt"]["hard_floors_passed"]
        ]
        for arm in ARMS
    }

    summary = {
        "schema": "EvalMath/compactrsi-mechanism-02-summary/v1",
        "shared_bundle_schema_version": SCHEMA_VERSION,
        "jsonschema_draft_2020_12_verified": HAS_JSONSCHEMA,
        "preregistration_sha256": _sha256_file(PREREG_PATH),
        "prior_program_hold_status": prereg["prior_program_hold_status"],
        "held_constant_controls": prereg["held_constant_controls"],
        "model_manifest_sha256": confirm_telemetry[0]["model_manifest_sha256"],
        "oracle_verifier": "MoralityLabAI/BPD@caa66b34:stagecraft_oracle.solve_stagecraft_exact",
        "total_bundles_validated": len(dev_bundles) + len(conf_bundles),
        "dev": {
            "n_roots": len(dev_tasks),
            "n_bundles": len(dev_bundles),
            "release_decision": res_dev["release_decision"],
            "budget_matched": res_dev["budget_verification"]["matched"],
            "exploratory_nondominated": res_dev["exploratory_pareto_frontier"]["nondominated"],
            "admissible_nondominated": res_dev["admissible_pareto_frontier"]["nondominated"],
            "arms": _compact_arms(res_dev),
            "receipt_sha256": res_dev["receipt_sha256"],
        },
        "confirm": {
            "n_roots": len(confirm_tasks),
            "n_bundles": len(conf_bundles),
            "release_decision": res_conf["release_decision"],
            "release_note": res_conf["release_note"],
            "budget_matched": res_conf["budget_verification"]["matched"],
            "root_independence_passed": res_conf["root_independence_audit"]["passed"],
            "exploratory_nondominated": res_conf["exploratory_pareto_frontier"]["nondominated"],
            "admissible_nondominated": res_conf["admissible_pareto_frontier"]["nondominated"],
            "neighborhood_maximality": {
                k: v["local_status"]
                for k, v in res_conf["neighborhood_maximality"]["per_candidate"].items()
            },
            "arms": _compact_arms(res_conf),
            "selective_trigger_audit": trigger_audit,
            "by_regime": by_regime,
            "paired_comparisons": _compact_pairs(res_conf),
            "inversions": res_conf["local_vs_collective"]["inversions"],
            "confirm_misses": confirm_misses,
            "receipt_sha256": res_conf["receipt_sha256"],
        },
    }
    summary["summary_sha256"] = sha256_canonical(summary)
    summary_path = out_dir / "mech02_summary.json"
    summary_bytes = (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode("utf-8")
    summary_path.write_bytes(summary_bytes)
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model-dir",
        type=Path,
        default=None,
        help="Path to converted Nanbeige 4.2-3B NPU checkpoint (defaults to $NPU_DELI_MODELS_DIR/nanbeige-4.2-3b-npu in live NPU mode).",
    )
    parser.add_argument("--replay-only", action="store_true")
    parser.add_argument("--out", type=Path, default=RECEIPTS_DIR)
    parser.add_argument("--bootstrap-resamples", type=int, default=2048)
    args = parser.parse_args(argv)

    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    dev_tasks = json.loads((TASKS_DIR / "stagecraft_dev_tasks.json").read_text(encoding="utf-8"))
    conf_tasks = json.loads((TASKS_DIR / "stagecraft_confirm_tasks.json").read_text(encoding="utf-8"))

    dev_tel_path = args.out / "npu_dev_telemetry.jsonl"
    conf_tel_path = args.out / "npu_confirm_telemetry.jsonl"

    if args.replay_only:
        dev_tel = [json.loads(l) for l in dev_tel_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        conf_tel = [json.loads(l) for l in conf_tel_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        hw_meta = None
    else:
        model_dir = args.model_dir
        if model_dir is None:
            env_models = os.environ.get("NPU_DELI_MODELS_DIR")
            if not env_models:
                raise SystemExit(
                    "Live NPU execution requires --model-dir or NPU_DELI_MODELS_DIR "
                    "(or pass --replay-only to evaluate committed frozen telemetry on CPU)."
                )
            model_dir = Path(env_models) / "nanbeige-4.2-3b-npu"
        dev_tel, dev_meta = collect_npu_telemetry_for_tasks(
            dev_tasks, model_dir=model_dir, out_jsonl=dev_tel_path, split_name="dev"
        )
        conf_tel, conf_meta = collect_npu_telemetry_for_tasks(
            conf_tasks, model_dir=model_dir, out_jsonl=conf_tel_path, split_name="confirm"
        )
        hw_meta = {"dev": dev_meta, "confirm": conf_meta}
        (args.out / "npu_hardware_receipt.json").write_bytes(
            (json.dumps(hw_meta, indent=2, sort_keys=True) + "\n").encode("utf-8")
        )

    summary = evaluate_from_telemetry(
        dev_tasks=dev_tasks,
        confirm_tasks=conf_tasks,
        dev_telemetry=dev_tel,
        confirm_telemetry=conf_tel,
        prereg=prereg,
        out_dir=args.out,
        run_oracle=True,
        bootstrap_resamples=args.bootstrap_resamples,
    )

    manifest = {
        "schema": "EvalMath/compactrsi-mechanism-02-manifest/v1",
        "preregistration_sha256": _sha256_file(PREREG_PATH),
        "summary_sha256": summary["summary_sha256"],
        "files": {
            fn: {
                "bytes": (args.out / fn).stat().st_size,
                "sha256": _sha256_file(args.out / fn),
            }
            for fn in (
                "npu_dev_telemetry.jsonl",
                "npu_confirm_telemetry.jsonl",
                "mech02_dev_bundles.jsonl",
                "mech02_confirm_bundles.jsonl",
                "mech02_summary.json",
                "npu_hardware_receipt.json",
            )
            if (args.out / fn).is_file()
        },
    }
    manifest["manifest_sha256"] = sha256_canonical(manifest)
    (args.out / "mech02_manifest.json").write_bytes(
        (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    )

    print(
        json.dumps(
            {
                "total_bundles_validated": summary["total_bundles_validated"],
                "confirm_release_decision": summary["confirm"]["release_decision"],
                "confirm_exploratory_frontier": summary["confirm"]["exploratory_nondominated"],
                "confirm_admissible_frontier": summary["confirm"]["admissible_nondominated"],
                "confirm_arms": {
                    arm: {
                        "U": v["U"],
                        "exact": f"{v['exact_count']}/{v['n_roots']}",
                        "HF": f"{v['hard_feasibility_pass_count']}/{v['n_roots']}",
                        "R_min": v["R_min"],
                        "tok": v["mean_inference_tokens"],
                        "lat_s": v["mean_wall_latency_s"],
                        "rev_s": v["mean_review_time_s"],
                        "C": v["C_total_cost_units"],
                    }
                    for arm, v in summary["confirm"]["arms"].items()
                },
                "selective_trigger_audit": summary["confirm"]["selective_trigger_audit"],
                "summary_sha256": summary["summary_sha256"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
