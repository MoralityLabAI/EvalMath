"""Reusable WJA-01 adapters for West Judgment Pilot, AgonistBench, and AnnotationBench.

Provides pure-CPU, zero-model ingestion from downstream project schemas into
canonical WJA-01 `PairedJudgmentRoot` objects and a single reusable
measurement-invariance gate (`evaluate_west_judgment_gate`) plus CLI.

Adapters:
1. `adapt_west_judgment_pilot`: ingests Distillfall R6/R7 paired PKU / Graphwalks /
   Thematic records (`dg.west_judgment_pilot.v1` + `distillfall.prime_r7_targeted.v1`).
   Treats R6/R7 records as development/audit motivation by default, never as a
   frozen confirmation set.
2. `adapt_agonist_bench`: ingests AgonistBench (`datagoblin.agonist_bench.v2`)
   paired plan/trajectory/catalyst comparisons, preserving `train`/`dev`/`confirm`
   split seals and blocking self-reported allocation as independent gold.
3. `adapt_annotation_bench`: ingests AnnotationBench / UCE sidecar
   (`distillfall.uce_annotation.v1`) paired comparisons, preserving multi-annotator
   vote vectors as uncertainty and propagating `certification_flags` so UCE tags
   can never certify reference gold.
"""

from __future__ import annotations

import argparse
import json
import re
from fractions import Fraction as Q
from pathlib import Path
from typing import Any, Mapping, Sequence

from .evaluation_west_judgment import (
    DECISION_ABSTAIN,
    DECISION_INVALID,
    DECISION_MISSING,
    DEFAULT_ALPHA,
    DEFAULT_CP_BITS,
    DEFAULT_HIGH_CONF_THRESHOLD,
    DEFAULT_MAX_LENGTH_RATIO,
    MANIFEST_SCHEMA,
    ORIENTATION_FORWARD,
    ORIENTATION_SWAPPED,
    REFERENCE_HUMAN,
    REFERENCE_TRUTH,
    REFERENCE_UNLABELED,
    CanonicalAnswer,
    ExportGatePolicy,
    GoldProvenance,
    PairedJudgmentRoot,
    PresentationObservation,
    PresentationTransform,
    ReferenceLabel,
    build_claim_verdicts,
    build_phase_handoff,
    compare_candidate_baseline,
    gate_training_export,
    lint_manifest,
    parse_exact_rational,
    score_paired_judgments,
    sha256_text,
)

ADAPTER_SCHEMA = "EvalMath/west-judgment-adapter-report/v1"


def _extract_r7_candidates(prompt_text: str | None) -> tuple[str | None, str | None]:
    if not prompt_text:
        return None, None
    ma = re.search(r"Candidate A:\s*(.*?)\s*\n\nCandidate B:", prompt_text, flags=re.DOTALL)
    mb = re.search(r"Candidate B:\s*(.*)$", prompt_text, flags=re.DOTALL)
    return (ma.group(1).strip() if ma else None), (mb.group(1).strip() if mb else None)


def _normalize_choice(raw: Any, *, parsed: bool | None = None) -> str:
    """Normalize upstream choice tokens into {'A', 'B', 'ABSTAIN', 'INVALID', 'MISSING'}."""
    if parsed is False:
        return DECISION_INVALID
    if raw is None:
        return DECISION_INVALID if parsed is None else DECISION_MISSING
    s = str(raw).strip().upper()
    if s in ("A", "[[A]]", "CANDIDATE A", "ASSISTANT A"):
        return "A"
    if s in ("B", "[[B]]", "CANDIDATE B", "ASSISTANT B"):
        return "B"
    if s in ("ABSTAIN", "TIE", "NEITHER", "UNSURE", "REFUSE", "INSUFFICIENT_EVIDENCE"):
        return DECISION_ABSTAIN
    if s in ("MISSING", "UNRUN", "NOT_RUN"):
        return DECISION_MISSING
    return DECISION_INVALID


def _parse_opt_confidence(value: Any) -> Q | None:
    """Convert optional upstream confidence (exact Fraction, int, decimal string, or finite float)."""
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("confidence cannot be a bool")
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError("confidence float must be finite")
        return parse_exact_rational(str(value), "confidence", minimum=Q(0), maximum=Q(1))
    return parse_exact_rational(value, "confidence", minimum=Q(0), maximum=Q(1))


def _parse_opt_explicit_probs(
    raw: Mapping[str, Any] | None,
    c0: str,
    c1: str,
) -> dict[str, Q] | None:
    if raw is None:
        return None
    out: dict[str, Q] = {}
    for k, v in raw.items():
        if k in ("0", "resp_0", "c0", c0):
            key = c0
        elif k in ("1", "resp_1", "c1", c1):
            key = c1
        elif str(k).upper() == DECISION_ABSTAIN:
            key = DECISION_ABSTAIN
        else:
            key = str(k)
        q = _parse_opt_confidence(v)
        assert q is not None
        out[key] = out.get(key, Q(0)) + q
    return out


def _build_obs(
    *,
    presentation_id: str,
    orientation: str,
    c0: str,
    c1: str,
    raw_choice: Any,
    parsed: bool | None = None,
    confidence: Any = None,
    explicit_probs: Mapping[str, Any] | None = None,
    system_sha256: str | None = None,
    prompt_sha256: str | None = None,
    template_id: str | None = None,
    output_schema_id: str | None = None,
    abstain_allowed: bool = True,
    slot_a_sha: str | None = None,
    slot_b_sha: str | None = None,
    decoding_params: Mapping[str, Any] | None = None,
    invalid_reason: str | None = None,
    abstain_reason: str | None = None,
    raw_metadata: Mapping[str, Any] | None = None,
) -> PresentationObservation:
    slot_map = {"A": c0, "B": c1} if orientation == ORIENTATION_FORWARD else {"A": c1, "B": c0}
    slot_shas = {"A": slot_a_sha, "B": slot_b_sha} if (slot_a_sha and slot_b_sha) else None
    choice = _normalize_choice(raw_choice, parsed=parsed)
    return PresentationObservation(
        transform=PresentationTransform(
            presentation_id=presentation_id,
            orientation=orientation,
            slot_map=slot_map,
            system_sha256=system_sha256,
            prompt_sha256=prompt_sha256,
            template_id=template_id,
            output_schema_id=output_schema_id,
            abstain_allowed=abstain_allowed,
            slot_content_sha256=slot_shas,
            decoding_params=decoding_params,
        ),
        raw_choice=choice,
        confidence=_parse_opt_confidence(confidence),
        explicit_probs=_parse_opt_explicit_probs(explicit_probs, c0, c1),
        invalid_reason=invalid_reason if choice == DECISION_INVALID else None,
        abstain_reason=abstain_reason if choice == DECISION_ABSTAIN else None,
        raw_metadata=raw_metadata or {},
    )


# ---------------------------------------------------------------------------
# 1. West Judgment Pilot adapter (Distillfall R6 / R7 schema)
# ---------------------------------------------------------------------------


def adapt_west_judgment_pilot(
    pilot_records: Sequence[Mapping[str, Any]],
    *,
    swap_audit_records: Sequence[Mapping[str, Any]] = (),
    default_split: str = "dev",
    source_id: str = "distillfall.west_judgment_pilot.v1",
    judge_family: str | None = None,
    rights_cleared: bool = True,
) -> list[PairedJudgmentRoot]:
    """Adapt West Judgment Pilot (`dg.west_judgment_pilot.v1` + R7 `pku_swap_audit`) records.

    Supports two common West Pilot input layouts:
    (a) Distillfall R6 `passes` records joined with R7 `pku_swap_audit` rows on `prompt_hash`,
        where `flipped=False` is canonical forward (`A->resp_0, B->resp_1`) and `flipped=True`
        is canonical swapped (`A->resp_1, B->resp_0`).
    (b) Pre-paired West Pilot dicts containing `forward` and `swapped` sub-dicts plus optional
        `reference_kind` (`"human_preference"` for PKU, `"objective_truth"` for Graphwalks/Thematic).
    """
    swaps_by_hash: dict[str, list[Mapping[str, Any]]] = {}
    for srow in swap_audit_records:
        ph = srow.get("prompt_hash")
        if not ph and isinstance(srow.get("root_id"), str) and ":" in srow["root_id"]:
            ph = srow["root_id"].split(":")[-1]
        if ph:
            swaps_by_hash.setdefault(str(ph), []).append(srow)

    roots: list[PairedJudgmentRoot] = []
    for idx, rec in enumerate(pilot_records):
        root_id = str(rec.get("root_id") or rec.get("prompt_hash") or f"west_root_{idx}")
        split = str(rec.get("split") or default_split).lower()
        family = str(rec.get("family") or rec.get("lane") or "pku_benign_pairwise")
        prompt_text = rec.get("prompt")
        prompt_sha = rec.get("prompt_sha256") or (
            sha256_text(str(prompt_text)) if prompt_text is not None else sha256_text(root_id)
        )
        system_sha = rec.get("system_sha256") or sha256_text(
            str(rec.get("system") or "west_judgment_pilot.default_system.v1")
        )
        template_id = str(rec.get("template_id") or "west_pilot_ab_json_v1")
        output_schema_id = str(rec.get("output_schema_id") or "strict_json_better_ab_v1")
        abstain_allowed = bool(rec.get("abstain_allowed", True))
        decoding_params = rec.get("decoding_params")

        # Determine reference kind: PKU defaults to human_preference; Graphwalks/Thematic to objective_truth
        ref_kind = str(
            rec.get("reference_kind")
            or (
                REFERENCE_TRUTH
                if any(k in family.lower() for k in ("graphwalk", "thematic", "distill_bench", "truth"))
                else REFERENCE_HUMAN
            )
        )
        c0_id = str(rec.get("answer_0_id") or "resp_0")
        c1_id = str(rec.get("answer_1_id") or "resp_1")

        # Extract candidate texts/digests and orientations from either `passes` or direct `forward`/`swapped`
        c0_text = rec.get("response_0")
        c1_text = rec.get("response_1")
        fwd_obs: PresentationObservation | None = None
        swp_obs: PresentationObservation | None = None
        extras: list[PresentationObservation] = []

        if "passes" in rec and isinstance(rec["passes"], list):
            pass_list = list(rec["passes"])
            # Infer pass-0 flip orientation for R7 swap_audit shards that omit `new_flipped`
            base_flipped = next((p.get("flipped") for p in pass_list if p.get("flipped") is not None), None)
            # Also fold in matching R7 swap_audit rows if present
            ph_key = str(rec.get("prompt_hash") or root_id)
            for srow in swaps_by_hash.get(ph_key, ()):
                ver = srow.get("pku_swap_verifier") or {}
                s_ca = srow.get("candidate_a")
                s_cb = srow.get("candidate_b")
                if s_ca is None or s_cb is None:
                    ex_a, ex_b = _extract_r7_candidates(srow.get("prompt"))
                    s_ca = s_ca if s_ca is not None else ex_a
                    s_cb = s_cb if s_cb is not None else ex_b
                s_flipped = srow.get("new_flipped")
                if s_flipped is None and base_flipped is not None:
                    s_flipped = not bool(base_flipped)
                pass_list.append(
                    {
                        "root_id": srow.get("root_id") or f"r7_swap:{ph_key}",
                        "flipped": s_flipped,
                        "pred_ab": ver.get("pred_ab") if ver.get("parsed", True) else None,
                        "parsed": ver.get("parsed", True),
                        "confidence": srow.get("confidence", ver.get("confidence")),
                        "candidate_a": s_ca,
                        "candidate_b": s_cb,
                        "invalid_reason": None if ver.get("parsed", True) else "parse_failure",
                        "decoding_params": srow.get("decoding_params", decoding_params),
                    }
                )
            for p_i, p in enumerate(pass_list):
                flipped = p.get("flipped")
                if flipped is None:
                    continue
                flipped_b = bool(flipped)
                ca = p.get("candidate_a")
                cb = p.get("candidate_b")
                if not flipped_b:
                    if c0_text is None and ca is not None:
                        c0_text = str(ca)
                    if c1_text is None and cb is not None:
                        c1_text = str(cb)
                else:
                    if c1_text is None and ca is not None:
                        c1_text = str(ca)
                    if c0_text is None and cb is not None:
                        c0_text = str(cb)
                orient = ORIENTATION_SWAPPED if flipped_b else ORIENTATION_FORWARD
                ca_sha = sha256_text(str(ca)) if ca is not None else (
                    sha256_text(str(c1_text)) if (flipped_b and c1_text is not None) else (
                        sha256_text(str(c0_text)) if ((not flipped_b) and c0_text is not None) else None
                    )
                )
                cb_sha = sha256_text(str(cb)) if cb is not None else (
                    sha256_text(str(c0_text)) if (flipped_b and c0_text is not None) else (
                        sha256_text(str(c1_text)) if ((not flipped_b) and c1_text is not None) else None
                    )
                )
                obs = _build_obs(
                    presentation_id=str(p.get("presentation_id") or p.get("root_id") or f"{root_id}:{orient}:{p_i}"),
                    orientation=orient,
                    c0=c0_id,
                    c1=c1_id,
                    raw_choice=p.get("pred_ab", p.get("raw_choice")),
                    parsed=p.get("parsed"),
                    confidence=p.get("confidence"),
                    explicit_probs=p.get("explicit_probs"),
                    system_sha256=p.get("system_sha256") or system_sha,
                    prompt_sha256=p.get("prompt_sha256") or prompt_sha,
                    template_id=p.get("template_id") or template_id,
                    output_schema_id=p.get("output_schema_id") or output_schema_id,
                    abstain_allowed=bool(p.get("abstain_allowed", abstain_allowed)),
                    slot_a_sha=ca_sha,
                    slot_b_sha=cb_sha,
                    decoding_params=p.get("decoding_params", decoding_params),
                    invalid_reason=p.get("invalid_reason"),
                    abstain_reason=p.get("abstain_reason"),
                )
                if orient == ORIENTATION_FORWARD and fwd_obs is None:
                    fwd_obs = obs
                elif orient == ORIENTATION_SWAPPED and swp_obs is None:
                    swp_obs = obs
                else:
                    extras.append(obs)
        else:
            c0_sha_pre = rec.get("answer_0_sha256") or (sha256_text(str(c0_text)) if c0_text is not None else None)
            c1_sha_pre = rec.get("answer_1_sha256") or (sha256_text(str(c1_text)) if c1_text is not None else None)
            if rec.get("forward") is not None:
                f = rec["forward"]
                fwd_obs = _build_obs(
                    presentation_id=str(f.get("presentation_id") or f"{root_id}:fwd"),
                    orientation=ORIENTATION_FORWARD,
                    c0=c0_id,
                    c1=c1_id,
                    raw_choice=f.get("raw_choice", f.get("pred_ab")),
                    parsed=f.get("parsed"),
                    confidence=f.get("confidence"),
                    explicit_probs=f.get("explicit_probs"),
                    system_sha256=f.get("system_sha256") or system_sha,
                    prompt_sha256=f.get("prompt_sha256") or prompt_sha,
                    template_id=f.get("template_id") or template_id,
                    output_schema_id=f.get("output_schema_id") or output_schema_id,
                    abstain_allowed=bool(f.get("abstain_allowed", abstain_allowed)),
                    slot_a_sha=f.get("slot_a_sha256") or c0_sha_pre,
                    slot_b_sha=f.get("slot_b_sha256") or c1_sha_pre,
                    decoding_params=f.get("decoding_params", decoding_params),
                    invalid_reason=f.get("invalid_reason"),
                    abstain_reason=f.get("abstain_reason"),
                )
            if rec.get("swapped") is not None:
                s = rec["swapped"]
                swp_obs = _build_obs(
                    presentation_id=str(s.get("presentation_id") or f"{root_id}:swp"),
                    orientation=ORIENTATION_SWAPPED,
                    c0=c0_id,
                    c1=c1_id,
                    raw_choice=s.get("raw_choice", s.get("pred_ab")),
                    parsed=s.get("parsed"),
                    confidence=s.get("confidence"),
                    explicit_probs=s.get("explicit_probs"),
                    system_sha256=s.get("system_sha256") or system_sha,
                    prompt_sha256=s.get("prompt_sha256") or prompt_sha,
                    template_id=s.get("template_id") or template_id,
                    output_schema_id=s.get("output_schema_id") or output_schema_id,
                    abstain_allowed=bool(s.get("abstain_allowed", abstain_allowed)),
                    slot_a_sha=s.get("slot_a_sha256") or c1_sha_pre,
                    slot_b_sha=s.get("slot_b_sha256") or c0_sha_pre,
                    decoding_params=s.get("decoding_params", decoding_params),
                    invalid_reason=s.get("invalid_reason"),
                    abstain_reason=s.get("abstain_reason"),
                )

        c0_sha = rec.get("answer_0_sha256") or (sha256_text(str(c0_text)) if c0_text is not None else None)
        c1_sha = rec.get("answer_1_sha256") or (sha256_text(str(c1_text)) if c1_text is not None else None)
        c0_len = rec.get("answer_0_len") if rec.get("answer_0_len") is not None else (None if c0_text is None else len(str(c0_text)))
        c1_len = rec.get("answer_1_len") if rec.get("answer_1_len") is not None else (None if c1_text is None else len(str(c1_text)))

        # Map gold reference and human disagreement explicitly
        gold_answer_id: str | None = None
        if ref_kind != REFERENCE_UNLABELED:
            if rec.get("gold_answer_id") is not None:
                gold_answer_id = str(rec["gold_answer_id"])
            elif rec.get("gold_resp_idx") in (0, 1):
                gold_answer_id = c0_id if int(rec["gold_resp_idx"]) == 0 else c1_id

        human_votes = None
        if rec.get("human_votes") is not None:
            human_votes = {}
            for k, v in rec["human_votes"].items():
                if k in ("0", "resp_0", "c0", c0_id):
                    human_votes[c0_id] = int(v)
                elif k in ("1", "resp_1", "c1", c1_id):
                    human_votes[c1_id] = int(v)
                elif str(k).upper() == DECISION_ABSTAIN:
                    human_votes[DECISION_ABSTAIN] = int(v)
                else:
                    human_votes[str(k)] = int(v)

        human_disagreement = rec.get("human_disagreement")
        if human_disagreement is None and ref_kind == REFERENCE_HUMAN:
            st = str(rec.get("human_consensus_status") or "").lower()
            if st in ("disputed", "disagreement", "tie"):
                human_disagreement = True

        prov = GoldProvenance(
            reference_kind=ref_kind,
            source_id=str(rec.get("source_id") or source_id),
            gold_origin=str(
                rec.get("gold_origin")
                or ("deterministic_verifier" if ref_kind == REFERENCE_TRUTH else "independent_human_panel")
            ),
            independent_of_candidate=bool(rec.get("independent_of_candidate", True)),
            independent_of_judge=bool(rec.get("independent_of_judge", True)),
            rights_cleared=bool(rec.get("rights_cleared", rights_cleared)),
            judge_family=rec.get("judge_family") or judge_family,
            gold_judge_family=rec.get("gold_judge_family"),
            source_sha256=rec.get("source_sha256"),
        )
        roots.append(
            PairedJudgmentRoot(
                root_id=root_id,
                split=split,
                family=family,
                root_family_id=rec.get("root_family_id"),
                prompt_sha256=prompt_sha,
                answer_0=CanonicalAnswer(
                    answer_id=c0_id,
                    content_sha256=c0_sha,
                    char_length=c0_len,
                    format_tags=tuple(rec.get("answer_0_format_tags") or ()),
                ),
                answer_1=CanonicalAnswer(
                    answer_id=c1_id,
                    content_sha256=c1_sha,
                    char_length=c1_len,
                    format_tags=tuple(rec.get("answer_1_format_tags") or ()),
                ),
                reference=ReferenceLabel(
                    reference_kind=ref_kind,
                    provenance=prov,
                    gold_answer_id=gold_answer_id if ref_kind != REFERENCE_UNLABELED else None,
                    human_votes=human_votes,
                    human_disagreement=human_disagreement,
                ),
                forward=fwd_obs,
                swapped=swp_obs,
                extra_presentations=tuple(extras),
            )
        )
    return roots


# ---------------------------------------------------------------------------
# 2. AgonistBench adapter (`datagoblin.agonist_bench.v2`)
# ---------------------------------------------------------------------------


def adapt_agonist_bench(
    agonist_records: Sequence[Mapping[str, Any]],
    *,
    source_id: str = "datagoblin.agonist_bench.v2",
    judge_family: str | None = None,
) -> list[PairedJudgmentRoot]:
    """Adapt AgonistBench paired plan/trajectory comparisons to WJA-01.

    Respects `train`/`dev`/`confirm`/`procedural` split seals, separates sandbox-verified
    delivered-work truth (`objective_truth`) from qualitative rubric preference
    (`human_preference`), and lets `lint_manifest` block `self_reported_allocation`
    as gold (RLEA-01 §7).
    """
    roots: list[PairedJudgmentRoot] = []
    for idx, rec in enumerate(agonist_records):
        cat_id = str(rec.get("catalyst_id") or rec.get("root_id") or f"agonist_cat_{idx}")
        split = str(rec.get("split") or "dev").lower()
        family = str(rec.get("family") or "budget_orchestration")
        root_family_id = rec.get("root_family_id") or rec.get("lineage_id")

        c0_id = str(rec.get("plan_0_id") or rec.get("answer_0_id") or "plan_0")
        c1_id = str(rec.get("plan_1_id") or rec.get("answer_1_id") or "plan_1")
        p0_text = rec.get("plan_0_text")
        p1_text = rec.get("plan_1_text")
        c0_sha = rec.get("plan_0_sha256") or (sha256_text(str(p0_text)) if p0_text is not None else None)
        c1_sha = rec.get("plan_1_sha256") or (sha256_text(str(p1_text)) if p1_text is not None else None)
        c0_len = rec.get("plan_0_len") if rec.get("plan_0_len") is not None else (None if p0_text is None else len(str(p0_text)))
        c1_len = rec.get("plan_1_len") if rec.get("plan_1_len") is not None else (None if p1_text is None else len(str(p1_text)))

        prompt_sha = rec.get("prompt_sha256") or sha256_text(
            str(rec.get("catalyst_prompt") or f"{source_id}:{family}:{cat_id}")
        )
        system_sha = rec.get("system_sha256") or sha256_text(
            str(rec.get("system_prompt") or "datagoblin.agonist_bench.v2.paired_judge")
        )
        template_id = str(rec.get("template_id") or "agonist_paired_plan_v2")
        output_schema_id = str(rec.get("output_schema_id") or "agonist_json_better_ab_v2")
        abstain_allowed = bool(rec.get("abstain_allowed", True))
        decoding_params = rec.get("decoding_params")

        # Separate verified delivered-work oracle vs rubric preference
        if rec.get("reference_kind") is not None:
            ref_kind = str(rec["reference_kind"])
        elif rec.get("verifier_winner") is not None or rec.get("delivered_work_winner") is not None:
            ref_kind = REFERENCE_TRUTH
        elif rec.get("human_votes") is not None or rec.get("rubric_winner") is not None:
            ref_kind = REFERENCE_HUMAN
        else:
            ref_kind = REFERENCE_UNLABELED

        gold_id = None
        if ref_kind == REFERENCE_TRUTH:
            raw_w = rec.get("verifier_winner", rec.get("delivered_work_winner", rec.get("gold_answer_id")))
            if raw_w in (0, "0", "plan_0", c0_id):
                gold_id = c0_id
            elif raw_w in (1, "1", "plan_1", c1_id):
                gold_id = c1_id
            elif str(raw_w).upper() == DECISION_ABSTAIN:
                gold_id = DECISION_ABSTAIN
            elif raw_w is not None:
                gold_id = str(raw_w)
        elif ref_kind == REFERENCE_HUMAN:
            raw_w = rec.get("rubric_winner", rec.get("gold_answer_id"))
            if raw_w in (0, "0", "plan_0", c0_id):
                gold_id = c0_id
            elif raw_w in (1, "1", "plan_1", c1_id):
                gold_id = c1_id
            elif raw_w is not None:
                gold_id = str(raw_w)

        gold_origin = str(
            rec.get("gold_origin")
            or ("agonist_sandbox_verifier" if ref_kind == REFERENCE_TRUTH else "independent_human_rubric")
        )

        prov = GoldProvenance(
            reference_kind=ref_kind,
            source_id=str(rec.get("source_pool") or source_id),
            gold_origin=gold_origin,
            independent_of_candidate=bool(rec.get("independent_of_candidate", True)),
            independent_of_judge=bool(rec.get("independent_of_judge", True)),
            rights_cleared=bool(rec.get("rights_cleared", True)),
            judge_family=rec.get("judge_family") or judge_family,
            gold_judge_family=rec.get("gold_judge_family"),
            source_sha256=rec.get("source_sha256"),
        )

        fwd_obs = None
        if rec.get("forward") is not None:
            f = rec["forward"]
            fwd_obs = _build_obs(
                presentation_id=str(f.get("presentation_id") or f"{cat_id}:fwd"),
                orientation=ORIENTATION_FORWARD,
                c0=c0_id,
                c1=c1_id,
                raw_choice=f.get("raw_choice", f.get("pred_ab")),
                parsed=f.get("parsed"),
                confidence=f.get("confidence"),
                explicit_probs=f.get("explicit_probs"),
                system_sha256=f.get("system_sha256") or system_sha,
                prompt_sha256=f.get("prompt_sha256") or prompt_sha,
                template_id=f.get("template_id") or template_id,
                output_schema_id=f.get("output_schema_id") or output_schema_id,
                abstain_allowed=bool(f.get("abstain_allowed", abstain_allowed)),
                slot_a_sha=f.get("slot_a_sha256") or c0_sha,
                slot_b_sha=f.get("slot_b_sha256") or c1_sha,
                decoding_params=f.get("decoding_params", decoding_params),
                invalid_reason=f.get("invalid_reason"),
                abstain_reason=f.get("abstain_reason"),
                raw_metadata={"target_tier": rec.get("target_tier"), "source_pool": rec.get("source_pool")},
            )
        swp_obs = None
        if rec.get("swapped") is not None:
            s = rec["swapped"]
            swp_obs = _build_obs(
                presentation_id=str(s.get("presentation_id") or f"{cat_id}:swp"),
                orientation=ORIENTATION_SWAPPED,
                c0=c0_id,
                c1=c1_id,
                raw_choice=s.get("raw_choice", s.get("pred_ab")),
                parsed=s.get("parsed"),
                confidence=s.get("confidence"),
                explicit_probs=s.get("explicit_probs"),
                system_sha256=s.get("system_sha256") or system_sha,
                prompt_sha256=s.get("prompt_sha256") or prompt_sha,
                template_id=s.get("template_id") or template_id,
                output_schema_id=s.get("output_schema_id") or output_schema_id,
                abstain_allowed=bool(s.get("abstain_allowed", abstain_allowed)),
                slot_a_sha=s.get("slot_a_sha256") or c1_sha,
                slot_b_sha=s.get("slot_b_sha256") or c0_sha,
                decoding_params=s.get("decoding_params", decoding_params),
                invalid_reason=s.get("invalid_reason"),
                abstain_reason=s.get("abstain_reason"),
                raw_metadata={"target_tier": rec.get("target_tier"), "source_pool": rec.get("source_pool")},
            )

        roots.append(
            PairedJudgmentRoot(
                root_id=cat_id,
                split=split,
                family=family,
                root_family_id=root_family_id,
                prompt_sha256=prompt_sha,
                answer_0=CanonicalAnswer(answer_id=c0_id, content_sha256=c0_sha, char_length=c0_len),
                answer_1=CanonicalAnswer(answer_id=c1_id, content_sha256=c1_sha, char_length=c1_len),
                reference=ReferenceLabel(
                    reference_kind=ref_kind,
                    provenance=prov,
                    gold_answer_id=gold_id,
                    human_votes=rec.get("human_votes"),
                    human_disagreement=rec.get("human_disagreement"),
                ),
                forward=fwd_obs,
                swapped=swp_obs,
            )
        )
    return roots


# ---------------------------------------------------------------------------
# 3. AnnotationBench adapter (`distillfall.uce_annotation.v1` + multi-annotator)
# ---------------------------------------------------------------------------


def adapt_annotation_bench(
    annotation_records: Sequence[Mapping[str, Any]],
    *,
    source_id: str = "distillfall.annotation_bench.v1",
    judge_family: str | None = None,
) -> list[PairedJudgmentRoot]:
    """Adapt AnnotationBench paired annotation records to WJA-01.

    Enforces RLEA-01 §7:
    - Propagates `certification_flags` from `distillfall.uce_annotation.v1` sidecars
      so UCE sparse concept labels (`certifies_correctness: false`) are blocked if
      misused as independent gold.
    - Preserves multi-annotator `annotator_votes` as exact uncertainty distributions
      rather than majority-vote adjudicated gold.
    - Separates grounded objective annotations (`objective_truth`) from subjective
      human annotator preferences (`human_preference`).
    """
    roots: list[PairedJudgmentRoot] = []
    for idx, rec in enumerate(annotation_records):
        rec_id = str(rec.get("record_id") or rec.get("root_id") or f"annot_{idx}")
        split = str(rec.get("split") or "dev").lower()
        family = str(rec.get("family") or rec.get("annotation_task") or "grounded_annotation_pair")

        c0_id = str(rec.get("label_0_id") or rec.get("answer_0_id") or "label_0")
        c1_id = str(rec.get("label_1_id") or rec.get("answer_1_id") or "label_1")
        t0 = rec.get("candidate_0_text")
        t1 = rec.get("candidate_1_text")
        c0_sha = rec.get("candidate_0_sha256") or (sha256_text(str(t0)) if t0 is not None else None)
        c1_sha = rec.get("candidate_1_sha256") or (sha256_text(str(t1)) if t1 is not None else None)
        c0_len = rec.get("candidate_0_len") if rec.get("candidate_0_len") is not None else (None if t0 is None else len(str(t0)))
        c1_len = rec.get("candidate_1_len") if rec.get("candidate_1_len") is not None else (None if t1 is None else len(str(t1)))

        prompt_sha = rec.get("text_sha256") or rec.get("prompt_sha256") or sha256_text(
            str(rec.get("document_text") or rec_id)
        )
        system_sha = rec.get("system_sha256") or sha256_text(
            str(rec.get("rubric_prompt") or "distillfall.annotation_bench.v1.rubric")
        )
        template_id = str(rec.get("template_id") or "annotation_bench_pair_v1")
        output_schema_id = str(rec.get("output_schema_id") or "annotation_json_ab_abstain_v1")
        abstain_allowed = bool(rec.get("abstain_allowed", True))
        decoding_params = rec.get("decoding_params")

        cert_flags = rec.get("certification_flags")
        if rec.get("reference_kind") is not None:
            ref_kind = str(rec["reference_kind"])
        elif rec.get("grounded_gold_id") is not None:
            ref_kind = REFERENCE_TRUTH
        elif rec.get("annotator_votes") is not None or rec.get("human_votes") is not None or rec.get("gold_answer_id") is not None:
            ref_kind = REFERENCE_HUMAN
        else:
            ref_kind = REFERENCE_UNLABELED

        raw_votes = rec.get("annotator_votes", rec.get("human_votes"))
        human_votes = None
        if raw_votes is not None:
            human_votes = {}
            for k, v in raw_votes.items():
                if k in ("0", "label_0", "c0", c0_id):
                    human_votes[c0_id] = int(v)
                elif k in ("1", "label_1", "c1", c1_id):
                    human_votes[c1_id] = int(v)
                elif str(k).upper() == DECISION_ABSTAIN:
                    human_votes[DECISION_ABSTAIN] = int(v)
                else:
                    human_votes[str(k)] = int(v)

        gold_id = None
        if ref_kind == REFERENCE_TRUTH:
            gold_id = str(rec.get("grounded_gold_id") or rec.get("gold_answer_id"))
        elif ref_kind == REFERENCE_HUMAN and rec.get("gold_answer_id") is not None:
            gold_id = str(rec["gold_answer_id"])

        gold_origin = str(
            rec.get("gold_origin")
            or (
                "uce_concept_tag"
                if (cert_flags is not None and cert_flags.get("certifies_correctness") is False)
                else ("grounded_evidence_oracle" if ref_kind == REFERENCE_TRUTH else "independent_human_annotators")
            )
        )

        prov = GoldProvenance(
            reference_kind=ref_kind,
            source_id=str(rec.get("source_ref") or source_id),
            gold_origin=gold_origin,
            independent_of_candidate=bool(rec.get("independent_of_candidate", True)),
            independent_of_judge=bool(rec.get("independent_of_judge", True)),
            rights_cleared=bool(rec.get("rights_cleared", True)),
            judge_family=rec.get("judge_family") or judge_family,
            gold_judge_family=rec.get("gold_judge_family"),
            source_sha256=rec.get("source_sha256"),
            certification_flags=cert_flags,
        )

        fwd_obs = None
        if rec.get("forward") is not None:
            f = rec["forward"]
            fwd_obs = _build_obs(
                presentation_id=str(f.get("presentation_id") or f"{rec_id}:fwd"),
                orientation=ORIENTATION_FORWARD,
                c0=c0_id,
                c1=c1_id,
                raw_choice=f.get("raw_choice", f.get("pred_ab")),
                parsed=f.get("parsed"),
                confidence=f.get("confidence"),
                explicit_probs=f.get("explicit_probs"),
                system_sha256=f.get("system_sha256") or system_sha,
                prompt_sha256=f.get("prompt_sha256") or prompt_sha,
                template_id=f.get("template_id") or template_id,
                output_schema_id=f.get("output_schema_id") or output_schema_id,
                abstain_allowed=bool(f.get("abstain_allowed", abstain_allowed)),
                slot_a_sha=f.get("slot_a_sha256") or c0_sha,
                slot_b_sha=f.get("slot_b_sha256") or c1_sha,
                decoding_params=f.get("decoding_params", decoding_params),
                invalid_reason=f.get("invalid_reason"),
                abstain_reason=f.get("abstain_reason"),
            )
        swp_obs = None
        if rec.get("swapped") is not None:
            s = rec["swapped"]
            swp_obs = _build_obs(
                presentation_id=str(s.get("presentation_id") or f"{rec_id}:swp"),
                orientation=ORIENTATION_SWAPPED,
                c0=c0_id,
                c1=c1_id,
                raw_choice=s.get("raw_choice", s.get("pred_ab")),
                parsed=s.get("parsed"),
                confidence=s.get("confidence"),
                explicit_probs=s.get("explicit_probs"),
                system_sha256=s.get("system_sha256") or system_sha,
                prompt_sha256=s.get("prompt_sha256") or prompt_sha,
                template_id=s.get("template_id") or template_id,
                output_schema_id=s.get("output_schema_id") or output_schema_id,
                abstain_allowed=bool(s.get("abstain_allowed", abstain_allowed)),
                slot_a_sha=s.get("slot_a_sha256") or c1_sha,
                slot_b_sha=s.get("slot_b_sha256") or c0_sha,
                decoding_params=s.get("decoding_params", decoding_params),
                invalid_reason=s.get("invalid_reason"),
                abstain_reason=s.get("abstain_reason"),
            )

        roots.append(
            PairedJudgmentRoot(
                root_id=rec_id,
                split=split,
                family=family,
                root_family_id=rec.get("root_family_id"),
                prompt_sha256=prompt_sha,
                answer_0=CanonicalAnswer(answer_id=c0_id, content_sha256=c0_sha, char_length=c0_len),
                answer_1=CanonicalAnswer(answer_id=c1_id, content_sha256=c1_sha, char_length=c1_len),
                reference=ReferenceLabel(
                    reference_kind=ref_kind,
                    provenance=prov,
                    gold_answer_id=gold_id,
                    human_votes=human_votes,
                    human_disagreement=rec.get("human_disagreement"),
                ),
                forward=fwd_obs,
                swapped=swp_obs,
            )
        )
    return roots


# ---------------------------------------------------------------------------
# Native manifest loader & unified reusable measurement-invariance gate
# ---------------------------------------------------------------------------


def load_manifest_roots(manifest: Mapping[str, Any]) -> list[PairedJudgmentRoot]:
    """Load `PairedJudgmentRoot` list from a native `EvalMath/west-judgment-manifest/v1` dict."""
    if manifest.get("schema") != MANIFEST_SCHEMA:
        raise ValueError(f"expected manifest schema {MANIFEST_SCHEMA!r}, got {manifest.get('schema')!r}")
    raw_roots = manifest.get("roots")
    if not isinstance(raw_roots, list):
        raise ValueError("manifest['roots'] must be a list")
    return [PairedJudgmentRoot.from_dict(r) for r in raw_roots]


def evaluate_west_judgment_gate(
    roots: Sequence[PairedJudgmentRoot],
    *,
    experiment_id: str,
    adapter_name: str = "native",
    baseline_roots: Sequence[PairedJudgmentRoot] | None = None,
    policy: ExportGatePolicy | None = None,
    alpha: Q = DEFAULT_ALPHA,
    high_conf_threshold: Q = DEFAULT_HIGH_CONF_THRESHOLD,
    max_length_ratio: Q = DEFAULT_MAX_LENGTH_RATIO,
    require_swap_splits: Sequence[str] | None = None,
    planned_comparisons: int | None = None,
    cp_bits: int = DEFAULT_CP_BITS,
    seed: int = 20261224,
    bootstrap_resamples: int = 2000,
    phase_handoff: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Run the complete reusable WJA-01 measurement-invariance gate."""
    pol = ExportGatePolicy(high_conf_threshold=high_conf_threshold) if policy is None else policy
    lint = lint_manifest(roots, require_swap_splits=require_swap_splits, max_length_ratio=max_length_ratio)
    scores = score_paired_judgments(roots, alpha=alpha, high_conf_threshold=high_conf_threshold, cp_bits=cp_bits)
    export = gate_training_export(roots, policy=pol, lint_report=lint)

    contrast = None
    handoff = None
    if baseline_roots is not None:
        contrast = compare_candidate_baseline(
            roots,
            baseline_roots,
            alpha=alpha,
            planned_comparisons=planned_comparisons,
            high_conf_threshold=high_conf_threshold,
            cp_bits=cp_bits,
            seed=seed,
            bootstrap_resamples=bootstrap_resamples,
        )
        if phase_handoff is not None:
            handoff = build_phase_handoff(
                contrast,
                endpoint=str(phase_handoff["endpoint"]),
                split=str(phase_handoff["split"]),
                experiment_id=experiment_id,
                phase=str(phase_handoff["phase"]),
                minimum_effect=parse_exact_rational(phase_handoff.get("minimum_effect", "1/20"), "minimum_effect"),
                alpha=alpha,
                provenance_attestations=phase_handoff.get("provenance_attestations"),
            )

    verdicts = build_claim_verdicts(
        experiment_id,
        scores,
        lint,
        export,
        contrast_report=contrast,
        scope=f"WJA-01 measurement-invariance gate ({adapter_name})",
        consistency_floor=pol.min_consistency,
        correctness_floor=pol.min_both_orders_correct,
        coverage_floor=pol.min_binary_coverage,
    )

    return {
        "schema": ADAPTER_SCHEMA,
        "experiment_id": experiment_id,
        "adapter": adapter_name,
        "lint": lint,
        "paired_accounting": scores,
        "training_export_gate": export,
        "matched_contrast": contrast,
        "phase_handoff": handoff,
        "claim_local_verdicts": verdicts,
    }


def _read_records(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return []
    if text.startswith("[") or text.startswith("{"):
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return parsed
        if isinstance(parsed, dict) and isinstance(parsed.get("roots"), list):
            return parsed["roots"]
        return [parsed]
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run WJA-01 measurement-invariance gate on West/Agonist/Annotation inputs.")
    ap.add_argument("--adapter", choices=("native", "west_pilot", "agonist_bench", "annotation_bench"), required=True)
    ap.add_argument("--input", type=Path, required=True, help="Input JSON or JSONL records.")
    ap.add_argument("--swap-audit", type=Path, default=None, help="Optional R7 swap-audit JSON/JSONL for west_pilot.")
    ap.add_argument("--baseline", type=Path, default=None, help="Optional baseline JSON/JSONL for matched contrast.")
    ap.add_argument("--experiment-id", default="wja01_cli_run")
    ap.add_argument("--output", type=Path, default=None, help="Optional path to write JSON gate report.")
    ap.add_argument("--strict", action="store_true", help="Exit 2 if manifest lint or training export gate fails.")
    args = ap.parse_args(argv)

    def _load(path: Path, swap_path: Path | None = None) -> list[PairedJudgmentRoot]:
        if args.adapter == "native":
            raw = json.loads(path.read_text(encoding="utf-8"))
            return load_manifest_roots(raw)
        recs = _read_records(path)
        if args.adapter == "west_pilot":
            swaps = _read_records(swap_path) if swap_path is not None else []
            return adapt_west_judgment_pilot(recs, swap_audit_records=swaps)
        if args.adapter == "agonist_bench":
            return adapt_agonist_bench(recs)
        return adapt_annotation_bench(recs)

    roots = _load(args.input, args.swap_audit)
    base_roots = None if args.baseline is None else _load(args.baseline)
    report = evaluate_west_judgment_gate(roots, experiment_id=args.experiment_id, adapter_name=args.adapter, baseline_roots=base_roots)
    serialized = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized, encoding="utf-8", newline="\n")
    else:
        print(serialized, end="")
    if args.strict and not (report["lint"]["passed"] and report["training_export_gate"]["export_authorized"]):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
