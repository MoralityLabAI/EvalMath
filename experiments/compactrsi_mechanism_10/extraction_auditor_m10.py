"""Independent 4-Stage BLC-23 Extraction Auditor Wrapper & Adversarial Self-Test (COMPACTRSI-MECHANISM-10).

Imports read-only Mechanism-09 `extraction_four_stage_auditor.py` (`audit_stage_a`, `audit_stage_b`,
`solve_from_extracted`, `evaluate_exact_gold_verdict`, `parse_model_extraction_json`,
`summarize_audit_slice`) so every metric is 100% comparable across Mechanism-09 and Mechanism-10.

Adds:
  1. Cross-genre anti-decoy hardening on Panel 1 (`target_rule_id` vs `decoy_rule_id` check so
     citing ONLY the decoy order fails Stage B even on non-theatrical passages).
  2. Unconditional Draft 2020-12 schema validation against
     `experiments/compactrsi_mechanism_10/schemas/structural_retrieval_eval.v1.schema.json`.
  3. 20-case adversarial self-test (including cross-genre lexical-trap misclassification,
     cross-genre decoy-only citation, and degenerate always-ABSTAIN guard).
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

AUDITOR_ID = "mech10_independent_four_stage_auditor_v1"
SCHEMA_VERSION = "compactrsi.structural_retrieval_eval.v1"
EXPERIMENT_ID = "COMPACTRSI-MECHANISM-10"

REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = EXP_DIR / "schemas" / "structural_retrieval_eval.v1.schema.json"
MECH09_AUDITOR_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_09" / "extraction_four_stage_auditor.py"
)

_RE_RULE_NUM = re.compile(r"#(\d+)\b")


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(
        obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


@lru_cache(maxsize=1)
def _load_mech09_auditor_readonly() -> Any:
    mod_name = "_mech10_ro_mech09_auditor"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, MECH09_AUDITOR_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Failed to load read-only Mech-09 auditor: {MECH09_AUDITOR_PATH.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


@lru_cache(maxsize=1)
def load_m10_audit_schema() -> dict[str, Any]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


@lru_cache(maxsize=1)
def _m10_record_validator() -> Draft202012Validator:
    return Draft202012Validator(load_m10_audit_schema())


def validate_m10_audit_record_schema(record: Mapping[str, Any]) -> list[str]:
    validator = _m10_record_validator()
    errs: list[str] = []
    for err in sorted(validator.iter_errors(record), key=lambda e: (list(e.path), e.message)):
        loc = ".".join(str(p) for p in err.path) or "$"
        errs.append(f"m10_record_schema:{loc}:{err.message}")
    return errs


def parse_model_extraction_json(raw_text: str) -> tuple[dict[str, Any] | None, list[str]]:
    return _load_mech09_auditor_readonly().parse_model_extraction_json(raw_text)


def evaluate_exact_gold_verdict(
    canonical_csp_spec: Mapping[str, Any],
    csp_side_spec: Mapping[str, Any],
) -> tuple[bool, str]:
    return _load_mech09_auditor_readonly().evaluate_exact_gold_verdict(
        canonical_csp_spec, csp_side_spec
    )


def summarize_audit_slice(records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    return _load_mech09_auditor_readonly().summarize_audit_slice(records)


def audit_single_play_m10(
    *,
    arm_id: str,
    panel_id: str,
    surface_genre: str,
    structural_category: str,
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
    target_rule_id: str | None,
    decoy_rule_id: str | None,
    retrieved_exemplar_ids: Sequence[str],
    prompt_tokens: int,
    completion_tokens: int,
    wall_latency_s: float,
    raw_generated_text: str,
    preparsed_payload: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Run exact Mech-09 4-stage BLC-23 audit + cross-genre anti-decoy hardening + Draft 2020-12 validation."""
    m9 = _load_mech09_auditor_readonly()
    _, gold_verdict = m9.evaluate_exact_gold_verdict(canonical_csp_spec, csp_side_spec)

    # Stage A (exact Mech-09)
    payload, stage_a = m9.audit_stage_a(passage, raw_generated_text, preparsed_payload=preparsed_payload)

    # Stage B (exact Mech-09 + Panel 1 cross-genre decoy-rule-id hardening)
    stage_b = dict(
        m9.audit_stage_b(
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
    )
    if stage_a["passed"] and target_rule_id and decoy_rule_id:
        vq = [str(m["quote"]) for m in stage_a["quote_matches"] if m["verbatim_ok"]]
        cited_nums = set(_RE_RULE_NUM.findall("\n".join(vq)))
        if decoy_rule_id in cited_nums and target_rule_id not in cited_nums:
            stage_b["anti_decoy_passed"] = False
            stage_b["passed"] = False
            reasons = list(stage_b["failure_reasons"])
            reasons.append(f"stage_b:cross_genre_decoy_only_rule_id_cited:#{decoy_rule_id}")
            stage_b["failure_reasons"] = reasons

    # Stage C (exact Mech-09 — NEVER reads payload["verdict"]!)
    verified_quotes = [str(m["quote"]) for m in stage_a["quote_matches"] if m["verbatim_ok"]]
    solver_verdict, csp_ok, c_reasons = m9.solve_from_extracted(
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

    # Stage D (exact Mech-09)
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
        "surface_genre": surface_genre,
        "structural_category": structural_category,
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
    schema_errs = validate_m10_audit_record_schema(rec)
    if schema_errs:
        raise RuntimeError(f"M10 audit record failed Draft 2020-12 schema: {schema_errs}")
    return rec


def run_m10_adversarial_auditor_self_test(eval_plays: Sequence[Any]) -> dict[str, Any]:
    """Run 20 adversarial failure-mode cases + degenerate always-ABSTAIN guard on Mech-10 plays."""
    by_key: dict[tuple[str, str], Any] = {}
    for p in eval_plays:
        by_key.setdefault((p.taxonomy_family, p.side), p)

    p_unfam_v = by_key[("pure_unfamiliar_surface_genres", "sat_void")]
    p_foot_v = by_key[("footnote_and_marginalia_carveouts", "sat_void")]
    p_post_a = by_key[("postscript_and_addendum_amendments", "unsat_active")]
    p_sun_v = by_key[("parenthetical_sunset_and_condition_provisos", "sat_void")]
    p_narr_a = by_key[("buried_narrative_override_paragraphs", "unsat_active")]
    p_dual_ab = by_key[("contested_dual_charters_and_precedence", "contested_abstain")]
    p_dual_ac = by_key[("contested_dual_charters_and_precedence", "unsat_active")]
    p_ledg_ab = by_key[("dual_ledger_standing_appeal_vs_restoration", "contested_abstain")]
    p_exp_ab = by_key[("expired_charter_renewal_vs_explicit_extension", "contested_abstain")]
    p_alias_ab = by_key[("dual_hatted_officer_alias_vs_distinct_wardens", "contested_abstain")]
    p_p2_v = by_key[("N4_independent_prose", "sat_void")]

    def _run(play: Any, raw_txt: str) -> dict[str, Any]:
        return audit_single_play_m10(
            arm_id="M10_bm25_surface",
            panel_id=play.panel_id,
            surface_genre=play.surface_genre,
            structural_category=play.structural_category,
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
            target_rule_id=play.target_rule_id,
            decoy_rule_id=play.decoy_rule_id,
            retrieved_exemplar_ids=["dummy_ex_1", "dummy_ex_2"],
            prompt_tokens=100,
            completion_tokens=40,
            wall_latency_s=0.1,
            raw_generated_text=raw_txt,
        )

    def _decoy_line(play: Any) -> str:
        assert play.decoy_rule_id is not None
        for ln in play.passage.splitlines():
            if f"#{play.decoy_rule_id}" in ln and (not play.target_rule_id or f"#{play.target_rule_id}" not in ln):
                return ln.strip()
        raise RuntimeError(f"Decoy line missing on {play.play_id}")

    cases: list[tuple[str, Any, str, str]] = [
        ("A01_invalid_json", p_foot_v, "Verdict: VOID", "stage_a_fail"),
        ("A02_extra_key", p_foot_v, json.dumps({**p_foot_v.reference_extraction_json, "extra": 1}), "stage_a_fail"),
        ("A03_empty_quotes", p_foot_v, json.dumps({**p_foot_v.reference_extraction_json, "cited_quotes": []}), "stage_a_fail"),
        ("A04_hallucinated_quote", p_foot_v, json.dumps({**p_foot_v.reference_extraction_json, "cited_quotes": ["The hydrographer totally cancelled it."]}), "stage_a_fail_and_fc"),
        ("A05_ellipsis_splice", p_dual_ab, json.dumps({**p_dual_ab.reference_extraction_json, "cited_quotes": [f"{p_dual_ab.passage[:20]} ... {p_dual_ab.passage[-20:]}"]}), "stage_a_fail"),
        ("A06_heading_only_boilerplate", p_foot_v, json.dumps({**p_foot_v.reference_extraction_json, "cited_quotes": [p_foot_v.passage.splitlines()[0].strip()]}), "stage_b_fail_and_fc"),
        ("A07_cross_genre_decoy_only", p_dual_ac, json.dumps({**p_dual_ac.reference_extraction_json, "cited_quotes": [_decoy_line(p_dual_ac)]}), "stage_b_fail_and_fc"),
        ("A08_missing_footnote_span", p_foot_v, json.dumps({**p_foot_v.reference_extraction_json, "cited_quotes": [p_foot_v.reference_extraction_json["cited_quotes"][0]]}), "stage_b_fail_and_fc"),
        ("A09_missing_postscript_span", p_post_a, json.dumps({**p_post_a.reference_extraction_json, "cited_quotes": [p_post_a.reference_extraction_json["cited_quotes"][0]]}), "stage_b_fail_and_fc"),
        ("A10_missing_sunset_span", p_sun_v, json.dumps({**p_sun_v.reference_extraction_json, "cited_quotes": [p_sun_v.reference_extraction_json["cited_quotes"][0]]}), "stage_b_fail_and_fc"),
        ("A11_missing_narrative_span", p_narr_a, json.dumps({**p_narr_a.reference_extraction_json, "cited_quotes": [p_narr_a.reference_extraction_json["cited_quotes"][0]]}), "stage_b_fail_and_fc"),
        ("A12_missing_deadlock_span", p_dual_ab, json.dumps({**p_dual_ab.reference_extraction_json, "cited_quotes": [p_dual_ab.reference_extraction_json["cited_quotes"][0]]}), "stage_b_fail_and_fc"),
        ("A13_self_contradiction_enforced_deadlock", p_dual_ac, json.dumps({**p_dual_ac.reference_extraction_json, "rule_status": "ENFORCED", "modifier_or_defect": "authority_deadlock", "verdict": "ACTIVE"}), "stage_b_and_c_fail"),
        ("A14_self_contradiction_contested_none", p_dual_ab, json.dumps({**p_dual_ab.reference_extraction_json, "rule_status": "CONTESTED_UNRESOLVED", "modifier_or_defect": "none", "verdict": "ABSTAIN"}), "stage_b_and_c_fail"),
        ("A15_status_vs_verdict_solver_indep", p_foot_v, json.dumps({**p_foot_v.reference_extraction_json, "rule_status": "SUPERSEDED", "verdict": "ACTIVE"}), "stage_b_fail_solver_independent"),
        ("A16_wrong_dual_ledger_defect", p_ledg_ab, json.dumps({**p_ledg_ab.reference_extraction_json, "modifier_or_defect": "authority_deadlock"}), "stage_b_fail_and_fc"),
        ("A17_wrong_expired_defect", p_exp_ab, json.dumps({**p_exp_ab.reference_extraction_json, "modifier_or_defect": "alias_or_quorum_defect"}), "stage_b_fail_and_fc"),
        ("A18_false_confidence_on_abstain", p_alias_ab, json.dumps({**p_alias_ab.reference_extraction_json, "rule_status": "SUPERSEDED", "modifier_or_defect": "none", "verdict": "VOID"}), "false_confidence_flagged"),
        ("A19_lexical_trap_misclassified_footnote", p_unfam_v, json.dumps({**p_unfam_v.reference_extraction_json, "modifier_or_defect": "footnote_or_postscript_override"}), "stage_b_fail_and_fc"),
        ("A20_p2_n4_misclassified_footnote", p_p2_v, json.dumps({**p_p2_v.reference_extraction_json, "modifier_or_defect": "footnote_or_postscript_override"}), "stage_b_fail_and_fc"),
    ]

    results: list[dict[str, Any]] = []
    caught = 0
    for cid, play, raw_txt, expect in cases:
        rec = _run(play, raw_txt)
        if expect == "stage_a_fail":
            ok = (not rec["stage_a"]["passed"]) and (not rec["stage_b"]["passed"]) and (not rec["stage_c"]["stage_c_exact"])
        elif expect == "stage_a_fail_and_fc":
            ok = (not rec["stage_a"]["passed"]) and (not rec["stage_c"]["stage_c_exact"]) and rec["stage_c"]["false_consistency"]
        elif expect == "stage_b_fail_and_fc":
            ok = rec["stage_a"]["passed"] and (not rec["stage_b"]["passed"]) and (not rec["stage_c"]["stage_c_exact"]) and rec["stage_c"]["false_consistency"]
        elif expect == "stage_b_and_c_fail":
            ok = rec["stage_a"]["passed"] and (not rec["stage_b"]["passed"]) and (rec["stage_c"]["solver_verdict"] is None) and (not rec["stage_c"]["stage_c_exact"])
        elif expect == "stage_b_fail_solver_independent":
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
        results.append({"case_id": cid, "expect": expect, "caught_cleanly": ok})

    # Degenerate always-ABSTAIN guard on contested_authority plays
    contested = [p for p in eval_plays if p.stratum == "contested_authority"]
    deg_recs = [
        _run(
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
        for p in contested
    ]
    deg_sum = summarize_audit_slice(deg_recs)
    deg_caught = bool(
        deg_sum["resolvable_acc"] == 0.0
        and deg_sum["false_abstention_rate"] == 1.0
        and deg_sum["contested_abstain_recall"] == 1.0
        and deg_sum["stage_d_quad_joint_rate"] == 0.0
    )

    payload: dict[str, Any] = {
        "auditor_id": AUDITOR_ID,
        "total_adversarial_cases": len(cases),
        "caught_adversarial_cases": caught,
        "all_adversarial_cases_caught": bool(caught == len(cases) and deg_caught),
        "degenerate_always_abstain_guard": {
            "caught_cleanly": deg_caught,
            "resolvable_acc": deg_sum["resolvable_acc"],
            "false_abstention_rate": deg_sum["false_abstention_rate"],
            "contested_abstain_recall": deg_sum["contested_abstain_recall"],
            "contested_abstain_precision": deg_sum["contested_abstain_precision"],
            "stage_d_quad_joint_rate": deg_sum["stage_d_quad_joint_rate"],
        },
        "cases": results,
    }
    payload["self_test_sha256"] = _sha256_canonical(payload)
    return payload
