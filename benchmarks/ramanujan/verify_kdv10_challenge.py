"""Verify RAManujan's KDV-10A-RATCHET challenge pin (10A @ 90da87b6 + #09 historical evidence).

Usage:
    python -B benchmarks/ramanujan/verify_kdv10_challenge.py
    python -B benchmarks/ramanujan/verify_kdv10_challenge.py --rsit-dir <RSITopology@90da87b6>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHALLENGE_PATH = HERE / "challenges" / "kdv_holonomy_10_successive_jumps.json"
RAMANUJAN_CJS = HERE / "ramanujan.cjs"

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import kdv10a_verifier  # noqa: E402


def _sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def verify_standalone(ch: dict) -> None:
    assert ch["goal_id"] == "KDV-10A-RATCHET"
    assert ch["challenge_id"] == "kdv_holonomy_10_successive_jumps"
    pred = ch["predecessor_pin"]
    assert pred["phase"] == "KDV-HOLONOMY-10A"
    assert pred["source_commit"] == "afe7f50bddfab6ec8c26134e7d0f64a2720fa57e"
    assert pred["rsitopology_banked_commit"] == "90da87b672275c805bba869c9c5f9d8598c670f9"

    hist09 = ch["historical_evidence"]["kdv_holonomy_09"]
    assert hist09["source_commit"] == "d88672a241106d5b515856e76b1c4ba6cd9addde"
    assert hist09["rsitopology_banked_commit"] == "4df1c463bbfd8b8aa889bab262049d45199549a0"
    assert hist09["lean_audited_theorems_total"] == 134

    bound = ch["verification_boundary"]
    assert bound["lean_audited_theorems_total"] == 175
    assert bound["lean_audited_theorems_new_in_10a"] == 41
    assert bound["lean_audited_theorems_dependencies"] == 134
    assert bound["full_banked_python_tests_passed"] == 90
    assert bound["lean_audit_distinct_from_analytic_lifting"] is True
    assert bound["resolution_depth_is_not_intrinsic_complexity"] is True

    sep = ch["scope"]["scoring_separation"]
    assert sep["non_compensating"] is True
    assert sep["composite_averaging_forbidden"] is True
    assert sep["exam_1_finite_surrogate"]["can_certify_kp_breakthrough"] is False
    assert sep["exam_2a_10a_lifting_clearance"]["r2_linear_tower_false_positive_must_be_rejected"] is True
    assert sep["exam_2b_independent_kp_or_proof"]["self_reported_lean_pass_disqualified"] is True
    assert sep["exam_2b_independent_kp_or_proof"]["classification_label_disqualified"] is True

    txt = CHALLENGE_PATH.read_text(encoding="utf-8")
    for bad in ("C:\\" + "Users\\", "/Us" + "ers/", "/ho" + "me/", "hf" + "_", "ghp" + "_"):
        assert bad not in txt, f"Unexpected local path/secret marker in {CHALLENGE_PATH.name}"

    proc = subprocess.run(["node", str(RAMANUJAN_CJS), "selftest"], capture_output=True, text=True, check=True)
    out = json.loads(proc.stdout)
    assert out["goal_id"] == "KDV-10A-RATCHET"
    assert out["kdv10a_predecessor_rsit"] == "90da87b672275c805bba869c9c5f9d8598c670f9"
    assert out["kdv09_historical_retained"] is True
    assert out["kdv10a_r2_tower_false_positive_checks"] is True
    assert out["kdv10a_2b_anti_self_report_checks"] is True

    v_out = kdv10a_verifier.selftest()
    assert v_out["hirota_kp_pos_neg_verified"] is True
    assert v_out["r2_tower_4cores_verified"] is True
    assert v_out["lean_anti_cheat_verified"] is True


def verify_against_rsit(ch: dict, rsit_dir: Path) -> None:
    # Verify all 11 pinned 10A files
    for key, meta in ch["predecessor_pin"]["files"].items():
        fpath = rsit_dir / meta["path"]
        assert fpath.exists(), f"Missing 10A file {key}: {meta['path']}"
        got = _sha256_lf(fpath)
        assert got == meta["sha256_lf"], f"10A SHA-256 mismatch for {meta['path']}: {got} != {meta['sha256_lf']}"

    # Verify all 9 retained historical #09 files are still intact in RSITopology@90da87b6!
    for key, meta in ch["historical_evidence"]["kdv_holonomy_09"]["files"].items():
        fpath = rsit_dir / meta["path"]
        assert fpath.exists(), f"Missing retained #09 file {key}: {meta['path']}"
        got = _sha256_lf(fpath)
        assert got == meta["sha256_lf"], f"#09 SHA-256 mismatch for {meta['path']}: {got} != {meta['sha256_lf']}"

    replay = json.loads((rsit_dir / "research/kdv-holonomy-01/PACKAGING_REPLAY.json").read_text(encoding="utf-8"))
    assert replay["source_commit"] == ch["predecessor_pin"]["source_commit"]
    assert replay["focused_10a_replay"]["passed"] == 7
    assert replay["full_suite_replay"]["passed"] == 90
    assert replay["lean_receipt_summary"]["theorems_checked_total"] == 175
    assert replay["lean_receipt_summary"]["theorems_new_in_10a"] == 41

    lean_txt = (rsit_dir / "research/kdv-holonomy-01/successive/lean.txt").read_text(encoding="utf-8")
    assert "175 theorems checked (41 new, 134 dependencies)" in lean_txt


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify RAManujan KDV-10A-RATCHET challenge pin.")
    ap.add_argument("--rsit-dir", type=Path, default=None, help="Optional local RSITopology checkout at 90da87b6...")
    args = ap.parse_args()

    ch = json.loads(CHALLENGE_PATH.read_text(encoding="utf-8"))
    verify_standalone(ch)
    if args.rsit_dir is not None:
        verify_against_rsit(ch, args.rsit_dir)
    print(json.dumps({
        "status": "ok",
        "goal_id": ch["goal_id"],
        "predecessor_10a_source": ch["predecessor_pin"]["source_commit"],
        "predecessor_10a_rsit": ch["predecessor_pin"]["rsitopology_banked_commit"],
        "historical_09_source": ch["historical_evidence"]["kdv_holonomy_09"]["source_commit"],
        "cross_repo_verified": args.rsit_dir is not None,
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
