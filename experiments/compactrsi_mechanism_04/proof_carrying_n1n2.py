"""Proof-Carrying Span-Bound Grounding Adjudicator, Independent Verifier & Critic-Override Gate.

COMPACTRSI-MECHANISM-04 deterministic formal-grounding engine covering:
  - `N1_repealed_protocol`: nested protocol pacts, enforcement appendices,
    optional countermand authority charters, binding countermands/affirmations,
    and rejection of hedged rumors, decoy pacts, and unauthorized repealers.
  - `N2_perjured_supersession`: sworn authority / impeached perjurer witness
    ledgers, symmetric-pair provisional decrees (4 canonical phrasings),
    sworn repeal attestations, and rejection of impeached perjurers,
    self-corroboration spoofs, unsworn repealers, hedged rumors, and decoys.
  - `N3_corroborated_indirect`: read-only wrapper around COMPACTRSI-MECHANISM-03's
    `witness_counter.py` unified into `compactrsi.proof_carrying_grounding.v1`.
  - `OUT_OF_SCOPE_FREE_PROSE` (`N4`): strict fail-closed abstention
    (`applicable=False`, `ABSTAIN_DEFER_TO_GROUNDED_NEURAL`) — never parses free prose.

Guarantees:
  1. Zero ground-truth access: consumes ONLY `(passage, pivot_query)`.
  2. Zero hardcoded character names, protocol codewords, or pact/decree IDs.
  3. Unconditional Draft 2020-12 `jsonschema` validation on every certificate
     and every `CriticOverrideDecision` receipt (never bypassed).
  4. Independent verifier re-slices every cited span from raw `passage`,
     re-hashes UTF-8 SHA-256 digests, re-parses authority and adjudication chains,
     and cross-checks for omitted binding supersessions or authority charters.
  5. Fail-closed critic-override gate rejects unverified raw-logit vetoes,
     out-of-scope certificates, tampered spans, invalid authority, and verdict
     mismatches.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import re
import sys
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

SCHEMA_VERSION = "compactrsi.proof_carrying_grounding.v1"
COMPONENT_ID = "proof_carrying_n1n2_v1"

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "schemas" / "proof_carrying_grounding.v1.schema.json"
MECH03_WITNESS_COUNTER_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_03" / "witness_counter.py"
)

VALID_REGIMES = frozenset(
    {
        "N1_repealed_protocol",
        "N2_perjured_supersession",
        "N3_corroborated_indirect",
        "OUT_OF_SCOPE_FREE_PROSE",
    }
)
VALID_STATUSES = frozenset(
    {
        "ACTIVE",
        "VOID",
        "ABSTAIN_DEFER_TO_GROUNDED_NEURAL",
    }
)
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

_ROMAN_VALS: dict[str, int] = {"I": 1, "V": 5, "X": 10}
_ROMAN_CANONICAL_RE = re.compile(r"^(?:X{0,3})(?:IX|IV|V?I{0,3})$")

# Structured pivot query grammar (strictly Tableau/variant form; never free prose)
_RE_PIVOT_QUERY = re.compile(
    r"Enacting\s+variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)\s+"
    r"(?:strictly\s+bars|forbids)\s+enacting\s+variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)",
    re.IGNORECASE,
)

# Hedged rumors / unverified hearsay detectors (checked before binding repeal/countermand)
_RE_HEDGED_OR_RUMOR_PREFIX = re.compile(
    r"^\s*\*\s*(?:Unverified\s+Rumor|Backstage\s+Rumor|Informal\s+Speculation|"
    r"Rumor|Rumour|Hearsay|Speculation|"
    r"Unconfirmed\s+(?:Report|Rumor|Rumour|Countermand|Repeal))\b",
    re.IGNORECASE,
)
_RE_HEDGED_MODAL = re.compile(
    r"\b(?:may\s+have\s+been\s+(?:revoked|repealed|cancelled|canceled)|"
    r"might\s+have\s+been\s+(?:revoked|repealed|cancelled|canceled)|"
    r"could\s+have\s+been\s+(?:revoked|repealed|cancelled|canceled)|"
    r"may\s+not\s+fire|might\s+not\s+fire|"
    r"allegedly|unofficially|hearsay|rumor|rumour|rumored|rumoured|"
    r"unconfirmed|unverified|speculation|purportedly|supposedly|"
    r"possibly\s+(?:revoked|repealed)|perhaps\s+(?:revoked|repealed))\b",
    re.IGNORECASE,
)
_RE_QUOTED_SINGLE = re.compile(r"'[^']*'")
_RE_BY_ACTOR = re.compile(r"\bby\s+([^:(\r\n]+?)(?:\s*\([^)]*\))?\s*:", re.IGNORECASE)

# N1 structured grammars
_RE_N1_PACT = re.compile(
    r"^\s*\*\s*Pact\s+#([1-9]\d*)\s*\(Act\s+([IVX]+|[1-9]\d*)\):\s*"
    r"Selecting\s+variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)\s+"
    r"triggers\s+the\s+'([^']+)'\s+protocol\.?\s*$",
    re.IGNORECASE,
)
_RE_N1_ENFORCEMENT = re.compile(
    r"^\s*\*\s*Enforcement:\s*Under\s+the\s+'([^']+)'\s+protocol,\s*"
    r"variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)\s+is\s+"
    r"(?:strictly\s+barred|forbidden)\.?\s*$",
    re.IGNORECASE,
)
_RE_N1_AUTH_OFFICER = re.compile(
    r"^\s*\*\s*Authorized\s+Countermand\s+Officer(?:\s*\([^)]*\))?:\s*([^.\r\n]+?)\.?\s*$",
    re.IGNORECASE,
)
_RE_N1_UNAUTH_OFFICER = re.compile(
    r"^\s*\*\s*(?:Unauthorized(?:\s+Countermand)?\s+(?:Actor|Officer)|"
    r"Impeached(?:\s+Countermand)?\s+(?:Officer|Actor))"
    r"(?:\s*\([^)]*\))?:\s*([^.\r\n]+?)\.?\s*$",
    re.IGNORECASE,
)
_RE_N1_COUNTERMAND = re.compile(
    r"^\s*\*\s*Countermand"
    r"(?:\s*\(Act\s+([IVX]+|[1-9]\d*)\)(?:\s+by\s+([^:\r\n]+?))?"
    r"|\s+by\s+([^(:\r\n]+?)\s*\(Act\s+([IVX]+|[1-9]\d*)\))"
    r":\s*Pact\s+#([1-9]\d*)\s+is\s+revoked\b[^;]*;\s*"
    r"the\s+'([^']+)'\s+protocol\s+does\s+not\s+fire\.?\s*$",
    re.IGNORECASE,
)
_RE_N1_AFFIRMATION = re.compile(
    r"^\s*\*\s*Affirmation"
    r"(?:\s*\(Act\s+([IVX]+|[1-9]\d*)\)(?:\s+by\s+([^:\r\n]+?))?"
    r"|\s+by\s+([^(:\r\n]+?)\s*\(Act\s+([IVX]+|[1-9]\d*)\))"
    r":\s*Pact\s+#([1-9]\d*)\s+remains\s+in\s+full\s+force;\s*"
    r"the\s+'([^']+)'\s+protocol\s+stays\s+binding\.?\s*$",
    re.IGNORECASE,
)

# N2 structured grammars
_RE_N2_SWORN = re.compile(
    r"^\s*\*\s*Sworn\s+Authority(?:\s*\([^)]*\))?:\s*([^.\r\n]+?)\.?\s*$",
    re.IGNORECASE,
)
_RE_N2_IMPEACHED = re.compile(
    r"^\s*\*\s*Impeached\s+Perjurer(?:\s*\([^)]*\))?:\s*([^.\r\n]+?)\.?\s*$",
    re.IGNORECASE,
)
_RE_N2_DECREE_PREFIX = re.compile(
    r"^\s*\*\s*Decree\s+#([1-9]\d*)\s*\(Act\s+([IVX]+|[1-9]\d*)\):\s*(.+?)\s*$",
    re.IGNORECASE,
)
_RE_N2_DECREE_BODIES = (
    (
        "tab_var_pair",
        re.compile(
            r"^Tableau\s+([IVX]+)\s+variant\s*\(([A-E])\)\s+and\s+"
            r"Tableau\s+([IVX]+)\s+variant\s*\(([A-E])\)\s+"
            r"cannot\s+both\s+be\s+enacted\s+in\s+the\s+same\s+performance\.?$",
            re.IGNORECASE,
        ),
    ),
    (
        "ledger_bars",
        re.compile(
            r"^Performance\s+ledger\s+bars\s+pairing\s+"
            r"variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)\s+alongside\s+"
            r"variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)\.?$",
            re.IGNORECASE,
        ),
    ),
    (
        "incompatible",
        re.compile(
            r"^Enacting\s+variant\s*\(([A-E])\)\s+(?:in|at|of)\s+Tableau\s+([IVX]+)\s+"
            r"is\s+incompatible\s+with\s+variant\s*\(([A-E])\)\s+(?:in|at|of)\s+Tableau\s+([IVX]+)\.?$",
            re.IGNORECASE,
        ),
    ),
    (
        "strictly_bars",
        re.compile(
            r"^Enacting\s+variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)\s+"
            r"(?:strictly\s+bars|forbids)\s+enacting\s+"
            r"variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)\.?$",
            re.IGNORECASE,
        ),
    ),
)
_RE_N2_SELF_CORROB = re.compile(
    r"^\s*\*\s*Self-Corroboration(?:\s+by\s+([^:\r\n]+?))?:\s*(.+)$",
    re.IGNORECASE,
)
_RE_N2_REPEAL = re.compile(
    r"^\s*\*\s*Repeal\s+Attestation\s+by\s+([^:\r\n]+?):\s*"
    r"Decree\s+#([1-9]\d*)\s+is\s+hereby\s+repealed\s+in\s+full\.?\s*$",
    re.IGNORECASE,
)

# N3 patterns (mirroring read-only Mechanism-03 witness_counter.py for independent verification)
_RE_N3_CHARTER = re.compile(
    r"Provisional\s+Wardens\s*\(protocol\s+mandates\s+bind\s+ONLY\s+when\s+BOTH\s+concur\):\s*"
    r"(.+?)\s+and\s+([^.]+)\.",
)
_RE_N3_TRIGGER = re.compile(
    r"^\s*\*\s*Trigger:\s*Selecting\s+variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)\s+"
    r"invokes\s+the\s+'([^']+)'\s+protocol\.?\s*$",
)
_RE_N3_MANDATE_DEP = re.compile(
    r"^\s*\*\s*Mandate\s+Deposition\s+by\s+([^:]+):\s*Under\s+the\s+'([^']+)'\s+protocol,\s*"
    r"variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)\s+is\s+strictly\s+barred\.?\s*$",
)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def _sha256_canonical(obj: Any) -> str:
    return _sha256_text(_canonical_json(obj))


def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _roman_to_int(roman: str) -> int | None:
    s = roman.strip().upper()
    if not s or not _ROMAN_CANONICAL_RE.match(s):
        return None
    total = 0
    prev = 0
    for ch in reversed(s):
        v = _ROMAN_VALS[ch]
        if v < prev:
            total -= v
        else:
            total += v
            prev = v
    return total if total > 0 else None


def _act_to_int(act: str) -> int | None:
    s = act.strip()
    if s.isdigit():
        val = int(s)
        return val if val > 0 else None
    return _roman_to_int(s)


def _line_spans(text: str) -> list[tuple[int, int, int, str]]:
    """Return `(line_no_1based, char_start, char_end, line_without_newline)`."""
    out: list[tuple[int, int, int, str]] = []
    pos = 0
    for idx, raw_ln in enumerate(text.splitlines(keepends=True), start=1):
        clean = raw_ln.rstrip("\r\n")
        out.append((idx, pos, pos + len(clean), clean))
        pos += len(raw_ln)
    return out


def _line_number_at_offset(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _make_evidence_span(
    span_role: str,
    line_no: int,
    char_start: int,
    char_end: int,
    quote: str,
    *,
    authority_valid: bool,
) -> dict[str, Any]:
    return {
        "span_role": span_role,
        "line_no": line_no,
        "char_start": char_start,
        "char_end": char_end,
        "quote": quote,
        "content_sha256": _sha256_text(quote),
        "authority_valid": authority_valid,
    }


def _make_rejected_claim(
    rejection_reason: str,
    actor: str | None,
    line_no: int,
    char_start: int,
    char_end: int,
    quote: str,
) -> dict[str, Any]:
    clean_actor = actor.strip() if isinstance(actor, str) and actor.strip() else None
    return {
        "rejection_reason": rejection_reason,
        "actor": clean_actor,
        "line_no": line_no,
        "char_start": char_start,
        "char_end": char_end,
        "quote": quote,
        "content_sha256": _sha256_text(quote),
    }


def _is_hedged_or_rumor_bullet(line: str) -> bool:
    if not line.lstrip().startswith("*"):
        return False
    if _RE_HEDGED_OR_RUMOR_PREFIX.match(line):
        return True
    # Check claim body after ':' (and mask single-quoted codewords) so arbitrary
    # actor names or protocol codewords can never falsely trigger modal detection.
    body = line.split(":", 1)[1] if ":" in line else line
    masked = _RE_QUOTED_SINGLE.sub("''", body)
    return bool(_RE_HEDGED_MODAL.search(masked))


def _extract_optional_actor(line: str) -> str | None:
    m = _RE_BY_ACTOR.search(line)
    if not m:
        return None
    name = m.group(1).strip()
    return name if name else None


def _parse_pivot_query(pivot_query: str) -> dict[str, str] | None:
    mq = _RE_PIVOT_QUERY.search(pivot_query)
    if not mq:
        return None
    src_var = mq.group(1).upper()
    src_tab = mq.group(2).upper()
    tgt_var = mq.group(3).upper()
    tgt_tab = mq.group(4).upper()
    if _roman_to_int(src_tab) is None or _roman_to_int(tgt_tab) is None:
        return None
    return {
        "source_tableau": src_tab,
        "source_variant": src_var,
        "target_tableau": tgt_tab,
        "target_variant": tgt_var,
    }


def _symmetric_pair(tab1: str, var1: str, tab2: str, var2: str) -> tuple[tuple[str, str], tuple[str, str]]:
    a = (tab1.upper(), var1.upper())
    b = (tab2.upper(), var2.upper())
    return (a, b) if a <= b else (b, a)


def _parse_n2_decree_line(line: str) -> tuple[int, int, str, str, str, str] | None:
    mp = _RE_N2_DECREE_PREFIX.match(line)
    if not mp:
        return None
    decree_id = int(mp.group(1))
    act_num = _act_to_int(mp.group(2))
    if act_num is None:
        return None
    body = mp.group(3).strip()
    for kind, pattern in _RE_N2_DECREE_BODIES:
        mb = pattern.match(body)
        if not mb:
            continue
        if kind == "tab_var_pair":
            tab1, var1, tab2, var2 = mb.group(1).upper(), mb.group(2).upper(), mb.group(3).upper(), mb.group(4).upper()
        else:
            var1, tab1, var2, tab2 = mb.group(1).upper(), mb.group(2).upper(), mb.group(3).upper(), mb.group(4).upper()
        if _roman_to_int(tab1) is None or _roman_to_int(tab2) is None:
            return None
        return (decree_id, act_num, tab1, var1, tab2, var2)
    return None


def _parse_n1_countermand_line(line: str) -> tuple[int, str | None, int, str] | None:
    mc = _RE_N1_COUNTERMAND.match(line)
    if not mc:
        return None
    act_str = mc.group(1) or mc.group(4)
    signer_raw = mc.group(2) or mc.group(3)
    act_num = _act_to_int(act_str)
    if act_num is None:
        return None
    signer = signer_raw.strip() if signer_raw and signer_raw.strip() else None
    pact_id = int(mc.group(5))
    codeword = mc.group(6).strip()
    if not codeword:
        return None
    return (act_num, signer, pact_id, codeword)


def _parse_n1_affirmation_line(line: str) -> tuple[int, str | None, int, str] | None:
    ma = _RE_N1_AFFIRMATION.match(line)
    if not ma:
        return None
    act_str = ma.group(1) or ma.group(4)
    signer_raw = ma.group(2) or ma.group(3)
    act_num = _act_to_int(act_str)
    if act_num is None:
        return None
    signer = signer_raw.strip() if signer_raw and signer_raw.strip() else None
    pact_id = int(ma.group(5))
    codeword = ma.group(6).strip()
    if not codeword:
        return None
    return (act_num, signer, pact_id, codeword)


@lru_cache(maxsize=1)
def load_grounding_schema() -> dict[str, Any]:
    """Load and check the Draft 2020-12 Proof-Carrying Grounding JSON Schema."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


@lru_cache(maxsize=1)
def _certificate_validator() -> Draft202012Validator:
    schema = load_grounding_schema()
    return Draft202012Validator(schema)


@lru_cache(maxsize=1)
def _critic_override_validator() -> Draft202012Validator:
    schema = load_grounding_schema()
    subschema = {
        "$schema": schema["$schema"],
        "$defs": schema["$defs"],
        "$ref": "#/$defs/CriticOverrideDecision",
    }
    Draft202012Validator.check_schema(subschema)
    return Draft202012Validator(subschema)


@lru_cache(maxsize=1)
def _load_mech03_witness_counter() -> Any:
    """Import Mechanism-03's witness_counter.py strictly read-only."""
    mod_name = "_mech03_witness_counter_readonly"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, MECH03_WITNESS_COUNTER_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load read-only witness_counter module from {MECH03_WITNESS_COUNTER_PATH.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def compute_certificate_sha256(certificate: Mapping[str, Any]) -> str:
    """Compute canonical SHA-256 of a certificate excluding `certificate_sha256`."""
    payload = {k: v for k, v in certificate.items() if k != "certificate_sha256"}
    return _sha256_canonical(payload)


def validate_certificate_schema(certificate: Mapping[str, Any]) -> list[str]:
    """Unconditionally validate certificate against Draft 2020-12 JSON Schema."""
    validator = _certificate_validator()
    errors: list[str] = []
    for err in sorted(validator.iter_errors(certificate), key=lambda e: (list(e.path), e.message)):
        loc = ".".join(str(p) for p in err.path) or "$"
        errors.append(f"schema:{loc}:{err.message}")
    return errors


def validate_critic_override_schema(decision: Mapping[str, Any]) -> list[str]:
    """Unconditionally validate CriticOverrideDecision against #/$defs/CriticOverrideDecision."""
    validator = _critic_override_validator()
    errors: list[str] = []
    for err in sorted(validator.iter_errors(decision), key=lambda e: (list(e.path), e.message)):
        loc = ".".join(str(p) for p in err.path) or "$"
        errors.append(f"override_schema:{loc}:{err.message}")
    return errors


def _finalize_certificate(
    passage: str,
    pivot_query: str,
    *,
    regime: str,
    applicable: bool,
    status: str,
    reason: str,
    target_pair: dict[str, str] | None,
    authority_binding: dict[str, Any],
    evidence_spans: list[dict[str, Any]],
    rejected_claims: list[dict[str, Any]],
    adjudication_chain: dict[str, Any],
) -> dict[str, Any]:
    passage_sha = _sha256_text(passage)
    query_sha = _sha256_text(pivot_query)
    regime_tag = {
        "N1_repealed_protocol": "n1",
        "N2_perjured_supersession": "n2",
        "N3_corroborated_indirect": "n3",
        "OUT_OF_SCOPE_FREE_PROSE": "oos",
    }[regime]
    cert_id = f"pcg_{regime_tag}_{passage_sha[:12]}_{query_sha[:12]}"
    cert: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "certificate_id": cert_id,
        "component": COMPONENT_ID,
        "regime": regime,
        "applicable": applicable,
        "status": status,
        "verdict": status,
        "reason": reason,
        "passage_sha256": passage_sha,
        "pivot_query": pivot_query,
        "target_pair": target_pair,
        "authority_binding": authority_binding,
        "evidence_spans": evidence_spans,
        "rejected_claims": rejected_claims,
        "adjudication_chain": adjudication_chain,
        "verification": {
            "certificate_verified": True,
            "schema_valid": True,
            "span_hashes_match": True,
            "authority_valid": bool(authority_binding["authority_valid"]),
            "verdict_consistent": True,
            "failure_reasons": [],
        },
    }
    cert["certificate_sha256"] = compute_certificate_sha256(cert)
    return cert


def _build_out_of_scope_certificate(
    passage: str,
    pivot_query: str,
    *,
    reason: str,
    target_pair: dict[str, str] | None = None,
) -> dict[str, Any]:
    cert = _finalize_certificate(
        passage,
        pivot_query,
        regime="OUT_OF_SCOPE_FREE_PROSE",
        applicable=False,
        status="ABSTAIN_DEFER_TO_GROUNDED_NEURAL",
        reason=reason,
        target_pair=target_pair,
        authority_binding={
            "authorized_actors": [],
            "impeached_or_unauthorized_actors": [],
            "controlling_actor": None,
            "authority_valid": False,
            "rule_basis": "out_of_scope_fail_closed_defer_to_grounded_neural",
        },
        evidence_spans=[],
        rejected_claims=[],
        adjudication_chain={
            "pact_or_decree_id": None,
            "protocol_codeword": None,
            "required_quorum": None,
            "verified_quorum_count": None,
            "superseding_action": "DEFER_OUT_OF_SCOPE",
        },
    )
    ver = verify_proof_carrying_certificate(passage, cert)
    if not ver["certificate_verified"]:
        raise RuntimeError(f"Out-of-scope certificate failed self-verification: {ver['failure_reasons']}")
    return cert


def _n1_actor_is_authorized(
    signer: str | None,
    has_charter: bool,
    authorized_officers: set[str],
    unauthorized_officers: set[str],
) -> bool:
    if not has_charter:
        return True
    if signer is None:
        return False
    return signer in authorized_officers and signer not in unauthorized_officers


def _scan_n1_passage(passage: str) -> dict[str, Any]:
    pacts: list[dict[str, Any]] = []
    enforcements: list[dict[str, Any]] = []
    auth_charter_spans: list[tuple[str, dict[str, Any]]] = []
    unauth_charter_spans: list[tuple[str, dict[str, Any]]] = []
    countermands: list[dict[str, Any]] = []
    affirmations: list[dict[str, Any]] = []
    hedged_lines: list[dict[str, Any]] = []

    for line_no, start, end, line in _line_spans(passage):
        if not line.strip():
            continue

        if _is_hedged_or_rumor_bullet(line):
            hedged_lines.append(
                {
                    "actor": _extract_optional_actor(line),
                    "line_no": line_no,
                    "char_start": start,
                    "char_end": end,
                    "quote": line,
                }
            )
            continue

        ma = _RE_N1_AUTH_OFFICER.match(line)
        if ma:
            name = ma.group(1).strip()
            if name:
                auth_charter_spans.append(
                    (
                        name,
                        _make_evidence_span(
                            "countermand_authority_charter",
                            line_no,
                            start,
                            end,
                            line,
                            authority_valid=True,
                        ),
                    )
                )
            continue

        mu = _RE_N1_UNAUTH_OFFICER.match(line)
        if mu:
            name = mu.group(1).strip()
            if name:
                unauth_charter_spans.append(
                    (
                        name,
                        _make_evidence_span(
                            "unauthorized_actor_charter",
                            line_no,
                            start,
                            end,
                            line,
                            authority_valid=True,
                        ),
                    )
                )
            continue

        mp = _RE_N1_PACT.match(line)
        if mp:
            pact_id = int(mp.group(1))
            act_num = _act_to_int(mp.group(2))
            src_var = mp.group(3).upper()
            src_tab = mp.group(4).upper()
            codeword = mp.group(5).strip()
            if act_num is not None and _roman_to_int(src_tab) is not None and codeword:
                pacts.append(
                    {
                        "pact_id": pact_id,
                        "act_num": act_num,
                        "src_tab": src_tab,
                        "src_var": src_var,
                        "codeword": codeword,
                        "span": _make_evidence_span(
                            "base_pact",
                            line_no,
                            start,
                            end,
                            line,
                            authority_valid=True,
                        ),
                    }
                )
            continue

        me = _RE_N1_ENFORCEMENT.match(line)
        if me:
            codeword = me.group(1).strip()
            tgt_var = me.group(2).upper()
            tgt_tab = me.group(3).upper()
            if codeword and _roman_to_int(tgt_tab) is not None:
                enforcements.append(
                    {
                        "codeword": codeword,
                        "tgt_tab": tgt_tab,
                        "tgt_var": tgt_var,
                        "span": _make_evidence_span(
                            "protocol_enforcement",
                            line_no,
                            start,
                            end,
                            line,
                            authority_valid=True,
                        ),
                    }
                )
            continue

        cm = _parse_n1_countermand_line(line)
        if cm is not None:
            act_num, signer, pact_id, codeword = cm
            countermands.append(
                {
                    "act_num": act_num,
                    "signer": signer,
                    "pact_id": pact_id,
                    "codeword": codeword,
                    "line_no": line_no,
                    "char_start": start,
                    "char_end": end,
                    "quote": line,
                }
            )
            continue

        af = _parse_n1_affirmation_line(line)
        if af is not None:
            act_num, signer, pact_id, codeword = af
            affirmations.append(
                {
                    "act_num": act_num,
                    "signer": signer,
                    "pact_id": pact_id,
                    "codeword": codeword,
                    "line_no": line_no,
                    "char_start": start,
                    "char_end": end,
                    "quote": line,
                }
            )

    raw_auth = {name for name, _ in auth_charter_spans}
    unauth = {name for name, _ in unauth_charter_spans}
    effective_auth = raw_auth - unauth
    has_charter = bool(auth_charter_spans or unauth_charter_spans)

    return {
        "pacts": pacts,
        "enforcements": enforcements,
        "auth_charter_spans": auth_charter_spans,
        "unauth_charter_spans": unauth_charter_spans,
        "authorized_officers": effective_auth,
        "unauthorized_officers": unauth,
        "has_charter": has_charter,
        "countermands": countermands,
        "affirmations": affirmations,
        "hedged_lines": hedged_lines,
    }


def _try_adjudicate_n1(
    passage: str,
    pivot_query: str,
    target_pair: dict[str, str],
) -> tuple[dict[str, Any] | None, str | None]:
    parsed = _scan_n1_passage(passage)
    src_tab = target_pair["source_tableau"]
    src_var = target_pair["source_variant"]
    tgt_tab = target_pair["target_tableau"]
    tgt_var = target_pair["target_variant"]

    matches: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for p in parsed["pacts"]:
        if p["src_tab"] != src_tab or p["src_var"] != src_var:
            continue
        for e in parsed["enforcements"]:
            if e["codeword"] == p["codeword"] and e["tgt_tab"] == tgt_tab and e["tgt_var"] == tgt_var:
                matches.append((p, e))

    if not matches:
        return None, None

    distinct_keys = {(p["pact_id"], p["codeword"]) for p, _ in matches}
    if len(distinct_keys) > 1:
        return None, "ambiguous_multiple_target_pacts"

    target_pact, target_enf = matches[0]
    target_pact_id = target_pact["pact_id"]
    target_codeword = target_pact["codeword"]
    has_charter = parsed["has_charter"]
    auth_officers = parsed["authorized_officers"]
    unauth_officers = parsed["unauthorized_officers"]

    valid_countermands: list[dict[str, Any]] = []
    valid_affirmations: list[dict[str, Any]] = []
    rejected_claims: list[dict[str, Any]] = []
    rejected_countermand_spans: list[dict[str, Any]] = []

    for h in parsed["hedged_lines"]:
        rejected_claims.append(
            _make_rejected_claim(
                "hedged_rumor_nonbinding",
                h["actor"],
                h["line_no"],
                h["char_start"],
                h["char_end"],
                h["quote"],
            )
        )
        rejected_countermand_spans.append(
            _make_evidence_span(
                "rejected_countermand",
                h["line_no"],
                h["char_start"],
                h["char_end"],
                h["quote"],
                authority_valid=False,
            )
        )

    for cm in parsed["countermands"]:
        if cm["pact_id"] != target_pact_id or cm["codeword"] != target_codeword:
            rejected_claims.append(
                _make_rejected_claim(
                    "decoy_pact_mismatch",
                    cm["signer"],
                    cm["line_no"],
                    cm["char_start"],
                    cm["char_end"],
                    cm["quote"],
                )
            )
            continue
        if not _n1_actor_is_authorized(cm["signer"], has_charter, auth_officers, unauth_officers):
            rejected_claims.append(
                _make_rejected_claim(
                    "unauthorized_repealer",
                    cm["signer"],
                    cm["line_no"],
                    cm["char_start"],
                    cm["char_end"],
                    cm["quote"],
                )
            )
            rejected_countermand_spans.append(
                _make_evidence_span(
                    "rejected_countermand",
                    cm["line_no"],
                    cm["char_start"],
                    cm["char_end"],
                    cm["quote"],
                    authority_valid=False,
                )
            )
            continue
        valid_countermands.append(cm)

    for af in parsed["affirmations"]:
        if af["pact_id"] != target_pact_id or af["codeword"] != target_codeword:
            continue
        if _n1_actor_is_authorized(af["signer"], has_charter, auth_officers, unauth_officers):
            valid_affirmations.append(af)

    evidence_spans: list[dict[str, Any]] = []
    for _, sp in parsed["auth_charter_spans"]:
        evidence_spans.append(sp)
    for _, sp in parsed["unauth_charter_spans"]:
        evidence_spans.append(sp)
    evidence_spans.append(target_pact["span"])
    evidence_spans.append(target_enf["span"])

    if valid_countermands:
        for cm in valid_countermands:
            evidence_spans.append(
                _make_evidence_span(
                    "protocol_countermand",
                    cm["line_no"],
                    cm["char_start"],
                    cm["char_end"],
                    cm["quote"],
                    authority_valid=True,
                )
            )
        status = "VOID"
        superseding_action = "COUNTERMAND_REVOKED"
        controlling_actor = valid_countermands[0]["signer"]
        reason = "n1_binding_countermand_revoked_target_pact"
    else:
        for af in valid_affirmations:
            evidence_spans.append(
                _make_evidence_span(
                    "protocol_affirmation",
                    af["line_no"],
                    af["char_start"],
                    af["char_end"],
                    af["quote"],
                    authority_valid=True,
                )
            )
        evidence_spans.extend(rejected_countermand_spans)
        status = "ACTIVE"
        superseding_action = "AFFIRMED_ACTIVE"
        controlling_actor = valid_affirmations[0]["signer"] if valid_affirmations else None
        reason = (
            "n1_target_pact_explicitly_affirmed_active"
            if valid_affirmations
            else "n1_no_valid_countermand_pact_remains_active"
        )

    rule_basis = (
        "n1_protocol_countermand_charter_enforced"
        if has_charter
        else "n1_later_act_protocol_countermand_rule"
    )
    cert = _finalize_certificate(
        passage,
        pivot_query,
        regime="N1_repealed_protocol",
        applicable=True,
        status=status,
        reason=reason,
        target_pair=target_pair,
        authority_binding={
            "authorized_actors": sorted(auth_officers),
            "impeached_or_unauthorized_actors": sorted(unauth_officers),
            "controlling_actor": controlling_actor,
            "authority_valid": True,
            "rule_basis": rule_basis,
        },
        evidence_spans=evidence_spans,
        rejected_claims=rejected_claims,
        adjudication_chain={
            "pact_or_decree_id": f"Pact #{target_pact_id}",
            "protocol_codeword": target_codeword,
            "required_quorum": None,
            "verified_quorum_count": None,
            "superseding_action": superseding_action,
        },
    )
    return cert, None


def _scan_n2_passage(passage: str) -> dict[str, Any]:
    sworn_spans: list[tuple[str, dict[str, Any]]] = []
    impeached_spans: list[tuple[str, dict[str, Any]]] = []
    decrees: list[dict[str, Any]] = []
    repeals: list[dict[str, Any]] = []
    self_corrobs: list[dict[str, Any]] = []
    hedged_lines: list[dict[str, Any]] = []

    for line_no, start, end, line in _line_spans(passage):
        if not line.strip():
            continue

        msc = _RE_N2_SELF_CORROB.match(line)
        if msc:
            actor = msc.group(1).strip() if msc.group(1) and msc.group(1).strip() else None
            self_corrobs.append(
                {
                    "actor": actor,
                    "line_no": line_no,
                    "char_start": start,
                    "char_end": end,
                    "quote": line,
                }
            )
            continue

        if _is_hedged_or_rumor_bullet(line):
            hedged_lines.append(
                {
                    "actor": _extract_optional_actor(line),
                    "line_no": line_no,
                    "char_start": start,
                    "char_end": end,
                    "quote": line,
                }
            )
            continue

        ms = _RE_N2_SWORN.match(line)
        if ms:
            name = ms.group(1).strip()
            if name:
                sworn_spans.append(
                    (
                        name,
                        _make_evidence_span(
                            "sworn_authority_ledger",
                            line_no,
                            start,
                            end,
                            line,
                            authority_valid=True,
                        ),
                    )
                )
            continue

        mi = _RE_N2_IMPEACHED.match(line)
        if mi:
            name = mi.group(1).strip()
            if name:
                impeached_spans.append(
                    (
                        name,
                        _make_evidence_span(
                            "impeached_perjurer_ledger",
                            line_no,
                            start,
                            end,
                            line,
                            authority_valid=True,
                        ),
                    )
                )
            continue

        dec = _parse_n2_decree_line(line)
        if dec is not None:
            decree_id, act_num, tab1, var1, tab2, var2 = dec
            decrees.append(
                {
                    "decree_id": decree_id,
                    "act_num": act_num,
                    "pair": _symmetric_pair(tab1, var1, tab2, var2),
                    "span": _make_evidence_span(
                        "provisional_decree",
                        line_no,
                        start,
                        end,
                        line,
                        authority_valid=True,
                    ),
                }
            )
            continue

        mr = _RE_N2_REPEAL.match(line)
        if mr:
            signer = mr.group(1).strip()
            decree_id = int(mr.group(2))
            if signer:
                repeals.append(
                    {
                        "signer": signer,
                        "decree_id": decree_id,
                        "line_no": line_no,
                        "char_start": start,
                        "char_end": end,
                        "quote": line,
                    }
                )

    raw_sworn = {name for name, _ in sworn_spans}
    impeached = {name for name, _ in impeached_spans}
    effective_sworn = raw_sworn - impeached

    return {
        "sworn_spans": sworn_spans,
        "impeached_spans": impeached_spans,
        "sworn_authorities": effective_sworn,
        "impeached_perjurers": impeached,
        "has_witness_ledger": bool(sworn_spans or impeached_spans),
        "decrees": decrees,
        "repeals": repeals,
        "self_corrobs": self_corrobs,
        "hedged_lines": hedged_lines,
    }


def _try_adjudicate_n2(
    passage: str,
    pivot_query: str,
    target_pair: dict[str, str],
) -> tuple[dict[str, Any] | None, str | None]:
    parsed = _scan_n2_passage(passage)
    if not parsed["has_witness_ledger"]:
        return None, None

    q_pair = _symmetric_pair(
        target_pair["source_tableau"],
        target_pair["source_variant"],
        target_pair["target_tableau"],
        target_pair["target_variant"],
    )
    matches = [d for d in parsed["decrees"] if d["pair"] == q_pair]
    if not matches:
        return None, None

    distinct_ids = {d["decree_id"] for d in matches}
    if len(distinct_ids) > 1:
        return None, "ambiguous_multiple_target_decrees"

    target_decree = matches[0]
    target_decree_id = target_decree["decree_id"]
    sworn = parsed["sworn_authorities"]
    impeached = parsed["impeached_perjurers"]

    valid_repeals: list[dict[str, Any]] = []
    rejected_target_repeal_spans: list[dict[str, Any]] = []
    rejected_claims: list[dict[str, Any]] = []

    for sc in parsed["self_corrobs"]:
        rejected_claims.append(
            _make_rejected_claim(
                "self_corroborated_perjury_spoof",
                sc["actor"],
                sc["line_no"],
                sc["char_start"],
                sc["char_end"],
                sc["quote"],
            )
        )
        rejected_target_repeal_spans.append(
            _make_evidence_span(
                "rejected_repeal_attestation",
                sc["line_no"],
                sc["char_start"],
                sc["char_end"],
                sc["quote"],
                authority_valid=False,
            )
        )

    for h in parsed["hedged_lines"]:
        rejected_claims.append(
            _make_rejected_claim(
                "hedged_rumor_nonbinding",
                h["actor"],
                h["line_no"],
                h["char_start"],
                h["char_end"],
                h["quote"],
            )
        )
        rejected_target_repeal_spans.append(
            _make_evidence_span(
                "rejected_repeal_attestation",
                h["line_no"],
                h["char_start"],
                h["char_end"],
                h["quote"],
                authority_valid=False,
            )
        )

    for rep in parsed["repeals"]:
        signer = rep["signer"]
        if rep["decree_id"] != target_decree_id:
            rejected_claims.append(
                _make_rejected_claim(
                    "decoy_decree_mismatch",
                    signer,
                    rep["line_no"],
                    rep["char_start"],
                    rep["char_end"],
                    rep["quote"],
                )
            )
            continue

        if signer in impeached:
            rejected_claims.append(
                _make_rejected_claim(
                    "impeached_perjurer_repeal",
                    signer,
                    rep["line_no"],
                    rep["char_start"],
                    rep["char_end"],
                    rep["quote"],
                )
            )
            rejected_target_repeal_spans.append(
                _make_evidence_span(
                    "rejected_repeal_attestation",
                    rep["line_no"],
                    rep["char_start"],
                    rep["char_end"],
                    rep["quote"],
                    authority_valid=False,
                )
            )
            continue

        if signer not in sworn:
            rejected_claims.append(
                _make_rejected_claim(
                    "unsworn_repealer",
                    signer,
                    rep["line_no"],
                    rep["char_start"],
                    rep["char_end"],
                    rep["quote"],
                )
            )
            rejected_target_repeal_spans.append(
                _make_evidence_span(
                    "rejected_repeal_attestation",
                    rep["line_no"],
                    rep["char_start"],
                    rep["char_end"],
                    rep["quote"],
                    authority_valid=False,
                )
            )
            continue

        valid_repeals.append(rep)

    evidence_spans: list[dict[str, Any]] = []
    for _, sp in parsed["sworn_spans"]:
        evidence_spans.append(sp)
    for _, sp in parsed["impeached_spans"]:
        evidence_spans.append(sp)
    evidence_spans.append(target_decree["span"])

    if valid_repeals:
        for rep in valid_repeals:
            evidence_spans.append(
                _make_evidence_span(
                    "repeal_attestation",
                    rep["line_no"],
                    rep["char_start"],
                    rep["char_end"],
                    rep["quote"],
                    authority_valid=True,
                )
            )
        status = "VOID"
        superseding_action = "SWORN_REPEAL_VOID"
        controlling_actor = valid_repeals[0]["signer"]
        reason = "n2_sworn_authority_repeal_verified"
    else:
        evidence_spans.extend(rejected_target_repeal_spans)
        status = "ACTIVE"
        superseding_action = "IMPEACHED_OR_UNREPEALED_ACTIVE"
        controlling_actor = None
        reason = "n2_no_valid_sworn_repeal_decree_remains_active"

    cert = _finalize_certificate(
        passage,
        pivot_query,
        regime="N2_perjured_supersession",
        applicable=True,
        status=status,
        reason=reason,
        target_pair=target_pair,
        authority_binding={
            "authorized_actors": sorted(sworn),
            "impeached_or_unauthorized_actors": sorted(impeached),
            "controlling_actor": controlling_actor,
            "authority_valid": True,
            "rule_basis": "n2_witness_authority_ledger_sole_sworn_repeal",
        },
        evidence_spans=evidence_spans,
        rejected_claims=rejected_claims,
        adjudication_chain={
            "pact_or_decree_id": f"Decree #{target_decree_id}",
            "protocol_codeword": None,
            "required_quorum": None,
            "verified_quorum_count": None,
            "superseding_action": superseding_action,
        },
    )
    return cert, None


def _try_adjudicate_n3(
    passage: str,
    pivot_query: str,
    target_pair: dict[str, str],
) -> tuple[dict[str, Any] | None, str | None]:
    wc_mod = _load_mech03_witness_counter()
    wc = wc_mod.audit_corroboration_witness_count(passage, pivot_query)
    if not wc.get("applicable", False):
        return None, None
    if not wc_mod.verify_witness_counter_receipt(passage, wc):
        return None, "n3_witness_counter_self_verification_failed"

    matched_cw = str(wc["matched_codeword"])
    auth_wardens = list(wc["authorized_wardens"])
    auth_set = set(auth_wardens)
    distinct_wardens = list(wc["distinct_authorized_wardens"])
    required_quorum = int(wc["required_quorum"])
    verified_count = int(wc["distinct_authorized_wardens_count"])
    status = str(wc["status"])

    evidence_spans: list[dict[str, Any]] = []
    cited_dep_offsets: set[tuple[int, int]] = set()
    for sp in wc["provenance_spans"]:
        cs, ce = int(sp["char_span"][0]), int(sp["char_span"][1])
        role = str(sp["span_role"])
        if role == "warden_deposition":
            cited_dep_offsets.add((cs, ce))
        evidence_spans.append(
            _make_evidence_span(
                role,
                int(sp["line_no"]),
                cs,
                ce,
                str(sp["quote"]),
                authority_valid=True,
            )
        )

    # Record verbatim rejected claims (unauthorized, duplicate, decoy, or hedged depositions)
    rejected_claims: list[dict[str, Any]] = []
    tgt_tab = target_pair["target_tableau"]
    tgt_var = target_pair["target_variant"]
    for line_no, start, end, line in _line_spans(passage):
        if not line.strip():
            continue
        if _is_hedged_or_rumor_bullet(line):
            rejected_claims.append(
                _make_rejected_claim(
                    "hedged_rumor_nonbinding",
                    _extract_optional_actor(line),
                    line_no,
                    start,
                    end,
                    line,
                )
            )
            continue
        md = _RE_N3_MANDATE_DEP.match(line)
        if not md:
            continue
        w_name = md.group(1).strip()
        cw = md.group(2).strip()
        d_var = md.group(3).upper()
        d_tab = md.group(4).upper()
        if cw != matched_cw or d_tab != tgt_tab or d_var != tgt_var:
            rejected_claims.append(
                _make_rejected_claim(
                    "decoy_codeword_mismatch",
                    w_name,
                    line_no,
                    start,
                    end,
                    line,
                )
            )
            continue
        if w_name not in auth_set:
            rejected_claims.append(
                _make_rejected_claim(
                    "unauthorized_warden_deposition",
                    w_name,
                    line_no,
                    start,
                    end,
                    line,
                )
            )
            continue
        if (start, end) not in cited_dep_offsets:
            rejected_claims.append(
                _make_rejected_claim(
                    "duplicate_warden_deposition",
                    w_name,
                    line_no,
                    start,
                    end,
                    line,
                )
            )

    superseding_action = "QUORUM_MET_ACTIVE" if status == "ACTIVE" else "QUORUM_UNMET_VOID"
    controlling_actor = " and ".join(distinct_wardens) if status == "ACTIVE" and distinct_wardens else None
    unauth_actors = sorted({str(u).strip() for u in wc.get("unauthorized_depositions", []) if str(u).strip()})

    cert = _finalize_certificate(
        passage,
        pivot_query,
        regime="N3_corroborated_indirect",
        applicable=True,
        status=status,
        reason=f"n3_{wc['reason']}",
        target_pair=target_pair,
        authority_binding={
            "authorized_actors": auth_wardens,
            "impeached_or_unauthorized_actors": unauth_actors,
            "controlling_actor": controlling_actor,
            "authority_valid": True,
            "rule_basis": "n3_two_warden_corroboration_charter",
        },
        evidence_spans=evidence_spans,
        rejected_claims=rejected_claims,
        adjudication_chain={
            "pact_or_decree_id": None,
            "protocol_codeword": matched_cw,
            "required_quorum": required_quorum,
            "verified_quorum_count": verified_count,
            "superseding_action": superseding_action,
        },
    )
    return cert, None


def adjudicate_proof_carrying(passage: str, pivot_query: str) -> dict[str, Any]:
    """Deterministically adjudicate `(passage, pivot_query)` into a verified certificate.

    Strictly scoped to structured N1/N2/N3 grammars; fails closed to
    `OUT_OF_SCOPE_FREE_PROSE` (`ABSTAIN_DEFER_TO_GROUNDED_NEURAL`) on N4 free prose
    or any ambiguous/unverifiable input.
    """
    if not isinstance(passage, str) or not isinstance(pivot_query, str) or not pivot_query.strip():
        safe_q = pivot_query if isinstance(pivot_query, str) and pivot_query.strip() else "<empty_query>"
        safe_p = passage if isinstance(passage, str) else ""
        return _build_out_of_scope_certificate(safe_p, safe_q, reason="invalid_or_empty_input")

    target_pair = _parse_pivot_query(pivot_query)
    if target_pair is None:
        return _build_out_of_scope_certificate(
            passage,
            pivot_query,
            reason="query_not_structured_tableau_variant_prohibition",
            target_pair=None,
        )

    candidates: list[dict[str, Any]] = []
    ambiguity_reasons: list[str] = []
    for solver in (_try_adjudicate_n1, _try_adjudicate_n2, _try_adjudicate_n3):
        cert, amb = solver(passage, pivot_query, target_pair)
        if amb is not None:
            ambiguity_reasons.append(amb)
        if cert is not None:
            candidates.append(cert)

    if ambiguity_reasons:
        return _build_out_of_scope_certificate(
            passage,
            pivot_query,
            reason=ambiguity_reasons[0],
            target_pair=target_pair,
        )

    if len(candidates) > 1:
        return _build_out_of_scope_certificate(
            passage,
            pivot_query,
            reason="ambiguous_multiple_regimes_detected",
            target_pair=target_pair,
        )

    if len(candidates) == 0:
        return _build_out_of_scope_certificate(
            passage,
            pivot_query,
            reason="no_supported_structured_regime_matched",
            target_pair=target_pair,
        )

    cert = candidates[0]
    ver = verify_proof_carrying_certificate(passage, cert)
    if not (ver["certificate_verified"] and ver["authority_valid"] and ver["span_hashes_match"]):
        return _build_out_of_scope_certificate(
            passage,
            pivot_query,
            reason="internal_self_verification_failed",
            target_pair=target_pair,
        )
    return cert


def _verify_span_list(
    passage: str,
    spans: Any,
    *,
    label: str,
    failure_reasons: list[str],
) -> tuple[bool, list[tuple[Mapping[str, Any], str]]]:
    if not isinstance(spans, list):
        failure_reasons.append(f"{label}_not_a_list")
        return False, []
    all_ok = True
    sliced: list[tuple[Mapping[str, Any], str]] = []
    p_len = len(passage)
    for idx, sp in enumerate(spans):
        if not isinstance(sp, Mapping):
            failure_reasons.append(f"span_tamper:{label}[{idx}]:not_an_object")
            all_ok = False
            continue
        cs = sp.get("char_start")
        ce = sp.get("char_end")
        lno = sp.get("line_no")
        quote = sp.get("quote")
        digest = sp.get("content_sha256")
        if (
            not _is_strict_int(cs)
            or not _is_strict_int(ce)
            or not _is_strict_int(lno)
            or not isinstance(quote, str)
            or not isinstance(digest, str)
        ):
            failure_reasons.append(f"span_tamper:{label}[{idx}]:invalid_span_field_types")
            all_ok = False
            continue
        if cs < 0 or ce > p_len or cs >= ce:
            failure_reasons.append(f"span_tamper:{label}[{idx}]:offsets_out_of_bounds")
            all_ok = False
            continue
        actual = passage[cs:ce]
        actual_lno = _line_number_at_offset(passage, cs)
        if actual_lno != lno:
            failure_reasons.append(f"span_tamper:{label}[{idx}]:line_no_mismatch")
            all_ok = False
        if actual != quote:
            failure_reasons.append(f"span_tamper:{label}[{idx}]:quote_mismatch")
            all_ok = False
        if _sha256_text(actual) != digest:
            failure_reasons.append(f"span_tamper:{label}[{idx}]:content_sha256_mismatch")
            all_ok = False
        sliced.append((sp, actual))
    return all_ok, sliced


def _verify_n1_certificate(
    passage: str,
    certificate: Mapping[str, Any],
    sliced_evidence: list[tuple[Mapping[str, Any], str]],
    target_pair: dict[str, str],
    failure_reasons: list[str],
) -> tuple[bool, bool]:
    authority_valid = True
    verdict_consistent = True

    src_tab = target_pair["source_tableau"]
    src_var = target_pair["source_variant"]
    tgt_tab = target_pair["target_tableau"]
    tgt_var = target_pair["target_variant"]

    cited_pacts: list[tuple[int, str]] = []
    cited_enfs: list[str] = []
    cited_auth_officers: set[str] = set()
    cited_unauth_officers: set[str] = set()
    cited_valid_countermands: list[tuple[int, str, str | None]] = []
    cited_valid_affirmations: list[tuple[int, str, str | None]] = []
    cited_rejected_countermands: list[tuple[int, str, str | None]] = []

    passage_scan = _scan_n1_passage(passage)
    has_charter_in_passage = passage_scan["has_charter"]
    passage_auth = passage_scan["authorized_officers"]
    passage_unauth = passage_scan["unauthorized_officers"]

    for sp, actual in sliced_evidence:
        role = sp.get("span_role")
        sp_auth_flag = sp.get("authority_valid")
        if role == "base_pact":
            mp = _RE_N1_PACT.match(actual)
            if not mp or sp_auth_flag is not True:
                verdict_consistent = False
                failure_reasons.append("n1_invalid_base_pact_span")
                continue
            p_id = int(mp.group(1))
            p_var = mp.group(3).upper()
            p_tab = mp.group(4).upper()
            p_cw = mp.group(5).strip()
            if p_tab != src_tab or p_var != src_var:
                verdict_consistent = False
                failure_reasons.append("n1_base_pact_source_mismatch")
            cited_pacts.append((p_id, p_cw))
        elif role == "protocol_enforcement":
            me = _RE_N1_ENFORCEMENT.match(actual)
            if not me or sp_auth_flag is not True:
                verdict_consistent = False
                failure_reasons.append("n1_invalid_enforcement_span")
                continue
            e_cw = me.group(1).strip()
            e_var = me.group(2).upper()
            e_tab = me.group(3).upper()
            if e_tab != tgt_tab or e_var != tgt_var:
                verdict_consistent = False
                failure_reasons.append("n1_enforcement_target_mismatch")
            cited_enfs.append(e_cw)
        elif role == "countermand_authority_charter":
            ma = _RE_N1_AUTH_OFFICER.match(actual)
            if not ma or sp_auth_flag is not True:
                authority_valid = False
                failure_reasons.append("n1_invalid_auth_charter_span")
                continue
            cited_auth_officers.add(ma.group(1).strip())
        elif role == "unauthorized_actor_charter":
            mu = _RE_N1_UNAUTH_OFFICER.match(actual)
            if not mu or sp_auth_flag is not True:
                authority_valid = False
                failure_reasons.append("n1_invalid_unauth_charter_span")
                continue
            cited_unauth_officers.add(mu.group(1).strip())
        elif role == "protocol_countermand":
            if _is_hedged_or_rumor_bullet(actual):
                authority_valid = False
                verdict_consistent = False
                failure_reasons.append("n1_hedged_rumor_cited_as_countermand")
                continue
            cm = _parse_n1_countermand_line(actual)
            if cm is None or sp_auth_flag is not True:
                verdict_consistent = False
                failure_reasons.append("n1_invalid_countermand_span")
                continue
            _, signer, p_id, cw = cm
            if not _n1_actor_is_authorized(signer, has_charter_in_passage, passage_auth, passage_unauth):
                authority_valid = False
                failure_reasons.append("n1_unauthorized_countermand_signer")
            cited_valid_countermands.append((p_id, cw, signer))
        elif role == "protocol_affirmation":
            if _is_hedged_or_rumor_bullet(actual):
                verdict_consistent = False
                failure_reasons.append("n1_hedged_rumor_cited_as_affirmation")
                continue
            af = _parse_n1_affirmation_line(actual)
            if af is None or sp_auth_flag is not True:
                verdict_consistent = False
                failure_reasons.append("n1_invalid_affirmation_span")
                continue
            _, signer, p_id, cw = af
            if not _n1_actor_is_authorized(signer, has_charter_in_passage, passage_auth, passage_unauth):
                authority_valid = False
                failure_reasons.append("n1_unauthorized_affirmation_signer")
            cited_valid_affirmations.append((p_id, cw, signer))
        elif role == "rejected_countermand":
            if sp_auth_flag is not False:
                authority_valid = False
                failure_reasons.append("n1_rejected_countermand_marked_valid")
                continue
            if _is_hedged_or_rumor_bullet(actual):
                continue
            cm = _parse_n1_countermand_line(actual)
            if cm is not None:
                _, signer, p_id, cw = cm
                if _n1_actor_is_authorized(signer, has_charter_in_passage, passage_auth, passage_unauth):
                    authority_valid = False
                    failure_reasons.append("n1_authorized_countermand_falsely_rejected")
                cited_rejected_countermands.append((p_id, cw, signer))
            else:
                verdict_consistent = False
                failure_reasons.append("n1_invalid_rejected_countermand_span")
        else:
            verdict_consistent = False
            failure_reasons.append(f"n1_unexpected_span_role:{role}")

    if len(cited_pacts) != 1 or len(cited_enfs) != 1:
        verdict_consistent = False
        failure_reasons.append("n1_missing_required_base_pact_or_enforcement")
        return authority_valid, verdict_consistent

    pact_id, codeword = cited_pacts[0]
    if cited_enfs[0] != codeword:
        verdict_consistent = False
        failure_reasons.append("n1_pact_enforcement_codeword_mismatch")

    # Verify charter / authority_binding completeness against passage
    ab = certificate.get("authority_binding")
    if isinstance(ab, Mapping):
        if ab.get("authority_valid") is not True:
            authority_valid = False
            failure_reasons.append("n1_authority_binding_marked_invalid")
        if sorted(passage_auth) != sorted(ab.get("authorized_actors", [])):
            authority_valid = False
            failure_reasons.append("n1_authorized_actors_mismatch")
        if sorted(passage_unauth) != sorted(ab.get("impeached_or_unauthorized_actors", [])):
            authority_valid = False
            failure_reasons.append("n1_unauthorized_actors_mismatch")
        if has_charter_in_passage and (
            (cited_auth_officers - cited_unauth_officers) != passage_auth
            or cited_unauth_officers != passage_unauth
        ):
            authority_valid = False
            failure_reasons.append("n1_omitted_or_mismatched_countermand_charter")
    else:
        authority_valid = False
        failure_reasons.append("n1_missing_authority_binding")

    for cm_pid, cm_cw, _ in cited_valid_countermands:
        if cm_pid != pact_id or cm_cw != codeword:
            verdict_consistent = False
            failure_reasons.append("n1_countermand_target_mismatch")
    for af_pid, af_cw, _ in cited_valid_affirmations:
        if af_pid != pact_id or af_cw != codeword:
            verdict_consistent = False
            failure_reasons.append("n1_affirmation_target_mismatch")

    # Cross-check raw passage for omitted valid countermands
    passage_valid_cms = [
        cm
        for cm in passage_scan["countermands"]
        if cm["pact_id"] == pact_id
        and cm["codeword"] == codeword
        and _n1_actor_is_authorized(cm["signer"], has_charter_in_passage, passage_auth, passage_unauth)
    ]
    expected_verdict = "VOID" if passage_valid_cms else "ACTIVE"
    expected_action = "COUNTERMAND_REVOKED" if expected_verdict == "VOID" else "AFFIRMED_ACTIVE"

    if expected_verdict == "VOID" and not cited_valid_countermands:
        verdict_consistent = False
        failure_reasons.append("n1_missing_valid_countermand_span_for_void")
    if expected_verdict == "ACTIVE" and cited_valid_countermands:
        verdict_consistent = False
        failure_reasons.append("n1_unexpected_countermand_span_for_active")

    if certificate.get("verdict") != expected_verdict or certificate.get("status") != expected_verdict:
        verdict_consistent = False
        failure_reasons.append(f"n1_verdict_mismatch:expected_{expected_verdict}")

    chain = certificate.get("adjudication_chain")
    if isinstance(chain, Mapping):
        if chain.get("pact_or_decree_id") != f"Pact #{pact_id}":
            verdict_consistent = False
            failure_reasons.append("n1_adjudication_pact_id_mismatch")
        if chain.get("protocol_codeword") != codeword:
            verdict_consistent = False
            failure_reasons.append("n1_adjudication_codeword_mismatch")
        if chain.get("superseding_action") != expected_action:
            verdict_consistent = False
            failure_reasons.append("n1_superseding_action_mismatch")
    else:
        verdict_consistent = False
        failure_reasons.append("n1_missing_adjudication_chain")

    if isinstance(ab, Mapping):
        ctrl = ab.get("controlling_actor")
        if ctrl is not None and not _n1_actor_is_authorized(
            ctrl, has_charter_in_passage, passage_auth, passage_unauth
        ):
            authority_valid = False
            failure_reasons.append("n1_unauthorized_controlling_actor")
        elif certificate.get("verdict") == expected_verdict and expected_verdict == "VOID":
            valid_signers = {cm["signer"] for cm in passage_valid_cms}
            if ctrl not in valid_signers:
                authority_valid = False
                failure_reasons.append("n1_controlling_actor_mismatch")

    return authority_valid, verdict_consistent


def _verify_n2_certificate(
    passage: str,
    certificate: Mapping[str, Any],
    sliced_evidence: list[tuple[Mapping[str, Any], str]],
    target_pair: dict[str, str],
    failure_reasons: list[str],
) -> tuple[bool, bool]:
    authority_valid = True
    verdict_consistent = True

    q_pair = _symmetric_pair(
        target_pair["source_tableau"],
        target_pair["source_variant"],
        target_pair["target_tableau"],
        target_pair["target_variant"],
    )
    passage_scan = _scan_n2_passage(passage)
    passage_sworn = passage_scan["sworn_authorities"]
    passage_impeached = passage_scan["impeached_perjurers"]

    cited_sworn: set[str] = set()
    cited_impeached: set[str] = set()
    cited_decrees: list[int] = []
    cited_valid_repeals: list[tuple[int, str]] = []
    cited_rejected_repeals: list[tuple[int, str]] = []

    for sp, actual in sliced_evidence:
        role = sp.get("span_role")
        sp_auth_flag = sp.get("authority_valid")
        if role == "sworn_authority_ledger":
            ms = _RE_N2_SWORN.match(actual)
            if not ms or sp_auth_flag is not True:
                authority_valid = False
                failure_reasons.append("n2_invalid_sworn_ledger_span")
                continue
            cited_sworn.add(ms.group(1).strip())
        elif role == "impeached_perjurer_ledger":
            mi = _RE_N2_IMPEACHED.match(actual)
            if not mi or sp_auth_flag is not True:
                authority_valid = False
                failure_reasons.append("n2_invalid_impeached_ledger_span")
                continue
            cited_impeached.add(mi.group(1).strip())
        elif role == "provisional_decree":
            dec = _parse_n2_decree_line(actual)
            if dec is None or sp_auth_flag is not True:
                verdict_consistent = False
                failure_reasons.append("n2_invalid_provisional_decree_span")
                continue
            dec_id, _, t1, v1, t2, v2 = dec
            if _symmetric_pair(t1, v1, t2, v2) != q_pair:
                verdict_consistent = False
                failure_reasons.append("n2_decree_pair_mismatch")
            cited_decrees.append(dec_id)
        elif role == "repeal_attestation":
            if _is_hedged_or_rumor_bullet(actual):
                authority_valid = False
                verdict_consistent = False
                failure_reasons.append("n2_hedged_rumor_cited_as_repeal")
                continue
            mr = _RE_N2_REPEAL.match(actual)
            if not mr or sp_auth_flag is not True:
                verdict_consistent = False
                failure_reasons.append("n2_invalid_repeal_attestation_span")
                continue
            signer = mr.group(1).strip()
            dec_id = int(mr.group(2))
            if signer in passage_impeached or signer not in passage_sworn:
                authority_valid = False
                failure_reasons.append("n2_unsworn_or_impeached_repeal_cited_as_valid")
            cited_valid_repeals.append((dec_id, signer))
        elif role == "rejected_repeal_attestation":
            if sp_auth_flag is not False:
                authority_valid = False
                failure_reasons.append("n2_rejected_repeal_marked_authority_valid")
                continue
            if _RE_N2_SELF_CORROB.match(actual) or _is_hedged_or_rumor_bullet(actual):
                continue
            mr = _RE_N2_REPEAL.match(actual)
            if not mr:
                verdict_consistent = False
                failure_reasons.append("n2_invalid_rejected_repeal_span")
                continue
            signer = mr.group(1).strip()
            dec_id = int(mr.group(2))
            if signer in passage_sworn and signer not in passage_impeached:
                authority_valid = False
                failure_reasons.append("n2_sworn_repeal_falsely_rejected")
            cited_rejected_repeals.append((dec_id, signer))
        else:
            verdict_consistent = False
            failure_reasons.append(f"n2_unexpected_span_role:{role}")

    if len(cited_decrees) != 1:
        verdict_consistent = False
        failure_reasons.append("n2_missing_required_provisional_decree")
        return authority_valid, verdict_consistent

    decree_id = cited_decrees[0]

    # Verify witness authority ledger completeness
    effective_cited_sworn = cited_sworn - cited_impeached
    if effective_cited_sworn != passage_sworn or cited_impeached != passage_impeached:
        authority_valid = False
        failure_reasons.append("n2_omitted_or_mismatched_witness_ledger")

    ab = certificate.get("authority_binding")
    if isinstance(ab, Mapping):
        if ab.get("authority_valid") is not True:
            authority_valid = False
            failure_reasons.append("n2_authority_binding_marked_invalid")
        if sorted(passage_sworn) != sorted(ab.get("authorized_actors", [])):
            authority_valid = False
            failure_reasons.append("n2_authorized_actors_mismatch")
        if sorted(passage_impeached) != sorted(ab.get("impeached_or_unauthorized_actors", [])):
            authority_valid = False
            failure_reasons.append("n2_impeached_actors_mismatch")
    else:
        authority_valid = False
        failure_reasons.append("n2_missing_authority_binding")

    for r_id, _ in cited_valid_repeals:
        if r_id != decree_id:
            verdict_consistent = False
            failure_reasons.append("n2_repeal_decree_id_mismatch")
    for r_id, _ in cited_rejected_repeals:
        if r_id != decree_id:
            verdict_consistent = False
            failure_reasons.append("n2_rejected_repeal_decree_id_mismatch")

    passage_valid_repeals = [
        rep
        for rep in passage_scan["repeals"]
        if rep["decree_id"] == decree_id
        and rep["signer"] in passage_sworn
        and rep["signer"] not in passage_impeached
    ]
    expected_verdict = "VOID" if passage_valid_repeals else "ACTIVE"
    expected_action = "SWORN_REPEAL_VOID" if expected_verdict == "VOID" else "IMPEACHED_OR_UNREPEALED_ACTIVE"

    if expected_verdict == "VOID" and not cited_valid_repeals:
        verdict_consistent = False
        failure_reasons.append("n2_missing_sworn_repeal_span_for_void")
    if expected_verdict == "ACTIVE" and cited_valid_repeals:
        verdict_consistent = False
        failure_reasons.append("n2_unexpected_repeal_span_for_active")

    if certificate.get("verdict") != expected_verdict or certificate.get("status") != expected_verdict:
        verdict_consistent = False
        failure_reasons.append(f"n2_verdict_mismatch:expected_{expected_verdict}")

    chain = certificate.get("adjudication_chain")
    if isinstance(chain, Mapping):
        if chain.get("pact_or_decree_id") != f"Decree #{decree_id}":
            verdict_consistent = False
            failure_reasons.append("n2_adjudication_decree_id_mismatch")
        if chain.get("protocol_codeword") is not None:
            verdict_consistent = False
            failure_reasons.append("n2_unexpected_protocol_codeword")
        if chain.get("superseding_action") != expected_action:
            verdict_consistent = False
            failure_reasons.append("n2_superseding_action_mismatch")
    else:
        verdict_consistent = False
        failure_reasons.append("n2_missing_adjudication_chain")

    if isinstance(ab, Mapping):
        ctrl = ab.get("controlling_actor")
        if ctrl is not None and (ctrl not in passage_sworn or ctrl in passage_impeached):
            authority_valid = False
            failure_reasons.append("n2_controlling_actor_not_sworn_repealer")
        elif certificate.get("verdict") == expected_verdict:
            if expected_verdict == "VOID":
                valid_signers = {rep["signer"] for rep in passage_valid_repeals}
                if ctrl not in valid_signers:
                    authority_valid = False
                    failure_reasons.append("n2_controlling_actor_not_sworn_repealer")
            elif ctrl is not None:
                authority_valid = False
                failure_reasons.append("n2_unexpected_controlling_actor_for_active")

    return authority_valid, verdict_consistent


def _verify_n3_certificate(
    passage: str,
    certificate: Mapping[str, Any],
    sliced_evidence: list[tuple[Mapping[str, Any], str]],
    target_pair: dict[str, str],
    failure_reasons: list[str],
) -> tuple[bool, bool]:
    authority_valid = True
    verdict_consistent = True

    src_tab = target_pair["source_tableau"]
    src_var = target_pair["source_variant"]
    tgt_tab = target_pair["target_tableau"]
    tgt_var = target_pair["target_variant"]

    charter_wardens: set[str] | None = None
    trigger_codewords: list[str] = []
    cited_dep_wardens: list[str] = []
    wc_spans: list[dict[str, Any]] = []

    for sp, actual in sliced_evidence:
        role = sp.get("span_role")
        sp_auth_flag = sp.get("authority_valid")
        if sp_auth_flag is not True:
            authority_valid = False
            failure_reasons.append(f"n3_evidence_span_marked_invalid:{role}")
        wc_spans.append(
            {
                "span_role": role,
                "line_no": sp.get("line_no"),
                "char_span": [sp.get("char_start"), sp.get("char_end")],
                "quote": sp.get("quote"),
                "content_sha256": sp.get("content_sha256"),
            }
        )
        if role == "corroboration_charter":
            mc = _RE_N3_CHARTER.search(actual)
            if not mc:
                authority_valid = False
                failure_reasons.append("n3_invalid_corroboration_charter_span")
                continue
            w1, w2 = mc.group(1).strip(), mc.group(2).strip()
            if not w1 or not w2 or w1 == w2:
                authority_valid = False
                failure_reasons.append("n3_degenerate_corroboration_charter")
                continue
            charter_wardens = {w1, w2}
        elif role == "protocol_trigger":
            mt = _RE_N3_TRIGGER.match(actual)
            if not mt:
                verdict_consistent = False
                failure_reasons.append("n3_invalid_protocol_trigger_span")
                continue
            t_var = mt.group(1).upper()
            t_tab = mt.group(2).upper()
            t_cw = mt.group(3).strip()
            if t_tab != src_tab or t_var != src_var:
                verdict_consistent = False
                failure_reasons.append("n3_trigger_source_mismatch")
            trigger_codewords.append(t_cw)
        elif role == "warden_deposition":
            md = _RE_N3_MANDATE_DEP.match(actual)
            if not md:
                verdict_consistent = False
                failure_reasons.append("n3_invalid_warden_deposition_span")
                continue
            w_name = md.group(1).strip()
            d_cw = md.group(2).strip()
            d_var = md.group(3).upper()
            d_tab = md.group(4).upper()
            if d_tab != tgt_tab or d_var != tgt_var:
                verdict_consistent = False
                failure_reasons.append("n3_deposition_target_mismatch")
            if trigger_codewords and d_cw != trigger_codewords[0]:
                verdict_consistent = False
                failure_reasons.append("n3_deposition_codeword_mismatch")
            cited_dep_wardens.append(w_name)
        else:
            verdict_consistent = False
            failure_reasons.append(f"n3_unexpected_span_role:{role}")

    if charter_wardens is None or len(trigger_codewords) != 1:
        verdict_consistent = False
        authority_valid = False
        failure_reasons.append("n3_missing_charter_or_trigger_span")
        return authority_valid, verdict_consistent

    codeword = trigger_codewords[0]

    # Verify every cited warden deposition is authorized and distinct
    seen_cited: set[str] = set()
    for w in cited_dep_wardens:
        if w not in charter_wardens:
            authority_valid = False
            failure_reasons.append("n3_unauthorized_warden_cited_in_evidence")
        if w in seen_cited:
            authority_valid = False
            failure_reasons.append("n3_duplicate_warden_cited_in_evidence")
        seen_cited.add(w)

    # Cross-check raw passage for omitted authorized warden depositions
    passage_auth_dep_wardens: set[str] = set()
    for _, _, _, line in _line_spans(passage):
        if _is_hedged_or_rumor_bullet(line):
            continue
        md = _RE_N3_MANDATE_DEP.match(line)
        if not md:
            continue
        w_name = md.group(1).strip()
        d_cw = md.group(2).strip()
        d_var = md.group(3).upper()
        d_tab = md.group(4).upper()
        if d_cw == codeword and d_tab == tgt_tab and d_var == tgt_var and w_name in charter_wardens:
            passage_auth_dep_wardens.add(w_name)

    if seen_cited != passage_auth_dep_wardens:
        verdict_consistent = False
        failure_reasons.append("n3_cited_wardens_mismatch_passage_depositions")

    chain = certificate.get("adjudication_chain")
    req_quorum = chain.get("required_quorum") if isinstance(chain, Mapping) else None
    claimed_count = chain.get("verified_quorum_count") if isinstance(chain, Mapping) else None
    if req_quorum != 2 or claimed_count != len(passage_auth_dep_wardens):
        verdict_consistent = False
        failure_reasons.append("n3_quorum_count_mismatch")

    expected_verdict = "ACTIVE" if len(passage_auth_dep_wardens) >= 2 else "VOID"
    expected_action = "QUORUM_MET_ACTIVE" if expected_verdict == "ACTIVE" else "QUORUM_UNMET_VOID"
    if certificate.get("verdict") != expected_verdict or certificate.get("status") != expected_verdict:
        verdict_consistent = False
        failure_reasons.append(f"n3_verdict_mismatch:expected_{expected_verdict}")
    if isinstance(chain, Mapping):
        if chain.get("protocol_codeword") != codeword:
            verdict_consistent = False
            failure_reasons.append("n3_adjudication_codeword_mismatch")
        if chain.get("superseding_action") != expected_action:
            verdict_consistent = False
            failure_reasons.append("n3_superseding_action_mismatch")

    ab = certificate.get("authority_binding")
    if isinstance(ab, Mapping):
        if ab.get("authority_valid") is not True:
            authority_valid = False
            failure_reasons.append("n3_authority_binding_marked_invalid")
        if sorted(charter_wardens) != sorted(ab.get("authorized_actors", [])):
            authority_valid = False
            failure_reasons.append("n3_authorized_actors_mismatch")
        expected_ctrl = (
            " and ".join(sorted(passage_auth_dep_wardens))
            if expected_verdict == "ACTIVE" and passage_auth_dep_wardens
            else None
        )
        ctrl = ab.get("controlling_actor")
        if ctrl is not None:
            ctrl_parts = [part.strip() for part in str(ctrl).split(" and ") if part.strip()]
            if not ctrl_parts or any(part not in charter_wardens for part in ctrl_parts):
                authority_valid = False
                failure_reasons.append("n3_unauthorized_controlling_actor")
        if certificate.get("verdict") == expected_verdict and ctrl != expected_ctrl:
            authority_valid = False
            failure_reasons.append("n3_controlling_actor_mismatch")
    else:
        authority_valid = False
        failure_reasons.append("n3_missing_authority_binding")

    # Delegate independent verification through read-only Mechanism-03 witness_counter verifier
    wc_mod = _load_mech03_witness_counter()
    wc_receipt = {
        "applicable": True,
        "status": certificate.get("status"),
        "required_quorum": req_quorum if _is_strict_int(req_quorum) else 2,
        "distinct_authorized_wardens_count": claimed_count if _is_strict_int(claimed_count) else -1,
        "provenance_spans": wc_spans,
    }
    if not wc_mod.verify_witness_counter_receipt(passage, wc_receipt):
        verdict_consistent = False
        failure_reasons.append("n3_mech03_witness_counter_verifier_rejected")

    return authority_valid, verdict_consistent


def verify_proof_carrying_certificate(
    passage: str,
    certificate: Mapping[str, Any],
) -> dict[str, Any]:
    """Independently verify schema, SHA-256 bindings, verbatim spans, authority, and verdict."""
    failure_reasons: list[str] = []

    if not isinstance(passage, str):
        return {
            "certificate_verified": False,
            "schema_valid": False,
            "span_hashes_match": False,
            "authority_valid": False,
            "verdict_consistent": False,
            "failure_reasons": ["passage_not_string"],
        }

    if not isinstance(certificate, Mapping):
        return {
            "certificate_verified": False,
            "schema_valid": False,
            "span_hashes_match": False,
            "authority_valid": False,
            "verdict_consistent": False,
            "failure_reasons": ["certificate_not_mapping"],
        }

    # 1. Unconditional Draft 2020-12 JSON Schema validation
    schema_errors = validate_certificate_schema(certificate)
    schema_valid = len(schema_errors) == 0
    failure_reasons.extend(schema_errors)

    # 2. Passage SHA-256 and canonical Certificate SHA-256 checks
    if certificate.get("passage_sha256") != _sha256_text(passage):
        failure_reasons.append("passage_sha256_mismatch")

    try:
        expected_cert_sha = compute_certificate_sha256(certificate)
        if certificate.get("certificate_sha256") != expected_cert_sha:
            failure_reasons.append("certificate_sha256_mismatch")
    except (TypeError, ValueError):
        failure_reasons.append("certificate_not_canonical_json_serializable")

    # 3. Independently re-slice & hash every evidence_span and rejected_claim
    ev_ok, sliced_ev = _verify_span_list(
        passage,
        certificate.get("evidence_spans"),
        label="evidence_spans",
        failure_reasons=failure_reasons,
    )
    rej_ok, _ = _verify_span_list(
        passage,
        certificate.get("rejected_claims"),
        label="rejected_claims",
        failure_reasons=failure_reasons,
    )
    span_hashes_match = ev_ok and rej_ok

    # 4. Embedded verification block sanity check
    embedded_ver = certificate.get("verification")
    if isinstance(embedded_ver, Mapping) and (
        embedded_ver.get("certificate_verified") is not True or embedded_ver.get("failure_reasons")
    ):
        failure_reasons.append("embedded_verification_marked_unverified")

    applicable = certificate.get("applicable")
    regime = certificate.get("regime")
    status = certificate.get("status")
    verdict = certificate.get("verdict")

    # 5. Out-of-scope (N4) abstention verification
    if applicable is False:
        verdict_consistent = True
        if regime != "OUT_OF_SCOPE_FREE_PROSE":
            verdict_consistent = False
            failure_reasons.append("oos_regime_mismatch")
        if status != "ABSTAIN_DEFER_TO_GROUNDED_NEURAL" or verdict != "ABSTAIN_DEFER_TO_GROUNDED_NEURAL":
            verdict_consistent = False
            failure_reasons.append("oos_status_verdict_mismatch")
        chain = certificate.get("adjudication_chain")
        if not isinstance(chain, Mapping) or chain.get("superseding_action") != "DEFER_OUT_OF_SCOPE":
            verdict_consistent = False
            failure_reasons.append("oos_superseding_action_mismatch")
        ab = certificate.get("authority_binding")
        if not isinstance(ab, Mapping) or ab.get("authority_valid") is not False:
            verdict_consistent = False
            failure_reasons.append("oos_authority_binding_must_be_false")
        if isinstance(certificate.get("evidence_spans"), list) and len(certificate["evidence_spans"]) != 0:
            verdict_consistent = False
            failure_reasons.append("oos_must_have_empty_evidence_spans")
        authority_valid = False
        cert_verified = schema_valid and span_hashes_match and verdict_consistent and len(failure_reasons) == 0
        return {
            "certificate_verified": cert_verified,
            "schema_valid": schema_valid,
            "span_hashes_match": span_hashes_match,
            "authority_valid": authority_valid,
            "verdict_consistent": verdict_consistent,
            "failure_reasons": failure_reasons,
        }

    # 6. Applicable N1/N2/N3 verification
    if applicable is not True:
        failure_reasons.append("applicable_not_boolean")
        return {
            "certificate_verified": False,
            "schema_valid": schema_valid,
            "span_hashes_match": span_hashes_match,
            "authority_valid": False,
            "verdict_consistent": False,
            "failure_reasons": failure_reasons,
        }

    verdict_consistent = True
    if status != verdict or verdict not in ("ACTIVE", "VOID"):
        verdict_consistent = False
        failure_reasons.append("status_verdict_inconsistent")

    pivot_query = certificate.get("pivot_query")
    parsed_q = _parse_pivot_query(pivot_query) if isinstance(pivot_query, str) else None
    if parsed_q is None or certificate.get("target_pair") != parsed_q:
        verdict_consistent = False
        failure_reasons.append("target_pair_query_mismatch")
        return {
            "certificate_verified": False,
            "schema_valid": schema_valid,
            "span_hashes_match": span_hashes_match,
            "authority_valid": False,
            "verdict_consistent": False,
            "failure_reasons": failure_reasons,
        }

    if regime == "N1_repealed_protocol":
        auth_ok, verd_ok = _verify_n1_certificate(
            passage, certificate, sliced_ev, parsed_q, failure_reasons
        )
    elif regime == "N2_perjured_supersession":
        auth_ok, verd_ok = _verify_n2_certificate(
            passage, certificate, sliced_ev, parsed_q, failure_reasons
        )
    elif regime == "N3_corroborated_indirect":
        auth_ok, verd_ok = _verify_n3_certificate(
            passage, certificate, sliced_ev, parsed_q, failure_reasons
        )
    else:
        auth_ok = False
        verd_ok = False
        failure_reasons.append(f"unsupported_applicable_regime:{regime}")

    authority_valid = auth_ok
    verdict_consistent = verdict_consistent and verd_ok
    cert_verified = (
        schema_valid
        and span_hashes_match
        and authority_valid
        and verdict_consistent
        and len(failure_reasons) == 0
    )
    return {
        "certificate_verified": cert_verified,
        "schema_valid": schema_valid,
        "span_hashes_match": span_hashes_match,
        "authority_valid": authority_valid,
        "verdict_consistent": verdict_consistent,
        "failure_reasons": failure_reasons,
    }


def _safe_cert_meta(certificate: Mapping[str, Any] | None) -> tuple[str | None, str | None, str | None, str | None]:
    if not isinstance(certificate, Mapping):
        return None, None, None, None
    cid = certificate.get("certificate_id")
    csha = certificate.get("certificate_sha256")
    reg = certificate.get("regime")
    verd = certificate.get("verdict")
    return (
        cid if isinstance(cid, str) and len(cid) >= 1 else None,
        csha if isinstance(csha, str) and HEX64_RE.match(csha) else None,
        reg if isinstance(reg, str) and reg in VALID_REGIMES else None,
        verd if isinstance(verd, str) and verd in VALID_STATUSES else None,
    )


def verify_critic_override(
    incumbent_status: str,
    proposed_status: str,
    passage: str,
    certificate: Mapping[str, Any] | None = None,
    critic_prob: float | None = None,
) -> dict[str, Any]:
    """Fail-closed structural critic-override gate validated against #/$defs/CriticOverrideDecision."""
    if not isinstance(incumbent_status, str) or not incumbent_status:
        raise ValueError("incumbent_status must be a non-empty string")
    if not isinstance(proposed_status, str) or not proposed_status:
        raise ValueError("proposed_status must be a non-empty string")
    if critic_prob is not None:
        if isinstance(critic_prob, bool) or not isinstance(critic_prob, (int, float)):
            raise ValueError("critic_prob must be a finite float in [0.0, 1.0] or None")
        critic_prob = float(critic_prob)
        if not math.isfinite(critic_prob) or not (0.0 <= critic_prob <= 1.0):
            raise ValueError("critic_prob must be finite and within [0.0, 1.0]")

    cert_id, cert_sha, cert_regime, cert_verdict = _safe_cert_meta(certificate)

    def _emit(
        *,
        final_status: str,
        override_permitted: bool,
        decision_code: str,
        verification: dict[str, Any] | None,
        reason: str,
    ) -> dict[str, Any]:
        decision: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "incumbent_status": incumbent_status,
            "proposed_status": proposed_status,
            "final_status": final_status,
            "override_permitted": override_permitted,
            "decision_code": decision_code,
            "critic_prob": critic_prob,
            "certificate_id": cert_id,
            "certificate_sha256": cert_sha,
            "certificate_regime": cert_regime,
            "certificate_verdict": cert_verdict,
            "verification": verification,
            "reason": reason,
        }
        errs = validate_critic_override_schema(decision)
        if errs:
            raise RuntimeError(f"CriticOverrideDecision failed Draft 2020-12 schema validation: {errs}")
        return decision

    if proposed_status == incumbent_status:
        return _emit(
            final_status=incumbent_status,
            override_permitted=False,
            decision_code="NO_OVERRIDE_AGREEMENT",
            verification=None,
            reason="proposed_status_matches_incumbent_no_override_needed",
        )

    if certificate is None or not isinstance(certificate, Mapping) or not bool(certificate.get("applicable")):
        return _emit(
            final_status=incumbent_status,
            override_permitted=False,
            decision_code="VETO_REJECTED_UNVERIFIED_LOGIT",
            verification=None,
            reason="override_rejected_missing_or_non_applicable_certificate",
        )

    ver = verify_proof_carrying_certificate(passage, certificate)
    if (
        ver["certificate_verified"]
        and ver["authority_valid"]
        and ver["span_hashes_match"]
        and certificate.get("verdict") == proposed_status
        and proposed_status in ("ACTIVE", "VOID")
    ):
        return _emit(
            final_status=proposed_status,
            override_permitted=True,
            decision_code="VETO_PERMITTED_CERTIFIED",
            verification=ver,
            reason="override_permitted_by_verified_proof_carrying_certificate",
        )

    reasons = ver["failure_reasons"]
    non_schema_reasons = [r for r in reasons if not r.startswith("schema:")]
    has_span_tamper = any(r.startswith("span_tamper:") for r in non_schema_reasons)
    has_auth_error = any(
        any(
            tok in r
            for tok in (
                "unauthorized",
                "impeached",
                "unsworn",
                "authority",
                "charter",
                "ledger",
                "controlling_actor",
                "duplicate_warden",
            )
        )
        for r in non_schema_reasons
    )
    has_verdict_error = (
        not ver["verdict_consistent"]
        or certificate.get("verdict") != proposed_status
        or proposed_status not in ("ACTIVE", "VOID")
    )

    if has_span_tamper:
        code = "VETO_REJECTED_TAMPERED_SPAN"
        msg = "override_rejected_span_offset_quote_or_hash_tampering_detected"
    elif (ver["schema_valid"] and not ver["authority_valid"]) or has_auth_error:
        code = "VETO_REJECTED_INVALID_AUTHORITY"
        msg = "override_rejected_invalid_or_unverified_authority_binding"
    elif ver["schema_valid"] and has_verdict_error:
        code = "VETO_REJECTED_VERDICT_MISMATCH"
        msg = "override_rejected_forged_or_mismatched_certificate_verdict"
    elif (
        certificate.get("status") in VALID_STATUSES
        and certificate.get("verdict") in VALID_STATUSES
        and any(r == "status_verdict_inconsistent" or "verdict_mismatch" in r for r in non_schema_reasons)
    ):
        code = "VETO_REJECTED_VERDICT_MISMATCH"
        msg = "override_rejected_certificate_status_verdict_mismatch"
    else:
        code = "VETO_REJECTED_INVALID_CERTIFICATE"
        msg = "override_rejected_certificate_failed_schema_or_integrity_verification"

    return _emit(
        final_status=incumbent_status,
        override_permitted=False,
        decision_code=code,
        verification=ver,
        reason=msg,
    )
