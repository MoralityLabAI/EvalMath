"""Deterministic tests for ACCOUNT-INKY-01 accounting gym and verifier."""

from __future__ import annotations

import copy
import json
import sys
from fractions import Fraction as Q
from pathlib import Path

import pytest

from spiral_ln.accounting_gym import INCONSISTENCY_CODES, SCENARIO_FAMILIES
from spiral_ln.accounting_gym.distillfall_export import (
    build_distillfall_v1_rows,
    export_verified_distillfall_bundle,
)
from spiral_ln.accounting_gym.generator import (
    PROFILES_BY_SPLIT,
    build_coa,
    generate_split,
    make_counterfactual_variant,
    make_rewrite_variant,
    verify_split_disjointness,
)
from spiral_ln.accounting_gym.ledger import (
    JournalEntry,
    PostingLine,
    check_observable_bundle_consistency,
    convert_fx_minor,
    parse_and_replay_raw_entries,
    replay_ledger,
    round_fraction_minor,
)
from spiral_ln.accounting_gym.verifier import (
    adjust_paired_family_holm,
    build_symbolic_feedback,
    compute_mam01_frontier,
    oracle_extraction_solve,
    paired_compare_fsi01,
    parse_model_json,
    rules_only_solve,
    summarize_verified_panel,
    verify_submission,
)


def test_exact_minor_unit_rounding_and_fx() -> None:
    # Ties to even vs half up vs down
    assert round_fraction_minor(5, 2, "ROUND_HALF_EVEN") == 2
    assert round_fraction_minor(7, 2, "ROUND_HALF_EVEN") == 4
    assert round_fraction_minor(5, 2, "ROUND_HALF_UP") == 3
    assert round_fraction_minor(5, 2, "ROUND_DOWN") == 2
    assert round_fraction_minor(-5, 2, "ROUND_HALF_EVEN") == -2
    assert round_fraction_minor(-5, 2, "ROUND_HALF_UP") == -3

    # Reject bool and float fail-closed
    with pytest.raises(ValueError):
        round_fraction_minor(True, 2, "ROUND_HALF_EVEN")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        PostingLine("10010", "debit", 10.5)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        PostingLine("10010", "debit", True)  # type: ignore[arg-type]

    # Exact FX conversion including JPY (0 decimals)
    assert convert_fx_minor(10000, "USD", "EUR", 92, 100, "ROUND_HALF_EVEN") == 9200
    assert convert_fx_minor(10000, "USD", "JPY", 155, 1, "ROUND_HALF_EVEN") == 15500
    assert convert_fx_minor(100, "USD", "EUR", 105, 100, "ROUND_HALF_EVEN") == 105


def test_balanced_wrong_journal_must_fail() -> None:
    """Explicit core invariant: balance alone NEVER counts as correctness."""
    roots = generate_split("train", 16, seed=101)
    inv_root = next(r for r in roots if r["family"] == "sales_invoice_ar" and r["gold"]["action"] == "post")
    gold = oracle_extraction_solve(inv_root)
    assert verify_submission(inv_root, gold, mode="neural_only")["full_correct_close"] is True

    # 1. Wrong account, STILL balanced!
    bad_acct = copy.deepcopy(gold)
    coa = inv_root["chart_of_accounts"]["accounts"]
    alt_id = next(a["account_id"] for a in coa if a["role"] == "opex")
    bad_acct["journal_entries"][0]["lines"][0]["account_id"] = alt_id
    v1 = verify_submission(inv_root, bad_acct, mode="neural_only")
    assert v1["balanced_entries"] is True
    assert v1["balanced_wrong_journal"] is True
    assert v1["exact_journal_match"] is False
    assert v1["full_correct_close"] is False

    # 2. Wrong period, STILL balanced!
    bad_per = copy.deepcopy(gold)
    bad_per["journal_entries"][0]["period"] = "2099-12"
    v2 = verify_submission(inv_root, bad_per, mode="neural_only")
    assert v2["balanced_entries"] is True
    assert v2["exact_journal_match"] is False
    assert v2["full_correct_close"] is False

    # 3. Wrong entity, STILL balanced!
    bad_ent = copy.deepcopy(gold)
    bad_ent["journal_entries"][0]["entity_id"] = "WRONG-ENT"
    v3 = verify_submission(inv_root, bad_ent, mode="neural_only")
    assert v3["balanced_entries"] is True
    assert v3["exact_journal_match"] is False
    assert v3["full_correct_close"] is False

    # 4. Distractor doc cited, exact journal & statements!
    bad_ref = copy.deepcopy(gold)
    bad_ref["doc_refs"] = sorted(set(bad_ref["doc_refs"]) | {"DOC-MEMO-99"})
    v4 = verify_submission(inv_root, bad_ref, mode="neural_only")
    assert v4["exact_journal_match"] is True
    assert v4["evidence_grounding_exact"] is False
    assert v4["full_correct_close"] is False

    # 5. Wrong self-reported statement in neural_only (aggregation gap!)
    bad_stmt = copy.deepcopy(gold)
    bad_stmt["final_statements"]["total_assets_minor"] += 1
    v5 = verify_submission(inv_root, bad_stmt, mode="neural_only")
    assert v5["exact_journal_match"] is True
    assert v5["replayed_statement_exact"] is True
    assert v5["statement_exact"] is False
    assert v5["aggregation_gap"] is True
    assert v5["full_correct_close"] is False
    # In symbolic_ledger_assisted mode, executable ledger computes the statement cleanly!
    v5_sym = verify_submission(inv_root, bad_stmt, mode="symbolic_ledger_assisted")
    assert v5_sym["statement_exact"] is True
    assert v5_sym["aggregation_gap"] is False
    assert v5_sym["full_correct_close"] is True


def test_reversal_linkage_required() -> None:
    roots = generate_split("train", 80, seed=202)
    rev_root = next(
        (r for r in roots if r["family"] == "accrual_and_reversal" and any(e["reverses_ref"] for e in r["gold"]["journal_entries"])),
        None,
    )
    assert rev_root is not None
    gold = oracle_extraction_solve(rev_root)
    bad = copy.deepcopy(gold)
    for e in bad["journal_entries"]:
        if e["reverses_ref"]:
            e["reverses_ref"] = "JE-WRONG-REF"
    v = verify_submission(rev_root, bad, mode="symbolic_ledger_assisted")
    assert v["balanced_entries"] is True
    assert v["reversals_exact"] is False
    assert v["exact_journal_match"] is False
    assert v["full_correct_close"] is False


def test_false_reconciliation_and_inconsistency_codes() -> None:
    roots = generate_split("dev", 80, seed=303)
    abs_roots = [r for r in roots if r["gold"]["action"] == "abstain"]
    assert len(abs_roots) == 10
    seen_codes = {r["gold"]["inconsistency_code"] for r in abs_roots}
    assert seen_codes == set(INCONSISTENCY_CODES)
    for r in abs_roots:
        # Observable bundle checker catches every negative-control code without gold!
        issues = check_observable_bundle_consistency(r)
        assert len(issues) >= 1, f"Missing observable issue for {r['gold']['inconsistency_code']}"
        # Oracle abstain passes
        assert verify_submission(r, oracle_extraction_solve(r))["full_correct_close"] is True
        # Posting a balanced dummy entry MUST trigger false_reconciliation!
        coa = r["chart_of_accounts"]["accounts"]
        cash_id = next(a["account_id"] for a in coa if a["role"] == "cash")
        rev_id = next(a["account_id"] for a in coa if a["role"] == "revenue")
        fake_post = {
            "action": "post",
            "inconsistency_code": None,
            "doc_refs": [r["documents"][0]["doc_id"]],
            "journal_entries": [{
                "entry_id": "JE-FAKE",
                "entity_id": r["entity_id"],
                "period": r["period"],
                "currency": r["currency"],
                "reverses_ref": None,
                "doc_refs": [r["documents"][0]["doc_id"]],
                "lines": [
                    {"account_id": cash_id, "side": "debit", "amount_minor": 100},
                    {"account_id": rev_id, "side": "credit", "amount_minor": 100},
                ],
            }],
        }
        vf = verify_submission(r, fake_post, mode="symbolic_ledger_assisted")
        assert vf["false_reconciliation"] is True
        assert vf["balanced_wrong_journal"] is True
        assert vf["full_correct_close"] is False
        # Symbolic feedback detects bundle issue neutrally
        ok, errs = build_symbolic_feedback(r, json.dumps(fake_post))
        assert ok is False and len(errs) >= 1


def test_disjointness_rewrites_and_counterfactuals() -> None:
    tr = generate_split("train", 64, seed=11)
    dv = generate_split("dev", 32, seed=22)
    sl = generate_split("sealed", 32, seed=33)
    dis = verify_split_disjointness(tr, dv, sl)
    assert dis["strictly_disjoint"] is True
    for k, ov in dis["overlaps"].items():
        assert ov == {"train_dev": 0, "train_sealed": 0, "dev_sealed": 0}, f"Overlap on {k}: {ov}"

    for r in tr[:16]:
        # Oracle control passes on original, rewrite, and counterfactual
        assert verify_submission(r, oracle_extraction_solve(r))["full_correct_close"] is True
        rw = make_rewrite_variant(r)
        assert rw["gold"]["journal_entries"] == r["gold"]["journal_entries"]
        assert rw["gold"]["final_statements"] == r["gold"]["final_statements"]
        assert verify_submission(rw, oracle_extraction_solve(rw))["full_correct_close"] is True

        cf = make_counterfactual_variant(r)
        assert verify_submission(cf, oracle_extraction_solve(cf))["full_correct_close"] is True
        # Original answer MUST fail counterfactual!
        assert verify_submission(cf, oracle_extraction_solve(r))["full_correct_close"] is False


def test_controls_fsi01_mam01_and_distillfall_export(tmp_path: Path) -> None:
    tr = generate_split("train", 40, seed=44)
    dv = generate_split("dev", 16, seed=55)
    sl = generate_split("sealed", 16, seed=66)

    ora_items = [verify_submission(r, oracle_extraction_solve(r), mode="symbolic_ledger_assisted") for r in dv]
    rul_items = [verify_submission(r, rules_only_solve(r), mode="symbolic_ledger_assisted") for r in dv]
    ora_sum = summarize_verified_panel(ora_items)
    rul_sum = summarize_verified_panel(rul_items)
    assert ora_sum["full_correct_close_rate"] == 1.0
    assert ora_sum["false_reconciliation_rate"] == 0.0
    assert 0.0 < rul_sum["full_correct_close_rate"] < 1.0

    # FSI-01 paired comparison & Holm
    comp = paired_compare_fsi01(ora_items, rul_items)
    assert comp["candidate_only"] > 0 and comp["baseline_only"] == 0
    adj = adjust_paired_family_holm({"oracle_vs_rules": comp})
    assert adj["oracle_vs_rules"]["p_holm"] == comp["p_exact"]

    # MAM-01 non-compensatory floor rejection
    frontier = compute_mam01_frontier({
        "oracle": ora_sum,
        "rules": rul_sum,
        "bad_fast": {
            "full_correct_close_rate": 0.90,
            "evidence_f1_mean": 0.95,
            "false_reconciliation_rate": 0.25,  # violates max 0.05!
            "tokens_per_root": 100.0,
        },
    })
    assert "bad_fast" not in frontier["admissible_arms"]
    assert frontier["recommended_release"] == "oracle"

    # Distillfall v1 export validation + leak blocking
    df_rows = build_distillfall_v1_rows(tr)
    assert len(df_rows) == 40
    assert all(x["action"] in ("route", "abstain") for x in df_rows)
    with pytest.raises(ValueError):
        build_distillfall_v1_rows(dv)  # non-train blocked!

    distillfall_root = Path(r"C:\Users\patri\.gemini\antigravity\scratch\Distillfall")
    if distillfall_root.exists():
        sys.path.insert(0, str(distillfall_root))
        import distillfall as df_mod  # type: ignore[import-not-found]
        for row in df_rows:
            assert df_mod._reviewed_example(row), f"Failed distillfall._reviewed_example on {row['root_id']}"

    exp = export_verified_distillfall_bundle(
        tmp_path / "df_exp",
        train_roots=tr,
        verified_traces=[{"root_id": tr[0]["root_id"], "split": "train", "ledger_verified_full_close": True, "trace_source": "test", "mode": "symbolic_ledger_assisted"}],
        dev_roots=dv,
        sealed_roots=sl,
    )
    assert exp["zero_dev_sealed_leakage_verified"] is True
    assert exp["counts"]["distillfall_v1_decision_rows"] == 40
    assert exp["counts"]["verified_sft_traces"] == 1


def test_parse_model_json_strict() -> None:
    obj, err = parse_model_json('```json\n{"action":"abstain","doc_refs":[]}\n```')
    assert err is None and obj == {"action": "abstain", "doc_refs": []}
    obj2, err2 = parse_model_json('{"amount": NaN}')
    assert obj2 is None and err2 is not None
