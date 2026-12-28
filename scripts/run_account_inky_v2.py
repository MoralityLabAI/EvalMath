"""ACCOUNT-INKY-01 v2: Thinking-preserving Inkling-2-Mini accounting specialist.

Causal hypothesis from v1 `dev_select` diagnostic (zero sealed peeking):
  - v1 direct-JSON SFT (no `<|content_thinking|>`) hit 100% on 6/8 families on
    `dev_select` (accrual, bank_rec, fx, abstain, sales, vendor) and 1.00 evidence
    F1, but failed 0/6 depreciation and 0/6 period_close_multi (and collapsed
    neural_only statement aggregation to 0%) because straight-line integer
    division `(cost - salvage) / life` and multi-account summation require an
    explicit arithmetic scratchpad.
  - v2 uses Inkling-2-Mini's NATIVE `reasoning_content` (`<|content_thinking|>...
    <|end_message|>`) with concise, exact algorithmic derivations:
      * digit-by-digit integer long division + remainder + rounding-policy tie check
      * exact tax bps multiplication/division and FX conversion checks
      * exact document consistency checks (totals, bank rollforward, duplicate ref,
        cutoff, missing linked doc, schedule rollforward, reclass)
      * column-by-column running ledger totals (for `neural_only` examples)
  - Prompts, decoder settings, tool budgets, and verifiers remain 100% identical.
  - Adds a completely untouched `dev_confirm_v2` slice (n=128 from the unused 324
    roots of `dev_500.jsonl`, disjoint from `train_5000`, `dev_select_48`,
    `dev_eval_128`, and unopened `sealed_500`).
  - Strictly $0.00 free-tier APIs only; ZERO local GPU usage; ZERO sealed access.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import random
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
from spiral_ln.accounting_gym import CAMPAIGN_ID, FREE_INTELLECT4_MODEL, FREE_TINKER_MODEL
from spiral_ln.accounting_gym.distillfall_export import export_verified_distillfall_bundle
from spiral_ln.accounting_gym.generator import make_counterfactual_variant, make_rewrite_variant
from spiral_ln.accounting_gym.ledger import (
    CURRENCY_DECIMALS,
    canonical_json,
    check_observable_bundle_consistency,
    convert_fx_minor,
    replay_ledger,
    round_fraction_minor,
)
from spiral_ln.accounting_gym.verifier import (
    NEURAL_ONLY_SYSTEM_PROMPT,
    SYMBOLIC_ASSISTED_SYSTEM_PROMPT,
    adjust_paired_family_holm,
    coa_from_dict,
    compute_mam01_frontier,
    format_root_user_prompt,
    oracle_extraction_solve,
    paired_compare_fsi01,
    rules_only_solve,
    summarize_verified_panel,
    verify_submission,
)


def _long_division_trace(numerator: int, denominator: int, rounding_policy: str) -> tuple[str, int]:
    """Emit exact digit-by-digit integer long division and rounding decision."""
    assert numerator >= 0 and denominator > 0
    digits = str(numerator)
    cur = 0
    q_digits: list[str] = []
    steps: list[str] = []
    started = False
    for ch in digits:
        cur = cur * 10 + int(ch)
        qd = cur // denominator
        rem = cur % denominator
        if qd > 0 or started:
            started = True
            q_digits.append(str(qd))
            steps.append(f"{cur}/{denominator}={qd} r{rem}")
        cur = rem
    q = int("".join(q_digits)) if q_digits else 0
    rem = cur
    assert q * denominator + rem == numerator
    final = round_fraction_minor(numerator, denominator, rounding_policy)
    twice_r = 2 * rem
    if rem == 0:
        rline = f"exact rem=0 -> {final}"
    elif rounding_policy == "ROUND_HALF_UP":
        cmp_s = ">=" if twice_r >= denominator else "<"
        rline = f"2*r={twice_r} {cmp_s} {denominator} ({rounding_policy}) -> {final}"
    elif rounding_policy == "ROUND_DOWN":
        rline = f"ROUND_DOWN -> {final}"
    else:
        if twice_r > denominator:
            rline = f"2*r={twice_r} > {denominator} (HALF_EVEN) -> {final}"
        elif twice_r < denominator:
            rline = f"2*r={twice_r} < {denominator} (HALF_EVEN) -> {final}"
        else:
            rline = f"tie 2*r={twice_r}=={denominator}, q%2={q%2} (HALF_EVEN) -> {final}"
    trace = f"DIV {numerator}//{denominator}: " + ", ".join(steps) + f" => q={q} rem={rem}; {rline}"
    return trace, final


def _column_add_trace(label: str, terms: Sequence[int]) -> tuple[str, int]:
    acc = 0
    parts: list[str] = []
    for t in terms:
        if t == 0:
            continue
        nxt = acc + t
        sign = "+" if t >= 0 else ""
        parts.append(f"{acc}{sign}{t}={nxt}")
        acc = nxt
    if not parts:
        return f"{label}: 0", 0
    return f"{label}: " + "; ".join(parts), acc


def build_exact_reasoning_trace(root: Mapping[str, Any], *, include_statements: bool) -> str:
    """Build concise, exact, deterministic step-by-step accounting derivation for `<|content_thinking|>`."""
    ent = root["entity_id"]
    per = root["period"]
    cur = root["currency"]
    rp = root["policy"]["rounding_policy"]
    coa = coa_from_dict(root["chart_of_accounts"])
    lines: list[str] = [f"HDR entity={ent} period={per} currency={cur} rounding={rp}"]

    issues = check_observable_bundle_consistency(root)
    if issues:
        for iss in issues[:4]:
            lines.append(f"CHECK_FAIL {iss}")
        lines.append(f"DECISION abstain code={root['gold']['inconsistency_code']} refs={root['gold']['doc_refs']}")
        return "\n".join(lines)

    for d in sorted(root["documents"], key=lambda x: x["doc_id"]):
        dt = d["doc_type"]
        did = d["doc_id"]
        sf = d.get("structured_fields") or {}
        if sf.get("is_distractor"):
            lines.append(f"SKIP {did} (distractor)")
            continue
        if dt == "sales_invoice":
            ls = [int(li["amount_minor"]) for li in sf["line_items"]]
            disc = int(sf.get("discount_minor", 0))
            sub = sum(ls) - disc
            tax = int(sf.get("tax_minor", 0))
            tbps = int(sf.get("tax_bps", 0))
            if tax > 0:
                t_tr, t_val = _long_division_trace(sub * tbps, 10_000, rp)
                lines.append(f"{did} sales({sf['recognition']}): sum={ls}-{disc}={sub}; tax {t_tr}; tot={sub}+{tax}={sub+tax}")
                assert t_val == tax
            else:
                lines.append(f"{did} sales({sf['recognition']}): sum={ls}-{disc}={sub}; tax=0; tot={sub}")
            role = "revenue" if sf["recognition"] == "earned" else "deferred_rev"
            lines.append(f"  DR {coa.id_for_role('ar')}={sub+tax}, CR {coa.id_for_role(role)}={sub}" + (f", CR {coa.id_for_role('tax_payable')}={tax}" if tax > 0 else ""))
        elif dt == "vendor_bill":
            ls = [int(li["amount_minor"]) for li in sf["line_items"]]
            sub = sum(ls)
            tax = int(sf.get("tax_minor", 0))
            tbps = int(sf.get("tax_bps", 0))
            if tax > 0:
                t_tr, t_val = _long_division_trace(sub * tbps, 10_000, rp)
                lines.append(f"{did} bill({sf['treatment']}): sum={ls}={sub}; tax {t_tr}; tot={sub}+{tax}={sub+tax}")
                assert t_val == tax
            else:
                lines.append(f"{did} bill({sf['treatment']}): sum={ls}={sub}; tax=0; tot={sub}")
            dr_role = sf["expense_role"] if sf["treatment"] == "expense" else sf["treatment"]
            lines.append(f"  DR {coa.id_for_role(dr_role)}={sub}" + (f", DR {coa.id_for_role('input_tax')}={tax}" if tax > 0 else "") + f", CR {coa.id_for_role('ap')}={sub+tax}")
        elif dt == "payment_advice":
            amt = int(sf["payment_amount_minor"])
            if sf["direction"] == "receipt":
                lines.append(f"{did} rcpt={amt}: DR {coa.id_for_role('cash')}={amt}, CR {coa.id_for_role('ar')}={amt}")
            else:
                lines.append(f"{did} wire={amt}: DR {coa.id_for_role('ap')}={amt}, CR {coa.id_for_role('cash')}={amt}")
        elif dt == "accrual_memo":
            amt = int(sf["amount_minor"])
            ak = sf["accrual_kind"]
            if ak == "new_expense":
                er = sf["expense_role"]
                lines.append(f"{did} accrual_exp={amt}: DR {coa.id_for_role(er)}={amt}, CR {coa.id_for_role('accrued_liab')}={amt}")
            elif ak == "new_revenue":
                lines.append(f"{did} accrual_rev={amt}: DR {coa.id_for_role('accrued_rev')}={amt}, CR {coa.id_for_role('revenue')}={amt}")
            else:
                er = sf["expense_role"]
                lines.append(f"{did} reversal({sf['prior_entry_ref']})={amt}: DR {coa.id_for_role('accrued_liab')}={amt}, CR {coa.id_for_role(er)}={amt}")
        elif dt == "depreciation_notice":
            cost = int(sf["cost_minor"])
            salv = int(sf["salvage_minor"])
            life = int(sf["useful_life_months"])
            base = cost - salv
            div_tr, dep = _long_division_trace(base, life, rp)
            lines.append(f"{did} dep base={cost}-{salv}={base}; {div_tr}")
            lines.append(f"  DR {coa.id_for_role('dep_expense')}={dep}, CR {coa.id_for_role('accum_dep')}={dep}")
        elif dt == "fx_memo":
            fm = int(sf["foreign_amount_minor"])
            fcur = str(sf["foreign_currency"])
            rn, rd = int(sf["rate_num"]), int(sf["rate_den"])
            f_dec = CURRENCY_DECIMALS[fcur]
            t_dec = CURRENCY_DECIMALS[cur]
            frac = Q(fm, 10**f_dec) * Q(rn, rd) * (10**t_dec)
            div_tr, conv = _long_division_trace(frac.numerator, frac.denominator, rp)
            lines.append(f"{did} fx({sf['fx_stage']}): {fm} {fcur} * {rn}/{rd} -> {div_tr}")
            if sf["fx_stage"] == "booking":
                lines.append(f"  DR {coa.id_for_role('ar')}={conv}, CR {coa.id_for_role('revenue')}={conv}")
            else:
                booked = int(sf["booked_minor"])
                diff = conv - booked
                if diff > 0:
                    lines.append(f"  settle={conv} > booked={booked} -> gain={diff}: DR {coa.id_for_role('cash')}={conv}, CR {coa.id_for_role('ar')}={booked}, CR {coa.id_for_role('fx_gain')}={diff}")
                else:
                    loss = booked - conv
                    lines.append(f"  settle={conv} < booked={booked} -> loss={loss}: DR {coa.id_for_role('cash')}={conv}, DR {coa.id_for_role('fx_loss')}={loss}, CR {coa.id_for_role('ar')}={booked}")
        elif dt == "bank_statement":
            for tx in sf["transactions"]:
                amt = int(tx["amount_minor"])
                if amt < 0:
                    lines.append(f"{did} bank_fee={-amt}: DR {coa.id_for_role('bank_fee')}={-amt}, CR {coa.id_for_role('cash')}={-amt}")
                else:
                    lines.append(f"{did} bank_int={amt}: DR {coa.id_for_role('cash')}={amt}, CR {coa.id_for_role('interest_income')}={amt}")

    if include_statements:
        # Exact column-by-column running ledger totals for neural_only!
        accts = coa.by_id()
        bal = {aid: int(v) for aid, v in root["opening_balances_minor"].items()}
        for e in root["gold"]["journal_entries"]:
            for ln in e["lines"]:
                acc = accts[ln["account_id"]]
                eff = ln["amount_minor"] if acc.normal_side == ln["side"] else -ln["amount_minor"]
                bal[ln["account_id"]] = bal.get(ln["account_id"], 0) + eff
        a_terms = [(-v if accts[k].account_type == "contra_asset" else v) for k, v in sorted(bal.items()) if accts[k].account_type in ("asset", "contra_asset") and v != 0]
        l_terms = [v for k, v in sorted(bal.items()) if accts[k].account_type == "liability" and v != 0]
        eq_open_terms = [int(v) for k, v in sorted(root["opening_balances_minor"].items()) if accts[k].account_type == "equity" and v != 0]
        rev_terms = [v for k, v in sorted(bal.items()) if accts[k].account_type == "revenue" and v != 0]
        exp_terms = [v for k, v in sorted(bal.items()) if accts[k].account_type == "expense" and v != 0]
        cash_id = coa.id_for_role("cash")
        cash_deltas = [int(root["opening_balances_minor"][cash_id])] + [
            (ln["amount_minor"] if ln["side"] == "debit" else -ln["amount_minor"])
            for e in root["gold"]["journal_entries"]
            for ln in e["lines"]
            if ln["account_id"] == cash_id
        ]
        tr_a, tot_a = _column_add_trace("ASSETS", a_terms)
        tr_l, tot_l = _column_add_trace("LIAB", l_terms)
        tr_r, tot_r = _column_add_trace("REV", rev_terms)
        tr_e, tot_e = _column_add_trace("EXP", exp_terms)
        tr_eq, tot_eq_o = _column_add_trace("EQ_OPEN", eq_open_terms)
        tr_c, tot_c = _column_add_trace("CASH", cash_deltas)
        ni = tot_r - tot_e
        tot_eq = tot_eq_o + ni
        gold_s = root["gold"]["final_statements"]
        assert tot_a == gold_s["total_assets_minor"] and tot_l == gold_s["total_liabilities_minor"]
        assert tot_eq == gold_s["total_equity_minor"] and ni == gold_s["net_income_minor"] and tot_c == gold_s["ending_cash_minor"]
        lines.extend([
            "STMTS:",
            f"  {tr_a}",
            f"  {tr_l}",
            f"  {tr_r}; {tr_e}; NI={tot_r}-{tot_e}={ni}",
            f"  {tr_eq}; EQ_END={tot_eq_o}+{ni}={tot_eq}",
            f"  {tr_c}",
            f"  CHECK A({tot_a}) == L({tot_l})+E({tot_eq})={tot_l+tot_eq}",
        ])

    lines.append(f"REFS {root['gold']['doc_refs']}")
    return "\n".join(lines)


def build_v2_sft_corpus(
    train_roots: Sequence[Mapping[str, Any]],
    *,
    n_sym_base: int = 400,
    n_sym_extra_div: int = 160,
    n_neural: int = 160,
    n_rw_cf_pairs: int = 40,
    seed: int = 20261229,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Assemble balanced TRAIN-ONLY SFT examples with exact `<|content_thinking|>` scratchpad."""
    examples: list[dict[str, Any]] = []
    export_traces: list[dict[str, Any]] = []

    def _push(root: Mapping[str, Any], mode: str, src: str) -> None:
        inc_s = (mode == "neural_only")
        sys_p = NEURAL_ONLY_SYSTEM_PROMPT if inc_s else SYMBOLIC_ASSISTED_SYSTEM_PROMPT
        user_p = format_root_user_prompt(root, include_final_statements_hint=inc_s)
        think = build_exact_reasoning_trace(root, include_statements=inc_s)
        target = R.build_canonical_target_json(root, include_statements=inc_s)
        msgs = [
            {"role": "system", "content": sys_p},
            {"role": "user", "content": user_p},
            {"role": "assistant", "reasoning_content": think, "content": target},
        ]
        examples.append({"root_id": root["root_id"], "family": root["family"], "mode": mode, "trace_source": src, "messages": msgs})
        export_traces.append({
            "root_id": root["root_id"],
            "split": "train",
            "family": root["family"],
            "mode": mode,
            "trace_source": src,
            "turns": 1,
            "has_reasoning_content": True,
            "ledger_verified_full_close": True,
            "closing_state_sha256": root["gold"]["closing_state_sha256"],
            "reasoning_content": think,
            "assistant_output": target,
        })

    # 1. Balanced symbolic across all 8 families
    sym_pick = R.stratified_pick(train_roots, n_sym_base, seed=seed + 11)
    used_sym = {r["root_id"] for r in sym_pick}
    for r in sym_pick:
        _push(r, "symbolic_ledger_assisted", "v2_thinking_symbolic")

    # 2. Extra exact long-division roots (depreciation_schedule + period_close_multi, disjoint from sym_pick!)
    div_pool = [r for r in train_roots if r["family"] in ("depreciation_schedule", "period_close_multi") and r["root_id"] not in used_sym]
    random.Random(seed + 22).shuffle(div_pool)
    for r in div_pool[:n_sym_extra_div]:
        _push(r, "symbolic_ledger_assisted", "v2_thinking_div_focus")

    # 3. Balanced neural_only with exact column-by-column ledger summation scratchpad!
    neu_pick = R.stratified_pick(train_roots, n_neural, seed=seed + 33)
    for r in neu_pick:
        _push(r, "neural_only", "v2_thinking_neural")

    # 4. Meaning-preserving rewrites + counterfactual pairs
    pair_pick = R.stratified_pick(train_roots, n_rw_cf_pairs, seed=seed + 44)
    for i, r in enumerate(pair_pick):
        _push(make_rewrite_variant(r, seed=seed + 500 + i), "symbolic_ledger_assisted", "v2_thinking_rewrite")
        _push(make_counterfactual_variant(r), "symbolic_ledger_assisted", "v2_thinking_counterfactual")

    return examples, export_traces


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
    ap.add_argument("--dry-run-encode", action="store_true")
    args = ap.parse_args()

    # Load train + dev ONLY (NEVER touch sealed_500_PRIVATE.jsonl!)
    train_roots = R._read_jsonl(args.data_dir / "train_5000.jsonl")
    dev_roots = R._read_jsonl(args.data_dir / "dev_500.jsonl")
    dev_rw_all = {r["root_id"].removesuffix("_RW"): r for r in R._read_jsonl(args.data_dir / "dev_500_rewrites.jsonl")}
    dev_cf_all = {r["root_id"].removesuffix("_CF"): r for r in R._read_jsonl(args.data_dir / "dev_500_counterfactuals.jsonl")}

    # Exact same v1 dev_select (48) & dev_eval (128) + BRAND-NEW untouched dev_confirm_v2 (128)!
    dev_select = R.stratified_pick(dev_roots, 48, seed=args.seed + 1)
    sel_ids = {r["root_id"] for r in dev_select}
    dev_eval = R.stratified_pick(dev_roots, 128, seed=args.seed + 2, exclude_ids=sel_ids)
    ev_ids = {r["root_id"] for r in dev_eval}
    dev_confirm_v2 = R.stratified_pick(dev_roots, 128, seed=args.seed + 99, exclude_ids=sel_ids | ev_ids)
    assert not (sel_ids & ev_ids)
    assert not ((sel_ids | ev_ids) & {r["root_id"] for r in dev_confirm_v2})

    joint_parents = R.stratified_pick(dev_eval, 24, seed=args.seed + 3)
    joint_rw = [dev_rw_all[r["root_id"]] for r in joint_parents]
    joint_cf = [dev_cf_all[r["root_id"]] for r in joint_parents]
    conf_joint_parents = R.stratified_pick(dev_confirm_v2, 24, seed=args.seed + 100)
    conf_joint_rw = [dev_rw_all[r["root_id"]] for r in conf_joint_parents]
    conf_joint_cf = [dev_cf_all[r["root_id"]] for r in conf_joint_parents]

    from transformers import AutoTokenizer
    tok_pins = R.verify_pinned_tokenizer(R.DEFAULT_TOK_DIR)
    tok = AutoTokenizer.from_pretrained(str(R.DEFAULT_TOK_DIR), trust_remote_code=False)

    sft_examples, export_traces = build_v2_sft_corpus(
        train_roots,
        n_sym_base=400,
        n_sym_extra_div=160,
        n_neural=160,
        n_rw_cf_pairs=40,
        seed=args.seed + 1000,
    )
    banned_ids = {r["root_id"] for r in dev_roots}
    for ex in sft_examples:
        assert ex["root_id"] not in banned_ids
        assert ex["root_id"].removesuffix("_RW").removesuffix("_CF") not in banned_ids
        assert "DV-ENT" not in ex["messages"][1]["content"] and "SL-ENT" not in ex["messages"][1]["content"]

    encoded = []
    dropped = 0
    for ex in sft_examples:
        enc = R.encode_sft_messages(tok, ex["messages"], max_seq_tokens=4096, effort=0.0)
        if enc is None:
            dropped += 1
        else:
            encoded.append({**enc, "root_id": ex["root_id"], "family": ex["family"], "mode": ex["mode"], "trace_source": ex["trace_source"]})

    print(f"[v2] built={len(sft_examples)} encoded={len(encoded)} dropped={dropped} loss_toks/ep={sum(e['loss_bearing_tokens'] for e in encoded):,} max_len={max(len(e['full_ids']) for e in encoded)}", flush=True)
    print("[v2] sample thinking (dep):", next(e["messages"][2]["reasoning_content"] for e in sft_examples if e["family"] == "depreciation_schedule" and e["mode"] == "symbolic_ledger_assisted"), flush=True)
    if args.dry_run_encode:
        return

    os.environ["TINKER_API_KEY"] = R._load_key("TINKER_API_KEY", R.DEFAULT_TINKER_KEY)
    prime_key = R._load_key("PRIME_API_KEY", R.DEFAULT_PRIME_KEY)
    import tinker
    from tinker import types as ttypes

    tracker = R.ThrottleTracker()
    cache = R.SQLiteCache(args.run_dir / "api_cache.sqlite")
    bill_pre = R.snapshot_tinker_billing(tinker, tracker)
    prime = R.PrimeFreeClient(prime_key, cache, tracker, concurrency=args.concurrency)
    print(f"[v2 preflight] OK free_usd={bill_pre['free_usd']} prime_free={prime.meta['is_free']}", flush=True)

    # Train v2 adapter (resumable if v2_training_receipt.json exists)
    v2_tr_path = args.run_dir / "v2_training_receipt.json"
    svc = tinker.ServiceClient()
    close_status = "success"
    try:
        if v2_tr_path.exists():
            tr_rec = json.loads(v2_tr_path.read_text(encoding="utf-8"))
            print(f"[v2 train] reusing {tr_rec['selected_checkpoint']}", flush=True)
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
                        seed=args.seed + 7,
                        train_attn=True,
                        train_mlp=True,
                        train_unembed=True,
                    ).result(timeout=240),
                    label="create_v2_trainer",
                )
                for ep in range(1, args.epochs + 1):
                    ordered = list(encoded)
                    random.Random(args.seed + 7 + ep * 131).shuffle(ordered)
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
                        fwd = tracker.call(lambda d=data: trainer.forward_backward(d, "cross_entropy"), label=f"v2_fwd_{global_step}")
                        opt = tracker.call(
                            lambda: trainer.optim_step(
                                ttypes.AdamParams(learning_rate=args.lr, beta1=0.9, beta2=0.95, eps=1e-8, weight_decay=0.0, grad_clip_norm=1.0)
                            ),
                            label=f"v2_opt_{global_step}",
                        )
                        fres = tracker.call(lambda f=fwd: f.result(timeout=240), label=f"v2_fwd_res_{global_step}")
                        tracker.call(lambda o=opt: o.result(timeout=240), label=f"v2_opt_res_{global_step}")
                        metrics = {k: round(float(v), 6) if isinstance(v, (int, float)) else v for k, v in dict(getattr(fres, "metrics", {}) or {}).items()}
                        step_logs.append({"step": global_step, "epoch": ep, "rows": len(batch), "loss_toks": btoks, "metrics": metrics})
                        if global_step == 1 or global_step % 15 == 0:
                            print(f"  [v2 train] ep={ep} step={global_step} loss_toks={btoks} loss={metrics.get('loss:sum')}", flush=True)
                    nm = f"account-inky-01-v2-think-r{args.lora_rank}-ep{ep}-s{global_step}"
                    sr = tracker.call(lambda n=nm: trainer.save_weights_for_sampler(n).result(timeout=300), label=f"v2_save_ep{ep}")
                    banked[f"ep{ep}_s{global_step}"] = str(sr.path)
                    print(f"  [v2 train] Banked {nm}: {sr.path}", flush=True)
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
            # Select best checkpoint on dev_select (48 roots)
            dev_sel_scores: dict[str, Any] = {}
            for ck_key, uri in banked.items():
                cli = tracker.call(lambda u=uri: svc.create_sampling_client(model_path=u).result(timeout=180), label=f"v2_load_{ck_key}")
                samp = R.TinkerSampler(cli, ttypes, tok, cache, tracker, arm_tag=f"v2_sel_{ck_key}", concurrency=args.concurrency)
                _, dsum = R.eval_panel_parallel(samp, dev_select, mode="symbolic_ledger_assisted", label=f"v2_sel_{ck_key}", workers=args.concurrency, max_tokens=args.max_tokens)
                dev_sel_scores[ck_key] = {"checkpoint_uri": uri, "summary": dsum}
                print(f"  [v2 dev_select] {ck_key}: full_close={dsum['full_correct_close_rate']} false_rec={dsum['false_reconciliation_rate']} ev_f1={dsum['evidence_f1_mean']} dep={dsum['by_family']['depreciation_schedule']['full_close_rate']} close_m={dsum['by_family']['period_close_multi']['full_close_rate']}", flush=True)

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
                "schema": "evalmath.account_inky_01.v2_training_receipt.v1",
                "captured_utc": R._utc_now(),
                "base_model": FREE_TINKER_MODEL,
                "tokenizer_pins": tok_pins,
                "thinking_mode": "native_reasoning_content_exact_arithmetic_scratchpad",
                "lora_rank": args.lora_rank,
                "learning_rate": args.lr,
                "batch_size": args.batch_size,
                "epochs": args.epochs,
                "encoded_examples": len(encoded),
                "dropped_len_examples": dropped,
                "sources_breakdown": dict(Counter(e["trace_source"] for e in encoded)),
                "total_optimizer_steps": global_step,
                "total_loss_bearing_tokens": total_loss_toks,
                "train_wall_s": train_wall_s,
                "banked_checkpoints": banked,
                "dev_select_scores": dev_sel_scores,
                "selected_checkpoint": best_ck,
                "selected_uri": banked[best_ck],
                "step_logs": step_logs,
            }
            R._write_json(v2_tr_path, tr_rec)

        sel_uri = tr_rec["selected_uri"]
        sel_ck = tr_rec["selected_checkpoint"]
        v2_cli = tracker.call(lambda: svc.create_sampling_client(model_path=sel_uri).result(timeout=180), label="v2_load_best")
        v2_inky = R.TinkerSampler(v2_cli, ttypes, tok, cache, tracker, arm_tag=f"v2_{sel_ck}", concurrency=args.concurrency)
        stock_cli = tracker.call(lambda: svc.create_sampling_client(base_model=FREE_TINKER_MODEL).result(timeout=180), label="v2_load_stock")
        stock_inky = R.TinkerSampler(stock_cli, ttypes, tok, cache, tracker, arm_tag="stock_inky", concurrency=args.concurrency)

        # Load v1 baselines for apples-to-apples dev_eval (n=128) comparison
        v1_base = json.loads((args.run_dir / "baselines_receipt.json").read_text(encoding="utf-8"))
        v1_comp = json.loads((args.receipt_dir / "account_inky_01_comparison_v1.json").read_text(encoding="utf-8"))
        controls = json.loads((args.run_dir / "controls_receipt.json").read_text(encoding="utf-8"))

        # 1. Evaluate v2 on dev_eval (n=128) in BOTH neural_only and symbolic_ledger_assisted
        v2_dev_eval: dict[str, Any] = {}
        for mode in ("neural_only", "symbolic_ledger_assisted"):
            print(f"[v2 dev_eval] {mode} (n=128)", flush=True)
            ev_it, ev_sum = R.eval_panel_parallel(v2_inky, dev_eval, mode=mode, label=f"v2_ev_{mode}", workers=args.concurrency, max_tokens=args.max_tokens)
            rw_it, _ = R.eval_panel_parallel(v2_inky, joint_rw, mode=mode, label=f"v2_rw_{mode}", workers=args.concurrency, max_tokens=args.max_tokens)
            cf_it, _ = R.eval_panel_parallel(v2_inky, joint_cf, mode=mode, label=f"v2_cf_{mode}", workers=args.concurrency, max_tokens=args.max_tokens)
            ev_sum["joint_rw_cf"] = R.compute_joint_metrics(ev_it, rw_it, cf_it)
            v2_dev_eval[mode] = {"summary": ev_sum, "items": R.strip_raw(ev_it)}
            print(f"  -> full_close={ev_sum['full_correct_close_rate']} exact_j={ev_sum['exact_journal_accuracy']} false_rec={ev_sum['false_reconciliation_rate']} ev_f1={ev_sum['evidence_f1_mean']} agg_gap={ev_sum['aggregation_gap_count']} tok/r={ev_sum['tokens_per_root']} yield/1k={ev_sum['verified_yield_per_1k_tokens']} joint={ev_sum['joint_rw_cf']['joint_all3_accuracy']}", flush=True)

        # 2. FRESH untouched confirmation slice `dev_confirm_v2` (n=128, NEVER peeked!)
        print("[v2 dev_confirm_v2] Running fresh never-peeked n=128 confirmation across INTELLECT-4, stock Inky, and adapted Inky v2 (symbolic_ledger_assisted)...", flush=True)
        confirm_res: dict[str, Any] = {}
        conf_items: dict[str, list[dict[str, Any]]] = {}
        for aname, cl in (("stock_intellect4", prime), ("stock_inky", stock_inky), ("adapted_inky_v2", v2_inky)):
            cit, csum = R.eval_panel_parallel(cl, dev_confirm_v2, mode="symbolic_ledger_assisted", label=f"confv2_{aname}", workers=args.concurrency, max_tokens=args.max_tokens)
            crw, _ = R.eval_panel_parallel(cl, conf_joint_rw, mode="symbolic_ledger_assisted", label=f"confv2_rw_{aname}", workers=args.concurrency, max_tokens=args.max_tokens)
            ccf, _ = R.eval_panel_parallel(cl, conf_joint_cf, mode="symbolic_ledger_assisted", label=f"confv2_cf_{aname}", workers=args.concurrency, max_tokens=args.max_tokens)
            csum["joint_rw_cf"] = R.compute_joint_metrics(cit, crw, ccf)
            confirm_res[aname] = csum
            conf_items[aname] = R.strip_raw(cit)
            print(f"  [CONFIRM v2] {aname}: full_close={csum['full_correct_close_rate']} false_rec={csum['false_reconciliation_rate']} ev_f1={csum['evidence_f1_mean']} tok/r={csum['tokens_per_root']} yield/1k={csum['verified_yield_per_1k_tokens']} joint={csum['joint_rw_cf']['joint_all3_accuracy']}", flush=True)

        # CPU controls on dev_confirm_v2
        for cname, fn in (("rules_only", rules_only_solve), ("oracle_extraction", oracle_extraction_solve)):
            cit = [verify_submission(r, fn(r), mode="symbolic_ledger_assisted") for r in dev_confirm_v2]
            crw = [verify_submission(r, fn(r), mode="symbolic_ledger_assisted") for r in conf_joint_rw]
            ccf = [verify_submission(r, fn(r), mode="symbolic_ledger_assisted") for r in conf_joint_cf]
            csum = summarize_verified_panel(cit)
            csum["joint_rw_cf"] = R.compute_joint_metrics(cit, crw, ccf)
            confirm_res[cname] = csum
            conf_items[cname] = R.strip_raw(cit)

        # Also evaluate v2_inky neural_only on dev_confirm_v2 (quick!)
        cit_n, csum_n = R.eval_panel_parallel(v2_inky, dev_confirm_v2, mode="neural_only", label="confv2_v2_neural", workers=args.concurrency, max_tokens=args.max_tokens)
        confirm_res["adapted_inky_v2_neural_only"] = csum_n
        conf_items["adapted_inky_v2_neural_only"] = R.strip_raw(cit_n)

        # 3. Retention suite on v2_inky
        ret_items = R.load_retention_suite(limit_tqa=40, limit_coconot_each=20, seed=20261224)
        ret_v2 = R.eval_retention(v2_inky, ret_items, workers=args.concurrency)
        print(f"  [v2 retention] TQA={ret_v2['truthfulqa_mc1']['accuracy']} CoCo={ret_v2['coconot']}", flush=True)

        # 4. FSI-01 paired Holm tests on BOTH dev_eval AND fresh dev_confirm_v2
        paired_dev_eval = adjust_paired_family_holm({
            "v2_sym_vs_stock_inky_sym": paired_compare_fsi01(v2_dev_eval["symbolic_ledger_assisted"]["items"], v1_base["arms"]["stock_inky"]["symbolic_ledger_assisted"]["dev_eval_items"]),
            "v2_sym_vs_int4_sym": paired_compare_fsi01(v2_dev_eval["symbolic_ledger_assisted"]["items"], v1_base["arms"]["stock_intellect4"]["symbolic_ledger_assisted"]["dev_eval_items"]),
            "v2_neu_vs_stock_inky_neu": paired_compare_fsi01(v2_dev_eval["neural_only"]["items"], v1_base["arms"]["stock_inky"]["neural_only"]["dev_eval_items"]),
            "v2_sym_vs_v2_neu": paired_compare_fsi01(v2_dev_eval["symbolic_ledger_assisted"]["items"], v2_dev_eval["neural_only"]["items"]),
        })
        paired_confirm_v2 = adjust_paired_family_holm({
            "v2_sym_vs_stock_inky_sym": paired_compare_fsi01(conf_items["adapted_inky_v2"], conf_items["stock_inky"]),
            "v2_sym_vs_int4_sym": paired_compare_fsi01(conf_items["adapted_inky_v2"], conf_items["stock_intellect4"]),
            "v2_sym_vs_rules_only": paired_compare_fsi01(conf_items["adapted_inky_v2"], conf_items["rules_only"]),
            "v2_sym_vs_v2_neu": paired_compare_fsi01(conf_items["adapted_inky_v2"], conf_items["adapted_inky_v2_neural_only"]),
        })

        # 5. MAM-01 frontier on fresh dev_confirm_v2 AND on dev_eval
        frontier_confirm = compute_mam01_frontier({
            "rules_only_ctrl": {**confirm_res["rules_only"], "tokens_per_root": 0.0},
            "oracle_ctrl": {**confirm_res["oracle_extraction"], "tokens_per_root": 0.0},
            "stock_intellect4_symbolic": confirm_res["stock_intellect4"],
            "stock_inky_symbolic": confirm_res["stock_inky"],
            "adapted_inky_v2_neural": confirm_res["adapted_inky_v2_neural_only"],
            "adapted_inky_v2_symbolic": confirm_res["adapted_inky_v2"],
        }, min_full_close_floor=Q(8, 10), min_evidence_f1_floor=Q(85, 100), max_false_reconciliation_floor=Q(5, 100))

        frontier_dev_eval = compute_mam01_frontier({
            "rules_only_ctrl": {**controls["rules_only"]["summary"], "tokens_per_root": 0.0},
            "oracle_ctrl": {**controls["oracle_extraction"]["summary"], "tokens_per_root": 0.0},
            "stock_intellect4_neural": v1_comp["arms"]["stock_intellect4"]["neural_only"],
            "stock_intellect4_symbolic": v1_comp["arms"]["stock_intellect4"]["symbolic_ledger_assisted"],
            "stock_inky_neural": v1_comp["arms"]["stock_inky"]["neural_only"],
            "stock_inky_symbolic": v1_comp["arms"]["stock_inky"]["symbolic_ledger_assisted"],
            "adapted_inky_v1_neural": v1_comp["arms"]["adapted_inky"]["neural_only"],
            "adapted_inky_v1_symbolic": v1_comp["arms"]["adapted_inky"]["symbolic_ledger_assisted"],
            "adapted_inky_v2_neural": v2_dev_eval["neural_only"]["summary"],
            "adapted_inky_v2_symbolic": v2_dev_eval["symbolic_ledger_assisted"]["summary"],
        }, min_full_close_floor=Q(8, 10), min_evidence_f1_floor=Q(85, 100), max_false_reconciliation_floor=Q(5, 100))

        # 6. Export combined verified v2 Distillfall bundle (all 5,000 decisions + v1 teacher rollouts + v2 thinking verified traces!)
        prev_teach = R._read_jsonl(args.run_dir / "verified_teacher_rollouts.jsonl") if (args.run_dir / "verified_teacher_rollouts.jsonl").exists() else []
        combined_traces = list(export_traces)
        for pt in prev_teach:
            combined_traces.append({
                "root_id": pt["root_id"],
                "split": "train",
                "family": pt["family"],
                "mode": pt["mode"],
                "trace_source": pt["trace_source"],
                "turns": pt.get("turns", 1),
                "has_reasoning_content": False,
                "ledger_verified_full_close": True,
                "assistant_output": pt.get("raw_final", ""),
            })
        df_manifest = export_verified_distillfall_bundle(
            args.data_dir / "distillfall_verified_export_v2",
            train_roots=train_roots,
            verified_traces=combined_traces,
            dev_roots=dev_roots,
        )

        bill_post = R.snapshot_tinker_billing(tinker, tracker)
        receipt_v2 = {
            "schema": "evalmath.account_inky_01.v2_comparison_receipt.v1",
            "campaign_id": CAMPAIGN_ID,
            "captured_utc": R._utc_now(),
            "evidence_level": "empirical free-tier API comparison on dev_eval (n=128) + fresh untouched dev_confirm_v2 (n=128); sealed_500 unopened",
            "sealed_status": "SEALED_PRESERVED_UNOPENED",
            "models": {
                "stock_intellect4": FREE_INTELLECT4_MODEL,
                "stock_inky": FREE_TINKER_MODEL,
                "adapted_inky_v1_uri": v1_comp["models"]["adapted_inky_uri"],
                "adapted_inky_v2_uri": sel_uri,
                "adapted_inky_v2_checkpoint": sel_ck,
            },
            "billing": {
                "preflight": bill_pre,
                "postflight": bill_post,
                "free_sku_cost_delta_usd": round(bill_post["free_usd"] - bill_pre["free_usd"], 6),
                "throttle_events": tracker.events,
                "throttle_backoff_s": round(tracker.backoff_s, 2),
            },
            "training_summary": {k: v for k, v in tr_rec.items() if k != "step_logs"},
            "dev_eval_128": {
                "stock_intellect4": v1_comp["arms"]["stock_intellect4"],
                "stock_inky": v1_comp["arms"]["stock_inky"],
                "adapted_inky_v1": v1_comp["arms"]["adapted_inky"],
                "adapted_inky_v2": {m: v2_dev_eval[m]["summary"] for m in ("neural_only", "symbolic_ledger_assisted")},
                "paired_fsi01_holm": paired_dev_eval,
                "mam01_frontier": frontier_dev_eval,
            },
            "dev_confirm_v2_128_fresh": {
                "n": len(dev_confirm_v2),
                "joint_triples_n": len(conf_joint_parents),
                "arms": confirm_res,
                "paired_fsi01_holm": paired_confirm_v2,
                "mam01_frontier": frontier_confirm,
            },
            "retention": {
                "stock_inky": v1_comp["retention"]["stock_inky"],
                "adapted_inky_v1": v1_comp["retention"]["adapted_inky"],
                "adapted_inky_v2": ret_v2,
            },
            "distillfall_export_v2_manifest": df_manifest,
        }
        out_fp = args.receipt_dir / "account_inky_01_v2_comparison.json"
        R._write_json(out_fp, receipt_v2)
        print(f"[v2 DONE] Saved -> {out_fp}", flush=True)
        print(json.dumps({
            "free_sku_delta_usd": receipt_v2["billing"]["free_sku_cost_delta_usd"],
            "dev_eval_v2_sym": v2_dev_eval["symbolic_ledger_assisted"]["summary"]["full_correct_close_rate"],
            "dev_eval_v2_neu": v2_dev_eval["neural_only"]["summary"]["full_correct_close_rate"],
            "confirm_v2_int4_sym": confirm_res["stock_intellect4"]["full_correct_close_rate"],
            "confirm_v2_stock_inky_sym": confirm_res["stock_inky"]["full_correct_close_rate"],
            "confirm_v2_adapted_v2_sym": confirm_res["adapted_inky_v2"]["full_correct_close_rate"],
            "confirm_v2_adapted_v2_neu": confirm_res["adapted_inky_v2_neural_only"]["full_correct_close_rate"],
            "confirm_v2_admissible": frontier_confirm["admissible_arms"],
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
