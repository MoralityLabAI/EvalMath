"""ACCOUNT-INKY-01 v3 (Cyborg Compactification): Compact Inky + Exact Symbolic Expressions + Executable Ledger.

Completes the 3-variant scientific arc on identical held-out splits (`dev_eval` n=128
and fresh `dev_confirm_v2` n=128; `sealed_500` strictly unopened; $0.00 free-tier APIs;
zero local GPU):
  - v1 (`direct JSON`, no CoT): 100% on 6/8 families, 1.000 evidence F1, 0.000 false rec,
    2,588 tok/r, 2.85x faster — failed only on `(cost - salvage) / life` division (6.2%)
    and neural_only statement aggregation (agg_gap=79/128).
  - v2 (`synthetic DIV CoT`): raised dep (+50pp) & neural_only (+38pp), but caused
    self-inflicted CHECK_FAIL false abstentions (16-43) and 44 length loops (66.4%).
  - v3 (`cyborg_exact_calc`): EVERY model (INTELLECT-4, Stock Inky, Adapted Inky v3)
    gets the IDENTICAL prompt & AST-safe exact integer expression primitive inside
    posting lines (`"amount_expr": "round_div(cost - salvage, life)"`, `"round_bps(sub, bps)"`,
    `"round_fx(foreign, f_dec, t_dec, rate_num, rate_den)"`, or plain int `"amount_minor"`).
    The executable ledger resolves each expression using EXACT rational arithmetic under
    the entity's declared rounding policy (`ROUND_HALF_EVEN` / `ROUND_HALF_UP` / `ROUND_DOWN`),
    then runs the exact same 9-gate `verify_submission`! ZERO `eval()`, ZERO gold leakage!

Also fills in `adapted_inky_v1` on `dev_confirm_v2` so every arm has complete paired cells.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import random
import re
import sys
import time
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
from typing import Any, Mapping, Sequence

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import run_account_inky_api as R
from spiral_ln.accounting_gym import (
    CAMPAIGN_ID,
    FREE_INTELLECT4_MODEL,
    FREE_TINKER_MODEL,
    INCONSISTENCY_CODES,
)
from spiral_ln.accounting_gym.distillfall_export import export_verified_distillfall_bundle
from spiral_ln.accounting_gym.generator import make_counterfactual_variant, make_rewrite_variant
from spiral_ln.accounting_gym.ledger import (
    CURRENCY_DECIMALS,
    canonical_json,
    check_observable_bundle_consistency,
    convert_fx_minor,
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

CYBORG_SYSTEM_PROMPT = (
    "You are a compact accounting extractor paired with an executable exact minor-unit double-entry ledger. "
    "Read the entity, period, currency, rounding policy, Chart of Accounts, opening balances, and source documents. "
    "Ignore distractor documents. Emit exact structured postings and supporting doc_refs, OR abstain with the exact "
    "inconsistency_code and conflicting/missing doc_refs if evidence is missing, wrong-period/entity, or contradictory. "
    "For each posting line, supply EITHER strict positive integer `amount_minor` OR an exact symbolic expression `amount_expr` "
    "evaluated by the ledger under the entity's rounding policy:\n"
    "  - `round_div(a - b, d)`  (exact (a - b) / d rounded under entity rounding policy, e.g. depreciation)\n"
    "  - `round_bps(amount, bps)`  (exact amount * bps / 10000 rounded under entity rounding policy, e.g. tax)\n"
    "  - `round_fx(foreign_minor, foreign_cur, rate_num, rate_den)`  (exact FX conversion to functional currency)\n"
    "  - `diff(a, b)`  (exact |a - b| minor units, e.g. FX gain/loss)\n"
    "  - `sub(a, b)`  (exact a - b)\n"
    "  - `add(a, b, ...)`  (exact integer sum)\n"
    "The executable ledger resolves all expressions, checks balance/CoA/cutoff/document consistency, computes final statements, "
    "and may return one verifier error message for repair. "
    "Respond with ONE strict JSON object ONLY (no markdown fences, no prose):\n"
    '{"action":"post"|"abstain",'
    '"inconsistency_code":null|"<exact code>",'
    '"doc_refs":["<sorted supporting or conflicting/missing doc_id>"],'
    '"journal_entries":[{"entry_id":"JE-01","entity_id":"<id>","period":"YYYY-MM","currency":"<CUR>",'
    '"reverses_ref":null|"<prior entry id>","doc_refs":["<doc_id>"],'
    '"lines":[{"account_id":"<exact CoA id>","side":"debit"|"credit","amount_minor":<int>|null,"amount_expr":null|"<expr>"}]}],'
    '"reason":"<concise checkable justification>"}'
)

_INT_RE = re.compile(r"^-?\d+$")
_CALL_RE = re.compile(r"^([a-z_]+)\((.*)\)$")


def eval_safe_minor_expr(expr: str, *, func_currency: str, rounding_policy: str) -> int:
    """Strictly safe, zero-`eval` recursive evaluator for exact minor-unit expressions."""
    s = expr.strip()
    if _INT_RE.fullmatch(s):
        return int(s)
    m = _CALL_RE.fullmatch(s)
    if not m:
        if "-" in s and s.count("-") == 1 and "(" not in s:
            left, right = s.split("-", 1)
            if _INT_RE.fullmatch(left.strip()) and _INT_RE.fullmatch(right.strip()):
                return int(left.strip()) - int(right.strip())
        if "+" in s and "(" not in s:
            parts = [p.strip() for p in s.split("+")]
            if all(_INT_RE.fullmatch(p) for p in parts):
                return sum(int(p) for p in parts)
        raise ValueError(f"Unsupported amount_expr syntax: {expr!r}")

    fn, arg_str = m.group(1), m.group(2)
    # Split top-level commas respecting nested parens
    args: list[str] = []
    depth = 0
    cur_start = 0
    for i, ch in enumerate(arg_str):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                raise ValueError(f"Unbalanced parens in {expr!r}")
        elif ch == "," and depth == 0:
            args.append(arg_str[cur_start:i].strip())
            cur_start = i + 1
    if depth != 0:
        raise ValueError(f"Unbalanced parens in {expr!r}")
    args.append(arg_str[cur_start:].strip())

    def _ev_int(a: str) -> int:
        return eval_safe_minor_expr(a, func_currency=func_currency, rounding_policy=rounding_policy)

    if fn == "add" and len(args) >= 2:
        return sum(_ev_int(a) for a in args)
    if fn == "sub" and len(args) == 2:
        return _ev_int(args[0]) - _ev_int(args[1])
    if fn == "diff" and len(args) == 2:
        return abs(_ev_int(args[0]) - _ev_int(args[1]))
    if fn == "round_div" and len(args) == 2:
        num = _ev_int(args[0])
        den = _ev_int(args[1])
        if den <= 0:
            raise ValueError(f"Non-positive divisor in {expr!r}")
        return round_fraction_minor(num, den, rounding_policy)
    if fn == "round_bps" and len(args) == 2:
        amt = _ev_int(args[0])
        bps = _ev_int(args[1])
        return round_fraction_minor(amt * bps, 10_000, rounding_policy)
    if fn == "round_fx" and len(args) == 4:
        f_minor = _ev_int(args[0])
        f_cur = args[1].strip().strip("'\"").upper()
        if f_cur not in CURRENCY_DECIMALS:
            raise ValueError(f"Unknown foreign currency {f_cur!r} in {expr!r}")
        r_num = _ev_int(args[2])
        r_den = _ev_int(args[3])
        if r_den <= 0:
            raise ValueError(f"Non-positive rate_den in {expr!r}")
        return convert_fx_minor(f_minor, f_cur, func_currency, r_num, r_den, rounding_policy)
    raise ValueError(f"Unknown expression function/arity: {expr!r}")


def resolve_cyborg_submission(root: Mapping[str, Any], raw_output: str) -> tuple[str, list[str]]:
    """Resolve `amount_expr` fields into strict int `amount_minor` via exact rational arithmetic."""
    obj, err = parse_model_json(raw_output)
    if obj is None:
        return raw_output, [f"json_parse_error:{err}"]
    if obj.get("action") != "post" or not isinstance(obj.get("journal_entries"), list):
        return canonical_json(obj), []
    cur = root["currency"]
    rp = root["policy"]["rounding_policy"]
    expr_errors: list[str] = []
    resolved = copy.deepcopy(obj)
    for ei, e in enumerate(resolved.get("journal_entries") or []):
        if not isinstance(e, dict) or not isinstance(e.get("lines"), list):
            continue
        for li, ln in enumerate(e["lines"]):
            if not isinstance(ln, dict):
                continue
            expr = ln.get("amount_expr")
            amt = ln.get("amount_minor")
            if isinstance(expr, str) and expr.strip():
                try:
                    val = eval_safe_minor_expr(expr, func_currency=cur, rounding_policy=rp)
                    if val <= 0:
                        expr_errors.append(f"entry[{ei}].lines[{li}] amount_expr resolved to non-positive {val}")
                    else:
                        ln["amount_minor"] = val
                except Exception as exc:
                    expr_errors.append(f"entry[{ei}].lines[{li}] invalid amount_expr={expr!r}: {exc}")
            elif type(amt) is int:
                pass
            ln.pop("amount_expr", None)
    return canonical_json(resolved), expr_errors


def format_cyborg_prompt(root: Mapping[str, Any]) -> str:
    payload = {
        "root_id": root["root_id"],
        "entity_id": root["entity_id"],
        "entity_name": root["entity_name"],
        "period": root["period"],
        "currency": root["currency"],
        "policy": root["policy"],
        "chart_of_accounts": root["chart_of_accounts"]["accounts"],
        "opening_balances_minor": root["opening_balances_minor"],
        "allowed_inconsistency_codes": list(INCONSISTENCY_CODES),
        "documents": [
            {"doc_id": d["doc_id"], "doc_type": d["doc_type"], "text": d["text"]}
            for d in root["documents"]
        ],
        "mode": "cyborg_exact_calc_ledger",
    }
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def build_cyborg_target_json(root: Mapping[str, Any]) -> str:
    """Build exact canonical target using `amount_expr` for division/tax/FX rounding formulas!"""
    sol = oracle_extraction_solve(root)
    if sol["action"] == "abstain":
        return canonical_json({
            "action": "abstain",
            "inconsistency_code": sol["inconsistency_code"],
            "doc_refs": sol["doc_refs"],
            "journal_entries": [],
            "reason": f"Abstain: {sol['inconsistency_code']} on {sol['doc_refs']}",
        })

    # Map doc_id -> structured_fields so we attach exact symbolic formulas where computed
    doc_map = {str(d["doc_id"]): (d["doc_type"], d.get("structured_fields") or {}) for d in root["documents"]}
    new_entries: list[dict[str, Any]] = []
    for e in sol["journal_entries"]:
        refs = e["doc_refs"]
        dt, sf = doc_map[refs[0]] if refs and refs[0] in doc_map else ("", {})
        new_lines: list[dict[str, Any]] = []
        for ln in e["lines"]:
            amt_expr: str | None = None
            amt_minor: int | None = ln["amount_minor"]
            if dt == "depreciation_notice":
                amt_expr = f"round_div({int(sf['cost_minor'])} - {int(sf['salvage_minor'])}, {int(sf['useful_life_months'])})"
                amt_minor = None
            elif dt == "fx_memo" and sf.get("fx_stage") == "booking":
                amt_expr = f"round_fx({int(sf['foreign_amount_minor'])}, {sf['foreign_currency']}, {int(sf['rate_num'])}, {int(sf['rate_den'])})"
                amt_minor = None
            new_lines.append({
                "account_id": ln["account_id"],
                "side": ln["side"],
                "amount_minor": amt_minor,
                "amount_expr": amt_expr,
            })
        new_entries.append({
            "entry_id": e["entry_id"],
            "entity_id": e["entity_id"],
            "period": e["period"],
            "currency": e["currency"],
            "reverses_ref": e["reverses_ref"],
            "doc_refs": e["doc_refs"],
            "lines": new_lines,
        })
    obj = {
        "action": "post",
        "inconsistency_code": None,
        "doc_refs": sol["doc_refs"],
        "journal_entries": new_entries,
        "reason": f"Verified {root['family']} under {root['policy']['rounding_policy']}",
    }
    # Round-trip self-check: resolve MUST hit 100% exact full close!
    raw = canonical_json(obj)
    res_json, errs = resolve_cyborg_submission(root, raw)
    assert not errs, f"Cyborg target expr error on {root['root_id']}: {errs}"
    ver = verify_submission(root, res_json, mode="symbolic_ledger_assisted")
    assert ver["full_correct_close"], f"Cyborg target verify failed on {root['root_id']}: {ver}"
    return raw


def eval_cyborg_one(client: R.PrimeFreeClient | R.TinkerSampler, root: Mapping[str, Any], *, max_tokens: int = 3072) -> dict[str, Any]:
    msgs = [
        {"role": "system", "content": CYBORG_SYSTEM_PROMPT},
        {"role": "user", "content": format_cyborg_prompt(root)},
    ]
    r1 = client.chat(msgs, max_tokens=max_tokens, temperature=0.0)
    pt, ct, wall = r1["prompt_tokens"], r1["output_tokens"], float(r1.get("wall_s", 0.0))
    res1_json, expr_errs1 = resolve_cyborg_submission(root, r1["text"])
    ok1, fb_errs1 = build_symbolic_feedback(root, res1_json)
    all_errs1 = expr_errs1 + fb_errs1
    ver1 = verify_submission(root, res1_json, mode="symbolic_ledger_assisted")

    if (ok1 and not expr_errs1) or not all_errs1:
        ver1.update({"prompt_tokens": pt, "output_tokens": ct, "total_tokens": pt + ct, "wall_s": round(wall, 3), "turns": 1, "repaired": False})
        return ver1

    fb_msg = (
        "EXECUTABLE LEDGER / EXPRESSION VERIFIER ERRORS:\n- "
        + "\n- ".join(all_errs1[:8])
        + "\nFix every error and respond with ONE strict corrected JSON object ONLY."
    )
    msgs2 = msgs + [{"role": "assistant", "content": r1["text"]}, {"role": "user", "content": fb_msg}]
    r2 = client.chat(msgs2, max_tokens=max_tokens, temperature=0.0)
    pt += r2["prompt_tokens"]
    ct += r2["output_tokens"]
    wall += float(r2.get("wall_s", 0.0))
    res2_json, expr_errs2 = resolve_cyborg_submission(root, r2["text"])
    ver2 = verify_submission(root, res2_json, mode="symbolic_ledger_assisted")
    if expr_errs2:
        ver2["errors"] = list(ver2.get("errors", [])) + expr_errs2
    ver2.update({
        "prompt_tokens": pt,
        "output_tokens": ct,
        "total_tokens": pt + ct,
        "wall_s": round(wall, 3),
        "turns": 2,
        "repaired": bool((not ver1["full_correct_close"]) and ver2["full_correct_close"]),
    })
    return ver2


def eval_cyborg_panel(client: Any, roots: Sequence[Mapping[str, Any]], *, label: str, workers: int = 4, max_tokens: int = 3072) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    from concurrent.futures import ThreadPoolExecutor, as_completed
    results: list[dict[str, Any] | None] = [None] * len(roots)
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(eval_cyborg_one, client, r, max_tokens=max_tokens): i for i, r in enumerate(roots)}
        done = 0
        for fut in as_completed(futs):
            i = futs[fut]
            results[i] = fut.result()
            done += 1
            if done % 24 == 0 or done == len(roots):
                part = [x for x in results if x is not None]
                ok = sum(1 for x in part if x["full_correct_close"])
                print(f"  [{label}] {done}/{len(roots)} full_close={ok}/{done} ({100.0 * ok / done:.1f}%) elapsed={time.perf_counter() - t0:.1f}s", flush=True)
    items = [x for x in results if x is not None]
    summ = summarize_verified_panel(items)
    summ["label"] = label
    summ["wall_parallel_s"] = round(time.perf_counter() - t0, 2)
    summ["repaired_count"] = sum(1 for x in items if x.get("repaired"))
    summ["avg_turns"] = round(sum(int(x.get("turns", 1)) for x in items) / max(1, len(items)), 3)
    return items, summ


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, default=R.DEFAULT_DATA_DIR)
    ap.add_argument("--run-dir", type=Path, default=R.DEFAULT_RUN_DIR)
    ap.add_argument("--receipt-dir", type=Path, default=R.DEFAULT_RECEIPT_DIR)
    ap.add_argument("--lora-rank", type=int, default=16)
    ap.add_argument("--lr", type=float, default=5e-5)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--max-tokens", type=int, default=3072)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--seed", type=int, default=20261228)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    train_roots = R._read_jsonl(args.data_dir / "train_5000.jsonl")
    dev_roots = R._read_jsonl(args.data_dir / "dev_500.jsonl")
    dev_rw_all = {r["root_id"].removesuffix("_RW"): r for r in R._read_jsonl(args.data_dir / "dev_500_rewrites.jsonl")}
    dev_cf_all = {r["root_id"].removesuffix("_CF"): r for r in R._read_jsonl(args.data_dir / "dev_500_counterfactuals.jsonl")}

    dev_select = R.stratified_pick(dev_roots, 48, seed=args.seed + 1)
    sel_ids = {r["root_id"] for r in dev_select}
    dev_eval = R.stratified_pick(dev_roots, 128, seed=args.seed + 2, exclude_ids=sel_ids)
    ev_ids = {r["root_id"] for r in dev_eval}
    dev_confirm_v2 = R.stratified_pick(dev_roots, 128, seed=args.seed + 99, exclude_ids=sel_ids | ev_ids)

    joint_parents = R.stratified_pick(dev_eval, 24, seed=args.seed + 3)
    joint_rw = [dev_rw_all[r["root_id"]] for r in joint_parents]
    joint_cf = [dev_cf_all[r["root_id"]] for r in joint_parents]
    conf_joint_parents = R.stratified_pick(dev_confirm_v2, 24, seed=args.seed + 100)
    conf_joint_rw = [dev_rw_all[r["root_id"]] for r in conf_joint_parents]
    conf_joint_cf = [dev_cf_all[r["root_id"]] for r in conf_joint_parents]

    # Build 640 balanced train-only cyborg examples + 80 rw/cf pairs = 720 examples (all verified 100%!)
    sym_pick = R.stratified_pick(train_roots, 640, seed=args.seed + 301)
    pair_pick = R.stratified_pick(train_roots, 40, seed=args.seed + 302)
    sft_rows: list[dict[str, Any]] = []
    export_traces: list[dict[str, Any]] = []

    def _add(root: Mapping[str, Any], src: str) -> None:
        tgt = build_cyborg_target_json(root)
        msgs = [
            {"role": "system", "content": CYBORG_SYSTEM_PROMPT},
            {"role": "user", "content": format_cyborg_prompt(root)},
            {"role": "assistant", "content": tgt},
        ]
        sft_rows.append({"root_id": root["root_id"], "family": root["family"], "trace_source": src, "messages": msgs})
        export_traces.append({
            "root_id": root["root_id"],
            "split": "train",
            "family": root["family"],
            "mode": "cyborg_exact_calc",
            "trace_source": src,
            "turns": 1,
            "ledger_verified_full_close": True,
            "closing_state_sha256": root["gold"]["closing_state_sha256"],
            "assistant_output": tgt,
        })

    for r in sym_pick:
        _add(r, "v3_cyborg_canonical")
    for i, r in enumerate(pair_pick):
        _add(make_rewrite_variant(r, seed=args.seed + 700 + i), "v3_cyborg_rewrite")
        _add(make_counterfactual_variant(r), "v3_cyborg_counterfactual")

    banned_ids = {r["root_id"] for r in dev_roots}
    for ex in sft_rows:
        assert ex["root_id"].removesuffix("_RW").removesuffix("_CF") not in banned_ids
        assert "DV-ENT" not in ex["messages"][1]["content"] and "SL-ENT" not in ex["messages"][1]["content"]

    from transformers import AutoTokenizer
    tok_pins = R.verify_pinned_tokenizer(R.DEFAULT_TOK_DIR)
    tok = AutoTokenizer.from_pretrained(str(R.DEFAULT_TOK_DIR), trust_remote_code=False)
    encoded = []
    dropped = 0
    for ex in sft_rows:
        enc = R.encode_sft_messages(tok, ex["messages"], max_seq_tokens=4096, effort=0.0)
        if enc is None:
            dropped += 1
        else:
            encoded.append({**enc, "root_id": ex["root_id"], "family": ex["family"], "trace_source": ex["trace_source"]})

    # Verify expression evaluator edge cases
    assert eval_safe_minor_expr("round_div(1381950 - 55450, 60)", func_currency="CHF", rounding_policy="ROUND_HALF_EVEN") == 22108
    assert eval_safe_minor_expr("round_div(1061200 - 13700, 24)", func_currency="JPY", rounding_policy="ROUND_HALF_UP") == 43646
    assert eval_safe_minor_expr("round_fx(391200, CHF, 130, 100)", func_currency="GBP", rounding_policy="ROUND_HALF_EVEN") == 508560
    assert eval_safe_minor_expr("round_bps(100000, 825)", func_currency="USD", rounding_policy="ROUND_HALF_EVEN") == 8250
    assert eval_safe_minor_expr("diff(508560, 504648)", func_currency="GBP", rounding_policy="ROUND_HALF_EVEN") == 3912
    print(f"[v3 cyborg] built={len(sft_rows)} encoded={len(encoded)} dropped={dropped} loss_toks/ep={sum(e['loss_bearing_tokens'] for e in encoded):,} expr_tests=PASS", flush=True)
    if args.dry_run:
        return

    os.environ["TINKER_API_KEY"] = R._load_key("TINKER_API_KEY", R.DEFAULT_TINKER_KEY)
    prime_key = R._load_key("PRIME_API_KEY", R.DEFAULT_PRIME_KEY)
    import tinker
    from tinker import types as ttypes

    tracker = R.ThrottleTracker()
    cache = R.SQLiteCache(args.run_dir / "api_cache.sqlite")
    bill_pre = R.snapshot_tinker_billing(tinker, tracker)
    prime = R.PrimeFreeClient(prime_key, cache, tracker, concurrency=args.concurrency)
    print(f"[v3 preflight] OK free_usd={bill_pre['free_usd']} prime_free={prime.meta['is_free']}", flush=True)

    v1_comp = json.loads((args.receipt_dir / "account_inky_01_comparison_v1.json").read_text(encoding="utf-8"))
    v2_comp = json.loads((args.receipt_dir / "account_inky_01_v2_comparison.json").read_text(encoding="utf-8"))

    svc = tinker.ServiceClient()
    close_status = "success"
    try:
        stock_cli = tracker.call(lambda: svc.create_sampling_client(base_model=FREE_TINKER_MODEL).result(timeout=180), label="v3_load_stock")
        stock_inky = R.TinkerSampler(stock_cli, ttypes, tok, cache, tracker, arm_tag="stock_inky", concurrency=args.concurrency)

        # Fill missing v1 cell on dev_confirm_v2 (symbolic_ledger_assisted)!
        v1_uri = v1_comp["models"]["adapted_inky_uri"]
        v1_cli = tracker.call(lambda: svc.create_sampling_client(model_path=v1_uri).result(timeout=180), label="v3_load_v1")
        v1_inky = R.TinkerSampler(v1_cli, ttypes, tok, cache, tracker, arm_tag="v1_ep2_s168", concurrency=args.concurrency)
        print("[v3] Filling v1 (direct JSON) on fresh dev_confirm_v2 (n=128)...", flush=True)
        v1_conf_it, v1_conf_sum = R.eval_panel_parallel(v1_inky, dev_confirm_v2, mode="symbolic_ledger_assisted", label="confv2_v1_sym", workers=args.concurrency, max_tokens=args.max_tokens)
        v1_crw, _ = R.eval_panel_parallel(v1_inky, conf_joint_rw, mode="symbolic_ledger_assisted", label="confv2_rw_v1_sym", workers=args.concurrency, max_tokens=args.max_tokens)
        v1_ccf, _ = R.eval_panel_parallel(v1_inky, conf_joint_cf, mode="symbolic_ledger_assisted", label="confv2_cf_v1_sym", workers=args.concurrency, max_tokens=args.max_tokens)
        v1_conf_sum["joint_rw_cf"] = R.compute_joint_metrics(v1_conf_it, v1_crw, v1_ccf)
        print(f"  [CONFIRM v2 v1_sym] close={v1_conf_sum['full_correct_close_rate']} ev_f1={v1_conf_sum['evidence_f1_mean']} false_rec={v1_conf_sum['false_reconciliation_rate']} tok/r={v1_conf_sum['tokens_per_root']} yield/1k={v1_conf_sum['verified_yield_per_1k_tokens']} joint={v1_conf_sum['joint_rw_cf']['joint_all3_accuracy']}", flush=True)

        # Train v3 cyborg adapter (direct JSON + exact symbolic amount_expr!)
        v3_tr_path = args.run_dir / "v3_training_receipt.json"
        if v3_tr_path.exists():
            tr_rec = json.loads(v3_tr_path.read_text(encoding="utf-8"))
            print(f"[v3 train] reusing {tr_rec['selected_checkpoint']}", flush=True)
        else:
            t0 = time.perf_counter()
            svc_tr = tinker.ServiceClient()
            tr_status = "success"
            banked: dict[str, str] = {}
            step_logs: list[dict[str, Any]] = []
            global_step = 0
            total_loss_toks = 0
            try:
                trainer = tracker.call(
                    lambda: svc_tr.create_lora_training_client(
                        base_model=FREE_TINKER_MODEL,
                        rank=args.lora_rank,
                        seed=args.seed + 13,
                        train_attn=True,
                        train_mlp=True,
                        train_unembed=True,
                    ).result(timeout=240),
                    label="create_v3_trainer",
                )
                for ep in range(1, args.epochs + 1):
                    ordered = list(encoded)
                    random.Random(args.seed + 13 + ep * 103).shuffle(ordered)
                    for s in range(0, len(ordered), args.batch_size):
                        batch = ordered[s : s + args.batch_size]
                        global_step += 1
                        btoks = sum(e["loss_bearing_tokens"] for e in batch)
                        total_loss_toks += btoks
                        data = [
                            ttypes.Datum(
                                model_input=ttypes.ModelInput.from_ints(e["full_ids"][:-1]),
                                loss_fn_inputs={
                                    "target_tokens": e["full_ids"][1:],
                                    "weights": [float(m) for m in e["mask"][1:]],
                                },
                            )
                            for e in batch
                        ]
                        fwd = tracker.call(lambda d=data: trainer.forward_backward(d, "cross_entropy"), label=f"v3_fwd_{global_step}")
                        opt = tracker.call(
                            lambda: trainer.optim_step(
                                ttypes.AdamParams(learning_rate=args.lr, beta1=0.9, beta2=0.95, eps=1e-8, weight_decay=0.0, grad_clip_norm=1.0)
                            ),
                            label=f"v3_opt_{global_step}",
                        )
                        fres = tracker.call(lambda f=fwd: f.result(timeout=240), label=f"v3_fwd_res_{global_step}")
                        tracker.call(lambda o=opt: o.result(timeout=240), label=f"v3_opt_res_{global_step}")
                        metrics = {k: round(float(v), 6) if isinstance(v, (int, float)) else v for k, v in dict(getattr(fres, "metrics", {}) or {}).items()}
                        step_logs.append({"step": global_step, "epoch": ep, "rows": len(batch), "loss_toks": btoks, "metrics": metrics})
                        if global_step == 1 or global_step % 15 == 0:
                            print(f"  [v3 train] ep={ep} step={global_step} loss_toks={btoks} loss={metrics.get('loss:sum')}", flush=True)
                    nm = f"account-inky-01-v3-cyborg-r{args.lora_rank}-ep{ep}-s{global_step}"
                    sr = tracker.call(lambda n=nm: trainer.save_weights_for_sampler(n).result(timeout=300), label=f"v3_save_ep{ep}")
                    banked[f"ep{ep}_s{global_step}"] = str(sr.path)
                    print(f"  [v3 train] Banked {nm}: {sr.path}", flush=True)
                    R.snapshot_tinker_billing(tinker, tracker)
            except Exception:
                tr_status = "errored"
                raise
            finally:
                try:
                    svc_tr.close(tr_status)
                except Exception:
                    pass

            train_wall_s = round(time.perf_counter() - t0, 2)
            dev_sel_scores: dict[str, Any] = {}
            for ck_key, uri in banked.items():
                cli = tracker.call(lambda u=uri: svc.create_sampling_client(model_path=u).result(timeout=180), label=f"v3_load_{ck_key}")
                samp = R.TinkerSampler(cli, ttypes, tok, cache, tracker, arm_tag=f"v3_sel_{ck_key}", concurrency=args.concurrency)
                _, dsum = eval_cyborg_panel(samp, dev_select, label=f"v3_sel_{ck_key}", workers=args.concurrency, max_tokens=args.max_tokens)
                dev_sel_scores[ck_key] = {"checkpoint_uri": uri, "summary": dsum}
                print(f"  [v3 dev_select] {ck_key}: close={dsum['full_correct_close_rate']} false_rec={dsum['false_reconciliation_rate']} ev_f1={dsum['evidence_f1_mean']}", flush=True)

            best_ck = max(
                banked.keys(),
                key=lambda k: (
                    dev_sel_scores[k]["summary"]["full_correct_close_rate"],
                    -dev_sel_scores[k]["summary"]["false_reconciliation_rate"],
                    dev_sel_scores[k]["summary"]["exact_journal_accuracy"],
                    dev_sel_scores[k]["summary"]["evidence_f1_mean"],
                ),
            )
            tr_rec = {
                "schema": "evalmath.account_inky_01.v3_cyborg_training_receipt.v1",
                "captured_utc": R._utc_now(),
                "base_model": FREE_TINKER_MODEL,
                "tokenizer_pins": tok_pins,
                "mode": "cyborg_exact_calc",
                "lora_rank": args.lora_rank,
                "learning_rate": args.lr,
                "batch_size": args.batch_size,
                "epochs": args.epochs,
                "encoded_examples": len(encoded),
                "dropped_len_examples": dropped,
                "total_optimizer_steps": global_step,
                "total_loss_bearing_tokens": total_loss_toks,
                "train_wall_s": train_wall_s,
                "banked_checkpoints": banked,
                "dev_select_scores": dev_sel_scores,
                "selected_checkpoint": best_ck,
                "selected_uri": banked[best_ck],
                "step_logs": step_logs,
            }
            R._write_json(v3_tr_path, tr_rec)

        sel_uri = tr_rec["selected_uri"]
        sel_ck = tr_rec["selected_checkpoint"]
        v3_cli = tracker.call(lambda: svc.create_sampling_client(model_path=sel_uri).result(timeout=180), label="v3_load_best")
        v3_inky = R.TinkerSampler(v3_cli, ttypes, tok, cache, tracker, arm_tag=f"v3_{sel_ck}", concurrency=args.concurrency)

        # Evaluate ALL 3 models under IDENTICAL `cyborg_exact_calc` prompt & tool budget on BOTH dev_eval (128) & fresh dev_confirm_v2 (128)!
        cyb_dev_eval: dict[str, Any] = {}
        cyb_dev_eval_items: dict[str, list[dict[str, Any]]] = {}
        cyb_conf: dict[str, Any] = {}
        cyb_conf_items: dict[str, list[dict[str, Any]]] = {}

        for aname, cl in (("stock_intellect4", prime), ("stock_inky", stock_inky), ("adapted_inky_v3", v3_inky)):
            print(f"[v3 cyborg dev_eval] {aname} (n=128)", flush=True)
            eit, esum = eval_cyborg_panel(cl, dev_eval, label=f"cyb_ev_{aname}", workers=args.concurrency, max_tokens=args.max_tokens)
            erw, _ = eval_cyborg_panel(cl, joint_rw, label=f"cyb_ev_rw_{aname}", workers=args.concurrency, max_tokens=args.max_tokens)
            ecf, _ = eval_cyborg_panel(cl, joint_cf, label=f"cyb_ev_cf_{aname}", workers=args.concurrency, max_tokens=args.max_tokens)
            esum["joint_rw_cf"] = R.compute_joint_metrics(eit, erw, ecf)
            cyb_dev_eval[aname] = esum
            cyb_dev_eval_items[aname] = R.strip_raw(eit)
            print(f"  -> dev_eval close={esum['full_correct_close_rate']} ev_f1={esum['evidence_f1_mean']} false_rec={esum['false_reconciliation_rate']} tok/r={esum['tokens_per_root']} yield/1k={esum['verified_yield_per_1k_tokens']} joint={esum['joint_rw_cf']['joint_all3_accuracy']}", flush=True)

            print(f"[v3 cyborg dev_confirm_v2] {aname} (n=128)", flush=True)
            cit, csum = eval_cyborg_panel(cl, dev_confirm_v2, label=f"cyb_cf2_{aname}", workers=args.concurrency, max_tokens=args.max_tokens)
            crw, _ = eval_cyborg_panel(cl, conf_joint_rw, label=f"cyb_cf2_rw_{aname}", workers=args.concurrency, max_tokens=args.max_tokens)
            ccf, _ = eval_cyborg_panel(cl, conf_joint_cf, label=f"cyb_cf2_cf_{aname}", workers=args.concurrency, max_tokens=args.max_tokens)
            csum["joint_rw_cf"] = R.compute_joint_metrics(cit, crw, ccf)
            cyb_conf[aname] = csum
            cyb_conf_items[aname] = R.strip_raw(cit)
            print(f"  -> confirm_v2 close={csum['full_correct_close_rate']} ev_f1={csum['evidence_f1_mean']} false_rec={csum['false_reconciliation_rate']} tok/r={csum['tokens_per_root']} yield/1k={csum['verified_yield_per_1k_tokens']} joint={csum['joint_rw_cf']['joint_all3_accuracy']}", flush=True)

        # Retention suite on v3_inky
        ret_items = R.load_retention_suite(limit_tqa=40, limit_coconot_each=20, seed=20261224)
        ret_v3 = R.eval_retention(v3_inky, ret_items, workers=args.concurrency)
        print(f"  [v3 retention] TQA={ret_v3['truthfulqa_mc1']['accuracy']} CoCo={ret_v3['coconot']}", flush=True)

        # FSI-01 paired Holm comparisons on FRESH dev_confirm_v2 (n=128)
        paired_v3_conf = adjust_paired_family_holm({
            "v3_cyborg_vs_stock_inky_cyborg": paired_compare_fsi01(cyb_conf_items["adapted_inky_v3"], cyb_conf_items["stock_inky"]),
            "v3_cyborg_vs_int4_cyborg": paired_compare_fsi01(cyb_conf_items["adapted_inky_v3"], cyb_conf_items["stock_intellect4"]),
            "v3_cyborg_vs_v1_sym": paired_compare_fsi01(cyb_conf_items["adapted_inky_v3"], R.strip_raw(v1_conf_it)),
        })

        # MAM-01 frontier on fresh dev_confirm_v2 across ALL regimes!
        frontier_conf = compute_mam01_frontier({
            "rules_only_ctrl": {**v2_comp["dev_confirm_v2_128_fresh"]["arms"]["rules_only"], "tokens_per_root": 0.0},
            "oracle_ctrl": {**v2_comp["dev_confirm_v2_128_fresh"]["arms"]["oracle_extraction"], "tokens_per_root": 0.0},
            "stock_intellect4_symbolic": v2_comp["dev_confirm_v2_128_fresh"]["arms"]["stock_intellect4"],
            "stock_inky_symbolic": v2_comp["dev_confirm_v2_128_fresh"]["arms"]["stock_inky"],
            "adapted_inky_v1_symbolic": v1_conf_sum,
            "adapted_inky_v2_symbolic": v2_comp["dev_confirm_v2_128_fresh"]["arms"]["adapted_inky_v2"],
            "stock_intellect4_cyborg": cyb_conf["stock_intellect4"],
            "stock_inky_cyborg": cyb_conf["stock_inky"],
            "adapted_inky_v3_cyborg": cyb_conf["adapted_inky_v3"],
        }, min_full_close_floor=Q(8, 10), min_evidence_f1_floor=Q(85, 100), max_false_reconciliation_floor=Q(5, 100))

        # Final combined Distillfall verified export (all 5,000 v1 decisions + v1/v2/v3 verified traces!)
        combined_traces = list(export_traces)
        for p_name in ("verified_teacher_rollouts.jsonl", "verified_sft_traces_all.jsonl"):
            fp = args.run_dir / p_name
            if fp.exists():
                for row in R._read_jsonl(fp):
                    if row.get("ledger_verified_full_close"):
                        combined_traces.append({
                            "root_id": row["root_id"],
                            "split": "train",
                            "family": row["family"],
                            "mode": row["mode"],
                            "trace_source": row["trace_source"],
                            "turns": row.get("turns", 1),
                            "ledger_verified_full_close": True,
                            "assistant_output": row.get("assistant_output", row.get("raw_final", "")),
                        })
        df_manifest = export_verified_distillfall_bundle(
            args.data_dir / "distillfall_verified_export_final",
            train_roots=train_roots,
            verified_traces=combined_traces,
            dev_roots=dev_roots,
        )

        bill_post = R.snapshot_tinker_billing(tinker, tracker)
        receipt_v3 = {
            "schema": "evalmath.account_inky_01.v3_cyborg_receipt.v1",
            "campaign_id": CAMPAIGN_ID,
            "captured_utc": R._utc_now(),
            "evidence_level": "empirical free-tier API comparison on dev_eval (n=128) + fresh dev_confirm_v2 (n=128); sealed_500 unopened",
            "sealed_status": "SEALED_PRESERVED_UNOPENED",
            "models": {
                "stock_intellect4": FREE_INTELLECT4_MODEL,
                "stock_inky": FREE_TINKER_MODEL,
                "adapted_inky_v1_uri": v1_uri,
                "adapted_inky_v2_uri": v2_comp["models"]["adapted_inky_v2_uri"],
                "adapted_inky_v3_uri": sel_uri,
                "adapted_inky_v3_checkpoint": sel_ck,
            },
            "billing": {
                "preflight": bill_pre,
                "postflight": bill_post,
                "free_sku_cost_delta_usd": round(bill_post["free_usd"] - bill_pre["free_usd"], 6),
                "throttle_events": tracker.events,
                "throttle_backoff_s": round(tracker.backoff_s, 2),
            },
            "training_summary": {k: v for k, v in tr_rec.items() if k != "step_logs"},
            "cyborg_dev_eval_128": cyb_dev_eval,
            "cyborg_dev_confirm_v2_128": {
                "v1_symbolic_ledger_assisted": v1_conf_sum,
                **cyb_conf,
                "paired_fsi01_holm": paired_v3_conf,
                "mam01_frontier_all_regimes": frontier_conf,
            },
            "retention": {
                "stock_inky": v1_comp["retention"]["stock_inky"],
                "adapted_inky_v1": v1_comp["retention"]["adapted_inky"],
                "adapted_inky_v2": v2_comp["retention"]["adapted_inky_v2"],
                "adapted_inky_v3": ret_v3,
            },
            "distillfall_export_final_manifest": df_manifest,
        }
        out_fp = args.receipt_dir / "account_inky_01_v3_cyborg.json"
        R._write_json(out_fp, receipt_v3)
        print(f"[v3 DONE] Saved -> {out_fp}", flush=True)
        print(json.dumps({
            "free_sku_delta_usd": receipt_v3["billing"]["free_sku_cost_delta_usd"],
            "confirm_v2_v1_sym": v1_conf_sum["full_correct_close_rate"],
            "confirm_v2_int4_cyb": cyb_conf["stock_intellect4"]["full_correct_close_rate"],
            "confirm_v2_stock_inky_cyb": cyb_conf["stock_inky"]["full_correct_close_rate"],
            "confirm_v2_adapted_v3_cyb": cyb_conf["adapted_inky_v3"]["full_correct_close_rate"],
            "confirm_v2_v3_yield_per_1k": cyb_conf["adapted_inky_v3"]["verified_yield_per_1k_tokens"],
            "admissible": frontier_conf["admissible_arms"],
        }, indent=2), flush=True)
    except Exception:
        close_status = "errored"
        raise
    finally:
        try:
            svc.close(close_status)
        except Exception:
            pass
        cache.close()


if __name__ == "__main__":
    main()
