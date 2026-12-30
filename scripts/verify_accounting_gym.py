"""Deterministic source-hashed verifier receipt for ACCOUNT-INKY-01 accounting gym."""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
from fractions import Fraction as Q
from pathlib import Path
from typing import Any

from spiral_ln.accounting_gym import CAMPAIGN_ID, INCONSISTENCY_CODES, SCENARIO_FAMILIES
from spiral_ln.accounting_gym.generator import (
    generate_split,
    make_counterfactual_variant,
    make_rewrite_variant,
    verify_split_disjointness,
)
from spiral_ln.accounting_gym.ledger import convert_fx_minor, round_fraction_minor
from spiral_ln.accounting_gym.verifier import (
    compute_mam01_frontier,
    oracle_extraction_solve,
    paired_compare_fsi01,
    rules_only_solve,
    summarize_verified_panel,
    verify_submission,
)

ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILES = (
    "src/spiral_ln/accounting_gym/__init__.py",
    "src/spiral_ln/accounting_gym/ledger.py",
    "src/spiral_ln/accounting_gym/generator.py",
    "src/spiral_ln/accounting_gym/verifier.py",
    "src/spiral_ln/accounting_gym/distillfall_export.py",
    "scripts/verify_accounting_gym.py",
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_receipt() -> dict[str, Any]:
    tr = generate_split("train", 64, seed=20261228)
    dv = generate_split("dev", 32, seed=20261229)
    sl = generate_split("sealed", 32, seed=20261230)
    dis = verify_split_disjointness(tr, dv, sl)

    ora_dv = [verify_submission(r, oracle_extraction_solve(r), mode="symbolic_ledger_assisted") for r in dv]
    rul_dv = [verify_submission(r, rules_only_solve(r), mode="symbolic_ledger_assisted") for r in dv]
    ora_sum = summarize_verified_panel(ora_dv)
    rul_sum = summarize_verified_panel(rul_dv)

    # Balanced-wrong-journal witness
    inv = next(r for r in tr if r["family"] == "sales_invoice_ar" and r["gold"]["action"] == "post")
    bad = oracle_extraction_solve(inv)
    alt = next(a["account_id"] for a in inv["chart_of_accounts"]["accounts"] if a["role"] == "opex")
    bad["journal_entries"][0]["lines"][0]["account_id"] = alt
    bw_ver = verify_submission(inv, bad, mode="neural_only")

    # Rewrite + counterfactual checks
    rw_ok = all(
        verify_submission(make_rewrite_variant(r), oracle_extraction_solve(make_rewrite_variant(r)))["full_correct_close"]
        for r in dv[:16]
    )
    cf_flip_ok = all(
        verify_submission(make_counterfactual_variant(r), oracle_extraction_solve(make_counterfactual_variant(r)))["full_correct_close"]
        and not verify_submission(make_counterfactual_variant(r), oracle_extraction_solve(r))["full_correct_close"]
        for r in dv[:16]
    )

    # Rounding / FX exactness witness
    exact_rounding_ok = (
        round_fraction_minor(5, 2, "ROUND_HALF_EVEN") == 2
        and round_fraction_minor(5, 2, "ROUND_HALF_UP") == 3
        and convert_fx_minor(10000, "USD", "JPY", 155, 1, "ROUND_HALF_EVEN") == 15500
    )

    paired = paired_compare_fsi01(ora_dv, rul_dv)
    frontier = compute_mam01_frontier({"oracle": ora_sum, "rules_only": rul_sum})

    checks = {
        "exact_rounding_and_fx": exact_rounding_ok,
        "strict_split_disjointness": dis["strictly_disjoint"],
        "eight_families_ten_inconsistency_codes": len(SCENARIO_FAMILIES) == 8 and len(INCONSISTENCY_CODES) == 10,
        "oracle_hits_100pct_full_close": ora_sum["full_correct_close_rate"] == 1.0,
        "oracle_zero_false_reconciliation": ora_sum["false_reconciliation_rate"] == 0.0,
        "balanced_wrong_journal_rejected": bool(bw_ver["balanced_entries"] and bw_ver["balanced_wrong_journal"] and not bw_ver["full_correct_close"]),
        "rewrite_preserves_exact_close": rw_ok,
        "counterfactual_flips_exact_close": cf_flip_ok,
        "oracle_dominates_rules_only": paired["candidate_only"] > 0 and paired["baseline_only"] == 0,
        "mam01_admits_oracle": "oracle" in frontier["admissible_arms"],
    }
    if not all(checks.values()):
        raise RuntimeError(f"Verifier check failed: {checks}")

    return {
        "schema": "evalmath.account_inky_01.gym_verifier.v1",
        "campaign_id": CAMPAIGN_ID,
        "evidence_level": "exact finite domain / deterministic engineering replay",
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_sha256": {rel: _sha256_file(ROOT / rel) for rel in SOURCE_FILES},
        "checks": checks,
        "all_checks_pass": all(checks.values()),
        "metrics_dev_32": {
            "oracle_full_close": ora_sum["full_correct_close_rate"],
            "rules_only_full_close": rul_sum["full_correct_close_rate"],
            "rules_only_false_reconciliation": rul_sum["false_reconciliation_rate"],
            "oracle_vs_rules_paired": paired,
            "mam01_recommended": frontier["recommended_release"],
        },
        "note": "Exact synthetic ledger verification; model evaluation receipts are stored separately.",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    receipt = build_receipt()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"all_checks_pass": receipt["all_checks_pass"], "output": str(args.output)}))


if __name__ == "__main__":
    main()
