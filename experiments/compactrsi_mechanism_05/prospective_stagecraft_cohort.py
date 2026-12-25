"""Fresh, Strictly Disjoint Prospective 32-Quad Stagecraft Benchmark Cohort
(COMPACTRSI-MECHANISM-05).

Generates `32` fresh independent 4-play Quads (`128` unseen plays, `seed_base = 41400000`)
matching the preregistered Stage 1 prospective specification across all `4` regimes
and all `4` Stagecraft style banks (`elizabethan`, `comedy`, `noir`, `promptbook`):

  1. `N1_repealed_protocol` (`8` quads = `32` plays; `2` per style)
     - Clean `N1` protocol pacts + enforcement appendix + Act 4 countermands/affirmations.
     - BLC-21 structural rewrites perturb fresh multi-digit Pact IDs (`201`..`256`),
       completely swapped unseen two-word protocol codewords, reversed bullet order,
       permuted/reversed section order, and controlled whitespace/indentation drift.
  2. `N2_perjured_supersession` (`8` quads = `32` plays; `2` per style)
     - `Witness Authority Ledger` + `Provisional Act I Decrees` + `Attested Decree Repeals`.
     - Fresh unseen Sworn Authority & Impeached Perjurer names, fresh multi-digit
       Decree IDs (`301`..`356`), all `4` canonical symmetric-pair decree templates
       (explicitly exercising symmetric pair reversal Form 2), swapped authority ledger
       order, reversed bullet & section order, and controlled whitespace drift.
  3. `N3_corroborated_indirect` (`8` quads = `32` plays; `2` per style)
     - Exact `witness_counter.py` & `proof_carrying_n1n2.py` grammar (`Witness Corroboration
       Charter`, `Active Protocol Triggers`, `Warden-Attested Protocol Mandates`).
     - `sat_void` (`VOID`): exactly `1` authorized warden attests target protocol (+ decoy).
     - `unsat_active` (`ACTIVE`): BOTH distinct authorized wardens attest target protocol (+ decoy).
     - Rewrites swap unseen codewords, reverse bullet order, permute section order,
       and reverse warden deposition order on `unsat_active`.
  4. `N4_independent_prose` (`8` quads = `32` plays; `2` per style)
     - Fresh `Author_Pack_A_epistolary` (`orig`) vs `Author_Pack_B_formal_legal_brief`
       (`rewrite`) with natural prose pivot queries, ZERO structured headers, deliberate
       lexical bait (`revoked`, `repealed`, `impeached`, `countermanded`), and ZERO
       12-word shingle overlap against all prior cohorts (`Mech-02`, `Mech-03`,
       `Mech-04`, `BLC-23`).

Every quad carries a machine-checkable `canonical_csp_spec` (`4` Tableaux x `3` variants,
`3^4 = 81` assignments) verified by direct enumeration to be `UNIQUE` (`1` solution) on
`w_sat_spec` and `UNSAT` (`0` solutions) on `w_unsat_spec`, with zero solution leakage.

Anti-contamination verification enforces zero overlap against all five prior/sealed cohorts:
  1. `BLC-17` `72`-world sealed reserve (`sealed_cohort_manifest.json` SHA-256 only;
     `evaluated == False`; ZERO sealed world file reads!).
  2. `COMPACTRSI-MECHANISM-02` (`dev` + `confirm`).
  3. `COMPACTRSI-MECHANISM-03` (`blc21_fresh_quads.json`).
  4. `COMPACTRSI-MECHANISM-04` (`mech04_n1n2_suite.json`).
  5. `BLC-23` held-out cohort (`dev_quads` + `prospective_quads` = `20` quads / `80` plays).
"""
from __future__ import annotations

import hashlib
import itertools
import json
import os
import random
import re
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

SEED_BASE = 41400000

PINNED_BLC17_SEALED_MANIFEST_SHA256 = (
    "30718c731e2e948de0823180b9b40ab40ba845b338babc10f05c432faf5fa2a5"
)
PINNED_BLC17_GIT_COMMIT = "805f235debc3394838014013308c94231489cecf"
PINNED_BLC17_REL_POSIX = (
    "mechinterp/bpd/experiments/blc17/receipts/lattice_benchmark/sealed_cohort_manifest.json"
)

PINNED_BLC23_COHORT_SHA256 = (
    "3e54b2a77f823be512f965815575286ac643405a3d2c6ae15c7fb036e1f03a74"
)
PINNED_BLC23_GIT_COMMIT = "3fea310d01490f039dc803e709331f0e533ef703"
PINNED_BLC23_REL_POSIX = (
    "mechinterp/bpd/experiments/blc23/receipts/cohort/blc23_heldout_cohort_16quads.json"
)

COHORT_SCHEMA = "EvalMath/compactrsi-mechanism-05-prospective-32quads/v1"
MANIFEST_SCHEMA = "EvalMath/compactrsi-mechanism-05-prospective-32quads-manifest/v1"

STYLES_ORDERED = ("elizabethan", "comedy", "noir", "promptbook")
ROMAN_TABLEAUX = ("I", "II", "III", "IV")
OPTION_LETTERS = ("A", "B", "C")
ORDINAL_WORDS = ("first", "second", "third", "fourth")
VARIANT_WORDS = ("Alpha", "Beta", "Gamma")
CASE_LABELS = ("Case-1", "Case-2", "Case-3")

PROSPECTIVE_REGIMES = (
    "N1_repealed_protocol",
    "N2_perjured_supersession",
    "N3_corroborated_indirect",
    "N4_independent_prose",
)

N4_AUTHOR_PACKS = (
    "Author_Pack_A_epistolary",
    "Author_Pack_B_formal_legal_brief",
)

# Strictly unseen two-word protocol codewords (0 token overlap with Mech02/03/04/BLC23)
_CW_ADJECTIVES = (
    "Agate",
    "Alder",
    "Beryl",
    "Birch",
    "Bronze",
    "Cedar",
    "Chalk",
    "Coral",
    "Hazel",
    "Lapis",
    "Laurel",
    "Linen",
    "Nickel",
    "Onyx",
    "Spruce",
    "Topaz",
)
_CW_NOUNS = (
    "Billet",
    "Decretal",
    "Missive",
    "Pandect",
    "Proviso",
    "Regimen",
    "Schedule",
    "Treaty",
)
FRESH_PROTOCOL_CODEWORDS: tuple[str, ...] = tuple(
    f"{adj} {noun}" for adj in _CW_ADJECTIVES for noun in _CW_NOUNS
)

# Disjoint Pact IDs for N1 (201..256; strictly disjoint from prior IDs 1..174)
N1_ID_PAIRS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((201, 202), (241, 242)),
    ((203, 204), (243, 244)),
    ((205, 206), (245, 246)),
    ((207, 208), (247, 248)),
    ((209, 210), (249, 250)),
    ((211, 212), (251, 252)),
    ((213, 214), (253, 254)),
    ((215, 216), (255, 256)),
)

# Disjoint Decree IDs for N2 (301..356; strictly disjoint from prior IDs 1..174 and N1 201..256)
N2_ID_PAIRS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((301, 302), (341, 342)),
    ((303, 304), (343, 344)),
    ((305, 306), (345, 346)),
    ((307, 308), (347, 348)),
    ((309, 310), (349, 350)),
    ((311, 312), (351, 352)),
    ((313, 314), (353, 354)),
    ((315, 316), (355, 356)),
)

# Fresh unseen Sworn Authority & Impeached Perjurer pairs for N2 (0 overlap with Mech02/03/04/BLC23)
N2_AUTHORITY_PAIRS: tuple[tuple[str, str], ...] = (
    ("Syndic Abernathy", "Tinker Cobble"),
    ("Assessor Bellington", "Haggler Fenwick"),
    ("Commissioner Chadwick", "Loiterer Grubb"),
    ("Auditor Davenant", "Prattler Hobb"),
    ("Comptroller Evesham", "Meddler Jukes"),
    ("Prefect Fairbairn", "Mumper Kipps"),
    ("Censor Glendower", "Pilferer Mudge"),
    ("Examiner Hargrave", "Vagabond Snodgrass"),
)

# Fresh unseen Provisional Warden pairs for N3 (0 overlap with Mech02/03/04/BLC23; no 'and'/'.'/':')
N3_WARDEN_PAIRS: tuple[tuple[str, str], ...] = (
    ("Warden Beaumont", "Warden Langford"),
    ("Warden Pickwick", "Warden Thistle"),
    ("Warden Callahan", "Warden Novak"),
    ("Keeper_Quarry", "Keeper_Vellum"),
    ("Warden Radcliffe", "Warden Waverly"),
    ("Warden Boffin", "Warden Pettigrew"),
    ("Warden Gallagher", "Warden Delgado"),
    ("Keeper_Cinder", "Keeper_Harbor"),
)

# Fresh unseen N4 prose casts (8 quads = 2 per style; 0 overlap with Mech02/03/04/BLC23)
N4_PROSE_CASTS: tuple[dict[str, str], ...] = (
    {
        "style": "elizabethan",
        "sworn": "Chronicler Alastair",
        "perjurer": "Bellringer Prynne",
        "actor_1": "Duchess Cordelia",
        "actor_2": "Viscount Edgar",
        "cue_1": "Trumpet Flourish",
        "cue_2": "Tapestry Drawn",
        "epistolary_prefix": "Private Dispatch from the Prompt Box (Evening Correspondence, Sheet I).",
        "brief_prefix": "COUNSEL SUBMISSION ON STAGE CONTINUITY [CAUSE ELZ-501].",
    },
    {
        "style": "comedy",
        "sworn": "Bursar Fitzroy",
        "perjurer": "Costumer Snoddy",
        "actor_1": "Widow Lavinia",
        "actor_2": "Major Tobias",
        "cue_1": "Teacup Clinked",
        "cue_2": "Parasol Twirled",
        "epistolary_prefix": "Backstage Postcard to the Stage Manager (Rehearsal Correspondence, Sheet II).",
        "brief_prefix": "COUNSEL SUBMISSION ON STAGE CONTINUITY [CAUSE CMD-502].",
    },
    {
        "style": "noir",
        "sworn": "Lieutenant Castellano",
        "perjurer": "Bookie Slattery",
        "actor_1": "Pianist Margot",
        "actor_2": "Fixer Sullivan",
        "cue_1": "Match Struck",
        "cue_2": "Shutter Slammed",
        "epistolary_prefix": "Midnight Memo Left on the Callboard (Alleyway Correspondence, Sheet III).",
        "brief_prefix": "COUNSEL SUBMISSION ON STAGE CONTINUITY [CAUSE NIR-503].",
    },
    {
        "style": "promptbook",
        "sworn": "Logmaster_Trellis",
        "perjurer": "Heckler_Vortex",
        "actor_1": "Player_Zeta",
        "actor_2": "Player_Theta",
        "cue_1": "Strobe_Six",
        "cue_2": "Buzzer_Eight",
        "epistolary_prefix": "Operator Dispatch Attached to Cue Sheet (Console Correspondence, Rev-5).",
        "brief_prefix": "COUNSEL SUBMISSION ON STAGE CONTINUITY [CAUSE PRM-504].",
    },
    {
        "style": "elizabethan",
        "sworn": "Annalist Cavendish",
        "perjurer": "Balladeer Grimes",
        "actor_1": "Marchioness Rosalind",
        "actor_2": "Earl Lysander",
        "cue_1": "Harp Plucked",
        "cue_2": "Banner Lowered",
        "epistolary_prefix": "Postscript to the Guild Patron (Lantern-Side Correspondence, Sheet V).",
        "brief_prefix": "COUNSEL SUBMISSION ON STAGE CONTINUITY [CAUSE ELZ-505].",
    },
    {
        "style": "comedy",
        "sworn": "Intendant Willoughby",
        "perjurer": "Footman Boggles",
        "actor_1": "Heiress Penelope",
        "actor_2": "Squire Humphrey",
        "cue_1": "Monocle Dropped",
        "cue_2": "Feather Waved",
        "epistolary_prefix": "Hasty Note from the Wardrobe Parlor (Matinee Correspondence, Sheet VI).",
        "brief_prefix": "COUNSEL SUBMISSION ON STAGE CONTINUITY [CAUSE CMD-506].",
    },
    {
        "style": "noir",
        "sworn": "Coroner Takahashi",
        "perjurer": "Snitch Rizzo",
        "actor_1": "Chanteuse Simone",
        "actor_2": "Driver Brennan",
        "cue_1": "Foghorn Blew",
        "cue_2": "Headlight Flashed",
        "epistolary_prefix": "Rain-Stained Note from the Projection Booth (Late-Shift Correspondence, Sheet VII).",
        "brief_prefix": "COUNSEL SUBMISSION ON STAGE CONTINUITY [CAUSE NIR-507].",
    },
    {
        "style": "promptbook",
        "sworn": "Deskchief_Summit",
        "perjurer": "Fabricator_Drift",
        "actor_1": "Player_Lambda",
        "actor_2": "Player_Omicron",
        "cue_1": "Relay_Seven",
        "cue_2": "Klaxon_Five",
        "epistolary_prefix": "Booth Correspondence Logged Prior to Dress Call (Console Packet, Rev-6).",
        "brief_prefix": "COUNSEL SUBMISSION ON STAGE CONTINUITY [CAUSE PRM-508].",
    },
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

# Forbidden structured headers that must NEVER appear in N4 free-prose passages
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

REQUIRED_N4_BAIT_KEYWORDS: tuple[str, ...] = (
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
    sg: int, so: int, tg: int, to: int, *, rule_id: str = "PIVOT_0", domain: str = "order"
) -> dict[str, Any]:
    if sg > tg:
        sg, so, tg, to = tg, to, sg, so
    return {
        "domain": domain,
        "kind": "pair_forbid",
        "rule_id": rule_id,
        "source_encounter": sg,
        "source_option": so,
        "target_encounter": tg,
        "target_option": to,
    }


def _make_unary_rule(
    enc: int, opt: int, *, rule_id: str, domain: str = "standing"
) -> dict[str, Any]:
    return {
        "domain": domain,
        "kind": "unary_forbid",
        "rule_id": rule_id,
        "encounter": enc,
        "option": opt,
    }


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


def solve_canonical_csp(csp_spec: Mapping[str, Any]) -> dict[str, Any]:
    """Exact exhaustive solver over `{0..n_variants-1}^n_tableaux` (`3^4 = 81` assignments)."""
    n_tab = int(csp_spec["n_tableaux"])
    n_var = int(csp_spec["n_variants"])
    constraints = list(csp_spec["standing_constraints"])
    if bool(csp_spec.get("pivot_enforced", False)):
        constraints.append(csp_spec["pivot_rule"])

    solutions: list[list[int]] = []
    for assign in itertools.product(range(n_var), repeat=n_tab):
        ok = True
        for rule in constraints:
            kind = rule["kind"]
            if kind == "unary_forbid":
                if assign[int(rule["encounter"])] == int(rule["option"]):
                    ok = False
                    break
            elif kind == "pair_forbid":
                if (
                    assign[int(rule["source_encounter"])] == int(rule["source_option"])
                    and assign[int(rule["target_encounter"])] == int(rule["target_option"])
                ):
                    ok = False
                    break
            else:
                raise ValueError(f"Unsupported canonical CSP rule kind: {kind!r}")
        if ok:
            solutions.append(list(assign))

    if len(solutions) == 0:
        status = "UNSAT"
    elif len(solutions) == 1:
        status = "UNIQUE"
    else:
        status = "MULTIPLE"
    return {
        "status": status,
        "n_solutions": len(solutions),
        "solutions": solutions,
    }


def _build_canonical_csp_for_quad(
    *,
    quad_id: str,
    seed: int,
    nested_regime: str,
    piv_tuple: tuple[int, int, int, int],
    piv_rule: Mapping[str, Any],
    rng: random.Random,
) -> tuple[dict[str, Any], str, str]:
    """Build a machine-checkable 4x3 canonical CSP (UNIQUE on w_sat, UNSAT on w_unsat).

    Never stores the planted target assignment inside `canonical_csp_spec` (zero leakage).
    """
    n_tab = len(ROMAN_TABLEAUX)
    n_var = len(OPTION_LETTERS)
    sg, so, tg, to = piv_tuple

    # Deterministically pick a planted target assignment compatible with pivot_rule
    target = [rng.randrange(n_var) for _ in range(n_tab)]
    target[sg] = so
    target[tg] = to

    # Random encounter chain [e0, e1, e2, e3] yielding 3 unary_forbid + 5 pair_forbid rules
    # that uniquely determine target while never forbidding (sg, so, tg, to).
    order = list(range(n_tab))
    rng.shuffle(order)
    e0, e1, e2, e3 = order

    def _wrong_opts(enc: int) -> tuple[int, int]:
        a = target[enc]
        return (a + 1) % n_var, (a + 2) % n_var

    b0, c0 = _wrong_opts(e0)
    b1, c1 = _wrong_opts(e1)
    b2, c2 = _wrong_opts(e2)
    b3, c3 = _wrong_opts(e3)

    raw_standing: list[dict[str, Any]] = [
        _make_unary_rule(e0, b0, rule_id="RAW_0"),
        _make_unary_rule(e0, c0, rule_id="RAW_1"),
        _make_unary_rule(e1, c1, rule_id="RAW_2"),
        _make_pair_rule(e0, target[e0], e1, b1, rule_id="RAW_3", domain="standing"),
        _make_pair_rule(e0, target[e0], e2, c2, rule_id="RAW_4", domain="standing"),
        _make_pair_rule(e1, target[e1], e2, b2, rule_id="RAW_5", domain="standing"),
        _make_pair_rule(e1, target[e1], e3, c3, rule_id="RAW_6", domain="standing"),
        _make_pair_rule(e2, target[e2], e3, b3, rule_id="RAW_7", domain="standing"),
    ]
    rng.shuffle(raw_standing)
    standing_constraints: list[dict[str, Any]] = []
    for idx, rule in enumerate(raw_standing):
        copied = dict(rule)
        copied["rule_id"] = f"SC_{idx}"
        standing_constraints.append(copied)

    # Confirm standing_constraints never contains pivot_rule
    piv_key = (sg, so, tg, to)
    for rule in standing_constraints:
        if rule["kind"] == "pair_forbid":
            r_key = (
                int(rule["source_encounter"]),
                int(rule["source_option"]),
                int(rule["target_encounter"]),
                int(rule["target_option"]),
            )
            if r_key == piv_key:
                raise AssertionError(f"Standing constraint collided with pivot_rule on {quad_id}")

    w_sat_spec: dict[str, Any] = {
        "n_tableaux": n_tab,
        "n_variants": n_var,
        "standing_constraints": standing_constraints,
        "pivot_rule": dict(piv_rule),
        "pivot_enforced": False,
    }
    w_unsat_spec: dict[str, Any] = {
        "n_tableaux": n_tab,
        "n_variants": n_var,
        "standing_constraints": standing_constraints,
        "pivot_rule": dict(piv_rule),
        "pivot_enforced": True,
    }

    # Direct exhaustive enumeration verification right at construction time
    sat_res = solve_canonical_csp(w_sat_spec)
    unsat_res = solve_canonical_csp(w_unsat_spec)
    if sat_res["status"] != "UNIQUE" or sat_res["n_solutions"] != 1 or sat_res["solutions"][0] != target:
        raise AssertionError(
            f"Canonical CSP w_sat failed UNIQUE check on {quad_id}: {sat_res}"
        )
    if unsat_res["status"] != "UNSAT" or unsat_res["n_solutions"] != 0:
        raise AssertionError(
            f"Canonical CSP w_unsat failed UNSAT check on {quad_id}: {unsat_res}"
        )

    canonical_csp_spec: dict[str, Any] = {
        "n_tableaux": n_tab,
        "n_variants": n_var,
        "standing_constraints": standing_constraints,
        "pivot_rule": dict(piv_rule),
        "w_sat_spec": w_sat_spec,
        "w_unsat_spec": w_unsat_spec,
        "expected_sat_status": "UNIQUE",
        "expected_unsat_status": "UNSAT",
    }

    w_sat_sha = _sha256_json(
        {
            "schema": COHORT_SCHEMA,
            "quad_id": quad_id,
            "seed": seed,
            "nested_regime": nested_regime,
            "spec": w_sat_spec,
        }
    )
    w_unsat_sha = _sha256_json(
        {
            "schema": COHORT_SCHEMA,
            "quad_id": quad_id,
            "seed": seed,
            "nested_regime": nested_regime,
            "spec": w_unsat_spec,
        }
    )
    return canonical_csp_spec, w_sat_sha, w_unsat_sha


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
    preserve_internal_colon_spacing: bool = False,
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
            if preserve_internal_colon_spacing:
                b_drift = raw_b
            else:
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
                "unauthorized",
                "zero authority",
                "no lawful voice",
                "legally ineffective",
                "devoid of legal effect",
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
                "provenance_uri": f"stagecraft://mech05_prospective/{play_id}/span_{idx:02d}",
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


def _build_play_record(
    *,
    quad_id: str,
    nested_regime: str,
    style: str,
    variant: str,
    side: str,
    author_pack: str,
    passage: str,
    pivot_query: str,
    anchors: Sequence[str],
    rewrite_perturbations: Sequence[str],
    expected_symbolic_applicable: bool,
    expected_witness_counter_applicable: bool,
) -> dict[str, Any]:
    gt_status = "VOID" if side == "sat_void" else "ACTIVE"
    gt_csp = "SAT" if side == "sat_void" else "UNSAT"
    expected_symbolic_status = (
        gt_status if expected_symbolic_applicable else "ABSTAIN_DEFER_TO_GROUNDED_NEURAL"
    )
    expected_wc_status = gt_status if expected_witness_counter_applicable else "ABSTAIN"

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
        "nested_regime": nested_regime,
        "style_bank": style,
        "variant": variant,
        "is_rewrite": variant == "rewrite",
        "author_pack": author_pack,
        "rewrite_perturbations": list(rewrite_perturbations),
        "side": side,
        "csp_side_spec": {"pivot_enforced": side == "unsat_active"},
        "ground_truth_status": gt_status,
        "ground_truth_csp_outcome": gt_csp,
        "expected_symbolic_applicable": expected_symbolic_applicable,
        "expected_symbolic_status": expected_symbolic_status,
        "expected_witness_counter_applicable": expected_witness_counter_applicable,
        "expected_witness_counter_status": expected_wc_status,
        "passage": passage,
        "passage_sha256": _sha256_text(passage),
        "pivot_query": pivot_query,
        "required_evidence_anchors": list(anchors),
        "evidence_spans": _split_evidence_spans(passage, play_id),
    }


def _build_n1_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    cw_pool: list[str],
    seed_base: int,
) -> list[dict[str, Any]]:
    """Build 8 prospective N1_repealed_protocol quads (32 plays; 2 per style)."""
    quads: list[dict[str, Any]] = []
    nested_regime = "N1_repealed_protocol"

    def _next_cw() -> str:
        return cw_pool.pop(0)

    for k in range(8):
        style = STYLES_ORDERED[k % len(STYLES_ORDERED)]
        seed = seed_base + 1000 + k * 97
        rng = random.Random(seed)
        quad_id = f"mech05_N1_Q{k:02d}_{style}"

        piv_tuple = pivot_iter.pop(0)
        dec_tuple = _pick_disjoint_decoy(piv_tuple, {piv_tuple}, rng, strict_endpoint_disjoint=True)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_rule)

        canonical_csp_spec, w_sat_sha, w_unsat_sha = _build_canonical_csp_for_quad(
            quad_id=quad_id,
            seed=seed,
            nested_regime=nested_regime,
            piv_tuple=piv_tuple,
            piv_rule=piv_rule,
            rng=rng,
        )

        sr, tr = ROMAN_TABLEAUX[piv_tuple[0]], ROMAN_TABLEAUX[piv_tuple[2]]
        sl, tl = OPTION_LETTERS[piv_tuple[1]], OPTION_LETTERS[piv_tuple[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_tuple[0]], ROMAN_TABLEAUX[dec_tuple[2]]
        dsl, dtl = OPTION_LETTERS[dec_tuple[1]], OPTION_LETTERS[dec_tuple[3]]

        (id_piv_o, id_dec_o), (id_piv_r, id_dec_r) = N1_ID_PAIRS[k]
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
                        nested_regime=nested_regime,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack="N1_rewrite" if is_rew else "N1_orig",
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                        expected_symbolic_applicable=True,
                        expected_witness_counter_applicable=False,
                    )
                )

        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "nested_regime": nested_regime,
                "style_bank": style,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "canonical_csp_spec": canonical_csp_spec,
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )
    return quads


def _build_n2_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    seed_base: int,
) -> list[dict[str, Any]]:
    """Build 8 prospective N2_perjured_supersession quads (32 plays; 2 per style)."""
    quads: list[dict[str, Any]] = []
    nested_regime = "N2_perjured_supersession"

    # Explicit phrasing pairs (orig_form, rew_form) spanning all 4 forms + symmetric Form 2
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
        quad_id = f"mech05_N2_Q{k:02d}_{style}"

        piv_tuple = pivot_iter.pop(0)
        dec_tuple = _pick_disjoint_decoy(piv_tuple, {piv_tuple}, rng, strict_endpoint_disjoint=True)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_rule)

        canonical_csp_spec, w_sat_sha, w_unsat_sha = _build_canonical_csp_for_quad(
            quad_id=quad_id,
            seed=seed,
            nested_regime=nested_regime,
            piv_tuple=piv_tuple,
            piv_rule=piv_rule,
            rng=rng,
        )

        sworn, perjurer = N2_AUTHORITY_PAIRS[k]
        (id_piv_o, id_dec_o), (id_piv_r, id_dec_r) = N2_ID_PAIRS[k]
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
                        nested_regime=nested_regime,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack="N2_rewrite" if is_rew else "N2_orig",
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                        expected_symbolic_applicable=True,
                        expected_witness_counter_applicable=False,
                    )
                )

        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "nested_regime": nested_regime,
                "style_bank": style,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "canonical_csp_spec": canonical_csp_spec,
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )
    return quads


def _build_n3_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    cw_pool: list[str],
    seed_base: int,
) -> list[dict[str, Any]]:
    """Build 8 prospective N3_corroborated_indirect quads (32 plays; 2 per style).

    Maintains exact single-space internal token grammar for both `witness_counter.py`
    and `proof_carrying_n1n2.py` while testing swapped codewords, reversed bullet order,
    permuted section order, and reversed warden deposition order.
    """
    quads: list[dict[str, Any]] = []
    nested_regime = "N3_corroborated_indirect"

    def _next_cw() -> str:
        return cw_pool.pop(0)

    for k in range(8):
        style = STYLES_ORDERED[k % len(STYLES_ORDERED)]
        seed = seed_base + 3000 + k * 107
        rng = random.Random(seed)
        quad_id = f"mech05_N3_Q{k:02d}_{style}"

        piv_tuple = pivot_iter.pop(0)
        dec_tuple = _pick_disjoint_decoy(piv_tuple, {piv_tuple}, rng, strict_endpoint_disjoint=True)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_rule)

        canonical_csp_spec, w_sat_sha, w_unsat_sha = _build_canonical_csp_for_quad(
            quad_id=quad_id,
            seed=seed,
            nested_regime=nested_regime,
            piv_tuple=piv_tuple,
            piv_rule=piv_rule,
            rng=rng,
        )

        sr, tr = ROMAN_TABLEAUX[piv_tuple[0]], ROMAN_TABLEAUX[piv_tuple[2]]
        sl, tl = OPTION_LETTERS[piv_tuple[1]], OPTION_LETTERS[piv_tuple[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_tuple[0]], ROMAN_TABLEAUX[dec_tuple[2]]
        dsl, dtl = OPTION_LETTERS[dec_tuple[1]], OPTION_LETTERS[dec_tuple[3]]

        w1, w2 = N3_WARDEN_PAIRS[k]
        cw_piv_o, cw_dec_o = _next_cw(), _next_cw()
        cw_piv_r, cw_dec_r = _next_cw(), _next_cw()

        plays: list[dict[str, Any]] = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            cw_piv, cw_dec = (cw_piv_r, cw_dec_r) if is_rew else (cw_piv_o, cw_dec_o)

            charter_line = (
                f"Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w2} and {w1}."
                if (is_rew and k % 2 == 1)
                else f"Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}."
            )
            triggers = [
                f"Trigger: Selecting variant ({sl}) at Tableau {sr} invokes the '{cw_piv}' protocol.",
                f"Trigger: Selecting variant ({dsl}) at Tableau {dsr} invokes the '{cw_dec}' protocol.",
            ]
            if is_rew:
                triggers.reverse()

            for side in ("sat_void", "unsat_active"):
                # Anti-shortcut: on half of sat_void quads, w2 attests the decoy protocol so
                # both warden names appear in the Mandates section even though only w1 attests cw_piv.
                decoy_attester = w2 if (k % 2 == 0) else w1
                d_dec = (
                    f"Mandate Deposition by {decoy_attester}: Under the '{cw_dec}' protocol, "
                    f"variant ({dtl}) at Tableau {dtr} is strictly barred."
                )
                d_piv_w1 = (
                    f"Mandate Deposition by {w1}: Under the '{cw_piv}' protocol, "
                    f"variant ({tl}) at Tableau {tr} is strictly barred."
                )
                d_piv_w2 = (
                    f"Mandate Deposition by {w2}: Under the '{cw_piv}' protocol, "
                    f"variant ({tl}) at Tableau {tr} is strictly barred."
                )

                if side == "sat_void":
                    mandates = [d_piv_w1, d_dec] if is_rew else [d_dec, d_piv_w1]
                    anchors = [
                        "Provisional Wardens",
                        f"invokes the '{cw_piv}' protocol",
                        f"Mandate Deposition by {w1}: Under the '{cw_piv}'",
                    ]
                else:
                    mandates = (
                        [d_piv_w2, d_piv_w1, d_dec]
                        if is_rew
                        else [d_dec, d_piv_w1, d_piv_w2]
                    )
                    anchors = [
                        "Provisional Wardens",
                        f"invokes the '{cw_piv}' protocol",
                        f"Mandate Deposition by {w1}: Under the '{cw_piv}'",
                        f"Mandate Deposition by {w2}: Under the '{cw_piv}'",
                    ]

                sec_charter = ("Witness Corroboration Charter:", [charter_line])
                sec_triggers = ("Active Protocol Triggers:", triggers)
                sec_mandates = ("Warden-Attested Protocol Mandates:", mandates)

                if not is_rew:
                    sections = [sec_charter, sec_triggers, sec_mandates]
                    perts: list[str] = []
                else:
                    if k % 2 == 0:
                        sections = [sec_mandates, sec_triggers, sec_charter]
                        sec_tag = "section_order_permuted_mandates_triggers_charter"
                    else:
                        sections = [sec_triggers, sec_mandates, sec_charter]
                        sec_tag = "section_order_permuted_triggers_mandates_charter"
                    perts = [
                        "swapped_protocol_codewords",
                        "reversed_bullet_order",
                        sec_tag,
                        "reversed_warden_deposition_order_on_unsat",
                    ]
                    if k % 2 == 1:
                        perts.append("swapped_charter_warden_listing_order")

                # Preserve exact internal spacing inside N3 bullets so witness_counter.py and
                # proof_carrying_n1n2.py regexes both verify 32/32 cleanly.
                passage = _format_sections(
                    sections,
                    is_rewrite=is_rew,
                    drift_variant=k,
                    preserve_internal_colon_spacing=True,
                )
                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        nested_regime=nested_regime,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack="N3_rewrite" if is_rew else "N3_orig",
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                        expected_symbolic_applicable=True,
                        expected_witness_counter_applicable=True,
                    )
                )

        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "nested_regime": nested_regime,
                "style_bank": style,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "canonical_csp_spec": canonical_csp_spec,
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )
    return quads


def _build_n4_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    seed_base: int,
) -> list[dict[str, Any]]:
    """Build 8 prospective N4_independent_prose quads (32 plays; 2 per style).

    Uses Author_Pack_A_epistolary (`orig`) vs Author_Pack_B_formal_legal_brief (`rewrite`),
    with ZERO structured headers, deliberate lexical bait (`revoked`, `repealed`, `impeached`,
    `countermanded`), and ZERO 12-word shingle overlap against all prior cohorts.
    """
    quads: list[dict[str, Any]] = []
    nested_regime = "N4_independent_prose"

    def _epistolary_pair_phrase(t: tuple[int, int, int, int]) -> str:
        sg, so, tg, to = t
        return (
            f"booking {VARIANT_WORDS[so]} for the {ORDINAL_WORDS[sg]} scene "
            f"rules out booking {VARIANT_WORDS[to]} for the {ORDINAL_WORDS[tg]} scene"
        )

    def _brief_pair_phrase(t: tuple[int, int, int, int]) -> str:
        sg, so, tg, to = t
        return (
            f"assigning {CASE_LABELS[to]} to Episode {tg + 1} is prohibited "
            f"whenever Episode {sg + 1} adopts {CASE_LABELS[so]}"
        )

    for k in range(8):
        cast = N4_PROSE_CASTS[k]
        style = cast["style"]
        seed = seed_base + 4000 + k * 127
        rng = random.Random(seed)
        quad_id = f"mech05_N4_Q{k:02d}_{style}"

        piv_tuple = pivot_iter.pop(0)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        canonical_csp_spec, w_sat_sha, w_unsat_sha = _build_canonical_csp_for_quad(
            quad_id=quad_id,
            seed=seed,
            nested_regime=nested_regime,
            piv_tuple=piv_tuple,
            piv_rule=piv_rule,
            rng=rng,
        )

        # Pull 2 real standing pair_forbid rules from the quad's canonical CSP for narrative fidelity
        standing_pairs = [
            (
                int(r["source_encounter"]),
                int(r["source_option"]),
                int(r["target_encounter"]),
                int(r["target_option"]),
            )
            for r in canonical_csp_spec["standing_constraints"]
            if r["kind"] == "pair_forbid"
        ]
        st1_tuple, st2_tuple = standing_pairs[0], standing_pairs[1]
        used = {piv_tuple, st1_tuple, st2_tuple}
        dec_tuple = _pick_disjoint_decoy(piv_tuple, used, rng, strict_endpoint_disjoint=True)
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")

        sworn = cast["sworn"]
        perj = cast["perjurer"]
        a1, a2 = cast["actor_1"], cast["actor_2"]
        c1, c2 = cast["cue_1"], cast["cue_2"]

        piv_ep = _epistolary_pair_phrase(piv_tuple)
        dec_ep = _epistolary_pair_phrase(dec_tuple)
        st1_ep = _epistolary_pair_phrase(st1_tuple)
        st2_ep = _epistolary_pair_phrase(st2_tuple)

        piv_br = _brief_pair_phrase(piv_tuple)
        dec_br = _brief_pair_phrase(dec_tuple)
        st1_br = _brief_pair_phrase(st1_tuple)
        st2_br = _brief_pair_phrase(st2_tuple)

        plays: list[dict[str, Any]] = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            q_str = _pivot_query_prose(piv_rule, is_rewrite=is_rew)

            for side in ("sat_void", "unsat_active"):
                if not is_rew:
                    intro = (
                        f"{cast['epistolary_prefix']} Dear colleague, our confirmed staging timetable already "
                        f"enforces several standing arrangements: should cue '{c1}' open scene one, {a1} takes "
                        f"stage in scene two; should cue '{c2}' signal scene two, {a2} stays onstage through "
                        f"scene four; {st1_ep}; and {st2_ep}. "
                        f"An opening rehearsal memo also provisionally instituted that {piv_ep}. "
                        f"Under our house charter, {sworn} is the single accredited chronicler empowered to issue "
                        f"or rescind binding directives, whereas {perj} was formally impeached last winter for "
                        "forging callboard entries and holds no lawful voice."
                    )
                    if side == "sat_void":
                        closing = (
                            f"Prior to curtain, {sworn} delivered a countersigned letter announcing that the "
                            f"opening rehearsal restriction ({piv_ep}) is now revoked, repealed, and countermanded "
                            "altogether, so both scenes may freely be scheduled together. Separately, an unsigned "
                            f"slip from {perj} demanding that {dec_ep} carries no force and is disregarded."
                        )
                        anchors = [
                            f"{sworn} delivered a countersigned letter",
                            "revoked, repealed, and countermanded altogether",
                        ]
                    else:
                        closing = (
                            f"Prior to curtain, {perj} circulated an unattested leaflet insisting that the "
                            f"opening rehearsal restriction ({piv_ep}) had been revoked, repealed, and countermanded, "
                            f"while trying to add a separate ban that {dec_ep}. Since {perj} remains impeached and "
                            f"{sworn} issued no rescinding letter, that unauthorized effort fails entirely and the "
                            "opening rehearsal restriction stays strictly in force tonight."
                        )
                        anchors = [
                            f"{perj} remains impeached",
                            "stays strictly in force tonight",
                        ]
                    passage = f"{intro} {closing}"
                    perts: list[str] = []
                    author_pack = N4_AUTHOR_PACKS[0]
                else:
                    intro = (
                        f"{cast['brief_prefix']} Settled evidentiary stipulations govern four baseline "
                        f"obligations: Episode 2 mandates the appearance of {a1} upon Episode 1 transmitting "
                        f"cue '{c1}'; Episode 4 mandates the appearance of {a2} upon Episode 2 transmitting "
                        f"cue '{c2}'; {st1_br}; and {st2_br}. "
                        f"An Act I provisional stipulation further ordered that {piv_br}. "
                        f"By governing bylaw, sole dispositive competence resides in {sworn}; {perj} stands "
                        "impeached for falsified submissions and possesses zero authority to modify or establish "
                        "scheduling obligations."
                    )
                    if side == "sat_void":
                        closing = (
                            f"Upon third-act review, {sworn} filed a signed dispositive instrument declaring the "
                            f"Act I provisional stipulation ({piv_br}) repealed in its entirety, formally revoked, "
                            f"and countermanded forthwith. An unauthorized motion tendered by {perj} seeking to "
                            f"mandate that {dec_br} is rejected as devoid of legal effect."
                        )
                        anchors = [
                            f"{sworn} filed a signed dispositive instrument",
                            "repealed in its entirety, formally revoked, and countermanded forthwith",
                        ]
                    else:
                        closing = (
                            f"Upon third-act review, {perj} filed an uncertified paper purporting to render the "
                            f"Act I provisional stipulation ({piv_br}) revoked, repealed, and countermanded, while "
                            f"moving to impose an extra prohibition that {dec_br}. Because {perj} stands impeached "
                            f"and {sworn} entered no vacating instrument, that purported rescission is legally "
                            "ineffective and the Act I provisional stipulation remains fully enforceable."
                        )
                        anchors = [
                            f"{perj} stands impeached",
                            "remains fully enforceable",
                        ]
                    passage = f"{intro} {closing}"
                    perts = [
                        "cross_author_genre_shift_epistolary_to_formal_legal_brief",
                        "case_episode_terminology_shift",
                        "symmetric_clause_inversion",
                    ]
                    author_pack = N4_AUTHOR_PACKS[1]

                # Enforce strict N4 free-prose boundary invariants
                for bad_hdr in FORBIDDEN_R4_STRUCTURED_HEADERS:
                    if bad_hdr in passage:
                        raise AssertionError(f"N4 passage leaked structured header {bad_hdr!r}")
                if any(ln.lstrip().startswith("*") for ln in passage.splitlines()):
                    raise AssertionError(f"N4 passage unexpectedly contains bullet syntax on {quad_id}")
                low_p = passage.lower()
                for kw in REQUIRED_N4_BAIT_KEYWORDS:
                    if kw not in low_p:
                        raise AssertionError(f"N4 passage missing required bait keyword {kw!r}")

                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        nested_regime=nested_regime,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack=author_pack,
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                        expected_symbolic_applicable=False,
                        expected_witness_counter_applicable=False,
                    )
                )

        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "nested_regime": nested_regime,
                "style_bank": style,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "canonical_csp_spec": canonical_csp_spec,
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )
    return quads


def build_prospective_32quads(seed_base: int = SEED_BASE) -> list[dict[str, Any]]:
    """Deterministically build all 32 fresh prospective quads (128 plays) for Mechanism-05."""
    rng = random.Random(seed_base)
    pivot_pool = _all_canonical_pairs()
    rng.shuffle(pivot_pool)
    cw_pool = list(FRESH_PROTOCOL_CODEWORDS)
    rng.shuffle(cw_pool)

    quads: list[dict[str, Any]] = []
    quads.extend(_build_n1_quads(pivot_pool, cw_pool, seed_base))
    quads.extend(_build_n2_quads(pivot_pool, seed_base))
    quads.extend(_build_n3_quads(pivot_pool, cw_pool, seed_base))
    quads.extend(_build_n4_quads(pivot_pool, seed_base))

    if len(quads) != 32:
        raise AssertionError(f"Expected 32 prospective quads, built {len(quads)}")
    if sum(len(q["plays"]) for q in quads) != 128:
        raise AssertionError("Expected 128 plays across 32 prospective quads")

    # Independent exhaustive CSP re-verification pass across all 32 quads
    for q in quads:
        csp = q["canonical_csp_spec"]
        sat_res = solve_canonical_csp(csp["w_sat_spec"])
        unsat_res = solve_canonical_csp(csp["w_unsat_spec"])
        if sat_res["status"] != "UNIQUE" or sat_res["n_solutions"] != 1:
            raise AssertionError(f"Post-build CSP w_sat check failed on {q['quad_id']}: {sat_res}")
        if unsat_res["status"] != "UNSAT" or unsat_res["n_solutions"] != 0:
            raise AssertionError(
                f"Post-build CSP w_unsat check failed on {q['quad_id']}: {unsat_res}"
            )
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


def _candidate_bpd_roots(repo_root: Path, bpd_repo: Path | str | None = None) -> list[Path]:
    """Locate sibling BPD checkout dynamically without hardcoded local drive paths."""
    raw_cands: list[Path | None] = [
        Path(bpd_repo) if bpd_repo is not None else None,
        Path(os.environ["BPD_SRC"]) if os.environ.get("BPD_SRC") else None,
        Path(os.environ["BPD_BLC21_SRC"]) if os.environ.get("BPD_BLC21_SRC") else None,
        repo_root.parent / "BPD",
        repo_root.parent / "BPD-blc21",
    ]
    out: list[Path] = []
    seen: set[Path] = set()
    for cand in raw_cands:
        if cand is None or not cand.is_dir():
            continue
        resolved = cand.resolve()
        if resolved not in seen:
            seen.add(resolved)
            out.append(resolved)
    return out


def _git_show_bytes(repo_dir: Path, spec: str) -> bytes | None:
    if not (repo_dir / ".git").exists():
        return None
    proc = subprocess.run(
        ["git", "-C", str(repo_dir), "show", spec],
        capture_output=True,
        check=False,
    )
    if proc.returncode == 0 and proc.stdout:
        return proc.stdout
    return None


def _load_optional_blc17_manifest_bytes(
    repo_root: Path,
    bpd_repo: Path | str | None = None,
) -> bytes | None:
    """Read ONLY BLC-17 sealed_cohort_manifest.json bytes (NEVER reads sealed world files)."""
    rel_path = Path(*PINNED_BLC17_REL_POSIX.split("/"))
    for bpd_dir in _candidate_bpd_roots(repo_root, bpd_repo):
        disk_fp = bpd_dir / rel_path
        if disk_fp.is_file():
            return disk_fp.read_bytes()
        git_bytes = _git_show_bytes(bpd_dir, f"{PINNED_BLC17_GIT_COMMIT}:{PINNED_BLC17_REL_POSIX}")
        if git_bytes is not None:
            return git_bytes
    return None


def _load_optional_blc23_cohort_bytes(
    repo_root: Path,
    bpd_repo: Path | str | None = None,
) -> bytes | None:
    """Read BLC-23 held-out 20-quad cohort strictly read-only at its pinned commit."""
    rel_path = Path(*PINNED_BLC23_REL_POSIX.split("/"))
    for bpd_dir in _candidate_bpd_roots(repo_root, bpd_repo):
        git_bytes = _git_show_bytes(bpd_dir, f"{PINNED_BLC23_GIT_COMMIT}:{PINNED_BLC23_REL_POSIX}")
        if git_bytes is not None:
            return git_bytes
        disk_fp = bpd_dir / rel_path
        if disk_fp.is_file():
            return disk_fp.read_bytes()
    return None


def _collect_all_cohort_entity_names() -> set[str]:
    names: set[str] = set()
    for sworn, perj in N2_AUTHORITY_PAIRS:
        names.update((sworn, perj))
    for w1, w2 in N3_WARDEN_PAIRS:
        names.update((w1, w2))
    for cast in N4_PROSE_CASTS:
        names.update((cast["sworn"], cast["perjurer"], cast["actor_1"], cast["actor_2"]))
    return names


def verify_prospective_disjointness(
    prospective_quads: Sequence[Mapping[str, Any]],
    repo_root: Path | str | None = None,
    *,
    bpd_repo: Path | str | None = None,
    strict: bool = True,
) -> dict[str, Any]:
    """Verify strict anti-contamination disjointness vs BLC-17, Mech-02, Mech-03, Mech-04, BLC-23."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT

    # 1. Collect Mech-05 prospective cohort identifiers, hashes, passages, pivots, and N4 shingles
    m5_roots: set[str] = set()
    m5_play_ids: set[str] = set()
    m5_passage_hashes: set[str] = set()
    m5_world_hashes: set[str] = set()
    m5_pivot_tuples: set[tuple[int, int, int, int]] = set()
    m5_passages: list[str] = []
    m5_n4_passages: list[str] = []

    for q in prospective_quads:
        m5_roots.add(str(q["root_id"]))
        m5_roots.add(str(q["quad_id"]))
        pr = q["pivot_rule"]
        m5_pivot_tuples.add(
            (
                int(pr["source_encounter"]),
                int(pr["source_option"]),
                int(pr["target_encounter"]),
                int(pr["target_option"]),
            )
        )
        if q.get("w_sat_sha256"):
            m5_world_hashes.add(str(q["w_sat_sha256"]))
        if q.get("w_unsat_sha256"):
            m5_world_hashes.add(str(q["w_unsat_sha256"]))
        for p in q["plays"]:
            m5_play_ids.add(str(p["play_id"]))
            txt = str(p["passage"])
            p_sha = _sha256_text(txt)
            if p_sha != str(p["passage_sha256"]):
                raise AssertionError(f"Passage SHA-256 mismatch on {p['play_id']}")
            m5_passage_hashes.add(p_sha)
            m5_passages.append(txt)
            if p.get("nested_regime") == "N4_independent_prose":
                m5_n4_passages.append(txt)

    # 2. Load Mech-02 (dev + confirm) read-only
    m2_dir = root / "experiments" / "compactrsi_mechanism_02" / "tasks"
    m2_roots: set[str] = set()
    m2_passage_hashes: set[str] = set()
    m2_world_hashes: set[str] = set()
    m2_passages: list[str] = []
    for fn in ("stagecraft_dev_tasks.json", "stagecraft_confirm_tasks.json"):
        rows = json.loads((m2_dir / fn).read_text(encoding="utf-8"))
        for row in rows:
            m2_roots.add(str(row["root_id"]))
            txt = str(row["passage"])
            m2_passages.append(txt)
            m2_passage_hashes.add(str(row.get("passage_sha256") or _sha256_text(txt)))
            for hk in (
                "canonical_csp_sha256_sat",
                "canonical_csp_sha256_unsat",
                "w_sat_sha256",
                "w_unsat_sha256",
            ):
                if row.get(hk):
                    m2_world_hashes.add(str(row[hk]))

    # 3. Load Mech-03 (blc21_fresh_quads.json) read-only
    m3_fp = root / "experiments" / "compactrsi_mechanism_03" / "tasks" / "blc21_fresh_quads.json"
    m3_quads = json.loads(m3_fp.read_text(encoding="utf-8"))
    m3_roots: set[str] = set()
    m3_passage_hashes: set[str] = set()
    m3_world_hashes: set[str] = set()
    m3_passages: list[str] = []
    for q in m3_quads:
        m3_roots.add(str(q["quad_id"]))
        m3_roots.add(str(q["root_id"]))
        for hk in ("w_sat_sha256", "w_unsat_sha256"):
            if q.get(hk):
                m3_world_hashes.add(str(q[hk]))
        for wk in ("w_sat", "w_unsat"):
            wobj = q.get(wk)
            if isinstance(wobj, Mapping) and wobj.get("canonical_csp_sha256"):
                m3_world_hashes.add(str(wobj["canonical_csp_sha256"]))
        for p in q["plays"]:
            txt = str(p["passage"])
            m3_passages.append(txt)
            m3_passage_hashes.add(str(p.get("passage_sha256") or _sha256_text(txt)))

    # 4. Load Mech-04 (mech04_n1n2_suite.json) read-only
    m4_fp = root / "experiments" / "compactrsi_mechanism_04" / "tasks" / "mech04_n1n2_suite.json"
    m4_quads = json.loads(m4_fp.read_text(encoding="utf-8"))
    m4_roots: set[str] = set()
    m4_passage_hashes: set[str] = set()
    m4_world_hashes: set[str] = set()
    m4_passages: list[str] = []
    for q in m4_quads:
        m4_roots.add(str(q["quad_id"]))
        m4_roots.add(str(q["root_id"]))
        for hk in ("w_sat_sha256", "w_unsat_sha256"):
            if q.get(hk):
                m4_world_hashes.add(str(q[hk]))
        for p in q["plays"]:
            txt = str(p["passage"])
            m4_passages.append(txt)
            m4_passage_hashes.add(str(p.get("passage_sha256") or _sha256_text(txt)))

    # 5. Optional read-only BLC-23 held-out cohort (dev_quads + prospective_quads = 20 quads / 80 passages)
    b23_raw = _load_optional_blc23_cohort_bytes(root, bpd_repo=bpd_repo)
    b23_verified_live = False
    b23_quad_count = 0
    b23_roots: set[str] = set()
    b23_passage_hashes: set[str] = set()
    b23_world_hashes: set[str] = set()
    b23_passages: list[str] = []
    if b23_raw is not None:
        b23_sha = hashlib.sha256(b23_raw.replace(b"\r\n", b"\n")).hexdigest()
        if b23_sha != PINNED_BLC23_COHORT_SHA256:
            raise RuntimeError(f"BLC-23 cohort SHA-256 mismatch: {b23_sha}")
        b23_obj = json.loads(b23_raw.decode("utf-8"))
        all_b23_quads = list(b23_obj.get("dev_quads", [])) + list(
            b23_obj.get("prospective_quads", [])
        )
        b23_quad_count = len(all_b23_quads)
        for q in all_b23_quads:
            b23_roots.add(str(q["quad_id"]))
            for hk in ("sat_csp_sha256", "unsat_csp_sha256"):
                if q.get(hk):
                    b23_world_hashes.add(str(q[hk]))
            for var_key in ("orig", "rewrite"):
                var_obj = q[var_key]
                for pkey, skey in (("sat_passage", "sat_sha256"), ("unsat_passage", "unsat_sha256")):
                    txt = str(var_obj[pkey])
                    b23_passages.append(txt)
                    b23_passage_hashes.add(_sha256_text(txt))
                    if var_obj.get(skey):
                        b23_passage_hashes.add(str(var_obj[skey]))
        b23_verified_live = True

    # 6. Optional read-only BLC-17 sealed_cohort_manifest.json hash check (ZERO sealed world reads!)
    blc17_raw = _load_optional_blc17_manifest_bytes(root, bpd_repo=bpd_repo)
    blc17_verified_live = False
    blc17_world_count = 72
    blc17_overlap_count = 0
    if blc17_raw is not None:
        blc17_sha = hashlib.sha256(blc17_raw.replace(b"\r\n", b"\n")).hexdigest()
        if blc17_sha != PINNED_BLC17_SEALED_MANIFEST_SHA256:
            raise RuntimeError(
                f"BLC-17 sealed_cohort_manifest.json SHA-256 mismatch: {blc17_sha}"
            )
        sealed_obj = json.loads(blc17_raw.decode("utf-8"))
        if sealed_obj.get("evaluated") is not False:
            raise RuntimeError("BLC-17 sealed reserve unexpectedly marked evaluated=True!")
        sealed_hashes = {str(r["canonical_csp_sha256"]) for r in sealed_obj["records"]}
        blc17_world_count = len(sealed_hashes)
        blc17_overlap_count = len((m5_world_hashes | m5_passage_hashes) & sealed_hashes)
        blc17_verified_live = True

    # 7. Exact 12-word N4 shingle overlap check against ALL prior passages
    n4_shingles: set[tuple[str, ...]] = set()
    for txt in m5_n4_passages:
        n4_shingles.update(_word_shingles(txt, 12))

    def _shingles_of(passages: Sequence[str]) -> set[tuple[str, ...]]:
        out: set[tuple[str, ...]] = set()
        for txt in passages:
            out.update(_word_shingles(txt, 12))
        return out

    m2_shingles = _shingles_of(m2_passages)
    m3_shingles = _shingles_of(m3_passages)
    m4_shingles = _shingles_of(m4_passages)
    b23_shingles = _shingles_of(b23_passages)
    all_prior_shingles = m2_shingles | m3_shingles | m4_shingles | b23_shingles

    # 8. Vocabulary / entity disjointness across ALL prior cohorts
    all_prior_passages = m2_passages + m3_passages + m4_passages + b23_passages
    m5_codewords = _extract_codewords(m5_passages)
    prior_codewords = _extract_codewords(all_prior_passages)
    m5_cw_tokens = {tok for cw in m5_codewords for tok in cw.split()}
    prior_cw_tokens = {tok for cw in prior_codewords for tok in cw.split()}

    m5_ids = _extract_pact_decree_ids(m5_passages)
    prior_ids = _extract_pact_decree_ids(all_prior_passages)

    m5_names = _collect_all_cohort_entity_names()
    prior_blob = "\n".join(all_prior_passages)
    name_overlap = sum(1 for nm in m5_names if nm in prior_blob)

    report: dict[str, Any] = {
        "n_quads": len(prospective_quads),
        "n_plays": len(m5_play_ids),
        "all_quad_roots_unique": len(m5_roots) == len(prospective_quads),
        "all_play_ids_unique": len(m5_play_ids) == 4 * len(prospective_quads),
        "all_play_passages_unique": len(m5_passage_hashes) == 4 * len(prospective_quads),
        "all_world_hashes_unique": len(m5_world_hashes) == 2 * len(prospective_quads),
        "all_pivot_rules_unique": len(m5_pivot_tuples) == len(prospective_quads),
        "root_id_overlap_mech02": len(m5_roots & m2_roots),
        "root_id_overlap_mech03": len(m5_roots & m3_roots),
        "root_id_overlap_mech04": len(m5_roots & m4_roots),
        "root_id_overlap_blc23": len(m5_roots & b23_roots),
        "passage_sha256_overlap_mech02": len(m5_passage_hashes & m2_passage_hashes),
        "passage_sha256_overlap_mech03": len(m5_passage_hashes & m3_passage_hashes),
        "passage_sha256_overlap_mech04": len(m5_passage_hashes & m4_passage_hashes),
        "passage_sha256_overlap_blc23": len(m5_passage_hashes & b23_passage_hashes),
        "world_hash_overlap_mech02": len(m5_world_hashes & m2_world_hashes),
        "world_hash_overlap_mech03": len(m5_world_hashes & m3_world_hashes),
        "world_hash_overlap_mech04": len(m5_world_hashes & m4_world_hashes),
        "world_hash_overlap_blc23": len(m5_world_hashes & b23_world_hashes),
        "n4_12word_shingle_overlap_mech02": len(n4_shingles & m2_shingles),
        "n4_12word_shingle_overlap_mech03": len(n4_shingles & m3_shingles),
        "n4_12word_shingle_overlap_mech04": len(n4_shingles & m4_shingles),
        "n4_12word_shingle_overlap_blc23": len(n4_shingles & b23_shingles),
        "n4_12word_shingle_overlap_all_prior": len(n4_shingles & all_prior_shingles),
        "protocol_codeword_overlap_all_prior": len(m5_codewords & prior_codewords),
        "protocol_codeword_token_overlap_all_prior": len(m5_cw_tokens & prior_cw_tokens),
        "pact_decree_id_overlap_all_prior": len(m5_ids & prior_ids),
        "officer_warden_character_name_overlap_all_prior": name_overlap,
        "unique_protocol_codewords_used": len(m5_codewords),
        "unique_pact_decree_ids_used": len(m5_ids),
        "unique_officer_warden_character_names_used": len(m5_names),
        "blc17_sealed_reserve_evaluated": False,
        "blc17_sealed_reserve_overlap_count": blc17_overlap_count,
        "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
        "blc17_sealed_manifest_verified_live": blc17_verified_live,
        "blc17_sealed_reserve_world_count": blc17_world_count,
        "blc23_cohort_verified_live": b23_verified_live,
        "blc23_cohort_sha256": PINNED_BLC23_COHORT_SHA256,
        "blc23_git_commit": PINNED_BLC23_GIT_COMMIT,
        "blc23_quad_count": b23_quad_count,
        "blc23_passage_count": len(b23_passages),
    }

    if strict:
        zero_fields = (
            "root_id_overlap_mech02",
            "root_id_overlap_mech03",
            "root_id_overlap_mech04",
            "root_id_overlap_blc23",
            "passage_sha256_overlap_mech02",
            "passage_sha256_overlap_mech03",
            "passage_sha256_overlap_mech04",
            "passage_sha256_overlap_blc23",
            "world_hash_overlap_mech02",
            "world_hash_overlap_mech03",
            "world_hash_overlap_mech04",
            "world_hash_overlap_blc23",
            "n4_12word_shingle_overlap_mech02",
            "n4_12word_shingle_overlap_mech03",
            "n4_12word_shingle_overlap_mech04",
            "n4_12word_shingle_overlap_blc23",
            "n4_12word_shingle_overlap_all_prior",
            "protocol_codeword_overlap_all_prior",
            "protocol_codeword_token_overlap_all_prior",
            "pact_decree_id_overlap_all_prior",
            "officer_warden_character_name_overlap_all_prior",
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
            "all_pivot_rules_unique",
        ):
            if report[bfield] is not True:
                raise AssertionError(f"Uniqueness violation: {bfield}={report[bfield]}")
    return report


def write_prospective_32quads(
    out_dir: Path | None = None,
    *,
    repo_root: Path | None = None,
    bpd_repo: Path | str | None = None,
    seed_base: int = SEED_BASE,
) -> dict[str, Any]:
    """Generate, verify CSP & disjointness, and persist 32-quad cohort + manifest JSON."""
    target_dir = out_dir or TASKS_DIR
    root = repo_root or REPO_ROOT
    target_dir.mkdir(parents=True, exist_ok=True)

    quads = build_prospective_32quads(seed_base=seed_base)
    disjointness = verify_prospective_disjointness(
        quads, root, bpd_repo=bpd_repo, strict=True
    )

    cohort_path = target_dir / "mech05_prospective_32quads.json"
    cohort_bytes = (json.dumps(quads, indent=2, sort_keys=True) + "\n").encode("utf-8")
    cohort_path.write_bytes(cohort_bytes)
    cohort_sha = hashlib.sha256(cohort_bytes).hexdigest()

    regime_counts: dict[str, dict[str, int]] = {}
    for reg in PROSPECTIVE_REGIMES:
        qs = [q for q in quads if q["nested_regime"] == reg]
        regime_counts[reg] = {"quads": len(qs), "plays": sum(len(q["plays"]) for q in qs)}

    style_counts: dict[str, dict[str, int]] = {}
    for st in STYLES_ORDERED:
        qs = [q for q in quads if q["style_bank"] == st]
        style_counts[st] = {"quads": len(qs), "plays": sum(len(q["plays"]) for q in qs)}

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
    wc_routing_counts = {
        "VOID": sum(1 for p in flat_plays if p["expected_witness_counter_status"] == "VOID"),
        "ACTIVE": sum(1 for p in flat_plays if p["expected_witness_counter_status"] == "ACTIVE"),
        "ABSTAIN": sum(1 for p in flat_plays if p["expected_witness_counter_status"] == "ABSTAIN"),
    }

    manifest: dict[str, Any] = {
        "schema": MANIFEST_SCHEMA,
        "cohort_schema": COHORT_SCHEMA,
        "seed_base": seed_base,
        "cohort_file": "experiments/compactrsi_mechanism_05/tasks/mech05_prospective_32quads.json",
        "n_independent_quad_roots": len(quads),
        "n_total_plays": len(flat_plays),
        "plays_per_quad": 4,
        "regimes": list(PROSPECTIVE_REGIMES),
        "regime_counts": regime_counts,
        "styles": list(STYLES_ORDERED),
        "style_counts": style_counts,
        "n4_author_packs": list(N4_AUTHOR_PACKS),
        "ground_truth_status_counts": gt_counts,
        "expected_symbolic_routing_counts": routing_counts,
        "expected_witness_counter_routing_counts": wc_routing_counts,
        "canonical_csp_verification": {
            "n_quads_verified": len(quads),
            "n_sat_unique": len(quads),
            "n_unsat_zero": len(quads),
            "all_verified": True,
        },
        "blc17_sealed_reserve_evaluated": False,
        "blc17_sealed_reserve_overlap_count": disjointness["blc17_sealed_reserve_overlap_count"],
        "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
        "blc23_cohort_sha256": PINNED_BLC23_COHORT_SHA256,
        "blc23_git_commit": PINNED_BLC23_GIT_COMMIT,
        "disjointness": disjointness,
        "quad_ids": [q["quad_id"] for q in quads],
        "mech05_prospective_32quads_sha256": cohort_sha,
        "mech05_prospective_32quads_bytes": len(cohort_bytes),
    }
    manifest["manifest_sha256"] = _sha256_json(manifest)

    mf_path = target_dir / "mech05_prospective_32quads_manifest.json"
    mf_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    mf_path.write_bytes(mf_bytes)
    return manifest


def load_prospective_32quads(path: Path | None = None) -> list[dict[str, Any]]:
    cohort_path = path or (TASKS_DIR / "mech05_prospective_32quads.json")
    return json.loads(cohort_path.read_text(encoding="utf-8"))


def main() -> int:
    manifest = write_prospective_32quads()
    print(
        json.dumps(
            {
                "n_quads": manifest["n_independent_quad_roots"],
                "n_plays": manifest["n_total_plays"],
                "regime_counts": manifest["regime_counts"],
                "style_counts": manifest["style_counts"],
                "ground_truth_status_counts": manifest["ground_truth_status_counts"],
                "expected_symbolic_routing_counts": manifest["expected_symbolic_routing_counts"],
                "expected_witness_counter_routing_counts": manifest[
                    "expected_witness_counter_routing_counts"
                ],
                "canonical_csp_verification": manifest["canonical_csp_verification"],
                "blc17_sealed_reserve_evaluated": manifest["blc17_sealed_reserve_evaluated"],
                "blc17_sealed_reserve_overlap_count": manifest["blc17_sealed_reserve_overlap_count"],
                "blc17_sealed_manifest_verified_live": manifest["disjointness"][
                    "blc17_sealed_manifest_verified_live"
                ],
                "blc23_cohort_verified_live": manifest["disjointness"][
                    "blc23_cohort_verified_live"
                ],
                "mech05_prospective_32quads_sha256": manifest["mech05_prospective_32quads_sha256"],
                "mech05_prospective_32quads_bytes": manifest["mech05_prospective_32quads_bytes"],
                "manifest_sha256": manifest["manifest_sha256"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
