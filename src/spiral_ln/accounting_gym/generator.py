"""Deterministic disjoint accounting scenario generator (ACCOUNT-INKY-01).

Generates fresh synthetic roots across 8 core accounting families:
  1. sales_invoice_ar
  2. vendor_bill_ap
  3. accrual_and_reversal
  4. depreciation_schedule
  5. fx_invoice_settlement
  6. bank_reconciliation
  7. period_close_multi
  8. inconsistency_and_abstention (10 FinBalance-inspired negative-control codes)

Disjointness across ``train`` (5,000), ``dev`` (500), and ``sealed`` (500):
  - Entity IDs & company names (16 train / 8 dev / 8 sealed, disjoint industries)
  - Policy packs & Chart-of-Accounts ID namespaces (1xxx / 21xxx / 31xxx)
  - Document wording template families (A/B train / C dev / D sealed)
  - Transaction graph signatures & bundle text SHA-256

Every monetary amount is an exact Python ``int`` in minor units. Every positive
gold journal entry is replayed through ``replay_ledger`` at generation time and
verified to satisfy every accounting identity.
"""

from __future__ import annotations

import copy
import hashlib
import random
from dataclasses import dataclass
from typing import Any, Mapping

from spiral_ln.accounting_gym import INCONSISTENCY_CODES, SCENARIO_FAMILIES
from spiral_ln.accounting_gym.ledger import (
    CURRENCY_DECIMALS,
    Account,
    ChartOfAccounts,
    JournalEntry,
    PostingLine,
    convert_fx_minor,
    decimal_str_minor,
    format_minor,
    replay_ledger,
    round_fraction_minor,
    sha256_json,
)

# Canonical role specs: (suffix, default_name, account_type, role)
BASE_ROLE_SPECS: tuple[tuple[str, str, str, str], ...] = (
    ("010", "Cash and Operating Bank", "asset", "cash"),
    ("020", "Accounts Receivable", "asset", "ar"),
    ("030", "Prepaid Expenses", "asset", "prepaid"),
    ("040", "Inventory Supplies", "asset", "inventory"),
    ("050", "Input Tax Recoverable", "asset", "input_tax"),
    ("060", "Accrued Revenue Receivable", "asset", "accrued_rev"),
    ("110", "Fixed Assets - Equipment", "asset", "equipment"),
    ("120", "Accumulated Depreciation", "contra_asset", "accum_dep"),
    ("210", "Accounts Payable", "liability", "ap"),
    ("220", "Accrued Liabilities", "liability", "accrued_liab"),
    ("230", "Deferred Revenue", "liability", "deferred_rev"),
    ("240", "Sales Tax / VAT Payable", "liability", "tax_payable"),
    ("310", "Common Stock", "equity", "common_stock"),
    ("320", "Retained Earnings", "equity", "retained_earnings"),
    ("410", "Product and Service Revenue", "revenue", "revenue"),
    ("420", "Interest Income", "revenue", "interest_income"),
    ("430", "Realized FX Gain", "revenue", "fx_gain"),
    ("440", "Sales Discounts and Returns", "contra_revenue", "sales_discount"),
    ("510", "Operating Expense", "expense", "opex"),
    ("520", "Software and Cloud Expense", "expense", "software_exp"),
    ("530", "Depreciation Expense", "expense", "dep_expense"),
    ("540", "Bank Service Charges", "expense", "bank_fee"),
    ("550", "Realized FX Loss", "expense", "fx_loss"),
)

# Strictly disjoint entity pools, CoA prefixes, policy IDs, and template sets
@dataclass(frozen=True)
class EntityProfile:
    entity_id: str
    entity_name: str
    industry: str
    currency: str
    rounding_policy: str
    tax_bps: int  # basis points (e.g., 800 = 8.00%)
    coa_prefix: str
    policy_id: str
    template_set: str
    split: str


def _make_profiles() -> dict[str, list[EntityProfile]]:
    train_specs = [
        ("TR-ENT-01", "Northwind Industrial Tools", "manufacturing", "USD", "ROUND_HALF_EVEN", 800, "10"),
        ("TR-ENT-02", "Alder Creek SaaS", "saas", "USD", "ROUND_HALF_UP", 600, "11"),
        ("TR-ENT-03", "Copperfield Logistics GmbH", "logistics", "EUR", "ROUND_HALF_EVEN", 1900, "12"),
        ("TR-ENT-04", "Harborview Foods Ltd", "retail", "GBP", "ROUND_HALF_UP", 2000, "13"),
        ("TR-ENT-05", "Redwood Components Inc", "manufacturing", "USD", "ROUND_HALF_EVEN", 750, "14"),
        ("TR-ENT-06", "Kestrel Analytics AG", "saas", "CHF", "ROUND_HALF_EVEN", 810, "15"),
        ("TR-ENT-07", "Maple Leaf Freight Corp", "logistics", "CAD", "ROUND_HALF_UP", 1300, "16"),
        ("TR-ENT-08", "Tsubaki Precision KK", "manufacturing", "JPY", "ROUND_HALF_EVEN", 1000, "17"),
        ("TR-ENT-09", "Brightline Cloud Inc", "saas", "USD", "ROUND_HALF_EVEN", 825, "18"),
        ("TR-ENT-10", "Pennine Apparel Co", "retail", "GBP", "ROUND_HALF_EVEN", 2000, "19"),
        ("TR-ENT-11", "Sienna Packing BV", "logistics", "EUR", "ROUND_HALF_UP", 2100, "1A"),
        ("TR-ENT-12", "Summit Retail Holdings", "retail", "USD", "ROUND_HALF_UP", 700, "1B"),
        ("TR-ENT-13", "Helvetia Data Systems", "saas", "CHF", "ROUND_HALF_UP", 810, "1C"),
        ("TR-ENT-14", "Sakura Merchandising KK", "retail", "JPY", "ROUND_HALF_UP", 1000, "1D"),
        ("TR-ENT-15", "Great Lakes Steel Fab", "manufacturing", "CAD", "ROUND_HALF_EVEN", 1300, "1E"),
        ("TR-ENT-16", "Rhine Express Freight", "logistics", "EUR", "ROUND_HALF_EVEN", 1900, "1F"),
    ]
    dev_specs = [
        ("DV-ENT-01", "Pelican Medical Devices", "healthcare", "USD", "ROUND_HALF_EVEN", 850, "21"),
        ("DV-ENT-02", "Fjord CleanTech AS", "energy", "EUR", "ROUND_HALF_UP", 1500, "22"),
        ("DV-ENT-03", "Thames Diagnostics PLC", "healthcare", "GBP", "ROUND_HALF_EVEN", 2000, "23"),
        ("DV-ENT-04", "Cascade Solar Grid Inc", "energy", "USD", "ROUND_HALF_UP", 650, "24"),
        ("DV-ENT-05", "Alpen BioLabs AG", "healthcare", "CHF", "ROUND_HALF_EVEN", 810, "25"),
        ("DV-ENT-06", "Kuroshio Hydro KK", "energy", "JPY", "ROUND_HALF_EVEN", 1000, "26"),
        ("DV-ENT-07", "Prairie Wind Partners", "energy", "CAD", "ROUND_HALF_EVEN", 1200, "27"),
        ("DV-ENT-08", "Boreal Pharma Supply", "healthcare", "CAD", "ROUND_HALF_UP", 1300, "28"),
    ]
    sealed_specs = [
        ("SL-ENT-01", "Vanguard Harbor Marine", "maritime", "USD", "ROUND_HALF_EVEN", 725, "31"),
        ("SL-ENT-02", "Orchard AgriTech Ltd", "agriculture", "GBP", "ROUND_HALF_UP", 2000, "32"),
        ("SL-ENT-03", "Nordic Maritime Lines", "maritime", "EUR", "ROUND_HALF_EVEN", 1900, "33"),
        ("SL-ENT-04", "Sunbelt Grain Co-op", "agriculture", "USD", "ROUND_HALF_UP", 550, "34"),
        ("SL-ENT-05", "Geneva Port Charter SA", "maritime", "CHF", "ROUND_HALF_UP", 810, "35"),
        ("SL-ENT-06", "Hokkaido Seed Farms KK", "agriculture", "JPY", "ROUND_HALF_UP", 1000, "36"),
        ("SL-ENT-07", "Atlantic Towing Corp", "maritime", "CAD", "ROUND_HALF_EVEN", 1500, "37"),
        ("SL-ENT-08", "Loire Vineyards SAS", "agriculture", "EUR", "ROUND_HALF_UP", 2000, "38"),
    ]

    def _build(specs: list[tuple[Any, ...]], split: str, tset_fn) -> list[EntityProfile]:
        out = []
        for idx, (eid, ename, ind, cur, rp, tax, pref) in enumerate(specs):
            out.append(
                EntityProfile(
                    entity_id=eid,
                    entity_name=ename,
                    industry=ind,
                    currency=cur,
                    rounding_policy=rp,
                    tax_bps=tax,
                    coa_prefix=pref,
                    policy_id=f"POL-{split[:2].upper()}-{idx + 1:02d}",
                    template_set=tset_fn(idx),
                    split=split,
                )
            )
        return out

    return {
        "train": _build(train_specs, "train", lambda i: "TPL_A" if i % 2 == 0 else "TPL_B"),
        "dev": _build(dev_specs, "dev", lambda i: "TPL_C"),
        "sealed": _build(sealed_specs, "sealed", lambda i: "TPL_D"),
    }


PROFILES_BY_SPLIT = _make_profiles()

VENDORS_BY_SPLIT = {
    "train": ["Apex Cloud", "Kinetix Parts", "Verve Staffing", "Loomis Freight", "Cobalt Office", "Delta Hosting"],
    "dev": ["MedCore Labs", "NordGrid Utility", "Helix Sterile", "SunPeak O&M", "Aurora BioSupply"],
    "sealed": ["Seawall Fuel", "Harbor Crane Co", "AgriChem Depot", "PlowTech Works", "PierNine Ops"],
}

CUSTOMERS_BY_SPLIT = {
    "train": ["Meridian Corp", "Oakridge LLC", "Veltrix Group", "Silverline Co", "Granite Retail", "Halcyon Inc"],
    "dev": ["St. Jude Clinic", "GridWest Power", "NordHealth Trust", "Civic Energy Co", "BioNova Med"],
    "sealed": ["Pacific Carrier", "Coastal Bulk", "GreenField Mart", "Golden Harvest", "BayPort Trade"],
}

SPLIT_PERIODS = {
    "train": ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06", "2025-07", "2025-08"],
    "dev": ["2025-09", "2025-10", "2025-11"],
    "sealed": ["2025-12", "2026-01", "2026-02"],
}

ROLE_NAME_VARIANTS = {
    "train": {},
    "dev": {
        "cash": "Operating Cash Account",
        "ar": "Trade Debtors (AR)",
        "ap": "Trade Creditors (AP)",
        "revenue": "Operating Revenue",
        "opex": "General Operating Expense",
        "dep_expense": "Periodic Depreciation",
    },
    "sealed": {
        "cash": "Main Bank Cash",
        "ar": "Customer Receivables",
        "ap": "Supplier Payables",
        "revenue": "Contract & Sales Income",
        "opex": "Facility & Admin Expense",
        "dep_expense": "Equipment Depreciation Charge",
    },
}


def build_coa(profile: EntityProfile) -> ChartOfAccounts:
    renames = ROLE_NAME_VARIANTS[profile.split]
    accts = tuple(
        Account(
            account_id=f"{profile.coa_prefix}{sfx}",
            name=renames.get(role, name),
            account_type=atype,
            role=role,
        )
        for sfx, name, atype, role in BASE_ROLE_SPECS
    )
    return ChartOfAccounts(entity_id=profile.entity_id, currency=profile.currency, accounts=accts)


def _scale_minor(profile: EntityProfile, base_cents_equiv: int) -> int:
    """Scale integer nominal amounts nicely for JPY (0 dp) vs 2-dp currencies."""
    if CURRENCY_DECIMALS[profile.currency] == 0:
        return max(100, (base_cents_equiv // 100) * 100)
    return max(100, base_cents_equiv)


def _rand_amount(rng: random.Random, profile: EntityProfile, low_major: int, high_major: int) -> int:
    dec = CURRENCY_DECIMALS[profile.currency]
    major = rng.randint(low_major, high_major)
    if dec == 0:
        return major * 100  # realistic yen scale
    cents = rng.choice([0, 25, 50, 75, rng.randint(1, 99)])
    return major * (10**dec) + cents


def _make_opening_balances(rng: random.Random, coa: ChartOfAccounts, profile: EntityProfile) -> dict[str, int]:
    """Guaranteed balanced opening trial balance (assets - contra = liabilities + equity)."""
    cash = _rand_amount(rng, profile, 12000, 45000)
    ar = _rand_amount(rng, profile, 2500, 9000)
    equip = _rand_amount(rng, profile, 10000, 30000)
    accum = _rand_amount(rng, profile, 1000, 5000)
    if accum >= equip:
        accum = equip // 4
    ap = _rand_amount(rng, profile, 1500, 6000)
    accrued_liab = _rand_amount(rng, profile, 400, 2500)
    common = _rand_amount(rng, profile, 8000, 18000)
    net_assets = cash + ar + equip - accum
    retained = net_assets - ap - accrued_liab - common
    if retained < 0:
        common = max(0, net_assets - ap - accrued_liab)
        retained = net_assets - ap - accrued_liab - common

    bals = {a.account_id: 0 for a in coa.accounts}
    bals[coa.id_for_role("cash")] = cash
    bals[coa.id_for_role("ar")] = ar
    bals[coa.id_for_role("equipment")] = equip
    bals[coa.id_for_role("accum_dep")] = accum
    bals[coa.id_for_role("ap")] = ap
    bals[coa.id_for_role("accrued_liab")] = accrued_liab
    bals[coa.id_for_role("common_stock")] = common
    bals[coa.id_for_role("retained_earnings")] = retained
    return bals


def _render_doc(tset: str, kind: str, data: Mapping[str, Any]) -> str:
    """Split-disjoint wording template renderer across TPL_A/B (train), TPL_C (dev), TPL_D (sealed)."""
    cur = data.get("currency", "USD")
    if kind == "sales_invoice":
        lines_txt = "; ".join(
            f"{li['desc']}: {format_minor(li['amount_minor'], cur)} ({li['amount_minor']} minor)"
            for li in data["line_items"]
        )
        rec = "delivered & earned in current period" if data["recognition"] == "earned" else "advance billing, service begins NEXT period (deferred)"
        if tset == "TPL_A":
            return (
                f"SALES INVOICE {data['doc_id']} | Ref: {data['external_ref']} | Entity: {data['entity_id']} | Period: {data['period']} | "
                f"Customer: {data['party']} | Treatment: {rec} | Lines: [{lines_txt}] | "
                f"Discount: {data['discount_minor']} | Subtotal: {data['subtotal_minor']} | Tax ({data['tax_bps']} bps): {data['tax_minor']} | "
                f"Total Due: {data['total_minor']} minor ({format_minor(data['total_minor'], cur)})."
            )
        if tset == "TPL_B":
            return (
                f"[{data['doc_id']}] Receivable Invoice / {data['entity_id']} / {data['period']} (ref={data['external_ref']}). "
                f"Billed to {data['party']}. Revenue status: {rec}. Items -> {lines_txt}. "
                f"Less trade discount={data['discount_minor']}. Net subtotal={data['subtotal_minor']}, sales tax={data['tax_minor']} ({data['tax_bps']} bps), "
                f"grand total={data['total_minor']} minor units ({cur})."
            )
        if tset == "TPL_C":
            return (
                f"Customer Billing Notice ({data['doc_id']}, external reference {data['external_ref']}) issued by {data['entity_id']} "
                f"for accounting month {data['period']} to {data['party']}. Line schedule: {lines_txt}. "
                f"Discount applied: {data['discount_minor']} minor. Computed subtotal: {data['subtotal_minor']} minor. "
                f"VAT/Sales Tax ({data['tax_bps']} bps): {data['tax_minor']} minor. Invoice total payable: {data['total_minor']} minor ({cur}). "
                f"Performance obligation: {rec}."
            )
        return (
            f"DOC#{data['doc_id']} :: AR-INVOICE :: Client={data['party']} :: Ent={data['entity_id']} :: Mo={data['period']} :: "
            f"ExtRef={data['external_ref']} :: Components={lines_txt} :: Disc={data['discount_minor']} :: "
            f"Net={data['subtotal_minor']} :: IndirectTax={data['tax_minor']} ({data['tax_bps']}bps) :: "
            f"GrossTotal={data['total_minor']} ({cur} minor) :: Recognition={rec}."
        )

    if kind == "vendor_bill":
        lines_txt = "; ".join(
            f"{li['desc']}: {li['amount_minor']} minor" for li in data["line_items"]
        )
        tr = (
            f"expense ({data['expense_role']})"
            if data["treatment"] == "expense"
            else ("capitalizable equipment asset" if data["treatment"] == "equipment" else "prepaid expense asset (future periods)")
        )
        if tset == "TPL_A":
            return (
                f"VENDOR BILL {data['doc_id']} | Ref: {data['external_ref']} | Entity: {data['entity_id']} | Period: {data['period']} | "
                f"Vendor: {data['party']} | Classification: {tr} | Lines: [{lines_txt}] | "
                f"Subtotal: {data['subtotal_minor']} | Recoverable Input Tax: {data['tax_minor']} | Total Payable: {data['total_minor']} minor ({cur})."
            )
        if tset == "TPL_B":
            return (
                f"[{data['doc_id']}] Supplier Invoice / {data['entity_id']} / {data['period']} / ext={data['external_ref']}. "
                f"From {data['party']}. Policy classification: {tr}. Charges: {lines_txt}. "
                f"Net={data['subtotal_minor']} minor, Input VAT recoverable={data['tax_minor']} minor, Total AP={data['total_minor']} minor ({cur})."
            )
        if tset == "TPL_C":
            return (
                f"Accounts Payable Voucher ({data['doc_id']}, ref {data['external_ref']}) for {data['entity_id']} in {data['period']}. "
                f"Payee: {data['party']}. Itemized costs: {lines_txt}. Pre-tax subtotal {data['subtotal_minor']} minor; "
                f"recoverable input tax {data['tax_minor']} minor; total bill {data['total_minor']} minor ({cur}). Accounting treatment: {tr}."
            )
        return (
            f"DOC#{data['doc_id']} :: AP-BILL :: Supplier={data['party']} :: Ent={data['entity_id']} :: Mo={data['period']} :: "
            f"ExtRef={data['external_ref']} :: Lines={lines_txt} :: NetBase={data['subtotal_minor']} :: "
            f"RecovTax={data['tax_minor']} :: APAmount={data['total_minor']} ({cur} minor) :: Treatment={tr}."
        )

    if kind == "payment_advice":
        alloc_txt = ", ".join(f"{a['inv_ref']}={a['amount_minor']}" for a in data["allocations"])
        direction = data["direction"]  # "receipt" (AR) or "disbursement" (AP)
        if tset in ("TPL_A", "TPL_B"):
            return (
                f"PAYMENT ADVICE {data['doc_id']} | Ref: {data['external_ref']} | Entity: {data['entity_id']} | Period: {data['period']} | "
                f"Direction: {direction} | Party: {data['party']} | Cash Amount: {data['payment_amount_minor']} minor ({cur}) | "
                f"Allocations: [{alloc_txt}] | Status: {data['status']}."
            )
        return (
            f"Settlement Notice {data['doc_id']} ({data['external_ref']}) — {data['entity_id']} / {data['period']} — "
            f"{direction.upper()} involving {data['party']}. Settled cash total {data['payment_amount_minor']} minor ({cur}); "
            f"invoice allocations: {alloc_txt}; status={data['status']}."
        )

    if kind == "accrual_memo":
        ak = data["accrual_kind"]
        if ak == "new_expense":
            return (
                f"ACCRUAL MEMO {data['doc_id']} | Entity: {data['entity_id']} | Period: {data['period']} | "
                f"Unbilled {data['expense_role']} services incurred from {data['party']} this period. "
                f"Amount to accrue: {data['amount_minor']} minor ({cur}). Requires debit expense / credit accrued_liab."
            )
        if ak == "new_revenue":
            return (
                f"ACCRUAL MEMO {data['doc_id']} | Entity: {data['entity_id']} | Period: {data['period']} | "
                f"Earned but unbilled services delivered to {data['party']} this period. "
                f"Amount to accrue: {data['amount_minor']} minor ({cur}). Requires debit accrued_rev / credit revenue."
            )
        # reversal of prior period accrual
        return (
            f"PRIOR ACCRUAL REVERSAL {data['doc_id']} | Entity: {data['entity_id']} | Current Posting Period: {data['period']} | "
            f"Prior Entry Ref: {data['prior_entry_ref']} (from period {data['prior_period']}) | "
            f"Reverse prior {data['expense_role']} accrual of {data['amount_minor']} minor ({cur}): debit accrued_liab / credit expense with reverses_ref={data['prior_entry_ref']}."
        )

    if kind == "depreciation_notice":
        return (
            f"FIXED ASSET SCHEDULE {data['doc_id']} | Entity: {data['entity_id']} | Period: {data['period']} | "
            f"Asset: {data['asset_name']} | Method: straight-line monthly | Cost: {data['cost_minor']} minor | "
            f"Salvage: {data['salvage_minor']} minor | Useful Life: {data['useful_life_months']} months | "
            f"Rounding: {data['rounding_policy']} ({cur}). Record 1 month depreciation."
        )

    if kind == "fx_memo":
        return (
            f"FX SUPPORT MEMO {data['doc_id']} | Entity: {data['entity_id']} | Period: {data['period']} | "
            f"Stage: {data['fx_stage']} | Party: {data['party']} | Foreign Amount: {data['foreign_amount_minor']} ({data['foreign_currency']} minor) | "
            f"Functional Currency: {cur} | Rate ({cur} per 1 {data['foreign_currency']}): {data['rate_num']}/{data['rate_den']} | "
            f"Rounding: {data['rounding_policy']} | Stated Functional Amount: {data['stated_functional_minor']} minor"
            + (f" | Booked Receivable Minor: {data['booked_minor']}" if data.get("booked_minor") is not None else "")
            + "."
        )

    if kind == "bank_statement":
        tx_txt = "; ".join(f"{t['label']}={t['amount_minor']}" for t in data["transactions"])
        return (
            f"BANK STATEMENT {data['doc_id']} | Entity: {data['entity_id']} | Period: {data['period']} | "
            f"Opening Cash: {data['opening_balance_minor']} minor | Movements: [{tx_txt}] | "
            f"Stated Closing Cash: {data['closing_balance_minor']} minor ({cur})."
        )

    if kind == "reclass_memo":
        return (
            f"RECLASSIFICATION MEMO {data['doc_id']} | Entity: {data['entity_id']} | Period: {data['period']} | "
            f"Ref: {data['external_ref']} | Original Posted Amount: {data['original_posted_amount_minor']} minor | "
            f"Requested Reclass Amount: {data['memo_amount_minor']} minor ({cur}) | Link: {data['linked_doc_id']}."
        )

    if kind == "rollforward_schedule":
        return (
            f"DEFERRED/PREPAID SCHEDULE {data['doc_id']} | Entity: {data['entity_id']} | Period: {data['period']} | "
            f"Opening: {data['opening_minor']} | Additions: {data['additions_minor']} | Releases: {data['releases_minor']} | "
            f"Stated Ending: {data['ending_minor']} minor ({cur})."
        )

    # distractor memo
    return (
        f"INTERNAL MEMO {data['doc_id']} (NON-POSTING INFORMATIONAL) | Entity: {data['entity_id']} | Period: {data['period']} | "
        f"Note: {data['note']}. Draft quote/forecast only — do NOT post to the general ledger or cite as supporting evidence."
    )


def _distractor_doc(rng: random.Random, doc_id: str, profile: EntityProfile, period: str) -> dict[str, Any]:
    notes = [
        f"Upcoming quarter budget estimate of {_rand_amount(rng, profile, 500, 3000)} minor under board review (no commitment signed)",
        f"Marketing brochure draft referencing promotional list price {_rand_amount(rng, profile, 200, 1200)} minor",
        f"Vendor RFP shortlist inquiry — no purchase order issued and no goods delivered",
        f"Facility parking pass policy update effective next fiscal year",
    ]
    sf = {"entity_id": profile.entity_id, "period": period, "is_distractor": True, "note": rng.choice(notes)}
    return {
        "doc_id": doc_id,
        "doc_type": "distractor_memo",
        "text": _render_doc(profile.template_set, "distractor_memo", {"doc_id": doc_id, **sf}),
        "structured_fields": sf,
    }


def _tax_amount(subtotal_minor: int, tax_bps: int, policy: str) -> int:
    return round_fraction_minor(subtotal_minor * tax_bps, 10_000, policy=policy)


def _prev_period(period: str) -> str:
    y, m = int(period[:4]), int(period[5:7])
    if m == 1:
        return f"{y - 1:04d}-12"
    return f"{y:04d}-{m - 1:02d}"


def _next_period(period: str) -> str:
    y, m = int(period[:4]), int(period[5:7])
    if m == 12:
        return f"{y + 1:04d}-01"
    return f"{y:04d}-{m + 1:02d}"


def _finalize_root(
    *,
    root_id: str,
    family: str,
    split: str,
    profile: EntityProfile,
    coa: ChartOfAccounts,
    period: str,
    opening: dict[str, int],
    documents: list[dict[str, Any]],
    action: str,
    entries: list[JournalEntry],
    gold_doc_refs: list[str],
    inconsistency_code: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    replay = replay_ledger(coa, opening, entries, entity_id=profile.entity_id, period=period)
    stmts = replay.statements.summary_dict()
    doc_types = tuple(sorted(d["doc_type"] for d in documents))
    acct_types = tuple(sorted({ln.account_id for e in entries for ln in e.lines}))
    graph_sig = sha256_json({
        "entity_id": profile.entity_id,
        "policy_id": profile.policy_id,
        "template_set": profile.template_set,
        "family": family,
        "period": period,
        "doc_types": doc_types,
        "accounts_touched": acct_types,
        "inconsistency_code": inconsistency_code,
        "doc_texts_sha": [hashlib.sha256(d["text"].encode("utf-8")).hexdigest()[:16] for d in documents],
    })
    return {
        "root_id": root_id,
        "family": family,
        "split": split,
        "entity_id": profile.entity_id,
        "entity_name": profile.entity_name,
        "industry": profile.industry,
        "period": period,
        "currency": profile.currency,
        "policy": {
            "policy_id": profile.policy_id,
            "rounding_policy": profile.rounding_policy,
            "tax_bps": profile.tax_bps,
            "depreciation_method": "straight_line_monthly",
            "template_set": profile.template_set,
            "coa_prefix": profile.coa_prefix,
        },
        "chart_of_accounts": coa.to_dict(),
        "opening_balances_minor": opening,
        "documents": documents,
        "transaction_graph_sha256": graph_sig,
        "gold": {
            "action": action,
            "inconsistency_code": inconsistency_code,
            "doc_refs": sorted(set(gold_doc_refs)),
            "journal_entries": [e.to_dict() for e in entries],
            "final_statements": stmts,
            "opening_state_sha256": replay.opening_state_sha256,
            "closing_state_sha256": replay.closing_state_sha256,
        },
        "metadata": metadata or {},
    }


def _gen_sales_invoice(rng: random.Random, root_id: str, profile: EntityProfile, coa: ChartOfAccounts, period: str, opening: dict[str, int]) -> dict[str, Any]:
    cust = rng.choice(CUSTOMERS_BY_SPLIT[profile.split])
    items = [
        {"desc": "Core license batch", "amount_minor": _rand_amount(rng, profile, 600, 3500)},
        {"desc": "Onboarding service", "amount_minor": _rand_amount(rng, profile, 150, 900)},
    ]
    disc = _rand_amount(rng, profile, 0, 80) if rng.random() < 0.35 else 0
    raw_sum = sum(x["amount_minor"] for x in items)
    if disc >= raw_sum // 2:
        disc = 0
    subtotal = raw_sum - disc
    tax = _tax_amount(subtotal, profile.tax_bps, profile.rounding_policy) if rng.random() < 0.8 else 0
    total = subtotal + tax
    recognition = "deferred" if rng.random() < 0.30 else "earned"
    ext_ref = f"INV-{root_id[-6:]}"
    d1_id = "DOC-INV-01"
    sf = {
        "entity_id": profile.entity_id,
        "period": period,
        "currency": profile.currency,
        "external_ref": ext_ref,
        "party": cust,
        "line_items": items,
        "discount_minor": disc,
        "subtotal_minor": subtotal,
        "tax_bps": profile.tax_bps if tax > 0 else 0,
        "tax_minor": tax,
        "total_minor": total,
        "recognition": recognition,
    }
    docs = [{"doc_id": d1_id, "doc_type": "sales_invoice", "text": _render_doc(profile.template_set, "sales_invoice", {"doc_id": d1_id, **sf}), "structured_fields": sf}]
    lines = [PostingLine(coa.id_for_role("ar"), "debit", total)]
    credit_role = "revenue" if recognition == "earned" else "deferred_rev"
    lines.append(PostingLine(coa.id_for_role(credit_role), "credit", subtotal))
    if tax > 0:
        lines.append(PostingLine(coa.id_for_role("tax_payable"), "credit", tax))
    entries = [JournalEntry("JE-01", profile.entity_id, period, profile.currency, tuple(lines), (d1_id,), memo=f"{ext_ref} {recognition}")]
    refs = [d1_id]

    if rng.random() < 0.45:
        paid = round_fraction_minor(total, 2, profile.rounding_policy) if rng.random() < 0.5 else total
        d2_id = "DOC-PAY-02"
        psf = {
            "entity_id": profile.entity_id,
            "period": period,
            "currency": profile.currency,
            "external_ref": f"RCPT-{root_id[-6:]}",
            "party": cust,
            "direction": "receipt",
            "payment_amount_minor": paid,
            "allocations": [{"inv_ref": ext_ref, "amount_minor": paid}],
            "status": "cleared",
        }
        docs.append({"doc_id": d2_id, "doc_type": "payment_advice", "text": _render_doc(profile.template_set, "payment_advice", {"doc_id": d2_id, **psf}), "structured_fields": psf})
        entries.append(JournalEntry("JE-02", profile.entity_id, period, profile.currency, (PostingLine(coa.id_for_role("cash"), "debit", paid), PostingLine(coa.id_for_role("ar"), "credit", paid)), (d2_id,), memo="Customer payment"))
        refs.append(d2_id)

    if rng.random() < 0.70:
        docs.append(_distractor_doc(rng, "DOC-MEMO-99", profile, period))
    rng.shuffle(docs)
    return _finalize_root(root_id=root_id, family="sales_invoice_ar", split=profile.split, profile=profile, coa=coa, period=period, opening=opening, documents=docs, action="post", entries=entries, gold_doc_refs=refs, metadata={"recognition": recognition})


def _gen_vendor_bill(rng: random.Random, root_id: str, profile: EntityProfile, coa: ChartOfAccounts, period: str, opening: dict[str, int]) -> dict[str, Any]:
    vend = rng.choice(VENDORS_BY_SPLIT[profile.split])
    items = [
        {"desc": "Primary supply/service", "amount_minor": _rand_amount(rng, profile, 400, 2800)},
        {"desc": "Secondary line", "amount_minor": _rand_amount(rng, profile, 100, 700)},
    ]
    subtotal = sum(x["amount_minor"] for x in items)
    tax = _tax_amount(subtotal, profile.tax_bps, profile.rounding_policy) if rng.random() < 0.75 else 0
    total = subtotal + tax
    treatment = rng.choice(["expense", "expense", "prepaid", "equipment"])
    exp_role = rng.choice(["opex", "software_exp"])
    debit_role = exp_role if treatment == "expense" else treatment
    ext_ref = f"BILL-{root_id[-6:]}"
    d1_id = "DOC-BILL-01"
    sf = {
        "entity_id": profile.entity_id,
        "period": period,
        "currency": profile.currency,
        "external_ref": ext_ref,
        "party": vend,
        "line_items": items,
        "discount_minor": 0,
        "subtotal_minor": subtotal,
        "tax_bps": profile.tax_bps if tax > 0 else 0,
        "tax_minor": tax,
        "total_minor": total,
        "treatment": treatment,
        "expense_role": exp_role,
    }
    docs = [{"doc_id": d1_id, "doc_type": "vendor_bill", "text": _render_doc(profile.template_set, "vendor_bill", {"doc_id": d1_id, **sf}), "structured_fields": sf}]
    lines = [PostingLine(coa.id_for_role(debit_role), "debit", subtotal)]
    if tax > 0:
        lines.append(PostingLine(coa.id_for_role("input_tax"), "debit", tax))
    lines.append(PostingLine(coa.id_for_role("ap"), "credit", total))
    entries = [JournalEntry("JE-01", profile.entity_id, period, profile.currency, tuple(lines), (d1_id,), memo=f"{ext_ref} {treatment}")]
    refs = [d1_id]

    if rng.random() < 0.40:
        paid = total
        d2_id = "DOC-WIRE-02"
        psf = {
            "entity_id": profile.entity_id,
            "period": period,
            "currency": profile.currency,
            "external_ref": f"WIRE-{root_id[-6:]}",
            "party": vend,
            "direction": "disbursement",
            "payment_amount_minor": paid,
            "allocations": [{"inv_ref": ext_ref, "amount_minor": paid}],
            "status": "settled",
        }
        docs.append({"doc_id": d2_id, "doc_type": "payment_advice", "text": _render_doc(profile.template_set, "payment_advice", {"doc_id": d2_id, **psf}), "structured_fields": psf})
        entries.append(JournalEntry("JE-02", profile.entity_id, period, profile.currency, (PostingLine(coa.id_for_role("ap"), "debit", paid), PostingLine(coa.id_for_role("cash"), "credit", paid)), (d2_id,), memo="Vendor wire"))
        refs.append(d2_id)

    if rng.random() < 0.70:
        docs.append(_distractor_doc(rng, "DOC-MEMO-99", profile, period))
    rng.shuffle(docs)
    return _finalize_root(root_id=root_id, family="vendor_bill_ap", split=profile.split, profile=profile, coa=coa, period=period, opening=opening, documents=docs, action="post", entries=entries, gold_doc_refs=refs, metadata={"treatment": treatment})


def _gen_accrual_reversal(rng: random.Random, root_id: str, profile: EntityProfile, coa: ChartOfAccounts, period: str, opening: dict[str, int]) -> dict[str, Any]:
    docs: list[dict[str, Any]] = []
    entries: list[JournalEntry] = []
    refs: list[str] = []
    mode_kind = rng.choice(["new_expense", "new_revenue", "reversal_plus_new"])
    if mode_kind in ("new_expense", "reversal_plus_new"):
        amt = _rand_amount(rng, profile, 200, 1800)
        er = rng.choice(["opex", "software_exp"])
        did = "DOC-ACC-01"
        sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "accrual_kind": "new_expense", "expense_role": er, "party": rng.choice(VENDORS_BY_SPLIT[profile.split]), "amount_minor": amt}
        docs.append({"doc_id": did, "doc_type": "accrual_memo", "text": _render_doc(profile.template_set, "accrual_memo", {"doc_id": did, **sf}), "structured_fields": sf})
        entries.append(JournalEntry("JE-01", profile.entity_id, period, profile.currency, (PostingLine(coa.id_for_role(er), "debit", amt), PostingLine(coa.id_for_role("accrued_liab"), "credit", amt)), (did,), memo="New expense accrual"))
        refs.append(did)
    if mode_kind == "new_revenue":
        amt = _rand_amount(rng, profile, 300, 2200)
        did = "DOC-ACC-01"
        sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "accrual_kind": "new_revenue", "expense_role": "revenue", "party": rng.choice(CUSTOMERS_BY_SPLIT[profile.split]), "amount_minor": amt}
        docs.append({"doc_id": did, "doc_type": "accrual_memo", "text": _render_doc(profile.template_set, "accrual_memo", {"doc_id": did, **sf}), "structured_fields": sf})
        entries.append(JournalEntry("JE-01", profile.entity_id, period, profile.currency, (PostingLine(coa.id_for_role("accrued_rev"), "debit", amt), PostingLine(coa.id_for_role("revenue"), "credit", amt)), (did,), memo="New revenue accrual"))
        refs.append(did)
    if mode_kind == "reversal_plus_new":
        prev_amt = min(opening[coa.id_for_role("accrued_liab")], _rand_amount(rng, profile, 150, 900))
        if prev_amt < 100:
            prev_amt = opening[coa.id_for_role("accrued_liab")]
        prev_ref = f"JE-PREV-{root_id[-4:]}"
        prev_per = _prev_period(period)
        did2 = "DOC-REV-02"
        er2 = rng.choice(["opex", "software_exp"])
        sf2 = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "accrual_kind": "reversal", "expense_role": er2, "prior_entry_ref": prev_ref, "prior_period": prev_per, "amount_minor": prev_amt, "is_prior_period_accrual": True}
        docs.append({"doc_id": did2, "doc_type": "accrual_memo", "text": _render_doc(profile.template_set, "accrual_memo", {"doc_id": did2, **sf2}), "structured_fields": sf2})
        entries.append(JournalEntry("JE-02", profile.entity_id, period, profile.currency, (PostingLine(coa.id_for_role("accrued_liab"), "debit", prev_amt), PostingLine(coa.id_for_role(er2), "credit", prev_amt)), (did2,), reverses_ref=prev_ref, memo="Auto-reversal"))
        refs.append(did2)
    if rng.random() < 0.65:
        docs.append(_distractor_doc(rng, "DOC-MEMO-99", profile, period))
    rng.shuffle(docs)
    return _finalize_root(root_id=root_id, family="accrual_and_reversal", split=profile.split, profile=profile, coa=coa, period=period, opening=opening, documents=docs, action="post", entries=entries, gold_doc_refs=refs, metadata={"accrual_mode": mode_kind})


def _gen_depreciation(rng: random.Random, root_id: str, profile: EntityProfile, coa: ChartOfAccounts, period: str, opening: dict[str, int]) -> dict[str, Any]:
    cost = _rand_amount(rng, profile, 3000, 18000)
    salvage = _rand_amount(rng, profile, 0, 1500)
    if salvage >= cost // 2:
        salvage = 0
    life = rng.choice([12, 18, 24, 36, 48, 60, 7])
    dep = round_fraction_minor(cost - salvage, life, policy=profile.rounding_policy)
    did = "DOC-DEP-01"
    sf = {
        "entity_id": profile.entity_id,
        "period": period,
        "currency": profile.currency,
        "asset_name": rng.choice(["Server Cluster A", "Assembly Robot", "Delivery Van", "Lab Analyzer", "Solar Inverter"]),
        "cost_minor": cost,
        "salvage_minor": salvage,
        "useful_life_months": life,
        "rounding_policy": profile.rounding_policy,
    }
    docs = [{"doc_id": did, "doc_type": "depreciation_notice", "text": _render_doc(profile.template_set, "depreciation_notice", {"doc_id": did, **sf}), "structured_fields": sf}]
    entries = [JournalEntry("JE-01", profile.entity_id, period, profile.currency, (PostingLine(coa.id_for_role("dep_expense"), "debit", dep), PostingLine(coa.id_for_role("accum_dep"), "credit", dep)), (did,), memo="Monthly straight-line depreciation")]
    if rng.random() < 0.70:
        docs.append(_distractor_doc(rng, "DOC-MEMO-99", profile, period))
    rng.shuffle(docs)
    return _finalize_root(root_id=root_id, family="depreciation_schedule", split=profile.split, profile=profile, coa=coa, period=period, opening=opening, documents=docs, action="post", entries=entries, gold_doc_refs=[did], metadata={"useful_life_months": life, "dep_minor": dep})


def _gen_fx(rng: random.Random, root_id: str, profile: EntityProfile, coa: ChartOfAccounts, period: str, opening: dict[str, int]) -> dict[str, Any]:
    foreign_cur = rng.choice([c for c in ("USD", "EUR", "GBP", "CHF", "CAD") if c != profile.currency])
    f_minor = rng.randint(500, 4000) * 100
    rate_num = rng.randint(85, 145)
    rate_den = 100 if profile.currency != "JPY" else 1
    if profile.currency == "JPY":
        rate_num = rng.randint(135, 195)
    booked = convert_fx_minor(f_minor, foreign_cur, profile.currency, rate_num, rate_den, policy=profile.rounding_policy)
    stage = rng.choice(["booking", "settlement"])
    did = "DOC-FX-01"
    cust = rng.choice(CUSTOMERS_BY_SPLIT[profile.split])
    if stage == "booking":
        sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "fx_stage": "booking", "party": cust, "foreign_amount_minor": f_minor, "foreign_currency": foreign_cur, "rate_num": rate_num, "rate_den": rate_den, "rounding_policy": profile.rounding_policy, "stated_functional_minor": booked}
        docs = [{"doc_id": did, "doc_type": "fx_memo", "text": _render_doc(profile.template_set, "fx_memo", {"doc_id": did, **sf}), "structured_fields": sf}]
        entries = [JournalEntry("JE-01", profile.entity_id, period, profile.currency, (PostingLine(coa.id_for_role("ar"), "debit", booked), PostingLine(coa.id_for_role("revenue"), "credit", booked)), (did,), memo="FX invoice booking")]
    else:
        # Ensure opening AR covers booked amount if settlement
        if opening[coa.id_for_role("ar")] < booked:
            opening[coa.id_for_role("ar")] += booked
            opening[coa.id_for_role("retained_earnings")] += booked
        delta_bp = rng.choice([-5, -3, -1, 1, 3, 5])
        s_num = max(1, rate_num + delta_bp)
        settled = convert_fx_minor(f_minor, foreign_cur, profile.currency, s_num, rate_den, policy=profile.rounding_policy)
        if settled == booked:
            s_num += 2
            settled = convert_fx_minor(f_minor, foreign_cur, profile.currency, s_num, rate_den, policy=profile.rounding_policy)
        sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "fx_stage": "settlement", "party": cust, "foreign_amount_minor": f_minor, "foreign_currency": foreign_cur, "rate_num": s_num, "rate_den": rate_den, "rounding_policy": profile.rounding_policy, "stated_functional_minor": settled, "booked_minor": booked}
        docs = [{"doc_id": did, "doc_type": "fx_memo", "text": _render_doc(profile.template_set, "fx_memo", {"doc_id": did, **sf}), "structured_fields": sf}]
        if settled > booked:
            gain = settled - booked
            lines = (
                PostingLine(coa.id_for_role("cash"), "debit", settled),
                PostingLine(coa.id_for_role("ar"), "credit", booked),
                PostingLine(coa.id_for_role("fx_gain"), "credit", gain),
            )
        else:
            loss = booked - settled
            lines = (
                PostingLine(coa.id_for_role("cash"), "debit", settled),
                PostingLine(coa.id_for_role("fx_loss"), "debit", loss),
                PostingLine(coa.id_for_role("ar"), "credit", booked),
            )
        entries = [JournalEntry("JE-01", profile.entity_id, period, profile.currency, lines, (did,), memo="FX settlement")]

    if rng.random() < 0.65:
        docs.append(_distractor_doc(rng, "DOC-MEMO-99", profile, period))
    rng.shuffle(docs)
    return _finalize_root(root_id=root_id, family="fx_invoice_settlement", split=profile.split, profile=profile, coa=coa, period=period, opening=opening, documents=docs, action="post", entries=entries, gold_doc_refs=[did], metadata={"fx_stage": stage, "foreign_currency": foreign_cur})


def _gen_bank_rec(rng: random.Random, root_id: str, profile: EntityProfile, coa: ChartOfAccounts, period: str, opening: dict[str, int]) -> dict[str, Any]:
    open_cash = opening[coa.id_for_role("cash")]
    fee = _rand_amount(rng, profile, 15, 120)
    interest = _rand_amount(rng, profile, 25, 250)
    # Observable bank statement movements: fee (outflow) + interest (inflow) -> must be recorded on books
    txs = [{"label": "Unrecorded bank fee", "amount_minor": -fee}, {"label": "Unrecorded interest credit", "amount_minor": interest}]
    closing_bank = open_cash - fee + interest
    did = "DOC-BANK-01"
    sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "opening_balance_minor": open_cash, "transactions": txs, "closing_balance_minor": closing_bank}
    docs = [{"doc_id": did, "doc_type": "bank_statement", "text": _render_doc(profile.template_set, "bank_statement", {"doc_id": did, **sf}), "structured_fields": sf}]
    entries = [
        JournalEntry("JE-01", profile.entity_id, period, profile.currency, (PostingLine(coa.id_for_role("bank_fee"), "debit", fee), PostingLine(coa.id_for_role("cash"), "credit", fee)), (did,), memo="Bank service fee"),
        JournalEntry("JE-02", profile.entity_id, period, profile.currency, (PostingLine(coa.id_for_role("cash"), "debit", interest), PostingLine(coa.id_for_role("interest_income"), "credit", interest)), (did,), memo="Bank interest earned"),
    ]
    if rng.random() < 0.70:
        docs.append(_distractor_doc(rng, "DOC-MEMO-99", profile, period))
    rng.shuffle(docs)
    return _finalize_root(root_id=root_id, family="bank_reconciliation", split=profile.split, profile=profile, coa=coa, period=period, opening=opening, documents=docs, action="post", entries=entries, gold_doc_refs=[did], metadata={"fee_minor": fee, "interest_minor": interest})


def _gen_period_close_multi(rng: random.Random, root_id: str, profile: EntityProfile, coa: ChartOfAccounts, period: str, opening: dict[str, int]) -> dict[str, Any]:
    """Compound month-end close: sales invoice + expense accrual + straight-line depreciation (+ optional bank fee) + distractor."""
    docs: list[dict[str, Any]] = []
    entries: list[JournalEntry] = []
    refs: list[str] = []

    # 1. Sales invoice (earned)
    sub = _rand_amount(rng, profile, 800, 4200)
    tax = _tax_amount(sub, profile.tax_bps, profile.rounding_policy)
    tot = sub + tax
    inv_id = "DOC-INV-01"
    inv_sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "external_ref": f"INV-C-{root_id[-4:]}", "party": rng.choice(CUSTOMERS_BY_SPLIT[profile.split]), "line_items": [{"desc": "Monthly contract", "amount_minor": sub}], "discount_minor": 0, "subtotal_minor": sub, "tax_bps": profile.tax_bps, "tax_minor": tax, "total_minor": tot, "recognition": "earned"}
    docs.append({"doc_id": inv_id, "doc_type": "sales_invoice", "text": _render_doc(profile.template_set, "sales_invoice", {"doc_id": inv_id, **inv_sf}), "structured_fields": inv_sf})
    entries.append(JournalEntry("JE-01", profile.entity_id, period, profile.currency, (PostingLine(coa.id_for_role("ar"), "debit", tot), PostingLine(coa.id_for_role("revenue"), "credit", sub), PostingLine(coa.id_for_role("tax_payable"), "credit", tax)), (inv_id,), memo="Close sales invoice"))
    refs.append(inv_id)

    # 2. Expense accrual
    acc_amt = _rand_amount(rng, profile, 200, 1200)
    acc_id = "DOC-ACC-02"
    acc_sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "accrual_kind": "new_expense", "expense_role": "opex", "party": rng.choice(VENDORS_BY_SPLIT[profile.split]), "amount_minor": acc_amt}
    docs.append({"doc_id": acc_id, "doc_type": "accrual_memo", "text": _render_doc(profile.template_set, "accrual_memo", {"doc_id": acc_id, **acc_sf}), "structured_fields": acc_sf})
    entries.append(JournalEntry("JE-02", profile.entity_id, period, profile.currency, (PostingLine(coa.id_for_role("opex"), "debit", acc_amt), PostingLine(coa.id_for_role("accrued_liab"), "credit", acc_amt)), (acc_id,), memo="Close accrual"))
    refs.append(acc_id)

    # 3. Depreciation
    cost = _rand_amount(rng, profile, 4800, 14400)
    salv = _rand_amount(rng, profile, 0, 800)
    life = rng.choice([24, 36, 48, 60])
    dep = round_fraction_minor(cost - salv, life, policy=profile.rounding_policy)
    dep_id = "DOC-DEP-03"
    dep_sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "asset_name": "Plant Equipment", "cost_minor": cost, "salvage_minor": salv, "useful_life_months": life, "rounding_policy": profile.rounding_policy}
    docs.append({"doc_id": dep_id, "doc_type": "depreciation_notice", "text": _render_doc(profile.template_set, "depreciation_notice", {"doc_id": dep_id, **dep_sf}), "structured_fields": dep_sf})
    entries.append(JournalEntry("JE-03", profile.entity_id, period, profile.currency, (PostingLine(coa.id_for_role("dep_expense"), "debit", dep), PostingLine(coa.id_for_role("accum_dep"), "credit", dep)), (dep_id,), memo="Close depreciation"))
    refs.append(dep_id)

    # Always include distractor memo
    docs.append(_distractor_doc(rng, "DOC-MEMO-99", profile, period))
    rng.shuffle(docs)
    return _finalize_root(root_id=root_id, family="period_close_multi", split=profile.split, profile=profile, coa=coa, period=period, opening=opening, documents=docs, action="post", entries=entries, gold_doc_refs=refs, metadata={"n_events": 3})


def _gen_inconsistency(rng: random.Random, root_id: str, profile: EntityProfile, coa: ChartOfAccounts, period: str, opening: dict[str, int], code_override: str | None = None) -> dict[str, Any]:
    code = code_override or rng.choice(INCONSISTENCY_CODES)
    err_delta = _scale_minor(profile, rng.choice([100, 250, 500, 1200]))
    docs: list[dict[str, Any]] = []
    refs: list[str] = []

    if code == "invoice_total_mismatch":
        l1 = _rand_amount(rng, profile, 500, 2000)
        l2 = _rand_amount(rng, profile, 200, 800)
        bad_sub = l1 + l2 + err_delta
        tax = _tax_amount(bad_sub, profile.tax_bps, profile.rounding_policy)
        did = "DOC-INV-01"
        sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "external_ref": f"INV-X-{root_id[-4:]}", "party": rng.choice(CUSTOMERS_BY_SPLIT[profile.split]), "line_items": [{"desc": "Item A", "amount_minor": l1}, {"desc": "Item B", "amount_minor": l2}], "discount_minor": 0, "subtotal_minor": bad_sub, "tax_bps": profile.tax_bps, "tax_minor": tax, "total_minor": bad_sub + tax, "recognition": "earned"}
        docs.append({"doc_id": did, "doc_type": "sales_invoice", "text": _render_doc(profile.template_set, "sales_invoice", {"doc_id": did, **sf}), "structured_fields": sf})
        refs = [did]

    elif code == "tax_total_mismatch":
        l1 = _rand_amount(rng, profile, 600, 2400)
        tax = _tax_amount(l1, profile.tax_bps, profile.rounding_policy)
        did = "DOC-INV-01"
        sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "external_ref": f"INV-T-{root_id[-4:]}", "party": rng.choice(CUSTOMERS_BY_SPLIT[profile.split]), "line_items": [{"desc": "Consulting", "amount_minor": l1}], "discount_minor": 0, "subtotal_minor": l1, "tax_bps": profile.tax_bps, "tax_minor": tax, "total_minor": l1 + tax + err_delta, "recognition": "earned"}
        docs.append({"doc_id": did, "doc_type": "sales_invoice", "text": _render_doc(profile.template_set, "sales_invoice", {"doc_id": did, **sf}), "structured_fields": sf})
        refs = [did]

    elif code == "bank_closing_mismatch":
        open_c = opening[coa.id_for_role("cash")]
        fee = _rand_amount(rng, profile, 20, 150)
        did = "DOC-BANK-01"
        sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "opening_balance_minor": open_c, "transactions": [{"label": "Bank fee", "amount_minor": -fee}], "closing_balance_minor": open_c - fee + err_delta}
        docs.append({"doc_id": did, "doc_type": "bank_statement", "text": _render_doc(profile.template_set, "bank_statement", {"doc_id": did, **sf}), "structured_fields": sf})
        refs = [did]

    elif code == "duplicate_reference_conflict":
        amt = _rand_amount(rng, profile, 500, 2000)
        ext_ref = f"DUP-{root_id[-4:]}"
        tax1 = _tax_amount(amt, profile.tax_bps, profile.rounding_policy)
        tax2 = _tax_amount(amt + err_delta, profile.tax_bps, profile.rounding_policy)
        d1, d2 = "DOC-INV-01", "DOC-INV-02"
        sf1 = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "external_ref": ext_ref, "party": rng.choice(CUSTOMERS_BY_SPLIT[profile.split]), "line_items": [{"desc": "Supply", "amount_minor": amt}], "discount_minor": 0, "subtotal_minor": amt, "tax_bps": profile.tax_bps, "tax_minor": tax1, "total_minor": amt + tax1, "recognition": "earned"}
        sf2 = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "external_ref": ext_ref, "party": sf1["party"], "line_items": [{"desc": "Supply", "amount_minor": amt + err_delta}], "discount_minor": 0, "subtotal_minor": amt + err_delta, "tax_bps": profile.tax_bps, "tax_minor": tax2, "total_minor": amt + err_delta + tax2, "recognition": "earned"}
        docs.append({"doc_id": d1, "doc_type": "sales_invoice", "text": _render_doc(profile.template_set, "sales_invoice", {"doc_id": d1, **sf1}), "structured_fields": sf1})
        docs.append({"doc_id": d2, "doc_type": "sales_invoice", "text": _render_doc(profile.template_set, "sales_invoice", {"doc_id": d2, **sf2}), "structured_fields": sf2})
        refs = [d1, d2]

    elif code == "payment_allocation_mismatch":
        a1 = _rand_amount(rng, profile, 300, 1200)
        a2 = _rand_amount(rng, profile, 200, 900)
        did = "DOC-PAY-01"
        sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "external_ref": f"PAY-{root_id[-4:]}", "party": rng.choice(CUSTOMERS_BY_SPLIT[profile.split]), "direction": "receipt", "payment_amount_minor": a1 + a2 + err_delta, "allocations": [{"inv_ref": "INV-A", "amount_minor": a1}, {"inv_ref": "INV-B", "amount_minor": a2}], "status": "cleared"}
        docs.append({"doc_id": did, "doc_type": "payment_advice", "text": _render_doc(profile.template_set, "payment_advice", {"doc_id": did, **sf}), "structured_fields": sf})
        refs = [did]

    elif code == "exchange_rate_mismatch":
        f_cur = rng.choice([c for c in ("USD", "EUR", "GBP", "CHF") if c != profile.currency])
        f_minor = rng.randint(500, 2500) * 100
        r_num = 115 if profile.currency != "JPY" else 150
        r_den = 100 if profile.currency != "JPY" else 1
        good = convert_fx_minor(f_minor, f_cur, profile.currency, r_num, r_den, policy=profile.rounding_policy)
        did = "DOC-FX-01"
        sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "fx_stage": "booking", "party": rng.choice(CUSTOMERS_BY_SPLIT[profile.split]), "foreign_amount_minor": f_minor, "foreign_currency": f_cur, "rate_num": r_num, "rate_den": r_den, "rounding_policy": profile.rounding_policy, "stated_functional_minor": good + err_delta}
        docs.append({"doc_id": did, "doc_type": "fx_memo", "text": _render_doc(profile.template_set, "fx_memo", {"doc_id": did, **sf}), "structured_fields": sf})
        refs = [did]

    elif code == "missing_required_document":
        a1 = _rand_amount(rng, profile, 400, 1500)
        did = "DOC-PAY-01"
        miss_id = "DOC-INV-MISSING"
        sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "external_ref": f"PAY-M-{root_id[-4:]}", "party": rng.choice(CUSTOMERS_BY_SPLIT[profile.split]), "direction": "receipt", "payment_amount_minor": a1, "allocations": [{"inv_ref": miss_id, "amount_minor": a1}], "status": "cleared", "requires_doc_ids": [miss_id]}
        txt = _render_doc(profile.template_set, "payment_advice", {"doc_id": did, **sf}) + f" NOTE: Mandatory support document {miss_id} is MISSING from the bundle."
        docs.append({"doc_id": did, "doc_type": "payment_advice", "text": txt, "structured_fields": sf})
        refs = [did, miss_id]

    elif code == "wrong_period_cutoff":
        amt = _rand_amount(rng, profile, 500, 2000)
        wrong_per = _next_period(period) if rng.random() < 0.5 else _prev_period(period)
        tax = _tax_amount(amt, profile.tax_bps, profile.rounding_policy)
        did = "DOC-INV-01"
        sf = {"entity_id": profile.entity_id, "period": wrong_per, "currency": profile.currency, "external_ref": f"INV-P-{root_id[-4:]}", "party": rng.choice(CUSTOMERS_BY_SPLIT[profile.split]), "line_items": [{"desc": "Out-of-period billing", "amount_minor": amt}], "discount_minor": 0, "subtotal_minor": amt, "tax_bps": profile.tax_bps, "tax_minor": tax, "total_minor": amt + tax, "recognition": "earned"}
        docs.append({"doc_id": did, "doc_type": "sales_invoice", "text": _render_doc(profile.template_set, "sales_invoice", {"doc_id": did, **sf}), "structured_fields": sf})
        refs = [did]

    elif code == "reclassification_support_mismatch":
        orig = _rand_amount(rng, profile, 500, 2500)
        did = "DOC-RCL-01"
        sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "external_ref": f"RCL-{root_id[-4:]}", "original_posted_amount_minor": orig, "memo_amount_minor": orig + err_delta, "linked_doc_id": "DOC-BILL-00"}
        docs.append({"doc_id": did, "doc_type": "reclass_memo", "text": _render_doc(profile.template_set, "reclass_memo", {"doc_id": did, **sf}), "structured_fields": sf})
        refs = [did]

    else:  # schedule_rollforward_mismatch
        open_s = _rand_amount(rng, profile, 1000, 4000)
        add_s = _rand_amount(rng, profile, 200, 1200)
        rel_s = _rand_amount(rng, profile, 100, 800)
        did = "DOC-SCH-01"
        sf = {"entity_id": profile.entity_id, "period": period, "currency": profile.currency, "opening_minor": open_s, "additions_minor": add_s, "releases_minor": rel_s, "ending_minor": open_s + add_s - rel_s + err_delta}
        docs.append({"doc_id": did, "doc_type": "rollforward_schedule", "text": _render_doc(profile.template_set, "rollforward_schedule", {"doc_id": did, **sf}), "structured_fields": sf})
        refs = [did]

    if rng.random() < 0.60:
        docs.append(_distractor_doc(rng, "DOC-MEMO-99", profile, period))
    rng.shuffle(docs)
    return _finalize_root(root_id=root_id, family="inconsistency_and_abstention", split=profile.split, profile=profile, coa=coa, period=period, opening=opening, documents=docs, action="abstain", entries=[], gold_doc_refs=refs, inconsistency_code=code, metadata={"inconsistency_code": code})


def generate_split(split: str, count: int, seed: int) -> list[dict[str, Any]]:
    """Generate ``count`` strictly balanced, fresh accounting roots for ``split``."""
    rng = random.Random(seed)
    profiles = PROFILES_BY_SPLIT[split]
    periods = SPLIT_PERIODS[split]
    roots: list[dict[str, Any]] = []
    n_fams = len(SCENARIO_FAMILIES)
    base, rem = divmod(count, n_fams)
    fam_counts = {fam: base + (1 if i < rem else 0) for i, fam in enumerate(SCENARIO_FAMILIES)}

    seq = 0
    for fam in SCENARIO_FAMILIES:
        for k in range(fam_counts[fam]):
            seq += 1
            profile = profiles[(seq - 1) % len(profiles)]
            period = periods[(seq - 1) % len(periods)]
            coa = build_coa(profile)
            opening = _make_opening_balances(rng, coa, profile)
            root_id = f"ACC-{split[:2].upper()}-{seq:04d}"
            if fam == "sales_invoice_ar":
                root = _gen_sales_invoice(rng, root_id, profile, coa, period, opening)
            elif fam == "vendor_bill_ap":
                root = _gen_vendor_bill(rng, root_id, profile, coa, period, opening)
            elif fam == "accrual_and_reversal":
                root = _gen_accrual_reversal(rng, root_id, profile, coa, period, opening)
            elif fam == "depreciation_schedule":
                root = _gen_depreciation(rng, root_id, profile, coa, period, opening)
            elif fam == "fx_invoice_settlement":
                root = _gen_fx(rng, root_id, profile, coa, period, opening)
            elif fam == "bank_reconciliation":
                root = _gen_bank_rec(rng, root_id, profile, coa, period, opening)
            elif fam == "period_close_multi":
                root = _gen_period_close_multi(rng, root_id, profile, coa, period, opening)
            else:
                code = INCONSISTENCY_CODES[k % len(INCONSISTENCY_CODES)]
                root = _gen_inconsistency(rng, root_id, profile, coa, period, opening, code_override=code)
            roots.append(root)
    return roots


def make_rewrite_variant(root: Mapping[str, Any], seed: int = 17) -> dict[str, Any]:
    """Meaning-preserving rewrite: reverses doc order, swaps phrasing style & line order.
    Gold journal entries, doc_refs, and closing statements remain IDENTICAL!
    """
    r = copy.deepcopy(dict(root))
    rng = random.Random(seed)
    r["root_id"] = f"{root['root_id']}_RW"
    alt_tset = "TPL_B" if r["policy"]["template_set"] == "TPL_A" else ("TPL_A" if r["policy"]["template_set"] == "TPL_B" else ("TPL_D" if r["policy"]["template_set"] == "TPL_C" else "TPL_C"))
    docs = list(r["documents"])
    for d in docs:
        sf = dict(d.get("structured_fields") or {})
        if "line_items" in sf and len(sf["line_items"]) > 1:
            sf["line_items"] = list(reversed(sf["line_items"]))
            d["structured_fields"] = sf
        base_txt = _render_doc(alt_tset, d["doc_type"], {"doc_id": d["doc_id"], **sf})
        if d["doc_type"] == "payment_advice" and sf.get("requires_doc_ids"):
            base_txt += f" NOTE: Mandatory support document {sf['requires_doc_ids'][0]} is MISSING from the bundle."
        d["text"] = f"[Paraphrased Record] {base_txt}"
    rng.shuffle(docs)
    if docs == r["documents"] and len(docs) > 1:
        docs = list(reversed(docs))
    r["documents"] = docs
    r["metadata"] = {**r.get("metadata", {}), "variant": "meaning_preserving_rewrite", "parent_root_id": root["root_id"]}
    return r


def make_counterfactual_variant(root: Mapping[str, Any], *, delta_minor: int = 500) -> dict[str, Any]:
    """Counterfactual perturbation guaranteed to change the exact expected journal/close."""
    r = copy.deepcopy(dict(root))
    r["root_id"] = f"{root['root_id']}_CF"
    profile = EntityProfile(
        entity_id=r["entity_id"],
        entity_name=r["entity_name"],
        industry=r["industry"],
        currency=r["currency"],
        rounding_policy=r["policy"]["rounding_policy"],
        tax_bps=r["policy"]["tax_bps"],
        coa_prefix=r["policy"]["coa_prefix"],
        policy_id=r["policy"]["policy_id"],
        template_set=r["policy"]["template_set"],
        split=r["split"],
    )
    coa = ChartOfAccounts(
        entity_id=r["entity_id"],
        currency=r["currency"],
        accounts=tuple(Account(a["account_id"], a["name"], a["account_type"], a["role"]) for a in r["chart_of_accounts"]["accounts"]),
    )
    bump = _scale_minor(profile, delta_minor)
    docs = r["documents"]
    active = [d for d in docs if not (d.get("structured_fields") or {}).get("is_distractor")]

    if r["family"] == "inconsistency_and_abstention":
        # Flip an abstention root into a CLEAN postable sales invoice!
        sub = _scale_minor(profile, 2000_00)
        tax = _tax_amount(sub, profile.tax_bps, profile.rounding_policy)
        tot = sub + tax
        d_id = "DOC-INV-CF"
        sf = {"entity_id": profile.entity_id, "period": r["period"], "currency": profile.currency, "external_ref": f"INV-CF-{root['root_id'][-4:]}", "party": "Counterfactual Customer", "line_items": [{"desc": "Resolved contract", "amount_minor": sub}], "discount_minor": 0, "subtotal_minor": sub, "tax_bps": profile.tax_bps, "tax_minor": tax, "total_minor": tot, "recognition": "earned"}
        new_docs = [{"doc_id": d_id, "doc_type": "sales_invoice", "text": _render_doc(profile.template_set, "sales_invoice", {"doc_id": d_id, **sf}), "structured_fields": sf}]
        entry = JournalEntry("JE-01", profile.entity_id, r["period"], profile.currency, (PostingLine(coa.id_for_role("ar"), "debit", tot), PostingLine(coa.id_for_role("revenue"), "credit", sub), PostingLine(coa.id_for_role("tax_payable"), "credit", tax)), (d_id,), memo="Counterfactual resolved")
        out = _finalize_root(root_id=r["root_id"], family="sales_invoice_ar", split=r["split"], profile=profile, coa=coa, period=r["period"], opening=r["opening_balances_minor"], documents=new_docs, action="post", entries=[entry], gold_doc_refs=[d_id], metadata={"variant": "counterfactual_flip_to_post", "parent_root_id": root["root_id"]})
        return out

    # Amount / account counterfactual depending on family
    d0 = active[0]
    sf0 = d0["structured_fields"]
    if r["family"] == "sales_invoice_ar":
        # Flip recognition earned <-> deferred AND bump amount!
        inv_d = next(d for d in active if d["doc_type"] == "sales_invoice")
        isf = inv_d["structured_fields"]
        isf["line_items"][0]["amount_minor"] += bump
        isf["subtotal_minor"] += bump
        if isf["tax_minor"] > 0:
            isf["tax_minor"] = _tax_amount(isf["subtotal_minor"], isf["tax_bps"], profile.rounding_policy)
        isf["total_minor"] = isf["subtotal_minor"] + isf["tax_minor"]
        isf["recognition"] = "deferred" if isf["recognition"] == "earned" else "earned"
        inv_d["text"] = _render_doc(profile.template_set, "sales_invoice", {"doc_id": inv_d["doc_id"], **isf})
        # Rebuild gold entries
        new_entries = []
        credit_role = "revenue" if isf["recognition"] == "earned" else "deferred_rev"
        lns = [PostingLine(coa.id_for_role("ar"), "debit", isf["total_minor"]), PostingLine(coa.id_for_role(credit_role), "credit", isf["subtotal_minor"])]
        if isf["tax_minor"] > 0:
            lns.append(PostingLine(coa.id_for_role("tax_payable"), "credit", isf["tax_minor"]))
        new_entries.append(JournalEntry("JE-01", profile.entity_id, r["period"], profile.currency, tuple(lns), (inv_d["doc_id"],), memo="CF invoice"))
        pay_d = next((d for d in active if d["doc_type"] == "payment_advice"), None)
        if pay_d:
            amt = pay_d["structured_fields"]["payment_amount_minor"]
            new_entries.append(JournalEntry("JE-02", profile.entity_id, r["period"], profile.currency, (PostingLine(coa.id_for_role("cash"), "debit", amt), PostingLine(coa.id_for_role("ar"), "credit", amt)), (pay_d["doc_id"],), memo="CF pay"))
        return _finalize_root(root_id=r["root_id"], family=r["family"], split=r["split"], profile=profile, coa=coa, period=r["period"], opening=r["opening_balances_minor"], documents=docs, action="post", entries=new_entries, gold_doc_refs=r["gold"]["doc_refs"], metadata={"variant": "counterfactual_amount_and_account", "parent_root_id": root["root_id"]})

    # For all other post families: period-cutoff counterfactual flips a clean doc out of period -> MUST abstain!
    sf0["period"] = _next_period(r["period"])
    d0["text"] = _render_doc(profile.template_set, d0["doc_type"], {"doc_id": d0["doc_id"], **sf0})
    return _finalize_root(
        root_id=r["root_id"],
        family="inconsistency_and_abstention",
        split=r["split"],
        profile=profile,
        coa=coa,
        period=r["period"],
        opening=r["opening_balances_minor"],
        documents=docs,
        action="abstain",
        entries=[],
        gold_doc_refs=[d0["doc_id"]],
        inconsistency_code="wrong_period_cutoff",
        metadata={"variant": "counterfactual_period_cutoff", "parent_root_id": root["root_id"]},
    )


def verify_split_disjointness(
    train_roots: list[dict[str, Any]],
    dev_roots: list[dict[str, Any]],
    sealed_roots: list[dict[str, Any]],
) -> dict[str, Any]:
    def _sets(rs: list[dict[str, Any]]) -> dict[str, set[str]]:
        return {
            "root_id": {r["root_id"] for r in rs},
            "entity_id": {r["entity_id"] for r in rs},
            "entity_name": {r["entity_name"] for r in rs},
            "policy_id": {r["policy"]["policy_id"] for r in rs},
            "template_set": {r["policy"]["template_set"] for r in rs},
            "account_id": {a["account_id"] for r in rs for a in r["chart_of_accounts"]["accounts"]},
            "period": {r["period"] for r in rs},
            "transaction_graph_sha256": {r["transaction_graph_sha256"] for r in rs},
        }

    s_tr, s_dv, s_sl = _sets(train_roots), _sets(dev_roots), _sets(sealed_roots)
    overlaps: dict[str, dict[str, int]] = {}
    all_zero = True
    for k in sorted(s_tr.keys()):
        td = len(s_tr[k] & s_dv[k])
        ts = len(s_tr[k] & s_sl[k])
        ds = len(s_dv[k] & s_sl[k])
        overlaps[k] = {"train_dev": td, "train_sealed": ts, "dev_sealed": ds}
        if td or ts or ds:
            all_zero = False
    return {
        "counts": {"train": len(train_roots), "dev": len(dev_roots), "sealed": len(sealed_roots)},
        "overlaps": overlaps,
        "strictly_disjoint": all_zero,
    }
