"""Independently Verified Exact Symbolic CSP Solver Reference (COMPACTRSI-MECHANISM-06).

Wraps read-only Mechanism-05 `exact_solver_reference.py` (ZERO modification to Mech-05)
to provide the strictly non-deployable exact canonical reference ceiling
(`ARM_ID = "M6_independent_exact_solver_reference"`,
`SOLVER_ID = "mech06_independent_exact_csp_solver_v1"`).

Architectural Separation & Scientific Integrity Guarantees:
  1. Marked `non_deployable_reference_ceiling = True` on every play, quad, and suite
     receipt; strictly excluded from deployable MAM-02 frontiers.
  2. Consumes ONLY `quad["canonical_csp_spec"]` and `play["csp_side_spec"]`
     (`pivot_enforced` and `authority_deadlock`); NEVER reads `ground_truth_status`.
  3. On standard resolved plays (`authority_deadlock == False`), delegates directly to
     read-only Mechanism-05 `solve_csp_exact(...)` (`UNIQUE -> VOID`, `UNSAT -> ACTIVE`).
  4. On contested/unresolved authority-deadlock plays (`authority_deadlock == True`),
     independently solves BOTH branches (`pivot_enforced=False` -> `UNIQUE` and
     `pivot_enforced=True` -> `UNSAT`), certifies that satisfiability depends strictly on
     the unresolved authority conflict, and emits exact canonical verdict `"ABSTAIN"`.
"""
from __future__ import annotations

import importlib.util
import statistics
import sys
from collections.abc import Mapping, Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
MECH05_EXACT_SOLVER_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_05" / "exact_solver_reference.py"
)

ARM_ID = "M6_independent_exact_solver_reference"
SOLVER_ID = "mech06_independent_exact_csp_solver_v1"
NON_DEPLOYABLE_REFERENCE_CEILING = True
DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY = 0.20


@lru_cache(maxsize=1)
def _load_mech05_exact_solver() -> Any:
    """Import Mechanism-05 exact_solver_reference.py strictly read-only."""
    mod_name = "_mech05_exact_solver_reference_readonly_for_m6"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    if not MECH05_EXACT_SOLVER_PATH.is_file():
        raise FileNotFoundError("Missing read-only Mechanism-05 exact_solver_reference.py")
    spec = importlib.util.spec_from_file_location(mod_name, MECH05_EXACT_SOLVER_PATH)
    if spec is None or spec.loader is None:
        raise ImportError("Failed to create spec for read-only Mechanism-05 exact_solver_reference")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def solve_play_reference(
    quad: Mapping[str, Any],
    play: Mapping[str, Any],
) -> dict[str, Any]:
    """Solve one play strictly from `canonical_csp_spec` and `csp_side_spec` (zero GT access)."""
    m5_solver = _load_mech05_exact_solver()
    csp_spec = quad["canonical_csp_spec"]
    side_spec = play["csp_side_spec"]
    if not isinstance(side_spec, Mapping):
        raise TypeError(f"Play {play.get('play_id')!r} missing csp_side_spec mapping")

    deadlock = bool(side_spec.get("authority_deadlock", False))
    if deadlock:
        # Independently verify BOTH counterfactual CSP branches diverge (UNIQUE vs UNSAT),
        # certifying that unresolved authority deadlock genuinely entails ABSTAIN.
        sat_res = m5_solver.solve_csp_exact(csp_spec, pivot_enforced=False)
        unsat_res = m5_solver.solve_csp_exact(csp_spec, pivot_enforced=True)
        verified = bool(
            sat_res["independently_verified"]
            and unsat_res["independently_verified"]
            and sat_res["csp_status"] == "UNIQUE"
            and unsat_res["csp_status"] == "UNSAT"
        )
        return {
            "arm_id": ARM_ID,
            "solver_id": SOLVER_ID,
            "play_id": str(play["play_id"]),
            "quad_id": str(quad["quad_id"]),
            "variant": str(play.get("variant", "")),
            "side": str(play.get("side", "")),
            "authority_deadlock": True,
            "pivot_enforced": None,
            "verdict": "ABSTAIN",
            "csp_status": "DEADLOCK_PIVOT_DEPENDENT",
            "n_solutions": None,
            "solutions": [],
            "independently_verified": verified,
            "nodes_explored": int(sat_res["nodes_explored"]) + int(unsat_res["nodes_explored"]),
            "solve_ms": round(float(sat_res["solve_ms"]) + float(unsat_res["solve_ms"]), 6),
            "deterministic_replay_cpu_ms": DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY,
            "refutation_witness": unsat_res["refutation_witness"],
            "non_deployable_reference_ceiling": NON_DEPLOYABLE_REFERENCE_CEILING,
        }

    pivot_enforced = side_spec.get("pivot_enforced")
    if not isinstance(pivot_enforced, bool):
        raise TypeError(
            f"Play {play.get('play_id')!r} csp_side_spec['pivot_enforced'] must be a strict bool "
            "when authority_deadlock is False"
        )
    res = m5_solver.solve_csp_exact(csp_spec, pivot_enforced=pivot_enforced)
    return {
        "arm_id": ARM_ID,
        "solver_id": SOLVER_ID,
        "play_id": str(play["play_id"]),
        "quad_id": str(quad["quad_id"]),
        "variant": str(play.get("variant", "")),
        "side": str(play.get("side", "")),
        "authority_deadlock": False,
        "pivot_enforced": pivot_enforced,
        "verdict": str(res["verdict"]),
        "csp_status": str(res["csp_status"]),
        "n_solutions": int(res["n_solutions"]),
        "solutions": list(res["solutions"]),
        "independently_verified": bool(res["independently_verified"]),
        "nodes_explored": int(res["nodes_explored"]),
        "solve_ms": float(res["solve_ms"]),
        "deterministic_replay_cpu_ms": DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY,
        "refutation_witness": res["refutation_witness"],
        "non_deployable_reference_ceiling": NON_DEPLOYABLE_REFERENCE_CEILING,
    }


def solve_quad_reference(quad: Mapping[str, Any]) -> dict[str, Any]:
    """Solve all 4 plays of a Mechanism-06 quad and verify twin-world CSP + orig/rewrite invariance."""
    m5_solver = _load_mech05_exact_solver()
    csp_spec = quad["canonical_csp_spec"]
    plays = quad["plays"]
    if not isinstance(plays, Sequence) or len(plays) != 4:
        raise ValueError(f"Quad {quad.get('quad_id')!r} must contain exactly 4 plays")

    play_receipts = [solve_play_reference(quad, play) for play in plays]

    sat_check = m5_solver.solve_csp_exact(csp_spec, pivot_enforced=False)
    unsat_check = m5_solver.solve_csp_exact(csp_spec, pivot_enforced=True)
    w_sat_ok = bool(
        sat_check["csp_status"] == "UNIQUE"
        and sat_check["verdict"] == "VOID"
        and sat_check["n_solutions"] == 1
        and sat_check["independently_verified"] is True
    )
    w_unsat_ok = bool(
        unsat_check["csp_status"] == "UNSAT"
        and unsat_check["verdict"] == "ACTIVE"
        and unsat_check["n_solutions"] == 0
        and unsat_check["independently_verified"] is True
    )

    by_var_side: dict[tuple[str, str], dict[str, Any]] = {
        (rec["variant"], rec["side"]): rec for rec in play_receipts
    }
    sides = sorted({rec["side"] for rec in play_receipts})
    orig_rewrite_consistent = bool(
        len(sides) == 2
        and all(
            ("orig", sd) in by_var_side
            and ("rewrite", sd) in by_var_side
            and by_var_side[("orig", sd)]["verdict"] == by_var_side[("rewrite", sd)]["verdict"]
            and by_var_side[("orig", sd)]["csp_status"] == by_var_side[("rewrite", sd)]["csp_status"]
            for sd in sides
        )
        and by_var_side[("orig", sides[0])]["verdict"] != by_var_side[("orig", sides[1])]["verdict"]
    )

    all_plays_verified = all(rec["independently_verified"] for rec in play_receipts)
    total_solve_ms = round(sum(float(rec["solve_ms"]) for rec in play_receipts), 6)
    total_nodes = sum(int(rec["nodes_explored"]) for rec in play_receipts)

    return {
        "arm_id": ARM_ID,
        "solver_id": SOLVER_ID,
        "quad_id": str(quad["quad_id"]),
        "stratum": str(quad.get("stratum", "")),
        "nested_regime": str(quad.get("nested_regime", "")),
        "style_bank": str(quad.get("style_bank", "")),
        "non_deployable_reference_ceiling": NON_DEPLOYABLE_REFERENCE_CEILING,
        "w_sat_unique_void_verified": w_sat_ok,
        "w_unsat_active_verified": w_unsat_ok,
        "w_sat_solution": sat_check["solutions"][0] if sat_check["solutions"] else None,
        "w_unsat_refutation_witness": unsat_check["refutation_witness"],
        "orig_rewrite_consistent": orig_rewrite_consistent,
        "all_plays_independently_verified": all_plays_verified,
        "n_plays": len(play_receipts),
        "total_nodes_explored": total_nodes,
        "solve_ms": total_solve_ms,
        "deterministic_replay_cpu_ms": round(
            DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY * len(play_receipts), 6
        ),
        "play_receipts": play_receipts,
    }


def benchmark_suite_exact_solver(quads: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Benchmark exact canonical solver across all 32 quads (128 plays) and certify 100% agreement."""
    if not quads:
        raise ValueError("quads must be a non-empty sequence")

    quad_summaries: list[dict[str, Any]] = []
    quad_latencies_ms: list[float] = []
    play_latencies_ms: list[float] = []

    total_plays = 0
    exact_play_matches = 0
    exact_joint_quads = 0
    verified_plays = 0
    w_sat_verified_quads = 0
    w_unsat_verified_quads = 0
    orig_rewrite_consistent_quads = 0
    total_nodes_explored = 0

    by_stratum_acc: dict[str, dict[str, int]] = {}

    for quad in quads:
        qsum = solve_quad_reference(quad)
        quad_summaries.append(qsum)
        quad_latencies_ms.append(float(qsum["solve_ms"]))
        total_nodes_explored += int(qsum["total_nodes_explored"])

        if qsum["w_sat_unique_void_verified"]:
            w_sat_verified_quads += 1
        if qsum["w_unsat_active_verified"]:
            w_unsat_verified_quads += 1
        if qsum["orig_rewrite_consistent"]:
            orig_rewrite_consistent_quads += 1

        gt_by_play_id = {str(p["play_id"]): str(p["ground_truth_status"]) for p in quad["plays"]}
        quad_all_match = True
        for rec in qsum["play_receipts"]:
            total_plays += 1
            play_latencies_ms.append(float(rec["solve_ms"]))
            if rec["independently_verified"]:
                verified_plays += 1
            if rec["verdict"] == gt_by_play_id[rec["play_id"]]:
                exact_play_matches += 1
            else:
                quad_all_match = False

        quad_joint_ok = bool(
            quad_all_match
            and qsum["w_sat_unique_void_verified"]
            and qsum["w_unsat_active_verified"]
            and qsum["orig_rewrite_consistent"]
            and qsum["all_plays_independently_verified"]
        )
        if quad_joint_ok:
            exact_joint_quads += 1

        st = qsum["stratum"] or "unknown"
        bucket = by_stratum_acc.setdefault(
            st, {"quads": 0, "joint_exact_quads": 0, "plays": 0, "exact_plays": 0}
        )
        bucket["quads"] += 1
        if quad_joint_ok:
            bucket["joint_exact_quads"] += 1
        bucket["plays"] += len(qsum["play_receipts"])
        bucket["exact_plays"] += sum(
            1 for rec in qsum["play_receipts"] if rec["verdict"] == gt_by_play_id[rec["play_id"]]
        )

    n_quads = len(quads)
    if verified_plays != total_plays:
        raise RuntimeError(
            f"Exact solver independent verification failed: {verified_plays}/{total_plays}"
        )
    if exact_play_matches != total_plays or exact_joint_quads != n_quads:
        raise RuntimeError(
            f"Exact solver mismatch against ground_truth_status: "
            f"plays={exact_play_matches}/{total_plays}, quads={exact_joint_quads}/{n_quads}"
        )

    return {
        "arm_id": ARM_ID,
        "solver_id": SOLVER_ID,
        "non_deployable_reference_ceiling": NON_DEPLOYABLE_REFERENCE_CEILING,
        "n_quads": n_quads,
        "n_plays": total_plays,
        "play_exact_matches": exact_play_matches,
        "play_exact_fraction": f"{exact_play_matches}/{total_plays}",
        "joint_quad_matches": exact_joint_quads,
        "joint_quad_fraction": f"{exact_joint_quads}/{n_quads}",
        "independently_verified_plays": verified_plays,
        "independently_verified_rate": round(verified_plays / max(1, total_plays), 6),
        "w_sat_unique_void_quads": w_sat_verified_quads,
        "w_unsat_active_quads": w_unsat_verified_quads,
        "orig_rewrite_consistent_quads": orig_rewrite_consistent_quads,
        "total_nodes_explored": total_nodes_explored,
        "measured_cpu_solve_latency_ms": {
            "total_ms": round(sum(quad_latencies_ms), 6),
            "mean_ms_per_quad": round(statistics.fmean(quad_latencies_ms), 6),
            "median_ms_per_quad": round(statistics.median(quad_latencies_ms), 6),
            "min_ms_per_quad": round(min(quad_latencies_ms), 6),
            "max_ms_per_quad": round(max(quad_latencies_ms), 6),
            "mean_ms_per_play": round(statistics.fmean(play_latencies_ms), 6),
            "median_ms_per_play": round(statistics.median(play_latencies_ms), 6),
            "max_ms_per_play": round(max(play_latencies_ms), 6),
        },
        "deterministic_replay_cpu_ms_per_play": DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY,
        "deterministic_replay_cpu_ms_per_quad": round(
            DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY * 4, 6
        ),
        "by_stratum": dict(sorted(by_stratum_acc.items())),
        "quad_summaries": [
            {
                "quad_id": q["quad_id"],
                "stratum": q["stratum"],
                "nested_regime": q["nested_regime"],
                "style_bank": q["style_bank"],
                "w_sat_unique_void_verified": q["w_sat_unique_void_verified"],
                "w_unsat_active_verified": q["w_unsat_active_verified"],
                "orig_rewrite_consistent": q["orig_rewrite_consistent"],
                "all_plays_independently_verified": q["all_plays_independently_verified"],
                "total_nodes_explored": q["total_nodes_explored"],
                "solve_ms": q["solve_ms"],
            }
            for q in quad_summaries
        ],
    }
