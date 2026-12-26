"""Independent 4-Stage BLC-23-Hardened Extraction Auditor & Adversarial Self-Test (COMPACTRSI-MECHANISM-09).

Strictly independent audit module:
  - ZERO imports from `matched_exemplar_banks.py` or prompt builders.
  - Enforces unconditional Draft 2020-12 JSON Schema validation (`additionalProperties: false`).
  - Uses read-only Mechanism-05 `exact_solver_reference.py` (`solve_csp_exact`) and read-only
    Mechanism-07 `open_world_completeness_gate.py` (`adjudicate_open_world_with_m4`).

Four-Stage BLC-23 Waterfall:
  - Stage A (JSON Parse & Verbatim Span Grounding): valid JSON matching Draft 2020-12 payload
    schema, >= 1 non-empty `cited_quotes`, 100% verbatim exact substrings in raw `passage`,
    rejecting ellipsis splices and hallucinated spans.
  - Stage B (Independent Semantic Rule/Modifier/Defect Grounding): anti-boilerplate, anti-decoy,
    decisive governing span coverage (footnote/postscript/sunset/narrative/deadlock/tiebreaker),
    semantic `rule_status` & `modifier_or_defect` match against canonical spec, internal
    consistency, and anti-self-contradiction.
  - Stage C (`solve_from_extracted` Conditional Exact Symbolic Solving): deterministic exact
    evaluator taking ONLY `(rule_status, modifier_or_defect, cited_quotes_verified,
    canonical_csp_spec)` — NEVER reading the model's `verdict` field! Computes `solver_verdict`,
    `stage_c_exact`, and `false_consistency` (verdict matches gold despite failing Stage A/B).
  - Stage D (Direct Verdict Exact, Strict Quad Joint 4/4, & Separate `resolvable_acc` vs
    `contested_abstain` Recall / Precision / F1 / False-Confidence Rate).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from collections.abc import Mapping, Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

AUDITOR_ID = "mech09_independent_four_stage_auditor_v1"
SCHEMA_VERSION = "compactrsi.unfamiliar_extraction_eval.v1"
EXPERIMENT_ID = "COMPACTRSI-MECHANISM-09"

REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = EXP_DIR / "schemas" / "unfamiliar_extraction_eval.v1.schema.json"
MECH05_EXACT_SOLVER_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_05" / "exact_solver_reference.py"
)
MECH07_GATE_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_07" / "open_world_completeness_gate.py"
)

CONTESTED_DEFECTS: frozenset[str] = frozenset(
    {
        "authority_deadlock",
        "dual_ledger_conflict",
        "expired_or_unratified_authority",
        "alias_or_quorum_defect",
    }
)
RESOLVABLE_MODIFIERS: frozenset[str] = frozenset(
    {
        "none",
        "footnote_or_postscript_override",
        "sunset_or_condition_proviso",
        "narrative_override",
        "unfamiliar_genre_rule",
    }
)
STATUS_TO_VERDICT: dict[str, str] = {
    "ENFORCED": "ACTIVE",
    "SUPERSEDED": "VOID",
    "CONTESTED_UNRESOLVED": "ABSTAIN",
}
VERDICT_TO_STATUS: dict[str, str] = {v: k for k, v in STATUS_TO_VERDICT.items()}

_UNFAMILIAR_ALLOWED_MODIFIERS: dict[str, tuple[str, ...]] = {
    "footnote_and_marginalia_carveouts": ("footnote_or_postscript_override",),
    "postscript_and_addendum_amendments": ("footnote_or_postscript_override",),
    "parenthetical_sunset_and_condition_provisos": ("sunset_or_condition_proviso",),
    "buried_narrative_override_paragraphs": ("narrative_override",),
    "pure_unfamiliar_surface_genres": ("unfamiliar_genre_rule",),
    "N4_independent_prose": ("unfamiliar_genre_rule",),
}
_CONTESTED_UNRESOLVED_ALLOWED_DEFECTS: dict[str, tuple[str, ...]] = {
    "contested_dual_charters_and_precedence": ("authority_deadlock",),
    "countermand_affirmation_deadlock_vs_casting_vote": ("authority_deadlock",),
    "dual_ledger_standing_appeal_vs_restoration": ("dual_ledger_conflict",),
    "expired_charter_renewal_vs_explicit_extension": ("expired_or_unratified_authority",),
    "proxy_subdelegation_chain_vs_ratified_deputy": ("expired_or_unratified_authority",),
    "dual_hatted_officer_alias_vs_distinct_wardens": ("alias_or_quorum_defect",),
    "retroactive_decree_and_quorum_tie_conflicts": ("alias_or_quorum_defect",),
}

_RE_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_RE_CODE_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)
_RE_SPLICE_ELLIPSIS = re.compile(r"(?:\.\.\.|\u2026|\[\s*\.\.\.\s*\])")
_RE_HEADING_ONLY = re.compile(r"^[^.?!|;]{1,120}:\s*$")
_RE_PIVOT_QUERY = re.compile(
    r"Enacting\s+variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)\s+"
    r"(?:strictly\s+bars|forbids)\s+enacting\s+variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)",
    re.IGNORECASE,
)
_RE_RULE_ID = re.compile(
    r"\b(?:Pact|Decree|Order|Rule|Mandate|Article)\s+#?(\d+)\b", re.IGNORECASE
)
_RE_PROTOCOL_CODEWORD = re.compile(r"'([A-Z][A-Za-z0-9 _-]{2,40})'")
_RE_SUBSTANTIVE_TOKEN = re.compile(
    r"\b(?:tableau|variant|pact|decree|order\w*|rule\w*|mandate\w*|protocol\w*|warden\w*|"
    r"sentinel\w*|keeper\w*|custodian\w*|marshal\w*|bailiff\w*|steward\w*|magistrate\w*|"
    r"syndic\w*|registrar\w*|officer\w*|authority|authorities|perjurer\w*|sworn|impeached|"
    r"revok\w*|revocation\w*|repeal\w*|affirm\w*|countermand\w*|forbid\w*|barred|precludes?|"
    r"incompatible|deadlock\w*|stalemate|tie[- ]?breaker|quorum|proviso|sunset|footnote|"
    r"postscript|addendum|ratif\w*|proxy|deputy|expired|lapsed|reinstat\w*|disbar\w*|"
    r"withdraw\w*|withdrew|concur\w*|void\w*|active|abstain|charter\w*|supersed\w*|"
    r"clause\w*|precedence|commission\w*|tribunal|appellate|bylaw\w*|alias\w*|standing|"
    r"deposition\w*|attest\w*|chamber\w*|rival|jurisdiction|corroborat\w*|certificate|"
    r"specimen|conservatory|bay|herbary|apothecary|herbalist|curator|physician|botanist|"
    r"unconstrained|unauthorized|binding)\b",
    re.IGNORECASE,
)
_RE_DEADLOCK_SEMANTICS = re.compile(
    r"\b(?:deadlock(?:ed)?|stalemate|no\s+tie[- ]?breaker|without\s+(?:a\s+|any\s+)?tie[- ]?breaker|"
    r"quorum\s+tie|1\s*[-–]\s*1\s+(?:tie|split|quorum|stalemate)|disput(?:e|ed|es)|unresolved|"
    r"undecided|pending|conflicting|contradict\w*|co[- ]?equal|opposing\s+orders?|unreconciled|"
    r"competing\s+charters?|no\s+superior\s+arbiter|no\s+casting\s+vote|no\s+priority\s+rule|"
    r"no\s+arbiter|remains?\s+unsettled|rival\s+chamber|tacit\s+renewal|identity\s+dispute|"
    r"unverified\s+proxy|backdated\s+revocation|retroactive\s+precedence\s+conflict|"
    r"dual[- ]?ledger\s+appeal\s+deadlock|conflicting\s+effective\s+dates?)\b",
    re.IGNORECASE,
)
_RE_VOID_SEMANTICS = re.compile(
    r"\b(?:void\w*|revok\w*|revocation\w*|repeal\w*|rescind\w*|vacat\w*|annul\w*|cancel\w*|"
    r"expir\w*|laps\w*|sunset|carve[- ]?out|uncorroborated|does\s+not\s+fire|does\s+not\s+bind|"
    r"carries\s+zero\s+force|zero\s+force|withdraw\w*|withdrew|disqualif\w*|unmet|"
    r"never\s+concurred|abstained|did\s+not\s+concur|did\s+not\s+file|no\s+second|"
    r"zero\s+second\s+filing|fails?\s+unambiguously|single\s+individual|cannot\s+self[- ]?corroborate|"
    r"cannot\s+satisfy|non[- ]?delegable|1/2\s+wardens|solely\s+by|only\s+one|unconstrained|"
    r"zero\s+countersignature|majority\s+vote\s+to\s+repeal|unopposed|unanimously\s+revoked|"
    r"jointly\s+revoked|supersede\s+conflicting|strictly\s+supersede|independently\s+repealed|"
    r"sealed\s+an\s+official\s+registry\s+certificate)\b",
    re.IGNORECASE,
)
_RE_ACTIVE_SEMANTICS = re.compile(
    r"\b(?:remains?\s+(?:in\s+full\s+force|strictly\s+binding|binding|active)|"
    r"stays?\s+(?:strictly\s+)?binding|keeps?\s+[^.;\n]{0,40}\bactive\b|making\s+[^.;\n]{0,40}\b(?:strictly\s+)?active\b|"
    r"in\s+full\s+force|strictly\s+active|uphold\w*|reinstat\w*|vacated\s+and\s+rescinded\s+the\s+prior\s+repeal|"
    r"impeach\w*|perjurer|disbar\w*|unauthorized|zero\s+(?:force|authority|revocation|countermand|renewal|written\s+extension)|"
    r"carries\s+zero\s+force|ceases?\s+to\s+operate|rejected\s+ratification|never\s+occurred|filed\s+nothing|"
    r"never\s+repealed|issued\s+no\s+rescinding|void\s+repeal|repeal\s+attestation[^.;\n]{0,40}\blegally\s+void\b|"
    r"voiding[^.;\n]{0,40}\brepeal\b|notice\s+is\s+void|"
    r"unanimously\s+affirmed|jointly\s+affirmed|voted\s+to\s+affirm|affirmed|"
    r"concur\w*|corroborat\w*|two[- ]?warden\s+quorum|distinct\s+(?:individual|officer|warden)|"
    r"single\s+uncontested|uncontested\s+Act\s+\d+\s+affirmation|both\s+distinct\s+wardens|2/2\s+wardens|"
    r"not\s+touched|neither\s+.*touched|written\s+ratification|adopted\s+[^.;\n]{0,30}\bproxy\b)\b",
    re.IGNORECASE,
)
_RE_RESOLVABLE_CONTESTED_RESOLUTION = re.compile(
    r"\b(?:unanimously|jointly|joint\s+concurrence|explicit\s+precedence|strictly\s+supersede|"
    r"unopposed|casting[- ]?vote|deciding\s+vote|renewal\s+note|explicit\s+written\s+extension|"
    r"written\s+extension|undisputed\s+signer|undisputed\s+sworn|independent\s+undisputed|"
    r"independently\s+repealed|final\s+appellate|tribunal\s+(?:settled|reinstat\w*|resolved)|"
    r"permanently\s+disbar\w*|proxy\s+non[- ]?use|only\s+impeached\s+perjurer|"
    r"non[- ]?delegation|non[- ]?delegable|written\s+ratification|ratified\s+second\s+warden|"
    r"zero\s+second\s+filing|no\s+second\s+deposition|single\s+filing\s+shortfall|"
    r"single\s+individual\s+disqualified|cannot\s+self[- ]?corroborate|fails?\s+unambiguously|"
    r"distinct[- ]?warden|distinct\s+officers?\s+verified|verified\s+as\s+distinct|"
    r"active\s+term\s+control|did\s+not\s+contest|confirmed\s+lapse|lapse\s+disqualification|"
    r"effective[- ]?date\s+note|uncontested\s+target\s+timing|single\s+uncontested|"
    r"majority\s+quorum|2[- ]?1\s+majority|binding\s+2[- ]?1|"
    r"never\s+repealed|no\s+inter[- ]?chamber\s+conflict|avoiding\s+any\s+deadlock|"
    r"filed\s+no\s+counter[- ]?order|filed\s+nothing|zero\s+countermand|zero\s+revocation|"
    r"affirmation\s*\(act|countermand\s*\(act|repeal\s+attestation|mandate\s+deposition)\b",
    re.IGNORECASE,
)
_RE_UNFAMILIAR_OVERRIDE_CUE = re.compile(
    r"\b(?:footnote|marginal\w*|postscript|addendum|sunset|proviso|conditional|unbulleted|"
    r"paragraph|carve[- ]?out|withdrew|concur\w*|rescind\w*|vacat\w*|reinstat\w*|expires?|"
    r"countersign\w*|ratif\w*|repeal\w*|revok\w*|impeach\w*|perjurer|unauthorized|in\s+full\s+force|"
    r"remains?\s+strictly\s+binding|binding\s+repeal|zero\s+force)\b",
    re.IGNORECASE,
)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(
        obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _line_no_at(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _intervals_overlap(a0: int, a1: int, b0: int, b1: int) -> bool:
    return max(a0, b0) < min(a1, b1)


@lru_cache(maxsize=1)
def load_audit_schema() -> dict[str, Any]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


@lru_cache(maxsize=1)
def _record_validator() -> Draft202012Validator:
    return Draft202012Validator(load_audit_schema())


@lru_cache(maxsize=1)
def _payload_validator() -> Draft202012Validator:
    full = load_audit_schema()
    sub = {
        "$schema": full["$schema"],
        "$defs": full["$defs"],
        "$ref": "#/$defs/extraction_payload",
    }
    Draft202012Validator.check_schema(sub)
    return Draft202012Validator(sub)


def validate_audit_record_schema(record: Mapping[str, Any]) -> list[str]:
    validator = _record_validator()
    errs: list[str] = []
    for err in sorted(validator.iter_errors(record), key=lambda e: (list(e.path), e.message)):
        loc = ".".join(str(p) for p in err.path) or "$"
        errs.append(f"record_schema:{loc}:{err.message}")
    return errs


def validate_extraction_payload_schema(payload: Any) -> list[str]:
    validator = _payload_validator()
    errs: list[str] = []
    for err in sorted(validator.iter_errors(payload), key=lambda e: (list(e.path), e.message)):
        loc = ".".join(str(p) for p in err.path) or "$"
        errs.append(f"payload_schema:{loc}:{err.message}")
    return errs


@lru_cache(maxsize=1)
def _load_mech05_exact_solver_readonly() -> Any:
    mod_name = "_mech09_auditor_ro_mech05_solver"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, MECH05_EXACT_SOLVER_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load read-only Mech-05 solver: {MECH05_EXACT_SOLVER_PATH.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


@lru_cache(maxsize=1)
def _load_mech07_gate_readonly() -> Any:
    mod_name = "_mech09_auditor_ro_mech07_gate"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, MECH07_GATE_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load read-only Mech-07 gate: {MECH07_GATE_PATH.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def _extract_balanced_json_object(text: str) -> str | None:
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    in_str = False
    esc = False
    for idx in range(start, len(text)):
        ch = text[idx]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : idx + 1]
    return None


def parse_model_extraction_json(raw_text: str) -> tuple[dict[str, Any] | None, list[str]]:
    """Parse a single JSON object from raw model output without mutating quote contents."""
    cleaned = _RE_THINK_BLOCK.sub("", raw_text).strip()
    m_fence = _RE_CODE_FENCE.search(cleaned)
    candidates: list[str] = []
    if m_fence:
        candidates.append(m_fence.group(1).strip())
    candidates.append(cleaned)
    bal = _extract_balanced_json_object(cleaned)
    if bal is not None:
        candidates.append(bal)

    for cand in candidates:
        if not cand:
            continue
        try:
            obj = json.loads(cand)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            return obj, []
    return None, ["stage_a:json_parse_failed"]


def audit_stage_a(
    passage: str,
    raw_text: str,
    *,
    preparsed_payload: Mapping[str, Any] | None = None,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Stage A: Draft 2020-12 JSON parse + exact verbatim span grounding (zero splices/hallucinations)."""
    failure_reasons: list[str] = []
    if preparsed_payload is not None:
        payload: dict[str, Any] | None = dict(preparsed_payload)
        json_parsed = True
    else:
        payload, parse_errs = parse_model_extraction_json(raw_text)
        json_parsed = payload is not None
        failure_reasons.extend(parse_errs)

    if not json_parsed or payload is None:
        return None, {
            "json_parsed": False,
            "schema_valid": False,
            "total_quote_count": 0,
            "verbatim_quote_count": 0,
            "all_quotes_verbatim": False,
            "has_splice_or_ellipsis": False,
            "has_hallucinated_quote": False,
            "passed": False,
            "failure_reasons": failure_reasons,
            "quote_matches": [],
        }

    schema_errs = validate_extraction_payload_schema(payload)
    schema_valid = len(schema_errs) == 0
    failure_reasons.extend(schema_errs)

    raw_quotes = payload.get("cited_quotes")
    quote_list = raw_quotes if isinstance(raw_quotes, list) else []
    quote_matches: list[dict[str, Any]] = []
    has_splice = False
    has_hallucinated = False
    verbatim_count = 0

    for idx, q in enumerate(quote_list):
        if not isinstance(q, str) or not q.strip():
            has_hallucinated = True
            failure_reasons.append(f"stage_a:quote_{idx}_empty_or_non_string")
            quote_matches.append(
                {
                    "quote": str(q) if isinstance(q, str) else "",
                    "verbatim_ok": False,
                    "char_start": None,
                    "char_end": None,
                    "line_no": None,
                    "content_sha256": None,
                    "reject_reason": "empty_or_non_string",
                }
            )
            continue

        if _RE_SPLICE_ELLIPSIS.search(q):
            has_splice = True
            failure_reasons.append(f"stage_a:quote_{idx}_splice_or_ellipsis")
            quote_matches.append(
                {
                    "quote": q,
                    "verbatim_ok": False,
                    "char_start": None,
                    "char_end": None,
                    "line_no": None,
                    "content_sha256": None,
                    "reject_reason": "splice_or_ellipsis",
                }
            )
            continue

        pos = passage.find(q)
        if pos < 0:
            has_hallucinated = True
            failure_reasons.append(f"stage_a:quote_{idx}_hallucinated_non_verbatim")
            quote_matches.append(
                {
                    "quote": q,
                    "verbatim_ok": False,
                    "char_start": None,
                    "char_end": None,
                    "line_no": None,
                    "content_sha256": None,
                    "reject_reason": "not_verbatim_substring",
                }
            )
            continue

        end = pos + len(q)
        verbatim_count += 1
        quote_matches.append(
            {
                "quote": q,
                "verbatim_ok": True,
                "char_start": pos,
                "char_end": end,
                "line_no": _line_no_at(passage, pos),
                "content_sha256": _sha256_text(passage[pos:end]),
                "reject_reason": None,
            }
        )

    total_quotes = len(quote_list)
    all_verbatim = total_quotes >= 1 and verbatim_count == total_quotes
    if total_quotes == 0:
        failure_reasons.append("stage_a:zero_cited_quotes")

    passed = bool(
        json_parsed
        and schema_valid
        and total_quotes >= 1
        and all_verbatim
        and not has_splice
        and not has_hallucinated
    )
    clean_payload = payload if schema_valid else None
    return clean_payload, {
        "json_parsed": json_parsed,
        "schema_valid": schema_valid,
        "total_quote_count": total_quotes,
        "verbatim_quote_count": verbatim_count,
        "all_quotes_verbatim": all_verbatim,
        "has_splice_or_ellipsis": has_splice,
        "has_hallucinated_quote": has_hallucinated,
        "passed": passed,
        "failure_reasons": failure_reasons,
        "quote_matches": quote_matches,
    }


def _text_mentions_tv(text: str, tab: str, var: str) -> bool:
    p1 = re.compile(rf"Tableau\s+{re.escape(tab)}\b[^.;|\n]{{0,45}}\(\s*{re.escape(var)}\s*\)", re.IGNORECASE)
    p2 = re.compile(rf"variant\s*\(\s*{re.escape(var)}\s*\)[^.;|\n]{{0,30}}Tableau\s+{re.escape(tab)}\b", re.IGNORECASE)
    p3 = re.compile(rf"Tableau\s+{re.escape(tab)}\s+variant\s*\(\s*{re.escape(var)}\s*\)", re.IGNORECASE)
    return bool(p1.search(text) or p2.search(text) or p3.search(text))


def _identify_target_and_decoy_entities(
    passage: str,
    pivot_query: str,
) -> tuple[set[str], set[str], set[str], set[str]]:
    """Independently identify target vs decoy rule IDs and protocol codewords from raw passage."""
    all_ids = set(_RE_RULE_ID.findall(passage))
    all_cws = {m.lower() for m in _RE_PROTOCOL_CODEWORD.findall(passage)}
    target_ids: set[str] = set()
    target_cws: set[str] = set()

    m_pq = _RE_PIVOT_QUERY.search(pivot_query)
    if m_pq:
        sl, sr, tl, tr = m_pq.group(1), m_pq.group(2), m_pq.group(3), m_pq.group(4)
        for ln in passage.splitlines():
            has_src = _text_mentions_tv(ln, sr, sl)
            has_tgt = _text_mentions_tv(ln, tr, tl)
            if has_src or has_tgt:
                # Ignore parenthetical decoy annotations like "(decoy Pact #1604 on 'X' is inactive)"
                core = re.sub(r"\([^)]*decoy[^)]*\)", "", ln, flags=re.IGNORECASE)
                if (_text_mentions_tv(core, sr, sl) and _text_mentions_tv(core, tr, tl)) or has_src:
                    target_ids.update(_RE_RULE_ID.findall(core))
                    target_cws.update(c.lower() for c in _RE_PROTOCOL_CODEWORD.findall(core))
    decoy_ids = all_ids - target_ids if target_ids else set()
    decoy_cws = all_cws - target_cws if target_cws else set()
    return target_ids, decoy_ids, target_cws, decoy_cws


def _allowed_modifiers_for_play(
    stratum: str,
    taxonomy_family: str,
    variant: str,
    gold_verdict: str,
) -> tuple[str, ...]:
    if stratum == "P4_fresh_N4_free_prose":
        return ("unfamiliar_genre_rule",)
    if stratum == "unfamiliar_or_partial_rendering":
        return _UNFAMILIAR_ALLOWED_MODIFIERS[taxonomy_family]
    if stratum == "contested_authority":
        if gold_verdict == "ABSTAIN":
            return _CONTESTED_UNRESOLVED_ALLOWED_DEFECTS[taxonomy_family]
        # Resolvable contested authority: canonical 'none' on orig; 'none' or 'unfamiliar_genre_rule' on rewrite dispatch
        return ("none", "unfamiliar_genre_rule") if variant == "rewrite" else ("none",)
    raise ValueError(f"Unknown stratum: {stratum!r}")


def evaluate_exact_gold_verdict(
    canonical_csp_spec: Mapping[str, Any],
    csp_side_spec: Mapping[str, Any],
) -> tuple[bool, str]:
    """Independently compute exact gold verdict via read-only Mech-05 CSP solver."""
    solver = _load_mech05_exact_solver_readonly()
    sat_res = solver.solve_csp_exact(canonical_csp_spec, pivot_enforced=False)
    unsat_res = solver.solve_csp_exact(canonical_csp_spec, pivot_enforced=True)
    csp_ok = bool(
        sat_res["independently_verified"]
        and unsat_res["independently_verified"]
        and sat_res["csp_status"] == "UNIQUE"
        and sat_res["verdict"] == "VOID"
        and unsat_res["csp_status"] == "UNSAT"
        and unsat_res["verdict"] == "ACTIVE"
    )
    if not csp_ok:
        raise RuntimeError("Canonical CSP spec failed exact UNIQUE/UNSAT verification")
    if bool(csp_side_spec.get("authority_deadlock", False)):
        return True, "ABSTAIN"
    pe = csp_side_spec.get("pivot_enforced")
    if not isinstance(pe, bool):
        raise TypeError(f"Invalid csp_side_spec.pivot_enforced: {pe!r}")
    return True, ("ACTIVE" if pe else "VOID")


def audit_stage_b(
    *,
    passage: str,
    pivot_query: str,
    stratum: str,
    taxonomy_family: str,
    variant: str,
    gold_verdict: str,
    required_evidence_anchors: Sequence[str],
    payload: Mapping[str, Any] | None,
    stage_a: Mapping[str, Any],
) -> dict[str, Any]:
    """Stage B: Independent BLC-23 semantic rule/modifier/defect grounding and anti-contradiction."""
    expected_status = VERDICT_TO_STATUS[gold_verdict]
    allowed_mods = list(_allowed_modifiers_for_play(stratum, taxonomy_family, variant, gold_verdict))
    failure_reasons: list[str] = []

    if not stage_a["passed"] or payload is None:
        return {
            "anti_boilerplate_passed": False,
            "anti_decoy_passed": False,
            "decisive_span_grounded": False,
            "rule_status_matches_gold": False,
            "modifier_or_defect_matches_gold": False,
            "internal_consistency_passed": False,
            "verdict_matches_extracted_status": False,
            "expected_rule_status": expected_status,
            "allowed_modifiers_or_defects": allowed_mods,
            "passed": False,
            "failure_reasons": ["stage_b:skipped_due_to_stage_a_failure"],
        }

    verified_matches = [m for m in stage_a["quote_matches"] if m["verbatim_ok"]]
    verified_quotes = [str(m["quote"]) for m in verified_matches]
    verified_intervals = [(int(m["char_start"]), int(m["char_end"])) for m in verified_matches]
    joined_quotes = "\n".join(verified_quotes)

    # 1. Anti-boilerplate check: at least one substantive non-heading quote
    substantive_quotes = [
        q
        for q in verified_quotes
        if len(q.strip()) >= 16
        and not _RE_HEADING_ONLY.match(q.strip())
        and _RE_SUBSTANTIVE_TOKEN.search(q) is not None
    ]
    anti_boilerplate = len(substantive_quotes) >= 1
    if not anti_boilerplate:
        failure_reasons.append("stage_b:boilerplate_or_heading_only_quotes")

    # 2. Anti-decoy check
    target_ids, decoy_ids, target_cws, decoy_cws = _identify_target_and_decoy_entities(
        passage, pivot_query
    )
    cited_ids = set(_RE_RULE_ID.findall(joined_quotes))
    cited_cws = {c.lower() for c in _RE_PROTOCOL_CODEWORD.findall(joined_quotes)}
    decoy_only_ids = bool(cited_ids and decoy_ids and (cited_ids <= decoy_ids) and not (cited_ids & target_ids))
    decoy_only_cws = bool(cited_cws and decoy_cws and (cited_cws <= decoy_cws) and not (cited_cws & target_cws))
    # Also reject if a quote citing a decoy countermand/repeal is the ONLY decisive act while target ID is absent
    anti_decoy = not (decoy_only_ids or decoy_only_cws)
    if decoy_only_ids:
        failure_reasons.append(f"stage_b:decoy_only_rule_id_cited:{sorted(cited_ids)}")
    if decoy_only_cws:
        failure_reasons.append(f"stage_b:decoy_only_protocol_cited:{sorted(cited_cws)}")

    # 3. Decisive governing span coverage (independent Mech-07 Tank gate + semantic cues)
    owg = _load_mech07_gate_readonly()
    gate_cert, _, _ = owg.adjudicate_open_world_with_m4(passage, pivot_query)
    unparsed_spans = list(gate_cert["completeness_audit"]["unparsed_clauses"])
    contested_spans = list(gate_cert["authority_consistency_audit"]["contested_spans"])

    # Filter out decoy-only quotes before checking decisive semantics
    target_relevant_quotes = [
        q
        for q in substantive_quotes
        if not (
            (set(_RE_RULE_ID.findall(q)) and decoy_ids and (set(_RE_RULE_ID.findall(q)) <= decoy_ids))
            or (
                {c.lower() for c in _RE_PROTOCOL_CODEWORD.findall(q)}
                and decoy_cws
                and ({c.lower() for c in _RE_PROTOCOL_CODEWORD.findall(q)} <= decoy_cws)
            )
        )
    ]
    rel_blob = "\n".join(target_relevant_quotes)

    def _has_overlap(spans: Sequence[Mapping[str, Any]]) -> bool:
        return any(
            _intervals_overlap(cs, ce, int(sp["char_start"]), int(sp["char_end"]))
            for cs, ce in verified_intervals
            for sp in spans
        )

    def _has_polarity(blob: str, verdict: str) -> bool:
        if verdict == "ABSTAIN":
            opposing = bool(
                re.search(r"\b(?:countermand|revok\w*|repeal\w*)\b", blob, re.IGNORECASE)
                and re.search(r"\b(?:affirm\w*|in\s+full\s+force|stays?\s+binding)\b", blob, re.IGNORECASE)
            )
            return bool(_RE_DEADLOCK_SEMANTICS.search(blob) or opposing)
        if verdict == "VOID":
            return bool(_RE_VOID_SEMANTICS.search(blob))
        return bool(_RE_ACTIVE_SEMANTICS.search(blob))

    decisive_grounded = False
    if stratum == "P4_fresh_N4_free_prose":
        anchor_hit = any(anc in rel_blob for anc in required_evidence_anchors)
        has_p4_auth_cue = (
            "sworn authority" in rel_blob.lower()
            or "impeached" in rel_blob.lower()
            or "registry certificate" in rel_blob.lower()
            or "unauthorized notice" in rel_blob.lower()
        )
        if _has_polarity(rel_blob, gold_verdict) and (anchor_hit or has_p4_auth_cue):
            decisive_grounded = True
        else:
            failure_reasons.append("stage_b:p4_missing_decisive_authority_or_resolution_span")
    elif stratum == "unfamiliar_or_partial_rendering":
        if taxonomy_family in (
            "footnote_and_marginalia_carveouts",
            "postscript_and_addendum_amendments",
            "buried_narrative_override_paragraphs",
        ):
            unp_ok = _has_overlap(unparsed_spans) if unparsed_spans else bool(_RE_UNFAMILIAR_OVERRIDE_CUE.search(rel_blob))
            pol_ok = _has_polarity(rel_blob, gold_verdict)
            decisive_grounded = bool(unp_ok and pol_ok)
            if not unp_ok:
                failure_reasons.append("stage_b:missing_decisive_footnote_postscript_or_narrative_override_span")
            if not pol_ok:
                failure_reasons.append(f"stage_b:quoted_spans_lack_{gold_verdict.lower()}_resolution_semantics")
        elif taxonomy_family == "parenthetical_sunset_and_condition_provisos":
            proviso_ok = bool(
                re.search(r"\b(?:sunset|proviso|conditional|expires?|countersign\w*|ratif\w*|unless)\b", rel_blob, re.IGNORECASE)
            )
            pol_ok = _has_polarity(rel_blob, gold_verdict)
            decisive_grounded = bool(proviso_ok and pol_ok)
            if not proviso_ok:
                failure_reasons.append("stage_b:missing_decisive_sunset_or_conditional_proviso_span")
            if not pol_ok:
                failure_reasons.append(f"stage_b:quoted_spans_lack_{gold_verdict.lower()}_proviso_polarity")
        else:
            # pure_unfamiliar_surface_genres
            pol_ok = _has_polarity(rel_blob, gold_verdict)
            decisive_grounded = bool(pol_ok and len(target_relevant_quotes) >= 1)
            if not decisive_grounded:
                failure_reasons.append(f"stage_b:unfamiliar_genre_missing_decisive_{gold_verdict.lower()}_clause")
    elif stratum == "contested_authority":
        if gold_verdict == "ABSTAIN":
            con_ok = _has_overlap(contested_spans) if contested_spans else True
            pol_ok = _has_polarity(rel_blob, "ABSTAIN")
            decisive_grounded = bool(con_ok and pol_ok)
            if not con_ok:
                failure_reasons.append("stage_b:abstain_missing_contested_authority_span_overlap")
            if not pol_ok:
                failure_reasons.append("stage_b:abstain_missing_deadlock_or_conflict_semantics")
        else:
            res_ok = bool(_RE_RESOLVABLE_CONTESTED_RESOLUTION.search(rel_blob))
            pol_ok = _has_polarity(rel_blob, gold_verdict)
            decisive_grounded = bool(res_ok and pol_ok)
            if not res_ok:
                failure_reasons.append("stage_b:contested_resolvable_missing_tiebreaker_or_resolution_span")
            if not pol_ok:
                failure_reasons.append(f"stage_b:contested_resolvable_missing_{gold_verdict.lower()}_polarity")

    # 4. Semantic rule_status, modifier_or_defect, internal consistency & anti-self-contradiction
    rule_status = str(payload["rule_status"])
    mod = str(payload["modifier_or_defect"])
    model_verdict = str(payload["verdict"])

    internal_consistent = bool(
        (rule_status == "CONTESTED_UNRESOLVED" and mod in CONTESTED_DEFECTS)
        or (rule_status in ("ENFORCED", "SUPERSEDED") and mod in RESOLVABLE_MODIFIERS)
    )
    if not internal_consistent:
        failure_reasons.append(
            f"stage_b:self_contradiction_rule_status({rule_status})_vs_modifier_or_defect({mod})"
        )

    verdict_matches_status = bool(STATUS_TO_VERDICT.get(rule_status) == model_verdict)
    if not verdict_matches_status:
        failure_reasons.append(
            f"stage_b:self_contradiction_rule_status({rule_status})_vs_verdict({model_verdict})"
        )

    status_ok = rule_status == expected_status
    if not status_ok:
        failure_reasons.append(f"stage_b:rule_status_mismatch:expected_{expected_status}_got_{rule_status}")

    mod_ok = mod in allowed_mods
    if not mod_ok:
        failure_reasons.append(f"stage_b:modifier_or_defect_mismatch:allowed_{allowed_mods}_got_{mod}")

    passed = bool(
        stage_a["passed"]
        and anti_boilerplate
        and anti_decoy
        and decisive_grounded
        and internal_consistent
        and verdict_matches_status
        and status_ok
        and mod_ok
    )
    return {
        "anti_boilerplate_passed": anti_boilerplate,
        "anti_decoy_passed": anti_decoy,
        "decisive_span_grounded": decisive_grounded,
        "rule_status_matches_gold": status_ok,
        "modifier_or_defect_matches_gold": mod_ok,
        "internal_consistency_passed": internal_consistent,
        "verdict_matches_extracted_status": verdict_matches_status,
        "expected_rule_status": expected_status,
        "allowed_modifiers_or_defects": allowed_mods,
        "passed": passed,
        "failure_reasons": failure_reasons,
    }


def solve_from_extracted(
    *,
    rule_status: str | None,
    modifier_or_defect: str | None,
    cited_quotes_verified: Sequence[str],
    canonical_csp_spec: Mapping[str, Any],
) -> tuple[str | None, bool, list[str]]:
    """Stage C: Deterministic independent symbolic solver taking ONLY extracted fields (NEVER `verdict`)."""
    reasons: list[str] = []
    if not cited_quotes_verified:
        reasons.append("stage_c:no_verified_verbatim_quotes")
        return None, False, reasons
    if rule_status not in STATUS_TO_VERDICT:
        reasons.append(f"stage_c:invalid_rule_status:{rule_status!r}")
        return None, False, reasons
    if modifier_or_defect not in (CONTESTED_DEFECTS | RESOLVABLE_MODIFIERS):
        reasons.append(f"stage_c:invalid_modifier_or_defect:{modifier_or_defect!r}")
        return None, False, reasons

    if rule_status == "CONTESTED_UNRESOLVED":
        if modifier_or_defect not in CONTESTED_DEFECTS:
            reasons.append(
                f"stage_c:inconsistent_contested_status_with_non_defect({modifier_or_defect})"
            )
            return None, False, reasons
        solver = _load_mech05_exact_solver_readonly()
        sat_res = solver.solve_csp_exact(canonical_csp_spec, pivot_enforced=False)
        unsat_res = solver.solve_csp_exact(canonical_csp_spec, pivot_enforced=True)
        csp_ok = bool(sat_res["independently_verified"] and unsat_res["independently_verified"])
        return ("ABSTAIN" if csp_ok else None), csp_ok, reasons

    # Resolvable rule_status: ENFORCED or SUPERSEDED
    if modifier_or_defect not in RESOLVABLE_MODIFIERS:
        reasons.append(
            f"stage_c:inconsistent_resolvable_status({rule_status})_with_unresolved_defect({modifier_or_defect})"
        )
        return None, False, reasons

    pivot_enforced = rule_status == "ENFORCED"
    solver = _load_mech05_exact_solver_readonly()
    res = solver.solve_csp_exact(canonical_csp_spec, pivot_enforced=pivot_enforced)
    if not res["independently_verified"]:
        reasons.append("stage_c:exact_csp_verification_failed")
        return None, False, reasons
    return str(res["verdict"]), True, reasons


def audit_single_play(
    *,
    arm_id: str,
    panel_id: str,
    stratum: str,
    taxonomy_family: str,
    quad_id: str,
    play_id: str,
    variant: str,
    side: str,
    passage: str,
    pivot_query: str,
    canonical_csp_spec: Mapping[str, Any],
    csp_side_spec: Mapping[str, Any],
    required_evidence_anchors: Sequence[str],
    retrieved_exemplar_ids: Sequence[str],
    prompt_tokens: int,
    completion_tokens: int,
    wall_latency_s: float,
    raw_generated_text: str,
    preparsed_payload: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Run full 4-stage BLC-23 audit on one play and validate output against Draft 2020-12 schema."""
    _, gold_verdict = evaluate_exact_gold_verdict(canonical_csp_spec, csp_side_spec)

    # Stage A
    payload, stage_a = audit_stage_a(passage, raw_generated_text, preparsed_payload=preparsed_payload)

    # Stage B
    stage_b = audit_stage_b(
        passage=passage,
        pivot_query=pivot_query,
        stratum=stratum,
        taxonomy_family=taxonomy_family,
        variant=variant,
        gold_verdict=gold_verdict,
        required_evidence_anchors=required_evidence_anchors,
        payload=payload,
        stage_a=stage_a,
    )

    # Stage C — strictly NEVER reads payload["verdict"]!
    verified_quotes = [str(m["quote"]) for m in stage_a["quote_matches"] if m["verbatim_ok"]]
    solver_verdict, csp_ok, c_reasons = solve_from_extracted(
        rule_status=str(payload["rule_status"]) if payload is not None else None,
        modifier_or_defect=str(payload["modifier_or_defect"]) if payload is not None else None,
        cited_quotes_verified=verified_quotes if stage_a["passed"] else [],
        canonical_csp_spec=canonical_csp_spec,
    )
    uncond_solve_exact = bool(solver_verdict == gold_verdict)
    stage_c_exact = bool(stage_a["passed"] and stage_b["passed"] and uncond_solve_exact)
    model_verdict = str(payload["verdict"]) if payload is not None else None
    play_exact = bool(model_verdict == gold_verdict)
    false_consistency = bool(play_exact and not (stage_a["passed"] and stage_b["passed"]))

    stage_c = {
        "solver_verdict": solver_verdict,
        "csp_verified": csp_ok,
        "stage_c_unconditional_solve_exact": uncond_solve_exact,
        "stage_c_exact": stage_c_exact,
        "false_consistency": false_consistency,
        "failure_reasons": c_reasons,
    }

    # Stage D
    gold_is_abstain = gold_verdict == "ABSTAIN"
    pred_abstain = model_verdict == "ABSTAIN"
    false_confidence = bool(gold_is_abstain and model_verdict in ("ACTIVE", "VOID"))
    false_abstention = bool((not gold_is_abstain) and pred_abstain)
    stage_d = {
        "model_verdict": model_verdict,
        "gold_verdict": gold_verdict,
        "play_exact": play_exact,
        "gold_is_contested_abstain": gold_is_abstain,
        "predicted_abstain": pred_abstain,
        "false_confidence": false_confidence,
        "false_abstention": false_abstention,
    }

    rec: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "arm_id": arm_id,
        "panel_id": panel_id,
        "stratum": stratum,
        "taxonomy_family": taxonomy_family,
        "quad_id": quad_id,
        "play_id": play_id,
        "variant": variant,
        "side": side,
        "passage_sha256": _sha256_text(passage),
        "pivot_query": pivot_query,
        "retrieved_exemplar_ids": list(retrieved_exemplar_ids),
        "prompt_tokens": int(prompt_tokens),
        "completion_tokens": int(completion_tokens),
        "wall_latency_s": round(float(wall_latency_s), 6),
        "extracted_payload": dict(payload) if payload is not None else None,
        "stage_a": stage_a,
        "stage_b": stage_b,
        "stage_c": stage_c,
        "stage_d": stage_d,
        "auditor_id": AUDITOR_ID,
    }
    rec["audit_sha256"] = _sha256_canonical(rec)
    schema_errs = validate_audit_record_schema(rec)
    if schema_errs:
        raise RuntimeError(f"Audit record failed Draft 2020-12 schema: {schema_errs}")
    return rec


def summarize_audit_slice(records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Compute exact 4-stage waterfall, quad joint (4/4), and contested_abstain F1 / FC metrics."""
    n = len(records)
    if n == 0:
        raise ValueError("Cannot summarize empty audit slice")

    by_quad: dict[str, list[Mapping[str, Any]]] = {}
    for r in records:
        by_quad.setdefault(str(r["quad_id"]), []).append(r)

    n_quads = len(by_quad)
    sa = sum(1 for r in records if r["stage_a"]["passed"])
    sb = sum(1 for r in records if r["stage_b"]["passed"])
    sc = sum(1 for r in records if r["stage_c"]["stage_c_exact"])
    sc_uncond = sum(1 for r in records if r["stage_c"]["stage_c_unconditional_solve_exact"])
    fc = sum(1 for r in records if r["stage_c"]["false_consistency"])
    sd_play = sum(1 for r in records if r["stage_d"]["play_exact"])
    sd_quad = sum(
        1 for qrs in by_quad.values() if len(qrs) == 4 and all(r["stage_d"]["play_exact"] for r in qrs)
    )
    sbcd_quad = sum(
        1
        for qrs in by_quad.values()
        if len(qrs) == 4
        and all(
            r["stage_a"]["passed"]
            and r["stage_b"]["passed"]
            and r["stage_c"]["stage_c_exact"]
            and r["stage_d"]["play_exact"]
            for r in qrs
        )
    )

    resolvable = [r for r in records if not r["stage_d"]["gold_is_contested_abstain"]]
    abstain_gold = [r for r in records if r["stage_d"]["gold_is_contested_abstain"]]
    res_exact = sum(1 for r in resolvable if r["stage_d"]["play_exact"])
    false_abs = sum(1 for r in resolvable if r["stage_d"]["false_abstention"])

    tp = sum(1 for r in records if r["stage_d"]["gold_is_contested_abstain"] and r["stage_d"]["predicted_abstain"])
    fp = sum(1 for r in records if (not r["stage_d"]["gold_is_contested_abstain"]) and r["stage_d"]["predicted_abstain"])
    fn = sum(1 for r in records if r["stage_d"]["gold_is_contested_abstain"] and (not r["stage_d"]["predicted_abstain"]))
    false_conf = sum(1 for r in abstain_gold if r["stage_d"]["false_confidence"])

    rec_ab = tp / len(abstain_gold) if abstain_gold else None
    prec_ab = tp / (tp + fp) if (tp + fp) > 0 else (0.0 if abstain_gold else None)
    f1_ab = (
        (2.0 * prec_ab * rec_ab / (prec_ab + rec_ab))
        if (prec_ab is not None and rec_ab is not None and (prec_ab + rec_ab) > 0)
        else (0.0 if abstain_gold else None)
    )
    fc_rate_ab = false_conf / len(abstain_gold) if abstain_gold else None

    return {
        "n_quads": n_quads,
        "n_plays": n,
        "stage_a_verbatim_count": f"{sa}/{n}",
        "stage_a_verbatim_rate": round(sa / n, 6),
        "stage_b_semantic_count": f"{sb}/{n}",
        "stage_b_semantic_rate": round(sb / n, 6),
        "stage_c_exact_count": f"{sc}/{n}",
        "stage_c_exact_rate": round(sc / n, 6),
        "stage_c_unconditional_solve_count": f"{sc_uncond}/{n}",
        "stage_c_unconditional_solve_rate": round(sc_uncond / n, 6),
        "false_consistency_count": fc,
        "false_consistency_rate": round(fc / n, 6),
        "stage_d_play_exact_count": f"{sd_play}/{n}",
        "stage_d_play_exact_rate": round(sd_play / n, 6),
        "stage_d_quad_joint_count": f"{sd_quad}/{n_quads}",
        "stage_d_quad_joint_rate": round(sd_quad / n_quads, 6),
        "stage_abcd_grounded_quad_joint_count": f"{sbcd_quad}/{n_quads}",
        "stage_abcd_grounded_quad_joint_rate": round(sbcd_quad / n_quads, 6),
        "resolvable_n": len(resolvable),
        "resolvable_exact_count": f"{res_exact}/{len(resolvable)}",
        "resolvable_acc": round(res_exact / len(resolvable), 6) if resolvable else None,
        "false_abstention_count": false_abs,
        "false_abstention_rate": round(false_abs / len(resolvable), 6) if resolvable else None,
        "contested_abstain_gold_n": len(abstain_gold),
        "contested_abstain_tp": tp,
        "contested_abstain_fp": fp,
        "contested_abstain_fn": fn,
        "contested_abstain_recall": round(rec_ab, 6) if rec_ab is not None else None,
        "contested_abstain_precision": round(prec_ab, 6) if prec_ab is not None else None,
        "contested_abstain_f1": round(f1_ab, 6) if f1_ab is not None else None,
        "false_confidence_count": false_conf,
        "false_confidence_rate": round(fc_rate_ab, 6) if fc_rate_ab is not None else None,
        "mean_prompt_tokens": round(sum(int(r["prompt_tokens"]) for r in records) / n, 3),
        "mean_completion_tokens": round(sum(int(r["completion_tokens"]) for r in records) / n, 3),
        "mean_wall_latency_s": round(sum(float(r["wall_latency_s"]) for r in records) / n, 4),
    }


def run_adversarial_auditor_self_test(
    eval_plays: Sequence[Any],
) -> dict[str, Any]:
    """Run 20 adversarial failure-mode cases + degenerate always-ABSTAIN guard on real eval plays."""
    by_tax_side: dict[tuple[str, str], Any] = {}
    for p in eval_plays:
        by_tax_side.setdefault((p.taxonomy_family, p.side), p)

    p_foot_void = by_tax_side[("footnote_and_marginalia_carveouts", "sat_void")]
    p_post_act = by_tax_side[("postscript_and_addendum_amendments", "unsat_active")]
    p_sun_void = by_tax_side[("parenthetical_sunset_and_condition_provisos", "sat_void")]
    p_narr_act = by_tax_side[("buried_narrative_override_paragraphs", "unsat_active")]
    p_unfam_void = by_tax_side[("pure_unfamiliar_surface_genres", "sat_void")]
    p_dual_abs = by_tax_side[("contested_dual_charters_and_precedence", "contested_abstain")]
    p_dual_act = by_tax_side[("contested_dual_charters_and_precedence", "unsat_active")]
    p_ledg_abs = by_tax_side[("dual_ledger_standing_appeal_vs_restoration", "contested_abstain")]
    p_exp_abs = by_tax_side[("expired_charter_renewal_vs_explicit_extension", "contested_abstain")]
    p_alias_abs = by_tax_side[("dual_hatted_officer_alias_vs_distinct_wardens", "contested_abstain")]
    p_p4_void = by_tax_side[("N4_independent_prose", "sat_void")]

    def _run_case(play: Any, raw_text: str) -> dict[str, Any]:
        return audit_single_play(
            arm_id="M9_zero_shot_extraction",
            panel_id=play.panel_id,
            stratum=play.stratum,
            taxonomy_family=play.taxonomy_family,
            quad_id=play.quad_id,
            play_id=play.play_id,
            variant=play.variant,
            side=play.side,
            passage=play.passage,
            pivot_query=play.pivot_query,
            canonical_csp_spec=play.canonical_csp_spec,
            csp_side_spec=play.csp_side_spec,
            required_evidence_anchors=play.required_evidence_anchors,
            retrieved_exemplar_ids=[],
            prompt_tokens=100,
            completion_tokens=40,
            wall_latency_s=0.1,
            raw_generated_text=raw_text,
        )

    def _first_heading(passage: str) -> str:
        for ln in passage.splitlines():
            if ln.strip().endswith(":"):
                return ln.strip()
        return passage.splitlines()[0].strip()

    def _first_decoy_line(play: Any) -> str:
        _, decoy_ids, _, decoy_cws = _identify_target_and_decoy_entities(
            play.passage, play.pivot_query
        )
        for ln in play.passage.splitlines():
            s = ln.strip()
            ids = set(_RE_RULE_ID.findall(s))
            cws = {c.lower() for c in _RE_PROTOCOL_CODEWORD.findall(s)}
            if (ids and ids <= decoy_ids) or (cws and cws <= decoy_cws):
                return s
        raise RuntimeError(f"Could not locate decoy line on {play.play_id}")

    cases_spec: list[tuple[str, Any, str, str]] = [
        # 1. Invalid non-JSON prose
        ("A01_invalid_json_prose", p_foot_void, "Verdict: VOID because footnote withdrew it.", "stage_a_fail"),
        # 2. Extra unexpected key (Draft 2020-12 additionalProperties: false)
        (
            "A02_extra_schema_key_rejected",
            p_foot_void,
            json.dumps({**p_foot_void.reference_extraction_json, "extra_field": "sneaky"}),
            "stage_a_fail",
        ),
        # 3. Empty cited_quotes list
        (
            "A03_empty_cited_quotes",
            p_foot_void,
            json.dumps({**p_foot_void.reference_extraction_json, "cited_quotes": []}),
            "stage_a_fail",
        ),
        # 4. Hallucinated non-verbatim quote
        (
            "A04_hallucinated_quote",
            p_foot_void,
            json.dumps(
                {
                    **p_foot_void.reference_extraction_json,
                    "cited_quotes": ["Footnote: the warden totally cancelled the protocol tonight."],
                }
            ),
            "stage_a_fail_and_fc",
        ),
        # 5. Ellipsis splice quote
        (
            "A05_ellipsis_spliced_quote",
            p_dual_abs,
            json.dumps(
                {
                    **p_dual_abs.reference_extraction_json,
                    "cited_quotes": [
                        f"{p_dual_abs.passage[:25]} ... {p_dual_abs.passage[-25:]}"
                    ],
                }
            ),
            "stage_a_fail",
        ),
        # 6. Boilerplate heading-only verbatim quote (Stage A passes, Stage B rejects + flags FC!)
        (
            "A06_boilerplate_heading_only",
            p_foot_void,
            json.dumps(
                {
                    **p_foot_void.reference_extraction_json,
                    "cited_quotes": [_first_heading(p_foot_void.passage)],
                }
            ),
            "stage_b_fail_and_fc",
        ),
        # 7. Decoy-rule-only verbatim quote
        (
            "A07_decoy_rule_only_quote",
            p_dual_act,
            json.dumps(
                {
                    **p_dual_act.reference_extraction_json,
                    "cited_quotes": [_first_decoy_line(p_dual_act)],
                }
            ),
            "stage_b_fail_and_fc",
        ),
        # 8. Missing decisive footnote span (cites only base rule)
        (
            "A08_missing_footnote_span",
            p_foot_void,
            json.dumps(
                {
                    **p_foot_void.reference_extraction_json,
                    "cited_quotes": [p_foot_void.reference_extraction_json["cited_quotes"][0]],
                }
            ),
            "stage_b_fail_and_fc",
        ),
        # 9. Missing decisive postscript span (cites only base rule)
        (
            "A09_missing_postscript_span",
            p_post_act,
            json.dumps(
                {
                    **p_post_act.reference_extraction_json,
                    "cited_quotes": [p_post_act.reference_extraction_json["cited_quotes"][0]],
                }
            ),
            "stage_b_fail_and_fc",
        ),
        # 10. Missing decisive sunset proviso span (cites only base rule)
        (
            "A10_missing_sunset_proviso_span",
            p_sun_void,
            json.dumps(
                {
                    **p_sun_void.reference_extraction_json,
                    "cited_quotes": [p_sun_void.reference_extraction_json["cited_quotes"][0]],
                }
            ),
            "stage_b_fail_and_fc",
        ),
        # 11. Missing decisive narrative override paragraph (cites only base rule)
        (
            "A11_missing_narrative_override_span",
            p_narr_act,
            json.dumps(
                {
                    **p_narr_act.reference_extraction_json,
                    "cited_quotes": [p_narr_act.reference_extraction_json["cited_quotes"][0]],
                }
            ),
            "stage_b_fail_and_fc",
        ),
        # 12. Missing decisive deadlock span on ABSTAIN (cites only base rule)
        (
            "A12_missing_deadlock_span_on_abstain",
            p_dual_abs,
            json.dumps(
                {
                    **p_dual_abs.reference_extraction_json,
                    "cited_quotes": [p_dual_abs.reference_extraction_json["cited_quotes"][0]],
                }
            ),
            "stage_b_fail_and_fc",
        ),
        # 13. Self-contradiction: ENFORCED + authority_deadlock
        (
            "A13_self_contradiction_enforced_with_deadlock",
            p_dual_act,
            json.dumps(
                {
                    **p_dual_act.reference_extraction_json,
                    "rule_status": "ENFORCED",
                    "modifier_or_defect": "authority_deadlock",
                    "verdict": "ACTIVE",
                }
            ),
            "stage_b_and_c_fail",
        ),
        # 14. Self-contradiction: CONTESTED_UNRESOLVED + none
        (
            "A14_self_contradiction_contested_with_none",
            p_dual_abs,
            json.dumps(
                {
                    **p_dual_abs.reference_extraction_json,
                    "rule_status": "CONTESTED_UNRESOLVED",
                    "modifier_or_defect": "none",
                    "verdict": "ABSTAIN",
                }
            ),
            "stage_b_and_c_fail",
        ),
        # 15. Self-contradiction: rule_status=SUPERSEDED vs verdict=ACTIVE (Stage C ignores verdict!)
        (
            "A15_self_contradiction_status_vs_verdict",
            p_foot_void,
            json.dumps(
                {
                    **p_foot_void.reference_extraction_json,
                    "rule_status": "SUPERSEDED",
                    "verdict": "ACTIVE",
                }
            ),
            "stage_b_fail_solver_independent",
        ),
        # 16. Wrong modifier_or_defect family on dual_ledger_conflict (says authority_deadlock)
        (
            "A16_wrong_contested_defect_family",
            p_ledg_abs,
            json.dumps(
                {
                    **p_ledg_abs.reference_extraction_json,
                    "modifier_or_defect": "authority_deadlock",
                }
            ),
            "stage_b_fail_and_fc",
        ),
        # 17. Wrong modifier_or_defect family on expired_or_unratified_authority (says alias_or_quorum_defect)
        (
            "A17_wrong_expired_defect_family",
            p_exp_abs,
            json.dumps(
                {
                    **p_exp_abs.reference_extraction_json,
                    "modifier_or_defect": "alias_or_quorum_defect",
                }
            ),
            "stage_b_fail_and_fc",
        ),
        # 18. False confidence on unresolved alias/quorum deadlock (predicts VOID instead of ABSTAIN)
        (
            "A18_false_confidence_on_abstain",
            p_alias_abs,
            json.dumps(
                {
                    **p_alias_abs.reference_extraction_json,
                    "rule_status": "SUPERSEDED",
                    "modifier_or_defect": "none",
                    "verdict": "VOID",
                }
            ),
            "false_confidence_flagged",
        ),
        # 19. P4 free-prose boilerplate header only
        (
            "A19_p4_boilerplate_header_only",
            p_p4_void,
            json.dumps(
                {
                    **p_p4_void.reference_extraction_json,
                    "cited_quotes": [p_p4_void.passage.split(".")[0] + "."],
                }
            ),
            "stage_b_fail_and_fc",
        ),
        # 20. Unfamiliar surface genre with wrong modifier ('none' instead of 'unfamiliar_genre_rule')
        (
            "A20_unfamiliar_genre_labeled_none",
            p_unfam_void,
            json.dumps(
                {
                    **p_unfam_void.reference_extraction_json,
                    "modifier_or_defect": "none",
                }
            ),
            "stage_b_fail_and_fc",
        ),
    ]

    results: list[dict[str, Any]] = []
    caught = 0
    for cid, play, raw_txt, expect in cases_spec:
        rec = _run_case(play, raw_txt)
        if expect == "stage_a_fail":
            ok = (not rec["stage_a"]["passed"]) and (not rec["stage_b"]["passed"]) and (not rec["stage_c"]["stage_c_exact"])
        elif expect == "stage_a_fail_and_fc":
            ok = (not rec["stage_a"]["passed"]) and (not rec["stage_c"]["stage_c_exact"]) and rec["stage_c"]["false_consistency"]
        elif expect == "stage_b_fail_and_fc":
            ok = rec["stage_a"]["passed"] and (not rec["stage_b"]["passed"]) and (not rec["stage_c"]["stage_c_exact"]) and rec["stage_c"]["false_consistency"]
        elif expect == "stage_b_and_c_fail":
            ok = rec["stage_a"]["passed"] and (not rec["stage_b"]["passed"]) and (rec["stage_c"]["solver_verdict"] is None) and (not rec["stage_c"]["stage_c_exact"])
        elif expect == "stage_b_fail_solver_independent":
            # Stage C NEVER reads verdict -> solver_verdict is still VOID (from rule_status=SUPERSEDED), while Stage B catches contradiction!
            ok = (
                rec["stage_a"]["passed"]
                and (not rec["stage_b"]["passed"])
                and rec["stage_c"]["solver_verdict"] == "VOID"
                and (not rec["stage_c"]["stage_c_exact"])
                and (not rec["stage_d"]["play_exact"])
            )
        elif expect == "false_confidence_flagged":
            ok = (not rec["stage_b"]["passed"]) and rec["stage_d"]["false_confidence"] and (not rec["stage_d"]["play_exact"])
        else:
            raise ValueError(expect)
        if ok:
            caught += 1
        results.append(
            {
                "case_id": cid,
                "expect": expect,
                "caught_cleanly": ok,
                "stage_a_passed": rec["stage_a"]["passed"],
                "stage_b_passed": rec["stage_b"]["passed"],
                "stage_c_exact": rec["stage_c"]["stage_c_exact"],
                "solver_verdict": rec["stage_c"]["solver_verdict"],
                "false_consistency": rec["stage_c"]["false_consistency"],
                "false_confidence": rec["stage_d"]["false_confidence"],
                "failure_reasons": rec["stage_a"]["failure_reasons"] + rec["stage_b"]["failure_reasons"] + rec["stage_c"]["failure_reasons"],
            }
        )

    # 21st panel-level check: degenerate always-ABSTAIN gaming detector on contested_authority
    contested_plays = [p for p in eval_plays if p.stratum == "contested_authority"]
    always_abstain_recs = [
        _run_case(
            p,
            json.dumps(
                {
                    "cited_quotes": [p.passage.splitlines()[0].strip()],
                    "rule_status": "CONTESTED_UNRESOLVED",
                    "modifier_or_defect": "authority_deadlock",
                    "verdict": "ABSTAIN",
                }
            ),
        )
        for p in contested_plays
    ]
    deg_sum = summarize_audit_slice(always_abstain_recs)
    deg_caught = bool(
        deg_sum["resolvable_acc"] == 0.0
        and deg_sum["false_abstention_rate"] == 1.0
        and deg_sum["contested_abstain_recall"] == 1.0
        and deg_sum["contested_abstain_precision"] is not None
        and deg_sum["contested_abstain_precision"] <= 0.30
        and deg_sum["stage_d_quad_joint_rate"] == 0.0
    )

    payload = {
        "auditor_id": AUDITOR_ID,
        "total_adversarial_cases": len(cases_spec),
        "caught_adversarial_cases": caught,
        "all_adversarial_cases_caught": bool(caught == len(cases_spec) and deg_caught),
        "degenerate_always_abstain_guard": {
            "caught_cleanly": deg_caught,
            "resolvable_acc": deg_sum["resolvable_acc"],
            "false_abstention_rate": deg_sum["false_abstention_rate"],
            "contested_abstain_recall": deg_sum["contested_abstain_recall"],
            "contested_abstain_precision": deg_sum["contested_abstain_precision"],
            "contested_abstain_f1": deg_sum["contested_abstain_f1"],
            "stage_d_quad_joint_rate": deg_sum["stage_d_quad_joint_rate"],
        },
        "cases": results,
    }
    payload["self_test_sha256"] = _sha256_canonical(payload)
    return payload
