"""Verify RAManujan's pinned Stagecraft #85 implementation-transfer reference.

Usage:
    # Standalone check (validates JSON reference ratios, ratchet rules, and Node selftest)
    python -B benchmarks/ramanujan/verify_stagecraft_85_pin.py

    # Full cross-repo check against a local HybridTRMLDT checkout at 69aa391b...
    python -B benchmarks/ramanujan/verify_stagecraft_85_pin.py --hybridtrmldt-dir <path>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REF_PATH = HERE / "references" / "stagecraft_c11_oracle_85.json"
RAMANUJAN_CJS = HERE / "ramanujan.cjs"


def _sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def verify_reference_standalone(ref: dict) -> None:
    assert ref["reference_id"] == "stagecraft_c11_oracle_85"
    assert ref["role"] == "known_positive_reference"
    assert ref["status"] == "active_incumbent_baseline"
    assert ref["source_pin"]["repo"] == "MoralityLabAI/HybridTRMLDT"
    assert ref["source_pin"]["pr"] == 85
    assert ref["source_pin"]["commit"] == "69aa391b02f23d101e2e6b92bc4df6cabea3d56f"

    ratchet = ref["baseline_ratchet"]
    assert ratchet["active_incumbent_id"] == "c11_scope_bt_85"
    assert "py_gac_mrv" in ratchet["retired_baselines"]
    assert "py_scope_bt" in ratchet["retired_baselines"]
    assert set(ratchet["disqualified_headline_metrics"]) == {"isolated_warm_ms", "rlvr_unsat_warm_ms"}
    assert "isolated_cold_ms" in ratchet["eligible_primary_metrics"]
    assert "corpus_e2e_ms" in ratchet["eligible_primary_metrics"]
    assert "trajectory_e2e_ms" in ratchet["eligible_primary_metrics"]

    raw = ref["reference_measurements"]["raw_ms"]
    qual = ref["reference_measurements"]["qualifying_cold_and_e2e_speedups"]
    warm = ref["reference_measurements"]["non_qualifying_warm_cache_diagnostics"]

    expected_ratios = [
        ("isolated_cold_vs_py_gac_mrv", raw["isolated_48_py_gac_mrv_ms"] / raw["isolated_48_c11_cold_ms"], qual["isolated_cold_vs_py_gac_mrv"]),
        ("isolated_cold_vs_py_scope_bt", raw["isolated_48_py_scope_bt_ms"] / raw["isolated_48_c11_cold_ms"], qual["isolated_cold_vs_py_scope_bt"]),
        ("isolated_w4_k4_cold_vs_py_gac_mrv", raw["isolated_w4_k4_5_py_gac_mrv_ms"] / raw["isolated_w4_k4_5_c11_cold_ms"], qual["isolated_w4_k4_cold_vs_py_gac_mrv"]),
        ("isolated_w4_k4_cold_vs_py_scope_bt", raw["isolated_w4_k4_5_py_scope_bt_ms"] / raw["isolated_w4_k4_5_c11_cold_ms"], qual["isolated_w4_k4_cold_vs_py_scope_bt"]),
        ("rlvr_unsat_cold_vs_py_gac_mrv", raw["rlvr_unsat_96_py_gac_mrv_ms"] / raw["rlvr_unsat_96_c11_cold_ms"], qual["rlvr_unsat_cold_vs_py_gac_mrv"]),
        ("corpus_gen_e2e_vs_py_gac_mrv", raw["corpus_gen_40_unpatched_total_ms"] / raw["corpus_gen_40_c11_total_ms"], qual["corpus_gen_e2e_vs_py_gac_mrv"]),
        ("corpus_gen_oracle_portion_vs_py_gac_mrv", raw["corpus_gen_40_unpatched_oracle_ms"] / raw["corpus_gen_40_c11_oracle_ms"], qual["corpus_gen_oracle_portion_vs_py_gac_mrv"]),
        ("corpus_gen_amdahl_ceiling", raw["corpus_gen_40_unpatched_total_ms"] / raw["corpus_gen_40_unpatched_non_oracle_ms"], qual["corpus_gen_amdahl_ceiling"]),
        ("trajectory_pipeline_e2e_vs_py_gac_mrv", raw["trajectory_20_unpatched_total_ms"] / raw["trajectory_20_c11_total_ms"], qual["trajectory_pipeline_e2e_vs_py_gac_mrv"]),
        ("trajectory_puzzle_gen_vs_py_gac_mrv", raw["trajectory_20_unpatched_puzzle_gen_ms"] / raw["trajectory_20_c11_puzzle_gen_ms"], qual["trajectory_puzzle_gen_vs_py_gac_mrv"]),
        ("isolated_warm_vs_py_gac_mrv", raw["isolated_48_py_gac_mrv_ms"] / raw["isolated_48_c11_warm_ms"], warm["isolated_warm_vs_py_gac_mrv"]),
        ("isolated_warm_vs_py_scope_bt", raw["isolated_48_py_scope_bt_ms"] / raw["isolated_48_c11_warm_ms"], warm["isolated_warm_vs_py_scope_bt"]),
        ("rlvr_unsat_warm_vs_py_gac_mrv", raw["rlvr_unsat_96_py_gac_mrv_ms"] / raw["rlvr_unsat_96_c11_warm_ms"], warm["rlvr_unsat_warm_vs_py_gac_mrv"]),
    ]
    for name, calc, recorded in expected_ratios:
        tol = max(0.06, abs(recorded) * 0.001)
        assert abs(calc - recorded) <= tol, f"Ratio mismatch for {name}: calc={calc:.4f} vs recorded={recorded}"

    # Verify zero local-path or secret leaks inside reference JSON
    txt = REF_PATH.read_text(encoding="utf-8")
    for bad in ("C:\\" + "Users\\", "/Us" + "ers/", "/ho" + "me/", "hf" + "_", "ghp" + "_"):
        assert bad not in txt, f"Unexpected local path/secret marker in {REF_PATH.name}"

    proc = subprocess.run(["node", str(RAMANUJAN_CJS), "selftest"], capture_output=True, text=True, check=True)
    out = json.loads(proc.stdout)
    assert out["transfer_reference_id"] == "stagecraft_c11_oracle_85"
    assert out["transfer_incumbent_id"] == "c11_scope_bt_85"
    assert out["transfer_ratchet_checks"] is True


def verify_against_hybridtrmldt(ref: dict, repo_dir: Path) -> None:
    for key, meta in ref["source_pin"]["files"].items():
        fpath = repo_dir / meta["path"]
        assert fpath.exists(), f"Missing pinned file {key}: {meta['path']}"
        got = _sha256_lf(fpath)
        assert got == meta["sha256_lf"], f"SHA-256 mismatch for {meta['path']}: {got} != {meta['sha256_lf']}"

    receipt = json.loads((repo_dir / ref["source_pin"]["files"]["receipt"]["path"]).read_text(encoding="utf-8"))
    raw = ref["reference_measurements"]["raw_ms"]
    w1 = receipt["workload_1_isolated_enumerate_solutions"]
    w2 = receipt["workload_2_rlvr_unsat_verification"]
    w3a = receipt["workload_3_corpus_and_trajectories"]["corpus_gen_k3_k4_40items"]
    w3b = receipt["workload_3_corpus_and_trajectories"]["verified_trajectory_pipeline_k3_20items"]

    assert raw["isolated_48_py_gac_mrv_ms"] == w1["total_py_gac_mrv_ms"]
    assert raw["isolated_48_py_scope_bt_ms"] == w1["total_py_scope_bt_ms"]
    assert raw["isolated_48_c11_cold_ms"] == w1["total_c11_cold_ms"]
    assert raw["isolated_48_c11_warm_ms"] == w1["total_c11_warm_ms"]
    assert raw["rlvr_unsat_96_py_gac_mrv_ms"] == w2["unpatched_ms"]
    assert raw["rlvr_unsat_96_c11_cold_ms"] == w2["patched_cold_ms"]
    assert raw["rlvr_unsat_96_c11_warm_ms"] == w2["patched_warm_ms"]
    assert raw["corpus_gen_40_unpatched_total_ms"] == w3a["unpatched"]["total_ms"]
    assert raw["corpus_gen_40_c11_total_ms"] == w3a["patched_c11"]["total_ms"]
    assert raw["trajectory_20_unpatched_total_ms"] == w3b["unpatched"]["total_ms"]
    assert raw["trajectory_20_c11_total_ms"] == w3b["patched_c11"]["total_ms"]


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify RAManujan Stagecraft #85 implementation-transfer pin.")
    ap.add_argument("--hybridtrmldt-dir", type=Path, default=None, help="Optional local HybridTRMLDT checkout to verify SHA-256 and receipt verbatim.")
    args = ap.parse_args()

    ref = json.loads(REF_PATH.read_text(encoding="utf-8"))
    verify_reference_standalone(ref)
    if args.hybridtrmldt_dir is not None:
        verify_against_hybridtrmldt(ref, args.hybridtrmldt_dir)
    print(json.dumps({
        "status": "ok",
        "reference_id": ref["reference_id"],
        "commit": ref["source_pin"]["commit"],
        "active_incumbent": ref["baseline_ratchet"]["active_incumbent_id"],
        "cross_repo_verified": args.hybridtrmldt_dir is not None,
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
