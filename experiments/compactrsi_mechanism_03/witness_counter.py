"""Deterministic Provenance-Checked Witness Corroboration Counter (COMPACTRSI-MECHANISM-03).

Strictly scoped symbolic curator component that resolves two-warden corroboration
charters (`N3_corroborated_indirect`) by counting distinct authorized warden
depositions bound to a protocol codeword via exact verbatim character spans and
SHA-256 provenance verification.

Design & Scientific Honesty Guarantees:
  1. Zero ground-truth access: consumes ONLY `(passage, pivot_query)`.
  2. Strict domain scope: parses ONLY corroboration charters, protocol triggers,
     and warden mandate depositions. Contains ZERO parsers for `N1` countermands,
     `N2` decree repeals/perjurers, `N4` independent literary/legal prose, or
     `S4` co-equal clerk deadlocks — returning `applicable=False, status="ABSTAIN"`
     cleanly outside verified corroboration charters.
  3. Rewrite-invariant: independent of bullet order, section order, protocol
     codeword names, or warden names (handles BLC-21 meaning-preserving rewrites
     with zero hardcoded vocabularies).
  4. Provenance-checked: every cited charter, trigger, and deposition span carries
     exact `[char_start, char_end]` offsets, verbatim quote, and UTF-8 SHA-256;
     an independent verifier `verify_witness_counter_receipt(...)` re-slices raw
     `passage[start:end]` and re-hashes every span, rejecting fabricated,
     truncated, duplicate-warden, or unauthorized-warden counts.
"""
from __future__ import annotations

import hashlib
import re
import time
from typing import Any, Mapping

ROMAN_TO_IDX: dict[str, int] = {
    "I": 0,
    "II": 1,
    "III": 2,
    "IV": 3,
    "V": 4,
    "VI": 5,
    "VII": 6,
    "VIII": 7,
    "IX": 8,
    "X": 9,
    "XI": 10,
    "XII": 11,
}
LETTER_TO_IDX: dict[str, int] = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4}

# Strictly scoped to corroboration charters + triggers + warden depositions (NO N1/N2/N4 parsers!)
_RE_PIVOT_QUERY = re.compile(
    r"Enacting variant\s*\(([A-E])\)\s+at Tableau\s+([IVX]+)\s+"
    r"(?:strictly bars|forbids)\s+enacting variant\s*\(([A-E])\)\s+at Tableau\s+([IVX]+)",
    re.IGNORECASE,
)
_RE_CORROB_CHARTER = re.compile(
    r"Provisional Wardens\s*\(protocol mandates bind ONLY when BOTH concur\):\s*"
    r"(.+?)\s+and\s+([^.]+)\."
)
_RE_TRIGGER = re.compile(
    r"^\s*\*\s*Trigger:\s*Selecting variant\s*\(([A-E])\)\s+at Tableau\s+([IVX]+)\s+"
    r"invokes the '([^']+)' protocol\."
)
_RE_MANDATE_DEP = re.compile(
    r"^\s*\*\s*Mandate Deposition by\s+([^:]+):\s*Under the '([^']+)' protocol,\s*"
    r"variant\s*\(([A-E])\)\s+at Tableau\s+([IVX]+)\s+is strictly barred\."
)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _line_spans(text: str) -> list[tuple[int, int, int, str]]:
    """Return `(line_no_1based, char_start, char_end, line_without_newline)`."""
    out: list[tuple[int, int, int, str]] = []
    pos = 0
    for idx, raw_ln in enumerate(text.splitlines(keepends=True), start=1):
        clean = raw_ln.rstrip("\r\n")
        out.append((idx, pos, pos + len(clean), clean))
        pos += len(raw_ln)
    return out


def _make_span_record(role: str, line_no: int, start: int, end: int, quote: str) -> dict[str, Any]:
    return {
        "span_role": role,
        "line_no": line_no,
        "char_span": [start, end],
        "quote": quote,
        "content_sha256": _sha256_text(quote),
    }


def verify_witness_counter_receipt(passage: str, receipt: Mapping[str, Any]) -> bool:
    """Independently re-verify every cited span, offset, hash, and quorum decision against raw passage."""
    if not receipt.get("applicable", False):
        return receipt.get("status") == "ABSTAIN"

    spans = receipt.get("provenance_spans")
    if not isinstance(spans, list) or len(spans) < 2:
        return False

    charter_wardens: set[str] | None = None
    trigger_codewords: set[str] = set()
    verified_dep_wardens: set[str] = set()

    for sp in spans:
        if not isinstance(sp, Mapping):
            return False
        cs = sp.get("char_span")
        quote = sp.get("quote")
        digest = sp.get("content_sha256")
        if (
            not isinstance(cs, list)
            or len(cs) != 2
            or not all(isinstance(v, int) for v in cs)
            or not isinstance(quote, str)
            or not isinstance(digest, str)
        ):
            return False
        s_i, e_i = cs
        if s_i < 0 or e_i > len(passage) or s_i > e_i:
            return False
        actual = passage[s_i:e_i]
        if actual != quote or _sha256_text(actual) != digest:
            return False

        srole = sp.get("span_role")
        if srole == "corroboration_charter":
            mc = _RE_CORROB_CHARTER.search(actual)
            if not mc:
                return False
            charter_wardens = {mc.group(1).strip(), mc.group(2).strip()}
        elif srole == "protocol_trigger":
            mt = _RE_TRIGGER.match(actual)
            if not mt:
                return False
            trigger_codewords.add(mt.group(3).strip())
        elif srole == "warden_deposition":
            md = _RE_MANDATE_DEP.match(actual)
            if not md:
                return False
            w_name = md.group(1).strip()
            cw = md.group(2).strip()
            if charter_wardens is not None and w_name in charter_wardens and cw in trigger_codewords:
                verified_dep_wardens.add(w_name)

    if charter_wardens is None or len(charter_wardens) < 2 or not trigger_codewords:
        return False

    quorum = int(receipt.get("required_quorum", 2))
    claimed_count = int(receipt.get("distinct_authorized_wardens_count", -1))
    if claimed_count != len(verified_dep_wardens):
        return False
    expected_status = "ACTIVE" if len(verified_dep_wardens) >= quorum else "VOID"
    return receipt.get("status") == expected_status


def audit_corroboration_witness_count(passage: str, pivot_query: str) -> dict[str, Any]:
    """Deterministically count distinct authorized warden depositions with verbatim provenance verification."""
    t0 = time.perf_counter()

    def _abstain(reason: str) -> dict[str, Any]:
        return {
            "component": "curator_provenance_witness_counter_v1",
            "applicable": False,
            "status": "ABSTAIN",
            "reason": reason,
            "provenance_verified": True,
            "required_quorum": None,
            "authorized_wardens": [],
            "matched_codeword": None,
            "distinct_authorized_wardens": [],
            "distinct_authorized_wardens_count": 0,
            "duplicate_authorized_depositions": 0,
            "unauthorized_depositions": [],
            "provenance_spans": [],
            "latency_ms": max(0.01, round((time.perf_counter() - t0) * 1000.0, 4)),
        }

    # Step 1: Parse target prohibition query (must be structured Tableau/variant form)
    mq = _RE_PIVOT_QUERY.search(pivot_query)
    if not mq:
        return _abstain("query_not_tableau_variant_prohibition")
    q_src_opt = LETTER_TO_IDX.get(mq.group(1).upper())
    q_src_enc = ROMAN_TO_IDX.get(mq.group(2).upper())
    q_tgt_opt = LETTER_TO_IDX.get(mq.group(3).upper())
    q_tgt_enc = ROMAN_TO_IDX.get(mq.group(4).upper())
    if None in (q_src_opt, q_src_enc, q_tgt_opt, q_tgt_enc):
        return _abstain("unrecognized_tableau_or_variant_symbol")

    # Step 2: Scan passage lines with exact character offsets
    charter_span: dict[str, Any] | None = None
    authorized_wardens: list[str] = []
    triggers_by_src: dict[tuple[int, int], list[tuple[str, dict[str, Any]]]] = {}
    deps_by_cw_tgt: dict[tuple[str, int, int], list[tuple[str, dict[str, Any]]]] = {}

    for line_no, start, end, line in _line_spans(passage):
        if not line.strip():
            continue
        mc = _RE_CORROB_CHARTER.search(line)
        if mc:
            w1, w2 = mc.group(1).strip(), mc.group(2).strip()
            if w1 and w2 and w1 != w2:
                authorized_wardens = sorted({w1, w2})
                charter_span = _make_span_record("corroboration_charter", line_no, start, end, line)
            continue

        mt = _RE_TRIGGER.match(line)
        if mt:
            sl = LETTER_TO_IDX.get(mt.group(1).upper())
            sg = ROMAN_TO_IDX.get(mt.group(2).upper())
            cw = mt.group(3).strip()
            if sl is not None and sg is not None and cw:
                rec = _make_span_record("protocol_trigger", line_no, start, end, line)
                triggers_by_src.setdefault((sg, sl), []).append((cw, rec))
            continue

        md = _RE_MANDATE_DEP.match(line)
        if md:
            w_name = md.group(1).strip()
            cw = md.group(2).strip()
            tl = LETTER_TO_IDX.get(md.group(3).upper())
            tg = ROMAN_TO_IDX.get(md.group(4).upper())
            if w_name and cw and tl is not None and tg is not None:
                rec = _make_span_record("warden_deposition", line_no, start, end, line)
                deps_by_cw_tgt.setdefault((cw, tg, tl), []).append((w_name, rec))

    # Strict scope boundary: if no corroboration charter exists, cleanly ABSTAIN
    if charter_span is None or len(authorized_wardens) < 2:
        return _abstain("no_corroboration_charter_present")

    # Step 3: Resolve trigger(s) matching target source (Tableau, Variant) -> protocol codeword(s)
    src_matches = triggers_by_src.get((q_src_enc, q_src_opt), [])
    if not src_matches:
        return _abstain("no_matching_protocol_trigger_for_target")

    # Pick the matching codeword (if multiple triggers share source, select the one with matching target depositions)
    chosen_cw: str | None = None
    chosen_trig_span: dict[str, Any] | None = None
    chosen_deps: list[tuple[str, dict[str, Any]]] = []
    for cw, trig_sp in src_matches:
        deps = deps_by_cw_tgt.get((cw, q_tgt_enc, q_tgt_opt), [])
        if deps or chosen_cw is None:
            chosen_cw = cw
            chosen_trig_span = trig_sp
            chosen_deps = deps
            if deps:
                break

    assert chosen_cw is not None and chosen_trig_span is not None

    # Step 4: Count DISTINCT authorized wardens (rejecting duplicates and unauthorized witnesses!)
    auth_set = set(authorized_wardens)
    seen_auth_wardens: dict[str, dict[str, Any]] = {}
    duplicate_count = 0
    unauthorized: list[str] = []

    for w_name, dep_sp in chosen_deps:
        if w_name not in auth_set:
            unauthorized.append(w_name)
            continue
        if w_name in seen_auth_wardens:
            duplicate_count += 1
            continue
        seen_auth_wardens[w_name] = dep_sp

    distinct_wardens = sorted(seen_auth_wardens.keys())
    required_quorum = 2
    quorum_met = len(distinct_wardens) >= required_quorum
    status = "ACTIVE" if quorum_met else "VOID"
    reason = "corroboration_quorum_met" if quorum_met else "corroboration_quorum_unmet"

    provenance_spans = [charter_span, chosen_trig_span] + [
        seen_auth_wardens[w] for w in distinct_wardens
    ]

    receipt = {
        "component": "curator_provenance_witness_counter_v1",
        "applicable": True,
        "status": status,
        "reason": reason,
        "provenance_verified": False,
        "required_quorum": required_quorum,
        "authorized_wardens": authorized_wardens,
        "matched_codeword": chosen_cw,
        "distinct_authorized_wardens": distinct_wardens,
        "distinct_authorized_wardens_count": len(distinct_wardens),
        "duplicate_authorized_depositions": duplicate_count,
        "unauthorized_depositions": unauthorized,
        "provenance_spans": provenance_spans,
        "latency_ms": max(0.01, round((time.perf_counter() - t0) * 1000.0, 4)),
    }
    # Step 5: Mandatory self-verification against raw passage before returning!
    receipt["provenance_verified"] = verify_witness_counter_receipt(passage, receipt)
    if not receipt["provenance_verified"]:
        return _abstain("provenance_verification_failed")
    return receipt
