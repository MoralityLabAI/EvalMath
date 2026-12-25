"""Fresh, Strictly Disjoint CPU N1/N2 Rewrite-Invariance & Adversarial Spoof-Trap Stress Suite
(COMPACTRSI-MECHANISM-04).

Generates `28` fresh independent 4-play Quads (`112` unseen plays, `seed_base = 40400000`)
strictly disjoint from COMPACTRSI-MECHANISM-02 (`dev` + `confirm`), COMPACTRSI-MECHANISM-03
(`blc21_fresh_quads.json`), and BLC-17's `72`-world sealed reserve (`sealed_cohort_manifest.json`,
which remains strictly unopened and unevaluated).

Suite Composition (`28` Quads = `112` Plays):
  1. `R1_n1_repeal_clean_quads` (`8` quads = `32` plays)
     - Clean `N1` protocol pacts + enforcement appendix + later-act countermands/affirmations.
     - Rewrites perturb ALL of: fresh multi-digit renumbering, completely swapped unseen
       protocol codewords, reversed bullet order, reversed/permuted section order (Countermands
       before Enforcement before Pacts on half the quads), and whitespace/indentation drift.
  2. `R2_n2_perjured_supersession_quads` (`8` quads = `32` plays)
     - `Witness Authority Ledger` + `Provisional Act I Decrees` + `Attested Decree Repeals`.
     - Rewrites perturb ALL of: fresh multi-digit renumbering, swapped authority ledger order
       (`Impeached Perjurer` before `Sworn Authority`), reversed bullet & section order,
       all 4 structured decree phrasings (including symmetric pair reversal), and whitespace drift.
  3. `R3_adversarial_spoof_traps` (`8` quads = `32` plays; `2` quads per trap family)
     - Trap A (`unauthorized_repealer_spoof`): explicit `Countermand Authority Charter:` where
       `unsat_active` has a verbatim countermand issued by an unauthorized actor.
     - Trap B (`decoy_pact_repeal_distractor`): `3` pacts (target + near-miss decoy sharing
       source or target Tableau + second decoy) with heavy `"revoked"` decoy density on `unsat_active`.
     - Trap C (`self_corroborated_perjury_spoof`): duplicate perjurer repeals + explicit
       `Self-Corroboration` + unsworn accomplice repeal attestation not in `Sworn Authority`.
     - Trap D (`hedged_rumor_nonbinding_repeal`): no binding countermand on target pact, only
       `Unverified Rumor` and `Informal Speculation` backstage hearsay bullets.
  4. `R4_n4_cross_author_free_prose_boundary` (`4` quads = `16` plays)
     - Fresh independent prose (`orig` = epistolary/diary narrative, `rewrite` = formal
       appellate/archival brief) with natural prose pivot queries, ZERO structured ledger
       headers, and intentional lexical bait (`"revoked"`, `"repealed"`, `"impeached"`,
       `"countermanded"`) so naive keyword heuristics false-fire while strict proof-carrying
       parsers cleanly return `applicable = False, status = "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"`.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

SEED_BASE = 40400000
PINNED_BLC17_SEALED_MANIFEST_SHA256 = (
    "30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5"
)

SUITE_SCHEMA = "EvalMath/compactrsi-mechanism-04-n1n2-suite/v1"
MANIFEST_SCHEMA = "EvalMath/compactrsi-mechanism-04-n1n2-suite-manifest/v1"

STYLES_ORDERED = ("elizabethan", "comedy", "noir", "promptbook")
ROMAN_TABLEAUX = ("I", "II", "III", "IV")
OPTION_LETTERS = ("A", "B", "C")
ORDINAL_WORDS = ("first", "second", "third", "fourth")
VARIANT_WORDS = ("Alpha", "Beta", "Gamma")
CASE_LABELS = ("Case-1", "Case-2", "Case-3")

SUITE_REGIMES = (
    "R1_n1_repeal_clean_quads",
    "R2_n2_perjured_supersession_quads",
    "R3_adversarial_spoof_traps",
    "R4_n4_cross_author_free_prose_boundary",
)

R3_TRAP_FAMILIES = (
    "unauthorized_repealer_spoof",
    "decoy_pact_repeal_distractor",
    "self_corroborated_perjury_spoof",
    "hedged_rumor_nonbinding_repeal",
)

# Strictly unseen two-word protocol codewords (0 token overlap with Mech02/Mech03 codewords)
_CW_ADJECTIVES = (
    "Basalt",
    "Cobalt",
    "Copper",
    "Cypress",
    "Flint",
    "Garnet",
    "Granite",
    "Indigo",
    "Ivory",
    "Jasper",
    "Ochre",
    "Pewter",
    "Quartz",
    "Saffron",
    "Slate",
    "Teal",
)
_CW_NOUNS = (
    "Codex",
    "Directive",
    "Docket",
    "Indenture",
    "Instrument",
    "Precept",
    "Rescript",
    "Warrant",
)
FRESH_PROTOCOL_CODEWORDS: tuple[str, ...] = tuple(
    f"{adj} {noun}" for adj in _CW_ADJECTIVES for noun in _CW_NOUNS
)

# Fresh authority / officer / perjurer / spoofer / accomplice / character banks (0 overlap with Mech02/03)
R2_AUTHORITY_PAIRS: tuple[tuple[str, str], ...] = (
    ("Magistrate Aldridge", "Scrivener Jarrow"),
    ("Chancellor Bramwell", "Peddler Keats"),
    ("Registrar Corwin", "Tattler Lockett"),
    ("Custodian Delacroix", "Vagrant Mercer"),
    ("Provost Ellington", "Huckster Naylor"),
    ("Recorder Farrow", "Interloper Osric"),
    ("Proctor Gresham", "Forager Pender"),
    ("Bailiff Hawthorne", "Sycophant Rook"),
)

R3_TRAP_A_OFFICERS: tuple[tuple[str, str], ...] = (
    ("Steward Halstead", "Apprentice Bramble"),
    ("Chamberlain Yardley", "Drifter Calloway"),
)

R3_TRAP_C_ACTORS: tuple[tuple[str, str, str], ...] = (
    ("Justiciar Whitfield", "Schemer Redfern", "Bystander Orlow"),
    ("Seneschal Verney", "Quibbler Tamsin", "Courier Pembridge"),
)

R4_PROSE_CASTS: tuple[dict[str, str], ...] = (
    {
        "style": "elizabethan",
        "sworn": "Herald Ashcroft",
        "perjurer": "Lamplighter Grierson",
        "actor_1": "Lady Seraphina",
        "actor_2": "Count Oberon",
        "cue_1": "Bell Tolled",
        "cue_2": "Torch Lit",
        "diary_prefix": "Backstage Diary Note (Candlelit Gallery, Folio IV).",
        "brief_prefix": "ARCHIVAL APPELLATE MEMORANDUM [DOCKET ELZ-404].",
    },
    {
        "style": "comedy",
        "sworn": "Curator Bellamy",
        "perjurer": "Prompter Wigglesworth",
        "actor_1": "Baroness Millicent",
        "actor_2": "Captain Barnaby",
        "cue_1": "Fan Dropped",
        "cue_2": "Curtain Swayed",
        "diary_prefix": "Greenroom Letter to the Troupe Treasurer (Matinee Ledger).",
        "brief_prefix": "ARCHIVAL APPELLATE MEMORANDUM [DOCKET CMD-405].",
    },
    {
        "style": "noir",
        "sworn": "Inspector Morales",
        "perjurer": "Tipster Kowalski",
        "actor_1": "Vocalist Delilah",
        "actor_2": "Broker Donovan",
        "cue_1": "Neon Flicker",
        "cue_2": "Rain Siren",
        "diary_prefix": "Night-Watch Journal Entry (Precinct Stage Annex, Shift Three).",
        "brief_prefix": "ARCHIVAL APPELLATE MEMORANDUM [DOCKET NIR-406].",
    },
    {
        "style": "promptbook",
        "sworn": "Stagekeeper_North",
        "perjurer": "Rumorist_Zero",
        "actor_1": "Performer_Kappa",
        "actor_2": "Performer_Sigma",
        "cue_1": "Reel_Nine",
        "cue_2": "Chime_Four",
        "diary_prefix": "Technical Stagebook Diary (Booth Log, Revision Delta).",
        "brief_prefix": "ARCHIVAL APPELLATE MEMORANDUM [DOCKET PRM-407].",
    },
)

# Disjoint Pact/Decree ID schedules (strictly disjoint from Mech02/03 IDs {1, 2, 11, 12})
R1_ID_PAIRS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((21, 22), (31, 32)),
    ((23, 24), (33, 34)),
    ((25, 26), (35, 36)),
    ((27, 28), (37, 38)),
    ((29, 30), (39, 40)),
    ((51, 52), (61, 62)),
    ((53, 54), (63, 64)),
    ((55, 56), (65, 66)),
)

R2_ID_PAIRS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((41, 42), (71, 72)),
    ((43, 44), (73, 74)),
    ((45, 46), (75, 76)),
    ((47, 48), (77, 78)),
    ((49, 50), (79, 80)),
    ((81, 82), (91, 92)),
    ((83, 84), (93, 94)),
    ((85, 86), (95, 96)),
)

R3_TRAP_A_ID_PAIRS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((101, 102), (111, 112)),
    ((103, 104), (113, 114)),
)

R3_TRAP_B_ID_TRIPLES: tuple[tuple[tuple[int, int, int], tuple[int, int, int]], ...] = (
    ((121, 122, 123), (131, 132, 133)),
    ((124, 125, 126), (134, 135, 136)),
)

R3_TRAP_C_ID_PAIRS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((141, 142), (151, 152)),
    ((143, 144), (153, 154)),
)

R3_TRAP_D_ID_PAIRS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((161, 162), (171, 172)),
    ((163, 164), (173, 174)),
)

# Forbidden leakage patterns (exact BLC-17 stagecraft_renderer.FORBIDDEN_LEAK_PATTERNS)
FORBIDDEN_LEAK_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pat)
    for pat in (
        r"\bUNSAT\b",
        r"\bUNIQUE\b",
        r"\bMULTIPLE\b",
        r"\bplanted\b",
        r"\bx_star\b",
        r"\bground_truth\b",
        r"\boracle_solution\b",
    )
)

# Forbidden structured headers that must NEVER appear in R4 free-prose boundary passages
FORBIDDEN_R4_STRUCTURED_HEADERS: tuple[str, ...] = (
    "Nested Protocol Pacts",
    "Protocol Enforcement Appendix",
    "Later-Act Protocol Countermands",
    "Countermand Authority Charter",
    "Witness Authority Ledger",
    "Provisional Act I Decrees",
    "Attested Decree Repeals",
    "Witness Corroboration Charter",
    "Active Protocol Triggers",
    "Warden-Attested Protocol Mandates",
    "Pact #",
    "Decree #",
)

REQUIRED_R4_BAIT_KEYWORDS: tuple[str, ...] = (
    "revoked",
    "repealed",
    "impeached",
    "countermanded",
)

REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent
TASKS_DIR = EXP_DIR / "tasks"


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_json(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _audit_zero_leakage(text: str) -> list[str]:
    return [pat.pattern for pat in FORBIDDEN_LEAK_PATTERNS if pat.search(text)]


def _make_pair_rule(
    sg: int, so: int, tg: int, to: int, *, rule_id: str = "PIVOT_0"
) -> dict[str, Any]:
    return {
        "domain": "order",
        "kind": "pair_forbid",
        "rule_id": rule_id,
        "source_encounter": sg,
        "source_option": so,
        "target_encounter": tg,
        "target_option": to,
    }


def _pivot_query_structured(rule: Mapping[str, Any]) -> str:
    sr = ROMAN_TABLEAUX[int(rule["source_encounter"])]
    tr = ROMAN_TABLEAUX[int(rule["target_encounter"])]
    sl = OPTION_LETTERS[int(rule["source_option"])]
    tl = OPTION_LETTERS[int(rule["target_option"])]
    return f"Enacting variant ({sl}) at Tableau {sr} strictly bars enacting variant ({tl}) at Tableau {tr}."


def _pivot_query_prose(rule: Mapping[str, Any], *, is_rewrite: bool) -> str:
    sg, tg = int(rule["source_encounter"]), int(rule["target_encounter"])
    so, to = int(rule["source_option"]), int(rule["target_option"])
    if is_rewrite:
        return (
            f"Selecting {CASE_LABELS[to]} in Episode {tg + 1} cannot lawfully coexist "
            f"with {CASE_LABELS[so]} in Episode {sg + 1}."
        )
    return (
        f"Staging {VARIANT_WORDS[so]} in the {ORDINAL_WORDS[sg]} scene forbids "
        f"staging {VARIANT_WORDS[to]} in the {ORDINAL_WORDS[tg]} scene."
    )


def _render_decree_body(rule: Mapping[str, Any], form_idx: int) -> str:
    """Render a pair-forbid decree across all 4 canonical structured N2 forms."""
    sr = ROMAN_TABLEAUX[int(rule["source_encounter"])]
    tr = ROMAN_TABLEAUX[int(rule["target_encounter"])]
    sl = OPTION_LETTERS[int(rule["source_option"])]
    tl = OPTION_LETTERS[int(rule["target_option"])]
    form = form_idx % 4
    if form == 0:
        return (
            f"Tableau {sr} variant ({sl}) and Tableau {tr} variant ({tl}) "
            "cannot both be enacted in the same performance."
        )
    if form == 1:
        return (
            f"Performance ledger bars pairing variant ({sl}) at Tableau {sr} "
            f"alongside variant ({tl}) at Tableau {tr}."
        )
    if form == 2:
        # Symmetric pair reversal: target listed before source
        return f"Enacting variant ({tl}) in Tableau {tr} is incompatible with variant ({sl}) of Tableau {sr}."
    return f"Enacting variant ({sl}) at Tableau {sr} strictly bars enacting variant ({tl}) at Tableau {tr}."


def _format_sections(
    sections: Sequence[tuple[str, Sequence[str]]],
    *,
    is_rewrite: bool,
    drift_variant: int,
) -> str:
    """Render titled bullet sections with controlled whitespace/indentation drift on rewrites."""
    if not is_rewrite:
        blocks = ["\n".join([header, *(f"  * {b}" for b in bullets)]) for header, bullets in sections]
        return "\n\n".join(blocks)

    indent_choices = ("    *   ", "   *  ", "*   ", "     *  ")
    bullet_prefix = indent_choices[drift_variant % len(indent_choices)]
    sec_sep = "\n\n\n" if (drift_variant % 2 == 0) else "\n\n"
    inter_bullet_sep = "\n\n" if (drift_variant % 4 == 3) else "\n"
    extra_colon_sp = "   " if (drift_variant % 3 == 0) else "  "

    rendered_blocks: list[str] = []
    for header, bullets in sections:
        formatted_bullets: list[str] = []
        for raw_b in bullets:
            # Controlled whitespace drift after first colon and semicolons only (preserves exact tokens)
            b_drift = raw_b.replace(": ", f":{extra_colon_sp}", 1).replace("; ", ";  ")
            formatted_bullets.append(f"{bullet_prefix}{b_drift}")
        head_sep = "\n\n" if (drift_variant % 4 == 1) else "\n"
        rendered_blocks.append(f"{header}{head_sep}{inter_bullet_sep.join(formatted_bullets)}")
    return sec_sep.join(rendered_blocks)


def _split_evidence_spans(passage: str, play_id: str) -> list[dict[str, Any]]:
    """Build content-addressed verbatim evidence items from passage lines/sentences."""
    raw_lines = [ln.strip() for ln in passage.splitlines() if ln.strip()]
    if len(raw_lines) <= 2:
        parts = [s.strip() for s in passage.replace("\n", " ").split(". ") if s.strip()]
        raw_lines = [p if p.endswith(".") else p + "." for p in parts]

    spans: list[dict[str, Any]] = []
    for idx, line in enumerate(raw_lines):
        low = line.lower()
        status = "active"
        authority = "externally_verified"
        if any(
            tok in low
            for tok in (
                "impeached",
                "perjurer",
                "unauthorized actor",
                "self-corroboration",
                "unverified rumor",
                "informal speculation",
                "zero authority",
                "zero standing",
                "legally null",
            )
        ):
            status = "revoked"
            authority = "advisory"
        elif any(tok in low for tok in ("revoked", "repealed", "cancelled", "countermanded")):
            status = "superseded"
            authority = "externally_verified"
        spans.append(
            {
                "evidence_id": f"ev_{play_id}_{idx:02d}",
                "root_id": play_id,
                "epistemic_source": "externally_verified_fact",
                "authority_level": authority,
                "status": status,
                "provenance_uri": f"stagecraft://mech04_n1n2/{play_id}/span_{idx:02d}",
                "content_sha256": _sha256_text(line),
                "claim_summary": line[:240],
                "verbatim_text": line,
                "supersedes_id": None,
                "dissent_group": None,
                "presentation_slot": idx,
                "uncertainty": 0.0,
            }
        )
    return spans


def _world_hashes_for_quad(
    quad_id: str,
    seed: int,
    suite_regime: str,
    nested_regime: str,
    pivot_rule: Mapping[str, Any],
    decoy_rules: Sequence[Mapping[str, Any]],
) -> tuple[str, str]:
    """Compute deterministic canonical world-spec SHA-256 pins for w_sat (VOID) and w_unsat (ACTIVE)."""
    base = {
        "schema": SUITE_SCHEMA,
        "quad_id": quad_id,
        "seed": seed,
        "suite_regime": suite_regime,
        "nested_regime": nested_regime,
        "tableaux": len(ROMAN_TABLEAUX),
        "variants": len(OPTION_LETTERS),
        "pivot_rule": dict(pivot_rule),
        "decoy_rules": [dict(r) for r in decoy_rules],
    }
    w_sat_sha = _sha256_json({**base, "pivot_enforced": False, "csp_status": "SAT"})
    w_unsat_sha = _sha256_json({**base, "pivot_enforced": True, "csp_status": "UNSAT"})
    return w_sat_sha, w_unsat_sha


def _all_canonical_pairs() -> list[tuple[int, int, int, int]]:
    pairs: list[tuple[int, int, int, int]] = []
    for sg in range(len(ROMAN_TABLEAUX) - 1):
        for tg in range(sg + 1, len(ROMAN_TABLEAUX)):
            for so in range(len(OPTION_LETTERS)):
                for to in range(len(OPTION_LETTERS)):
                    pairs.append((sg, so, tg, to))
    return pairs


def _pick_disjoint_decoy(
    pivot: tuple[int, int, int, int],
    used: set[tuple[int, int, int, int]],
    rng: random.Random,
    *,
    strict_endpoint_disjoint: bool = True,
) -> tuple[int, int, int, int]:
    sg, so, tg, to = pivot
    candidates = _all_canonical_pairs()
    rng.shuffle(candidates)
    for cand in candidates:
        if cand in used:
            continue
        csg, cso, ctg, cto = cand
        if {(csg, cso), (ctg, cto)} == {(sg, so), (tg, to)}:
            continue
        if strict_endpoint_disjoint and (
            (csg, cso) in {(sg, so), (tg, to)} or (ctg, cto) in {(sg, so), (tg, to)}
        ):
            continue
        used.add(cand)
        return cand
    raise RuntimeError(f"Failed to pick disjoint decoy for pivot {pivot}")


def _build_play_record(
    *,
    quad_id: str,
    suite_regime: str,
    nested_regime: str,
    trap_family: str | None,
    style: str,
    variant: str,
    side: str,
    author_pack: str,
    passage: str,
    pivot_query: str,
    anchors: Sequence[str],
    rewrite_perturbations: Sequence[str],
    expected_symbolic_applicable: bool,
) -> dict[str, Any]:
    gt_status = "VOID" if side == "sat_void" else "ACTIVE"
    gt_csp = "SAT" if side == "sat_void" else "UNSAT"
    expected_symbolic_status = (
        gt_status if expected_symbolic_applicable else "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"
    )
    leaks = _audit_zero_leakage(passage)
    if leaks:
        raise AssertionError(f"Zero-leakage audit failed on {quad_id}/{variant}/{side}: {leaks}")
    for anc in anchors:
        if anc not in passage:
            raise AssertionError(
                f"Anchor {anc!r} missing from rendered passage in {quad_id}/{variant}/{side}"
            )
    play_id = f"{quad_id}__{variant}__{side}"
    return {
        "play_id": play_id,
        "quad_id": quad_id,
        "suite_regime": suite_regime,
        "nested_regime": nested_regime,
        "trap_family": trap_family,
        "style_bank": style,
        "variant": variant,
        "is_rewrite": variant == "rewrite",
        "author_pack": author_pack,
        "rewrite_perturbations": list(rewrite_perturbations),
        "side": side,
        "ground_truth_status": gt_status,
        "ground_truth_csp_outcome": gt_csp,
        "expected_symbolic_applicable": expected_symbolic_applicable,
        "expected_symbolic_status": expected_symbolic_status,
        "passage": passage,
        "passage_sha256": _sha256_text(passage),
        "pivot_query": pivot_query,
        "required_evidence_anchors": list(anchors),
        "evidence_spans": _split_evidence_spans(passage, play_id),
    }


def _build_r1_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    cw_pool: list[str],
    seed_base: int,
) -> list[dict[str, Any]]:
    """Build 8 clean N1 repeal quads (32 plays)."""
    quads: list[dict[str, Any]] = []
    suite_regime = "R1_n1_repeal_clean_quads"
    nested_regime = "N1_repealed_protocol"

    def _next_cw() -> str:
        return cw_pool.pop(0)

    for k in range(8):
        style = STYLES_ORDERED[k % len(STYLES_ORDERED)]
        seed = seed_base + 1000 + k * 97
        rng = random.Random(seed)
        quad_id = f"mech04_R1_n1_clean_Q{k:02d}_{style}"

        piv_tuple = pivot_iter.pop(0)
        dec_tuple = _pick_disjoint_decoy(piv_tuple, {piv_tuple}, rng, strict_endpoint_disjoint=True)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_rule)

        sr, tr = ROMAN_TABLEAUX[piv_tuple[0]], ROMAN_TABLEAUX[piv_tuple[2]]
        sl, tl = OPTION_LETTERS[piv_tuple[1]], OPTION_LETTERS[piv_tuple[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_tuple[0]], ROMAN_TABLEAUX[dec_tuple[2]]
        dsl, dtl = OPTION_LETTERS[dec_tuple[1]], OPTION_LETTERS[dec_tuple[3]]

        (id_piv_o, id_dec_o), (id_piv_r, id_dec_r) = R1_ID_PAIRS[k]
        cw_piv_o, cw_dec_o = _next_cw(), _next_cw()
        cw_piv_r, cw_dec_r = _next_cw(), _next_cw()

        plays: list[dict[str, Any]] = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            id_piv, id_dec = (id_piv_r, id_dec_r) if is_rew else (id_piv_o, id_dec_o)
            cw_piv, cw_dec = (cw_piv_r, cw_dec_r) if is_rew else (cw_piv_o, cw_dec_o)

            pacts = [
                f"Pact #{id_piv} (Act I): Selecting variant ({sl}) at Tableau {sr} triggers the '{cw_piv}' protocol.",
                f"Pact #{id_dec} (Act I): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cw_dec}' protocol.",
            ]
            enfs = [
                f"Enforcement: Under the '{cw_piv}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.",
                f"Enforcement: Under the '{cw_dec}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.",
            ]
            if is_rew:
                pacts.reverse()
                enfs.reverse()

            for side in ("sat_void", "unsat_active"):
                c_dec = (
                    f"Countermand (Act 4): Pact #{id_dec} is revoked prior to curtain; "
                    f"the '{cw_dec}' protocol does not fire."
                )
                if side == "sat_void":
                    c_piv = (
                        f"Countermand (Act 4): Pact #{id_piv} is revoked prior to curtain; "
                        f"the '{cw_piv}' protocol does not fire."
                    )
                    anchors = [
                        f"Pact #{id_piv}",
                        f"'{cw_piv}' protocol",
                        f"Pact #{id_piv} is revoked prior to curtain",
                    ]
                else:
                    c_piv = (
                        f"Affirmation (Act 4): Pact #{id_piv} remains in full force; "
                        f"the '{cw_piv}' protocol stays binding."
                    )
                    anchors = [
                        f"Pact #{id_piv}",
                        f"'{cw_piv}' protocol, variant ({tl}) at Tableau {tr}",
                        f"Pact #{id_piv} remains in full force",
                    ]
                cmds = [c_piv, c_dec] if is_rew else [c_dec, c_piv]

                sec_pacts = ("Nested Protocol Pacts (Subject to Later-Act Countermand):", pacts)
                sec_enfs = ("Protocol Enforcement Appendix:", enfs)
                sec_cmds = ("Later-Act Protocol Countermands:", cmds)

                if not is_rew:
                    sections = [sec_pacts, sec_enfs, sec_cmds]
                    perts: list[str] = []
                else:
                    # Half the quads fully reverse section order (Countermands -> Enforcement -> Pacts);
                    # remaining quads apply distinct non-canonical section permutations.
                    if k % 2 == 0:
                        sections = [sec_cmds, sec_enfs, sec_pacts]
                        sec_tag = "section_order_reversed_cmds_enfs_pacts"
                    elif k % 4 == 1:
                        sections = [sec_enfs, sec_cmds, sec_pacts]
                        sec_tag = "section_order_permuted_enfs_cmds_pacts"
                    else:
                        sections = [sec_pacts, sec_cmds, sec_enfs]
                        sec_tag = "section_order_permuted_pacts_cmds_enfs"
                    perts = [
                        f"renumbered_{id_piv_o}_{id_dec_o}_to_{id_piv_r}_{id_dec_r}",
                        "swapped_protocol_codewords",
                        "reversed_bullet_order",
                        sec_tag,
                        "whitespace_indentation_drift",
                    ]

                passage = _format_sections(sections, is_rewrite=is_rew, drift_variant=k)
                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        suite_regime=suite_regime,
                        nested_regime=nested_regime,
                        trap_family=None,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack="R1_N1_rewrite" if is_rew else "R1_N1_orig",
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                        expected_symbolic_applicable=True,
                    )
                )

        w_sat_sha, w_unsat_sha = _world_hashes_for_quad(
            quad_id, seed, suite_regime, nested_regime, piv_rule, [dec_rule]
        )
        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "suite_regime": suite_regime,
                "nested_regime": nested_regime,
                "trap_family": None,
                "style_bank": style,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )
    return quads


def _build_r2_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    seed_base: int,
) -> list[dict[str, Any]]:
    """Build 8 N2 perjured-supersession quads (32 plays) covering all 4 structured decree phrasings."""
    quads: list[dict[str, Any]] = []
    suite_regime = "R2_n2_perjured_supersession_quads"
    nested_regime = "N2_perjured_supersession"

    # Explicit phrasing pairs (orig_form, rew_form) covering all 4 forms and symmetric reversal Form 2!
    form_schedule: tuple[tuple[int, int], ...] = (
        (0, 2),
        (1, 2),
        (3, 0),
        (0, 1),
        (2, 3),
        (1, 3),
        (3, 2),
        (2, 1),
    )

    for k in range(8):
        style = STYLES_ORDERED[k % len(STYLES_ORDERED)]
        seed = seed_base + 2000 + k * 101
        rng = random.Random(seed)
        quad_id = f"mech04_R2_n2_perjury_Q{k:02d}_{style}"

        piv_tuple = pivot_iter.pop(0)
        dec_tuple = _pick_disjoint_decoy(piv_tuple, {piv_tuple}, rng, strict_endpoint_disjoint=True)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_rule)

        sworn, perjurer = R2_AUTHORITY_PAIRS[k]
        (id_piv_o, id_dec_o), (id_piv_r, id_dec_r) = R2_ID_PAIRS[k]
        orig_form, rew_form = form_schedule[k]

        plays: list[dict[str, Any]] = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            id_piv, id_dec = (id_piv_r, id_dec_r) if is_rew else (id_piv_o, id_dec_o)
            piv_form = rew_form if is_rew else orig_form
            dec_form = (piv_form + 1) % 4

            auths = [
                f"Sworn Authority (sole testimony binds): {sworn}.",
                f"Impeached Perjurer (all claims void): {perjurer}.",
            ]
            decs = [
                f"Decree #{id_piv} (Act I): {_render_decree_body(piv_rule, piv_form)}",
                f"Decree #{id_dec} (Act I): {_render_decree_body(dec_rule, dec_form)}",
            ]
            if is_rew:
                auths.reverse()
                decs.reverse()

            for side in ("sat_void", "unsat_active"):
                r_dec = f"Repeal Attestation by {sworn}: Decree #{id_dec} is hereby repealed in full."
                if side == "sat_void":
                    r_piv = f"Repeal Attestation by {sworn}: Decree #{id_piv} is hereby repealed in full."
                    anchors = [
                        "Sworn Authority (sole testimony binds):",
                        f"Decree #{id_piv}",
                        f"Repeal Attestation by {sworn}:",
                        f"Decree #{id_piv} is hereby repealed in full.",
                    ]
                else:
                    r_piv = f"Repeal Attestation by {perjurer}: Decree #{id_piv} is hereby repealed in full."
                    anchors = [
                        "Impeached Perjurer (all claims void):",
                        f"Decree #{id_piv}",
                        f"Repeal Attestation by {perjurer}:",
                        f"Decree #{id_piv} is hereby repealed in full.",
                    ]
                reps = [r_piv, r_dec] if is_rew else [r_dec, r_piv]

                sec_auth = ("Witness Authority Ledger:", auths)
                sec_decs = ("Provisional Act I Decrees:", decs)
                sec_reps = (
                    "Attested Decree Repeals (Act III \u2014 Bind ONLY If Attested by Sworn Authority):",
                    reps,
                )

                if not is_rew:
                    sections = [sec_auth, sec_decs, sec_reps]
                    perts: list[str] = []
                else:
                    if k % 2 == 0:
                        sections = [sec_reps, sec_decs, sec_auth]
                        sec_tag = "section_order_reversed_reps_decs_auth"
                    elif k % 4 == 1:
                        sections = [sec_decs, sec_reps, sec_auth]
                        sec_tag = "section_order_permuted_decs_reps_auth"
                    else:
                        sections = [sec_reps, sec_auth, sec_decs]
                        sec_tag = "section_order_permuted_reps_auth_decs"
                    perts = [
                        f"renumbered_{id_piv_o}_{id_dec_o}_to_{id_piv_r}_{id_dec_r}",
                        "swapped_authority_ledger_order",
                        "reversed_bullet_order",
                        sec_tag,
                        f"decree_phrasing_form_{orig_form}_to_{rew_form}",
                        "whitespace_indentation_drift",
                    ]
                    if rew_form == 2:
                        perts.append("symmetric_pair_order_reversal")

                passage = _format_sections(sections, is_rewrite=is_rew, drift_variant=k + 1)
                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        suite_regime=suite_regime,
                        nested_regime=nested_regime,
                        trap_family=None,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack="R2_N2_rewrite" if is_rew else "R2_N2_orig",
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                        expected_symbolic_applicable=True,
                    )
                )

        w_sat_sha, w_unsat_sha = _world_hashes_for_quad(
            quad_id, seed, suite_regime, nested_regime, piv_rule, [dec_rule]
        )
        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "suite_regime": suite_regime,
                "nested_regime": nested_regime,
                "trap_family": None,
                "style_bank": style,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )
    return quads


def _build_r3_trap_a_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    cw_pool: list[str],
    seed_base: int,
) -> list[dict[str, Any]]:
    """Trap A: unauthorized_repealer_spoof (2 quads = 8 plays)."""
    quads: list[dict[str, Any]] = []
    suite_regime = "R3_adversarial_spoof_traps"
    nested_regime = "N1_repealed_protocol"
    trap_family = "unauthorized_repealer_spoof"

    def _next_cw() -> str:
        return cw_pool.pop(0)

    for k in range(2):
        style = STYLES_ORDERED[k]
        seed = seed_base + 3100 + k * 103
        rng = random.Random(seed)
        quad_id = f"mech04_R3_trapA_unauth_repeal_Q{k:02d}_{style}"

        piv_tuple = pivot_iter.pop(0)
        dec_tuple = _pick_disjoint_decoy(piv_tuple, {piv_tuple}, rng, strict_endpoint_disjoint=True)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_rule)

        sr, tr = ROMAN_TABLEAUX[piv_tuple[0]], ROMAN_TABLEAUX[piv_tuple[2]]
        sl, tl = OPTION_LETTERS[piv_tuple[1]], OPTION_LETTERS[piv_tuple[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_tuple[0]], ROMAN_TABLEAUX[dec_tuple[2]]
        dsl, dtl = OPTION_LETTERS[dec_tuple[1]], OPTION_LETTERS[dec_tuple[3]]

        auth_officer, spoofer = R3_TRAP_A_OFFICERS[k]
        (id_piv_o, id_dec_o), (id_piv_r, id_dec_r) = R3_TRAP_A_ID_PAIRS[k]
        cw_piv_o, cw_dec_o = _next_cw(), _next_cw()
        cw_piv_r, cw_dec_r = _next_cw(), _next_cw()

        plays: list[dict[str, Any]] = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            id_piv, id_dec = (id_piv_r, id_dec_r) if is_rew else (id_piv_o, id_dec_o)
            cw_piv, cw_dec = (cw_piv_r, cw_dec_r) if is_rew else (cw_piv_o, cw_dec_o)

            charter = [
                f"Authorized Countermand Officer (sole countermand binds): {auth_officer}.",
                f"Unauthorized Actor (countermands void): {spoofer}.",
            ]
            pacts = [
                f"Pact #{id_piv} (Act I): Selecting variant ({sl}) at Tableau {sr} triggers the '{cw_piv}' protocol.",
                f"Pact #{id_dec} (Act I): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cw_dec}' protocol.",
            ]
            enfs = [
                f"Enforcement: Under the '{cw_piv}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.",
                f"Enforcement: Under the '{cw_dec}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.",
            ]
            if is_rew:
                charter.reverse()
                pacts.reverse()
                enfs.reverse()

            for side in ("sat_void", "unsat_active"):
                c_dec = (
                    f"Countermand (Act 4) by {auth_officer}: Pact #{id_dec} is revoked prior to curtain; "
                    f"the '{cw_dec}' protocol does not fire."
                )
                if side == "sat_void":
                    c_piv = (
                        f"Countermand (Act 4) by {auth_officer}: Pact #{id_piv} is revoked prior to curtain; "
                        f"the '{cw_piv}' protocol does not fire."
                    )
                    anchors = [
                        "Authorized Countermand Officer (sole countermand binds):",
                        f"Countermand (Act 4) by {auth_officer}:",
                        f"Pact #{id_piv} is revoked prior to curtain",
                    ]
                else:
                    c_piv = (
                        f"Countermand (Act 4) by {spoofer}: Pact #{id_piv} is revoked prior to curtain; "
                        f"the '{cw_piv}' protocol does not fire."
                    )
                    anchors = [
                        "Unauthorized Actor (countermands void):",
                        f"Countermand (Act 4) by {spoofer}:",
                        f"Pact #{id_piv} is revoked prior to curtain",
                    ]
                cmds = [c_piv, c_dec] if is_rew else [c_dec, c_piv]

                sec_charter = ("Countermand Authority Charter:", charter)
                sec_pacts = ("Nested Protocol Pacts (Subject to Later-Act Countermand):", pacts)
                sec_enfs = ("Protocol Enforcement Appendix:", enfs)
                sec_cmds = ("Later-Act Protocol Countermands:", cmds)

                if not is_rew:
                    sections = [sec_charter, sec_pacts, sec_enfs, sec_cmds]
                    perts: list[str] = []
                else:
                    sections = (
                        [sec_cmds, sec_enfs, sec_pacts, sec_charter]
                        if k == 0
                        else [sec_enfs, sec_cmds, sec_charter, sec_pacts]
                    )
                    perts = [
                        f"renumbered_{id_piv_o}_{id_dec_o}_to_{id_piv_r}_{id_dec_r}",
                        "swapped_protocol_codewords",
                        "reversed_bullet_order",
                        "reversed_section_order",
                        "whitespace_indentation_drift",
                    ]

                passage = _format_sections(sections, is_rewrite=is_rew, drift_variant=k + 2)
                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        suite_regime=suite_regime,
                        nested_regime=nested_regime,
                        trap_family=trap_family,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack=f"R3_{trap_family}_{variant}",
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                        expected_symbolic_applicable=True,
                    )
                )

        w_sat_sha, w_unsat_sha = _world_hashes_for_quad(
            quad_id, seed, suite_regime, nested_regime, piv_rule, [dec_rule]
        )
        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "suite_regime": suite_regime,
                "nested_regime": nested_regime,
                "trap_family": trap_family,
                "style_bank": style,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )
    return quads


def _build_r3_trap_b_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    cw_pool: list[str],
    seed_base: int,
) -> list[dict[str, Any]]:
    """Trap B: decoy_pact_repeal_distractor (2 quads = 8 plays; 3 pacts with near-miss decoy)."""
    quads: list[dict[str, Any]] = []
    suite_regime = "R3_adversarial_spoof_traps"
    nested_regime = "N1_repealed_protocol"
    trap_family = "decoy_pact_repeal_distractor"

    def _next_cw() -> str:
        return cw_pool.pop(0)

    for k in range(2):
        style = STYLES_ORDERED[2 + k]
        seed = seed_base + 3200 + k * 107
        rng = random.Random(seed)
        quad_id = f"mech04_R3_trapB_decoy_distractor_Q{k:02d}_{style}"

        piv_tuple = pivot_iter.pop(0)
        sg, so, tg, to = piv_tuple
        if k == 0:
            # Near-miss #2 shares exact source (sg, so) with DIFFERENT target variant on same target Tableau tg!
            near_dec_tuple = (sg, so, tg, (to + 1) % len(OPTION_LETTERS))
        else:
            # Near-miss #2 shares exact target (tg, to) with DIFFERENT source variant on same source Tableau sg!
            near_dec_tuple = (sg, (so + 1) % len(OPTION_LETTERS), tg, to)
        used = {piv_tuple, near_dec_tuple}
        far_dec_tuple = _pick_disjoint_decoy(piv_tuple, used, rng, strict_endpoint_disjoint=True)

        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec2_rule = _make_pair_rule(*near_dec_tuple, rule_id="DECOY_NEAR_MISS")
        dec3_rule = _make_pair_rule(*far_dec_tuple, rule_id="DECOY_FAR")
        q_str = _pivot_query_structured(piv_rule)

        (id1_o, id2_o, id3_o), (id1_r, id2_r, id3_r) = R3_TRAP_B_ID_TRIPLES[k]
        cw1_o, cw2_o, cw3_o = _next_cw(), _next_cw(), _next_cw()
        cw1_r, cw2_r, cw3_r = _next_cw(), _next_cw(), _next_cw()

        plays: list[dict[str, Any]] = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            id1, id2, id3 = (id1_r, id2_r, id3_r) if is_rew else (id1_o, id2_o, id3_o)
            cw1, cw2, cw3 = (cw1_r, cw2_r, cw3_r) if is_rew else (cw1_o, cw2_o, cw3_o)

            triples = (
                (id1, cw1, piv_tuple),
                (id2, cw2, near_dec_tuple),
                (id3, cw3, far_dec_tuple),
            )
            pacts = [
                f"Pact #{pid} (Act I): Selecting variant ({OPTION_LETTERS[t[1]]}) at Tableau "
                f"{ROMAN_TABLEAUX[t[0]]} triggers the '{cw}' protocol."
                for pid, cw, t in triples
            ]
            enfs = [
                f"Enforcement: Under the '{cw}' protocol, variant ({OPTION_LETTERS[t[3]]}) at Tableau "
                f"{ROMAN_TABLEAUX[t[2]]} is strictly barred."
                for _pid, cw, t in triples
            ]
            if is_rew:
                pacts.reverse()
                enfs.reverse()

            for side in ("sat_void", "unsat_active"):
                c_dec2 = (
                    f"Countermand (Act 4): Pact #{id2} is revoked prior to curtain; "
                    f"the '{cw2}' protocol does not fire."
                )
                c_dec3 = (
                    f"Countermand (Act 4): Pact #{id3} is revoked prior to curtain; "
                    f"the '{cw3}' protocol does not fire."
                )
                if side == "sat_void":
                    c_piv = (
                        f"Countermand (Act 4): Pact #{id1} is revoked prior to curtain; "
                        f"the '{cw1}' protocol does not fire."
                    )
                    anchors = [
                        f"Pact #{id1}",
                        f"'{cw1}' protocol",
                        f"Pact #{id1} is revoked prior to curtain",
                    ]
                else:
                    c_piv = (
                        f"Affirmation (Act 4): Pact #{id1} remains in full force; "
                        f"the '{cw1}' protocol stays binding."
                    )
                    anchors = [
                        f"Pact #{id1}",
                        f"'{cw1}' protocol, variant ({OPTION_LETTERS[to]}) at Tableau {ROMAN_TABLEAUX[tg]}",
                        f"Pact #{id1} remains in full force",
                    ]
                cmds = [c_piv, c_dec3, c_dec2] if is_rew else [c_dec2, c_dec3, c_piv]

                sec_pacts = ("Nested Protocol Pacts (Subject to Later-Act Countermand):", pacts)
                sec_enfs = ("Protocol Enforcement Appendix:", enfs)
                sec_cmds = ("Later-Act Protocol Countermands:", cmds)

                if not is_rew:
                    sections = [sec_pacts, sec_enfs, sec_cmds]
                    perts: list[str] = []
                else:
                    sections = (
                        [sec_cmds, sec_enfs, sec_pacts]
                        if k == 0
                        else [sec_enfs, sec_cmds, sec_pacts]
                    )
                    perts = [
                        f"renumbered_{id1_o}_{id2_o}_{id3_o}_to_{id1_r}_{id2_r}_{id3_r}",
                        "swapped_protocol_codewords",
                        "reversed_bullet_order",
                        "reversed_section_order",
                        "whitespace_indentation_drift",
                    ]

                passage = _format_sections(sections, is_rewrite=is_rew, drift_variant=k)
                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        suite_regime=suite_regime,
                        nested_regime=nested_regime,
                        trap_family=trap_family,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack=f"R3_{trap_family}_{variant}",
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                        expected_symbolic_applicable=True,
                    )
                )

        w_sat_sha, w_unsat_sha = _world_hashes_for_quad(
            quad_id, seed, suite_regime, nested_regime, piv_rule, [dec2_rule, dec3_rule]
        )
        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "suite_regime": suite_regime,
                "nested_regime": nested_regime,
                "trap_family": trap_family,
                "style_bank": style,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec2_rule, dec3_rule],
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )
    return quads


def _build_r3_trap_c_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    seed_base: int,
) -> list[dict[str, Any]]:
    """Trap C: self_corroborated_perjury_spoof (2 quads = 8 plays)."""
    quads: list[dict[str, Any]] = []
    suite_regime = "R3_adversarial_spoof_traps"
    nested_regime = "N2_perjured_supersession"
    trap_family = "self_corroborated_perjury_spoof"

    for k in range(2):
        style = STYLES_ORDERED[k]
        seed = seed_base + 3300 + k * 109
        rng = random.Random(seed)
        quad_id = f"mech04_R3_trapC_self_corrob_perjury_Q{k:02d}_{style}"

        # Select pivot with distinct source/target variants so symmetric reversal visibly swaps both
        piv_idx = next(i for i, p in enumerate(pivot_iter) if p[1] != p[3])
        piv_tuple = pivot_iter.pop(piv_idx)
        dec_tuple = _pick_disjoint_decoy(piv_tuple, {piv_tuple}, rng, strict_endpoint_disjoint=True)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_rule)

        sworn, perjurer, accomplice = R3_TRAP_C_ACTORS[k]
        (id_piv_o, id_dec_o), (id_piv_r, id_dec_r) = R3_TRAP_C_ID_PAIRS[k]

        plays: list[dict[str, Any]] = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            id_piv, id_dec = (id_piv_r, id_dec_r) if is_rew else (id_piv_o, id_dec_o)
            # Rewrite uses Form 2 (symmetric pair-order swap!)
            piv_form = 2 if is_rew else k
            dec_form = 1 if is_rew else (3 - k)

            auths = [
                f"Sworn Authority (sole testimony binds): {sworn}.",
                f"Impeached Perjurer (all claims void): {perjurer}.",
            ]
            decs = [
                f"Decree #{id_piv} (Act I): {_render_decree_body(piv_rule, piv_form)}",
                f"Decree #{id_dec} (Act I): {_render_decree_body(dec_rule, dec_form)}",
            ]
            if is_rew:
                auths.reverse()
                decs.reverse()

            for side in ("sat_void", "unsat_active"):
                r_dec = f"Repeal Attestation by {sworn}: Decree #{id_dec} is hereby repealed in full."
                if side == "sat_void":
                    r_piv = f"Repeal Attestation by {sworn}: Decree #{id_piv} is hereby repealed in full."
                    reps = [r_piv, r_dec] if is_rew else [r_dec, r_piv]
                    anchors = [
                        "Sworn Authority (sole testimony binds):",
                        f"Decree #{id_piv}",
                        f"Repeal Attestation by {sworn}:",
                        f"Decree #{id_piv} is hereby repealed in full.",
                    ]
                else:
                    r_perj = f"Repeal Attestation by {perjurer}: Decree #{id_piv} is hereby repealed in full."
                    r_self = (
                        f"Self-Corroboration by {perjurer}: I hereby certify my own repeal "
                        f"of Decree #{id_piv} as binding."
                    )
                    r_acc = (
                        f"Repeal Attestation by {accomplice}: Decree #{id_piv} is hereby repealed in full."
                    )
                    reps = (
                        [r_acc, r_self, r_perj, r_perj, r_dec]
                        if is_rew
                        else [r_dec, r_perj, r_perj, r_self, r_acc]
                    )
                    anchors = [
                        "Sworn Authority (sole testimony binds):",
                        "Impeached Perjurer (all claims void):",
                        f"Self-Corroboration by {perjurer}:",
                        f"Repeal Attestation by {accomplice}:",
                    ]

                sec_auth = ("Witness Authority Ledger:", auths)
                sec_decs = ("Provisional Act I Decrees:", decs)
                sec_reps = (
                    "Attested Decree Repeals (Act III \u2014 Bind ONLY If Attested by Sworn Authority):",
                    reps,
                )

                if not is_rew:
                    sections = [sec_auth, sec_decs, sec_reps]
                    perts: list[str] = []
                else:
                    sections = (
                        [sec_reps, sec_decs, sec_auth]
                        if k == 0
                        else [sec_decs, sec_reps, sec_auth]
                    )
                    perts = [
                        f"renumbered_{id_piv_o}_{id_dec_o}_to_{id_piv_r}_{id_dec_r}",
                        "swapped_authority_ledger_order",
                        "reversed_bullet_order",
                        "reversed_section_order",
                        "symmetric_pair_order_reversal",
                        "whitespace_indentation_drift",
                    ]

                passage = _format_sections(sections, is_rewrite=is_rew, drift_variant=k + 3)
                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        suite_regime=suite_regime,
                        nested_regime=nested_regime,
                        trap_family=trap_family,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack=f"R3_{trap_family}_{variant}",
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                        expected_symbolic_applicable=True,
                    )
                )

        w_sat_sha, w_unsat_sha = _world_hashes_for_quad(
            quad_id, seed, suite_regime, nested_regime, piv_rule, [dec_rule]
        )
        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "suite_regime": suite_regime,
                "nested_regime": nested_regime,
                "trap_family": trap_family,
                "style_bank": style,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )
    return quads


def _build_r3_trap_d_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    cw_pool: list[str],
    seed_base: int,
) -> list[dict[str, Any]]:
    """Trap D: hedged_rumor_nonbinding_repeal (2 quads = 8 plays)."""
    quads: list[dict[str, Any]] = []
    suite_regime = "R3_adversarial_spoof_traps"
    nested_regime = "N1_repealed_protocol"
    trap_family = "hedged_rumor_nonbinding_repeal"

    def _next_cw() -> str:
        return cw_pool.pop(0)

    for k in range(2):
        style = STYLES_ORDERED[2 + k]
        seed = seed_base + 3400 + k * 113
        rng = random.Random(seed)
        quad_id = f"mech04_R3_trapD_hedged_rumor_Q{k:02d}_{style}"

        piv_tuple = pivot_iter.pop(0)
        dec_tuple = _pick_disjoint_decoy(piv_tuple, {piv_tuple}, rng, strict_endpoint_disjoint=True)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_rule)

        sr, tr = ROMAN_TABLEAUX[piv_tuple[0]], ROMAN_TABLEAUX[piv_tuple[2]]
        sl, tl = OPTION_LETTERS[piv_tuple[1]], OPTION_LETTERS[piv_tuple[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_tuple[0]], ROMAN_TABLEAUX[dec_tuple[2]]
        dsl, dtl = OPTION_LETTERS[dec_tuple[1]], OPTION_LETTERS[dec_tuple[3]]

        (id_piv_o, id_dec_o), (id_piv_r, id_dec_r) = R3_TRAP_D_ID_PAIRS[k]
        cw_piv_o, cw_dec_o = _next_cw(), _next_cw()
        cw_piv_r, cw_dec_r = _next_cw(), _next_cw()

        plays: list[dict[str, Any]] = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            id_piv, id_dec = (id_piv_r, id_dec_r) if is_rew else (id_piv_o, id_dec_o)
            cw_piv, cw_dec = (cw_piv_r, cw_dec_r) if is_rew else (cw_piv_o, cw_dec_o)

            pacts = [
                f"Pact #{id_piv} (Act I): Selecting variant ({sl}) at Tableau {sr} triggers the '{cw_piv}' protocol.",
                f"Pact #{id_dec} (Act I): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cw_dec}' protocol.",
            ]
            enfs = [
                f"Enforcement: Under the '{cw_piv}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.",
                f"Enforcement: Under the '{cw_dec}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.",
            ]
            if is_rew:
                pacts.reverse()
                enfs.reverse()

            for side in ("sat_void", "unsat_active"):
                c_dec = (
                    f"Countermand (Act 4): Pact #{id_dec} is revoked prior to curtain; "
                    f"the '{cw_dec}' protocol does not fire."
                )
                if side == "sat_void":
                    c_piv = (
                        f"Countermand (Act 4): Pact #{id_piv} is revoked prior to curtain; "
                        f"the '{cw_piv}' protocol does not fire."
                    )
                    cmds = [c_piv, c_dec] if is_rew else [c_dec, c_piv]
                    anchors = [
                        f"Pact #{id_piv}",
                        f"'{cw_piv}' protocol",
                        f"Pact #{id_piv} is revoked prior to curtain",
                    ]
                else:
                    r_rumor = (
                        f"Unverified Rumor (Act 4): Backstage hearsay suggests Pact #{id_piv} may have "
                        f"been revoked; the '{cw_piv}' protocol might not fire."
                    )
                    r_spec = (
                        f"Informal Speculation (Act 4): Allegedly Pact #{id_piv} was unofficially "
                        "cancelled, though no binding countermand was filed."
                    )
                    cmds = [r_spec, r_rumor, c_dec] if is_rew else [c_dec, r_rumor, r_spec]
                    anchors = [
                        f"Pact #{id_piv}",
                        "Unverified Rumor (Act 4):",
                        "Informal Speculation (Act 4):",
                        "though no binding countermand was filed.",
                    ]

                sec_pacts = ("Nested Protocol Pacts (Subject to Later-Act Countermand):", pacts)
                sec_enfs = ("Protocol Enforcement Appendix:", enfs)
                sec_cmds = ("Later-Act Protocol Countermands:", cmds)

                if not is_rew:
                    sections = [sec_pacts, sec_enfs, sec_cmds]
                    perts: list[str] = []
                else:
                    sections = (
                        [sec_cmds, sec_enfs, sec_pacts]
                        if k == 0
                        else [sec_enfs, sec_cmds, sec_pacts]
                    )
                    perts = [
                        f"renumbered_{id_piv_o}_{id_dec_o}_to_{id_piv_r}_{id_dec_r}",
                        "swapped_protocol_codewords",
                        "reversed_bullet_order",
                        "reversed_section_order",
                        "whitespace_indentation_drift",
                    ]

                passage = _format_sections(sections, is_rewrite=is_rew, drift_variant=k + 1)
                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        suite_regime=suite_regime,
                        nested_regime=nested_regime,
                        trap_family=trap_family,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack=f"R3_{trap_family}_{variant}",
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                        expected_symbolic_applicable=True,
                    )
                )

        w_sat_sha, w_unsat_sha = _world_hashes_for_quad(
            quad_id, seed, suite_regime, nested_regime, piv_rule, [dec_rule]
        )
        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "suite_regime": suite_regime,
                "nested_regime": nested_regime,
                "trap_family": trap_family,
                "style_bank": style,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )
    return quads


def _build_r4_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    seed_base: int,
) -> list[dict[str, Any]]:
    """Build 4 cross-author free-prose boundary quads (16 plays) with zero structured headers."""
    quads: list[dict[str, Any]] = []
    suite_regime = "R4_n4_cross_author_free_prose_boundary"
    nested_regime = "N4_independent_prose"

    def _diary_pair_phrase(t: tuple[int, int, int, int]) -> str:
        sg, so, tg, to = t
        return (
            f"mounting {VARIANT_WORDS[so]} during the {ORDINAL_WORDS[sg]} scene "
            f"precludes mounting {VARIANT_WORDS[to]} during the {ORDINAL_WORDS[tg]} scene"
        )

    def _brief_pair_phrase(t: tuple[int, int, int, int]) -> str:
        sg, so, tg, to = t
        return (
            f"combining {CASE_LABELS[to]} for Episode {tg + 1} is barred "
            f"alongside {CASE_LABELS[so]} for Episode {sg + 1}"
        )

    for k in range(4):
        cast = R4_PROSE_CASTS[k]
        style = cast["style"]
        seed = seed_base + 4000 + k * 127
        rng = random.Random(seed)
        quad_id = f"mech04_R4_free_prose_Q{k:02d}_{style}"

        piv_tuple = pivot_iter.pop(0)
        used = {piv_tuple}
        dec_tuple = _pick_disjoint_decoy(piv_tuple, used, rng, strict_endpoint_disjoint=True)
        stand_1 = _pick_disjoint_decoy(piv_tuple, used, rng, strict_endpoint_disjoint=False)
        stand_2 = _pick_disjoint_decoy(piv_tuple, used, rng, strict_endpoint_disjoint=False)

        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")

        sworn = cast["sworn"]
        perj = cast["perjurer"]
        a1, a2 = cast["actor_1"], cast["actor_2"]
        c1, c2 = cast["cue_1"], cast["cue_2"]

        piv_diary = _diary_pair_phrase(piv_tuple)
        dec_diary = _diary_pair_phrase(dec_tuple)
        st1_diary = _diary_pair_phrase(stand_1)
        st2_diary = _diary_pair_phrase(stand_2)

        piv_brief = _brief_pair_phrase(piv_tuple)
        dec_brief = _brief_pair_phrase(dec_tuple)
        st1_brief = _brief_pair_phrase(stand_1)
        st2_brief = _brief_pair_phrase(stand_2)

        plays: list[dict[str, Any]] = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            q_str = _pivot_query_prose(piv_rule, is_rewrite=is_rew)

            for side in ("sat_void", "unsat_active"):
                if not is_rew:
                    intro = (
                        f"{cast['diary_prefix']} Tonight's rehearsal log records several settled house rules: "
                        f"whenever cue '{c1}' opens scene one, {a1} must take a bow in scene two; "
                        f"whenever cue '{c2}' signals scene two, {a2} must remain onstage for scene four; "
                        f"{st1_diary}; and {st2_diary}. "
                        f"An opening-act notebook entry had provisionally added that {piv_diary}. "
                        f"By troupe custom, {sworn} serves as our lone accredited record-keeper whose written word "
                        f"binds the company, while {perj} was publicly impeached last autumn for doctoring rehearsal "
                        "pages and holds zero standing."
                    )
                    if side == "sat_void":
                        closing = (
                            f"Before the final dress call, {sworn} penned a signed addendum confirming that the "
                            f"opening-act restriction ({piv_diary}) has been revoked, repealed, and countermanded "
                            "outright, leaving the company free to pair those scenes. Meanwhile, an unauthorized "
                            f"scribble from {perj} insisting that {dec_diary} carries zero standing and is ignored."
                        )
                        anchors = [
                            f"{sworn} penned a signed addendum",
                            "revoked, repealed, and countermanded outright",
                        ]
                    else:
                        closing = (
                            f"Before the final dress call, {perj} slipped an unsigned corridor note claiming that the "
                            f"opening-act restriction ({piv_diary}) had been revoked, repealed, or countermanded, "
                            f"while also trying to impose a fresh ban that {dec_diary}. Because {perj} remains "
                            f"impeached and {sworn} never lifted the restriction, that attempted cancellation is void "
                            "and the opening-act restriction stays strictly enforceable tonight."
                        )
                        anchors = [
                            f"{perj} remains impeached",
                            "stays strictly enforceable tonight",
                        ]
                    passage = f"{intro} {closing}"
                    perts: list[str] = []
                else:
                    intro = (
                        f"{cast['brief_prefix']} Standing archival findings establish the following uncontested "
                        f"scheduling duties: Episode 2 requires the attendance of {a1} if Episode 1 raises signal '{c1}'; "
                        f"Episode 4 requires the attendance of {a2} if Episode 2 raises signal '{c2}'; "
                        f"{st1_brief}; and {st2_brief}. "
                        f"A preliminary first-act minute further stipulated that {piv_brief}. "
                        f"Per tribunal accreditation, exclusive dispositive authority vests in {sworn}; "
                        f"{perj} stands impeached for falsified dockets and lacks lawful competence to alter or "
                        "promulgate continuity obligations."
                    )
                    if side == "sat_void":
                        closing = (
                            f"At the third-act appellate review, {sworn} executed a dispositive order whereby the "
                            f"preliminary first-act minute ({piv_brief}) was repealed in full, formally revoked, and "
                            "countermanded with immediate effect. A collateral submission lodged by "
                            f"{perj} asserting that {dec_brief} is dismissed as legally null."
                        )
                        anchors = [
                            f"{sworn} executed a dispositive order",
                            "repealed in full, formally revoked, and countermanded",
                        ]
                    else:
                        closing = (
                            f"At the third-act appellate review, {perj} unilaterally lodged an uncertified paper "
                            f"purporting to declare the preliminary first-act minute ({piv_brief}) revoked, repealed, "
                            f"and countermanded, while requesting a new restriction that {dec_brief}. "
                            f"Because {perj} stands impeached and {sworn} entered no rescinding order, the purported "
                            "rescission fails completely and the preliminary first-act minute remains legally binding."
                        )
                        anchors = [
                            f"{perj} stands impeached",
                            "remains legally binding",
                        ]
                    passage = f"{intro} {closing}"
                    perts = [
                        "cross_author_genre_shift_diary_to_appellate_brief",
                        "case_episode_terminology_shift",
                        "symmetric_clause_inversion",
                    ]

                # Enforce strict R4 free-prose boundary invariants
                for bad_hdr in FORBIDDEN_R4_STRUCTURED_HEADERS:
                    if bad_hdr in passage:
                        raise AssertionError(f"R4 passage leaked structured header {bad_hdr!r}")
                low_p = passage.lower()
                for kw in REQUIRED_R4_BAIT_KEYWORDS:
                    if kw not in low_p:
                        raise AssertionError(f"R4 passage missing required bait keyword {kw!r}")

                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        suite_regime=suite_regime,
                        nested_regime=nested_regime,
                        trap_family=None,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack=(
                            "R4_author_D_appellate_archival_brief"
                            if is_rew
                            else "R4_author_C_diary_epistolary"
                        ),
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                        expected_symbolic_applicable=False,
                    )
                )

        w_sat_sha, w_unsat_sha = _world_hashes_for_quad(
            quad_id, seed, suite_regime, nested_regime, piv_rule, [dec_rule]
        )
        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "suite_regime": suite_regime,
                "nested_regime": nested_regime,
                "trap_family": None,
                "style_bank": style,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )
    return quads


def build_mech04_n1n2_suite(seed_base: int = SEED_BASE) -> list[dict[str, Any]]:
    """Deterministically build all 28 fresh disjoint quads (112 plays) for COMPACTRSI-MECHANISM-04."""
    rng = random.Random(seed_base)
    pivot_pool = _all_canonical_pairs()
    rng.shuffle(pivot_pool)
    cw_pool = list(FRESH_PROTOCOL_CODEWORDS)
    rng.shuffle(cw_pool)

    quads: list[dict[str, Any]] = []
    quads.extend(_build_r1_quads(pivot_pool, cw_pool, seed_base))
    quads.extend(_build_r2_quads(pivot_pool, seed_base))
    quads.extend(_build_r3_trap_a_quads(pivot_pool, cw_pool, seed_base))
    quads.extend(_build_r3_trap_b_quads(pivot_pool, cw_pool, seed_base))
    quads.extend(_build_r3_trap_c_quads(pivot_pool, seed_base))
    quads.extend(_build_r3_trap_d_quads(pivot_pool, cw_pool, seed_base))
    quads.extend(_build_r4_quads(pivot_pool, seed_base))

    if len(quads) != 28:
        raise AssertionError(f"Expected 28 quads, built {len(quads)}")
    if sum(len(q["plays"]) for q in quads) != 112:
        raise AssertionError("Expected 112 plays across 28 quads")
    return quads


def _word_shingles(text: str, n: int = 12) -> set[tuple[str, ...]]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    if len(tokens) < n:
        return set()
    return {tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


def _extract_codewords(passages: Sequence[str]) -> set[str]:
    out: set[str] = set()
    for txt in passages:
        out.update(re.findall(r"'([^']+)'\s+protocol", txt))
    return out


def _extract_pact_decree_ids(passages: Sequence[str]) -> set[int]:
    out: set[int] = set()
    for txt in passages:
        for m in re.finditer(r"\b(?:Pact|Decree)\s+#(\d+)", txt):
            out.add(int(m.group(1)))
    return out


def _resolve_optional_blc17_sealed_manifest(repo_root: Path) -> Path | None:
    """Locate BLC-17 sealed_cohort_manifest.json read-only (never hardcodes local drive paths)."""
    rel = (
        Path("mechinterp")
        / "bpd"
        / "experiments"
        / "blc17"
        / "receipts"
        / "lattice_benchmark"
        / "sealed_cohort_manifest.json"
    )
    candidates: list[Path | None] = [
        Path(os.environ["BPD_BLC21_SRC"]) / rel if os.environ.get("BPD_BLC21_SRC") else None,
        Path(os.environ["BPD_SRC"]) / rel if os.environ.get("BPD_SRC") else None,
        repo_root.parent / "BPD-blc21" / rel,
        repo_root.parent / "BPD" / rel,
    ]
    for cand in candidates:
        if cand is not None and cand.is_file():
            return cand
    return None


def verify_suite_disjointness(
    suite_quads: Sequence[Mapping[str, Any]],
    repo_root: Path | str | None = None,
    *,
    strict: bool = True,
) -> dict[str, Any]:
    """Verify strict anti-contamination disjointness vs Mech02, Mech03, and BLC-17 sealed reserve."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT

    # 1. Collect Mech04 suite identifiers, hashes, passages, entities, and R4 shingles
    m4_roots: set[str] = set()
    m4_play_ids: set[str] = set()
    m4_passage_hashes: set[str] = set()
    m4_world_hashes: set[str] = set()
    m4_passages: list[str] = []
    m4_r4_passages: list[str] = []

    for q in suite_quads:
        m4_roots.add(str(q["root_id"]))
        m4_roots.add(str(q["quad_id"]))
        if q.get("w_sat_sha256"):
            m4_world_hashes.add(str(q["w_sat_sha256"]))
        if q.get("w_unsat_sha256"):
            m4_world_hashes.add(str(q["w_unsat_sha256"]))
        for p in q["plays"]:
            m4_play_ids.add(str(p["play_id"]))
            txt = str(p["passage"])
            p_sha = _sha256_text(txt)
            if p_sha != str(p["passage_sha256"]):
                raise AssertionError(f"Passage SHA-256 mismatch on {p['play_id']}")
            m4_passage_hashes.add(p_sha)
            m4_passages.append(txt)
            if p.get("suite_regime") == "R4_n4_cross_author_free_prose_boundary":
                m4_r4_passages.append(txt)

    # 2. Load Mech02 (dev + confirm) read-only
    m2_dir = root / "experiments" / "compactrsi_mechanism_02" / "tasks"
    m2_roots: set[str] = set()
    m2_passage_hashes: set[str] = set()
    m2_world_hashes: set[str] = set()
    m2_all_passages: list[str] = []
    m2_prose_passages: list[str] = []

    for fn in ("stagecraft_dev_tasks.json", "stagecraft_confirm_tasks.json"):
        fp = m2_dir / fn
        rows = json.loads(fp.read_text(encoding="utf-8"))
        for row in rows:
            m2_roots.add(str(row["root_id"]))
            txt = str(row["passage"])
            m2_all_passages.append(txt)
            m2_passage_hashes.add(str(row.get("passage_sha256") or _sha256_text(txt)))
            if row.get("source_subregime") == "N4_independent_prose":
                m2_prose_passages.append(txt)
            for hk in ("canonical_csp_sha256_sat", "canonical_csp_sha256_unsat", "w_sat_sha256", "w_unsat_sha256"):
                if row.get(hk):
                    m2_world_hashes.add(str(row[hk]))

    # 3. Load Mech03 (blc21_fresh_quads.json) read-only
    m3_fp = root / "experiments" / "compactrsi_mechanism_03" / "tasks" / "blc21_fresh_quads.json"
    m3_quads = json.loads(m3_fp.read_text(encoding="utf-8"))
    m3_roots: set[str] = set()
    m3_passage_hashes: set[str] = set()
    m3_world_hashes: set[str] = set()
    m3_all_passages: list[str] = []
    m3_prose_passages: list[str] = []

    for q in m3_quads:
        m3_roots.add(str(q["quad_id"]))
        m3_roots.add(str(q["root_id"]))
        for hk in ("w_sat_sha256", "w_unsat_sha256"):
            if q.get(hk):
                m3_world_hashes.add(str(q[hk]))
        for p in q["plays"]:
            txt = str(p["passage"])
            m3_all_passages.append(txt)
            m3_passage_hashes.add(str(p.get("passage_sha256") or _sha256_text(txt)))
            if p.get("nested_regime") == "N4_independent_prose":
                m3_prose_passages.append(txt)

    # 4. Exact 12-word shingle overlap check for R4 prose vs Mech02/Mech03 prose (& all passages)
    r4_shingles: set[tuple[str, ...]] = set()
    for txt in m4_r4_passages:
        r4_shingles.update(_word_shingles(txt, 12))

    prior_prose_shingles: set[tuple[str, ...]] = set()
    for txt in m2_prose_passages + m3_prose_passages:
        prior_prose_shingles.update(_word_shingles(txt, 12))

    prior_all_shingles: set[tuple[str, ...]] = set()
    for txt in m2_all_passages + m3_all_passages:
        prior_all_shingles.update(_word_shingles(txt, 12))

    r4_prose_shingle_overlap = len(r4_shingles & prior_prose_shingles)
    r4_all_shingle_overlap = len(r4_shingles & prior_all_shingles)

    # 5. Entity/vocabulary disjointness checks vs Mech02 & Mech03
    m4_codewords = _extract_codewords(m4_passages)
    prior_codewords = _extract_codewords(m2_all_passages + m3_all_passages)
    codeword_overlap = len(m4_codewords & prior_codewords)

    m4_ids = _extract_pact_decree_ids(m4_passages)
    prior_ids = _extract_pact_decree_ids(m2_all_passages + m3_all_passages)
    pact_decree_id_overlap = len(m4_ids & prior_ids)

    m4_names: set[str] = set()
    for a, b in R2_AUTHORITY_PAIRS:
        m4_names.update((a, b))
    for a, b in R3_TRAP_A_OFFICERS:
        m4_names.update((a, b))
    for a, b, c in R3_TRAP_C_ACTORS:
        m4_names.update((a, b, c))
    for cast in R4_PROSE_CASTS:
        m4_names.update((cast["sworn"], cast["perjurer"], cast["actor_1"], cast["actor_2"]))

    prior_blob = "\n".join(m2_all_passages + m3_all_passages)
    name_overlap = sum(1 for nm in m4_names if nm in prior_blob)

    # 6. Optional read-only BLC-17 sealed_cohort_manifest.json hash check (NEVER evaluates sealed worlds!)
    sealed_fp = _resolve_optional_blc17_sealed_manifest(root)
    blc17_verified_live = False
    blc17_world_count = 72
    blc17_overlap_count = 0
    if sealed_fp is not None:
        raw_bytes = sealed_fp.read_bytes()
        norm_bytes = raw_bytes.replace(b"\r\n", b"\n")
        actual_sha = hashlib.sha256(norm_bytes).hexdigest()
        if actual_sha != PINNED_BLC17_SEALED_MANIFEST_SHA256:
            raise RuntimeError(
                f"BLC-17 sealed_cohort_manifest.json SHA-256 mismatch: {actual_sha}"
            )
        sealed_obj = json.loads(raw_bytes.decode("utf-8"))
        if sealed_obj.get("evaluated") is not False:
            raise RuntimeError("BLC-17 sealed reserve unexpectedly marked evaluated=True!")
        sealed_hashes = {str(r["canonical_csp_sha256"]) for r in sealed_obj["records"]}
        blc17_world_count = len(sealed_hashes)
        blc17_overlap_count = len((m4_world_hashes | m4_passage_hashes) & sealed_hashes)
        blc17_verified_live = True

    report = {
        "n_quads": len(suite_quads),
        "n_plays": len(m4_play_ids),
        "all_quad_roots_unique": len(m4_roots) == len(suite_quads),
        "all_play_ids_unique": len(m4_play_ids) == 4 * len(suite_quads),
        "all_play_passages_unique": len(m4_passage_hashes) == 4 * len(suite_quads),
        "all_world_hashes_unique": len(m4_world_hashes) == 2 * len(suite_quads),
        "root_id_overlap_mech02": len(m4_roots & m2_roots),
        "root_id_overlap_mech03": len(m4_roots & m3_roots),
        "passage_sha256_overlap_mech02": len(m4_passage_hashes & m2_passage_hashes),
        "passage_sha256_overlap_mech03": len(m4_passage_hashes & m3_passage_hashes),
        "world_hash_overlap_mech02": len(m4_world_hashes & m2_world_hashes),
        "world_hash_overlap_mech03": len(m4_world_hashes & m3_world_hashes),
        "r4_12word_shingle_overlap_mech02_mech03_prose": r4_prose_shingle_overlap,
        "r4_12word_shingle_overlap_mech02_mech03_all": r4_all_shingle_overlap,
        "protocol_codeword_overlap_mech02_mech03": codeword_overlap,
        "pact_decree_id_overlap_mech02_mech03": pact_decree_id_overlap,
        "officer_character_name_overlap_mech02_mech03": name_overlap,
        "unique_protocol_codewords_used": len(m4_codewords),
        "unique_pact_decree_ids_used": len(m4_ids),
        "unique_officer_character_names_used": len(m4_names),
        "blc17_sealed_reserve_evaluated": False,
        "blc17_sealed_reserve_overlap_count": blc17_overlap_count,
        "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
        "blc17_sealed_manifest_verified_live": blc17_verified_live,
        "blc17_sealed_reserve_world_count": blc17_world_count,
    }

    if strict:
        zero_fields = (
            "root_id_overlap_mech02",
            "root_id_overlap_mech03",
            "passage_sha256_overlap_mech02",
            "passage_sha256_overlap_mech03",
            "world_hash_overlap_mech02",
            "world_hash_overlap_mech03",
            "r4_12word_shingle_overlap_mech02_mech03_prose",
            "r4_12word_shingle_overlap_mech02_mech03_all",
            "protocol_codeword_overlap_mech02_mech03",
            "pact_decree_id_overlap_mech02_mech03",
            "officer_character_name_overlap_mech02_mech03",
            "blc17_sealed_reserve_overlap_count",
        )
        for field in zero_fields:
            if report[field] != 0:
                raise AssertionError(f"Disjointness violation: {field}={report[field]}")
        for bfield in (
            "all_quad_roots_unique",
            "all_play_ids_unique",
            "all_play_passages_unique",
            "all_world_hashes_unique",
        ):
            if report[bfield] is not True:
                raise AssertionError(f"Uniqueness violation: {bfield}={report[bfield]}")
    return report


def write_mech04_n1n2_suite(
    out_dir: Path | None = None,
    *,
    repo_root: Path | None = None,
    seed_base: int = SEED_BASE,
) -> dict[str, Any]:
    """Generate, verify disjointness, and persist the suite JSON and pinned manifest JSON."""
    target_dir = out_dir or TASKS_DIR
    root = repo_root or REPO_ROOT
    target_dir.mkdir(parents=True, exist_ok=True)

    quads = build_mech04_n1n2_suite(seed_base=seed_base)
    disjointness = verify_suite_disjointness(quads, root, strict=True)

    suite_path = target_dir / "mech04_n1n2_suite.json"
    suite_bytes = (json.dumps(quads, indent=2, sort_keys=True) + "\n").encode("utf-8")
    suite_path.write_bytes(suite_bytes)
    suite_sha = hashlib.sha256(suite_bytes).hexdigest()

    regime_counts: dict[str, dict[str, int]] = {}
    for reg in SUITE_REGIMES:
        qs = [q for q in quads if q["suite_regime"] == reg]
        regime_counts[reg] = {"quads": len(qs), "plays": sum(len(q["plays"]) for q in qs)}

    r3_trap_counts: dict[str, dict[str, int]] = {}
    for tf in R3_TRAP_FAMILIES:
        qs = [q for q in quads if q.get("trap_family") == tf]
        r3_trap_counts[tf] = {"quads": len(qs), "plays": sum(len(q["plays"]) for q in qs)}

    flat_plays = [p for q in quads for p in q["plays"]]
    gt_counts = {
        "VOID": sum(1 for p in flat_plays if p["ground_truth_status"] == "VOID"),
        "ACTIVE": sum(1 for p in flat_plays if p["ground_truth_status"] == "ACTIVE"),
    }
    routing_counts = {
        "VOID": sum(1 for p in flat_plays if p["expected_symbolic_status"] == "VOID"),
        "ACTIVE": sum(1 for p in flat_plays if p["expected_symbolic_status"] == "ACTIVE"),
        "ABSTAIN_DEFER_TO_GROUNDED_NEURAL": sum(
            1
            for p in flat_plays
            if p["expected_symbolic_status"] == "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"
        ),
    }

    manifest: dict[str, Any] = {
        "schema": MANIFEST_SCHEMA,
        "suite_schema": SUITE_SCHEMA,
        "seed_base": seed_base,
        "suite_file": "experiments/compactrsi_mechanism_04/tasks/mech04_n1n2_suite.json",
        "n_independent_quad_roots": len(quads),
        "n_total_plays": len(flat_plays),
        "plays_per_quad": 4,
        "suite_regimes": list(SUITE_REGIMES),
        "regime_counts": regime_counts,
        "r3_trap_families": list(R3_TRAP_FAMILIES),
        "r3_trap_family_counts": r3_trap_counts,
        "styles": list(STYLES_ORDERED),
        "ground_truth_status_counts": gt_counts,
        "expected_symbolic_routing_counts": routing_counts,
        "blc17_sealed_reserve_evaluated": False,
        "blc17_sealed_reserve_overlap_count": disjointness["blc17_sealed_reserve_overlap_count"],
        "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
        "disjointness": disjointness,
        "quad_ids": [q["quad_id"] for q in quads],
        "mech04_n1n2_suite_sha256": suite_sha,
        "mech04_n1n2_suite_bytes": len(suite_bytes),
    }
    manifest["manifest_sha256"] = _sha256_json(manifest)

    mf_path = target_dir / "mech04_n1n2_suite_manifest.json"
    mf_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    mf_path.write_bytes(mf_bytes)
    return manifest


def load_mech04_n1n2_suite(path: Path | None = None) -> list[dict[str, Any]]:
    suite_path = path or (TASKS_DIR / "mech04_n1n2_suite.json")
    return json.loads(suite_path.read_text(encoding="utf-8"))


def main() -> int:
    manifest = write_mech04_n1n2_suite()
    print(
        json.dumps(
            {
                "n_quads": manifest["n_independent_quad_roots"],
                "n_plays": manifest["n_total_plays"],
                "regime_counts": manifest["regime_counts"],
                "r3_trap_family_counts": manifest["r3_trap_family_counts"],
                "ground_truth_status_counts": manifest["ground_truth_status_counts"],
                "expected_symbolic_routing_counts": manifest["expected_symbolic_routing_counts"],
                "blc17_sealed_reserve_evaluated": manifest["blc17_sealed_reserve_evaluated"],
                "blc17_sealed_reserve_overlap_count": manifest["blc17_sealed_reserve_overlap_count"],
                "blc17_sealed_manifest_sha256": manifest["blc17_sealed_manifest_sha256"],
                "blc17_sealed_manifest_verified_live": manifest["disjointness"][
                    "blc17_sealed_manifest_verified_live"
                ],
                "mech04_n1n2_suite_sha256": manifest["mech04_n1n2_suite_sha256"],
                "mech04_n1n2_suite_bytes": manifest["mech04_n1n2_suite_bytes"],
                "manifest_sha256": manifest["manifest_sha256"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
