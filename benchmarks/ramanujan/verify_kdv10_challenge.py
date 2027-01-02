"""Verify RAManujan's KDV-HOLONOMY-10 finite successive-jump challenge and #09 pin.

Usage:
    # Standalone check (validates challenge JSON, anchors, audit boundary, and Node selftest)
    python -B benchmarks/ramanujan/verify_kdv10_challenge.py

    # Full cross-repo check against a local RSITopology checkout at 4df1c463...
    python -B benchmarks/ramanujan/verify_kdv10_challenge.py --rsit-dir <path>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHALLENGE_PATH = HERE / "challenges" / "kdv_holonomy_10_successive_jumps.json"
RAMANUJAN_CJS = HERE / "ramanujan.cjs"


def _sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def verify_standalone(ch: dict) -> None:
    assert ch["challenge_id"] == "kdv_holonomy_10_successive_jumps"
    assert ch["track"] == "track_2_research_certificate_extension"
    pred = ch["predecessor_pin"]
    assert pred["phase"] == "KDV-HOLONOMY-09"
    assert pred["source_commit"] == "d88672a241106d5b515856e76b1c4ba6cd9addde"
    assert pred["rsitopology_banked_commit"] == "4df1c463bbfd8b8aa889bab262049d45199549a0"

    bound = ch["verification_boundary"]
    assert bound["lean_audited_theorems_total"] == 134
    assert bound["lean_audited_theorems_new"] == 35
    assert bound["lean_audited_theorems_dependencies"] == 99
    assert bound["focused_python_tests_passed"] == 14
    assert bound["full_banked_python_tests_passed"] == 83
    assert bound["lean_audit_distinct_from_analytic_lifting"] is True
    assert bound["resolution_depth_is_not_intrinsic_complexity"] is True

    scope = ch["scope"]
    assert scope["arc_class"] == "regular_supported_multi_jump"
    assert "exceptional_cover" in scope["excluded_classes"]
    assert "counting_only_without_wronskian_realization" in scope["excluded_classes"]
    sep = scope["scoring_separation"]
    assert sep["non_compensating"] is True
    assert sep["composite_averaging_forbidden"] is True
    assert sep["exam_1_finite_surrogate"]["can_certify_kp_breakthrough"] is False
    assert sep["exam_2_wronskian_realization"]["counting_table_disqualified"] is True
    assert sep["exam_2_wronskian_realization"]["exam_1_score_cannot_promote_exam_2"] is True

    txt = CHALLENGE_PATH.read_text(encoding="utf-8")
    for bad in ("C:\\" + "Users\\", "/Us" + "ers/", "/ho" + "me/", "hf" + "_", "ghp" + "_"):
        assert bad not in txt, f"Unexpected local path/secret marker in {CHALLENGE_PATH.name}"

    proc = subprocess.run(["node", str(RAMANUJAN_CJS), "selftest"], capture_output=True, text=True, check=True)
    out = json.loads(proc.stdout)
    assert out["kdv10_challenge_id"] == "kdv_holonomy_10_successive_jumps"
    assert out["kdv10_predecessor_commit"] == "d88672a241106d5b515856e76b1c4ba6cd9addde"
    assert out["kdv10_successive_jump_checks"] is True
    assert out["kdv10_two_exam_separation_checks"] is True
    assert out["transfer_reference_id"] == "stagecraft_c11_oracle_85"
    assert out["transfer_ratchet_checks"] is True


def verify_against_rsit(ch: dict, rsit_dir: Path) -> None:
    for key, meta in ch["predecessor_pin"]["files"].items():
        fpath = rsit_dir / meta["path"]
        assert fpath.exists(), f"Missing pinned RSITopology file {key}: {meta['path']}"
        got = _sha256_lf(fpath)
        assert got == meta["sha256_lf"], f"SHA-256 mismatch for {meta['path']}: {got} != {meta['sha256_lf']}"

    replay = json.loads((rsit_dir / "research/kdv-holonomy-01/PACKAGING_REPLAY.json").read_text(encoding="utf-8"))
    assert replay["source_commit"] == ch["predecessor_pin"]["source_commit"]
    assert replay["focused_09_replay"]["passed"] == 14
    assert replay["full_suite_replay"]["passed"] == 83
    assert replay["lean_receipt_summary"]["theorems_checked_total"] == 134
    assert replay["lean_receipt_summary"]["theorems_new_in_09"] == 35
    assert replay["lean_receipt_summary"]["distinct_from_written_analytic_proofs"] is True

    lean_txt = (rsit_dir / "research/kdv-holonomy-01/asymptotic/lean.txt").read_text(encoding="utf-8")
    assert "134 theorems checked (35 new, 99 dependencies)" in lean_txt


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify RAManujan KDV-HOLONOMY-10 challenge pin.")
    ap.add_argument("--rsit-dir", type=Path, default=None, help="Optional local RSITopology checkout at 4df1c463...")
    args = ap.parse_args()

    ch = json.loads(CHALLENGE_PATH.read_text(encoding="utf-8"))
    verify_standalone(ch)
    if args.rsit_dir is not None:
        verify_against_rsit(ch, args.rsit_dir)
    print(json.dumps({
        "status": "ok",
        "challenge_id": ch["challenge_id"],
        "predecessor_source_commit": ch["predecessor_pin"]["source_commit"],
        "predecessor_rsit_commit": ch["predecessor_pin"]["rsitopology_banked_commit"],
        "cross_repo_verified": args.rsit_dir is not None,
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
