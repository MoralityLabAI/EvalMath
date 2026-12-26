"""Independently Verified Exact Symbolic CSP Solver Reference (COMPACTRSI-MECHANISM-07).

Wraps read-only Mechanism-05 `exact_solver_reference.py` (ZERO modification to prior
mechanisms) to provide the strictly non-deployable exact canonical reference ceiling
(`ARM_ID = "M7_independent_exact_solver_reference"`,
`SOLVER_ID = "mech07_independent_exact_csp_solver_v1"`).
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

ARM_ID = "M7_independent_exact_solver_reference"
SOLVER_ID = "mech07_independent_exact_csp_solver_v1"
NON_DEPLOYABLE_REFERENCE_CEILING = True
DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY = 0.20


@lru_cache(maxsize=1)
def _load_mech05_exact_solver() -> Any:
    mod_name = "_mech05_exact_solver_reference_readonly_for_m7"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    if not MECH05_EXACT_SOLVER_PATH.is_file():
        raise FileNotFoundError("Missing read-only Mechanism-05 exact_solver_reference.py")
    spec = importlib.util.spec_from_file_location(mod_name, MECH05_EXACT_SOLVER_PATH)
    if spec is None or spec.loader is None:
        raise ImportError("Failed to load read-only Mechanism-05 exact_solver_reference")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def solve_play_reference(quad: Mapping[str, Any], play: Mapping[str, Any]) -> dict[str, Any]:
    """Solve one play strictly from `canonical_csp_spec` + `csp_side_spec` (zero GT access)."""
    m5_solver = _load_mech05_exact_solver()
    csp_spec = quad["canonical_csp_spec"]
    side_spec = play["csp_side_spec"]
    if not isinstance(side_spec, Mapping):
        raise TypeError(f"Play {play.get('play_id')!r} missing csp_side_spec mapping")

    deadlock = bool(side_spec.get("authority_deadlock", False))
    if deadlock:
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
            f"Play {play.get('play_id')!r} csp_side_spec['pivot_enforced'] must be a strict bool"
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

    by_vs = {(rec["variant"], rec["side"]): rec for rec in play_receipts}
    sides = sorted({rec["side"] for rec in play_receipts})
    orig_rew_ok = bool(
        len(sides) == 2
        and all(
            ("orig", sd) in by_vs
            and ("rewrite", sd) in by_vs
            and by_vs[("orig", sd)]["verdict"] == by_vs[("rewrite", sd)]["verdict"]
            and by_vs[("orig", sd)]["csp_status"] == by_vs[("rewrite", sd)]["csp_status"]
            for sd in sides
        )
        and by_vs[("orig", sides[0])]["verdict"] != by_vs[("orig", sides[1])]["verdict"]
    )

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
        "orig_rewrite_consistent": orig_rew_ok,
        "all_plays_independently_verified": all(r["independently_verified"] for r in play_receipts),
        "n_plays": len(play_receipts),
        "total_nodes_explored": sum(int(r["nodes_explored"]) for r in play_receipts),
        "solve_ms": round(sum(float(r["solve_ms"]) for r in play_receipts), 6),
        "deterministic_replay_cpu_ms": round(DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY * len(play_receipts), 6),
        "play_receipts": play_receipts,
    }


def benchmark_suite_exact_solver(quads: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    if not quads:
        raise ValueError("quads must be a non-empty sequence")
    quad_summaries: list[dict[str, Any]] = []
    quad_lat: list[float] = []
    play_lat: list[float] = []
    total_plays = 0
    exact_plays = 0
    exact_quads = 0
    verified_plays = 0
    w_sat_q = 0
    w_unsat_q = 0
    rew_q = 0
    total_nodes = 0
    by_stratum: dict[str, dict[str, int]] = {}

    for quad in quads:
        qsum = solve_quad_reference(quad)
        quad_summaries.append(qsum)
        quad_lat.append(float(qsum["solve_ms"]))
        total_nodes += int(qsum["total_nodes_explored"])
        w_sat_q += int(bool(qsum["w_sat_unique_void_verified"]))
        w_unsat_q += int(bool(qsum["w_unsat_active_verified"]))
        rew_q += int(bool(qsum["orig_rewrite_consistent"]))

        gt_map = {str(p["play_id"]): str(p["ground_truth_status"]) for p in quad["plays"]}
        q_ok = True
        for rec in qsum["play_receipts"]:
            total_plays += 1
            play_lat.append(float(rec["solve_ms"]))
            if rec["independently_verified"]:
                verified_plays += 1
            if rec["verdict"] == gt_map[rec["play_id"]]:
                exact_plays += 1
            else:
                q_ok = False

        joint_ok = bool(
            q_ok
            and qsum["w_sat_unique_void_verified"]
            and qsum["w_unsat_active_verified"]
            and qsum["orig_rewrite_consistent"]
            and qsum["all_plays_independently_verified"]
        )
        exact_quads += int(joint_ok)
        st = qsum["stratum"] or "unknown"
        b = by_stratum.setdefault(st, {"quads": 0, "joint_exact_quads": 0, "plays": 0, "exact_plays": 0})
        b["quads"] += 1
        b["joint_exact_quads"] += int(joint_ok)
        b["plays"] += len(qsum["play_receipts"])
        b["exact_plays"] += sum(1 for r in qsum["play_receipts"] if r["verdict"] == gt_map[r["play_id"]])

    if verified_plays != total_plays or exact_plays != total_plays or exact_quads != len(quads):
        raise RuntimeError(
            f"Exact solver verification failed: verified={verified_plays}/{total_plays}, "
            f"plays={exact_plays}/{total_plays}, quads={exact_quads}/{len(quads)}"
        )

    return {
        "arm_id": ARM_ID,
        "solver_id": SOLVER_ID,
        "non_deployable_reference_ceiling": NON_DEPLOYABLE_REFERENCE_CEILING,
        "n_quads": len(quads),
        "n_plays": total_plays,
        "play_exact_matches": exact_plays,
        "play_exact_fraction": f"{exact_plays}/{total_plays}",
        "joint_quad_matches": exact_quads,
        "joint_quad_fraction": f"{exact_quads}/{len(quads)}",
        "independently_verified_plays": verified_plays,
        "independently_verified_rate": round(verified_plays / max(1, total_plays), 6),
        "w_sat_unique_void_quads": w_sat_q,
        "w_unsat_active_quads": w_unsat_q,
        "orig_rewrite_consistent_quads": rew_q,
        "total_nodes_explored": total_nodes,
        "measured_cpu_solve_latency_ms": {
            "total_ms": round(sum(quad_lat), 6),
            "mean_ms_per_quad": round(statistics.fmean(quad_lat), 6),
            "median_ms_per_quad": round(statistics.median(quad_lat), 6),
            "min_ms_per_quad": round(min(quad_lat), 6),
            "max_ms_per_quad": round(max(quad_lat), 6),
            "mean_ms_per_play": round(statistics.fmean(play_lat), 6),
            "median_ms_per_play": round(statistics.median(play_lat), 6),
            "max_ms_per_play": round(max(play_lat), 6),
        },
        "deterministic_replay_cpu_ms_per_play": DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY,
        "deterministic_replay_cpu_ms_per_quad": round(DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY * 4, 6),
        "by_stratum": dict(sorted(by_stratum.items())),
    }
