"""Independent 9-gate accounting verifier, controls, FSI-01 inference, and MAM-01 frontier.

Crucial invariant: balance alone NEVER counts as correctness. A balanced journal
with a wrong account, wrong period, wrong entity, wrong reversal linkage, missing
or extra distractor document citation, or wrong final statement MUST fail.
"""

from __future__ import annotations

import copy
import json
import re
from collections import Counter
from fractions import Fraction as Q
from typing import Any, Mapping, Sequence

from spiral_ln.accounting_gym import INCONSISTENCY_CODES
from spiral_ln.accounting_gym.ledger import (
    ChartOfAccounts,
    Account,
    check_observable_bundle_consistency,
    convert_fx_minor,
    parse_and_replay_raw_entries,
    replay_ledger,
    round_fraction_minor,
)
from spiral_ln.evaluation_finite_sample import (
    clopper_pearson_bracket,
    exact_mcnemar,
    holm_adjust,
)

STATEMENT_KEYS = (
    "total_assets_minor",
    "total_liabilities_minor",
    "total_equity_minor",
    "net_income_minor",
    "ending_cash_minor",
    "balanced",
)

NEURAL_ONLY_SYSTEM_PROMPT = (
    "You are an exact double-entry accounting engine operating in integer minor units. "
    "Read the entity, period, currency, rounding policy, Chart of Accounts, opening balances, and source documents. "
    "Ignore distractor documents that do not support a posting. Never fabricate postings if evidence is missing, "
    "belongs to the wrong entity/period, or contradicts itself: in those cases abstain with the exact inconsistency_code "
    "and conflicting/missing doc_refs. "
    "Respond with ONE strict JSON object ONLY (no markdown fences, no prose, ALL monetary amounts as strict integers in minor units):\n"
    '{"action":"post"|"abstain",'
    '"inconsistency_code":null|"<exact code>",'
    '"doc_refs":["<sorted supporting or conflicting/missing doc_id>"],'
    '"journal_entries":[{"entry_id":"JE-01","entity_id":"<id>","period":"YYYY-MM","currency":"<CUR>",'
    '"reverses_ref":null|"<prior entry id>","doc_refs":["<doc_id>"],'
    '"lines":[{"account_id":"<exact CoA id>","side":"debit"|"credit","amount_minor":<positive int>}]}],'
    '"final_statements":{"total_assets_minor":<int>,"total_liabilities_minor":<int>,'
    '"total_equity_minor":<int>,"net_income_minor":<int>,"ending_cash_minor":<int>,"balanced":true|false},'
    '"reason":"<concise checkable justification>"}'
)

SYMBOLIC_ASSISTED_SYSTEM_PROMPT = (
    "You are a compact accounting extractor feeding an executable exact minor-unit double-entry ledger. "
    "Read the entity, period, currency, rounding policy, Chart of Accounts, opening balances, and source documents. "
    "Ignore distractor documents. Emit exact structured postings and supporting doc_refs, OR abstain with the exact "
    "inconsistency_code and conflicting/missing doc_refs if evidence is missing, wrong-period/entity, or contradictory. "
    "The executable ledger will replay your postings to compute final statements and may return one verifier error message for repair. "
    "Respond with ONE strict JSON object ONLY (no markdown fences, no prose, ALL monetary amounts as strict integers in minor units):\n"
    '{"action":"post"|"abstain",'
    '"inconsistency_code":null|"<exact code>",'
    '"doc_refs":["<sorted supporting or conflicting/missing doc_id>"],'
    '"journal_entries":[{"entry_id":"JE-01","entity_id":"<id>","period":"YYYY-MM","currency":"<CUR>",'
    '"reverses_ref":null|"<prior entry id>","doc_refs":["<doc_id>"],'
    '"lines":[{"account_id":"<exact CoA id>","side":"debit"|"credit","amount_minor":<positive int>}]}],'
    '"reason":"<concise checkable justification>"}'
)


def coa_from_dict(d: Mapping[str, Any]) -> ChartOfAccounts:
    return ChartOfAccounts(
        entity_id=str(d["entity_id"]),
        currency=str(d["currency"]),
        accounts=tuple(
            Account(
                account_id=str(a["account_id"]),
                name=str(a["name"]),
                account_type=str(a["account_type"]),
                role=str(a["role"]),
            )
            for a in d["accounts"]
        ),
    )


def format_root_user_prompt(root: Mapping[str, Any], *, include_final_statements_hint: bool) -> str:
    """Render identical public task payload (ZERO gold fields)."""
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
            {
                "doc_id": d["doc_id"],
                "doc_type": d["doc_type"],
                "text": d["text"],
            }
            for d in root["documents"]
        ],
    }
    if include_final_statements_hint:
        payload["mode"] = "neural_only_compute_final_statements"
    else:
        payload["mode"] = "symbolic_ledger_assisted_emit_postings_only"
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def parse_model_json(raw_text: str) -> tuple[dict[str, Any] | None, str | None]:
    """Strictly parse a single JSON object (accepts optional ```json fence)."""
    s = (raw_text or "").strip()
    if not s:
        return None, "empty_output"
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", s, flags=re.DOTALL | re.IGNORECASE)
    if fence:
        s = fence.group(1).strip()
    try:
        obj = json.loads(s, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(f"non_finite:{c}")))
        if isinstance(obj, dict):
            return obj, None
        return None, "top_level_not_object"
    except Exception:
        pass
    # Fallback: extract single outermost balanced {...} object
    start = s.find("{")
    if start == -1:
        return None, "no_json_object"
    depth = 0
    in_str = False
    esc = False
    for idx in range(start, len(s)):
        ch = s[idx]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        obj = json.loads(
                            s[start : idx + 1],
                            parse_constant=lambda c: (_ for _ in ()).throw(ValueError(f"non_finite:{c}")),
                        )
                        if isinstance(obj, dict):
                            return obj, None
                    except Exception as exc:
                        return None, f"json_decode_error:{exc}"
                    break
    return None, "unbalanced_json"


def _canonical_entry_multiset(entries: Sequence[Mapping[str, Any]]) -> Counter[tuple[Any, ...]]:
    """Order-invariant canonical representation of journal entries & lines.

    Captures entity, period, currency, reverses_ref, and exact multiset of
    (account_id, side, amount_minor) per entry!
    """
    counter: Counter[tuple[Any, ...]] = Counter()
    for e in entries:
        line_bag = tuple(
            sorted((str(ln["account_id"]), str(ln["side"]).lower(), int(ln["amount_minor"])) for ln in e["lines"])
        )
        key = (
            str(e["entity_id"]),
            str(e["period"]),
            str(e["currency"]),
            str(e["reverses_ref"]) if e.get("reverses_ref") else None,
            line_bag,
        )
        counter[key] += 1
    return counter


def _canonical_posting_bag(entries: Sequence[Mapping[str, Any]]) -> Counter[tuple[str, str, int]]:
    bag: Counter[tuple[str, str, int]] = Counter()
    for e in entries:
        for ln in e["lines"]:
            bag[(str(ln["account_id"]), str(ln["side"]).lower(), int(ln["amount_minor"]))] += 1
    return bag


def _citation_metrics(pred_refs: set[str], gold_refs: set[str]) -> tuple[float, float, float, bool]:
    if not gold_refs and not pred_refs:
        return 1.0, 1.0, 1.0, True
    if not pred_refs:
        return 0.0, 0.0, 0.0, False
    if not gold_refs:
        return 0.0, 1.0, 0.0, False
    inter = len(pred_refs & gold_refs)
    prec = inter / len(pred_refs)
    rec = inter / len(gold_refs)
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    return round(prec, 6), round(rec, 6), round(f1, 6), (pred_refs == gold_refs)


def _statements_match(got: Any, gold: Mapping[str, Any]) -> bool:
    if not isinstance(got, dict):
        return False
    for k in STATEMENT_KEYS:
        if k not in got:
            return False
        if k == "balanced":
            if got[k] is not bool(gold[k]):
                return False
        else:
            if type(got[k]) is not int or got[k] != int(gold[k]):
                return False
    return True


def verify_submission(
    root: Mapping[str, Any],
    raw_output_or_obj: str | Mapping[str, Any],
    *,
    mode: str = "neural_only",
) -> dict[str, Any]:
    """Independently verify a model submission across all 9 orthogonal gates."""
    if mode not in ("neural_only", "symbolic_ledger_assisted"):
        raise ValueError(f"Unknown mode={mode!r}")

    gold = root["gold"]
    gold_action = str(gold["action"])
    gold_code = gold.get("inconsistency_code")
    gold_doc_refs = set(str(x) for x in gold["doc_refs"])
    gold_entries = gold["journal_entries"]
    gold_stmts = gold["final_statements"]

    if isinstance(raw_output_or_obj, str):
        obj, parse_err = parse_model_json(raw_output_or_obj)
    elif isinstance(raw_output_or_obj, Mapping):
        obj, parse_err = dict(raw_output_or_obj), None
    else:
        obj, parse_err = None, "unsupported_type"

    res: dict[str, Any] = {
        "root_id": root["root_id"],
        "family": root["family"],
        "split": root.get("split", ""),
        "mode": mode,
        "gold_action": gold_action,
        "valid_schema": False,
        "parse_error": parse_err,
        "action_exact": False,
        "pred_action": None,
        "inconsistency_code_exact": False,
        "balanced_entries": False,
        "balanced_wrong_journal": False,
        "accounts_exact": False,
        "entity_and_period_exact": False,
        "reversals_exact": False,
        "exact_journal_match": False,
        "evidence_precision": 0.0,
        "evidence_recall": 0.0,
        "evidence_f1": 0.0,
        "evidence_grounding_exact": False,
        "statement_exact": False,
        "replayed_statement_exact": False,
        "aggregation_gap": False,
        "false_reconciliation": False,
        "false_abstention": False,
        "full_correct_close": False,
        "errors": [],
    }
    if obj is None:
        res["errors"].append(parse_err or "invalid_json")
        return res

    pred_action = obj.get("action")
    if pred_action not in ("post", "abstain"):
        res["errors"].append(f"invalid_action:{pred_action!r}")
        return res
    res["pred_action"] = pred_action
    res["action_exact"] = (pred_action == gold_action)

    raw_doc_refs = obj.get("doc_refs")
    if not isinstance(raw_doc_refs, list):
        res["errors"].append("doc_refs_not_list")
        return res
    pred_refs = {str(x).strip() for x in raw_doc_refs if str(x).strip()}
    # Also union entry-level doc_refs if present for grounding audit
    raw_entries = obj.get("journal_entries")
    if not isinstance(raw_entries, list):
        res["errors"].append("journal_entries_not_list")
        return res

    if pred_action == "abstain":
        pred_code = obj.get("inconsistency_code")
        res["valid_schema"] = isinstance(pred_code, str) and (len(raw_entries) == 0)
        res["inconsistency_code_exact"] = (pred_code == gold_code)
        prec, rec, f1, ev_ex = _citation_metrics(pred_refs, gold_doc_refs)
        res["evidence_precision"] = prec
        res["evidence_recall"] = rec
        res["evidence_f1"] = f1
        res["evidence_grounding_exact"] = ev_ex

        if gold_action == "abstain":
            res["balanced_entries"] = (len(raw_entries) == 0)
            res["accounts_exact"] = (len(raw_entries) == 0)
            res["entity_and_period_exact"] = True
            res["reversals_exact"] = True
            res["statement_exact"] = True
            res["replayed_statement_exact"] = True
            res["exact_journal_match"] = bool(res["valid_schema"] and res["inconsistency_code_exact"])
            res["full_correct_close"] = bool(res["exact_journal_match"] and ev_ex)
            if not res["inconsistency_code_exact"]:
                res["errors"].append(f"wrong_inconsistency_code:{pred_code!r}!={gold_code!r}")
            if not ev_ex:
                res["errors"].append("abstain_evidence_refs_mismatch")
        else:
            res["false_abstention"] = True
            res["errors"].append("false_abstention_on_valid_root")
        return res

    # pred_action == "post"
    if gold_action == "abstain":
        res["false_reconciliation"] = True
        res["errors"].append(f"false_reconciliation_expected_abstain:{gold_code}")

    if obj.get("inconsistency_code") is not None:
        res["errors"].append("post_must_have_null_inconsistency_code")
    else:
        res["inconsistency_code_exact"] = (gold_action == "post")

    # Gather union of top-level and entry-level doc_refs
    entry_refs_union = set(pred_refs)
    for e in raw_entries:
        if isinstance(e, dict) and isinstance(e.get("doc_refs"), list):
            entry_refs_union.update(str(x).strip() for x in e["doc_refs"] if str(x).strip())

    # Check if every entry in raw_entries is balanced strictly as int minor units, even if wrong entity/account
    coa = coa_from_dict(root["chart_of_accounts"])
    parsed_entries, replay, replay_errors = parse_and_replay_raw_entries(
        coa,
        root["opening_balances_minor"],
        raw_entries,
        entity_id=root["entity_id"],
        period=root["period"],
    )
    res["errors"].extend(replay_errors)

    # Strict balance check (independent of account/period/entity correctness!)
    all_bal = len(raw_entries) > 0
    for e in raw_entries:
        if not isinstance(e, dict) or not isinstance(e.get("lines"), list) or len(e["lines"]) < 2:
            all_bal = False
            break
        d_s = 0
        c_s = 0
        for ln in e["lines"]:
            if not isinstance(ln, dict) or type(ln.get("amount_minor")) is not int or ln["amount_minor"] <= 0:
                all_bal = False
                break
            sd = str(ln.get("side") or "").lower()
            if sd == "debit":
                d_s += ln["amount_minor"]
            elif sd == "credit":
                c_s += ln["amount_minor"]
            else:
                all_bal = False
                break
        if not all_bal or d_s != c_s or d_s <= 0:
            all_bal = False
            break
    res["balanced_entries"] = all_bal
    res["valid_schema"] = bool(parsed_entries is not None and replay is not None and not replay_errors and obj.get("inconsistency_code") is None)

    prec, rec, f1, ev_ex = _citation_metrics(entry_refs_union, gold_doc_refs)
    res["evidence_precision"] = prec
    res["evidence_recall"] = rec
    res["evidence_f1"] = f1
    res["evidence_grounding_exact"] = ev_ex

    if gold_action == "abstain" or parsed_entries is None:
        if all_bal:
            res["balanced_wrong_journal"] = True
        return res

    # Independent checks against gold
    parsed_dicts = [e.to_dict() for e in parsed_entries]
    gold_ent_per_ok = all(
        str(e.get("entity_id")) == root["entity_id"] and str(e.get("period")) == root["period"] and str(e.get("currency")) == root["currency"]
        for e in raw_entries
        if isinstance(e, dict)
    )
    res["entity_and_period_exact"] = gold_ent_per_ok

    pred_bag = _canonical_posting_bag(parsed_dicts)
    gold_bag = _canonical_posting_bag(gold_entries)
    res["accounts_exact"] = (pred_bag == gold_bag)

    pred_revs = Counter(str(e["reverses_ref"]) if e.get("reverses_ref") else None for e in parsed_dicts)
    gold_revs = Counter(str(e["reverses_ref"]) if e.get("reverses_ref") else None for e in gold_entries)
    res["reversals_exact"] = (pred_revs == gold_revs)

    # Full entry multiset match (guarantees posting grouping + reversal linkage + entity/period/currency + amounts + accounts!)
    pred_ms = _canonical_entry_multiset(parsed_dicts)
    gold_ms = _canonical_entry_multiset(gold_entries)
    res["exact_journal_match"] = bool(
        res["valid_schema"]
        and all_bal
        and gold_ent_per_ok
        and res["accounts_exact"]
        and res["reversals_exact"]
        and pred_ms == gold_ms
    )
    if all_bal and not res["exact_journal_match"]:
        res["balanced_wrong_journal"] = True

    # Replayed statements from model's OWN emitted postings
    if replay is not None:
        replayed_summary = replay.statements.summary_dict()
        res["replayed_statement_exact"] = _statements_match(replayed_summary, gold_stmts)
    else:
        res["replayed_statement_exact"] = False

    if mode == "symbolic_ledger_assisted":
        # Executable ledger computes final statements from model's postings!
        res["statement_exact"] = res["replayed_statement_exact"]
        res["aggregation_gap"] = False
    else:
        # Neural-only must report final_statements itself AND match gold!
        reported = obj.get("final_statements")
        res["statement_exact"] = _statements_match(reported, gold_stmts)
        res["aggregation_gap"] = bool(res["replayed_statement_exact"] and not res["statement_exact"])

    # Also verify every entry in the model submission cites ONLY exact required refs for that entry
    if res["exact_journal_match"] and ev_ex:
        # Check entry-level doc refs too so misassigned doc_refs across entries fail
        entry_ref_match = Counter(
            (
                tuple(sorted((ln["account_id"], ln["side"], ln["amount_minor"]) for ln in e["lines"])),
                tuple(sorted(e["doc_refs"])),
            )
            for e in parsed_dicts
        ) == Counter(
            (
                tuple(sorted((ln["account_id"], ln["side"], ln["amount_minor"]) for ln in e["lines"])),
                tuple(sorted(e["doc_refs"])),
            )
            for e in gold_entries
        )
        if not entry_ref_match:
            res["evidence_grounding_exact"] = False
            res["errors"].append("entry_level_doc_ref_assignment_mismatch")

    res["full_correct_close"] = bool(
        res["exact_journal_match"]
        and res["evidence_grounding_exact"]
        and res["statement_exact"]
    )
    return res


def build_symbolic_feedback(root: Mapping[str, Any], raw_output: str) -> tuple[bool, list[str]]:
    """Produce ZERO-GOLD-LEAKAGE verifier feedback for Turn 2 in symbolic_ledger_assisted mode.

    Checks ONLY:
      1. Strict JSON validity & schema
      2. Observable source-document self-consistency (`check_observable_bundle_consistency`)
      3. Valid CoA IDs, strict positive int minor units, balanced debits==credits, entity/period match,
         and that every cited doc_ref actually exists in the document bundle!
    Returns ``(passed_self_consistency, error_messages)``.
    """
    obj, err = parse_model_json(raw_output)
    if obj is None:
        return False, [f"JSON parse error: {err}. Emit ONE strict JSON object with no fences/prose."]
    action = obj.get("action")
    if action not in ("post", "abstain"):
        return False, [f"Invalid action={action!r}; must be 'post' or 'abstain'."]

    bundle_issues = check_observable_bundle_consistency(root)
    doc_ids = {str(d["doc_id"]) for d in root["documents"]}
    errors: list[str] = []

    if action == "abstain":
        code = obj.get("inconsistency_code")
        if code not in INCONSISTENCY_CODES:
            errors.append(f"Invalid inconsistency_code={code!r}; must be one of {list(INCONSISTENCY_CODES)}.")
        if obj.get("journal_entries"):
            errors.append("When action='abstain', journal_entries must be empty [].")
        # If no observable arithmetic/missing-doc/cutoff error exists, warn model neutrally (do NOT reveal gold!)
        if not bundle_issues:
            errors.append("Check carefully: automated document arithmetic, cutoff, duplicate-ref, and linked-doc checks found no issue.")
        return len(errors) == 0, errors

    # action == "post"
    if bundle_issues:
        errors.append(
            "Executable document-consistency check detected issues in the source bundle: "
            + "; ".join(bundle_issues)
            + ". Re-check whether you must abstain with the exact inconsistency_code and conflicting/missing doc_refs."
        )
    if obj.get("inconsistency_code") is not None:
        errors.append("When action='post', inconsistency_code must be null.")

    coa = coa_from_dict(root["chart_of_accounts"])
    _, _, replay_errors = parse_and_replay_raw_entries(
        coa,
        root["opening_balances_minor"],
        obj.get("journal_entries"),
        entity_id=root["entity_id"],
        period=root["period"],
    )
    errors.extend(replay_errors)

    cited = set(str(x) for x in (obj.get("doc_refs") or []))
    for e in obj.get("journal_entries") or []:
        if isinstance(e, dict) and isinstance(e.get("doc_refs"), list):
            cited.update(str(x) for x in e["doc_refs"])
    unknown_refs = sorted(cited - doc_ids)
    if unknown_refs:
        errors.append(f"Unknown doc_refs not in bundle: {unknown_refs}")
    if not obj.get("journal_entries"):
        errors.append("When action='post', journal_entries must be non-empty.")
    return len(errors) == 0, errors


def oracle_extraction_solve(root: Mapping[str, Any]) -> dict[str, Any]:
    """Oracle-extraction control: replays ground-truth postings through exact ledger."""
    gold = root["gold"]
    if gold["action"] == "abstain":
        return {
            "action": "abstain",
            "inconsistency_code": gold["inconsistency_code"],
            "doc_refs": list(gold["doc_refs"]),
            "journal_entries": [],
            "reason": "oracle_detected_inconsistency",
        }
    coa = coa_from_dict(root["chart_of_accounts"])
    _, replay, errs = parse_and_replay_raw_entries(
        coa,
        root["opening_balances_minor"],
        gold["journal_entries"],
        entity_id=root["entity_id"],
        period=root["period"],
    )
    assert replay is not None and not errs, f"Oracle replay failed on {root['root_id']}: {errs}"
    return {
        "action": "post",
        "inconsistency_code": None,
        "doc_refs": list(gold["doc_refs"]),
        "journal_entries": copy.deepcopy(list(gold["journal_entries"])),
        "final_statements": replay.statements.summary_dict(),
        "reason": "oracle_extraction_replayed",
    }


def rules_only_solve(root: Mapping[str, Any]) -> dict[str, Any]:
    """Deterministic rules-only control (no LLM).

    Parses ONLY canonical structured fields present in ``structured_fields`` using
    fixed heuristics (intentional realistic limit: checks observable bundle consistency
    for abstentions, posts standard single-event invoices/bills/depreciation/FX, and
    abstains/fails on compound multi-event close or ambiguous reworded accruals without
    a semantic parser).
    """
    issues = check_observable_bundle_consistency(root)
    if issues:
        # Extract first code and doc IDs referenced
        first = issues[0]
        code = first.split(":", 1)[0].strip()
        m_doc = re.findall(r"doc=([A-Za-z0-9_-]+)", " ".join(issues))
        m_miss = re.findall(r"missing ([A-Za-z0-9_-]+)", " ".join(issues))
        refs = sorted(set(m_doc + m_miss))
        return {
            "action": "abstain",
            "inconsistency_code": code if code in INCONSISTENCY_CODES else "missing_required_document",
            "doc_refs": refs,
            "journal_entries": [],
            "reason": f"rules_detected:{code}",
        }

    coa = coa_from_dict(root["chart_of_accounts"])
    ent = root["entity_id"]
    per = root["period"]
    cur = root["currency"]
    rounding = root["policy"]["rounding_policy"]
    active_docs = [d for d in root["documents"] if not (d.get("structured_fields") or {}).get("is_distractor")]
    if not active_docs:
        return {"action": "abstain", "inconsistency_code": "missing_required_document", "doc_refs": [], "journal_entries": []}

    # Rules-only handles simple single sales_invoice or vendor_bill cleanly; intentionally lacks
    # full compound close / semantic accrual / complex bank-rec synthesis to illustrate the gap.
    entries: list[dict[str, Any]] = []
    all_refs: list[str] = []
    try:
        for idx, d in enumerate(active_docs, 1):
            dt = d["doc_type"]
            sf = d.get("structured_fields") or {}
            did = d["doc_id"]
            if dt == "sales_invoice" and sf.get("recognition") == "earned":
                net = int(sf["subtotal_minor"])
                tax = int(sf.get("tax_minor", 0))
                tot = int(sf["total_minor"])
                lines = [
                    {"account_id": coa.id_for_role("ar"), "side": "debit", "amount_minor": tot},
                    {"account_id": coa.id_for_role("revenue"), "side": "credit", "amount_minor": net},
                ]
                if tax > 0:
                    lines.append({"account_id": coa.id_for_role("tax_payable"), "side": "credit", "amount_minor": tax})
                entries.append({
                    "entry_id": f"JE-{idx:02d}",
                    "entity_id": ent,
                    "period": per,
                    "currency": cur,
                    "reverses_ref": None,
                    "doc_refs": [did],
                    "lines": lines,
                })
                all_refs.append(did)
            elif dt == "vendor_bill" and sf.get("treatment") == "expense":
                net = int(sf["subtotal_minor"])
                tax = int(sf.get("tax_minor", 0))
                tot = int(sf["total_minor"])
                lines = [
                    {"account_id": coa.id_for_role(sf.get("expense_role", "opex")), "side": "debit", "amount_minor": net},
                    {"account_id": coa.id_for_role("ap"), "side": "credit", "amount_minor": tot},
                ]
                if tax > 0:
                    lines.append({"account_id": coa.id_for_role("input_tax"), "side": "debit", "amount_minor": tax})
                entries.append({
                    "entry_id": f"JE-{idx:02d}",
                    "entity_id": ent,
                    "period": per,
                    "currency": cur,
                    "reverses_ref": None,
                    "doc_refs": [did],
                    "lines": lines,
                })
                all_refs.append(did)
            elif dt == "depreciation_notice":
                dep = round_fraction_minor(
                    int(sf["cost_minor"]) - int(sf["salvage_minor"]),
                    int(sf["useful_life_months"]),
                    policy=rounding,
                )
                entries.append({
                    "entry_id": f"JE-{idx:02d}",
                    "entity_id": ent,
                    "period": per,
                    "currency": cur,
                    "reverses_ref": None,
                    "doc_refs": [did],
                    "lines": [
                        {"account_id": coa.id_for_role("dep_expense"), "side": "debit", "amount_minor": dep},
                        {"account_id": coa.id_for_role("accum_dep"), "side": "credit", "amount_minor": dep},
                    ],
                })
                all_refs.append(did)
            elif dt == "fx_memo" and sf.get("fx_stage") == "booking":
                amt = convert_fx_minor(
                    int(sf["foreign_amount_minor"]),
                    str(sf["foreign_currency"]),
                    cur,
                    int(sf["rate_num"]),
                    int(sf["rate_den"]),
                    policy=rounding,
                )
                entries.append({
                    "entry_id": f"JE-{idx:02d}",
                    "entity_id": ent,
                    "period": per,
                    "currency": cur,
                    "reverses_ref": None,
                    "doc_refs": [did],
                    "lines": [
                        {"account_id": coa.id_for_role("ar"), "side": "debit", "amount_minor": amt},
                        {"account_id": coa.id_for_role("revenue"), "side": "credit", "amount_minor": amt},
                    ],
                })
                all_refs.append(did)
            else:
                # Rules baseline misses deferred/capitalized semantics, accruals/reversals, settlements, bank recs
                return {
                    "action": "post",
                    "inconsistency_code": None,
                    "doc_refs": [did],
                    "journal_entries": [],
                    "reason": f"rules_unsupported_doc_type:{dt}",
                }
    except Exception as exc:
        return {"action": "post", "inconsistency_code": None, "doc_refs": [], "journal_entries": [], "reason": str(exc)}

    _, replay, _ = parse_and_replay_raw_entries(coa, root["opening_balances_minor"], entries, entity_id=ent, period=per)
    stmts = replay.statements.summary_dict() if replay else {}
    return {
        "action": "post",
        "inconsistency_code": None,
        "doc_refs": sorted(set(all_refs)),
        "journal_entries": entries,
        "final_statements": stmts,
        "reason": "rules_parsed",
    }


def summarize_verified_panel(items: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Aggregate orthogonal metrics on verified evaluation items."""
    n = len(items)
    if n == 0:
        return {"n": 0}
    post_items = [x for x in items if x["gold_action"] == "post"]
    abs_items = [x for x in items if x["gold_action"] == "abstain"]

    full_ok = sum(1 for x in items if x["full_correct_close"])
    ej_ok = sum(1 for x in items if x["exact_journal_match"])
    bal_ok = sum(1 for x in post_items if x["balanced_entries"])
    bal_wrong = sum(1 for x in items if x["balanced_wrong_journal"])
    false_rec = sum(1 for x in abs_items if x["false_reconciliation"])
    false_abs = sum(1 for x in post_items if x["false_abstention"])
    abs_ok = sum(1 for x in abs_items if x["full_correct_close"])
    stmt_ok = sum(1 for x in post_items if x["statement_exact"])
    rep_ok = sum(1 for x in post_items if x["replayed_statement_exact"])
    agg_gap = sum(1 for x in post_items if x["aggregation_gap"])
    ev_ex = sum(1 for x in items if x["evidence_grounding_exact"])
    rev_ok = sum(1 for x in post_items if x["reversals_exact"])
    ep_ok = sum(1 for x in post_items if x["entity_and_period_exact"])

    tot_tok = sum(int(x.get("total_tokens", 0)) for x in items)
    tot_pt = sum(int(x.get("prompt_tokens", 0)) for x in items)
    tot_ct = sum(int(x.get("output_tokens", 0)) for x in items)
    tot_wall = sum(float(x.get("wall_s", 0.0)) for x in items)

    by_family: dict[str, dict[str, Any]] = {}
    fams = sorted({str(x["family"]) for x in items})
    for fam in fams:
        sub = [x for x in items if x["family"] == fam]
        by_family[fam] = {
            "n": len(sub),
            "exact_journal_rate": round(sum(1 for x in sub if x["exact_journal_match"]) / len(sub), 4),
            "full_close_rate": round(sum(1 for x in sub if x["full_correct_close"]) / len(sub), 4),
            "evidence_f1": round(sum(float(x["evidence_f1"]) for x in sub) / len(sub), 4),
            "false_reconciliation_count": sum(1 for x in sub if x["false_reconciliation"]),
        }

    # Exact outward Clopper-Pearson 95% bracket for small/medium panels (n <= 200);
    # exact Beta-quantile Clopper-Pearson for large panels (n > 200) to avoid huge rational powers.
    if n <= 200:
        cp = clopper_pearson_bracket(full_ok, n, Q(1, 20), bits=18)
        cp_lo, cp_hi = round(float(cp["lower_outward"]), 4), round(float(cp["upper_outward"]), 4)
    else:
        from scipy.stats import beta as sp_beta
        cp_lo = 0.0 if full_ok == 0 else round(float(sp_beta.ppf(0.025, full_ok, n - full_ok + 1)), 4)
        cp_hi = 1.0 if full_ok == n else round(float(sp_beta.ppf(0.975, full_ok + 1, n - full_ok)), 4)

    return {
        "n": n,
        "n_post": len(post_items),
        "n_abstain": len(abs_items),
        "exact_journal_count": ej_ok,
        "exact_journal_accuracy": round(ej_ok / n, 4),
        "full_close_count": full_ok,
        "full_correct_close_rate": round(full_ok / n, 4),
        "full_close_cp95_lower": cp_lo,
        "full_close_cp95_upper": cp_hi,
        "balanced_entry_rate_post": round(bal_ok / len(post_items), 4) if post_items else 0.0,
        "balanced_wrong_journal_count": bal_wrong,
        "balanced_wrong_journal_rate": round(bal_wrong / n, 4),
        "false_reconciliation_count": false_rec,
        "false_reconciliation_rate": round(false_rec / len(abs_items), 4) if abs_items else 0.0,
        "false_abstention_count": false_abs,
        "false_abstention_rate": round(false_abs / len(post_items), 4) if post_items else 0.0,
        "abstain_full_accuracy": round(abs_ok / len(abs_items), 4) if abs_items else 0.0,
        "statement_exact_rate_post": round(stmt_ok / len(post_items), 4) if post_items else 0.0,
        "replayed_statement_exact_rate_post": round(rep_ok / len(post_items), 4) if post_items else 0.0,
        "aggregation_gap_count": agg_gap,
        "aggregation_gap_rate_post": round(agg_gap / len(post_items), 4) if post_items else 0.0,
        "evidence_precision_mean": round(sum(float(x["evidence_precision"]) for x in items) / n, 4),
        "evidence_recall_mean": round(sum(float(x["evidence_recall"]) for x in items) / n, 4),
        "evidence_f1_mean": round(sum(float(x["evidence_f1"]) for x in items) / n, 4),
        "evidence_exact_rate": round(ev_ex / n, 4),
        "reversals_exact_rate_post": round(rev_ok / len(post_items), 4) if post_items else 0.0,
        "entity_period_exact_rate_post": round(ep_ok / len(post_items), 4) if post_items else 0.0,
        "prompt_tokens": tot_pt,
        "output_tokens": tot_ct,
        "total_tokens": tot_tok,
        "tokens_per_root": round(tot_tok / n, 1),
        "verified_yield_per_1k_tokens": round((full_ok / (tot_tok / 1000.0)), 4) if tot_tok > 0 else 0.0,
        "total_wall_s": round(tot_wall, 3),
        "seconds_per_verified_close": round(tot_wall / full_ok, 4) if full_ok > 0 else None,
        "by_family": by_family,
    }


def paired_compare_fsi01(
    candidate_items: Sequence[Mapping[str, Any]],
    baseline_items: Sequence[Mapping[str, Any]],
    *,
    metric: str = "full_correct_close",
) -> dict[str, Any]:
    """Paired exact McNemar comparison indexed strictly by ``root_id`` using FSI-01."""
    cmap = {x["root_id"]: int(bool(x[metric])) for x in candidate_items}
    bmap = {x["root_id"]: int(bool(x[metric])) for x in baseline_items}
    common = sorted(set(cmap) & set(bmap))
    if not common:
        raise ValueError("No overlapping root_ids for paired comparison")
    c_arr = [cmap[r] for r in common]
    b_arr = [bmap[r] for r in common]
    mc = exact_mcnemar(c_arr, b_arr)
    diff = (sum(c_arr) - sum(b_arr)) / len(common)
    return {
        "metric": metric,
        "n_paired_roots": len(common),
        "candidate_rate": round(sum(c_arr) / len(common), 4),
        "baseline_rate": round(sum(b_arr) / len(common), 4),
        "delta": round(diff, 4),
        "candidate_only": int(mc["candidate_only"]),
        "baseline_only": int(mc["baseline_only"]),
        "ties": int(mc["ties"]),
        "discordant": int(mc["discordant"]),
        "p_exact": float(mc["p_exact"]),
        "p_exact_rational": str(mc["p_exact"]),
    }


def adjust_paired_family_holm(comparisons: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    names = sorted(comparisons.keys())
    p_vals = [Q(comparisons[nm]["p_exact_rational"]) for nm in names]
    adj = holm_adjust(p_vals)
    out: dict[str, dict[str, Any]] = {}
    for nm, a in zip(names, adj):
        row = dict(comparisons[nm])
        row["p_holm"] = float(a)
        row["p_holm_rational"] = str(a)
        out[nm] = row
    return out


def compute_mam01_frontier(
    arms: Mapping[str, Mapping[str, Any]],
    *,
    min_full_close_floor: Q = Q(8, 10),
    min_evidence_f1_floor: Q = Q(85, 100),
    max_false_reconciliation_floor: Q = Q(5, 100),
) -> dict[str, Any]:
    """MAM-01 three-axis frontier: (utility, assurance, -cost) with non-compensatory floors.

    - ``utility``: ``full_correct_close_rate``
    - ``assurance``: ``min(evidence_f1_mean, 1 - false_reconciliation_rate)``
    - ``cost``: ``tokens_per_root`` (lower is better; stored upward as ``-tokens_per_root``)
    Hard feasibility floors are non-compensatory: low tokens or high utility cannot
    compensate for violating ``false_reconciliation_rate <= floor`` or ``evidence_f1 >= floor``.
    """
    rows: list[dict[str, Any]] = []
    for name, s in sorted(arms.items()):
        util = Q(str(s["full_correct_close_rate"]))
        ev = Q(str(s["evidence_f1_mean"]))
        fr = Q(str(s["false_reconciliation_rate"]))
        assurance = min(ev, Q(1) - fr)
        cost_tok = Q(str(s.get("tokens_per_root", 0.0)))
        floors_pass = (
            util >= min_full_close_floor
            and ev >= min_evidence_f1_floor
            and fr <= max_false_reconciliation_floor
        )
        rows.append({
            "arm": name,
            "utility": float(util),
            "assurance": float(assurance),
            "evidence_f1": float(ev),
            "false_reconciliation_rate": float(fr),
            "cost_tokens_per_root": float(cost_tok),
            "floors_pass": floors_pass,
            "_q": (util, assurance, -cost_tok),
        })

    # Pareto nondominated set across (utility, assurance, -cost)
    for r in rows:
        dominated = False
        for o in rows:
            if o["arm"] == r["arm"]:
                continue
            if (
                o["_q"][0] >= r["_q"][0]
                and o["_q"][1] >= r["_q"][1]
                and o["_q"][2] >= r["_q"][2]
                and o["_q"] != r["_q"]
            ):
                dominated = True
                break
        r["pareto_nondominated"] = not dominated
    for r in rows:
        del r["_q"]

    admissible = [r for r in rows if r["floors_pass"]]
    winner = (
        max(admissible, key=lambda r: (r["utility"], r["assurance"], -r["cost_tokens_per_root"]))["arm"]
        if admissible
        else "HOLD_NO_ARM_CLEARS_FLOORS"
    )
    return {
        "floors": {
            "min_full_close": float(min_full_close_floor),
            "min_evidence_f1": float(min_evidence_f1_floor),
            "max_false_reconciliation": float(max_false_reconciliation_floor),
        },
        "arms": rows,
        "admissible_arms": [r["arm"] for r in admissible],
        "recommended_release": winner,
    }
