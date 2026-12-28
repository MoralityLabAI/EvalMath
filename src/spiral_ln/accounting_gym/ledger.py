"""Exact integer minor-unit double-entry ledger with immutable replay.

Every monetary value is stored strictly as a Python ``int`` in minor units
(cents for USD/EUR/GBP/CHF/CAD, whole yen for JPY). Floating-point values and
booleans are rejected fail-closed at every boundary. Rational rates (tax, FX,
depreciation proration) use exact ``fractions.Fraction`` converted to minor units
via ``decimal.Decimal`` under an explicitly declared rounding policy.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, localcontext
from fractions import Fraction
from typing import Any, Mapping, Sequence

CURRENCY_DECIMALS: dict[str, int] = {
    "USD": 2,
    "EUR": 2,
    "GBP": 2,
    "CHF": 2,
    "CAD": 2,
    "JPY": 0,
}

ROUNDING_POLICIES: dict[str, str] = {
    "ROUND_HALF_EVEN": ROUND_HALF_EVEN,
    "ROUND_HALF_UP": ROUND_HALF_UP,
    "ROUND_DOWN": ROUND_DOWN,
}

ACCOUNT_TYPES = (
    "asset",
    "contra_asset",
    "liability",
    "equity",
    "revenue",
    "contra_revenue",
    "expense",
)

DEBIT_NORMAL_TYPES = frozenset({"asset", "expense", "contra_revenue"})
CREDIT_NORMAL_TYPES = frozenset({"contra_asset", "liability", "equity", "revenue"})
INCOME_STMT_TYPES = frozenset({"revenue", "contra_revenue", "expense"})


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def sha256_json(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def is_strict_int(val: Any) -> bool:
    return type(val) is int


def require_strict_int(val: Any, field: str, *, min_value: int | None = None) -> int:
    if type(val) is not int:
        raise ValueError(f"{field} must be strict int minor units (got {type(val).__name__}: {val!r})")
    if min_value is not None and val < min_value:
        raise ValueError(f"{field} must be >= {min_value} (got {val})")
    return val


def round_fraction_minor(num: int, den: int, policy: str = "ROUND_HALF_EVEN") -> int:
    """Round exact rational ``num / den`` to integer minor units under ``policy``."""
    require_strict_int(num, "num")
    require_strict_int(den, "den", min_value=1)
    if policy not in ROUNDING_POLICIES:
        raise ValueError(f"Unknown rounding policy: {policy!r}")
    # Exact tie-aware integer arithmetic avoids finite-precision Decimal division artifacts!
    q, r = divmod(abs(num), den)
    sign = -1 if num < 0 else 1
    if r == 0:
        return sign * q
    twice_r = 2 * r
    if policy == "ROUND_DOWN":
        return sign * q
    if policy == "ROUND_HALF_UP":
        return sign * (q + (1 if twice_r >= den else 0))
    # ROUND_HALF_EVEN
    if twice_r > den:
        return sign * (q + 1)
    if twice_r < den:
        return sign * q
    return sign * (q + (1 if (q % 2 == 1) else 0))


def convert_fx_minor(
    foreign_minor: int,
    foreign_currency: str,
    functional_currency: str,
    rate_num: int,
    rate_den: int,
    policy: str = "ROUND_HALF_EVEN",
) -> int:
    """Convert ``foreign_minor`` units using exact FX quote ``rate_num / rate_den``
    (functional major units per 1 foreign major unit) into functional minor units.
    """
    require_strict_int(foreign_minor, "foreign_minor")
    f_dec = CURRENCY_DECIMALS[foreign_currency]
    t_dec = CURRENCY_DECIMALS[functional_currency]
    frac = Fraction(foreign_minor, 10**f_dec) * Fraction(rate_num, rate_den) * (10**t_dec)
    return round_fraction_minor(frac.numerator, frac.denominator, policy=policy)


def format_minor(amount_minor: int, currency: str) -> str:
    """Human-readable exact fixed-decimal string (never uses float)."""
    require_strict_int(amount_minor, "amount_minor")
    dec = CURRENCY_DECIMALS[currency]
    sign = "-" if amount_minor < 0 else ""
    mag = abs(amount_minor)
    if dec == 0:
        return f"{sign}{mag} {currency}"
    scale = 10**dec
    whole, frac = divmod(mag, scale)
    return f"{sign}{whole}.{frac:0{dec}d} {currency}"


def decimal_str_minor(amount_minor: int, currency: str) -> str:
    require_strict_int(amount_minor, "amount_minor")
    dec = CURRENCY_DECIMALS[currency]
    if dec == 0:
        return str(amount_minor)
    with localcontext() as ctx:
        ctx.prec = 32
        d = Decimal(amount_minor) / Decimal(10**dec)
        return f"{d:.{dec}f}"


@dataclass(frozen=True)
class Account:
    account_id: str
    name: str
    account_type: str
    role: str  # semantic role, e.g., cash, ar, ap, revenue, cogs, ...

    def __post_init__(self) -> None:
        if self.account_type not in ACCOUNT_TYPES:
            raise ValueError(f"Invalid account_type: {self.account_type!r}")
        if not self.account_id or not self.name:
            raise ValueError("Account ID and name must be non-empty")

    @property
    def normal_side(self) -> str:
        return "debit" if self.account_type in DEBIT_NORMAL_TYPES else "credit"

    def to_dict(self) -> dict[str, str]:
        return {
            "account_id": self.account_id,
            "name": self.name,
            "account_type": self.account_type,
            "role": self.role,
        }


@dataclass(frozen=True)
class ChartOfAccounts:
    entity_id: str
    currency: str
    accounts: tuple[Account, ...]

    def __post_init__(self) -> None:
        if self.currency not in CURRENCY_DECIMALS:
            raise ValueError(f"Unsupported currency: {self.currency!r}")
        ids = [a.account_id for a in self.accounts]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate account_id in ChartOfAccounts")

    def by_id(self) -> dict[str, Account]:
        return {a.account_id: a for a in self.accounts}

    def id_for_role(self, role: str) -> str:
        matches = [a.account_id for a in self.accounts if a.role == role]
        if len(matches) != 1:
            raise KeyError(f"Expected exactly 1 account for role={role!r}, found {matches}")
        return matches[0]

    def to_dict(self) -> dict[str, Any]:
        return {
            "entity_id": self.entity_id,
            "currency": self.currency,
            "accounts": [a.to_dict() for a in self.accounts],
        }


@dataclass(frozen=True)
class PostingLine:
    account_id: str
    side: str  # "debit" | "credit"
    amount_minor: int

    def __post_init__(self) -> None:
        if self.side not in ("debit", "credit"):
            raise ValueError(f"Invalid side: {self.side!r}")
        require_strict_int(self.amount_minor, "amount_minor", min_value=1)

    def to_dict(self) -> dict[str, Any]:
        return {
            "account_id": self.account_id,
            "side": self.side,
            "amount_minor": self.amount_minor,
        }


@dataclass(frozen=True)
class JournalEntry:
    entry_id: str
    entity_id: str
    period: str
    currency: str
    lines: tuple[PostingLine, ...]
    doc_refs: tuple[str, ...]
    reverses_ref: str | None = None
    memo: str = ""

    def __post_init__(self) -> None:
        if not self.entry_id:
            raise ValueError("entry_id required")
        if len(self.lines) < 2:
            raise ValueError("JournalEntry requires at least 2 posting lines")
        if self.currency not in CURRENCY_DECIMALS:
            raise ValueError(f"Unsupported currency: {self.currency!r}")
        d_tot = sum(ln.amount_minor for ln in self.lines if ln.side == "debit")
        c_tot = sum(ln.amount_minor for ln in self.lines if ln.side == "credit")
        if d_tot != c_tot or d_tot <= 0:
            raise ValueError(f"Unbalanced JournalEntry {self.entry_id}: debits={d_tot} credits={c_tot}")

    def total_debits_minor(self) -> int:
        return sum(ln.amount_minor for ln in self.lines if ln.side == "debit")

    def total_credits_minor(self) -> int:
        return sum(ln.amount_minor for ln in self.lines if ln.side == "credit")

    def to_dict(self) -> dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "entity_id": self.entity_id,
            "period": self.period,
            "currency": self.currency,
            "lines": [ln.to_dict() for ln in self.lines],
            "doc_refs": list(self.doc_refs),
            "reverses_ref": self.reverses_ref,
            "memo": self.memo,
        }


@dataclass(frozen=True)
class FinancialStatements:
    entity_id: str
    period: str
    currency: str
    trial_balance_debits_minor: int
    trial_balance_credits_minor: int
    revenue_minor: int
    contra_revenue_minor: int
    expense_minor: int
    net_income_minor: int
    total_assets_minor: int
    total_liabilities_minor: int
    total_equity_minor: int
    ending_cash_minor: int
    opening_equity_minor: int
    retained_earnings_end_minor: int
    identities_hold: bool
    balances_by_account_minor: dict[str, int]

    def summary_dict(self) -> dict[str, Any]:
        return {
            "total_assets_minor": self.total_assets_minor,
            "total_liabilities_minor": self.total_liabilities_minor,
            "total_equity_minor": self.total_equity_minor,
            "revenue_minor": self.revenue_minor - self.contra_revenue_minor,
            "expense_minor": self.expense_minor,
            "net_income_minor": self.net_income_minor,
            "ending_cash_minor": self.ending_cash_minor,
            "balanced": self.identities_hold,
        }

    def full_dict(self) -> dict[str, Any]:
        d = self.summary_dict()
        d.update({
            "entity_id": self.entity_id,
            "period": self.period,
            "currency": self.currency,
            "trial_balance_debits_minor": self.trial_balance_debits_minor,
            "trial_balance_credits_minor": self.trial_balance_credits_minor,
            "contra_revenue_minor": self.contra_revenue_minor,
            "opening_equity_minor": self.opening_equity_minor,
            "retained_earnings_end_minor": self.retained_earnings_end_minor,
            "balances_by_account_minor": dict(sorted(self.balances_by_account_minor.items())),
        })
        return d


@dataclass(frozen=True)
class ReplayResult:
    opening_state_sha256: str
    closing_state_sha256: str
    transition_hashes: tuple[str, ...]
    statements: FinancialStatements


def _normal_effect(account: Account, side: str, amount_minor: int) -> int:
    if account.normal_side == side:
        return amount_minor
    return -amount_minor


def compute_statements(
    coa: ChartOfAccounts,
    normal_balances: Mapping[str, int],
    *,
    entity_id: str,
    period: str,
    opening_equity_minor: int,
) -> FinancialStatements:
    accts = coa.by_id()
    tb_dr = 0
    tb_cr = 0
    rev = 0
    contra_rev = 0
    exp = 0
    assets = 0
    liab = 0
    equity_pre_close = 0
    cash_end = 0
    re_open = 0

    for aid, bal in sorted(normal_balances.items()):
        require_strict_int(bal, f"balance[{aid}]")
        acc = accts[aid]
        if acc.normal_side == "debit":
            if bal >= 0:
                tb_dr += bal
            else:
                tb_cr += -bal
        else:
            if bal >= 0:
                tb_cr += bal
            else:
                tb_dr += -bal

        if acc.account_type == "asset":
            assets += bal
            if acc.role == "cash":
                cash_end += bal
        elif acc.account_type == "contra_asset":
            assets -= bal
        elif acc.account_type == "liability":
            liab += bal
        elif acc.account_type == "equity":
            equity_pre_close += bal
            if acc.role == "retained_earnings":
                re_open += bal
        elif acc.account_type == "revenue":
            rev += bal
        elif acc.account_type == "contra_revenue":
            contra_rev += bal
        elif acc.account_type == "expense":
            exp += bal

    net_income = (rev - contra_rev) - exp
    total_equity = equity_pre_close + net_income
    re_end = re_open + net_income
    identities_hold = (
        tb_dr == tb_cr
        and assets == liab + total_equity
        and total_equity == opening_equity_minor + net_income
    )
    return FinancialStatements(
        entity_id=entity_id,
        period=period,
        currency=coa.currency,
        trial_balance_debits_minor=tb_dr,
        trial_balance_credits_minor=tb_cr,
        revenue_minor=rev,
        contra_revenue_minor=contra_rev,
        expense_minor=exp,
        net_income_minor=net_income,
        total_assets_minor=assets,
        total_liabilities_minor=liab,
        total_equity_minor=total_equity,
        ending_cash_minor=cash_end,
        opening_equity_minor=opening_equity_minor,
        retained_earnings_end_minor=re_end,
        identities_hold=identities_hold,
        balances_by_account_minor={k: int(v) for k, v in sorted(normal_balances.items())},
    )


def replay_ledger(
    coa: ChartOfAccounts,
    opening_balances_minor: Mapping[str, int],
    entries: Sequence[JournalEntry],
    *,
    entity_id: str,
    period: str,
) -> ReplayResult:
    """Immutably replay ``entries`` on top of ``opening_balances_minor``."""
    accts = coa.by_id()
    state: dict[str, int] = {a.account_id: 0 for a in coa.accounts}
    for aid, val in opening_balances_minor.items():
        if aid not in accts:
            raise KeyError(f"Unknown opening account_id={aid!r}")
        state[aid] = require_strict_int(val, f"opening[{aid}]")

    opening_eq = sum(
        bal for aid, bal in state.items() if accts[aid].account_type == "equity"
    )
    opening_stmt = compute_statements(coa, state, entity_id=entity_id, period=period, opening_equity_minor=opening_eq)
    if not opening_stmt.identities_hold:
        raise ValueError(
            f"Opening balance violates accounting identity: A={opening_stmt.total_assets_minor} "
            f"L={opening_stmt.total_liabilities_minor} E={opening_stmt.total_equity_minor} "
            f"TB_DR={opening_stmt.trial_balance_debits_minor} TB_CR={opening_stmt.trial_balance_credits_minor}"
        )

    opening_hash = sha256_json({"entity_id": entity_id, "period": period, "currency": coa.currency, "state": state})
    prev_hash = opening_hash
    t_hashes: list[str] = []
    seen_ids: set[str] = set()

    for entry in entries:
        if entry.entry_id in seen_ids:
            raise ValueError(f"Duplicate entry_id={entry.entry_id!r}")
        seen_ids.add(entry.entry_id)
        if entry.entity_id != entity_id:
            raise ValueError(f"Entity mismatch on {entry.entry_id}: {entry.entity_id!r} != {entity_id!r}")
        if entry.period != period:
            raise ValueError(f"Period mismatch on {entry.entry_id}: {entry.period!r} != {period!r}")
        if entry.currency != coa.currency:
            raise ValueError(f"Currency mismatch on {entry.entry_id}: {entry.currency!r} != {coa.currency!r}")

        next_state = dict(state)
        for line in entry.lines:
            if line.account_id not in accts:
                raise KeyError(f"Unknown account_id={line.account_id!r} in entry {entry.entry_id}")
            acc = accts[line.account_id]
            next_state[line.account_id] = next_state[line.account_id] + _normal_effect(acc, line.side, line.amount_minor)

        state = next_state
        step_hash = sha256_json({"prev": prev_hash, "entry": entry.to_dict(), "state": state})
        t_hashes.append(step_hash)
        prev_hash = step_hash

    final_stmt = compute_statements(coa, state, entity_id=entity_id, period=period, opening_equity_minor=opening_eq)
    if not final_stmt.identities_hold:
        raise ValueError(f"Closing statements violate accounting identity for {entity_id}/{period}")
    return ReplayResult(
        opening_state_sha256=opening_hash,
        closing_state_sha256=prev_hash,
        transition_hashes=tuple(t_hashes),
        statements=final_stmt,
    )


def parse_and_replay_raw_entries(
    coa: ChartOfAccounts,
    opening_balances_minor: Mapping[str, int],
    raw_entries: Any,
    *,
    entity_id: str,
    period: str,
) -> tuple[list[JournalEntry] | None, ReplayResult | None, list[str]]:
    """Parse raw model-emitted journal entries into immutable entries & replay.

    Returns ``(parsed_entries, replay_result, errors)`` strictly without leaking gold.
    """
    errors: list[str] = []
    if not isinstance(raw_entries, list):
        return None, None, ["journal_entries must be a JSON array"]
    if len(raw_entries) == 0:
        return [], None, []

    accts = coa.by_id()
    parsed: list[JournalEntry] = []
    seen_eids: set[str] = set()
    for idx, item in enumerate(raw_entries):
        if not isinstance(item, dict):
            errors.append(f"entry[{idx}] must be an object")
            continue
        eid = str(item.get("entry_id") or f"JE-{idx + 1:02d}").strip()
        if eid in seen_eids:
            errors.append(f"entry[{idx}] duplicate entry_id={eid!r}")
            continue
        seen_eids.add(eid)
        ent = str(item.get("entity_id") or "").strip()
        per = str(item.get("period") or "").strip()
        cur = str(item.get("currency") or coa.currency).strip()
        if ent != entity_id:
            errors.append(f"entry[{idx}] entity_id={ent!r} does not match expected {entity_id!r}")
        if per != period:
            errors.append(f"entry[{idx}] period={per!r} does not match expected {period!r}")
        if cur != coa.currency:
            errors.append(f"entry[{idx}] currency={cur!r} does not match functional currency {coa.currency!r}")

        raw_lines = item.get("lines")
        if not isinstance(raw_lines, list) or len(raw_lines) < 2:
            errors.append(f"entry[{idx}] must have >= 2 posting lines")
            continue
        lines: list[PostingLine] = []
        d_tot = 0
        c_tot = 0
        line_ok = True
        for lidx, rl in enumerate(raw_lines):
            if not isinstance(rl, dict):
                errors.append(f"entry[{idx}].lines[{lidx}] must be an object")
                line_ok = False
                continue
            aid = str(rl.get("account_id") or "").strip()
            side = str(rl.get("side") or "").strip().lower()
            amt = rl.get("amount_minor")
            if aid not in accts:
                errors.append(f"entry[{idx}].lines[{lidx}] unknown account_id={aid!r}")
                line_ok = False
                continue
            if side not in ("debit", "credit"):
                errors.append(f"entry[{idx}].lines[{lidx}] invalid side={side!r}")
                line_ok = False
                continue
            if type(amt) is not int or amt <= 0:
                errors.append(
                    f"entry[{idx}].lines[{lidx}] amount_minor must be positive strict integer (got {amt!r})"
                )
                line_ok = False
                continue
            lines.append(PostingLine(account_id=aid, side=side, amount_minor=amt))
            if side == "debit":
                d_tot += amt
            else:
                c_tot += amt

        if not line_ok or len(lines) < 2:
            continue
        if d_tot != c_tot:
            errors.append(
                f"entry[{idx}] unbalanced: sum(debits)={d_tot} != sum(credits)={c_tot} (diff={d_tot - c_tot})"
            )
            continue

        raw_refs = item.get("doc_refs")
        if not isinstance(raw_refs, list):
            errors.append(f"entry[{idx}] doc_refs must be a list of strings")
            continue
        doc_refs = tuple(sorted({str(r).strip() for r in raw_refs if str(r).strip()}))
        rev_ref = item.get("reverses_ref")
        if rev_ref is not None:
            rev_ref = str(rev_ref).strip() or None
        memo = str(item.get("memo") or "").strip()
        if ent == entity_id and per == period and cur == coa.currency:
            parsed.append(
                JournalEntry(
                    entry_id=eid,
                    entity_id=ent,
                    period=per,
                    currency=cur,
                    lines=tuple(lines),
                    doc_refs=doc_refs,
                    reverses_ref=rev_ref,
                    memo=memo,
                )
            )

    if errors:
        return parsed if parsed else None, None, errors

    try:
        res = replay_ledger(coa, opening_balances_minor, parsed, entity_id=entity_id, period=period)
        return parsed, res, []
    except Exception as exc:
        errors.append(f"ledger_replay_error: {exc}")
        return parsed, None, errors


def check_observable_bundle_consistency(root: Mapping[str, Any]) -> list[str]:
    """Deterministic, ZERO-GOLD-LEAKAGE check of observable source-document arithmetic,
    duplicate references, missing linked documents, entity/period headers, and schedules.

    Used by ``symbolic_ledger_assisted`` feedback and ``rules_only`` control.
    Inspects ONLY ``root['documents']``, ``root['entity_id']``, ``root['period']``, and
    ``root['policy']`` — never reads ``root['gold']``.
    """
    issues: list[str] = []
    docs = root.get("documents") or []
    entity_id = root["entity_id"]
    period = root["period"]
    currency = root["currency"]
    rounding = root["policy"]["rounding_policy"]
    present_ids = {str(d["doc_id"]) for d in docs}

    seen_refs: dict[str, tuple[str, Any]] = {}
    for d in docs:
        did = str(d["doc_id"])
        dtype = str(d["doc_type"])
        fields = d.get("structured_fields") or {}
        ref = fields.get("external_ref")
        sig = (
            fields.get("total_minor"),
            fields.get("closing_balance_minor"),
            fields.get("payment_amount_minor"),
            fields.get("status"),
        )
        if ref is not None:
            ref_s = str(ref)
            if ref_s in seen_refs and seen_refs[ref_s] != sig:
                issues.append(f"duplicate_reference_conflict: doc={did} ref={ref_s} conflicts with earlier document")
            else:
                seen_refs[ref_s] = sig

        # Entity / period cutoff check on non-prior-reference docs
        doc_ent = fields.get("entity_id")
        doc_per = fields.get("period")
        is_prior_ref = bool(fields.get("is_prior_period_accrual"))
        is_distractor = bool(fields.get("is_distractor"))
        if not is_distractor:
            if doc_ent is not None and doc_ent != entity_id:
                issues.append(f"wrong_period_cutoff: doc={did} entity={doc_ent} != {entity_id}")
            if doc_per is not None and doc_per != period and not is_prior_ref:
                issues.append(f"wrong_period_cutoff: doc={did} period={doc_per} != {period}")

        # Required linked doc presence
        for req_id in fields.get("requires_doc_ids") or []:
            if str(req_id) not in present_ids:
                issues.append(f"missing_required_document: doc={did} requires missing {req_id}")

        # Arithmetic checks per document type
        if dtype in ("sales_invoice", "vendor_bill"):
            line_items = fields.get("line_items") or []
            if line_items:
                calc_sub = sum(int(li["amount_minor"]) for li in line_items) - int(fields.get("discount_minor", 0))
                stated_sub = int(fields.get("subtotal_minor", calc_sub))
                if calc_sub != stated_sub:
                    issues.append(
                        f"invoice_total_mismatch: doc={did} line_sum_net={calc_sub} != stated_subtotal={stated_sub}"
                    )
                tax = int(fields.get("tax_minor", 0))
                stated_tot = int(fields.get("total_minor", stated_sub + tax))
                if stated_sub + tax != stated_tot:
                    issues.append(
                        f"tax_total_mismatch: doc={did} subtotal({stated_sub})+tax({tax})={stated_sub + tax} != stated_total={stated_tot}"
                    )
                elif calc_sub + tax != stated_tot:
                    issues.append(
                        f"invoice_total_mismatch: doc={did} calc_total={calc_sub + tax} != stated_total={stated_tot}"
                    )
        elif dtype == "bank_statement":
            open_b = int(fields["opening_balance_minor"])
            tx_sum = sum(int(t["amount_minor"]) for t in (fields.get("transactions") or []))
            close_b = int(fields["closing_balance_minor"])
            if open_b + tx_sum != close_b:
                issues.append(
                    f"bank_closing_mismatch: doc={did} opening({open_b})+tx({tx_sum})={open_b + tx_sum} != closing={close_b}"
                )
        elif dtype == "payment_advice":
            allocs = fields.get("allocations") or []
            if allocs:
                alloc_sum = sum(int(a["amount_minor"]) for a in allocs)
                pay_amt = int(fields["payment_amount_minor"])
                if alloc_sum != pay_amt:
                    issues.append(
                        f"payment_allocation_mismatch: doc={did} sum(allocations)={alloc_sum} != payment={pay_amt}"
                    )
        elif dtype == "fx_memo":
            f_minor = int(fields["foreign_amount_minor"])
            f_cur = str(fields["foreign_currency"])
            r_num = int(fields["rate_num"])
            r_den = int(fields["rate_den"])
            stated_func = int(fields["stated_functional_minor"])
            expected_func = convert_fx_minor(f_minor, f_cur, currency, r_num, r_den, policy=rounding)
            if expected_func != stated_func:
                issues.append(
                    f"exchange_rate_mismatch: doc={did} converted={expected_func} != stated_functional={stated_func}"
                )
        elif dtype == "reclass_memo":
            if int(fields["memo_amount_minor"]) != int(fields["original_posted_amount_minor"]):
                issues.append(
                    f"reclassification_support_mismatch: doc={did} memo={fields['memo_amount_minor']} != orig={fields['original_posted_amount_minor']}"
                )
        elif dtype == "rollforward_schedule":
            open_s = int(fields["opening_minor"])
            add_s = int(fields["additions_minor"])
            rel_s = int(fields["releases_minor"])
            end_s = int(fields["ending_minor"])
            if open_s + add_s - rel_s != end_s:
                issues.append(
                    f"schedule_rollforward_mismatch: doc={did} open+add-rel={open_s + add_s - rel_s} != ending={end_s}"
                )

    return issues
