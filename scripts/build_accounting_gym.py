"""Build the ACCOUNT-INKY-01 5,000 train / 500 dev / 500 sealed disjoint datasets.

Outputs:
  - Private/local dataset bundle (`--out-dir`, default scratch `account_inky_01_data`):
      * `train_5000.jsonl`
      * `dev_500.jsonl`
      * `sealed_500_PRIVATE.jsonl` (strictly kept OUT of Git!)
      * `distillfall_base_export/` (5,000 verified train-only `distillfall.v1` decisions)
  - Repo-safe manifests (`--manifest-dir`, default `output/accounting_gym`):
      * `pinned_manifest.json` (upstream SHAs, licenses, tokenizer hashes, split params)
      * `sealed_manifest_hashes.json` (SHA-256 hashes ONLY — zero sealed records!)
      * `dataset_stats.json` (exact family/currency/disjointness stats + controls baseline)
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

from spiral_ln.accounting_gym import (
    CAMPAIGN_ID,
    EVALMATH_BASE_COMMIT,
    FREE_INTELLECT4_MODEL,
    FREE_TINKER_MODEL,
    INCONSISTENCY_CODES,
    PINNED_UPSTREAM,
    SCENARIO_FAMILIES,
    TOKENIZER_PINS,
)
from spiral_ln.accounting_gym.distillfall_export import export_verified_distillfall_bundle
from spiral_ln.accounting_gym.generator import (
    generate_split,
    make_counterfactual_variant,
    make_rewrite_variant,
    verify_split_disjointness,
)
from spiral_ln.accounting_gym.ledger import canonical_json, sha256_json
from spiral_ln.accounting_gym.verifier import (
    oracle_extraction_solve,
    rules_only_solve,
    summarize_verified_panel,
    verify_submission,
)

DEFAULT_OUT = Path(r"C:\Users\patri\.gemini\antigravity\scratch\account_inky_01_data")
DEFAULT_MANIFEST = Path(__file__).resolve().parents[1] / "output" / "accounting_gym"


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> str:
    h = hashlib.sha256()
    with path.open("wb") as fh:
        for r in rows:
            line = (canonical_json(r) + "\n").encode("utf-8")
            fh.write(line)
            h.update(line)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--manifest-dir", type=Path, default=DEFAULT_MANIFEST)
    ap.add_argument("--train-n", type=int, default=5000)
    ap.add_argument("--dev-n", type=int, default=500)
    ap.add_argument("--sealed-n", type=int, default=500)
    ap.add_argument("--seed", type=int, default=20261228)
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    args.manifest_dir.mkdir(parents=True, exist_ok=True)

    train_roots = generate_split("train", args.train_n, seed=args.seed + 11)
    dev_roots = generate_split("dev", args.dev_n, seed=args.seed + 22)
    sealed_roots = generate_split("sealed", args.sealed_n, seed=args.seed + 33)

    disjoint = verify_split_disjointness(train_roots, dev_roots, sealed_roots)
    if not disjoint["strictly_disjoint"]:
        raise RuntimeError(f"Disjointness violation detected: {disjoint}")

    # Verify oracle extraction hits 100.0% full close across ALL 6,000 roots (zero broken roots!)
    oracle_stats = {}
    rules_stats = {}
    for split_name, rs in (("train", train_roots), ("dev", dev_roots), ("sealed", sealed_roots)):
        ora = [verify_submission(r, oracle_extraction_solve(r), mode="symbolic_ledger_assisted") for r in rs]
        ora_sum = summarize_verified_panel(ora)
        if ora_sum["full_correct_close_rate"] != 1.0:
            raise RuntimeError(f"Oracle control failed on {split_name}: {ora_sum}")
        oracle_stats[split_name] = {
            "n": ora_sum["n"],
            "full_correct_close_rate": ora_sum["full_correct_close_rate"],
            "exact_journal_accuracy": ora_sum["exact_journal_accuracy"],
            "false_reconciliation_rate": ora_sum["false_reconciliation_rate"],
        }
        # Only report rules_only stats on train & dev (never inspect sealed error profile beyond oracle check)
        if split_name != "sealed":
            rul = [verify_submission(r, rules_only_solve(r), mode="symbolic_ledger_assisted") for r in rs]
            rul_sum = summarize_verified_panel(rul)
            rules_stats[split_name] = rul_sum

    # Verify rewrite + counterfactual pairs on dev (sample 160 for joint eval pool)
    dev_rw = [make_rewrite_variant(r, seed=args.seed + i) for i, r in enumerate(dev_roots)]
    dev_cf = [make_counterfactual_variant(r) for r in dev_roots]
    for rw, cf, orig in zip(dev_rw, dev_cf, dev_roots):
        assert verify_submission(rw, oracle_extraction_solve(rw), mode="symbolic_ledger_assisted")["full_correct_close"]
        assert verify_submission(cf, oracle_extraction_solve(cf), mode="symbolic_ledger_assisted")["full_correct_close"]
        assert not verify_submission(cf, oracle_extraction_solve(orig), mode="symbolic_ledger_assisted")["full_correct_close"]

    tr_sha = _write_jsonl(args.out_dir / "train_5000.jsonl", train_roots)
    dv_sha = _write_jsonl(args.out_dir / "dev_500.jsonl", dev_roots)
    dv_rw_sha = _write_jsonl(args.out_dir / "dev_500_rewrites.jsonl", dev_rw)
    dv_cf_sha = _write_jsonl(args.out_dir / "dev_500_counterfactuals.jsonl", dev_cf)
    sl_sha = _write_jsonl(args.out_dir / "sealed_500_PRIVATE.jsonl", sealed_roots)

    # Export verified base Distillfall v1 decision ledger (train-only, zero dev/sealed leakage!)
    df_manifest = export_verified_distillfall_bundle(
        args.out_dir / "distillfall_base_export",
        train_roots=train_roots,
        verified_traces=[],
        dev_roots=dev_roots,
        sealed_roots=sealed_roots,
    )

    # Write repo-safe sealed hashes ONLY (zero sealed content!)
    sealed_hashes = {
        "schema": "evalmath.account_inky_01.sealed_hashes.v1",
        "campaign_id": CAMPAIGN_ID,
        "status": "SEALED_PRESERVED_UNOPENED",
        "count": len(sealed_roots),
        "bundle_file_sha256": sl_sha,
        "root_hashes": [
            {
                "root_id": r["root_id"],
                "transaction_graph_sha256": r["transaction_graph_sha256"],
                "closing_state_sha256": r["gold"]["closing_state_sha256"],
            }
            for r in sealed_roots
        ],
    }
    sealed_hashes["manifest_sha256"] = sha256_json(sealed_hashes["root_hashes"])
    (args.manifest_dir / "sealed_manifest_hashes.json").write_text(
        json.dumps(sealed_hashes, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )

    pinned_manifest = {
        "schema": "evalmath.account_inky_01.pinned_manifest.v1",
        "campaign_id": CAMPAIGN_ID,
        "evalmath_base_commit": EVALMATH_BASE_COMMIT,
        "seed": args.seed,
        "models": {
            "free_tinker_student_base": FREE_TINKER_MODEL,
            "free_intellect4_teacher": FREE_INTELLECT4_MODEL,
            "tokenizer_pins": TOKENIZER_PINS,
        },
        "pinned_upstream": PINNED_UPSTREAM,
        "scenario_families": list(SCENARIO_FAMILIES),
        "inconsistency_codes": list(INCONSISTENCY_CODES),
        "split_file_sha256": {
            "train_5000.jsonl": tr_sha,
            "dev_500.jsonl": dv_sha,
            "dev_500_rewrites.jsonl": dv_rw_sha,
            "dev_500_counterfactuals.jsonl": dv_cf_sha,
            "sealed_500_PRIVATE.jsonl": sl_sha,
        },
        "split_file_bytes": {
            "train_5000.jsonl": (args.out_dir / "train_5000.jsonl").stat().st_size,
            "dev_500.jsonl": (args.out_dir / "dev_500.jsonl").stat().st_size,
            "dev_500_rewrites.jsonl": (args.out_dir / "dev_500_rewrites.jsonl").stat().st_size,
            "dev_500_counterfactuals.jsonl": (args.out_dir / "dev_500_counterfactuals.jsonl").stat().st_size,
            "sealed_500_PRIVATE.jsonl": (args.out_dir / "sealed_500_PRIVATE.jsonl").stat().st_size,
        },
    }
    (args.manifest_dir / "pinned_manifest.json").write_text(
        json.dumps(pinned_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )

    stats = {
        "schema": "evalmath.account_inky_01.dataset_stats.v1",
        "campaign_id": CAMPAIGN_ID,
        "disjointness": disjoint,
        "families": {
            sp: dict(Counter(r["family"] for r in rs))
            for sp, rs in (("train", train_roots), ("dev", dev_roots), ("sealed", sealed_roots))
        },
        "currencies": {
            sp: dict(Counter(r["currency"] for r in rs))
            for sp, rs in (("train", train_roots), ("dev", dev_roots), ("sealed", sealed_roots))
        },
        "rounding_policies": {
            sp: dict(Counter(r["policy"]["rounding_policy"] for r in rs))
            for sp, rs in (("train", train_roots), ("dev", dev_roots), ("sealed", sealed_roots))
        },
        "oracle_control": oracle_stats,
        "rules_only_control_train_dev": rules_stats,
        "distillfall_base_export": df_manifest["counts"],
    }
    (args.manifest_dir / "dataset_stats.json").write_text(
        json.dumps(stats, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps({
        "status": "OK",
        "bytes": pinned_manifest["split_file_bytes"],
        "strictly_disjoint": disjoint["strictly_disjoint"],
        "oracle_control": oracle_stats,
        "dev_rules_only_full_close": rules_stats["dev"]["full_correct_close_rate"],
        "dev_rules_only_false_rec": rules_stats["dev"]["false_reconciliation_rate"],
        "sealed_manifest_sha256": sealed_hashes["manifest_sha256"],
    }, indent=2))


if __name__ == "__main__":
    main()
