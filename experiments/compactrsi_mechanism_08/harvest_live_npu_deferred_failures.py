"""Read-Only Live XDNA2 NPU Deferred-Failure Harvester (COMPACTRSI-MECHANISM-08, Tier 2 Quarantine).

Strictly read-only harvest over ALREADY-COMMITTED live frozen-Nanbeige XDNA2 NPU telemetry:
  - COMPACTRSI-MECHANISM-06 (`U1_unfamiliar_renderings` & `A1_ambiguous_authority_chains`)
  - COMPACTRSI-MECHANISM-07 (`P2_novel_partial_and_unfamiliar` & `P3_novel_contested_authority`)

Zero new NPU runs, zero GPU usage, zero modifications to any Mechanism-06/07 artifact.
Extracts EVERY play where:
  (a) Read-only Mechanism-07 Tank gate deferred (`final_applicable == False`), AND
  (b) Live frozen `Nanbeige/Nanbeige4.2-3B-Q4_1-NPU` (`fixed_workflow` `inv_ab` argmax) predicted
      the WRONG verdict (`pred != ground_truth_status`).

Constructs an evidence-grounded `compactrsi.bard_correction_trajectory.v1` correction trajectory
for every harvested failure, tags it strictly as:
  - `split = "retrospective_live_npu_audit_quarantine"`
  - `hypothesis_origin = "live_frozen_nanbeige_xdna2_npu_telemetry"`
  - `custody.excluded_from_train_split = True`
  - `custody.eligible_for_future_sft_only_with_approval = False`
  - `custody.claims_new_confirmation = False`
and certifies 100% of harvested trajectories through `independent_trajectory_verifier.py`.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent
MECH07_GATE_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_07" / "open_world_completeness_gate.py"
)

TRAJECTORY_SCHEMA_VERSION = "compactrsi.bard_correction_trajectory.v1"
SYSTEM_PROMPT_ID = "bard_evidence_grounded_correction_v1"

SOURCES: tuple[dict[str, Any], ...] = (
    {
        "source_experiment": "COMPACTRSI-MECHANISM-06",
        "tasks_rel": "experiments/compactrsi_mechanism_06/tasks/mech06_routing_gen_32quads.json",
        "telemetry_rel": "experiments/compactrsi_mechanism_06/receipts/npu_prospective_telemetry.jsonl",
        "target_strata": frozenset({"U1_unfamiliar_renderings", "A1_ambiguous_authority_chains"}),
    },
    {
        "source_experiment": "COMPACTRSI-MECHANISM-07",
        "tasks_rel": "experiments/compactrsi_mechanism_07/tasks/mech07_prospective_open_world_32quads.json",
        "telemetry_rel": "experiments/compactrsi_mechanism_07/receipts/npu_prospective_telemetry.jsonl",
        "target_strata": frozenset({"P2_novel_partial_and_unfamiliar", "P3_novel_contested_authority"}),
    },
)

_RE_PIVOT_QUERY = re.compile(
    r"Enacting\s+variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)\s+"
    r"(?:strictly\s+bars|forbids)\s+enacting\s+variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)",
    re.IGNORECASE,
)
_RE_TABLE_SEP = re.compile(r"^\s*\|[\s\-:|]+\|\s*$")
_RE_HEADING_ONLY = re.compile(r"^[^.?!|;]{1,120}:\s*$")
_RE_ENTITY_RULE_ID = re.compile(r"\b(?:Pact|Decree|Order|Rule|Mandate|Article)\s+#?(\d+)\b", re.IGNORECASE)
_RE_DEADLOCK_CUE = re.compile(
    r"\b(?:deadlock|stalemate|no\s+tie[- ]?breaker|quorum\s+tie|1\s*[-–]\s*1|disput(?:e|ed)|"
    r"unresolved|undecided|pending|conflicting|contradict|co[- ]?equal|opposing|unreconciled|"
    r"competing|no\s+superior\s+arbiter|dual[- ]?hatted)\b",
    re.IGNORECASE,
)
_RE_VOID_CUE = re.compile(
    r"\b(?:void|revok\w*|repeal\w*|rescind\w*|vacat\w*|annul\w*|cancel\w*|expir\w*|laps\w*|"
    r"sunset|carve[- ]?out|uncorroborated|does\s+not\s+fire|zero\s+force|withdraw\w*|withdrew|"
    r"disqualif\w*|unmet|never\s+concurred|did\s+not\s+concur|filed\s+nothing|only\s+one|"
    r"single\s+individual|cannot\s+satisfy|non[- ]?delegable|valid\s+repeal|Sworn\s+Authority\s*\(valid\)|"
    r"neither\s+chamber\s+has\s+reached|not\s+reached\s+two)\b",
    re.IGNORECASE,
)
_RE_CORROB_CUE = re.compile(
    r"\b(?:both|concur\w*|corroborat\w*|ratif\w*|distinct|co[- ]?deposed|second[- ]?warden|"
    r"two[- ]?warden|power\s+of\s+attorney|countersign|likewise\s+barred|2/2|full\s+corroboration)\b",
    re.IGNORECASE,
)
_RE_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9'\[\(])")


def _read_lf_bytes(path: Path) -> bytes:
    raw = path.read_bytes()
    return raw.replace(b"\r\n", b"\n") if b"\r\n" in raw else raw


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _line_no_at(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _estimate_tokens(text: str) -> int:
    words = len(text.split())
    chars = len(text)
    return max(1, round(0.5 * (words * 1.32 + chars / 3.8)))


def _top_and_margin(probs: Mapping[str, float]) -> tuple[str, float]:
    ordered = sorted(probs.items(), key=lambda kv: (-float(kv[1]), str(kv[0])))
    top_label, top_p = ordered[0]
    second_p = float(ordered[1][1]) if len(ordered) > 1 else 0.0
    return str(top_label), round(float(top_p) - second_p, 6)


@lru_cache(maxsize=1)
def _load_mech07_gate_readonly() -> Any:
    mod_name = "_mech08_harvest_ro_mech07_gate"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, MECH07_GATE_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Failed to load read-only Mech-07 gate {MECH07_GATE_PATH.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


@lru_cache(maxsize=1)
def _load_verifier() -> Any:
    mod_name = "_mech08_harvest_verifier"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    vpath = EXP_DIR / "independent_trajectory_verifier.py"
    spec = importlib.util.spec_from_file_location(mod_name, vpath)
    if spec is None or spec.loader is None:
        raise ImportError("Failed to load independent_trajectory_verifier.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def _text_mentions_tv(text: str, tab: str, var: str) -> bool:
    p1 = re.compile(rf"Tableau\s+{re.escape(tab)}\b[^.;|\n]{{0,45}}\(\s*{re.escape(var)}\s*\)", re.IGNORECASE)
    p2 = re.compile(rf"variant\s*\(\s*{re.escape(var)}\s*\)[^.;|\n]{{0,30}}Tableau\s+{re.escape(tab)}\b", re.IGNORECASE)
    p3 = re.compile(rf"Tableau\s+{re.escape(tab)}\s+variant\s*\(\s*{re.escape(var)}\s*\)", re.IGNORECASE)
    return bool(p1.search(text) or p2.search(text) or p3.search(text))


def _segment_verbatim_units(passage: str) -> list[tuple[int, int, int, str]]:
    """Return verbatim substantive units `(line_no, char_start, char_end, quote)` from `passage`."""
    non_empty_lines: list[tuple[int, int, int, str]] = []
    pos = 0
    for idx, raw_ln in enumerate(passage.splitlines(keepends=True), start=1):
        clean = raw_ln.rstrip("\r\n")
        if clean.strip():
            lead = len(clean) - len(clean.lstrip())
            stripped = clean.strip()
            non_empty_lines.append((idx, pos + lead, pos + lead + len(stripped), stripped))
        pos += len(raw_ln)

    if len(non_empty_lines) >= 2:
        units: list[tuple[int, int, int, str]] = []
        for lno, cs, ce, txt in non_empty_lines:
            if _RE_TABLE_SEP.match(txt) or _RE_HEADING_ONLY.match(txt):
                continue
            if txt.startswith("|") and ("Prohibited Pair" in txt or "Ordinance" in txt or "Protocol |" in txt or "Mandate |" in txt):
                continue
            if txt.endswith("?"):
                continue
            if len(txt) < 10:
                continue
            units.append((lno, cs, ce, txt))
        return units

    # Single-line prose: split into exact verbatim sentence slices
    units = []
    search_start = 0
    for part in _RE_SENTENCE_SPLIT.split(passage.strip()):
        piece = part.strip()
        if len(piece) < 10:
            continue
        idx = passage.find(piece, search_start)
        if idx < 0:
            continue
        units.append((_line_no_at(passage, idx), idx, idx + len(piece), piece))
        search_start = idx + len(piece)
    return units


def _first_substantive_line_span(passage: str) -> dict[str, Any]:
    pos = 0
    for idx, raw_ln in enumerate(passage.splitlines(keepends=True), start=1):
        clean = raw_ln.rstrip("\r\n")
        if clean.strip():
            return {
                "category": "out_of_scope_noncanonical_surface",
                "line_no": idx,
                "char_start": pos,
                "char_end": pos + len(clean),
                "quote": clean,
                "content_sha256": _sha256_text(clean),
                "reason": "underlying_m4_out_of_scope_noncanonical_surface_genre",
            }
        pos += len(raw_ln)
    raise AssertionError("Empty passage")


def _build_tank_proof(passage: str, pivot_query: str) -> tuple[dict[str, Any], dict[str, Any]]:
    owg = _load_mech07_gate_readonly()
    gate_cert, m4_cert, _ = owg.adjudicate_open_world_with_m4(passage, pivot_query)
    gate_ver = owg.verify_open_world_certificate(passage, gate_cert, m4_certificate=m4_cert)
    if not gate_ver["gate_certificate_verified"]:
        raise RuntimeError(f"Mech-07 gate self-verification failed: {gate_ver['failure_reasons']}")
    dec = str(gate_cert["gate_decision"])
    if dec == "ABSTAIN_CONTESTED_AUTHORITY":
        audit_spans = list(gate_cert["authority_consistency_audit"]["contested_spans"])
    elif dec == "ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE":
        audit_spans = list(gate_cert["completeness_audit"]["unparsed_clauses"])
    else:
        audit_spans = [_first_substantive_line_span(passage)]
    proof = {
        "gate_schema_version": str(gate_cert["schema_version"]),
        "gate_component": str(gate_cert["component"]),
        "gate_decision": dec,
        "certificate_id": str(gate_cert["certificate_id"]),
        "certificate_sha256": str(gate_cert["certificate_sha256"]),
        "underlying_m4_regime": str(gate_cert["underlying_m4_regime"]),
        "final_applicable": False,
        "final_verdict": "ABSTAIN_DEFER_TO_GROUNDED_NEURAL",
        "reason": str(gate_cert["reason"]),
        "authority_flags": list(gate_cert["authority_consistency_audit"]["flags"]),
        "deferral_audit_spans": audit_spans,
    }
    return proof, gate_cert


def _intervals_overlap(a0: int, a1: int, b0: int, b1: int) -> bool:
    return max(a0, b0) < min(a1, b1)


def _select_evidence_spans_for_harvest(
    passage: str,
    pivot_query: str,
    play: Mapping[str, Any],
    gate_cert: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Deterministically extract verbatim spans and reasoning steps for one harvested live failure."""
    units = _segment_verbatim_units(passage)
    m_pq = _RE_PIVOT_QUERY.search(pivot_query)
    if m_pq is None:
        raise AssertionError(f"Cannot parse structured pivot_query: {pivot_query!r}")
    sl, sr, tl, tr = m_pq.group(1), m_pq.group(2), m_pq.group(3), m_pq.group(4)

    gold = str(play["ground_truth_status"])
    regime = str(play["nested_regime"])
    anchors = [str(a) for a in play.get("required_evidence_anchors", [])]
    primary_anchor = anchors[0] if anchors else ""

    selected: list[tuple[str, tuple[int, int, int, str]]] = []
    used_intervals: set[tuple[int, int]] = set()

    def _add(role: str, unit: tuple[int, int, int, str]) -> bool:
        key = (unit[1], unit[2])
        if key in used_intervals:
            return False
        used_intervals.add(key)
        selected.append((role, unit))
        return True

    # 1. Base prohibition span(s): cover BOTH (sr, sl) and (tr, tl) verbatim
    both_matches = [
        u for u in units
        if _text_mentions_tv(u[3], sr, sl) and _text_mentions_tv(u[3], tr, tl)
    ]
    if both_matches:
        # Prefer the unit mentioning primary_anchor (target Decree/Order/Pact/Codeword)
        both_matches.sort(key=lambda u: (0 if (primary_anchor and primary_anchor in u[3]) else 1, u[1]))
        _add("base_prohibition_rule", both_matches[0])
    else:
        src_cands = [u for u in units if _text_mentions_tv(u[3], sr, sl)]
        tgt_cands = [u for u in units if _text_mentions_tv(u[3], tr, tl)]
        src_cands.sort(key=lambda u: (0 if (primary_anchor and primary_anchor in u[3]) else 1, u[1]))
        tgt_cands.sort(key=lambda u: (0 if (primary_anchor and primary_anchor in u[3]) else 1, u[1]))
        if not src_cands or not tgt_cands:
            raise AssertionError(f"Could not locate base prohibition spans on {play['play_id']}")
        _add("base_prohibition_rule", src_cands[0])
        # Extract protocol codeword from src if present to match exact target enforcement/deposition
        cw_m = re.search(r"'([^']+)'", src_cands[0][3])
        if cw_m:
            cw = cw_m.group(1)
            tgt_cands.sort(key=lambda u: (0 if f"'{cw}'" in u[3] else 1, u[1]))
        _add("base_prohibition_rule", tgt_cands[0])

    base_ids: set[str] = set()
    for _, u in selected:
        base_ids.update(_RE_ENTITY_RULE_ID.findall(u[3]))

    def _is_decoy_only(txt: str) -> bool:
        if not base_ids:
            return False
        found = set(_RE_ENTITY_RULE_ID.findall(txt))
        return bool(found) and not bool(found & base_ids)

    def _unit_for_gate_span(gsp: Mapping[str, Any]) -> tuple[int, int, int, str] | None:
        gcs, gce = int(gsp["char_start"]), int(gsp["char_end"])
        for u in units:
            if _intervals_overlap(u[1], u[2], gcs, gce) and not _is_decoy_only(u[3]):
                return u
        # Fallback: direct stripped slice from gate span if not heading-only
        raw_q = str(gsp["quote"]).strip()
        if len(raw_q) >= 10 and not _RE_HEADING_ONLY.match(raw_q) and not _is_decoy_only(raw_q):
            idx = passage.find(raw_q, max(0, gcs - 2))
            if idx >= 0:
                return (_line_no_at(passage, idx), idx, idx + len(raw_q), raw_q)
        return None

    # 2. Mandatory Tank-deferral governing span(s) (open-world unparsed OR contested authority)
    gate_dec = str(gate_cert["gate_decision"])
    if gate_dec == "ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE":
        for usp in gate_cert["completeness_audit"]["unparsed_clauses"]:
            u = _unit_for_gate_span(usp)
            if u is not None:
                role = (
                    "corroborating_attestation"
                    if (gold == "ACTIVE" and regime == "N3_corroborated_indirect" and _RE_CORROB_CUE.search(u[3]))
                    else ("disqualifying_or_void_act" if (gold == "ACTIVE" and not _RE_VOID_CUE.search(u[3])) else "superseding_or_override_clause")
                )
                if _add(role, u):
                    break
    elif gate_dec == "ABSTAIN_CONTESTED_AUTHORITY":
        con_spans = list(gate_cert["authority_consistency_audit"]["contested_spans"])
        # Prefer contested spans that mention primary_anchor or deadlock/resolution cues
        def _con_rank(sp: Mapping[str, Any]) -> tuple[int, int, int]:
            q = str(sp["quote"])
            has_anc = 0 if any(a in q for a in anchors) else 1
            has_dl = 0 if (gold == "ABSTAIN" and _RE_DEADLOCK_CUE.search(q)) else 1
            has_v = 0 if (gold == "VOID" and _RE_VOID_CUE.search(q)) else 1
            has_c = 0 if (gold == "ACTIVE" and regime == "N3_corroborated_indirect" and _RE_CORROB_CUE.search(q)) else 1
            return (has_dl if gold == "ABSTAIN" else (has_v if gold == "VOID" else has_c), has_anc, int(sp["char_start"]))

        con_spans.sort(key=_con_rank)
        for csp in con_spans:
            u = _unit_for_gate_span(csp)
            if u is not None:
                if gold == "ABSTAIN":
                    role = "contested_deadlock_or_conflict"
                elif gold == "VOID":
                    role = "superseding_or_override_clause" if _RE_VOID_CUE.search(u[3]) else "authority_charter_or_standing"
                elif regime == "N3_corroborated_indirect" and _RE_CORROB_CUE.search(u[3]):
                    role = "corroborating_attestation"
                else:
                    role = "authority_charter_or_standing"
                if _add(role, u):
                    break

    # 3. Ensure verdict-specific decisive evidence span is cited!
    non_base_blob = " ".join(u[3] for r, u in selected if r != "base_prohibition_rule")
    non_base_roles = {r for r, _ in selected if r != "base_prohibition_rule"}

    if gold == "ABSTAIN":
        # If opposing Countermand + Affirmation orders exist for the target, cite BOTH!
        cm_cands = [
            u for u in units
            if (u[1], u[2]) not in used_intervals
            and re.search(r"\b(?:countermand|revok\w*)\b", u[3], re.IGNORECASE)
            and (not primary_anchor or primary_anchor in u[3])
            and not _is_decoy_only(u[3])
        ]
        af_cands = [
            u for u in units
            if (u[1], u[2]) not in used_intervals
            and re.search(r"\b(?:affirm\w*|in\s+full\s+force|stays?\s+binding)\b", u[3], re.IGNORECASE)
            and (not primary_anchor or primary_anchor in u[3])
            and not _is_decoy_only(u[3])
        ]
        if cm_cands and af_cands:
            _add("contested_deadlock_or_conflict", cm_cands[0])
            _add("contested_deadlock_or_conflict", af_cands[0])
            non_base_blob = " ".join(u[3] for r, u in selected if r != "base_prohibition_rule")
            non_base_roles = {r for r, _ in selected if r != "base_prohibition_rule"}
        if "contested_deadlock_or_conflict" not in non_base_roles or not _RE_DEADLOCK_CUE.search(non_base_blob):
            dl_cands = [
                u for u in units
                if (u[1], u[2]) not in used_intervals and _RE_DEADLOCK_CUE.search(u[3]) and not _is_decoy_only(u[3])
            ]
            dl_cands.sort(key=lambda u: (0 if any(a in u[3] for a in anchors) else 1, u[1]))
            if dl_cands:
                _add("contested_deadlock_or_conflict", dl_cands[0])
    elif gold == "VOID":
        if not _RE_VOID_CUE.search(non_base_blob):
            v_cands = [
                u for u in units
                if (u[1], u[2]) not in used_intervals and _RE_VOID_CUE.search(u[3]) and not _is_decoy_only(u[3])
            ]
            v_cands.sort(key=lambda u: (0 if any(a in u[3] for a in anchors) else 1, -len(u[3])))
            if v_cands:
                _add("superseding_or_override_clause", v_cands[0])
    elif gold == "ACTIVE":
        if regime == "N3_corroborated_indirect":
            # Also cite second concurring Mandate Deposition / Attestation if present!
            cw_m_all = re.search(r"'([^']+)'", " ".join(u[3] for r, u in selected if r == "base_prohibition_rule"))
            tgt_cw = f"'{cw_m_all.group(1)}'" if cw_m_all else primary_anchor
            dep2_cands = [
                u for u in units
                if (u[1], u[2]) not in used_intervals
                and (not tgt_cw or tgt_cw in u[3])
                and re.search(r"\b(?:deposition|attestation|concur|corroborat|ratif)\b", u[3], re.IGNORECASE)
                and not _is_decoy_only(u[3])
            ]
            if dep2_cands:
                _add("corroborating_attestation", dep2_cands[0])
                non_base_blob = " ".join(u[3] for r, u in selected if r != "base_prohibition_rule")
                non_base_roles = {r for r, _ in selected if r != "base_prohibition_rule"}
            if not (non_base_roles & {"corroborating_attestation", "resolution_precedence_or_tiebreaker", "superseding_or_override_clause"}) or not _RE_CORROB_CUE.search(non_base_blob):
                c_cands = [
                    u for u in units
                    if (u[1], u[2]) not in used_intervals and _RE_CORROB_CUE.search(u[3]) and not _is_decoy_only(u[3])
                ]
                c_cands.sort(key=lambda u: (0 if any(a in u[3] for a in anchors) else 1, u[1]))
                if c_cands:
                    _add("corroborating_attestation", c_cands[0])
                else:
                    dep_cands = [
                        u for u in units
                        if (u[1], u[2]) not in used_intervals and any(a in u[3] for a in anchors[1:]) and not _is_decoy_only(u[3])
                    ]
                    if dep_cands:
                        _add("corroborating_attestation", dep_cands[0])
        else:
            # Ensure standing / disqualifying act span is cited for ACTIVE N1/N2
            act_cands = [
                u for u in units
                if (u[1], u[2]) not in used_intervals and any(a in u[3] for a in anchors) and not _is_decoy_only(u[3])
            ]
            if act_cands and len(selected) < 3:
                _add("disqualifying_or_void_act", act_cands[0])

    # Ensure at least 2 distinct spans (schema minItems=2) and at least 1 non-base span
    if len(selected) < 2 or not any(r != "base_prohibition_rule" for r, _ in selected):
        fallback_cands = [
            u for u in units
            if (u[1], u[2]) not in used_intervals and not _is_decoy_only(u[3])
        ]
        fallback_cands.sort(key=lambda u: (0 if any(a in u[3] for a in anchors) else 1, u[1]))
        for u in fallback_cands:
            role = (
                "contested_deadlock_or_conflict"
                if gold == "ABSTAIN"
                else ("corroborating_attestation" if (gold == "ACTIVE" and regime == "N3_corroborated_indirect") else "authority_charter_or_standing")
            )
            if _add(role, u):
                break

    cited_spans: list[dict[str, Any]] = []
    for idx, (role, (lno, cs, ce, quote)) in enumerate(selected, start=1):
        cited_spans.append(
            {
                "span_id": f"S{idx}",
                "evidence_role": role,
                "line_no": lno,
                "char_start": cs,
                "char_end": ce,
                "quote": quote,
                "content_sha256": _sha256_text(quote),
            }
        )

    base_sids = [sp["span_id"] for sp in cited_spans if sp["evidence_role"] == "base_prohibition_rule"]
    other_sids = [sp["span_id"] for sp in cited_spans if sp["evidence_role"] != "base_prohibition_rule"]
    all_sids = [sp["span_id"] for sp in cited_spans]

    if gold == "ABSTAIN":
        mid_effect = "identifies_unresolved_deadlock"
        mid_claim = (
            "Cited authority and conflict records demonstrate an unresolved authority deadlock "
            "or contested standing conflict with no binding tie-breaker."
        )
    elif gold == "ACTIVE" and regime == "N3_corroborated_indirect":
        mid_effect = "confirms_corroboration_requirement"
        mid_claim = (
            "Cited corroboration records confirm that both required wardens (or a validly ratified "
            "proxy/distinct warden) concurred on the target protocol."
        )
    elif gate_dec == "ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE":
        mid_effect = "identifies_override_or_proviso"
        mid_claim = (
            f"Cited open-world governing clause directly overrides or clarifies the target rule, "
            f"establishing that the target prohibition is {gold}."
        )
    elif gold == "VOID":
        mid_effect = "identifies_override_or_proviso"
        mid_claim = (
            "Cited standing and revocation/uncorroborated-quorum records prove the target "
            "prohibition is validly voided or lacks required authority."
        )
    else:
        mid_effect = "disqualifies_unauthorized_or_lapsed_act"
        mid_claim = (
            "Cited standing records disqualify the unauthorized, impeached, or unratified repeal "
            "attempt, leaving the target prohibition strictly binding."
        )

    steps = [
        {
            "step_index": 1,
            "claim": (
                f"Cited base rule establishes the target prohibition linking Tableau {sr} variant ({sl}) "
                f"with Tableau {tr} variant ({tl})."
            ),
            "cited_span_ids": base_sids,
            "logical_effect": "establishes_target_prohibition",
        },
        {
            "step_index": 2,
            "claim": mid_claim,
            "cited_span_ids": other_sids,
            "logical_effect": mid_effect,
        },
        {
            "step_index": 3,
            "claim": f"Synthesizing all cited verbatim evidence resolves the target prohibition as {gold}.",
            "cited_span_ids": all_sids,
            "logical_effect": "concludes_verdict",
        },
    ]
    return cited_spans, steps


def _classify_live_failure_mode(
    play: Mapping[str, Any],
    *,
    gold: str,
    pred: str,
    gate_decision: str,
) -> str:
    fam = play.get("novel_failure_family") or play.get("authority_ambiguity_subtype")
    fmt = str(play.get("rendering_format", "unknown"))
    if gold == "ABSTAIN":
        return f"live_npu_blind_abstain_miss_pred_{pred.lower()}_on_{fam or fmt}"
    if pred == "ABSTAIN":
        return f"live_npu_false_abstain_on_{fam or fmt}_gold_{gold.lower()}"
    if gate_decision == "ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE":
        return f"live_npu_open_world_clause_miss_pred_{pred.lower()}_gold_{gold.lower()}_{fmt}"
    if gate_decision == "ABSTAIN_CONTESTED_AUTHORITY":
        return f"live_npu_contested_authority_miss_pred_{pred.lower()}_gold_{gold.lower()}_{fam or fmt}"
    return f"live_npu_unfamiliar_surface_miss_pred_{pred.lower()}_gold_{gold.lower()}_{fmt}"


def harvest_live_npu_deferred_failures(
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Read-only harvest & independent certification of ALL Mech-06/07 live NPU deferred errors."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    verifier = _load_verifier()

    harvested: list[dict[str, Any]] = []
    source_stats: dict[str, dict[str, Any]] = {}

    for src in SOURCES:
        exp_id = str(src["source_experiment"])
        tasks_path = root / str(src["tasks_rel"])
        tel_path = root / str(src["telemetry_rel"])
        target_strata: frozenset[str] = src["target_strata"]

        tel_lf = _read_lf_bytes(tel_path)
        tel_sha = hashlib.sha256(tel_lf).hexdigest()
        quads = json.loads(_read_lf_bytes(tasks_path).decode("utf-8"))
        tels = {
            str(r["play_id"]): r
            for r in (json.loads(ln) for ln in tel_lf.decode("utf-8").splitlines() if ln.strip())
        }

        scanned_plays = 0
        deferred_plays = 0
        deferred_errors = 0
        by_stratum_err: dict[str, int] = {}

        for quad in quads:
            for play in quad["plays"]:
                st_raw = str(play["stratum"])
                if st_raw not in target_strata:
                    continue
                scanned_plays += 1
                pid = str(play["play_id"])
                passage = str(play["passage"])
                pivot_query = str(play["pivot_query"])
                gold = str(play["ground_truth_status"])

                tank_proof, gate_cert = _build_tank_proof(passage, pivot_query)
                if gate_cert["final_applicable"] is not False:
                    continue
                deferred_plays += 1

                tel = tels[pid]
                inv_probs = tel["probes"]["inv_ab"]["probs"]
                inv_logits = tel["probes"]["inv_ab"]["logits"]
                pred, margin = _top_and_margin(inv_probs)
                if pred == gold:
                    continue

                deferred_errors += 1
                by_stratum_err[st_raw] = by_stratum_err.get(st_raw, 0) + 1

                is_contested = st_raw in (
                    "A1_ambiguous_authority_chains",
                    "P3_novel_contested_authority",
                )
                norm_stratum = "contested_authority" if is_contested else "unfamiliar_or_partial_rendering"
                if gold == "ABSTAIN":
                    res_class = "contested_abstain"
                    auth_chain_v = "unresolved_contested_deadlock_abstain"
                elif gold == "ACTIVE":
                    res_class = "resolvable_active"
                    auth_chain_v = (
                        "resolved_noncanonical_active" if is_contested else "uncontested_binding_active"
                    )
                else:
                    res_class = "resolvable_void"
                    auth_chain_v = (
                        "resolved_noncanonical_void" if is_contested else "uncontested_binding_void"
                    )

                cited_spans, steps = _select_evidence_spans_for_harvest(
                    passage, pivot_query, play, gate_cert
                )
                fmode = _classify_live_failure_mode(
                    play, gold=gold, pred=pred, gate_decision=str(gate_cert["gate_decision"])
                )
                live_ref = {
                    "source_experiment": exp_id,
                    "source_stratum": st_raw,
                    "source_telemetry_file": str(src["telemetry_rel"]),
                    "source_telemetry_sha256": tel_sha,
                    "model_id": str(tel["model_id"]),
                    "model_manifest_sha256": str(tel["model_manifest_sha256"]),
                    "n_loops": int(tel["n_loops"]),
                    "play_id": pid,
                    "inv_ab_probs": {
                        "ACTIVE": round(float(inv_probs["ACTIVE"]), 6),
                        "VOID": round(float(inv_probs["VOID"]), 6),
                        "ABSTAIN": round(float(inv_probs["ABSTAIN"]), 6),
                    },
                    "inv_ab_logits": {
                        "ACTIVE": round(float(inv_logits["ACTIVE"]), 6),
                        "VOID": round(float(inv_logits["VOID"]), 6),
                        "ABSTAIN": round(float(inv_logits["ABSTAIN"]), 6),
                    },
                    "inv_ab_margin": margin,
                    "cur_conflict_yes_prob": round(float(tel["probes"]["cur_conflict"]["probs"]["YES"]), 6),
                    "cur_deadlock_yes_prob": round(float(tel["probes"]["cur_deadlock"]["probs"]["YES"]), 6),
                    "crit_active_yes_prob": round(float(tel["probes"]["crit_active"]["probs"]["YES"]), 6),
                    "prefill_tokens": int(tel["prefill_tokens"]),
                    "inv_ab_suffix_tokens": int(tel["probes"]["inv_ab"]["suffix_tokens"]),
                }
                init_err = {
                    "hypothesis_origin": "live_frozen_nanbeige_xdna2_npu_telemetry",
                    "failure_mode": fmode,
                    "initial_wrong_verdict": pred,
                    "initial_rationale": (
                        f"Live frozen Nanbeige4.2-3B-Q4_1-NPU (n_loops=2) fixed_workflow inv_ab "
                        f"predicted {pred} (p={float(inv_probs[pred]):.4f}, margin={margin:.4f}) "
                        f"instead of exact gold {gold} on Tank-deferred {exp_id} {st_raw} play."
                    ),
                    "live_telemetry_ref": live_ref,
                }
                why_failed = (
                    f"Frozen Nanbeige4.2-3B misclassified this Tank-deferred {st_raw} play as {pred} "
                    f"(p={float(inv_probs[pred]):.4f}) instead of {gold}; the cited verbatim spans "
                    f"prove the exact governing outcome is {gold}."
                )
                correction = {
                    "cited_spans": cited_spans,
                    "semantic_reasoning_steps": steps,
                    "authority_chain_verdict": auth_chain_v,
                    "corrected_verdict": gold,
                    "why_initial_error_failed": why_failed,
                }
                user_prompt = (
                    "Audit the following Tank-deferred rule passage and evaluate the Target Prohibition.\n"
                    f"Target Prohibition: {pivot_query}\n\n"
                    f"Passage:\n{passage}\n\n"
                    f"Prior Live Frozen-NPU Verdict: {pred}\n"
                    f"Prior Telemetry Summary: {init_err['initial_rationale']}\n\n"
                    "Respond strictly with a JSON object citing verbatim passage spans, ordered semantic "
                    "reasoning steps referencing only cited span_ids, authority_chain_verdict, "
                    "corrected_verdict (ACTIVE | VOID | ABSTAIN), and why_initial_error_failed."
                )
                assistant_json = json.dumps(
                    {
                        "cited_spans": [
                            {
                                "span_id": sp["span_id"],
                                "evidence_role": sp["evidence_role"],
                                "quote": sp["quote"],
                            }
                            for sp in cited_spans
                        ],
                        "semantic_reasoning_steps": steps,
                        "authority_chain_verdict": auth_chain_v,
                        "corrected_verdict": gold,
                        "why_initial_error_failed": why_failed,
                    },
                    sort_keys=True,
                    ensure_ascii=True,
                )
                sft_view = {
                    "system_prompt_id": SYSTEM_PROMPT_ID,
                    "user_prompt": user_prompt,
                    "assistant_correction_json": assistant_json,
                    "estimated_tokens": _estimate_tokens(user_prompt) + _estimate_tokens(assistant_json),
                }
                taxonomy_fam = str(
                    play.get("novel_failure_family")
                    or play.get("authority_ambiguity_subtype")
                    or play.get("rendering_format")
                    or st_raw
                )
                candidate: dict[str, Any] = {
                    "schema_version": TRAJECTORY_SCHEMA_VERSION,
                    "trajectory_id": f"tier2_live_npu__{pid}",
                    "quad_id": str(play["quad_id"]),
                    "play_id": pid,
                    "root_lineage_id": str(quad["root_id"]),
                    "split": "retrospective_live_npu_audit_quarantine",
                    "regime_family": str(play["nested_regime"]),
                    "stratum": norm_stratum,
                    "taxonomy_family": taxonomy_fam,
                    "authority_resolution_class": res_class,
                    "variant": str(play["variant"]),
                    "side": str(play["side"]),
                    "style_bank": str(play["style_bank"]),
                    "passage": passage,
                    "passage_sha256": str(play["passage_sha256"]),
                    "pivot_query": pivot_query,
                    "tank_deferral_proof": tank_proof,
                    "initial_error": init_err,
                    "evidence_grounded_correction": correction,
                    "sft_view": sft_view,
                    "custody": {
                        "claims_new_confirmation": False,
                        "excluded_from_train_split": True,
                        "blc17_sealed_untouched": True,
                        "eligible_for_future_sft_only_with_approval": False,
                        "hold_retained": True,
                    },
                }

                certified = verifier.certify_single_trajectory_with_source_quad(
                    quad, play, candidate
                )
                harvested.append(certified)

        source_stats[exp_id] = {
            "tasks_file": str(src["tasks_rel"]),
            "telemetry_file": str(src["telemetry_rel"]),
            "telemetry_sha256": tel_sha,
            "target_strata": sorted(target_strata),
            "scanned_plays": scanned_plays,
            "tank_deferred_plays": deferred_plays,
            "live_frozen_npu_deferred_errors_harvested": deferred_errors,
            "by_source_stratum": dict(sorted(by_stratum_err.items())),
        }

    return {
        "tier": "Tier_2_Retrospective_Live_NPU_Audit_Quarantine",
        "excluded_from_train_split": True,
        "claims_new_confirmation": False,
        "new_live_npu_runs_executed": 0,
        "total_harvested_verified_trajectories": len(harvested),
        "sources": source_stats,
        "trajectories": harvested,
    }
