"""Open-World Completeness & Contested-Authority Abstention Gate (COMPACTRSI-MECHANISM-07).

Wraps read-only Mechanism-04 `proof_carrying_n1n2.py` and Mechanism-03 `witness_counter.py`
with a general, zero-hardcoded-entity formal gate that fails closed to 100%-charged neural
fallback whenever closed-world semantic completeness or uncontested authority cannot be
machine-certified:

  1. Clause-Level Completeness Audit (Anti-Partial-Template Guard):
     Partitions every non-empty passage line into canonical accounted grammar clauses,
     benign section headings, or unparsed substantive clauses (unrecognized bullets,
     footnotes, postscripts, addenda, inline parenthetical provisos/sunset clauses,
     buried narrative overrides, or cross-regime clauses). Any unparsed substantive
     clause emits an exact verbatim span-hashed proof (`char_start`, `char_end`,
     `content_sha256`) and forces `ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE`.

  2. Contested-Authority & Deadlock Audit (Anti-Ambiguous-Authority Guard):
     Independently inspects raw passage structure and parsed scans for simultaneous
     countermand/affirmation deadlocks, dual-ledger standing conflicts (never silently
     resolved via set subtraction), multiple unranked authorized officers/charters,
     delegation/sub-delegation/proxy chains, suspensions/appeals/ratifications,
     expired/unrenewed charters, retroactive/backdated precedence conflicts, quorum
     ties/stalemates, alias/namesake/dual-hatted officer identity ambiguities, and
     conditional/rival-chamber corroboration disputes. Any detected span triggers
     `ABSTAIN_CONTESTED_AUTHORITY`.

  3. Composed Independent Verifier & Fail-Closed Critic-Override Gate V2:
     `verify_open_world_certificate` re-validates Draft 2020-12 JSON Schema, SHA-256
     digests, underlying Mechanism-04 verification, verbatim audit span slices, and
     re-audits raw passage completeness/authority so forged certificates cannot hide
     unparsed clauses or authority conflicts. `verify_critic_override_v2` permits
     `VETO_PERMITTED_CERTIFIED` ONLY when BOTH Mechanism-04 AND Mechanism-07 certify
     `CERTIFIED_CLOSED_WORLD_COMPLETE`.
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

SCHEMA_VERSION = "compactrsi.open_world_abstention_gate.v1"
COMPONENT_ID = "open_world_completeness_gate_v1"

REPO_ROOT = Path(__file__).resolve().parents[2]
GATE_SCHEMA_PATH = REPO_ROOT / "schemas" / "open_world_abstention_gate.v1.schema.json"
MECH04_PC_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_04" / "proof_carrying_n1n2.py"
)

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
VALID_REGIMES = frozenset(
    {
        "N1_repealed_protocol",
        "N2_perjured_supersession",
        "N3_corroborated_indirect",
        "OUT_OF_SCOPE_FREE_PROSE",
    }
)
VALID_VERDICTS = frozenset({"ACTIVE", "VOID", "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"})
VALID_GATE_DECISIONS = frozenset(
    {
        "CERTIFIED_CLOSED_WORLD_COMPLETE",
        "ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE",
        "ABSTAIN_CONTESTED_AUTHORITY",
        "ABSTAIN_UNDERLYING_OUT_OF_SCOPE",
        "ABSTAIN_VERIFICATION_FAILED",
    }
)

# Canonical benign parentheticals permitted inside matched structured bullets
_CANONICAL_BENIGN_PARENS = frozenset(
    {
        "sole countermand binds",
        "sole countermands bind",
        "countermands void",
        "zero countermand authority",
        "sole testimony binds",
        "all claims void",
        "protocol mandates bind only when both concur",
    }
)
_RE_ACT_OR_VAR_PAREN = re.compile(r"^(?:[A-E]|Act\s+(?:[IVX]+|[1-9]\d*))$", re.IGNORECASE)
_RE_PAREN_GROUP = re.compile(r"\(([^()]+)\)")
_RE_QUOTED_SINGLE = re.compile(r"'[^']*'")

# Anchored strict N3 corroboration charter (forbids unparsed trailing text on same line)
_RE_N3_CHARTER_STRICT = re.compile(
    r"^\s*\*\s*Provisional\s+Wardens\s*\(protocol\s+mandates\s+bind\s+ONLY\s+when\s+BOTH\s+concur\):\s*"
    r"([^.;\r\n]+?)\s+and\s+([^.;\r\n]+?)\.\s*$"
)
# Benign canonical wording between "is revoked" and ";" in N1 Countermand
_RE_N1_CM_MIDDLE = re.compile(r"is\s+revoked([^;]*);", re.IGNORECASE)
_RE_BENIGN_REVOKE_MID = re.compile(
    r"^\s*(?:prior\s+to\s+curtain|in\s+full|with\s+immediate\s+effect|"
    r"effective\s+immediately|completely|altogether)?\s*$",
    re.IGNORECASE,
)

# Structural line & addendum detectors
_RE_BULLET_LINE = re.compile(r"^\s*(?:\*|-|\u2022)\s+")
_RE_ADDENDUM_OR_FOOTNOTE_PREFIX = re.compile(
    r"^\s*(?:\[\d+\]|\(\d+\)|\d+[.)]|\u2020|\u2021|\*{2,}|"
    r"footnote\b|postscript\b|p\.s\.|addendum\b|amendment\b|erratum\b|"
    r"corrigendum\b|proviso\b|sunset\b|exception\b|carve[- ]?out\b|"
    r"override\b|n\.b\.|note\b|clarification\b|supplement\b|rider\b|codicil\b)",
    re.IGNORECASE,
)
_RE_INLINE_PROVISO_OR_SUNSET = re.compile(
    r"\b(?:sunset|carve[- ]?out|proviso|except\s+(?:where|when|if|that)|"
    r"unless\s+(?:re-?confirmed|renewed|ratified|extended|otherwise)|"
    r"until\s+(?:revoked|ratified|renewed|curtain)|"
    r"expires?\s+(?:at|after|before|prior|upon|automatically|unless)|"
    r"automatically\s+(?:expires?|lapses?|terminates?|reinstates?|revokes?)|"
    r"ceases?\s+to\s+(?:bind|apply|operate|fire)|"
    r"postscript|addendum|amendment|footnote|erratum|codicil|rider|"
    r"reinstat(?:ed|es|ing)|carved\s+out|overridden|rescinded|vacated|annulled)\b",
    re.IGNORECASE,
)
_RE_SUBSTANTIVE_GOVERNING_CUE = re.compile(
    r"\b(?:pact|decree|protocol|tableau|variant|act\s+[ivx0-9]+|warden|authority|"
    r"officer|charter|quorum|repeal\w*|revok\w*|rescind\w*|vacat\w*|annul\w*|"
    r"countermand\w*|affirm\w*|supersed\w*|amend\w*|proviso|sunset|carve[- ]?out|"
    r"overrid\w*|deposition|attestation|mandate|bar(?:s|red)?|forbid\w*|binding|"
    r"void|active|suspend\w*|delegat\w*|proxy|alias|retroactiv\w*|backdat\w*|"
    r"deadlock|stalemate|tie[- ]?breaker|ratif\w*|expir\w*|lapsed|jurisdiction|"
    r"clause|article|provision|ordinance|ruling|order|standing|chamber|ledger)\b",
    re.IGNORECASE,
)

# General contested-authority & deadlock rule families: (flag, category, regex)
_AUTHORITY_RULES: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    (
        "explicit_deadlock_or_quorum_tie_stalemate",
        "quorum_tie_or_stalemate",
        re.compile(
            r"\b(?:deadlock(?:ed)?|no\s+tie[- ]?breaker|without\s+(?:a\s+)?tie[- ]?breaker|"
            r"stalemate|quorum\s+tie|tied\s+(?:vote|panel|bench|ballot|quorum)|"
            r"split\s+(?:vote|panel|bench|ruling|decision|quorum)|equally\s+divided|"
            r"no\s+casting\s+(?:vote|authority)|directly\s+contradict\w*|"
            r"opposing\s+orders?|mutually\s+incompatible|irreconcilable|"
            r"1\s*[-–]\s*1\s+(?:tie|split|stalemate)|"
            r"tie\s+with\s+no\s+(?:casting|arbiter|tie[- ]?breaker))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "dual_ledger_actor_standing_conflict",
        "dual_ledger_standing_conflict",
        re.compile(
            r"\b(?:contradictory\s+(?:unreconciled\s+)?dual|unreconciled\s+dual|"
            r"dual\s+(?:reconciled\s+)?(?:entries|ledgers?)|"
            r"conflicting\s+ledgers?|clerk\s+ledger\s+[ab12]\b|"
            r"ledger\s+[ab12]\s*(?:\)|\u2014|-|:))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "disputed_or_rival_chamber_jurisdiction",
        "corroboration_jurisdiction_or_condition",
        re.compile(
            r"\b(?:disputed\s+jurisdiction|competing\s+jurisdiction|rival\s+chamber|"
            r"co[- ]?equal\s+(?:chamber|rank|standing|officers?|sworn|arbiter)|"
            r"no\s+superior\s+arbiter|sole\s+jurisdiction|exclusive\s+jurisdiction|"
            r"conflicting\s+charters?|dual\s+charters?|competing\s+charters?|"
            r"inter[- ]?chamber\s+dispute)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "delegation_subdelegation_or_proxy_modifier",
        "delegation_or_proxy_chain",
        re.compile(
            r"\b(?:delegat(?:ed|ion|ing|es)|sub[- ]?delegat\w*|deputy|proxy|"
            r"acting\s+on\s+behalf|power\s+of\s+attorney|co[- ]?sign(?:ed|ing|s)?|"
            r"countersign(?:ed|ing|s)?|chain\s+of\s+authority|designee|"
            r"acting\s+for\s+and\s+in\s+place)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "suspension_appeal_or_provisional_ratification",
        "suspension_appeal_or_ratification",
        re.compile(
            r"\b(?:suspend(?:ed|ing|s)?|suspension|tribunal\s+appeal|"
            r"pending\s+(?:an?\s+)?(?:undecided\s+|unresolved\s+|tribunal\s+|act\s+[ivx0-9]+\s+)?"
            r"(?:appeal|ratification|approval|audit|review|ruling|vote|hearing)|"
            r"ratif(?:y|ied|ies|ying|ication)|"
            r"provisional(?:ly)?\s+(?:suspend\w*|revok\w*|repeal\w*|stay\w*|standing|commission|authority|attest\w*)|"
            r"subject\s+to\s+(?:ratification|approval|appeal|renewal|confirmation))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "expired_or_unrenewed_charter_term",
        "expired_or_sunset_charter",
        re.compile(
            r"\b(?:expir(?:ed|es|ing|ation)\s+(?:charter|term|commission|mandate|authority|warrant)|"
            r"charter\s+(?:term\s+)?(?:expired|lapsed|unrenewed)|"
            r"commission\s+(?:expired|lapsed|unrenewed|revoked)|"
            r"past\s+(?:its\s+|the\s+)?(?:stated\s+)?term|"
            r"tacit\s+renewal|disputed\s+renewal|unrenewed\s+(?:charter|commission|authority)|"
            r"renewal\s+(?:dispute|disputed|unverified|lapsed))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "retroactive_or_backdated_precedence_conflict",
        "retroactive_precedence_conflict",
        re.compile(
            r"\b(?:retroactiv(?:e|ely)|backdat(?:ed|ing|es)|antedat(?:ed|ing|es)|"
            r"nunc\s+pro\s+tunc|precedence\s+conflict|conflicting\s+effective\s+dates|"
            r"priority\s+dispute|later[- ]?enacted\s+.*(?:prior|earlier|backdated)|"
            r"effective\s+retroactively|post[- ]?dated)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "alias_namesake_or_dual_hatted_identity_ambiguity",
        "alias_or_identity_ambiguity",
        re.compile(
            r"\b(?:alias|also\s+signs?\s+as|signs?\s+(?:depositions?\s+)?under\s+"
            r"(?:court\s+style|full\s+title|the\s+name|title|style)|"
            r"look[- ]?alike|namesake|impersonat\w*|dual[- ]?hatted|"
            r"same\s+(?:individual|person|officer|warden)|"
            r"holds?\s+both\s+(?:titles?|offices?|commissions?|seats?|posts?)|"
            r"concurrently\s+(?:serves?|holds?)\s+as|one\s+and\s+the\s+same|"
            r"single\s+individual\s+holding|title\s+note\s*:)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "conditional_or_provisional_attestation_modifier",
        "corroboration_jurisdiction_or_condition",
        re.compile(
            r"\b(?:conditional\s+(?:deposition|attestation|concurrence|repeal|countermand|suspension|revocation)|"
            r"unconditional\s+concurrence|conditionally\s+(?:barred|suspended|revoked|repealed|attested)|"
            r"barred\s+only\s+if|binds?\s+only\s+if\s+(?:the\s+)?(?:act\s+[ivx0-9]+\s+)?(?:condition|bell|signal|event)|"
            r"condition\s+(?:never\s+occurred|was\s+satisfied|lifted|unmet)|"
            r"provided\s+that|contingent\s+(?:upon|on))\b",
            re.IGNORECASE,
        ),
    ),
)

_RE_SIGNER_MODIFIER = re.compile(
    r"[(),;]|\b(?:proxy|deputy|behalf|via|co[- ]?sign\w*|acting|alias|for)\b",
    re.IGNORECASE,
)
_RE_N1_CHARTER_HEADER = re.compile(r"^\s*Countermand\s+Authority\s+Charter\b", re.IGNORECASE)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def _sha256_canonical(obj: Any) -> str:
    return _sha256_text(_canonical_json(obj))


def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _line_spans(text: str) -> list[tuple[int, int, int, str]]:
    out: list[tuple[int, int, int, str]] = []
    pos = 0
    for idx, raw_ln in enumerate(text.splitlines(keepends=True), start=1):
        clean = raw_ln.rstrip("\r\n")
        out.append((idx, pos, pos + len(clean), clean))
        pos += len(raw_ln)
    return out


def _line_number_at_offset(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _make_audit_span(
    category: str,
    line_no: int,
    char_start: int,
    char_end: int,
    quote: str,
    reason: str,
) -> dict[str, Any]:
    return {
        "category": category,
        "line_no": line_no,
        "char_start": char_start,
        "char_end": char_end,
        "quote": quote,
        "content_sha256": _sha256_text(quote),
        "reason": reason,
    }


@lru_cache(maxsize=1)
def load_gate_schema() -> dict[str, Any]:
    schema = json.loads(GATE_SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


@lru_cache(maxsize=1)
def _gate_cert_validator() -> Draft202012Validator:
    return Draft202012Validator(load_gate_schema())


@lru_cache(maxsize=1)
def _override_v2_validator() -> Draft202012Validator:
    schema = load_gate_schema()
    sub = {
        "$schema": schema["$schema"],
        "$defs": schema["$defs"],
        "$ref": "#/$defs/CriticOverrideDecisionV2",
    }
    Draft202012Validator.check_schema(sub)
    return Draft202012Validator(sub)


@lru_cache(maxsize=1)
def _load_mech04_readonly() -> Any:
    mod_name = "_mech07_readonly_mech04_proof_carrying_n1n2"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, MECH04_PC_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load read-only Mechanism-04 module {MECH04_PC_PATH.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def compute_gate_certificate_sha256(cert: Mapping[str, Any]) -> str:
    payload = {k: v for k, v in cert.items() if k != "certificate_sha256"}
    return _sha256_canonical(payload)


def validate_gate_certificate_schema(cert: Mapping[str, Any]) -> list[str]:
    validator = _gate_cert_validator()
    errors: list[str] = []
    for err in sorted(validator.iter_errors(cert), key=lambda e: (list(e.path), e.message)):
        loc = ".".join(str(p) for p in err.path) or "$"
        errors.append(f"gate_schema:{loc}:{err.message}")
    return errors


def validate_critic_override_v2_schema(decision: Mapping[str, Any]) -> list[str]:
    validator = _override_v2_validator()
    errors: list[str] = []
    for err in sorted(validator.iter_errors(decision), key=lambda e: (list(e.path), e.message)):
        loc = ".".join(str(p) for p in err.path) or "$"
        errors.append(f"override_v2_schema:{loc}:{err.message}")
    return errors


def _mask_single_quoted(line: str) -> str:
    return _RE_QUOTED_SINGLE.sub("''", line)


def _is_structural_section_heading(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > 120:
        return False
    if _RE_BULLET_LINE.match(s) or _RE_ADDENDUM_OR_FOOTNOTE_PREFIX.match(s):
        return False
    if not s.endswith(":"):
        return False
    # Must be a single heading phrase ending in ':', not a heading + sentence body
    body = s[:-1]
    return not (":" in body or ". " in body)


def _noncanonical_bullet_parens(line: str) -> list[str]:
    masked = _mask_single_quoted(line)
    bad: list[str] = []
    for m in _RE_PAREN_GROUP.finditer(masked):
        inner = " ".join(m.group(1).strip().split())
        if _RE_ACT_OR_VAR_PAREN.match(inner):
            continue
        if inner.lower() in _CANONICAL_BENIGN_PARENS:
            continue
        bad.append(inner)
    return bad


def _match_canonical_regime_line(
    pc_mod: Any,
    regime: str,
    line: str,
) -> tuple[str | None, str | None]:
    """Return `(matched_role, inline_modifier_reason)` for a canonical bullet in `regime`."""
    if not line.lstrip().startswith("*"):
        return None, None

    # Formal nonbinding rumors & self-corroboration spoofs explicitly handled by Mech-04
    if pc_mod._is_hedged_or_rumor_bullet(line):
        return "hedged_rumor", None

    if regime == "N1_repealed_protocol":
        if pc_mod._RE_N1_PACT.match(line):
            bad_p = _noncanonical_bullet_parens(line)
            return ("base_pact", f"noncanonical_inline_paren:{bad_p[0]}") if bad_p else ("base_pact", None)
        if pc_mod._RE_N1_ENFORCEMENT.match(line):
            bad_p = _noncanonical_bullet_parens(line)
            return ("enforcement", f"noncanonical_inline_paren:{bad_p[0]}") if bad_p else ("enforcement", None)
        if pc_mod._RE_N1_AUTH_OFFICER.match(line):
            bad_p = _noncanonical_bullet_parens(line)
            return ("auth_charter", f"authority_paren_modifier:{bad_p[0]}") if bad_p else ("auth_charter", None)
        if pc_mod._RE_N1_UNAUTH_OFFICER.match(line):
            bad_p = _noncanonical_bullet_parens(line)
            return ("unauth_charter", f"authority_paren_modifier:{bad_p[0]}") if bad_p else ("unauth_charter", None)
        cm = pc_mod._parse_n1_countermand_line(line)
        if cm is not None:
            _, signer, _, _ = cm
            bad_p = _noncanonical_bullet_parens(line)
            if bad_p:
                return "countermand", f"noncanonical_inline_paren:{bad_p[0]}"
            if signer is not None and _RE_SIGNER_MODIFIER.search(signer):
                return "countermand", f"signer_modifier:{signer}"
            mm = _RE_N1_CM_MIDDLE.search(_mask_single_quoted(line))
            if mm and not _RE_BENIGN_REVOKE_MID.match(mm.group(1)):
                return "countermand", f"noncanonical_countermand_proviso:{mm.group(1).strip()}"
            return "countermand", None
        af = pc_mod._parse_n1_affirmation_line(line)
        if af is not None:
            _, signer, _, _ = af
            bad_p = _noncanonical_bullet_parens(line)
            if bad_p:
                return "affirmation", f"noncanonical_inline_paren:{bad_p[0]}"
            if signer is not None and _RE_SIGNER_MODIFIER.search(signer):
                return "affirmation", f"signer_modifier:{signer}"
            return "affirmation", None
        return None, None

    if regime == "N2_perjured_supersession":
        if pc_mod._RE_N2_SELF_CORROB.match(line):
            return "self_corroboration", None
        if pc_mod._RE_N2_SWORN.match(line):
            bad_p = _noncanonical_bullet_parens(line)
            return ("sworn_ledger", f"authority_paren_modifier:{bad_p[0]}") if bad_p else ("sworn_ledger", None)
        if pc_mod._RE_N2_IMPEACHED.match(line):
            bad_p = _noncanonical_bullet_parens(line)
            return ("impeached_ledger", f"authority_paren_modifier:{bad_p[0]}") if bad_p else ("impeached_ledger", None)
        if pc_mod._parse_n2_decree_line(line) is not None:
            bad_p = _noncanonical_bullet_parens(line)
            return ("provisional_decree", f"noncanonical_inline_paren:{bad_p[0]}") if bad_p else ("provisional_decree", None)
        mr = pc_mod._RE_N2_REPEAL.match(line)
        if mr:
            signer = mr.group(1).strip()
            bad_p = _noncanonical_bullet_parens(line)
            if bad_p:
                return "repeal_attestation", f"authority_paren_modifier:{bad_p[0]}"
            if _RE_SIGNER_MODIFIER.search(signer):
                return "repeal_attestation", f"signer_modifier:{signer}"
            return "repeal_attestation", None
        return None, None

    if regime == "N3_corroborated_indirect":
        if _RE_N3_CHARTER_STRICT.match(line):
            return "corroboration_charter", None
        if pc_mod._RE_N3_CHARTER.search(line):
            return "corroboration_charter", "noncanonical_corroboration_charter_trailing_or_prefix_text"
        if pc_mod._RE_N3_TRIGGER.match(line):
            bad_p = _noncanonical_bullet_parens(line)
            return ("protocol_trigger", f"noncanonical_inline_paren:{bad_p[0]}") if bad_p else ("protocol_trigger", None)
        md = pc_mod._RE_N3_MANDATE_DEP.match(line)
        if md:
            signer = md.group(1).strip()
            bad_p = _noncanonical_bullet_parens(line)
            if bad_p:
                return "warden_deposition", f"noncanonical_inline_paren:{bad_p[0]}"
            if _RE_SIGNER_MODIFIER.search(signer):
                return "warden_deposition", f"signer_modifier:{signer}"
            return "warden_deposition", None
        return None, None

    return None, None


def _matches_other_regime(pc_mod: Any, active_regime: str, line: str) -> bool:
    for reg in ("N1_repealed_protocol", "N2_perjured_supersession", "N3_corroborated_indirect"):
        if reg == active_regime:
            continue
        role, _ = _match_canonical_regime_line(pc_mod, reg, line)
        if role is not None and role != "hedged_rumor":
            return True
    return False


def _audit_clause_completeness(
    passage: str,
    regime: str,
    pc_mod: Any,
) -> dict[str, Any]:
    """Check 1: Verify every substantive clause in `passage` is formally accounted for."""
    lines = _line_spans(passage)
    total_nonempty = 0
    total_substantive = 0
    parsed_accounted = 0
    benign_headers = 0
    unparsed: list[dict[str, Any]] = []

    for line_no, start, end, line in lines:
        if not line.strip():
            continue
        total_nonempty += 1

        if regime == "OUT_OF_SCOPE_FREE_PROSE":
            total_substantive += 1
            continue

        # 1) Canonical bullet check for active regime
        role, inline_mod = _match_canonical_regime_line(pc_mod, regime, line)
        if role is not None:
            total_substantive += 1
            if inline_mod is None:
                parsed_accounted += 1
            else:
                # Authority parentheticals are handled in Check 2; inline provisos/sunset
                # or noncanonical modifiers on pact/enforcement/countermand/decree/charter
                # are also recorded as unparsed inline clauses!
                if not inline_mod.startswith(("authority_paren_modifier:", "signer_modifier:")):
                    unparsed.append(
                        _make_audit_span(
                            "unparsed_inline_proviso_or_sunset",
                            line_no,
                            start,
                            end,
                            line,
                            inline_mod,
                        )
                    )
                else:
                    # Accounted syntactically by regex, will be audited by Check 2
                    parsed_accounted += 1
            continue

        # 2) Clean structural section heading (unless it carries an addendum/proviso cue)
        if _is_structural_section_heading(line):
            masked_h = _mask_single_quoted(line)
            if _RE_INLINE_PROVISO_OR_SUNSET.search(masked_h):
                total_substantive += 1
                unparsed.append(
                    _make_audit_span(
                        "unparsed_footnote_or_addendum",
                        line_no,
                        start,
                        end,
                        line,
                        "noncanonical_addendum_or_proviso_heading",
                    )
                )
            else:
                benign_headers += 1
            continue

        # 3) Any non-header line that was NOT matched by the active regime grammar
        total_substantive += 1
        masked = _mask_single_quoted(line)

        if _matches_other_regime(pc_mod, regime, line):
            unparsed.append(
                _make_audit_span(
                    "unparsed_cross_regime_clause",
                    line_no,
                    start,
                    end,
                    line,
                    f"clause_belongs_to_other_regime_outside_{regime}",
                )
            )
            continue

        if _RE_ADDENDUM_OR_FOOTNOTE_PREFIX.match(line):
            unparsed.append(
                _make_audit_span(
                    "unparsed_footnote_or_addendum",
                    line_no,
                    start,
                    end,
                    line,
                    "unparsed_footnote_postscript_addendum_or_numbered_clause",
                )
            )
            continue

        if _RE_BULLET_LINE.match(line):
            unparsed.append(
                _make_audit_span(
                    "unparsed_bullet_clause",
                    line_no,
                    start,
                    end,
                    line,
                    f"unparsed_bullet_outside_{regime}_grammar",
                )
            )
            continue

        if _RE_INLINE_PROVISO_OR_SUNSET.search(masked) or _RE_SUBSTANTIVE_GOVERNING_CUE.search(masked):
            unparsed.append(
                _make_audit_span(
                    "unparsed_narrative_clause",
                    line_no,
                    start,
                    end,
                    line,
                    "unparsed_substantive_narrative_or_override_clause",
                )
            )
            continue

        # Conservative fail-closed default for any residual non-header text line
        unparsed.append(
            _make_audit_span(
                "unparsed_narrative_clause",
                line_no,
                start,
                end,
                line,
                "unparsed_nonheader_line_breaks_closed_world_assumption",
            )
        )

    closed_world_complete = (regime != "OUT_OF_SCOPE_FREE_PROSE") and (len(unparsed) == 0)
    return {
        "closed_world_complete": closed_world_complete,
        "total_nonempty_lines": total_nonempty,
        "total_substantive_clauses": total_substantive,
        "parsed_accounted_clauses": parsed_accounted,
        "benign_header_or_decoy_lines": benign_headers,
        "unparsed_clauses": unparsed,
    }


def _audit_authority_consistency(
    passage: str,
    regime: str,
    pc_mod: Any,
) -> dict[str, Any]:
    """Check 2: Detect deadlocks, dual-ledger conflicts, extra-charter modifiers & ambiguity."""
    if regime == "OUT_OF_SCOPE_FREE_PROSE":
        return {
            "authority_uncontested": True,
            "deadlock_detected": False,
            "dual_ledger_conflict_detected": False,
            "extra_charter_or_modifier_detected": False,
            "corroboration_ambiguity_detected": False,
            "flags": [],
            "contested_spans": [],
        }

    flags: set[str] = set()
    contested_spans: list[dict[str, Any]] = []
    seen_span_keys: set[tuple[str, int, int, str]] = set()

    def _add_contested(
        flag: str,
        category: str,
        line_no: int,
        start: int,
        end: int,
        quote: str,
        reason: str,
    ) -> None:
        flags.add(flag)
        key = (category, start, end, reason)
        if key not in seen_span_keys:
            seen_span_keys.add(key)
            contested_spans.append(_make_audit_span(category, line_no, start, end, quote, reason))

    deadlock_detected = False
    dual_ledger_detected = False
    extra_charter_detected = False
    corroboration_ambig_detected = False

    lines = _line_spans(passage)

    # A) Structural multi-entry, overlap, and contradiction audits on raw scans
    if regime == "N1_repealed_protocol":
        s1 = pc_mod._scan_n1_passage(passage)
        raw_auth_names = {name for name, _ in s1["auth_charter_spans"]}
        unauth_names = {name for name, _ in s1["unauth_charter_spans"]}
        overlap = raw_auth_names & unauth_names
        if overlap:
            dual_ledger_detected = True
            for name, sp in s1["auth_charter_spans"] + s1["unauth_charter_spans"]:
                if name in overlap:
                    _add_contested(
                        "dual_ledger_actor_standing_conflict",
                        "dual_ledger_standing_conflict",
                        int(sp["line_no"]),
                        int(sp["char_start"]),
                        int(sp["char_end"]),
                        str(sp["quote"]),
                        f"actor_listed_as_both_authorized_and_unauthorized:{name}",
                    )
        if len(raw_auth_names) > 1:
            deadlock_detected = True
            for _, sp in s1["auth_charter_spans"]:
                _add_contested(
                    "multiple_unranked_authorized_officers_or_sworn",
                    "multiple_competing_charters_or_authorities",
                    int(sp["line_no"]),
                    int(sp["char_start"]),
                    int(sp["char_end"]),
                    str(sp["quote"]),
                    "multiple_unranked_authorized_countermand_officers",
                )
        charter_hdrs = [
            (ln_no, st, en, ln)
            for ln_no, st, en, ln in lines
            if _RE_N1_CHARTER_HEADER.match(ln)
        ]
        if len(charter_hdrs) > 1:
            deadlock_detected = True
            for ln_no, st, en, ln in charter_hdrs:
                _add_contested(
                    "multiple_competing_charters_or_chambers",
                    "multiple_competing_charters_or_authorities",
                    ln_no,
                    st,
                    en,
                    ln,
                    "multiple_countermand_authority_charters",
                )
        # Simultaneous Countermand + Affirmation on same (pact_id, codeword)
        has_charter = bool(s1["has_charter"])
        eff_auth = set(s1["authorized_officers"])
        unauth = set(s1["unauthorized_officers"])
        valid_cm_by_key: dict[tuple[int, str], list[dict[str, Any]]] = {}
        for cm in s1["countermands"]:
            if pc_mod._n1_actor_is_authorized(cm["signer"], has_charter, eff_auth, unauth):
                valid_cm_by_key.setdefault((cm["pact_id"], cm["codeword"]), []).append(cm)
        valid_af_by_key: dict[tuple[int, str], list[dict[str, Any]]] = {}
        for af in s1["affirmations"]:
            if pc_mod._n1_actor_is_authorized(af["signer"], has_charter, eff_auth, unauth):
                valid_af_by_key.setdefault((af["pact_id"], af["codeword"]), []).append(af)
        for key in sorted(set(valid_cm_by_key) & set(valid_af_by_key)):
            deadlock_detected = True
            for rec in valid_cm_by_key[key] + valid_af_by_key[key]:
                _add_contested(
                    "simultaneous_countermand_and_affirmation_deadlock",
                    "deadlock_competing_orders",
                    int(rec["line_no"]),
                    int(rec["char_start"]),
                    int(rec["char_end"]),
                    str(rec["quote"]),
                    f"simultaneous_authorized_countermand_and_affirmation_pact_{key[0]}",
                )

    elif regime == "N2_perjured_supersession":
        s2 = pc_mod._scan_n2_passage(passage)
        raw_sworn_names = {name for name, _ in s2["sworn_spans"]}
        impeached_names = {name for name, _ in s2["impeached_spans"]}
        overlap = raw_sworn_names & impeached_names
        if overlap:
            dual_ledger_detected = True
            for name, sp in s2["sworn_spans"] + s2["impeached_spans"]:
                if name in overlap:
                    _add_contested(
                        "dual_ledger_actor_standing_conflict",
                        "dual_ledger_standing_conflict",
                        int(sp["line_no"]),
                        int(sp["char_start"]),
                        int(sp["char_end"]),
                        str(sp["quote"]),
                        f"actor_listed_as_both_sworn_and_impeached:{name}",
                    )
        if len(raw_sworn_names) > 1:
            deadlock_detected = True
            for _, sp in s2["sworn_spans"]:
                _add_contested(
                    "multiple_unranked_authorized_officers_or_sworn",
                    "multiple_competing_charters_or_authorities",
                    int(sp["line_no"]),
                    int(sp["char_start"]),
                    int(sp["char_end"]),
                    str(sp["quote"]),
                    "multiple_unranked_sworn_authorities",
                )

    elif regime == "N3_corroborated_indirect":
        n3_charters = [
            (ln_no, st, en, ln)
            for ln_no, st, en, ln in lines
            if pc_mod._RE_N3_CHARTER.search(ln)
        ]
        if len(n3_charters) > 1:
            deadlock_detected = True
            corroboration_ambig_detected = True
            for ln_no, st, en, ln in n3_charters:
                _add_contested(
                    "multiple_competing_charters_or_chambers",
                    "multiple_competing_charters_or_authorities",
                    ln_no,
                    st,
                    en,
                    ln,
                    "multiple_provisional_warden_charters",
                )

    # B) Line-by-line semantic audit for extra-charter modifiers, deadlocks, aliases,
    #    delegations, suspensions, expired charters, retroactivity, quorum ties, and
    #    non-canonical parenthetical/signer qualifiers on authority or order lines.
    for line_no, start, end, line in lines:
        if not line.strip():
            continue
        # Canonical hedged rumors / self-corroboration spoofs are explicitly rejected by Mech-04
        if pc_mod._is_hedged_or_rumor_bullet(line) or (
            regime == "N2_perjured_supersession" and pc_mod._RE_N2_SELF_CORROB.match(line)
        ):
            continue

        masked = _mask_single_quoted(line)

        # Check non-canonical parenthetical or signer modifiers on matched canonical lines
        role, inline_mod = _match_canonical_regime_line(pc_mod, regime, line)
        if (
            role is not None
            and inline_mod is not None
            and inline_mod.startswith(("authority_paren_modifier:", "signer_modifier:"))
        ):
                extra_charter_detected = True
                if regime == "N3_corroborated_indirect":
                    corroboration_ambig_detected = True
                _add_contested(
                    "noncanonical_authority_parenthetical_or_signer_modifier",
                    "extra_charter_authority_modifier",
                    line_no,
                    start,
                    end,
                    line,
                    inline_mod,
                )

        # Apply general contested-authority rule families
        for flag, category, rx in _AUTHORITY_RULES:
            m = rx.search(masked)
            if not m:
                continue
            if flag == "explicit_deadlock_or_quorum_tie_stalemate":
                deadlock_detected = True
            elif flag == "dual_ledger_actor_standing_conflict":
                dual_ledger_detected = True
            elif flag in (
                "delegation_subdelegation_or_proxy_modifier",
                "suspension_appeal_or_provisional_ratification",
                "expired_or_unrenewed_charter_term",
                "retroactive_or_backdated_precedence_conflict",
                "alias_namesake_or_dual_hatted_identity_ambiguity",
            ):
                extra_charter_detected = True
                if regime == "N3_corroborated_indirect":
                    corroboration_ambig_detected = True
            elif flag in (
                "disputed_or_rival_chamber_jurisdiction",
                "conditional_or_provisional_attestation_modifier",
            ):
                extra_charter_detected = True
                if (
                    regime == "N3_corroborated_indirect"
                    or "warden" in masked.lower()
                    or "chamber" in masked.lower()
                    or "corroborat" in masked.lower()
                    or "attestation" in masked.lower()
                    or "deposition" in masked.lower()
                ):
                    corroboration_ambig_detected = True
                if flag == "disputed_or_rival_chamber_jurisdiction":
                    deadlock_detected = True
            _add_contested(
                flag,
                category,
                line_no,
                start,
                end,
                line,
                f"{flag}:{m.group(0).strip().lower()}",
            )

    contested_spans.sort(key=lambda sp: (int(sp["char_start"]), int(sp["char_end"]), sp["category"], sp["reason"]))
    authority_uncontested = (len(flags) == 0) and (len(contested_spans) == 0)
    return {
        "authority_uncontested": authority_uncontested,
        "deadlock_detected": deadlock_detected,
        "dual_ledger_conflict_detected": dual_ledger_detected,
        "extra_charter_or_modifier_detected": extra_charter_detected,
        "corroboration_ambiguity_detected": corroboration_ambig_detected,
        "flags": sorted(flags),
        "contested_spans": contested_spans,
    }


def _derive_gate_decision(
    m4_applicable: bool,
    m4_verified: bool,
    m4_verdict: str,
    completeness: Mapping[str, Any],
    authority: Mapping[str, Any],
) -> tuple[str, bool, str, str]:
    if not m4_verified:
        return (
            "ABSTAIN_VERIFICATION_FAILED",
            False,
            "ABSTAIN_DEFER_TO_GROUNDED_NEURAL",
            "underlying_m4_certificate_failed_verification",
        )
    if not m4_applicable or m4_verdict not in ("ACTIVE", "VOID"):
        return (
            "ABSTAIN_UNDERLYING_OUT_OF_SCOPE",
            False,
            "ABSTAIN_DEFER_TO_GROUNDED_NEURAL",
            "underlying_m4_out_of_scope_defer_to_charged_neural_fallback",
        )
    if not authority["authority_uncontested"]:
        return (
            "ABSTAIN_CONTESTED_AUTHORITY",
            False,
            "ABSTAIN_DEFER_TO_GROUNDED_NEURAL",
            "contested_authority_or_deadlock_detected:" + ",".join(authority["flags"]),
        )
    if not completeness["closed_world_complete"]:
        n_unp = len(completeness["unparsed_clauses"])
        return (
            "ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE",
            False,
            "ABSTAIN_DEFER_TO_GROUNDED_NEURAL",
            f"open_world_completeness_unmet:{n_unp}_unparsed_substantive_clause(s)",
        )
    return (
        "CERTIFIED_CLOSED_WORLD_COMPLETE",
        True,
        m4_verdict,
        "closed_world_complete_and_uncontested_authority_certified",
    )


def adjudicate_open_world_with_m4(
    passage: str,
    pivot_query: str,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Run read-only Mechanism-04 router + Mechanism-07 Open-World Gate and self-verify both."""
    pc_mod = _load_mech04_readonly()
    safe_p = passage if isinstance(passage, str) else ""
    safe_q = pivot_query if isinstance(pivot_query, str) and pivot_query.strip() else "<empty_query>"

    m4_cert = pc_mod.adjudicate_proof_carrying(safe_p, safe_q)
    m4_ver = pc_mod.verify_proof_carrying_certificate(safe_p, m4_cert)

    regime = str(m4_cert["regime"])
    m4_applicable = bool(m4_cert["applicable"])
    m4_verdict = str(m4_cert["verdict"])
    m4_verified = bool(
        m4_ver["certificate_verified"]
        and m4_ver["schema_valid"]
        and m4_ver["span_hashes_match"]
        and m4_ver["verdict_consistent"]
        and (not m4_applicable or m4_ver["authority_valid"])
    )

    completeness = _audit_clause_completeness(safe_p, regime, pc_mod)
    authority = _audit_authority_consistency(safe_p, regime, pc_mod)

    gate_decision, final_applicable, final_verdict, reason = _derive_gate_decision(
        m4_applicable=m4_applicable,
        m4_verified=m4_verified,
        m4_verdict=m4_verdict,
        completeness=completeness,
        authority=authority,
    )

    passage_sha = _sha256_text(safe_p)
    query_sha = _sha256_text(safe_q)
    dec_tag = {
        "CERTIFIED_CLOSED_WORLD_COMPLETE": "cert",
        "ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE": "unp",
        "ABSTAIN_CONTESTED_AUTHORITY": "auth",
        "ABSTAIN_UNDERLYING_OUT_OF_SCOPE": "oos",
        "ABSTAIN_VERIFICATION_FAILED": "vfail",
    }[gate_decision]

    gate_cert: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "certificate_id": f"owg_{dec_tag}_{passage_sha[:12]}_{query_sha[:12]}",
        "component": COMPONENT_ID,
        "passage_sha256": passage_sha,
        "pivot_query": safe_q,
        "underlying_m4_certificate_id": str(m4_cert["certificate_id"]),
        "underlying_m4_certificate_sha256": str(m4_cert["certificate_sha256"]),
        "underlying_m4_regime": regime,
        "underlying_m4_applicable": m4_applicable,
        "underlying_m4_verdict": m4_verdict,
        "gate_decision": gate_decision,
        "completeness_audit": completeness,
        "authority_consistency_audit": authority,
        "final_applicable": final_applicable,
        "final_verdict": final_verdict,
        "reason": reason,
        "verification": {
            "gate_certificate_verified": True,
            "schema_valid": True,
            "underlying_m4_verified": m4_verified,
            "span_hashes_match": True,
            "decision_consistent": True,
            "failure_reasons": [],
        },
    }
    gate_cert["certificate_sha256"] = compute_gate_certificate_sha256(gate_cert)

    gate_ver = verify_open_world_certificate(safe_p, gate_cert, m4_certificate=m4_cert)
    if not gate_ver["gate_certificate_verified"]:
        raise RuntimeError(
            f"OpenWorldGateCertificate failed mandatory self-verification: {gate_ver['failure_reasons']}"
        )
    return gate_cert, m4_cert, m4_ver


def adjudicate_open_world_gated(passage: str, pivot_query: str) -> dict[str, Any]:
    """Deterministically adjudicate `(passage, pivot_query)` via the Open-World Gate."""
    gate_cert, _, _ = adjudicate_open_world_with_m4(passage, pivot_query)
    return gate_cert


def _verify_audit_spans(
    passage: str,
    spans: Any,
    *,
    label: str,
    failure_reasons: list[str],
) -> bool:
    if not isinstance(spans, list):
        failure_reasons.append(f"span_tamper:{label}:not_a_list")
        return False
    all_ok = True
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
            failure_reasons.append(f"span_tamper:{label}[{idx}]:invalid_field_types")
            all_ok = False
            continue
        if cs < 0 or ce > p_len or cs >= ce:
            failure_reasons.append(f"span_tamper:{label}[{idx}]:offsets_out_of_bounds")
            all_ok = False
            continue
        actual = passage[cs:ce]
        if _line_number_at_offset(passage, cs) != lno:
            failure_reasons.append(f"span_tamper:{label}[{idx}]:line_no_mismatch")
            all_ok = False
        if actual != quote:
            failure_reasons.append(f"span_tamper:{label}[{idx}]:quote_mismatch")
            all_ok = False
        if _sha256_text(actual) != digest:
            failure_reasons.append(f"span_tamper:{label}[{idx}]:content_sha256_mismatch")
            all_ok = False
    return all_ok


def verify_open_world_certificate(
    passage: str,
    gate_certificate: Mapping[str, Any],
    *,
    m4_certificate: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Independently re-verify Draft 2020-12 schema, SHA-256s, M4 link, spans & gate decision."""
    failure_reasons: list[str] = []

    if not isinstance(passage, str):
        return {
            "gate_certificate_verified": False,
            "schema_valid": False,
            "underlying_m4_verified": False,
            "span_hashes_match": False,
            "decision_consistent": False,
            "failure_reasons": ["passage_not_string"],
        }
    if not isinstance(gate_certificate, Mapping):
        return {
            "gate_certificate_verified": False,
            "schema_valid": False,
            "underlying_m4_verified": False,
            "span_hashes_match": False,
            "decision_consistent": False,
            "failure_reasons": ["gate_certificate_not_mapping"],
        }

    # 1. Unconditional Draft 2020-12 JSON Schema validation
    schema_errors = validate_gate_certificate_schema(gate_certificate)
    schema_valid = len(schema_errors) == 0
    failure_reasons.extend(schema_errors)

    # 2. Passage SHA-256 and canonical Gate Certificate SHA-256 checks
    if gate_certificate.get("passage_sha256") != _sha256_text(passage):
        failure_reasons.append("passage_sha256_mismatch")
    try:
        if gate_certificate.get("certificate_sha256") != compute_gate_certificate_sha256(gate_certificate):
            failure_reasons.append("gate_certificate_sha256_mismatch")
    except (TypeError, ValueError):
        failure_reasons.append("gate_certificate_not_canonical_json")

    # 3. Independently verify every emitted audit span proof
    comp_obj = gate_certificate.get("completeness_audit")
    auth_obj = gate_certificate.get("authority_consistency_audit")
    unp_ok = _verify_audit_spans(
        passage,
        comp_obj.get("unparsed_clauses") if isinstance(comp_obj, Mapping) else None,
        label="unparsed_clauses",
        failure_reasons=failure_reasons,
    )
    con_ok = _verify_audit_spans(
        passage,
        auth_obj.get("contested_spans") if isinstance(auth_obj, Mapping) else None,
        label="contested_spans",
        failure_reasons=failure_reasons,
    )
    span_hashes_match = unp_ok and con_ok

    # 4. Independently verify underlying Mechanism-04 certificate & re-adjudicate passage
    pc_mod = _load_mech04_readonly()
    pivot_query = gate_certificate.get("pivot_query")
    underlying_m4_verified = False
    recomputed_m4: dict[str, Any] | None = None
    if isinstance(pivot_query, str) and pivot_query.strip():
        recomputed_m4 = pc_mod.adjudicate_proof_carrying(passage, pivot_query)
        recomputed_m4_ver = pc_mod.verify_proof_carrying_certificate(passage, recomputed_m4)
        recomputed_ok = bool(
            recomputed_m4_ver["certificate_verified"]
            and recomputed_m4_ver["schema_valid"]
            and recomputed_m4_ver["span_hashes_match"]
            and recomputed_m4_ver["verdict_consistent"]
            and (not recomputed_m4["applicable"] or recomputed_m4_ver["authority_valid"])
        )
        if m4_certificate is not None:
            m4_ver = pc_mod.verify_proof_carrying_certificate(passage, m4_certificate)
            provided_ok = bool(
                m4_ver["certificate_verified"]
                and m4_ver["schema_valid"]
                and m4_ver["span_hashes_match"]
                and m4_ver["verdict_consistent"]
                and (not bool(m4_certificate.get("applicable")) or m4_ver["authority_valid"])
            )
            if not provided_ok:
                failure_reasons.append("provided_m4_certificate_failed_verification")
            if m4_certificate.get("certificate_sha256") != gate_certificate.get("underlying_m4_certificate_sha256"):
                failure_reasons.append("provided_m4_sha256_mismatch_with_gate_certificate")
            if m4_certificate.get("certificate_sha256") != recomputed_m4["certificate_sha256"]:
                failure_reasons.append("provided_m4_sha256_mismatch_with_recomputed_m4")
            underlying_m4_verified = provided_ok and recomputed_ok
        else:
            underlying_m4_verified = recomputed_ok

        if gate_certificate.get("underlying_m4_certificate_sha256") != recomputed_m4["certificate_sha256"]:
            failure_reasons.append("underlying_m4_certificate_sha256_mismatch")
        if gate_certificate.get("underlying_m4_certificate_id") != recomputed_m4["certificate_id"]:
            failure_reasons.append("underlying_m4_certificate_id_mismatch")
        if gate_certificate.get("underlying_m4_regime") != recomputed_m4["regime"]:
            failure_reasons.append("underlying_m4_regime_mismatch")
        if gate_certificate.get("underlying_m4_applicable") != recomputed_m4["applicable"]:
            failure_reasons.append("underlying_m4_applicable_mismatch")
        if gate_certificate.get("underlying_m4_verdict") != recomputed_m4["verdict"]:
            failure_reasons.append("underlying_m4_verdict_mismatch")
    else:
        failure_reasons.append("invalid_pivot_query")

    # 5. Independently re-audit raw passage completeness & authority consistency
    decision_consistent = True
    if recomputed_m4 is not None:
        exp_comp = _audit_clause_completeness(passage, str(recomputed_m4["regime"]), pc_mod)
        exp_auth = _audit_authority_consistency(passage, str(recomputed_m4["regime"]), pc_mod)
        exp_dec, exp_app, exp_verdict, _ = _derive_gate_decision(
            m4_applicable=bool(recomputed_m4["applicable"]),
            m4_verified=underlying_m4_verified,
            m4_verdict=str(recomputed_m4["verdict"]),
            completeness=exp_comp,
            authority=exp_auth,
        )
        if comp_obj != exp_comp:
            decision_consistent = False
            failure_reasons.append("completeness_audit_mismatch_against_raw_passage")
        if auth_obj != exp_auth:
            decision_consistent = False
            failure_reasons.append("authority_consistency_audit_mismatch_against_raw_passage")
        if gate_certificate.get("gate_decision") != exp_dec:
            decision_consistent = False
            failure_reasons.append(f"gate_decision_mismatch:expected_{exp_dec}")
        if gate_certificate.get("final_applicable") != exp_app:
            decision_consistent = False
            failure_reasons.append("final_applicable_mismatch")
        if gate_certificate.get("final_verdict") != exp_verdict:
            decision_consistent = False
            failure_reasons.append(f"final_verdict_mismatch:expected_{exp_verdict}")
    else:
        decision_consistent = False

    # 6. Embedded verification sanity check
    emb = gate_certificate.get("verification")
    if isinstance(emb, Mapping) and (
        emb.get("gate_certificate_verified") is not True or emb.get("failure_reasons")
    ):
        failure_reasons.append("embedded_gate_verification_marked_unverified")

    gate_verified = bool(
        schema_valid
        and underlying_m4_verified
        and span_hashes_match
        and decision_consistent
        and len(failure_reasons) == 0
    )
    return {
        "gate_certificate_verified": gate_verified,
        "schema_valid": schema_valid,
        "underlying_m4_verified": underlying_m4_verified,
        "span_hashes_match": span_hashes_match,
        "decision_consistent": decision_consistent,
        "failure_reasons": failure_reasons,
    }


def _safe_m4_meta(
    m4_cert: Mapping[str, Any] | None,
) -> tuple[str | None, str | None, str | None, str | None]:
    if not isinstance(m4_cert, Mapping):
        return None, None, None, None
    cid = m4_cert.get("certificate_id")
    csha = m4_cert.get("certificate_sha256")
    reg = m4_cert.get("regime")
    verd = m4_cert.get("verdict")
    return (
        cid if isinstance(cid, str) and cid else None,
        csha if isinstance(csha, str) and HEX64_RE.match(csha) else None,
        reg if isinstance(reg, str) and reg in VALID_REGIMES else None,
        verd if isinstance(verd, str) and verd in VALID_VERDICTS else None,
    )


def _safe_m7_meta(
    gate_cert: Mapping[str, Any] | None,
) -> tuple[str | None, str | None, str | None, str | None]:
    if not isinstance(gate_cert, Mapping):
        return None, None, None, None
    cid = gate_cert.get("certificate_id")
    csha = gate_cert.get("certificate_sha256")
    dec = gate_cert.get("gate_decision")
    verd = gate_cert.get("final_verdict")
    return (
        cid if isinstance(cid, str) and cid else None,
        csha if isinstance(csha, str) and HEX64_RE.match(csha) else None,
        dec if isinstance(dec, str) and dec in VALID_GATE_DECISIONS else None,
        verd if isinstance(verd, str) and verd in VALID_VERDICTS else None,
    )


def verify_critic_override_v2(
    incumbent_status: str,
    proposed_status: str,
    passage: str,
    *,
    m4_certificate: Mapping[str, Any] | None = None,
    gate_certificate: Mapping[str, Any] | None = None,
    critic_prob: float | None = None,
) -> dict[str, Any]:
    """Composed fail-closed critic-override gate V2 requiring BOTH M4 & M7 certification."""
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

    m4_id, m4_sha, m4_reg, m4_verd = _safe_m4_meta(m4_certificate)
    m7_id, m7_sha, m7_dec, m7_verd = _safe_m7_meta(gate_certificate)

    def _emit(
        *,
        final_status: str,
        override_permitted: bool,
        decision_code: str,
        m4_ver: dict[str, Any] | None,
        m7_ver: dict[str, Any] | None,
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
            "m4_certificate_id": m4_id,
            "m4_certificate_sha256": m4_sha,
            "m4_certificate_regime": m4_reg,
            "m4_certificate_verdict": m4_verd,
            "m7_certificate_id": m7_id,
            "m7_certificate_sha256": m7_sha,
            "m7_gate_decision": m7_dec,
            "m7_final_verdict": m7_verd,
            "m4_verification": m4_ver,
            "m7_verification": m7_ver,
            "reason": reason,
        }
        errs = validate_critic_override_v2_schema(decision)
        if errs:
            raise RuntimeError(f"CriticOverrideDecisionV2 failed Draft 2020-12 schema: {errs}")
        return decision

    if proposed_status == incumbent_status:
        return _emit(
            final_status=incumbent_status,
            override_permitted=False,
            decision_code="NO_OVERRIDE_AGREEMENT",
            m4_ver=None,
            m7_ver=None,
            reason="proposed_status_matches_incumbent_no_override_needed",
        )

    if m4_certificate is None or gate_certificate is None:
        return _emit(
            final_status=incumbent_status,
            override_permitted=False,
            decision_code="VETO_REJECTED_UNVERIFIED_LOGIT",
            m4_ver=None,
            m7_ver=None,
            reason="override_rejected_missing_m4_or_m7_certificate",
        )

    pc_mod = _load_mech04_readonly()
    m4_ver = pc_mod.verify_proof_carrying_certificate(passage, m4_certificate)
    m7_ver = verify_open_world_certificate(passage, gate_certificate, m4_certificate=m4_certificate)

    m4_certified = bool(
        m4_certificate.get("applicable") is True
        and m4_ver["certificate_verified"]
        and m4_ver["authority_valid"]
        and m4_ver["span_hashes_match"]
        and m4_certificate.get("verdict") == proposed_status
        and proposed_status in ("ACTIVE", "VOID")
    )
    m7_certified = bool(
        m7_ver["gate_certificate_verified"]
        and m7_ver["schema_valid"]
        and m7_ver["underlying_m4_verified"]
        and m7_ver["span_hashes_match"]
        and m7_ver["decision_consistent"]
        and gate_certificate.get("gate_decision") == "CERTIFIED_CLOSED_WORLD_COMPLETE"
        and gate_certificate.get("final_applicable") is True
        and gate_certificate.get("final_verdict") == proposed_status
        and gate_certificate.get("underlying_m4_certificate_sha256") == m4_certificate.get("certificate_sha256")
    )

    if m4_certified and m7_certified:
        return _emit(
            final_status=proposed_status,
            override_permitted=True,
            decision_code="VETO_PERMITTED_CERTIFIED",
            m4_ver=m4_ver,
            m7_ver=m7_ver,
            reason="override_permitted_by_verified_m4_span_and_m7_open_world_gate",
        )

    # Diagnostic fail-closed rejection classification
    m4_reasons = list(m4_ver.get("failure_reasons", []))
    m7_reasons = list(m7_ver.get("failure_reasons", []))
    all_non_schema = [
        r for r in (*m4_reasons, *m7_reasons) if not r.startswith("schema:") and not r.startswith("gate_schema:")
    ]
    has_span_tamper = any(r.startswith("span_tamper:") for r in all_non_schema)
    has_m4_auth_err = any(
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
        for r in m4_reasons
        if not r.startswith("schema:")
    )

    if has_span_tamper:
        code = "VETO_REJECTED_TAMPERED_SPAN"
        msg = "override_rejected_span_offset_quote_or_hash_tampering_detected"
    elif m7_ver["gate_certificate_verified"] and gate_certificate.get("gate_decision") == "ABSTAIN_CONTESTED_AUTHORITY":
        code = "VETO_REJECTED_CONTESTED_AUTHORITY"
        msg = "override_rejected_m7_gate_detected_contested_authority_or_deadlock"
    elif (
        m7_ver["gate_certificate_verified"]
        and gate_certificate.get("gate_decision") == "ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE"
    ):
        code = "VETO_REJECTED_OPEN_WORLD_UNPARSED_CLAUSE"
        msg = "override_rejected_m7_gate_detected_unparsed_open_world_clause"
    elif (
        m7_ver["gate_certificate_verified"]
        and gate_certificate.get("gate_decision") == "ABSTAIN_UNDERLYING_OUT_OF_SCOPE"
    ) or (m4_ver["certificate_verified"] and m4_certificate.get("applicable") is False):
        code = "VETO_REJECTED_UNVERIFIED_LOGIT"
        msg = "override_rejected_out_of_scope_non_applicable_certificate"
    elif (m4_ver["schema_valid"] and m4_certificate.get("applicable") is True and not m4_ver["authority_valid"]) or has_m4_auth_err:
        code = "VETO_REJECTED_INVALID_AUTHORITY"
        msg = "override_rejected_invalid_or_unverified_m4_authority_binding"
    elif (
        m4_ver["certificate_verified"]
        and m7_ver["gate_certificate_verified"]
        and gate_certificate.get("gate_decision") == "CERTIFIED_CLOSED_WORLD_COMPLETE"
        and (gate_certificate.get("final_verdict") != proposed_status or proposed_status not in ("ACTIVE", "VOID"))
    ):
        code = "VETO_REJECTED_VERDICT_MISMATCH"
        msg = "override_rejected_certified_verdict_does_not_match_proposed_status"
    elif any("verdict_mismatch" in r or "status_verdict_inconsistent" in r for r in all_non_schema):
        code = "VETO_REJECTED_VERDICT_MISMATCH"
        msg = "override_rejected_forged_or_mismatched_certificate_verdict"
    else:
        code = "VETO_REJECTED_INVALID_CERTIFICATE"
        msg = "override_rejected_m4_or_m7_certificate_failed_integrity_or_completeness_verification"

    return _emit(
        final_status=incumbent_status,
        override_permitted=False,
        decision_code=code,
        m4_ver=m4_ver,
        m7_ver=m7_ver,
        reason=msg,
    )
