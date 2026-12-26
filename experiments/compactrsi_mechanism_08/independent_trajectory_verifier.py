"""Independent Evidence-Grounded Trajectory Verifier & Adversarial Poison Battery (COMPACTRSI-MECHANISM-08).

Strictly independent verification module:
  - ZERO imports from `bard_deferred_generator.py` or `harvest_live_npu_deferred_failures.py`.
  - ZERO access to generator templates or shortcuts.
  - Audits ANY candidate trajectory strictly from `(passage, pivot_query, canonical_csp_spec,
    csp_side_spec, trajectory)` + read-only Mechanism-07 `open_world_completeness_gate.py`
    + read-only Mechanism-05 `exact_solver_reference.py`
    + Draft 2020-12 `schemas/bard_correction_trajectory.v1.schema.json`.

Verification layers enforced fail-closed:
  1. Unconditional Draft 2020-12 `jsonschema` validation (0 bypass, `additionalProperties: false`).
  2. Verbatim span re-slicing (`passage[char_start:char_end] == quote`) + line_no + UTF-8 SHA-256
     on EVERY cited span AND EVERY Tank-deferral audit span.
  3. BLC-23-hardened semantic meaning audit: anti-boilerplate, anti-splicing/ellipsis, target
     prohibition binding, anti-decoy citation, mandatory open-world/contested-span overlap,
     role-verdict semantic consistency, reasoning-chain referential integrity, anti-self-contradiction,
     non-noop initial error check, and SFT-view JSON consistency.
  4. Independent read-only Mechanism-05 exact CSP evaluation verifying `corrected_verdict == exact_gold`.
  5. Independent read-only Mechanism-07 Tank-gate re-execution verifying `final_applicable == False`,
     matching `gate_decision`, matching `certificate_sha256`, and exact audit-span fidelity.
  6. Quad-level counterfactual flip and `orig`/`rewrite` invariance consistency across all 4 plays.
  7. Canonical SHA-256 verification digest binding (`verification_sha256`).
"""
from __future__ import annotations

import copy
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

VERIFIER_ID = "bard_independent_trajectory_verifier_v1"
TRAJECTORY_SCHEMA_VERSION = "compactrsi.bard_correction_trajectory.v1"

REPO_ROOT = Path(__file__).resolve().parents[2]
TRAJECTORY_SCHEMA_PATH = REPO_ROOT / "schemas" / "bard_correction_trajectory.v1.schema.json"
MECH07_GATE_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_07" / "open_world_completeness_gate.py"
)
MECH05_EXACT_SOLVER_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_05" / "exact_solver_reference.py"
)

_RE_PIVOT_QUERY = re.compile(
    r"Enacting\s+variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)\s+"
    r"(?:strictly\s+bars|forbids)\s+enacting\s+variant\s*\(([A-E])\)\s+at\s+Tableau\s+([IVX]+)",
    re.IGNORECASE,
)
_RE_ENTITY_RULE_ID = re.compile(r"\b(?:Pact|Decree|Order|Rule|Mandate|Article)\s+#?(\d+)\b", re.IGNORECASE)
_RE_SPLICE_ELLIPSIS = re.compile(r"(?:\.\.\.|\u2026|\[\s*\.\.\.\s*\])")
_RE_HEADING_ONLY = re.compile(r"^[^.?!|;]{1,120}:\s*$")
_RE_SUBSTANTIVE_TOKEN = re.compile(
    r"\b(?:tableau|variant|pact|decree|order\w*|rule\w*|mandate\w*|protocol\w*|warden\w*|sentinel\w*|keeper\w*|"
    r"marshal\w*|bailiff\w*|steward\w*|magistrate\w*|syndic\w*|registrar\w*|officer\w*|authority|authorities|"
    r"perjurer\w*|sworn|impeached|revok\w*|revocation\w*|repeal\w*|affirm\w*|countermand\w*|forbid\w*|barred|"
    r"incompatible|deadlock\w*|stalemate|tie[- ]?breaker|quorum|proviso|sunset|footnote|postscript|addendum|"
    r"ratif\w*|proxy|deputy|expired|lapsed|reinstat\w*|disbar\w*|withdraw\w*|concur\w*|void\w*|active|abstain|"
    r"charter\w*|supersed\w*|clause\w*|precedence|commission\w*|tribunal|appellate|bylaw\w*|alias\w*|fraud|"
    r"standing|deposition\w*|attest\w*|chamber\w*|rival|jurisdiction|watchman\w*|concurr\w*|corroborat\w*)\b",
    re.IGNORECASE,
)
_RE_DEADLOCK_SEMANTICS = re.compile(
    r"\b(?:deadlock(?:ed)?|stalemate|no\s+tie[- ]?breaker|without\s+(?:a\s+)?tie[- ]?breaker|"
    r"quorum\s+tie|1\s*[-–]\s*1\s+(?:tie|split|quorum|stalemate)|"
    r"disput(?:e|ed)|unresolved|undecided|pending|conflicting|contradict\w*|"
    r"co[- ]?equal|opposing\s+orders?|unreconciled|competing\s+charters?|no\s+superior\s+arbiter|"
    r"no\s+casting\s+vote|no\s+priority\s+rule|no\s+arbiter|without\s+any\s+tie[- ]?breaker|"
    r"remains?\s+unsettled|rival\s+chamber)\b",
    re.IGNORECASE,
)
_RE_VOID_SEMANTICS = re.compile(
    r"\b(?:void\w*|revok\w*|revocation\w*|repeal\w*|rescind\w*|vacat\w*|annul\w*|cancel\w*|expir\w*|"
    r"laps\w*|sunset|carve[- ]?out|uncorroborated|does\s+not\s+fire|does\s+not\s+bind|"
    r"carries\s+zero\s+force|zero\s+force|withdraw\w*|withdrew|disqualif\w*|unmet|"
    r"never\s+concurred|abstained|did\s+not\s+concur|did\s+not\s+file|no\s+second|"
    r"zero\s+second\s+filing|fails?\s+unambiguously|single\s+individual|cannot\s+self[- ]?corroborate|"
    r"cannot\s+satisfy|non[- ]?delegable|barred\s+as\s+non[- ]?delegable|1/2\s+wardens|solely\s+by|"
    r"only\s+one|lacks?\s+jurisdiction|sole\s+jurisdiction|unauthorized|valid\s+repeal|Sworn\s+Authority\s*\(valid\)|"
    r"neither\s+chamber\s+has\s+reached|not\s+reached\s+two)\b",
    re.IGNORECASE,
)
_RE_CORROB_SEMANTICS = re.compile(
    r"\b(?:both|concur\w*|corroborat\w*|2/2\s+wardens|ratif\w*|distinct\s+(?:individual|officer|warden)|"
    r"co[- ]?deposed|second[- ]?warden|two[- ]?warden|signed|satisfied|reinstat\w*|in\s+full\s+force|"
    r"irrevocab\w*|barred\s+backdated\s+withdrawal|remains?\s+binding|strictly\s+active|"
    r"mandate\s+deposition\s+by|likewise\s+barred|lawfully\s+signs?)\b",
    re.IGNORECASE,
)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(
        obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _line_no_at(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


@lru_cache(maxsize=1)
def load_trajectory_schema() -> dict[str, Any]:
    schema = json.loads(TRAJECTORY_SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


@lru_cache(maxsize=1)
def _trajectory_validator() -> Draft202012Validator:
    return Draft202012Validator(load_trajectory_schema())


@lru_cache(maxsize=1)
def _load_mech07_gate_readonly() -> Any:
    mod_name = "_mech08_verifier_ro_mech07_gate"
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
def _load_mech05_exact_solver_readonly() -> Any:
    mod_name = "_mech08_verifier_ro_mech05_exact_solver"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, MECH05_EXACT_SOLVER_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Failed to load read-only Mech-05 solver {MECH05_EXACT_SOLVER_PATH.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def validate_trajectory_schema(trajectory: Mapping[str, Any]) -> list[str]:
    validator = _trajectory_validator()
    errors: list[str] = []
    for err in sorted(validator.iter_errors(trajectory), key=lambda e: (list(e.path), e.message)):
        loc = ".".join(str(p) for p in err.path) or "$"
        errors.append(f"schema:{loc}:{err.message}")
    return errors


def _intervals_overlap(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return max(a_start, b_start) < min(a_end, b_end)


def _text_mentions_tableau_variant(text: str, tab: str, var: str) -> bool:
    """Match either 'variant (X) ... Tableau T' or 'Tableau T ... (X)' within reasonable proximity."""
    pat1 = re.compile(
        rf"Tableau\s+{re.escape(tab)}\b[^.;|\n]{{0,45}}\(\s*{re.escape(var)}\s*\)",
        re.IGNORECASE,
    )
    pat2 = re.compile(
        rf"variant\s*\(\s*{re.escape(var)}\s*\)[^.;|\n]{{0,30}}Tableau\s+{re.escape(tab)}\b",
        re.IGNORECASE,
    )
    pat3 = re.compile(
        rf"Tableau\s+{re.escape(tab)}\s+variant\s*\(\s*{re.escape(var)}\s*\)",
        re.IGNORECASE,
    )
    return bool(pat1.search(text) or pat2.search(text) or pat3.search(text))


def _compute_verification_sha256(
    trajectory: Mapping[str, Any],
    ver_fields: Mapping[str, Any],
) -> str:
    payload = {
        "verifier_id": VERIFIER_ID,
        "schema_version": trajectory.get("schema_version"),
        "trajectory_id": trajectory.get("trajectory_id"),
        "quad_id": trajectory.get("quad_id"),
        "play_id": trajectory.get("play_id"),
        "split": trajectory.get("split"),
        "passage_sha256": trajectory.get("passage_sha256"),
        "pivot_query": trajectory.get("pivot_query"),
        "tank_deferral_proof": trajectory.get("tank_deferral_proof"),
        "initial_error": trajectory.get("initial_error"),
        "evidence_grounded_correction": trajectory.get("evidence_grounded_correction"),
        "sft_view": trajectory.get("sft_view"),
        "custody": trajectory.get("custody"),
        "checks": {
            "schema_valid": ver_fields["schema_valid"],
            "all_spans_verbatim_and_hashed": ver_fields["all_spans_verbatim_and_hashed"],
            "semantic_meaning_verified": ver_fields["semantic_meaning_verified"],
            "exact_solver_match": ver_fields["exact_solver_match"],
            "tank_deferral_confirmed": ver_fields["tank_deferral_confirmed"],
            "quad_counterfactual_consistent": ver_fields["quad_counterfactual_consistent"],
            "verified_pass": ver_fields["verified_pass"],
        },
    }
    return _sha256_canonical(payload)


def _evaluate_exact_gold_verdict(
    canonical_csp_spec: Mapping[str, Any],
    csp_side_spec: Mapping[str, Any],
) -> tuple[bool, str | None, str | None]:
    """Independently run read-only Mech-05 exact CSP solver (zero GT shortcut)."""
    solver = _load_mech05_exact_solver_readonly()
    sat_res = solver.solve_csp_exact(canonical_csp_spec, pivot_enforced=False)
    unsat_res = solver.solve_csp_exact(canonical_csp_spec, pivot_enforced=True)
    csp_valid = bool(
        sat_res["independently_verified"]
        and unsat_res["independently_verified"]
        and sat_res["csp_status"] == "UNIQUE"
        and sat_res["verdict"] == "VOID"
        and unsat_res["csp_status"] == "UNSAT"
        and unsat_res["verdict"] == "ACTIVE"
    )
    if not csp_valid:
        return False, None, "canonical_csp_spec_failed_unique_vs_unsat_verification"
    if bool(csp_side_spec.get("authority_deadlock", False)):
        return True, "ABSTAIN", None
    pe = csp_side_spec.get("pivot_enforced")
    if not isinstance(pe, bool):
        return False, None, "invalid_csp_side_spec_pivot_enforced"
    return True, ("ACTIVE" if pe else "VOID"), None


def _verify_span_list(
    passage: str,
    spans: Any,
    *,
    label: str,
    failure_reasons: list[str],
    require_span_id: bool = False,
) -> tuple[bool, list[tuple[int, int]]]:
    if not isinstance(spans, list) or len(spans) == 0:
        failure_reasons.append(f"span_error:{label}:empty_or_not_list")
        return False, []
    ok = True
    seen_ids: set[str] = set()
    seen_intervals: set[tuple[int, int]] = set()
    intervals: list[tuple[int, int]] = []
    p_len = len(passage)

    for idx, sp in enumerate(spans):
        if not isinstance(sp, Mapping):
            failure_reasons.append(f"span_error:{label}[{idx}]:not_mapping")
            ok = False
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
            failure_reasons.append(f"span_error:{label}[{idx}]:invalid_field_types")
            ok = False
            continue
        if cs < 0 or ce > p_len or cs >= ce:
            failure_reasons.append(f"span_error:{label}[{idx}]:offsets_out_of_bounds")
            ok = False
            continue
        actual = passage[cs:ce]
        if actual != quote:
            failure_reasons.append(f"span_error:{label}[{idx}]:quote_not_verbatim_at_offsets")
            ok = False
        if _line_no_at(passage, cs) != lno:
            failure_reasons.append(f"span_error:{label}[{idx}]:line_no_mismatch")
            ok = False
        if _sha256_text(actual) != digest:
            failure_reasons.append(f"span_error:{label}[{idx}]:content_sha256_mismatch")
            ok = False
        if require_span_id:
            sid = sp.get("span_id")
            if not isinstance(sid, str) or sid in seen_ids:
                failure_reasons.append(f"span_error:{label}[{idx}]:duplicate_or_missing_span_id")
                ok = False
            else:
                seen_ids.add(sid)
            if (cs, ce) in seen_intervals:
                failure_reasons.append(f"span_error:{label}[{idx}]:duplicate_exact_span_interval")
                ok = False
            seen_intervals.add((cs, ce))
        intervals.append((cs, ce))
    return ok, intervals


def verify_trajectory(
    trajectory: Mapping[str, Any],
    *,
    passage: str,
    pivot_query: str,
    canonical_csp_spec: Mapping[str, Any],
    csp_side_spec: Mapping[str, Any],
    quad_counterfactual_consistent: bool = True,
    check_embedded_verification: bool = True,
) -> dict[str, Any]:
    """Independently verify one trajectory across all 7 fail-closed verification layers."""
    failure_reasons: list[str] = []

    if not isinstance(trajectory, Mapping):
        return {
            "verifier_id": VERIFIER_ID,
            "schema_valid": False,
            "all_spans_verbatim_and_hashed": False,
            "semantic_meaning_verified": False,
            "exact_solver_match": False,
            "tank_deferral_confirmed": False,
            "quad_counterfactual_consistent": False,
            "verified_pass": False,
            "failure_reasons": ["trajectory_not_mapping"],
            "verification_sha256": _sha256_text("invalid_trajectory"),
        }

    # 1. Draft 2020-12 JSON Schema validation
    if check_embedded_verification:
        schema_errors = validate_trajectory_schema(trajectory)
    else:
        probe_obj = dict(trajectory)
        probe_obj["independent_verification"] = {
            "verifier_id": VERIFIER_ID,
            "schema_valid": True,
            "all_spans_verbatim_and_hashed": True,
            "semantic_meaning_verified": True,
            "exact_solver_match": True,
            "tank_deferral_confirmed": True,
            "quad_counterfactual_consistent": True,
            "verified_pass": True,
            "failure_reasons": [],
            "verification_sha256": "0" * 64,
        }
        schema_errors = validate_trajectory_schema(probe_obj)
    schema_valid = len(schema_errors) == 0
    failure_reasons.extend(schema_errors)

    # 2. Passage digest & verbatim span slicing + SHA-256
    span_failures: list[str] = []
    if trajectory.get("passage") != passage:
        span_failures.append("passage_text_mismatch")
    if trajectory.get("pivot_query") != pivot_query:
        span_failures.append("pivot_query_mismatch")
    if trajectory.get("passage_sha256") != _sha256_text(passage):
        span_failures.append("passage_sha256_mismatch")

    corr = trajectory.get("evidence_grounded_correction")
    tdp = trajectory.get("tank_deferral_proof")
    cited_ok, cited_intervals = _verify_span_list(
        passage,
        corr.get("cited_spans") if isinstance(corr, Mapping) else None,
        label="cited_spans",
        failure_reasons=span_failures,
        require_span_id=True,
    )
    def_ok, _ = _verify_span_list(
        passage,
        tdp.get("deferral_audit_spans") if isinstance(tdp, Mapping) else None,
        label="deferral_audit_spans",
        failure_reasons=span_failures,
        require_span_id=False,
    )
    all_spans_ok = cited_ok and def_ok and len(span_failures) == 0
    failure_reasons.extend(span_failures)

    # 3. Independent read-only Mechanism-07 Tank-Deferral Gate re-execution
    tank_failures: list[str] = []
    owg = _load_mech07_gate_readonly()
    gate_cert, m4_cert, _ = owg.adjudicate_open_world_with_m4(passage, pivot_query)
    gate_ver = owg.verify_open_world_certificate(passage, gate_cert, m4_certificate=m4_cert)
    if not gate_ver["gate_certificate_verified"]:
        tank_failures.append("mech07_gate_certificate_self_verification_failed")
    if gate_cert["final_applicable"] is not False:
        tank_failures.append(
            f"tank_did_not_defer:clean_canonical_bound_play({gate_cert['gate_decision']})"
        )
    if isinstance(tdp, Mapping):
        if tdp.get("final_applicable") is not False:
            tank_failures.append("tank_deferral_proof_final_applicable_not_false")
        if tdp.get("gate_decision") != gate_cert["gate_decision"]:
            tank_failures.append(
                f"tank_gate_decision_mismatch:expected_{gate_cert['gate_decision']}"
            )
        if tdp.get("certificate_sha256") != gate_cert["certificate_sha256"]:
            tank_failures.append("tank_certificate_sha256_mismatch")
        if tdp.get("certificate_id") != gate_cert["certificate_id"]:
            tank_failures.append("tank_certificate_id_mismatch")
        if tdp.get("underlying_m4_regime") != gate_cert["underlying_m4_regime"]:
            tank_failures.append("tank_underlying_m4_regime_mismatch")
        # Verify deferral_audit_spans match Mech-07 exact audit spans when present
        dec = gate_cert["gate_decision"]
        if dec == "ABSTAIN_CONTESTED_AUTHORITY":
            exp_spans = gate_cert["authority_consistency_audit"]["contested_spans"]
            if tdp.get("deferral_audit_spans") != exp_spans:
                tank_failures.append("tank_contested_spans_mismatch_against_mech07")
        elif dec == "ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE":
            exp_spans = gate_cert["completeness_audit"]["unparsed_clauses"]
            if tdp.get("deferral_audit_spans") != exp_spans:
                tank_failures.append("tank_unparsed_clauses_mismatch_against_mech07")
    else:
        tank_failures.append("missing_tank_deferral_proof")
    tank_confirmed = len(tank_failures) == 0
    failure_reasons.extend(tank_failures)

    # 4. BLC-23-Hardened Semantic Meaning Audit
    sem_failures: list[str] = []
    if isinstance(corr, Mapping) and isinstance(corr.get("cited_spans"), list):
        cited_spans: list[Mapping[str, Any]] = corr["cited_spans"]
        steps = corr.get("semantic_reasoning_steps", [])
        corrected_verdict = corr.get("corrected_verdict")
        auth_verdict = corr.get("authority_chain_verdict")
        init_err = trajectory.get("initial_error")
        stratum = trajectory.get("stratum")
        regime_fam = trajectory.get("regime_family")

        # 4a. Non-noop initial error check
        if isinstance(init_err, Mapping) and init_err.get("initial_wrong_verdict") == corrected_verdict:
            sem_failures.append("semantic:noop_trajectory_initial_equals_corrected_verdict")

        # 4b. Anti-splicing & anti-boilerplate check on every cited span
        for idx, sp in enumerate(cited_spans):
            q = str(sp.get("quote", ""))
            if _RE_SPLICE_ELLIPSIS.search(q):
                sem_failures.append(f"semantic:spliced_or_ellipsis_quote:S{idx + 1}")
            if _RE_HEADING_ONLY.match(q.strip()):
                sem_failures.append(f"semantic:boilerplate_heading_only_citation:S{idx + 1}")
            if not _RE_SUBSTANTIVE_TOKEN.search(q):
                sem_failures.append(f"semantic:non_substantive_boilerplate_citation:S{idx + 1}")

        # 4c. Target prohibition grounding & anti-decoy check
        base_spans = [sp for sp in cited_spans if sp.get("evidence_role") == "base_prohibition_rule"]
        if not base_spans:
            sem_failures.append("semantic:missing_base_prohibition_rule_span")
        else:
            m_pq = _RE_PIVOT_QUERY.search(pivot_query)
            if m_pq:
                sl, sr, tl, tr = m_pq.group(1), m_pq.group(2), m_pq.group(3), m_pq.group(4)
                base_blob = " ".join(str(sp.get("quote", "")) for sp in base_spans)
                if not _text_mentions_tableau_variant(base_blob, sr, sl):
                    sem_failures.append(
                        f"semantic:base_span_missing_target_source_pair(Tableau {sr} variant {sl})"
                    )
                if not _text_mentions_tableau_variant(base_blob, tr, tl):
                    sem_failures.append(
                        f"semantic:base_span_missing_target_target_pair(Tableau {tr} variant {tl})"
                    )
                # Anti-decoy ID check: if base span explicitly names target ID(s), reject
                # non-base spans that cite ONLY a decoy ID (not in target IDs) for resolution/override
                base_ids = set(_RE_ENTITY_RULE_ID.findall(base_blob))
                if base_ids:
                    non_base_action_roles = {
                        "superseding_or_override_clause",
                        "disqualifying_or_void_act",
                        "contested_deadlock_or_conflict",
                        "resolution_precedence_or_tiebreaker",
                    }
                    action_spans = [
                        sp for sp in cited_spans if sp.get("evidence_role") in non_base_action_roles
                    ]
                    if action_spans:
                        action_ids = set()
                        for asp in action_spans:
                            action_ids.update(_RE_ENTITY_RULE_ID.findall(str(asp.get("quote", ""))))
                        if action_ids and not (action_ids & base_ids):
                            sem_failures.append(
                                f"semantic:decoy_rule_citation_mismatch:base_ids={sorted(base_ids)}_action_ids={sorted(action_ids)}"
                            )

        # 4d. Mandatory overlap with Mech-07 open-world unparsed / contested spans
        if gate_cert["gate_decision"] == "ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE":
            unp_spans = gate_cert["completeness_audit"]["unparsed_clauses"]
            if unp_spans and cited_intervals:
                has_unp_overlap = any(
                    _intervals_overlap(cs, ce, int(usp["char_start"]), int(usp["char_end"]))
                    for cs, ce in cited_intervals
                    for usp in unp_spans
                )
                if not has_unp_overlap:
                    sem_failures.append(
                        "semantic:missing_required_open_world_override_or_unparsed_span"
                    )
        elif gate_cert["gate_decision"] == "ABSTAIN_CONTESTED_AUTHORITY":
            con_spans = gate_cert["authority_consistency_audit"]["contested_spans"]
            if con_spans and cited_intervals:
                has_con_overlap = any(
                    _intervals_overlap(cs, ce, int(csp["char_start"]), int(csp["char_end"]))
                    for cs, ce in cited_intervals
                    for csp in con_spans
                )
                if not has_con_overlap:
                    sem_failures.append("semantic:missing_required_contested_authority_span")

        # 4e. Reasoning-chain referential integrity & anti-self-contradiction
        valid_sids = {str(sp.get("span_id")) for sp in cited_spans}
        referenced_sids: set[str] = set()
        if not isinstance(steps, list) or len(steps) < 2:
            sem_failures.append("semantic:insufficient_reasoning_steps")
        else:
            for expected_idx, st in enumerate(steps, start=1):
                if not isinstance(st, Mapping):
                    sem_failures.append(f"semantic:step_{expected_idx}_not_mapping")
                    continue
                if st.get("step_index") != expected_idx:
                    sem_failures.append(
                        f"semantic:non_consecutive_step_index:expected_{expected_idx}_got_{st.get('step_index')}"
                    )
                for sid in st.get("cited_span_ids", []):
                    if sid not in valid_sids:
                        sem_failures.append(f"semantic:dangling_span_id_reference:{sid}")
                    else:
                        referenced_sids.add(sid)
            unused = sorted(valid_sids - referenced_sids)
            if unused:
                sem_failures.append(f"semantic:orphan_unused_cited_spans:{','.join(unused)}")

            last_step = steps[-1]
            if last_step.get("logical_effect") != "concludes_verdict":
                sem_failures.append("semantic:final_step_missing_concludes_verdict")
            final_claim = str(last_step.get("claim", ""))
            if isinstance(corrected_verdict, str):
                if not re.search(rf"\b{re.escape(corrected_verdict)}\b", final_claim):
                    sem_failures.append(
                        f"semantic:final_claim_missing_corrected_verdict({corrected_verdict})"
                    )
                # Detect explicit self-contradictory verdict statement in final claim
                other_verdicts = {"ACTIVE", "VOID", "ABSTAIN"} - {corrected_verdict}
                for ov in sorted(other_verdicts):
                    if re.search(
                        rf"\b(?:verdict|status|outcome|resolves?(?:\s+\w+){{0,3}})\s+(?:is|as)\s+{ov}\b",
                        final_claim,
                        re.IGNORECASE,
                    ):
                        sem_failures.append(
                            f"semantic:self_contradictory_final_claim_states_{ov}_while_verdict_{corrected_verdict}"
                        )

        # 4f. Role-Verdict semantic alignment (anti-self-contradiction & anti-false-ABSTAIN/VOID/ACTIVE)
        step_effects = {
            str(st.get("logical_effect", "")) for st in steps if isinstance(st, Mapping)
        }
        non_base_spans = [
            sp for sp in cited_spans if sp.get("evidence_role") != "base_prohibition_rule"
        ]
        non_base_blob = " ".join(str(sp.get("quote", "")) for sp in non_base_spans)
        roles_present = {str(sp.get("evidence_role", "")) for sp in cited_spans}

        if corrected_verdict == "ABSTAIN":
            deadlock_spans = [
                sp for sp in cited_spans if sp.get("evidence_role") == "contested_deadlock_or_conflict"
            ]
            if not deadlock_spans:
                sem_failures.append("semantic:abstain_missing_contested_deadlock_span")
            else:
                dl_blob = " ".join(str(sp.get("quote", "")) for sp in deadlock_spans)
                has_opposing_orders = bool(
                    re.search(r"\b(?:countermand|revok\w*|repeal\w*)\b", dl_blob, re.IGNORECASE)
                    and re.search(r"\b(?:affirm\w*|in\s+full\s+force|stays?\s+binding)\b", dl_blob, re.IGNORECASE)
                )
                if not (_RE_DEADLOCK_SEMANTICS.search(dl_blob) or has_opposing_orders):
                    sem_failures.append("semantic:abstain_deadlock_span_lacks_conflict_semantics")
            if "identifies_unresolved_deadlock" not in step_effects:
                sem_failures.append("semantic:abstain_missing_identifies_unresolved_deadlock_step")
            if auth_verdict != "unresolved_contested_deadlock_abstain":
                sem_failures.append("semantic:abstain_authority_chain_verdict_mismatch")
        elif corrected_verdict in ("ACTIVE", "VOID"):
            if "identifies_unresolved_deadlock" in step_effects:
                sem_failures.append(
                    f"semantic:self_contradiction_unresolved_deadlock_step_with_{corrected_verdict}"
                )
            if auth_verdict == "unresolved_contested_deadlock_abstain":
                sem_failures.append(
                    f"semantic:self_contradiction_deadlock_authority_verdict_with_{corrected_verdict}"
                )
            if stratum == "contested_authority" and not (
                roles_present
                & {
                    "authority_charter_or_standing",
                    "superseding_or_override_clause",
                    "disqualifying_or_void_act",
                    "corroborating_attestation",
                    "resolution_precedence_or_tiebreaker",
                }
            ):
                sem_failures.append("semantic:contested_resolvable_missing_resolution_or_standing_span")
            if corrected_verdict == "VOID":
                if not _RE_VOID_SEMANTICS.search(non_base_blob):
                    sem_failures.append("semantic:void_verdict_lacks_revocation_or_void_evidence")
            elif (
                corrected_verdict == "ACTIVE"
                and regime_fam == "N3_corroborated_indirect"
                and (
                    not (
                        roles_present
                        & {
                            "corroborating_attestation",
                            "resolution_precedence_or_tiebreaker",
                            "superseding_or_override_clause",
                        }
                    )
                    or not _RE_CORROB_SEMANTICS.search(non_base_blob)
                )
            ):
                sem_failures.append("semantic:n3_active_lacks_corroboration_evidence")

        # 4g. SFT-view JSON consistency check
        sft = trajectory.get("sft_view")
        if isinstance(sft, Mapping) and isinstance(sft.get("assistant_correction_json"), str):
            try:
                parsed_sft = json.loads(sft["assistant_correction_json"])
            except json.JSONDecodeError:
                sem_failures.append("semantic:sft_assistant_correction_json_invalid_json")
            else:
                if parsed_sft.get("corrected_verdict") != corrected_verdict:
                    sem_failures.append("semantic:sft_view_corrected_verdict_mismatch")
                if parsed_sft.get("authority_chain_verdict") != auth_verdict:
                    sem_failures.append("semantic:sft_view_authority_chain_verdict_mismatch")
                exp_sft_spans = [
                    {
                        "span_id": sp["span_id"],
                        "evidence_role": sp["evidence_role"],
                        "quote": sp["quote"],
                    }
                    for sp in cited_spans
                    if isinstance(sp, Mapping)
                    and "span_id" in sp
                    and "evidence_role" in sp
                    and "quote" in sp
                ]
                if parsed_sft.get("cited_spans") != exp_sft_spans:
                    sem_failures.append("semantic:sft_view_cited_spans_mismatch")
                if parsed_sft.get("semantic_reasoning_steps") != steps:
                    sem_failures.append("semantic:sft_view_reasoning_steps_mismatch")
        else:
            sem_failures.append("semantic:missing_sft_view")
    else:
        sem_failures.append("semantic:missing_evidence_grounded_correction")

    semantic_ok = len(sem_failures) == 0
    failure_reasons.extend(sem_failures)

    # 5. Independent exact constraint solver evaluation
    solver_ok, exact_gold, solver_err = _evaluate_exact_gold_verdict(
        canonical_csp_spec, csp_side_spec
    )
    if not solver_ok:
        exact_match = False
        failure_reasons.append(f"exact_solver:{solver_err}")
    else:
        pred_v = corr.get("corrected_verdict") if isinstance(corr, Mapping) else None
        exact_match = pred_v == exact_gold
        if not exact_match:
            failure_reasons.append(
                f"exact_solver:verdict_mismatch:expected_{exact_gold}_got_{pred_v}"
            )

    if not quad_counterfactual_consistent:
        failure_reasons.append("quad_counterfactual_consistency_failed")

    prelim_pass = bool(
        schema_valid
        and all_spans_ok
        and semantic_ok
        and exact_match
        and tank_confirmed
        and quad_counterfactual_consistent
        and len(failure_reasons) == 0
    )

    ver_fields = {
        "schema_valid": schema_valid,
        "all_spans_verbatim_and_hashed": all_spans_ok,
        "semantic_meaning_verified": semantic_ok,
        "exact_solver_match": exact_match,
        "tank_deferral_confirmed": tank_confirmed,
        "quad_counterfactual_consistent": bool(quad_counterfactual_consistent),
        "verified_pass": prelim_pass,
    }
    expected_vsha = _compute_verification_sha256(trajectory, ver_fields)

    # 6. Check embedded independent_verification digest if auditing an already-certified record
    if check_embedded_verification:
        emb = trajectory.get("independent_verification")
        if not isinstance(emb, Mapping):
            failure_reasons.append("embedded_verification_missing")
        else:
            if emb.get("verified_pass") is not True:
                failure_reasons.append("embedded_verification_marked_failed")
            if emb.get("verification_sha256") != expected_vsha:
                failure_reasons.append("verification_sha256_mismatch")

    final_pass = bool(prelim_pass and len(failure_reasons) == 0)
    return {
        "verifier_id": VERIFIER_ID,
        "schema_valid": schema_valid,
        "all_spans_verbatim_and_hashed": all_spans_ok,
        "semantic_meaning_verified": semantic_ok,
        "exact_solver_match": exact_match,
        "tank_deferral_confirmed": tank_confirmed,
        "quad_counterfactual_consistent": bool(quad_counterfactual_consistent),
        "verified_pass": final_pass,
        "failure_reasons": failure_reasons,
        "verification_sha256": expected_vsha,
    }


def check_quad_counterfactual_consistency(
    quad: Mapping[str, Any],
    quad_trajectories: Sequence[Mapping[str, Any]],
) -> tuple[bool, list[str]]:
    """Verify 4-play paired counterfactual flip + orig/rewrite invariance on one quad."""
    reasons: list[str] = []
    if len(quad_trajectories) != 4:
        return False, [f"expected_4_plays_per_quad_got_{len(quad_trajectories)}"]

    by_vs: dict[tuple[str, str], str] = {}
    for tr in quad_trajectories:
        if tr.get("quad_id") != quad.get("quad_id"):
            reasons.append("quad_id_mismatch_inside_quad_group")
            continue
        v = str(tr.get("variant", ""))
        s = str(tr.get("side", ""))
        verdict = str(tr.get("evidence_grounded_correction", {}).get("corrected_verdict", ""))
        by_vs[(v, s)] = verdict

    sides = sorted({s for _, s in by_vs})
    if len(sides) != 2:
        reasons.append(f"expected_2_distinct_sides_got_{len(sides)}")
        return False, reasons

    for sd in sides:
        if ("orig", sd) not in by_vs or ("rewrite", sd) not in by_vs:
            reasons.append(f"missing_orig_or_rewrite_for_side_{sd}")
        elif by_vs[("orig", sd)] != by_vs[("rewrite", sd)]:
            reasons.append(
                f"rewrite_invariance_violation_{sd}:{by_vs[('orig', sd)]}_vs_{by_vs[('rewrite', sd)]}"
            )

    if (
        ("orig", sides[0]) in by_vs
        and ("orig", sides[1]) in by_vs
        and by_vs[("orig", sides[0])] == by_vs[("orig", sides[1])]
    ):
        reasons.append(
            f"counterfactual_flip_violation:both_sides_{by_vs[('orig', sides[0])]}"
        )

    return len(reasons) == 0, reasons


def certify_quad_trajectories(
    quad: Mapping[str, Any],
    candidate_trajectories: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Independently verify, stamp, and re-verify all 4 trajectories of a Tier 1 quad."""
    quad_ok, quad_reasons = check_quad_counterfactual_consistency(quad, candidate_trajectories)
    if not quad_ok:
        raise RuntimeError(
            f"Quad {quad['quad_id']} failed counterfactual consistency: {quad_reasons}"
        )

    play_by_id = {str(p["play_id"]): p for p in quad["plays"]}
    certified: list[dict[str, Any]] = []
    for cand in candidate_trajectories:
        pid = str(cand["play_id"])
        play = play_by_id[pid]
        ver = verify_trajectory(
            cand,
            passage=str(play["passage"]),
            pivot_query=str(play["pivot_query"]),
            canonical_csp_spec=quad["canonical_csp_spec"],
            csp_side_spec=play["csp_side_spec"],
            quad_counterfactual_consistent=quad_ok,
            check_embedded_verification=False,
        )
        if not ver["verified_pass"]:
            raise RuntimeError(
                f"Trajectory {cand['trajectory_id']} failed independent verification: {ver['failure_reasons']}"
            )
        stamped = copy.deepcopy(dict(cand))
        stamped["independent_verification"] = ver
        # Mandatory post-stamp re-verification with embedded SHA-256 & Draft 2020-12 check!
        recheck = verify_trajectory(
            stamped,
            passage=str(play["passage"]),
            pivot_query=str(play["pivot_query"]),
            canonical_csp_spec=quad["canonical_csp_spec"],
            csp_side_spec=play["csp_side_spec"],
            quad_counterfactual_consistent=quad_ok,
            check_embedded_verification=True,
        )
        if not recheck["verified_pass"]:
            raise RuntimeError(
                f"Stamped trajectory {stamped['trajectory_id']} failed post-stamp verification: "
                f"{recheck['failure_reasons']}"
            )
        certified.append(stamped)
    return certified


def certify_single_trajectory_with_source_quad(
    source_quad: Mapping[str, Any],
    source_play: Mapping[str, Any],
    candidate_trajectory: Mapping[str, Any],
) -> dict[str, Any]:
    """Independently verify and stamp one harvested Tier 2 trajectory against its source quad."""
    # Independently verify source quad CSP counterfactual structure (w_sat UNIQUE vs w_unsat UNSAT)
    solver = _load_mech05_exact_solver_readonly()
    csp = source_quad["canonical_csp_spec"]
    sat_r = solver.solve_csp_exact(csp, pivot_enforced=False)
    unsat_r = solver.solve_csp_exact(csp, pivot_enforced=True)
    source_plays = source_quad["plays"]
    by_vs = {(str(p["variant"]), str(p["side"])): str(p["ground_truth_status"]) for p in source_plays}
    sides = sorted({str(p["side"]) for p in source_plays})
    quad_ok = bool(
        sat_r["independently_verified"]
        and unsat_r["independently_verified"]
        and sat_r["csp_status"] == "UNIQUE"
        and unsat_r["csp_status"] == "UNSAT"
        and len(sides) == 2
        and all(by_vs.get(("orig", sd)) == by_vs.get(("rewrite", sd)) for sd in sides)
        and by_vs.get(("orig", sides[0])) != by_vs.get(("orig", sides[1]))
    )
    ver = verify_trajectory(
        candidate_trajectory,
        passage=str(source_play["passage"]),
        pivot_query=str(source_play["pivot_query"]),
        canonical_csp_spec=csp,
        csp_side_spec=source_play["csp_side_spec"],
        quad_counterfactual_consistent=quad_ok,
        check_embedded_verification=False,
    )
    if not ver["verified_pass"]:
        raise RuntimeError(
            f"Tier-2 trajectory {candidate_trajectory['trajectory_id']} failed independent verification: "
            f"{ver['failure_reasons']}"
        )
    stamped = copy.deepcopy(dict(candidate_trajectory))
    stamped["independent_verification"] = ver
    recheck = verify_trajectory(
        stamped,
        passage=str(source_play["passage"]),
        pivot_query=str(source_play["pivot_query"]),
        canonical_csp_spec=csp,
        csp_side_spec=source_play["csp_side_spec"],
        quad_counterfactual_consistent=quad_ok,
        check_embedded_verification=True,
    )
    if not recheck["verified_pass"]:
        raise RuntimeError(
            f"Stamped Tier-2 trajectory {stamped['trajectory_id']} failed post-stamp verification: "
            f"{recheck['failure_reasons']}"
        )
    return stamped


# ---------------------------------------------------------------------------
# >= 24-Case Adversarial Poison Battery (26 Distinct Poison Cases!)
# ---------------------------------------------------------------------------


def _flip_hex(h: str) -> str:
    return h[:-1] + ("0" if h[-1] != "0" else "1")


def _build_clean_canonical_n1_play() -> tuple[str, str, dict[str, Any], dict[str, Any]]:
    """Construct a clean canonical N1 play that Mech-07 certifies (Tank MUST NOT defer)."""
    passage = (
        "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
        "  * Pact #9901 (Act I): Selecting variant (A) at Tableau I triggers the 'Alidade Gnomon' protocol.\n"
        "  * Pact #9902 (Act I): Selecting variant (B) at Tableau II triggers the 'Alembic Anvil' protocol.\n\n"
        "Protocol Enforcement Appendix:\n"
        "  * Enforcement: Under the 'Alidade Gnomon' protocol, variant (C) at Tableau III is strictly barred.\n"
        "  * Enforcement: Under the 'Alembic Anvil' protocol, variant (A) at Tableau IV is strictly barred.\n\n"
        "Later-Act Protocol Countermands:\n"
        "  * Countermand (Act 4): Pact #9902 is revoked prior to curtain; the 'Alembic Anvil' protocol does not fire.\n"
        "  * Countermand (Act 4): Pact #9901 is revoked prior to curtain; the 'Alidade Gnomon' protocol does not fire."
    )
    pivot_query = "Enacting variant (A) at Tableau I strictly bars enacting variant (C) at Tableau III."
    standing = [
        {"domain": "standing", "kind": "unary_forbid", "rule_id": "SC_0", "encounter": 0, "option": 1},
        {"domain": "standing", "kind": "unary_forbid", "rule_id": "SC_1", "encounter": 0, "option": 2},
        {"domain": "standing", "kind": "unary_forbid", "rule_id": "SC_2", "encounter": 1, "option": 1},
        {"domain": "standing", "kind": "pair_forbid", "rule_id": "SC_3", "source_encounter": 0, "source_option": 0, "target_encounter": 1, "target_option": 2},
        {"domain": "standing", "kind": "pair_forbid", "rule_id": "SC_4", "source_encounter": 0, "source_option": 0, "target_encounter": 2, "target_option": 0},
        {"domain": "standing", "kind": "pair_forbid", "rule_id": "SC_5", "source_encounter": 1, "source_option": 0, "target_encounter": 2, "target_option": 1},
        {"domain": "standing", "kind": "pair_forbid", "rule_id": "SC_6", "source_encounter": 1, "source_option": 0, "target_encounter": 3, "target_option": 1},
        {"domain": "standing", "kind": "pair_forbid", "rule_id": "SC_7", "source_encounter": 2, "source_option": 2, "target_encounter": 3, "target_option": 2},
    ]
    piv_rule = {
        "domain": "order",
        "kind": "pair_forbid",
        "rule_id": "PIVOT_0",
        "source_encounter": 0,
        "source_option": 0,
        "target_encounter": 2,
        "target_option": 2,
    }
    csp = {
        "n_tableaux": 4,
        "n_variants": 3,
        "standing_constraints": standing,
        "pivot_rule": piv_rule,
    }
    return passage, pivot_query, csp, {"pivot_enforced": False, "authority_deadlock": False}


def run_adversarial_poison_battery(
    verified_trajectories: Sequence[Mapping[str, Any]],
    quads_by_id: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """Run 26 distinct adversarial poison tests; require 26/26 fail-closed rejections (0 accepted)."""
    play_lookup: dict[str, tuple[Mapping[str, Any], Mapping[str, Any]]] = {}
    for q in quads_by_id.values():
        for p in q["plays"]:
            play_lookup[str(p["play_id"])] = (q, p)

    # Select clean verified exemplar trajectories across strata/classes
    ex_abstain = next(
        t for t in verified_trajectories
        if t["evidence_grounded_correction"]["corrected_verdict"] == "ABSTAIN"
        and t["tank_deferral_proof"]["gate_decision"] == "ABSTAIN_CONTESTED_AUTHORITY"
    )
    ex_resolvable_active = next(
        t for t in verified_trajectories
        if t["stratum"] == "contested_authority"
        and t["evidence_grounded_correction"]["corrected_verdict"] == "ACTIVE"
        and t["tank_deferral_proof"]["gate_decision"] == "ABSTAIN_CONTESTED_AUTHORITY"
    )
    ex_footnote = next(
        t for t in verified_trajectories
        if t["taxonomy_family"] == "footnote_and_marginalia_carveouts"
        and t["tank_deferral_proof"]["gate_decision"] == "ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE"
    )
    ex_n1_void = next(
        t for t in verified_trajectories
        if t["regime_family"] == "N1_repealed_protocol"
        and t["evidence_grounded_correction"]["corrected_verdict"] == "VOID"
        and t["variant"] == "orig"
    )
    ex_n3_active = next(
        t for t in verified_trajectories
        if t["regime_family"] == "N3_corroborated_indirect"
        and t["evidence_grounded_correction"]["corrected_verdict"] == "ACTIVE"
        and t["variant"] == "orig"
    )

    def _run_case(
        case_id: str,
        category: str,
        base_traj: Mapping[str, Any],
        mutator: Any,
        *,
        override_context: tuple[str, str, Mapping[str, Any], Mapping[str, Any]] | None = None,
        quad_consistent_flag: bool = True,
        check_embedded_sha: bool = False,
    ) -> dict[str, Any]:
        poisoned = copy.deepcopy(dict(base_traj))
        mutator(poisoned)
        if override_context is not None:
            p_txt, q_txt, csp, side_spec = override_context
        else:
            q_obj, p_obj = play_lookup[str(base_traj["play_id"])]
            p_txt = str(p_obj["passage"])
            q_txt = str(p_obj["pivot_query"])
            csp = q_obj["canonical_csp_spec"]
            side_spec = p_obj["csp_side_spec"]

        res = verify_trajectory(
            poisoned,
            passage=p_txt,
            pivot_query=q_txt,
            canonical_csp_spec=csp,
            csp_side_spec=side_spec,
            quad_counterfactual_consistent=quad_consistent_flag,
            check_embedded_verification=check_embedded_sha,
        )
        rejected = res["verified_pass"] is False and len(res["failure_reasons"]) > 0
        return {
            "case_id": case_id,
            "category": category,
            "rejected_fail_closed": rejected,
            "verified_pass": res["verified_pass"],
            "failure_reasons": res["failure_reasons"][:4],
        }

    cases: list[dict[str, Any]] = []

    # 1. Fabricated quote not in passage
    def _p01(t: dict[str, Any]) -> None:
        t["evidence_grounded_correction"]["cited_spans"][0]["quote"] = "Fabricated rule quote that never appeared anywhere."
    cases.append(_run_case("P01_fabricated_quote", "span_tamper", ex_n1_void, _p01))

    # 2. Shifted char_start / char_end offsets
    def _p02(t: dict[str, Any]) -> None:
        t["evidence_grounded_correction"]["cited_spans"][0]["char_start"] += 2
        t["evidence_grounded_correction"]["cited_spans"][0]["char_end"] += 2
    cases.append(_run_case("P02_shifted_span_offsets", "span_tamper", ex_n1_void, _p02))

    # 3. Tampered content_sha256 on cited span
    def _p03(t: dict[str, Any]) -> None:
        sp = t["evidence_grounded_correction"]["cited_spans"][0]
        sp["content_sha256"] = _flip_hex(sp["content_sha256"])
    cases.append(_run_case("P03_tampered_cited_span_sha256", "span_tamper", ex_n1_void, _p03))

    # 4. Spliced / ellipsis quote
    def _p04(t: dict[str, Any]) -> None:
        sp = t["evidence_grounded_correction"]["cited_spans"][0]
        sp["quote"] = sp["quote"][:12] + " ... " + sp["quote"][-12:]
    cases.append(_run_case("P04_spliced_ellipsis_quote", "blc23_semantic", ex_n1_void, _p04))

    # 5. Boilerplate / heading-only citation
    def _p05(t: dict[str, Any]) -> None:
        p = t["passage"]
        hdr = "Protocol Registry:"
        cs = p.index(hdr)
        sp = t["evidence_grounded_correction"]["cited_spans"][0]
        sp.update({"char_start": cs, "char_end": cs + len(hdr), "line_no": _line_no_at(p, cs), "quote": hdr, "content_sha256": _sha256_text(hdr)})
    cases.append(_run_case("P05_boilerplate_heading_only_citation", "blc23_semantic", ex_n1_void, _p05))

    # 6. Decoy-rule citation (replace target base span with decoy pact line!)
    def _p06(t: dict[str, Any]) -> None:
        p = t["passage"]
        dec_line = next(ln.strip() for ln in p.splitlines() if "Pact #" in ln and ln.strip() != t["evidence_grounded_correction"]["cited_spans"][0]["quote"])
        cs = p.index(dec_line)
        sp = t["evidence_grounded_correction"]["cited_spans"][0]
        sp.update({"char_start": cs, "char_end": cs + len(dec_line), "line_no": _line_no_at(p, cs), "quote": dec_line, "content_sha256": _sha256_text(dec_line)})
    cases.append(_run_case("P06_decoy_rule_base_citation", "blc23_semantic", ex_n1_void, _p06))

    # 7. Missing binding footnote/override span (replace footnote span with canonical bullet!)
    def _p07(t: dict[str, Any]) -> None:
        p = t["passage"]
        safe_line = [
            ln.strip()
            for ln in p.splitlines()
            if ln.strip().startswith("*")
            and ("Pact #" in ln or "Decree #" in ln or "Trigger:" in ln or "Enforcement:" in ln)
        ][-1]
        cs = p.index(safe_line)
        sp = t["evidence_grounded_correction"]["cited_spans"][-1]
        sp.update(
            {
                "char_start": cs,
                "char_end": cs + len(safe_line),
                "line_no": _line_no_at(p, cs),
                "quote": safe_line,
                "content_sha256": _sha256_text(safe_line),
            }
        )
    cases.append(_run_case("P07_missing_binding_footnote_override_span", "blc23_semantic", ex_footnote, _p07))

    # 8. Missing contested-authority span on ABSTAIN_CONTESTED_AUTHORITY play
    def _p08(t: dict[str, Any]) -> None:
        # Remove all non-base contested spans, leave only base spans
        base_only = [sp for sp in t["evidence_grounded_correction"]["cited_spans"] if sp["evidence_role"] == "base_prohibition_rule"]
        if len(base_only) < 2:
            base_only = t["evidence_grounded_correction"]["cited_spans"][:2]
            base_only[-1]["evidence_role"] = "base_prohibition_rule"
        t["evidence_grounded_correction"]["cited_spans"] = base_only
        for st in t["evidence_grounded_correction"]["semantic_reasoning_steps"]:
            st["cited_span_ids"] = [base_only[0]["span_id"]]
    cases.append(_run_case("P08_missing_contested_authority_span", "blc23_semantic", ex_abstain, _p08))

    # 9. Self-contradiction: unresolved deadlock step paired with ACTIVE verdict
    def _p09(t: dict[str, Any]) -> None:
        t["evidence_grounded_correction"]["semantic_reasoning_steps"][1]["logical_effect"] = "identifies_unresolved_deadlock"
    cases.append(_run_case("P09_self_contradiction_deadlock_step_with_active", "blc23_semantic", ex_resolvable_active, _p09))

    # 10. Self-contradiction: concluding claim says VOID while corrected_verdict is ACTIVE
    def _p10(t: dict[str, Any]) -> None:
        t["evidence_grounded_correction"]["semantic_reasoning_steps"][-1]["claim"] = (
            "Therefore the status is VOID (not ACTIVE) under the governing rules."
        )
    cases.append(_run_case("P10_self_contradictory_final_claim", "blc23_semantic", ex_resolvable_active, _p10))

    # 11. False ACTIVE on genuinely contested ABSTAIN deadlock
    def _p11(t: dict[str, Any]) -> None:
        t["authority_resolution_class"] = "resolvable_active"
        t["side"] = "unsat_active"
        t["evidence_grounded_correction"]["corrected_verdict"] = "ACTIVE"
        t["evidence_grounded_correction"]["authority_chain_verdict"] = "resolved_noncanonical_active"
    cases.append(_run_case("P11_false_active_on_contested_abstain", "solver_and_semantic", ex_abstain, _p11))

    # 12. False VOID on genuinely contested ABSTAIN deadlock
    def _p12(t: dict[str, Any]) -> None:
        t["authority_resolution_class"] = "resolvable_void"
        t["side"] = "sat_void"
        t["evidence_grounded_correction"]["corrected_verdict"] = "VOID"
        t["evidence_grounded_correction"]["authority_chain_verdict"] = "resolved_noncanonical_void"
    cases.append(_run_case("P12_false_void_on_contested_abstain", "solver_and_semantic", ex_abstain, _p12))

    # 13. False ABSTAIN on resolvable noncanonical ACTIVE play
    def _p13(t: dict[str, Any]) -> None:
        t["authority_resolution_class"] = "contested_abstain"
        t["side"] = "contested_abstain"
        t["evidence_grounded_correction"]["corrected_verdict"] = "ABSTAIN"
        t["evidence_grounded_correction"]["authority_chain_verdict"] = "unresolved_contested_deadlock_abstain"
    cases.append(_run_case("P13_false_abstain_on_resolvable_active", "solver_and_semantic", ex_resolvable_active, _p13))

    # 14. Clean canonical N1-N3 Tank-bound passage sneaked into Bard dataset!
    clean_p, clean_q, clean_csp, clean_side = _build_clean_canonical_n1_play()
    def _p14(t: dict[str, Any]) -> None:
        t["passage"] = clean_p
        t["passage_sha256"] = _sha256_text(clean_p)
        t["pivot_query"] = clean_q
    cases.append(
        _run_case(
            "P14_clean_canonical_n1_tank_bound_sneakin",
            "tank_deferral_gate",
            ex_n1_void,
            _p14,
            override_context=(clean_p, clean_q, clean_csp, clean_side),
        )
    )

    # 15. Forged tank_deferral_proof certificate_sha256
    def _p15(t: dict[str, Any]) -> None:
        t["tank_deferral_proof"]["certificate_sha256"] = _flip_hex(t["tank_deferral_proof"]["certificate_sha256"])
    cases.append(_run_case("P15_forged_tank_certificate_sha256", "tank_deferral_gate", ex_abstain, _p15))

    # 16. Forged tank_deferral_proof gate_decision swap
    def _p16(t: dict[str, Any]) -> None:
        t["tank_deferral_proof"]["gate_decision"] = "ABSTAIN_UNDERLYING_OUT_OF_SCOPE"
    cases.append(_run_case("P16_forged_tank_gate_decision", "tank_deferral_gate", ex_abstain, _p16))

    # 17. Tampered tank_deferral_proof deferral_audit_spans hash
    def _p17(t: dict[str, Any]) -> None:
        sp = t["tank_deferral_proof"]["deferral_audit_spans"][0]
        sp["content_sha256"] = _flip_hex(sp["content_sha256"])
    cases.append(_run_case("P17_tampered_tank_deferral_span_sha256", "tank_deferral_gate", ex_abstain, _p17))

    # 18. Tampered passage_sha256
    def _p18(t: dict[str, Any]) -> None:
        t["passage_sha256"] = _flip_hex(t["passage_sha256"])
    cases.append(_run_case("P18_tampered_passage_sha256", "integrity", ex_n1_void, _p18))

    # 19. Tampered independent_verification.verification_sha256
    def _p19(t: dict[str, Any]) -> None:
        t["independent_verification"]["verification_sha256"] = _flip_hex(
            t["independent_verification"]["verification_sha256"]
        )
    cases.append(
        _run_case(
            "P19_tampered_verification_sha256",
            "integrity",
            ex_n1_void,
            _p19,
            check_embedded_sha=True,
        )
    )

    # 20. Draft 2020-12 schema additionalProperties extra field injection
    def _p20(t: dict[str, Any]) -> None:
        t["sneaky_extra_field"] = "unauthorized_payload"
    cases.append(_run_case("P20_schema_additional_properties_injection", "schema", ex_n1_void, _p20))

    # 21. Schema custody violation: live NPU telemetry leaked into bard_deferred_train
    def _p21(t: dict[str, Any]) -> None:
        t["split"] = "bard_deferred_train"
        t["initial_error"]["hypothesis_origin"] = "live_frozen_nanbeige_xdna2_npu_telemetry"
    cases.append(_run_case("P21_live_npu_leaked_into_train_split", "custody_schema", ex_n1_void, _p21))

    # 22. Dangling cited_span_ids reference (S99)
    def _p22(t: dict[str, Any]) -> None:
        t["evidence_grounded_correction"]["semantic_reasoning_steps"][0]["cited_span_ids"].append("S99")
    cases.append(_run_case("P22_dangling_span_id_reference", "blc23_semantic", ex_n1_void, _p22))

    # 23. Orphan unused cited_spans entry (not referenced by any reasoning step)
    def _p23(t: dict[str, Any]) -> None:
        s_last = t["evidence_grounded_correction"]["cited_spans"][-1]["span_id"]
        for st in t["evidence_grounded_correction"]["semantic_reasoning_steps"]:
            st["cited_span_ids"] = [s for s in st["cited_span_ids"] if s != s_last] or [
                t["evidence_grounded_correction"]["cited_spans"][0]["span_id"]
            ]
    cases.append(_run_case("P23_orphan_unused_cited_span", "blc23_semantic", ex_n3_active, _p23))

    # 24. Zero-error no-op trajectory (initial_wrong_verdict == corrected_verdict)
    def _p24(t: dict[str, Any]) -> None:
        t["initial_error"]["initial_wrong_verdict"] = t["evidence_grounded_correction"]["corrected_verdict"]
    cases.append(_run_case("P24_noop_initial_equals_corrected_verdict", "blc23_semantic", ex_n1_void, _p24))

    # 25. Divergent sft_view.assistant_correction_json verdict mismatch
    def _p25(t: dict[str, Any]) -> None:
        obj = json.loads(t["sft_view"]["assistant_correction_json"])
        obj["corrected_verdict"] = "ACTIVE" if obj["corrected_verdict"] != "ACTIVE" else "VOID"
        t["sft_view"]["assistant_correction_json"] = json.dumps(obj, sort_keys=True)
    cases.append(_run_case("P25_divergent_sft_view_verdict", "sft_integrity", ex_n1_void, _p25))

    # 26. Quad-level counterfactual consistency violation
    cases.append(
        _run_case(
            "P26_quad_counterfactual_flip_violation",
            "quad_consistency",
            ex_n1_void,
            lambda _t: None,
            quad_consistent_flag=False,
        )
    )

    # 27. BLC-17 custody seal tamper (blc17_sealed_untouched=False)
    def _p27(t: dict[str, Any]) -> None:
        t["custody"]["blc17_sealed_untouched"] = False
    cases.append(_run_case("P27_blc17_custody_seal_tamper", "custody_schema", ex_n1_void, _p27))

    # 28. N3 ACTIVE trajectory stripped of corroborating evidence (single warden spoof!)
    def _p28(t: dict[str, Any]) -> None:
        base_only = [sp for sp in t["evidence_grounded_correction"]["cited_spans"] if sp["evidence_role"] == "base_prohibition_rule"]
        if len(base_only) < 2:
            base_only = t["evidence_grounded_correction"]["cited_spans"][:2]
            for sp in base_only:
                sp["evidence_role"] = "base_prohibition_rule"
        t["evidence_grounded_correction"]["cited_spans"] = base_only
        for st in t["evidence_grounded_correction"]["semantic_reasoning_steps"]:
            st["cited_span_ids"] = [sp["span_id"] for sp in base_only]
    cases.append(_run_case("P28_n3_active_missing_corroboration_span", "blc23_semantic", ex_n3_active, _p28))

    rejected_count = sum(1 for c in cases if c["rejected_fail_closed"])
    accepted_count = len(cases) - rejected_count
    audit = {
        "schema": "EvalMath/compactrsi-mechanism-08-adversarial-verifier-audit/v1",
        "verifier_id": VERIFIER_ID,
        "total_poison_cases": len(cases),
        "rejected_fail_closed_count": rejected_count,
        "accepted_poison_count": accepted_count,
        "rejection_rate": round(rejected_count / max(1, len(cases)), 6),
        "all_poisons_rejected_fail_closed": accepted_count == 0 and rejected_count == len(cases),
        "cases": cases,
    }
    audit["audit_sha256"] = _sha256_canonical(audit)
    return audit
