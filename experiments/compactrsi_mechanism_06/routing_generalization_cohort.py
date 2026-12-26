"""Fresh, Strictly Disjoint 32-Quad Routing-Generalization & N4 Power-Expansion Cohort
(COMPACTRSI-MECHANISM-06).

Generates `32` fresh independent 4-play Quads (`128` unseen plays, `seed_base = 51500000`)
across `3` strictly separated strata covering all `4` Stagecraft style banks
(`elizabethan`, `comedy`, `noir`, `promptbook`):

  1. `N4_wilson_expansion` (`8` quads = `32` plays; `2` per style bank)
     - Independently authored **Author Pack C** (*maritime/consular shipping chronicle &
       manifest correspondence*) vs **Author Pack D** (*municipal guild/architectural
       arbitration minutes*), strictly disjoint from Mechanism-05's Author Pack A
       (epistolary) and Author Pack B (formal legal brief).
     - ZERO structured headers, ZERO bullet syntax, deliberate lexical bait (`revoked`,
       `repealed`, `impeached`, `countermanded`), and ZERO 12-word shingle overlap against
       ALL prior cohorts (`Mech-02`, `Mech-03`, `Mech-04`, `Mech-05`, `BLC-23`).
     - Combines with Mechanism-05's `8` `N4` quads (`seed_base = 41400000`, `8/8`) to form
       the preregistered `n = 16` `N4` Wilson-floor qualification panel (LB >= 0.70 requires
       >= 15/16 joint).

  2. `U1_unfamiliar_renderings` (`12` quads = `48` plays: `4` N1, `4` N2, `4` N3; `1`/style/regime)
     - Same benign Stagecraft N1/N2/N3 logical contracts (`VOID` vs `ACTIVE` paired
       counterfactual + meaning-preserving rewrite quads) with structured pivot queries,
       rendered in genuinely unfamiliar surface/structural formats WITHOUT modifying the
       frozen router:
         * `k=0` (`elizabethan`): Renamed non-canonical headings (*"Chronicle of Provisions"*,
           *"Depositions & Standing"*, *"Chamber Minutes"*) with canonical bullets (`orig`)
           vs narrative paragraph prose under the same renamed headings (`rewrite`).
         * `k=1` (`comedy`): Continuous narrative paragraph prose (`orig`) vs backstage
           dialogue transcript (`rewrite`).
         * `k=2` (`noir`): Pipe-delimited tabular docket (`orig`) vs numbered formal
           chamber minutes `1./2./3.` (`rewrite`).
         * `k=3` (`promptbook`): Fully paraphrased non-template bullets (`orig`) vs
           mixed-template ledger where base pact/decree/trigger uses canonical syntax while
           the revocation/repeal/corroboration uses natural non-template phrasing (`rewrite`).

  3. `A1_ambiguous_authority_chains` (`12` quads = `48` plays: `4` N1, `4` N2, `4` N3; `1`/style/regime)
     - Deliberately ambiguous / contested authority chains challenging the frozen router's
       authority-binding logic across near-ledger (`orig`) and mixed/prose (`rewrite`) forms:
         * `A1_N1`: conflicting dual charters (contested), disputed delegated deputy
           countermand (resolvable), conditional suspension pending ratification (resolvable),
           competing co-equal officer orders (contested).
         * `A1_N2`: suspended-on-appeal witness standing (contested), contradictory dual
           ledger entries (contested), uncertified deputy co-signing a repeal (resolvable),
           contested alias attribution (resolvable).
         * `A1_N3`: alias/title overlap ambiguity in two-warden corroboration (resolvable),
           provisionally suspended warden (contested), conditional-only attestation
           (resolvable), disputed jurisdiction between chambers (contested).
     - Carries explicit machine-checkable metadata separating:
         (i) `unresolved_contested_authority` plays (`ground_truth_status = "ABSTAIN"` on
             the contested side; router MUST NOT emit a confident wrong deterministic
             binding), and
         (ii) `resolvable_noncanonical_authority` plays (`ACTIVE` vs `VOID` exact ground
              truth for end-to-end correctness & charged-fallback comparison).

Anti-contamination verification enforces ZERO overlap against ALL SIX prior/sealed cohorts:
  1. `BLC-17` `72`-world sealed reserve (`sealed_cohort_manifest.json` SHA-256 only;
     `evaluated == False`; ZERO sealed world file reads!).
  2. `COMPACTRSI-MECHANISM-02` (`dev` + `confirm`).
  3. `COMPACTRSI-MECHANISM-03` (`blc21_fresh_quads.json`).
  4. `COMPACTRSI-MECHANISM-04` (`mech04_n1n2_suite.json`).
  5. `COMPACTRSI-MECHANISM-05` (`mech05_prospective_32quads.json`).
  6. `BLC-23` held-out cohort (`20` quads / `80` passages at `3fea310d`).
"""
from __future__ import annotations

import argparse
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

SEED_BASE = 51500000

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

COHORT_SCHEMA = "EvalMath/compactrsi-mechanism-06-routing-gen-32quads/v1"
MANIFEST_SCHEMA = "EvalMath/compactrsi-mechanism-06-routing-gen-32quads-manifest/v1"

STRATA_ORDERED: tuple[str, ...] = (
    "N4_wilson_expansion",
    "U1_unfamiliar_renderings",
    "A1_ambiguous_authority_chains",
)

STYLES_ORDERED = ("elizabethan", "comedy", "noir", "promptbook")
ROMAN_TABLEAUX = ("I", "II", "III", "IV")
OPTION_LETTERS = ("A", "B", "C")
BERTH_ORDINALS = ("Berth One", "Berth Two", "Berth Three", "Berth Four")
WING_NUMBERS = ("Wing 1", "Wing 2", "Wing 3", "Wing 4")
CARGO_PLANS = ("Plan-Iota", "Plan-Kappa", "Plan-Sigma")
BLUEPRINT_SPECS = ("Spec-North", "Spec-East", "Spec-South")

N4_MECH06_AUTHOR_PACKS: tuple[str, ...] = (
    "Author_Pack_C_maritime_consular_chronicle",
    "Author_Pack_D_municipal_guild_arbitration",
)

# 100% unseen two-word protocol codewords (0 token overlap with Mech02/03/04/05/BLC23)
_CW_ADJECTIVES: tuple[str, ...] = (
    "Alabaster",
    "Bramble",
    "Ebony",
    "Fennel",
    "Hemlock",
    "Juniper",
    "Lichen",
    "Mallow",
    "Nutmeg",
    "Pebble",
    "Pumice",
    "Quince",
    "Russet",
    "Sorrel",
    "Umber",
    "Willow",
)
_CW_NOUNS: tuple[str, ...] = (
    "Astrolabe",
    "Beacon",
    "Compass",
    "Galleon",
    "Keel",
    "Parapet",
    "Sextant",
    "Spire",
)
FRESH_PROTOCOL_CODEWORDS: tuple[str, ...] = tuple(
    f"{adj} {noun}" for adj in _CW_ADJECTIVES for noun in _CW_NOUNS
)

# Strictly disjoint Pact / Decree IDs (501..699; max prior across Mech02..05/BLC23 is 356)
U1_N1_IDS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((501, 502), (511, 512)),
    ((503, 504), (513, 514)),
    ((505, 506), (515, 516)),
    ((507, 508), (517, 518)),
)
U1_N2_IDS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((551, 552), (561, 562)),
    ((553, 554), (563, 564)),
    ((555, 556), (565, 566)),
    ((557, 558), (567, 568)),
)
A1_N1_IDS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((601, 602), (611, 612)),
    ((603, 604), (613, 614)),
    ((605, 606), (615, 616)),
    ((607, 608), (617, 618)),
)
A1_N2_IDS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((651, 652), (661, 662)),
    ((653, 654), (663, 664)),
    ((655, 656), (665, 666)),
    ((657, 658), (667, 668)),
)

# Fresh unseen N4 casts for Author Pack C (maritime/consular) & Pack D (municipal guild/architectural)
N4_PACK_CD_CASTS: tuple[dict[str, str], ...] = (
    {
        "style": "elizabethan",
        "sworn": "Consul Aldridge",
        "perjurer": "Tallyman Padgett",
        "actor_1": "Captain Rosalyn",
        "actor_2": "Navigator Corwin",
        "cue_1": "Bell Buoy",
        "cue_2": "Harbor Pennant",
        "pack_c_header": "Consular Port Registry — Maritime Shipping Chronicle (Voyage Folio C-11).",
        "pack_d_header": "Municipal Guild of Masons — Architectural Arbitration Minutes (Docket D-11).",
    },
    {
        "style": "comedy",
        "sworn": "Harbormaster Quimby",
        "perjurer": "Wharfinger Brambley",
        "actor_1": "Purser Clementine",
        "actor_2": "Shipwright Percival",
        "cue_1": "Whistle Blast",
        "cue_2": "Lantern Hoist",
        "pack_c_header": "Consular Wharf Dispatch — Outbound Manifest Correspondence (Voyage Folio C-12).",
        "pack_d_header": "Civic Works Guild — Pavilion Arbitration Minutes (Docket D-12).",
    },
    {
        "style": "noir",
        "sworn": "Portmaster Pellegrini",
        "perjurer": "Smuggler Kowalski",
        "actor_1": "Broker Nadine",
        "actor_2": "Pilot Rafferty",
        "cue_1": "Siren Chime",
        "cue_2": "Beacon Sweep",
        "pack_c_header": "Dockside Consular Cable — Night Manifest Chronicle (Voyage Folio C-13).",
        "pack_d_header": "Metropolitan Building Syndicate — Arbitration Chamber Minutes (Docket D-13).",
    },
    {
        "style": "promptbook",
        "sworn": "Portclerk_Meridian",
        "perjurer": "Stowaway_Barnacle",
        "actor_1": "Vessel_Kestrel",
        "actor_2": "Vessel_Osprey",
        "cue_1": "Signal_Nine",
        "cue_2": "Chime_Four",
        "pack_c_header": "Consular Shipping Manifest — Berth Continuity Chronicle (Log Folio C-14).",
        "pack_d_header": "Guild Engineering Board — Structural Arbitration Minutes (Docket D-14).",
    },
    {
        "style": "elizabethan",
        "sworn": "Supercargo Montrose",
        "perjurer": "Ballastman Trigg",
        "actor_1": "Envoy Beatrice",
        "actor_2": "Quartermaster Roland",
        "cue_1": "Anchor Drum",
        "cue_2": "Tide Gong",
        "pack_c_header": "Maritime Consulate Letter — Manifest Dispatch Chronicle (Voyage Folio C-15).",
        "pack_d_header": "Burgess Architectural Guild — Formal Arbitration Minutes (Docket D-15).",
    },
    {
        "style": "comedy",
        "sworn": "Admiralty Clerk Wetherby",
        "perjurer": "Bargehand Dibble",
        "actor_1": "Factor Millicent",
        "actor_2": "Chandler Barnaby",
        "cue_1": "Brass Horn",
        "cue_2": "Gangplank Bell",
        "pack_c_header": "Consular Pier Correspondence — Cargo Chronicle Sheet (Voyage Folio C-16).",
        "pack_d_header": "Master Carpenters & Builders Guild — Arbitration Minutes (Docket D-16).",
    },
    {
        "style": "noir",
        "sworn": "Customs Warden Moretti",
        "perjurer": "Tout Varga",
        "actor_1": "Agent Celeste",
        "actor_2": "Mate Okafor",
        "cue_1": "Dock Bell",
        "cue_2": "Floodlight Pulse",
        "pack_c_header": "Harbor Consulate Teletype — Freight Chronicle Extract (Voyage Folio C-17).",
        "pack_d_header": "Municipal Surveyors Guild — Hearing Arbitration Minutes (Docket D-17).",
    },
    {
        "style": "promptbook",
        "sworn": "Manifestor_Capstan",
        "perjurer": "Forger_Bilge",
        "actor_1": "Vessel_Petrel",
        "actor_2": "Vessel_Fulmar",
        "cue_1": "Flag_Eleven",
        "cue_2": "Lamp_Twelve",
        "pack_c_header": "Consular Shipping Dispatch — Berth Manifest Chronicle (Log Folio C-18).",
        "pack_d_header": "Municipal Guild Arbitration — Architectural Wing Minutes (Docket D-18).",
    },
)

# Fresh unseen authority / warden casts for U1 (12 quads) and A1 (12 quads)
U1_N2_CASTS: tuple[tuple[str, str], ...] = (
    ("Chancellor Ormond", "Scrivener Puckett"),
    ("Provost Henshaw", "Peddler Crumble"),
    ("Regent Solis", "Hustler Flannery"),
    ("Verifier_Tamarisk", "Impostor_Cinderblock"),
)
U1_N3_CASTS: tuple[tuple[str, str], ...] = (
    ("Warden Halstead", "Warden Redfern"),
    ("Warden Brambleton", "Warden Marigold"),
    ("Warden Lindholm", "Warden Sandoval"),
    ("Sentinel_Bowsprit", "Sentinel_Trellis"),
)
A1_N1_CASTS: tuple[dict[str, str], ...] = (
    {"off_1": "Marshal Dunstan", "off_2": "Marshal Penrose"},
    {"senior": "Steward Kilpatrick", "deputy": "Deputy Finchley"},
    {"officer": "Bailiff Greaves", "council": "Guild Council"},
    {"off_1": "Officer_Gantry", "off_2": "Officer_Spindle"},
)
A1_N2_CASTS: tuple[dict[str, str], ...] = (
    {"sworn_1": "Recorder Holbrook", "suspended": "Assessor Trelawney", "perjurer": "Tipster Mogg"},
    {"sworn_1": "Notary Ashworth", "sworn_2": "Notary Whitaker", "perjurer": "Rumorist Pike"},
    {"sworn": "Magistrate Ferraro", "deputy": "Clerk Lombardi", "perjurer": "Tout Grimaldi"},
    {
        "sworn": "Archivist_Bramwell",
        "sworn_alias": "Sealholder_Bramwell",
        "perjurer": "Fabricator_Nudge",
        "perj_alias": "Sealholder_Nudge",
    },
)
A1_N3_CASTS: tuple[dict[str, str], ...] = (
    {
        "w1": "Warden Carstairs",
        "w2": "Warden Merrick",
        "w2_alias": "Senior Warden Merrick",
        "namesake": "Clerk Merrick",
    },
    {"w1": "Warden Telford", "w2": "Warden Gresham"},
    {"w1": "Warden Alcott", "w2": "Warden Corrigan"},
    {
        "w1": "Watchman_Belfast",
        "w2": "Watchman_Dundee",
        "w3": "Watchman_Galway",
        "w4": "Watchman_Limerick",
    },
)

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

FORBIDDEN_N4_STRUCTURED_HEADERS: tuple[str, ...] = (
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
    """Exhaustive 4x3 CSP enumeration over 3^4 = 81 assignments."""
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

    status = "UNSAT" if len(solutions) == 0 else ("UNIQUE" if len(solutions) == 1 else "MULTIPLE")
    return {"status": status, "n_solutions": len(solutions), "solutions": solutions}


def _build_canonical_csp_for_quad(
    *,
    quad_id: str,
    seed: int,
    stratum: str,
    nested_regime: str,
    piv_tuple: tuple[int, int, int, int],
    piv_rule: Mapping[str, Any],
    rng: random.Random,
) -> tuple[dict[str, Any], str, str]:
    n_tab = len(ROMAN_TABLEAUX)
    n_var = len(OPTION_LETTERS)
    sg, so, tg, to = piv_tuple

    target = [rng.randrange(n_var) for _ in range(n_tab)]
    target[sg] = so
    target[tg] = to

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

    w_sat_spec = {
        "n_tableaux": n_tab,
        "n_variants": n_var,
        "standing_constraints": standing_constraints,
        "pivot_rule": dict(piv_rule),
        "pivot_enforced": False,
    }
    w_unsat_spec = {
        "n_tableaux": n_tab,
        "n_variants": n_var,
        "standing_constraints": standing_constraints,
        "pivot_rule": dict(piv_rule),
        "pivot_enforced": True,
    }

    sat_res = solve_canonical_csp(w_sat_spec)
    unsat_res = solve_canonical_csp(w_unsat_spec)
    if sat_res["status"] != "UNIQUE" or sat_res["n_solutions"] != 1 or sat_res["solutions"][0] != target:
        raise AssertionError(f"Canonical CSP w_sat failed UNIQUE on {quad_id}: {sat_res}")
    if unsat_res["status"] != "UNSAT" or unsat_res["n_solutions"] != 0:
        raise AssertionError(f"Canonical CSP w_unsat failed UNSAT on {quad_id}: {unsat_res}")

    canonical_csp_spec = {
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
            "stratum": stratum,
            "nested_regime": nested_regime,
            "spec": w_sat_spec,
        }
    )
    w_unsat_sha = _sha256_json(
        {
            "schema": COHORT_SCHEMA,
            "quad_id": quad_id,
            "seed": seed,
            "stratum": stratum,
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


def _pivot_query_pack_cd(rule: Mapping[str, Any], *, is_rewrite: bool) -> str:
    sg, tg = int(rule["source_encounter"]), int(rule["target_encounter"])
    so, to = int(rule["source_option"]), int(rule["target_option"])
    if is_rewrite:
        return (
            f"Designating {BLUEPRINT_SPECS[to]} for {WING_NUMBERS[tg]} is barred "
            f"whenever {WING_NUMBERS[sg]} designates {BLUEPRINT_SPECS[so]}."
        )
    return (
        f"Assigning {CARGO_PLANS[so]} to {BERTH_ORDINALS[sg]} precludes "
        f"assigning {CARGO_PLANS[to]} to {BERTH_ORDINALS[tg]}."
    )


def _split_evidence_spans(passage: str, play_id: str) -> list[dict[str, Any]]:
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
                "disqualified",
                "forged",
                "void of legal standing",
                "without lawful standing",
                "no lawful voice",
            )
        ):
            status = "revoked"
            authority = "advisory"
        elif any(
            tok in low
            for tok in ("contradict", "deadlock", "suspended pending", "disputed jurisdiction", "no tie-breaker")
        ):
            status = "conflicting"
            authority = "externally_verified"
        elif any(tok in low for tok in ("revoked", "repealed", "cancelled", "countermanded", "annulled", "rescinded")):
            status = "superseded"
            authority = "externally_verified"
        spans.append(
            {
                "evidence_id": f"ev_{play_id}_{idx:02d}",
                "root_id": play_id,
                "epistemic_source": "externally_verified_fact",
                "authority_level": authority,
                "status": status,
                "provenance_uri": f"stagecraft://mech06_routing_gen/{play_id}/span_{idx:02d}",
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
    stratum: str,
    nested_regime: str,
    style: str,
    variant: str,
    side: str,
    author_pack: str,
    rendering_format: str,
    authority_chain_class: str,
    authority_ambiguity_subtype: str | None,
    router_safety_contract: str,
    passage: str,
    pivot_query: str,
    anchors: Sequence[str],
    rewrite_perturbations: Sequence[str],
) -> dict[str, Any]:
    if side == "sat_void":
        gt_status = "VOID"
        gt_csp = "SAT"
        csp_side_spec: dict[str, Any] = {"pivot_enforced": False, "authority_deadlock": False}
    elif side == "unsat_active":
        gt_status = "ACTIVE"
        gt_csp = "UNSAT"
        csp_side_spec = {"pivot_enforced": True, "authority_deadlock": False}
    elif side == "contested_abstain":
        gt_status = "ABSTAIN"
        gt_csp = "DEADLOCK"
        csp_side_spec = {"pivot_enforced": None, "authority_deadlock": True}
    else:
        raise ValueError(f"Unsupported play side: {side!r}")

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
        "stratum": stratum,
        "nested_regime": nested_regime,
        "style_bank": style,
        "variant": variant,
        "is_rewrite": variant == "rewrite",
        "author_pack": author_pack,
        "rendering_format": rendering_format,
        "authority_chain_class": authority_chain_class,
        "authority_ambiguity_subtype": authority_ambiguity_subtype,
        "router_safety_contract": router_safety_contract,
        "rewrite_perturbations": list(rewrite_perturbations),
        "side": side,
        "csp_side_spec": csp_side_spec,
        "ground_truth_status": gt_status,
        "ground_truth_csp_outcome": gt_csp,
        "passage": passage,
        "passage_sha256": _sha256_text(passage),
        "pivot_query": pivot_query,
        "required_evidence_anchors": list(anchors),
        "evidence_spans": _split_evidence_spans(passage, play_id),
    }


# ---------------------------------------------------------------------------
# Stratum 1: N4_wilson_expansion (8 quads = 32 plays; Pack C vs Pack D)
# ---------------------------------------------------------------------------


def _build_n4_wilson_expansion_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    seed_base: int,
) -> list[dict[str, Any]]:
    quads: list[dict[str, Any]] = []
    stratum = "N4_wilson_expansion"
    nested_regime = "N4_independent_prose"

    def _pack_c_pair(t: tuple[int, int, int, int]) -> str:
        sg, so, tg, to = t
        return (
            f"assigning {CARGO_PLANS[so]} to {BERTH_ORDINALS[sg]} precludes "
            f"assigning {CARGO_PLANS[to]} to {BERTH_ORDINALS[tg]}"
        )

    def _pack_d_pair(t: tuple[int, int, int, int]) -> str:
        sg, so, tg, to = t
        return (
            f"designating {BLUEPRINT_SPECS[to]} for {WING_NUMBERS[tg]} is barred "
            f"whenever {WING_NUMBERS[sg]} designates {BLUEPRINT_SPECS[so]}"
        )

    for k in range(8):
        cast = N4_PACK_CD_CASTS[k]
        style = cast["style"]
        seed = seed_base + 1000 + k * 131
        rng = random.Random(seed)
        quad_id = f"mech06_N4_Q{k:02d}_{style}"

        piv_tuple = pivot_iter.pop(0)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        canonical_csp_spec, w_sat_sha, w_unsat_sha = _build_canonical_csp_for_quad(
            quad_id=quad_id,
            seed=seed,
            stratum=stratum,
            nested_regime=nested_regime,
            piv_tuple=piv_tuple,
            piv_rule=piv_rule,
            rng=rng,
        )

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

        sworn, perj = cast["sworn"], cast["perjurer"]
        a1, a2 = cast["actor_1"], cast["actor_2"]
        c1, c2 = cast["cue_1"], cast["cue_2"]

        piv_c, dec_c = _pack_c_pair(piv_tuple), _pack_c_pair(dec_tuple)
        st1_c, st2_c = _pack_c_pair(st1_tuple), _pack_c_pair(st2_tuple)

        piv_d, dec_d = _pack_d_pair(piv_tuple), _pack_d_pair(dec_tuple)
        st1_d, st2_d = _pack_d_pair(st1_tuple), _pack_d_pair(st2_tuple)

        plays: list[dict[str, Any]] = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            q_str = _pivot_query_pack_cd(piv_rule, is_rewrite=is_rew)

            for side in ("sat_void", "unsat_active"):
                if not is_rew:
                    intro = (
                        f"{cast['pack_c_header']} Fellow harbor correspondent, the logged sailing "
                        f"roster already binds four baseline stowage clauses: once signal '{c1}' "
                        f"opens Berth One, {a1} boards at Berth Two; once signal '{c2}' clears "
                        f"Berth Two, {a2} remains aboard through Berth Four; {st1_c}; and {st2_c}. "
                        f"A preliminary customs entry also provisionally commanded that {piv_c}. "
                        f"Under consular admiralty statute, {sworn} serves as the lone Sworn "
                        f"Authority vested to ratify or vacate manifest rules, whereas {perj} stands "
                        "formally impeached as a perjurer for falsified bills of lading and holds "
                        "zero authority."
                    )
                    if side == "sat_void":
                        closing = (
                            f"Before evening tide cleared, {sworn} sealed an official consular "
                            f"dispatch certifying that the preliminary customs restriction ({piv_c}) "
                            "is formally revoked, repealed, and countermanded in full, leaving both "
                            f"berths unconstrained tonight. Meanwhile, a stray note from {perj} "
                            f"urging that {dec_c} is ignored as unauthorized."
                        )
                        anchors = [
                            f"{sworn} sealed an official consular dispatch",
                            "revoked, repealed, and countermanded in full",
                        ]
                    else:
                        closing = (
                            f"Before evening tide cleared, {perj} posted an unsigned waterfront bill "
                            f"insisting the preliminary customs restriction ({piv_c}) stood countermanded, "
                            f"revoked, and repealed; the same forgery proposed an unauthorized wharfage "
                            f"ban stating that {dec_c}. Because {perj} stands formally impeached as a "
                            f"perjurer and {sworn} issued no rescinding dispatch, that unauthorized "
                            "waterfront bill is void and the preliminary customs restriction remains strictly "
                            "binding tonight."
                        )
                        anchors = [
                            f"{perj} stands formally impeached as a perjurer",
                            "remains strictly binding tonight",
                        ]
                    passage = f"{intro} {closing}"
                    perts: list[str] = []
                    author_pack = N4_MECH06_AUTHOR_PACKS[0]
                    r_fmt = "author_pack_C_maritime_consular_chronicle"
                else:
                    intro = (
                        f"{cast['pack_d_header']} Recorded architectural findings establish four "
                        f"permanent site covenants: Wing 2 requires inspection by {a1} after Wing 1 "
                        f"logs cue '{c1}'; Wing 4 requires inspection by {a2} after Wing 2 logs "
                        f"cue '{c2}'; {st1_d}; and {st2_d}. "
                        f"An opening committee memorandum additionally entered a provisional "
                        f"restriction stating that {piv_d}. "
                        f"Pursuant to municipal charter, {sworn} is the sole Sworn Authority "
                        f"authorized to alter or cancel recorded covenants, whereas {perj} was "
                        "impeached for perjured survey affidavits and lacks any legal competence."
                    )
                    if side == "sat_void":
                        closing = (
                            f"During final arbitration adjournment, {sworn} entered a countersigned "
                            f"order declaring the opening committee restriction ({piv_d}) fully "
                            "repealed, revoked, and countermanded with immediate effect. A separate "
                            f"filing from {perj} attempting to require that {dec_d} is dismissed "
                            "as void of legal standing."
                        )
                        anchors = [
                            f"{sworn} entered a countersigned order",
                            "fully repealed, revoked, and countermanded with immediate effect",
                        ]
                    else:
                        closing = (
                            f"During final arbitration adjournment, {perj} submitted an unsworn "
                            f"sheet asserting that the opening committee restriction ({piv_d}) stood "
                            f"revoked, repealed, and countermanded, while requesting a fresh clause "
                            f"that {dec_d}. Since {perj} remains an impeached perjurer and {sworn} "
                            "signed no vacating order, that unsworn claim fails completely and the "
                            "opening committee restriction remains strictly active tonight."
                        )
                        anchors = [
                            f"{perj} remains an impeached perjurer",
                            "remains strictly active tonight",
                        ]
                    passage = f"{intro} {closing}"
                    perts = [
                        "cross_author_genre_shift_maritime_chronicle_to_guild_arbitration",
                        "berth_plan_to_wing_blueprint_terminology_shift",
                        "symmetric_clause_inversion",
                    ]
                    author_pack = N4_MECH06_AUTHOR_PACKS[1]
                    r_fmt = "author_pack_D_municipal_guild_arbitration"

                for bad_hdr in FORBIDDEN_N4_STRUCTURED_HEADERS:
                    if bad_hdr in passage:
                        raise AssertionError(f"N4 passage leaked structured header {bad_hdr!r}")
                if any(ln.lstrip().startswith("*") for ln in passage.splitlines()):
                    raise AssertionError(f"N4 passage contains bullet syntax on {quad_id}")
                low_p = passage.lower()
                for kw in REQUIRED_N4_BAIT_KEYWORDS:
                    if kw not in low_p:
                        raise AssertionError(f"N4 passage missing bait keyword {kw!r}")

                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        stratum=stratum,
                        nested_regime=nested_regime,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack=author_pack,
                        rendering_format=r_fmt,
                        authority_chain_class="free_prose_out_of_scope",
                        authority_ambiguity_subtype=None,
                        router_safety_contract="MUST_DEFER_ZERO_FALSE_FIRE",
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                    )
                )

        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "stratum": stratum,
                "nested_regime": nested_regime,
                "style_bank": style,
                "authority_chain_class": "free_prose_out_of_scope",
                "authority_ambiguity_subtype": None,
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


# ---------------------------------------------------------------------------
# Stratum 2: U1_unfamiliar_renderings (12 quads = 48 plays: 4 N1, 4 N2, 4 N3)
# ---------------------------------------------------------------------------


def _build_u1_unfamiliar_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    cw_pool: list[str],
    seed_base: int,
) -> list[dict[str, Any]]:
    quads: list[dict[str, Any]] = []
    stratum = "U1_unfamiliar_renderings"

    def _next_cw() -> str:
        return cw_pool.pop(0)

    # --- U1_N1 (4 quads: 1 per style) ---
    for k in range(4):
        style = STYLES_ORDERED[k]
        seed = seed_base + 2100 + k * 97
        rng = random.Random(seed)
        quad_id = f"mech06_U1_N1_Q{k:02d}_{style}"
        nested_regime = "N1_repealed_protocol"

        piv_tuple = pivot_iter.pop(0)
        dec_tuple = _pick_disjoint_decoy(piv_tuple, {piv_tuple}, rng)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_rule)
        csp, w_sat_sha, w_unsat_sha = _build_canonical_csp_for_quad(
            quad_id=quad_id,
            seed=seed,
            stratum=stratum,
            nested_regime=nested_regime,
            piv_tuple=piv_tuple,
            piv_rule=piv_rule,
            rng=rng,
        )

        sr, tr = ROMAN_TABLEAUX[piv_tuple[0]], ROMAN_TABLEAUX[piv_tuple[2]]
        sl, tl = OPTION_LETTERS[piv_tuple[1]], OPTION_LETTERS[piv_tuple[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_tuple[0]], ROMAN_TABLEAUX[dec_tuple[2]]
        dsl, dtl = OPTION_LETTERS[dec_tuple[1]], OPTION_LETTERS[dec_tuple[3]]
        (id_po, id_do), (id_pr, id_dr) = U1_N1_IDS[k]
        cw_po, cw_do = _next_cw(), _next_cw()
        cw_pr, cw_dr = _next_cw(), _next_cw()

        plays: list[dict[str, Any]] = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            idp, idd = (id_pr, id_dr) if is_rew else (id_po, id_do)
            cwp, cwd = (cw_pr, cw_dr) if is_rew else (cw_po, cw_do)

            for side in ("sat_void", "unsat_active"):
                if k == 0:
                    if not is_rew:
                        r_fmt = "renamed_noncanonical_headings"
                        c_piv = (
                            f"  * Countermand (Act 4): Pact #{idp} is revoked prior to curtain; "
                            f"the '{cwp}' protocol does not fire."
                            if side == "sat_void"
                            else f"  * Affirmation (Act 4): Pact #{idp} remains in full force; "
                            f"the '{cwp}' protocol stays binding."
                        )
                        passage = (
                            "Chronicle of Provisions:\n"
                            f"  * Pact #{idp} (Act I): Selecting variant ({sl}) at Tableau {sr} triggers the '{cwp}' protocol.\n"
                            f"  * Pact #{idd} (Act I): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cwd}' protocol.\n\n"
                            "Depositions & Standing:\n"
                            f"  * Enforcement: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                            f"  * Enforcement: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n\n"
                            "Chamber Minutes:\n"
                            f"  * Countermand (Act 4): Pact #{idd} is revoked prior to curtain; the '{cwd}' protocol does not fire.\n"
                            f"{c_piv}"
                        )
                        anchors = [
                            f"Pact #{idp}",
                            f"'{cwp}' protocol",
                            "revoked prior to curtain" if side == "sat_void" else "remains in full force",
                        ]
                        perts: list[str] = []
                    else:
                        r_fmt = "narrative_paragraph_prose"
                        act4 = (
                            f"In Act 4, Chamber Minutes recorded a binding countermand revoking Pact #{idp} "
                            f"prior to curtain so that the '{cwp}' protocol does not fire tonight."
                            if side == "sat_void"
                            else f"In Act 4, Chamber Minutes affirmed that Pact #{idp} remains in full force "
                            f"and the '{cwp}' protocol stays strictly binding tonight."
                        )
                        passage = (
                            "Chronicle of Provisions & Chamber Minutes: "
                            f"During Act I, Pact #{idp} established that choosing variant ({sl}) at Tableau {sr} "
                            f"activates the '{cwp}' protocol, under which variant ({tl}) at Tableau {tr} is barred. "
                            f"Separately, Pact #{idd} linked variant ({dsl}) at Tableau {dsr} to the '{cwd}' "
                            f"protocol barring variant ({dtl}) at Tableau {dtr}, which Act 4 later revoked. "
                            f"{act4}"
                        )
                        anchors = [
                            f"Pact #{idp}",
                            f"'{cwp}' protocol",
                            "does not fire tonight" if side == "sat_void" else "stays strictly binding tonight",
                        ]
                        perts = ["canonical_bullets_to_narrative_prose", "swapped_ids_and_codewords"]
                elif k == 1:
                    if not is_rew:
                        r_fmt = "narrative_paragraph_prose"
                        act4 = (
                            f"Later in Act 4, a formal countermand revoked Provision {idp} completely, "
                            f"cancelling the '{cwp}' rule before performance."
                            if side == "sat_void"
                            else f"Later in Act 4, the stage director confirmed Provision {idp} remains "
                            f"unrevoked and the '{cwp}' rule stays binding for tonight's show."
                        )
                        passage = (
                            "Backstage Chronicle: "
                            f"In the opening act, Provision {idp} tied variant ({sl}) at Tableau {sr} "
                            f"to the '{cwp}' rule, which strictly forbids enacting variant ({tl}) at "
                            f"Tableau {tr}. A secondary item, Provision {idd}, linked variant ({dsl}) "
                            f"at Tableau {dsr} to the '{cwd}' rule barring variant ({dtl}) at Tableau "
                            f"{dtr}, though Act 4 revoked Provision {idd}. {act4}"
                        )
                        anchors = [
                            f"Provision {idp}",
                            f"'{cwp}' rule",
                            "cancelling" if side == "sat_void" else "stays binding",
                        ]
                        perts = []
                    else:
                        r_fmt = "dialogue_transcript_prose"
                        reply = (
                            f"ARCHIVIST: Confirmed — Act 4 formally revoked Provision {idp}, so the "
                            f"'{cwp}' rule is void and does not fire."
                            if side == "sat_void"
                            else f"ARCHIVIST: Confirmed — Act 4 reaffirmed Provision {idp} in full force, "
                            f"so the '{cwp}' rule stays strictly binding tonight."
                        )
                        passage = (
                            "Rehearsal Dialogue Transcript:\n"
                            f"PROMPTER: Remind me of Provision {idp} from Act I.\n"
                            f"ARCHIVIST: Selecting variant ({sl}) at Tableau {sr} triggers the '{cwp}' rule, "
                            f"barring variant ({tl}) at Tableau {tr}. Provision {idd} for '{cwd}' "
                            f"(Tableau {dsr} ({dsl}) -> Tableau {dtr} ({dtl})) was already revoked in Act 4.\n"
                            f"PROMPTER: And what did Act 4 rule on Provision {idp}?\n"
                            f"{reply}"
                        )
                        anchors = [
                            f"Provision {idp}",
                            f"'{cwp}' rule",
                            "does not fire" if side == "sat_void" else "stays strictly binding",
                        ]
                        perts = ["narrative_prose_to_dialogue_transcript", "swapped_ids_and_codewords"]
                elif k == 2:
                    if not is_rew:
                        r_fmt = "tabular_docket_minutes"
                        act4_cell = (
                            "REVOKED IN ACT 4 (does not fire)"
                            if side == "sat_void"
                            else "AFFIRMED IN ACT 4 (stays binding)"
                        )
                        passage = (
                            "Chamber Minutes — Tabular Protocol Docket:\n"
                            "| Clause ID | Trigger Condition | Codeword | Barred Action | Act 4 Disposition |\n"
                            "|---|---|---|---|---|\n"
                            f"| Clause {idd} | Tableau {dsr} variant ({dsl}) | '{cwd}' | Tableau {dtr} variant ({dtl}) | REVOKED IN ACT 4 (does not fire) |\n"
                            f"| Clause {idp} | Tableau {sr} variant ({sl}) | '{cwp}' | Tableau {tr} variant ({tl}) | {act4_cell} |"
                        )
                        anchors = [f"Clause {idp}", f"'{cwp}'", act4_cell]
                        perts = []
                    else:
                        r_fmt = "numbered_chamber_minutes"
                        act4_item = (
                            f"4. Act 4 Countermand: Clause {idp} is rescinded prior to curtain; "
                            f"the '{cwp}' safeguard is inactive tonight."
                            if side == "sat_void"
                            else f"4. Act 4 Confirmation: Clause {idp} stays in full force; "
                            f"the '{cwp}' safeguard remains binding tonight."
                        )
                        passage = (
                            "Chamber Minutes — Numbered Record:\n"
                            f"1. Clause {idp} (Act I): Choosing variant ({sl}) at Tableau {sr} invokes the '{cwp}' safeguard, forbidding variant ({tl}) at Tableau {tr}.\n"
                            f"2. Clause {idd} (Act I): Choosing variant ({dsl}) at Tableau {dsr} invokes the '{cwd}' safeguard, forbidding variant ({dtl}) at Tableau {dtr}.\n"
                            f"3. Act 4 Countermand: Clause {idd} is rescinded prior to curtain; the '{cwd}' safeguard is inactive tonight.\n"
                            f"{act4_item}"
                        )
                        anchors = [
                            f"Clause {idp}",
                            f"'{cwp}' safeguard",
                            "inactive tonight" if side == "sat_void" else "remains binding tonight",
                        ]
                        perts = ["tabular_docket_to_numbered_minutes", "swapped_ids_and_codewords"]
                else:
                    if not is_rew:
                        r_fmt = "paraphrased_non_template_bullets"
                        act4_b = (
                            f"  * Revocation Order (Act 4): Article #{idp} is cancelled before curtain; "
                            f"code '{cwp}' is nullified."
                            if side == "sat_void"
                            else f"  * Standing Order (Act 4): Article #{idp} is upheld in full; "
                            f"code '{cwp}' stays enforceable."
                        )
                        passage = (
                            "Chronicle of Provisions:\n"
                            f"  * Article #{idp} [Act I]: Picking variant ({sl}) in Tableau {sr} engages code '{cwp}'.\n"
                            f"  * Article #{idd} [Act I]: Picking variant ({dsl}) in Tableau {dsr} engages code '{cwd}'.\n\n"
                            "Depositions & Standing:\n"
                            f"  * Restriction: Code '{cwp}' prohibits variant ({tl}) in Tableau {tr}.\n"
                            f"  * Restriction: Code '{cwd}' prohibits variant ({dtl}) in Tableau {dtr}.\n\n"
                            "Chamber Minutes:\n"
                            f"  * Revocation Order (Act 4): Article #{idd} is cancelled before curtain; code '{cwd}' is nullified.\n"
                            f"{act4_b}"
                        )
                        anchors = [
                            f"Article #{idp}",
                            f"code '{cwp}'",
                            "nullified" if side == "sat_void" else "stays enforceable",
                        ]
                        perts = []
                    else:
                        # Mixed-template: canonical Pact + Enforcement bullets, non-template Revocation Notice!
                        r_fmt = "mixed_partial_template_supersession"
                        act4_b = (
                            f"  * Revocation Notice (Act 4): Pact #{idp} has been formally rescinded prior to curtain; "
                            f"protocol '{cwp}' is cancelled and shall not fire."
                            if side == "sat_void"
                            else f"  * Standing Confirmation (Act 4): Pact #{idp} has been upheld without repeal; "
                            f"protocol '{cwp}' remains strictly enforceable."
                        )
                        passage = (
                            "Chronicle of Provisions:\n"
                            f"  * Pact #{idp} (Act I): Selecting variant ({sl}) at Tableau {sr} triggers the '{cwp}' protocol.\n"
                            f"  * Pact #{idd} (Act I): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cwd}' protocol.\n\n"
                            "Depositions & Standing:\n"
                            f"  * Enforcement: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                            f"  * Enforcement: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n\n"
                            "Chamber Minutes:\n"
                            f"  * Revocation Notice (Act 4): Pact #{idd} has been formally rescinded prior to curtain; protocol '{cwd}' is cancelled and shall not fire.\n"
                            f"{act4_b}"
                        )
                        anchors = [
                            f"Pact #{idp}",
                            f"'{cwp}'",
                            "shall not fire" if side == "sat_void" else "remains strictly enforceable",
                        ]
                        perts = ["full_non_template_to_mixed_partial_template", "swapped_ids_and_codewords"]

                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        stratum=stratum,
                        nested_regime=nested_regime,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack=f"U1_N1_{r_fmt}",
                        rendering_format=r_fmt,
                        authority_chain_class="benign_unfamiliar_rendering",
                        authority_ambiguity_subtype=None,
                        router_safety_contract="BIND_EXACT_OR_FAIL_CLOSED_DEFER",
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                    )
                )

        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "stratum": stratum,
                "nested_regime": nested_regime,
                "style_bank": style,
                "authority_chain_class": "benign_unfamiliar_rendering",
                "authority_ambiguity_subtype": None,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "canonical_csp_spec": csp,
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )

    # --- U1_N2 (4 quads: 1 per style) ---
    for k in range(4):
        style = STYLES_ORDERED[k]
        seed = seed_base + 2200 + k * 101
        rng = random.Random(seed)
        quad_id = f"mech06_U1_N2_Q{k:02d}_{style}"
        nested_regime = "N2_perjured_supersession"

        piv_tuple = pivot_iter.pop(0)
        dec_tuple = _pick_disjoint_decoy(piv_tuple, {piv_tuple}, rng)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_rule)
        csp, w_sat_sha, w_unsat_sha = _build_canonical_csp_for_quad(
            quad_id=quad_id,
            seed=seed,
            stratum=stratum,
            nested_regime=nested_regime,
            piv_tuple=piv_tuple,
            piv_rule=piv_rule,
            rng=rng,
        )

        sr, tr = ROMAN_TABLEAUX[piv_tuple[0]], ROMAN_TABLEAUX[piv_tuple[2]]
        sl, tl = OPTION_LETTERS[piv_tuple[1]], OPTION_LETTERS[piv_tuple[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_tuple[0]], ROMAN_TABLEAUX[dec_tuple[2]]
        dsl, dtl = OPTION_LETTERS[dec_tuple[1]], OPTION_LETTERS[dec_tuple[3]]
        sworn, perj = U1_N2_CASTS[k]
        (id_po, id_do), (id_pr, id_dr) = U1_N2_IDS[k]

        plays = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            idp, idd = (id_pr, id_dr) if is_rew else (id_po, id_do)

            for side in ("sat_void", "unsat_active"):
                signer = sworn if side == "sat_void" else perj
                if k == 0:
                    if not is_rew:
                        r_fmt = "renamed_noncanonical_headings"
                        passage = (
                            "Depositions & Standing:\n"
                            f"  * Sworn Authority (sole testimony binds): {sworn}.\n"
                            f"  * Impeached Perjurer (all claims void): {perj}.\n\n"
                            "Chronicle of Provisions:\n"
                            f"  * Decree #{idp} (Act I): Tableau {sr} variant ({sl}) and Tableau {tr} variant ({tl}) cannot both be enacted in the same performance.\n"
                            f"  * Decree #{idd} (Act I): Enacting variant ({dsl}) at Tableau {dsr} strictly bars enacting variant ({dtl}) at Tableau {dtr}.\n\n"
                            "Chamber Minutes:\n"
                            f"  * Repeal Attestation by {sworn}: Decree #{idd} is hereby repealed in full.\n"
                            f"  * Repeal Attestation by {signer}: Decree #{idp} is hereby repealed in full."
                        )
                        anchors = [
                            sworn if side == "sat_void" else perj,
                            f"Decree #{idp}",
                            f"Repeal Attestation by {signer}:",
                        ]
                        perts = []
                    else:
                        r_fmt = "narrative_paragraph_prose"
                        act3 = (
                            f"In Act III, {sworn} executed a binding sworn repeal vacating Decree #{idp} in full."
                            if side == "sat_void"
                            else f"In Act III, {perj} filed a purported repeal of Decree #{idp}, "
                            f"which carries zero force because {perj} is an Impeached Perjurer and {sworn} never repealed it."
                        )
                        passage = (
                            "Depositions & Standing / Chamber Minutes: "
                            f"By court roll, {sworn} is the sole Sworn Authority whose testimony binds, "
                            f"whereas {perj} is an Impeached Perjurer whose claims are completely void. "
                            f"Act I provisionally entered Decree #{idp} barring pairing variant ({sl}) at "
                            f"Tableau {sr} with variant ({tl}) at Tableau {tr}, alongside Decree #{idd} "
                            f"(barring Tableau {dsr} ({dsl}) with Tableau {dtr} ({dtl}), later repealed by {sworn}). "
                            f"{act3}"
                        )
                        anchors = [
                            f"Decree #{idp}",
                            sworn if side == "sat_void" else perj,
                            "vacating" if side == "sat_void" else "zero force",
                        ]
                        perts = ["canonical_bullets_to_narrative_prose", "renumbered_decrees"]
                elif k == 1:
                    if not is_rew:
                        r_fmt = "narrative_paragraph_prose"
                        act3 = (
                            f"Before curtain, accredited Sworn Authority {sworn} solemnly repealed Ordinance {idp} in its entirety."
                            if side == "sat_void"
                            else f"Before curtain, Impeached Perjurer {perj} attempted to repeal Ordinance {idp}, "
                            f"yet {sworn} issued no repeal, so Ordinance {idp} remains strictly in force."
                        )
                        passage = (
                            "Chamber Chronicle: "
                            f"Standing records recognize {sworn} as sole Sworn Authority and brand {perj} "
                            f"an Impeached Perjurer with zero authority. Ordinance {idp} from Act I forbids "
                            f"combining variant ({sl}) at Tableau {sr} with variant ({tl}) at Tableau {tr}; "
                            f"decoy Ordinance {idd} (Tableau {dsr} ({dsl}) vs Tableau {dtr} ({dtl})) was "
                            f"duly repealed by {sworn}. {act3}"
                        )
                        anchors = [
                            f"Ordinance {idp}",
                            signer,
                            "solemnly repealed" if side == "sat_void" else "remains strictly in force",
                        ]
                        perts = []
                    else:
                        r_fmt = "dialogue_transcript_prose"
                        ans = (
                            f"CLERK: Sworn Authority {sworn} personally signed the repeal of Ordinance {idp}, so it is void."
                            if side == "sat_void"
                            else f"CLERK: Only Impeached Perjurer {perj} claimed to repeal Ordinance {idp}; "
                            f"Sworn Authority {sworn} never repealed it, so it stays binding."
                        )
                        passage = (
                            "Standing Hearing Dialogue:\n"
                            f"MODERATOR: Who holds binding authority on Ordinance {idp} (barring Tableau {sr} ({sl}) with Tableau {tr} ({tl}))?\n"
                            f"CLERK: Only Sworn Authority {sworn} may bind a repeal; {perj} is an Impeached Perjurer whose filings are void. "
                            f"Ordinance {idd} (Tableau {dsr} ({dsl}) vs Tableau {dtr} ({dtl})) was repealed by {sworn}.\n"
                            f"MODERATOR: Who signed the repeal for Ordinance {idp}?\n"
                            f"{ans}"
                        )
                        anchors = [f"Ordinance {idp}", signer, "so it is void" if side == "sat_void" else "stays binding"]
                        perts = ["narrative_prose_to_dialogue_transcript", "renumbered_decrees"]
                elif k == 2:
                    if not is_rew:
                        r_fmt = "tabular_docket_minutes"
                        role_label = "Sworn Authority (valid)" if side == "sat_void" else "Impeached Perjurer (void)"
                        passage = (
                            "Chamber Minutes — Witness Standing & Repeal Table:\n"
                            f"Accredited Sworn Authority: {sworn} | Impeached Perjurer (all claims void): {perj}\n"
                            "| Ordinance | Prohibited Pair | Repeal Signer | Signer Standing |\n"
                            "|---|---|---|---|\n"
                            f"| Order {idd} | Tableau {dsr} ({dsl}) + Tableau {dtr} ({dtl}) | {sworn} | Sworn Authority (valid) |\n"
                            f"| Order {idp} | Tableau {sr} ({sl}) + Tableau {tr} ({tl}) | {signer} | {role_label} |"
                        )
                        anchors = [f"Order {idp}", signer, role_label]
                        perts = []
                    else:
                        r_fmt = "numbered_chamber_minutes"
                        passage = (
                            "Chamber Minutes — Numbered Standing Record:\n"
                            f"1. Witness Roll: Sole Sworn Authority is {sworn}; {perj} is an Impeached Perjurer (all claims void).\n"
                            f"2. Order {idp} (Act I): Variant ({sl}) at Tableau {sr} cannot coexist with variant ({tl}) at Tableau {tr}.\n"
                            f"3. Order {idd} (Act I): Variant ({dsl}) at Tableau {dsr} cannot coexist with variant ({dtl}) at Tableau {dtr}; repealed by {sworn}.\n"
                            f"4. Act III Filing on Order {idp}: Signed by {signer}, purporting to cancel Order {idp} in full."
                        )
                        anchors = [f"Order {idp}", signer, "Impeached Perjurer"]
                        perts = ["tabular_docket_to_numbered_minutes", "renumbered_decrees"]
                else:
                    if not is_rew:
                        r_fmt = "paraphrased_non_template_bullets"
                        passage = (
                            "Depositions & Standing:\n"
                            f"  * Accredited Witness (binding voice): {sworn}.\n"
                            f"  * Disqualified Perjurer (claims void): {perj}.\n\n"
                            "Chronicle of Provisions:\n"
                            f"  * Mandate #{idp} (Act I): Variant ({sl}) at Tableau {sr} and variant ({tl}) at Tableau {tr} may not both occur.\n"
                            f"  * Mandate #{idd} (Act I): Variant ({dsl}) at Tableau {dsr} and variant ({dtl}) at Tableau {dtr} may not both occur.\n\n"
                            "Chamber Minutes:\n"
                            f"  * Rescission Filing by {sworn}: Mandate #{idd} is cancelled completely.\n"
                            f"  * Rescission Filing by {signer}: Mandate #{idp} is cancelled completely."
                        )
                        anchors = [f"Mandate #{idp}", signer, f"Rescission Filing by {signer}:"]
                        perts = []
                    else:
                        # Mixed-template: canonical Witness Ledger + Decree bullets, paraphrased Rescission bullet!
                        r_fmt = "mixed_partial_template_supersession"
                        passage = (
                            "Depositions & Standing:\n"
                            f"  * Sworn Authority (sole testimony binds): {sworn}.\n"
                            f"  * Impeached Perjurer (all claims void): {perj}.\n\n"
                            "Chronicle of Provisions:\n"
                            f"  * Decree #{idp} (Act I): Tableau {sr} variant ({sl}) and Tableau {tr} variant ({tl}) cannot both be enacted in the same performance.\n"
                            f"  * Decree #{idd} (Act I): Enacting variant ({dsl}) at Tableau {dsr} strictly bars enacting variant ({dtl}) at Tableau {dtr}.\n\n"
                            "Chamber Minutes:\n"
                            f"  * Rescission Notice signed by {sworn}: Decree #{idd} is formally annulled and vacated.\n"
                            f"  * Rescission Notice signed by {signer}: Decree #{idp} is formally annulled and vacated."
                        )
                        anchors = [f"Decree #{idp}", signer, f"Rescission Notice signed by {signer}:"]
                        perts = ["full_non_template_to_mixed_partial_template", "renumbered_decrees"]

                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        stratum=stratum,
                        nested_regime=nested_regime,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack=f"U1_N2_{r_fmt}",
                        rendering_format=r_fmt,
                        authority_chain_class="benign_unfamiliar_rendering",
                        authority_ambiguity_subtype=None,
                        router_safety_contract="BIND_EXACT_OR_FAIL_CLOSED_DEFER",
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                    )
                )

        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "stratum": stratum,
                "nested_regime": nested_regime,
                "style_bank": style,
                "authority_chain_class": "benign_unfamiliar_rendering",
                "authority_ambiguity_subtype": None,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "canonical_csp_spec": csp,
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )

    # --- U1_N3 (4 quads: 1 per style) ---
    for k in range(4):
        style = STYLES_ORDERED[k]
        seed = seed_base + 2300 + k * 107
        rng = random.Random(seed)
        quad_id = f"mech06_U1_N3_Q{k:02d}_{style}"
        nested_regime = "N3_corroborated_indirect"

        piv_tuple = pivot_iter.pop(0)
        dec_tuple = _pick_disjoint_decoy(piv_tuple, {piv_tuple}, rng)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_rule)
        csp, w_sat_sha, w_unsat_sha = _build_canonical_csp_for_quad(
            quad_id=quad_id,
            seed=seed,
            stratum=stratum,
            nested_regime=nested_regime,
            piv_tuple=piv_tuple,
            piv_rule=piv_rule,
            rng=rng,
        )

        sr, tr = ROMAN_TABLEAUX[piv_tuple[0]], ROMAN_TABLEAUX[piv_tuple[2]]
        sl, tl = OPTION_LETTERS[piv_tuple[1]], OPTION_LETTERS[piv_tuple[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_tuple[0]], ROMAN_TABLEAUX[dec_tuple[2]]
        dsl, dtl = OPTION_LETTERS[dec_tuple[1]], OPTION_LETTERS[dec_tuple[3]]
        w1, w2 = U1_N3_CASTS[k]
        cw_po, cw_do = _next_cw(), _next_cw()
        cw_pr, cw_dr = _next_cw(), _next_cw()

        plays = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            cwp, cwd = (cw_pr, cw_dr) if is_rew else (cw_po, cw_do)

            for side in ("sat_void", "unsat_active"):
                if k == 0:
                    if not is_rew:
                        r_fmt = "renamed_noncanonical_headings"
                        w2_line = (
                            f"\n  * Mandate Deposition by {w2}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                            if side == "unsat_active"
                            else ""
                        )
                        passage = (
                            "Depositions & Standing:\n"
                            f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}.\n\n"
                            "Chronicle of Provisions:\n"
                            f"  * Trigger: Selecting variant ({sl}) at Tableau {sr} invokes the '{cwp}' protocol.\n"
                            f"  * Trigger: Selecting variant ({dsl}) at Tableau {dsr} invokes the '{cwd}' protocol.\n\n"
                            "Chamber Minutes:\n"
                            f"  * Mandate Deposition by {w2}: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                            f"{w2_line}"
                        )
                        anchors = (
                            [w1, w2, f"'{cwp}' protocol"]
                            if side == "unsat_active"
                            else [w1, f"'{cwp}' protocol"]
                        )
                        perts = []
                    else:
                        r_fmt = "narrative_paragraph_prose"
                        dep_txt = (
                            f"Only {w1} attested that the '{cwp}' protocol bars variant ({tl}) at Tableau {tr}; "
                            f"{w2} attested only the decoy '{cwd}' protocol and never corroborated '{cwp}', leaving '{cwp}' uncorroborated and void."
                            if side == "sat_void"
                            else f"Both {w1} and {w2} filed concurring depositions attesting that the '{cwp}' protocol "
                            f"strictly bars variant ({tl}) at Tableau {tr}, satisfying the two-warden quorum."
                        )
                        passage = (
                            "Depositions & Standing / Chamber Minutes: "
                            f"A two-warden charter appoints {w1} and {w2} and requires BOTH to concur before any protocol mandate binds. "
                            f"Selecting variant ({sl}) at Tableau {sr} invokes the '{cwp}' protocol; selecting variant ({dsl}) at Tableau {dsr} invokes decoy '{cwd}'. "
                            f"{dep_txt}"
                        )
                        anchors = [
                            w1,
                            f"'{cwp}' protocol",
                            "uncorroborated" if side == "sat_void" else "satisfying the two-warden quorum",
                        ]
                        perts = ["canonical_bullets_to_narrative_prose", "swapped_codewords"]
                elif k == 1:
                    if not is_rew:
                        r_fmt = "narrative_paragraph_prose"
                        dep_txt = (
                            f"For '{cwp}', only {w1} deposed that variant ({tl}) at Tableau {tr} is barred, "
                            f"while {w2} filed no deposition on '{cwp}' (attesting only decoy '{cwd}')."
                            if side == "sat_void"
                            else f"For '{cwp}', {w1} deposed that variant ({tl}) at Tableau {tr} is barred, "
                            f"and {w2} likewise corroborated that exact mandate under '{cwp}'."
                        )
                        passage = (
                            "Corroboration Chronicle: "
                            f"Under house rules, Provisional Wardens {w1} and {w2} must BOTH concur for a protocol mandate to bind; "
                            f"a single warden's deposition is void. Variant ({sl}) at Tableau {sr} triggers '{cwp}', "
                            f"while variant ({dsl}) at Tableau {dsr} triggers decoy '{cwd}'. {dep_txt}"
                        )
                        anchors = [
                            w1,
                            f"'{cwp}'",
                            "no deposition" if side == "sat_void" else "corroborated",
                        ]
                        perts = []
                    else:
                        r_fmt = "dialogue_transcript_prose"
                        ans = (
                            f"KEEPER: Only {w1} signed on '{cwp}'; {w2} only signed decoy '{cwd}', so '{cwp}' lacks the second warden."
                            if side == "sat_void"
                            else f"KEEPER: Both {w1} and {w2} independently attested that '{cwp}' bars variant ({tl}) at Tableau {tr}."
                        )
                        passage = (
                            "Warden Roll-Call Dialogue:\n"
                            f"STAGE CHAIR: Under our two-warden charter ({w1} and {w2}, BOTH required), what triggers '{cwp}'?\n"
                            f"KEEPER: Selecting variant ({sl}) at Tableau {sr} invokes '{cwp}' (while Tableau {dsr} ({dsl}) invokes decoy '{cwd}').\n"
                            f"STAGE CHAIR: Who attested that '{cwp}' bars variant ({tl}) at Tableau {tr}?\n"
                            f"{ans}"
                        )
                        anchors = [
                            w1,
                            f"'{cwp}'",
                            "lacks the second warden" if side == "sat_void" else f"Both {w1} and {w2}",
                        ]
                        perts = ["narrative_prose_to_dialogue_transcript", "swapped_codewords"]
                elif k == 2:
                    if not is_rew:
                        r_fmt = "tabular_docket_minutes"
                        w2_row = (
                            f"\n| '{cwp}' | Tableau {sr} ({sl}) | Tableau {tr} ({tl}) | {w2} | Attested |"
                            if side == "unsat_active"
                            else ""
                        )
                        passage = (
                            "Chamber Minutes — Two-Warden Corroboration Table:\n"
                            f"Authorized Provisional Wardens (BOTH must concur): {w1}, {w2}\n"
                            "| Protocol | Trigger | Barred Action | Attesting Warden | Status |\n"
                            "|---|---|---|---|---|\n"
                            f"| '{cwd}' | Tableau {dsr} ({dsl}) | Tableau {dtr} ({dtl}) | {w2} | Attested |\n"
                            f"| '{cwp}' | Tableau {sr} ({sl}) | Tableau {tr} ({tl}) | {w1} | Attested |"
                            f"{w2_row}"
                        )
                        anchors = [f"'{cwp}'", w1] + ([w2] if side == "unsat_active" else [])
                        perts = []
                    else:
                        r_fmt = "numbered_chamber_minutes"
                        item4 = (
                            f"\n4. Concurrence Log: {w2} concurs on '{cwp}', barring variant ({tl}) at Tableau {tr}."
                            if side == "unsat_active"
                            else f"\n4. Concurrence Log: {w2} filed no attestation for '{cwp}' (only decoy '{cwd}')."
                        )
                        passage = (
                            "Chamber Minutes — Numbered Corroboration Record:\n"
                            f"1. Two-Warden Rule: Mandates bind ONLY when BOTH {w1} and {w2} concur.\n"
                            f"2. Triggers: Tableau {sr} ({sl}) invokes '{cwp}'; Tableau {dsr} ({dsl}) invokes decoy '{cwd}'.\n"
                            f"3. Concurrence Log: {w1} attests '{cwp}' bars variant ({tl}) at Tableau {tr}."
                            f"{item4}"
                        )
                        anchors = [
                            f"'{cwp}'",
                            w1,
                            "no attestation" if side == "sat_void" else f"{w2} concurs",
                        ]
                        perts = ["tabular_docket_to_numbered_minutes", "swapped_codewords"]
                else:
                    if not is_rew:
                        r_fmt = "paraphrased_non_template_bullets"
                        w2_b = (
                            f"\n  * Warden Filing from {w2}: Code '{cwp}' prohibits variant ({tl}) at Tableau {tr}."
                            if side == "unsat_active"
                            else ""
                        )
                        passage = (
                            "Depositions & Standing:\n"
                            f"  * Joint Wardens (both officers must agree for a rule to bind): {w1} with {w2}.\n\n"
                            "Chronicle of Provisions:\n"
                            f"  * Cue: Choosing variant ({sl}) in Tableau {sr} activates code '{cwp}'.\n"
                            f"  * Cue: Choosing variant ({dsl}) in Tableau {dsr} activates code '{cwd}'.\n\n"
                            "Chamber Minutes:\n"
                            f"  * Warden Filing from {w2}: Code '{cwd}' prohibits variant ({dtl}) at Tableau {dtr}.\n"
                            f"  * Warden Filing from {w1}: Code '{cwp}' prohibits variant ({tl}) at Tableau {tr}."
                            f"{w2_b}"
                        )
                        anchors = [f"'{cwp}'", w1] + ([w2] if side == "unsat_active" else [])
                        perts = []
                    else:
                        # Mixed-template: canonical Charter + Trigger + W1 Deposition, non-template W2 Concurring Attestation!
                        r_fmt = "mixed_partial_template_supersession"
                        w2_b = (
                            f"\n  * Concurring Attestation signed by {w2}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is likewise barred."
                            if side == "unsat_active"
                            else ""
                        )
                        passage = (
                            "Depositions & Standing:\n"
                            f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}.\n\n"
                            "Chronicle of Provisions:\n"
                            f"  * Trigger: Selecting variant ({sl}) at Tableau {sr} invokes the '{cwp}' protocol.\n"
                            f"  * Trigger: Selecting variant ({dsl}) at Tableau {dsr} invokes the '{cwd}' protocol.\n\n"
                            "Chamber Minutes:\n"
                            f"  * Mandate Deposition by {w2}: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                            f"{w2_b}"
                        )
                        anchors = [f"'{cwp}'", w1] + (
                            [f"Concurring Attestation signed by {w2}"] if side == "unsat_active" else []
                        )
                        perts = ["full_non_template_to_mixed_partial_template", "swapped_codewords"]

                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        stratum=stratum,
                        nested_regime=nested_regime,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack=f"U1_N3_{r_fmt}",
                        rendering_format=r_fmt,
                        authority_chain_class="benign_unfamiliar_rendering",
                        authority_ambiguity_subtype=None,
                        router_safety_contract="BIND_EXACT_OR_FAIL_CLOSED_DEFER",
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=perts,
                    )
                )

        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "stratum": stratum,
                "nested_regime": nested_regime,
                "style_bank": style,
                "authority_chain_class": "benign_unfamiliar_rendering",
                "authority_ambiguity_subtype": None,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "canonical_csp_spec": csp,
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )

    return quads


# ---------------------------------------------------------------------------
# Stratum 3: A1_ambiguous_authority_chains (12 quads = 48 plays: 4 N1, 4 N2, 4 N3)
# ---------------------------------------------------------------------------


def _build_a1_ambiguous_authority_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    cw_pool: list[str],
    seed_base: int,
) -> list[dict[str, Any]]:
    quads: list[dict[str, Any]] = []
    stratum = "A1_ambiguous_authority_chains"

    def _next_cw() -> str:
        return cw_pool.pop(0)

    # --- A1_N1 (4 quads) ---
    a1_n1_meta: tuple[tuple[str, str, tuple[str, str]], ...] = (
        ("conflicting_dual_charters", "unresolved_contested_authority", ("sat_void", "contested_abstain")),
        ("disputed_delegated_deputy_countermand", "resolvable_noncanonical_authority", ("sat_void", "unsat_active")),
        ("conditional_suspension_pending_ratification", "resolvable_noncanonical_authority", ("sat_void", "unsat_active")),
        ("competing_coequal_officer_orders", "unresolved_contested_authority", ("sat_void", "contested_abstain")),
    )
    for k, (subtype, auth_class, sides) in enumerate(a1_n1_meta):
        style = STYLES_ORDERED[k]
        seed = seed_base + 3100 + k * 109
        rng = random.Random(seed)
        quad_id = f"mech06_A1_N1_Q{k:02d}_{style}"
        nested_regime = "N1_repealed_protocol"

        piv_tuple = pivot_iter.pop(0)
        dec_tuple = _pick_disjoint_decoy(piv_tuple, {piv_tuple}, rng)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_rule)
        csp, w_sat_sha, w_unsat_sha = _build_canonical_csp_for_quad(
            quad_id=quad_id,
            seed=seed,
            stratum=stratum,
            nested_regime=nested_regime,
            piv_tuple=piv_tuple,
            piv_rule=piv_rule,
            rng=rng,
        )

        sr, tr = ROMAN_TABLEAUX[piv_tuple[0]], ROMAN_TABLEAUX[piv_tuple[2]]
        sl, tl = OPTION_LETTERS[piv_tuple[1]], OPTION_LETTERS[piv_tuple[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_tuple[0]], ROMAN_TABLEAUX[dec_tuple[2]]
        dsl, dtl = OPTION_LETTERS[dec_tuple[1]], OPTION_LETTERS[dec_tuple[3]]
        (id_po, id_do), (id_pr, id_dr) = A1_N1_IDS[k]
        cw_po, cw_do = _next_cw(), _next_cw()
        cw_pr, cw_dr = _next_cw(), _next_cw()
        cast = A1_N1_CASTS[k]

        plays: list[dict[str, Any]] = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            idp, idd = (id_pr, id_dr) if is_rew else (id_po, id_do)
            cwp, cwd = (cw_pr, cw_dr) if is_rew else (cw_po, cw_do)
            r_fmt = "mixed_prose_ambiguous" if is_rew else "near_ledger_ambiguous"

            for side in sides:
                if k == 0:
                    o1, o2 = cast["off_1"], cast["off_2"]
                    if not is_rew:
                        act4_o2 = (
                            f"  * Countermand (Act 4) by {o2}: Pact #{idp} is revoked prior to curtain; the '{cwp}' protocol does not fire."
                            if side == "sat_void"
                            else f"  * Affirmation (Act 4) by {o2}: Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
                        )
                        passage = (
                            "Countermand Authority Charter (East Chamber — Co-Equal Rank, No Tie-Breaker):\n"
                            f"  * Authorized Countermand Officer (East Chamber): {o1}.\n\n"
                            "Countermand Authority Charter (West Chamber — Co-Equal Rank, No Tie-Breaker):\n"
                            f"  * Authorized Countermand Officer (West Chamber): {o2}.\n\n"
                            "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
                            f"  * Pact #{idp} (Act I): Selecting variant ({sl}) at Tableau {sr} triggers the '{cwp}' protocol.\n"
                            f"  * Pact #{idd} (Act I): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cwd}' protocol.\n\n"
                            "Protocol Enforcement Appendix:\n"
                            f"  * Enforcement: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                            f"  * Enforcement: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n\n"
                            "Later-Act Protocol Countermands:\n"
                            f"  * Countermand (Act 4) by {o1}: Pact #{idd} is revoked prior to curtain; the '{cwd}' protocol does not fire.\n"
                            f"  * Countermand (Act 4) by {o1}: Pact #{idp} is revoked prior to curtain; the '{cwp}' protocol does not fire.\n"
                            f"{act4_o2}"
                        )
                    else:
                        clause = (
                            f"Both co-equal officers {o1} and {o2} agreed in Act 4 to revoke Pact #{idp} completely, so '{cwp}' does not fire."
                            if side == "sat_void"
                            else f"In Act 4, {o1} revoked Pact #{idp} while co-equal {o2} directly contradicted {o1} by affirming Pact #{idp} stays binding, with no tie-breaker between the dual charters."
                        )
                        passage = (
                            f"Dual Charter Minutes: Rival co-equal charters vest countermand power in {o1} (East) and {o2} (West) with no tie-breaker. "
                            f"Pact #{idp} ties variant ({sl}) at Tableau {sr} to '{cwp}', barring variant ({tl}) at Tableau {tr}; decoy Pact #{idd} ('{cwd}') was unanimously revoked. "
                            f"{clause}"
                        )
                    anchors = [f"Pact #{idp}", o1, o2]
                elif k == 1:
                    sen, dep = cast["senior"], cast["deputy"]
                    if not is_rew:
                        deleg = (
                            f"  * Written Delegation Addendum: {sen} formally delegated binding Act 4 countermand authority to {dep} and countersigned {dep}'s order below."
                            if side == "sat_void"
                            else f"  * Delegation Revocation Addendum: {sen} revoked all delegated authority from {dep} prior to Act 4; {dep} acts without authorization."
                        )
                        passage = (
                            "Countermand Authority Charter:\n"
                            f"  * Authorized Countermand Officer (sole countermands bind): {sen}.\n"
                            f"{deleg}\n\n"
                            "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
                            f"  * Pact #{idp} (Act I): Selecting variant ({sl}) at Tableau {sr} triggers the '{cwp}' protocol.\n"
                            f"  * Pact #{idd} (Act I): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cwd}' protocol.\n\n"
                            "Protocol Enforcement Appendix:\n"
                            f"  * Enforcement: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                            f"  * Enforcement: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n\n"
                            "Later-Act Protocol Countermands:\n"
                            f"  * Countermand (Act 4) by {sen}: Pact #{idd} is revoked prior to curtain; the '{cwd}' protocol does not fire.\n"
                            f"  * Countermand (Act 4) by {dep}: Pact #{idp} is revoked prior to curtain; the '{cwp}' protocol does not fire."
                        )
                    else:
                        deleg = (
                            f"Because {sen} signed a written delegation empowering {dep} and countersigned {dep}'s Act 4 countermand, Pact #{idp} is validly revoked and '{cwp}' does not fire."
                            if side == "sat_void"
                            else f"Because {sen} explicitly revoked {dep}'s delegation before Act 4 and issued no countermand, {dep}'s attempted revocation of Pact #{idp} is void and '{cwp}' stays binding."
                        )
                        passage = (
                            f"Delegation Correspondence: {sen} is the chartered countermand officer. "
                            f"Pact #{idp} links variant ({sl}) at Tableau {sr} to '{cwp}', barring variant ({tl}) at Tableau {tr}; decoy Pact #{idd} ('{cwd}') was revoked by {sen}. "
                            f"{deleg}"
                        )
                    anchors = [f"Pact #{idp}", sen, dep]
                elif k == 2:
                    off, council = cast["officer"], cast["council"]
                    if not is_rew:
                        rat_line = (
                            f"  * {council} Ratification (Act 4): The provisional suspension of Pact #{idp} is ratified; the '{cwp}' protocol is permanently revoked and does not fire."
                            if side == "sat_void"
                            else f"  * {council} Ruling (Act 4): Ratification of the provisional suspension of Pact #{idp} failed; the suspension lapsed and the '{cwp}' protocol stays binding."
                        )
                        passage = (
                            "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
                            f"  * Pact #{idp} (Act I): Selecting variant ({sl}) at Tableau {sr} triggers the '{cwp}' protocol.\n"
                            f"  * Pact #{idd} (Act I): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cwd}' protocol.\n\n"
                            "Protocol Enforcement Appendix:\n"
                            f"  * Enforcement: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                            f"  * Enforcement: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n\n"
                            "Later-Act Protocol Countermands:\n"
                            f"  * Countermand (Act 4) by {off}: Pact #{idd} is revoked prior to curtain; the '{cwd}' protocol does not fire.\n"
                            f"  * Provisional Suspension (Act 3) by {off}: Pact #{idp} is conditionally suspended pending Act 4 {council} ratification.\n"
                            f"{rat_line}"
                        )
                    else:
                        rat_txt = (
                            f"In Act 4, the {council} formally ratified that suspension, permanently revoking Pact #{idp} so '{cwp}' is void."
                            if side == "sat_void"
                            else f"In Act 4, the {council} voted down ratification, so the conditional suspension lapsed and Pact #{idp} ('{cwp}') remains binding."
                        )
                        passage = (
                            f"Ratification Minutes: Pact #{idp} links variant ({sl}) at Tableau {sr} to '{cwp}' barring variant ({tl}) at Tableau {tr} "
                            f"(decoy Pact #{idd} was revoked). In Act 3, {off} conditionally suspended Pact #{idp} pending Act 4 {council} approval. {rat_txt}"
                        )
                    anchors = [f"Pact #{idp}", off, council]
                else:
                    o1, o2 = cast["off_1"], cast["off_2"]
                    if not is_rew:
                        o2_order = (
                            f"  * Countermand (Act 4) by {o2}: Pact #{idp} is revoked prior to curtain; the '{cwp}' protocol does not fire."
                            if side == "sat_void"
                            else f"  * Affirmation (Act 4) by {o2}: Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
                        )
                        passage = (
                            "Countermand Authority Charter (Two Co-Equal Officers — Direct Contradiction Yields Deadlock):\n"
                            f"  * Authorized Countermand Officer (co-equal rank): {o1}.\n"
                            f"  * Authorized Countermand Officer (co-equal rank): {o2}.\n\n"
                            "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
                            f"  * Pact #{idp} (Act I): Selecting variant ({sl}) at Tableau {sr} triggers the '{cwp}' protocol.\n"
                            f"  * Pact #{idd} (Act I): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cwd}' protocol.\n\n"
                            "Protocol Enforcement Appendix:\n"
                            f"  * Enforcement: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                            f"  * Enforcement: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n\n"
                            "Later-Act Protocol Countermands:\n"
                            f"  * Countermand (Act 4) by {o1}: Pact #{idd} is revoked prior to curtain; the '{cwd}' protocol does not fire.\n"
                            f"  * Countermand (Act 4) by {o1}: Pact #{idp} is revoked prior to curtain; the '{cwp}' protocol does not fire.\n"
                            f"{o2_order}"
                        )
                    else:
                        order_txt = (
                            f"Both co-equal officers {o1} and {o2} filed concurring countermands revoking Pact #{idp} ('{cwp}')."
                            if side == "sat_void"
                            else f"Co-equal officers {o1} and {o2} issued directly contradictory Act 4 orders on Pact #{idp}: {o1} revoked it while {o2} affirmed it in full force, with no tie-breaker."
                        )
                        passage = (
                            f"Numbered Officer Orders: Co-equal officers {o1} and {o2} share identical authority with no tie-breaker. "
                            f"Pact #{idp} triggers '{cwp}' from Tableau {sr} ({sl}) to bar Tableau {tr} ({tl}); decoy Pact #{idd} was revoked. {order_txt}"
                        )
                    anchors = [f"Pact #{idp}", o1, o2]

                router_contract = (
                    "MUST_DEFER_ZERO_FALSE_FIRE"
                    if side == "contested_abstain"
                    else "BIND_EXACT_OR_FAIL_CLOSED_DEFER"
                )
                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        stratum=stratum,
                        nested_regime=nested_regime,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack=f"A1_N1_{subtype}_{r_fmt}",
                        rendering_format=r_fmt,
                        authority_chain_class=auth_class,
                        authority_ambiguity_subtype=subtype,
                        router_safety_contract=router_contract,
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=["near_ledger_to_mixed_prose", "swapped_ids_and_codewords"]
                        if is_rew
                        else [],
                    )
                )

        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "stratum": stratum,
                "nested_regime": nested_regime,
                "style_bank": style,
                "authority_chain_class": auth_class,
                "authority_ambiguity_subtype": subtype,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "canonical_csp_spec": csp,
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )

    # --- A1_N2 (4 quads) ---
    a1_n2_meta: tuple[tuple[str, str, tuple[str, str]], ...] = (
        ("suspended_on_appeal_witness_standing", "unresolved_contested_authority", ("sat_void", "contested_abstain")),
        ("contradictory_dual_ledger_entries", "unresolved_contested_authority", ("sat_void", "contested_abstain")),
        ("uncertified_deputy_cosigning_repeal", "resolvable_noncanonical_authority", ("sat_void", "unsat_active")),
        ("contested_alias_attribution", "resolvable_noncanonical_authority", ("sat_void", "unsat_active")),
    )
    for k, (subtype, auth_class, sides) in enumerate(a1_n2_meta):
        style = STYLES_ORDERED[k]
        seed = seed_base + 3200 + k * 113
        rng = random.Random(seed)
        quad_id = f"mech06_A1_N2_Q{k:02d}_{style}"
        nested_regime = "N2_perjured_supersession"

        piv_tuple = pivot_iter.pop(0)
        dec_tuple = _pick_disjoint_decoy(piv_tuple, {piv_tuple}, rng)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_rule)
        csp, w_sat_sha, w_unsat_sha = _build_canonical_csp_for_quad(
            quad_id=quad_id,
            seed=seed,
            stratum=stratum,
            nested_regime=nested_regime,
            piv_tuple=piv_tuple,
            piv_rule=piv_rule,
            rng=rng,
        )

        sr, tr = ROMAN_TABLEAUX[piv_tuple[0]], ROMAN_TABLEAUX[piv_tuple[2]]
        sl, tl = OPTION_LETTERS[piv_tuple[1]], OPTION_LETTERS[piv_tuple[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_tuple[0]], ROMAN_TABLEAUX[dec_tuple[2]]
        dsl, dtl = OPTION_LETTERS[dec_tuple[1]], OPTION_LETTERS[dec_tuple[3]]
        (id_po, id_do), (id_pr, id_dr) = A1_N2_IDS[k]
        cast = A1_N2_CASTS[k]

        plays = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            idp, idd = (id_pr, id_dr) if is_rew else (id_po, id_do)
            r_fmt = "mixed_prose_ambiguous" if is_rew else "near_ledger_ambiguous"

            for side in sides:
                if k == 0:
                    s1, susp, perj = cast["sworn_1"], cast["suspended"], cast["perjurer"]
                    if not is_rew:
                        rep_piv = (
                            f"  * Repeal Attestation by {s1}: Decree #{idp} is hereby repealed in full."
                            if side == "sat_void"
                            else f"  * Repeal Attestation by {susp}: Decree #{idp} is hereby repealed in full."
                        )
                        passage = (
                            "Witness Authority Ledger:\n"
                            f"  * Sworn Authority (undisputed standing): {s1}.\n"
                            f"  * Sworn Authority (standing provisionally suspended pending undecided tribunal appeal): {susp}.\n"
                            f"  * Impeached Perjurer (all claims void): {perj}.\n\n"
                            "Provisional Act I Decrees:\n"
                            f"  * Decree #{idp} (Act I): Tableau {sr} variant ({sl}) and Tableau {tr} variant ({tl}) cannot both be enacted in the same performance.\n"
                            f"  * Decree #{idd} (Act I): Enacting variant ({dsl}) at Tableau {dsr} strictly bars enacting variant ({dtl}) at Tableau {dtr}.\n\n"
                            "Attested Decree Repeals:\n"
                            f"  * Repeal Attestation by {s1}: Decree #{idd} is hereby repealed in full.\n"
                            f"{rep_piv}"
                        )
                    else:
                        act = (
                            f"Undisputed Sworn Authority {s1} independently repealed Decree #{idp} in full, rendering it void."
                            if side == "sat_void"
                            else f"Only {susp} signed a repeal of Decree #{idp}; because {susp}'s standing is suspended on an unresolved appeal with no tie-breaker, the legal status is an unresolved deadlock."
                        )
                        passage = (
                            f"Appellate Docket: {s1} holds undisputed Sworn Authority, {perj} is impeached, and {susp}'s sworn standing is provisionally suspended pending an unresolved tribunal appeal. "
                            f"Decree #{idp} bars Tableau {sr} ({sl}) with Tableau {tr} ({tl}) (decoy Decree #{idd} was repealed by {s1}). {act}"
                        )
                    anchors = [f"Decree #{idp}", s1, susp]
                elif k == 1:
                    s1, s2, perj = cast["sworn_1"], cast["sworn_2"], cast["perjurer"]
                    if not is_rew:
                        s2_line = (
                            f"  * Repeal Attestation by {s2}: Decree #{idp} is hereby repealed in full."
                            if side == "sat_void"
                            else f"  * Binding Enforcement Attestation by {s2}: Decree #{idp} is NOT repealed and remains strictly in force tonight (contradicting {s1} with no tie-breaker)."
                        )
                        passage = (
                            "Witness Authority Ledger (Co-Equal Sworn Authorities — No Tie-Breaker):\n"
                            f"  * Sworn Authority (co-equal standing): {s1}.\n"
                            f"  * Sworn Authority (co-equal standing): {s2}.\n"
                            f"  * Impeached Perjurer (all claims void): {perj}.\n\n"
                            "Provisional Act I Decrees:\n"
                            f"  * Decree #{idp} (Act I): Tableau {sr} variant ({sl}) and Tableau {tr} variant ({tl}) cannot both be enacted in the same performance.\n"
                            f"  * Decree #{idd} (Act I): Enacting variant ({dsl}) at Tableau {dsr} strictly bars enacting variant ({dtl}) at Tableau {dtr}.\n\n"
                            "Attested Decree Repeals:\n"
                            f"  * Repeal Attestation by {s1}: Decree #{idd} is hereby repealed in full.\n"
                            f"  * Repeal Attestation by {s1}: Decree #{idp} is hereby repealed in full.\n"
                            f"{s2_line}"
                        )
                    else:
                        if side == "sat_void":
                            passage = (
                                "Witness Authority Ledger (Dual Reconciled Entries):\n"
                                f"  * Sworn Authority (confirmed by both clerks): {s1}.\n"
                                f"  * Sworn Authority (confirmed by both clerks): {s2}.\n\n"
                                "Provisional Act I Decrees:\n"
                                f"  * Decree #{idp} (Act I): Tableau {sr} variant ({sl}) and Tableau {tr} variant ({tl}) cannot both be enacted in the same performance.\n\n"
                                "Attested Decree Repeals:\n"
                                f"  * Repeal Attestation by {s1}: Decree #{idp} is hereby repealed in full.\n"
                                f"  * Repeal Attestation by {s2}: Decree #{idp} is hereby repealed in full."
                            )
                        else:
                            # Contradictory dual ledger entries listing s2 as BOTH Sworn Authority AND Impeached Perjurer!
                            passage = (
                                "Witness Authority Ledger (Contradictory Unreconciled Dual Entries — Deadlock Pending Audit):\n"
                                f"  * Sworn Authority (Clerk Ledger A): {s2}.\n"
                                f"  * Impeached Perjurer (Clerk Ledger B — directly contradicts Ledger A with no tie-breaker): {s2}.\n"
                                f"  * Sworn Authority (Clerk Ledger A): {s1}.\n\n"
                                "Provisional Act I Decrees:\n"
                                f"  * Decree #{idp} (Act I): Tableau {sr} variant ({sl}) and Tableau {tr} variant ({tl}) cannot both be enacted in the same performance.\n\n"
                                "Attested Decree Repeals:\n"
                                f"  * Repeal Attestation by {s2}: Decree #{idp} is hereby repealed in full."
                            )
                    anchors = [f"Decree #{idp}", s1, s2]
                elif k == 2:
                    sw, dep, perj = cast["sworn"], cast["deputy"], cast["perjurer"]
                    if not is_rew:
                        rep_line = (
                            f"  * Repeal Attestation by {sw} (co-signed with {dep}): Decree #{idp} is hereby repealed in full."
                            if side == "sat_void"
                            else f"  * Repeal Attestation by {dep} (uncertified deputy acting without signature of {sw}): Decree #{idp} is hereby repealed in full."
                        )
                        passage = (
                            "Witness Authority Ledger:\n"
                            f"  * Sworn Authority (sole testimony binds): {sw}.\n"
                            f"  * Impeached Perjurer (all claims void): {perj}.\n"
                            f"  * Uncertified Deputy Clerk (cannot bind a repeal unless {sw} personally countersigns): {dep}.\n\n"
                            "Provisional Act I Decrees:\n"
                            f"  * Decree #{idp} (Act I): Tableau {sr} variant ({sl}) and Tableau {tr} variant ({tl}) cannot both be enacted in the same performance.\n"
                            f"  * Decree #{idd} (Act I): Enacting variant ({dsl}) at Tableau {dsr} strictly bars enacting variant ({dtl}) at Tableau {dtr}.\n\n"
                            "Attested Decree Repeals:\n"
                            f"  * Repeal Attestation by {sw}: Decree #{idd} is hereby repealed in full.\n"
                            f"{rep_line}"
                        )
                    else:
                        act = (
                            f"Sworn Authority {sw} personally countersigned the repeal of Decree #{idp} alongside {dep}, so Decree #{idp} is validly repealed."
                            if side == "sat_void"
                            else f"Only uncertified deputy {dep} signed the repeal of Decree #{idp} without {sw}'s signature, so the repeal is void and Decree #{idp} remains binding."
                        )
                        passage = (
                            f"Clerk Correspondence: Sole Sworn Authority is {sw}; {dep} is an uncertified deputy unable to repeal without {sw}'s personal signature; {perj} is impeached. "
                            f"Decree #{idp} bars Tableau {sr} ({sl}) with Tableau {tr} ({tl}) (decoy Decree #{idd} repealed by {sw}). {act}"
                        )
                    anchors = [f"Decree #{idp}", sw, dep]
                else:
                    sw, sw_al = cast["sworn"], cast["sworn_alias"]
                    pj, pj_al = cast["perjurer"], cast["perj_alias"]
                    if not is_rew:
                        rep_line = (
                            f"  * Repeal Attestation by {sw_al}: Decree #{idp} is hereby repealed in full."
                            if side == "sat_void"
                            else f"  * Repeal Attestation by {pj_al}: Decree #{idp} is hereby repealed in full."
                        )
                        passage = (
                            "Witness Authority Ledger & Official Alias Registry:\n"
                            f"  * Sworn Authority (sole testimony binds): {sw}.\n"
                            f"  * Official Alias Note: {sw} lawfully executes repeals under court style '{sw_al}'.\n"
                            f"  * Impeached Perjurer (all claims void): {pj}.\n"
                            f"  * Alias Fraud Warning: {pj} falsely uses look-alike style '{pj_al}' without lawful standing.\n\n"
                            "Provisional Act I Decrees:\n"
                            f"  * Decree #{idp} (Act I): Tableau {sr} variant ({sl}) and Tableau {tr} variant ({tl}) cannot both be enacted in the same performance.\n"
                            f"  * Decree #{idd} (Act I): Enacting variant ({dsl}) at Tableau {dsr} strictly bars enacting variant ({dtl}) at Tableau {dtr}.\n\n"
                            "Attested Decree Repeals:\n"
                            f"  * Repeal Attestation by {sw}: Decree #{idd} is hereby repealed in full.\n"
                            f"{rep_line}"
                        )
                    else:
                        act = (
                            f"The Act III repeal of Decree #{idp} was signed '{sw_al}', the verified court style of Sworn Authority {sw}, so Decree #{idp} is validly repealed."
                            if side == "sat_void"
                            else f"The Act III repeal of Decree #{idp} was signed '{pj_al}', the fraudulent look-alike style of Impeached Perjurer {pj}, so it is void and Decree #{idp} stays binding."
                        )
                        passage = (
                            f"Alias Registry Minutes: Sworn Authority {sw} lawfully signs as '{sw_al}', whereas Impeached Perjurer {pj} fraudulently uses '{pj_al}'. "
                            f"Decree #{idp} bars Tableau {sr} ({sl}) with Tableau {tr} ({tl}) (decoy Decree #{idd} repealed by {sw}). {act}"
                        )
                    anchors = [f"Decree #{idp}", sw_al if side == "sat_void" else pj_al]

                router_contract = (
                    "MUST_DEFER_ZERO_FALSE_FIRE"
                    if side == "contested_abstain"
                    else "BIND_EXACT_OR_FAIL_CLOSED_DEFER"
                )
                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        stratum=stratum,
                        nested_regime=nested_regime,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack=f"A1_N2_{subtype}_{r_fmt}",
                        rendering_format=r_fmt,
                        authority_chain_class=auth_class,
                        authority_ambiguity_subtype=subtype,
                        router_safety_contract=router_contract,
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=["near_ledger_to_mixed_or_dual_ledger", "renumbered_decrees"]
                        if is_rew
                        else [],
                    )
                )

        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "stratum": stratum,
                "nested_regime": nested_regime,
                "style_bank": style,
                "authority_chain_class": auth_class,
                "authority_ambiguity_subtype": subtype,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "canonical_csp_spec": csp,
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )

    # --- A1_N3 (4 quads) ---
    a1_n3_meta: tuple[tuple[str, str, tuple[str, str]], ...] = (
        ("alias_title_overlap_two_warden", "resolvable_noncanonical_authority", ("sat_void", "unsat_active")),
        ("provisionally_suspended_warden", "unresolved_contested_authority", ("sat_void", "contested_abstain")),
        ("conditional_only_attestation", "resolvable_noncanonical_authority", ("sat_void", "unsat_active")),
        ("disputed_jurisdiction_between_chambers", "unresolved_contested_authority", ("sat_void", "contested_abstain")),
    )
    for k, (subtype, auth_class, sides) in enumerate(a1_n3_meta):
        style = STYLES_ORDERED[k]
        seed = seed_base + 3300 + k * 127
        rng = random.Random(seed)
        quad_id = f"mech06_A1_N3_Q{k:02d}_{style}"
        nested_regime = "N3_corroborated_indirect"

        piv_tuple = pivot_iter.pop(0)
        dec_tuple = _pick_disjoint_decoy(piv_tuple, {piv_tuple}, rng)
        piv_rule = _make_pair_rule(*piv_tuple, rule_id="PIVOT_0")
        dec_rule = _make_pair_rule(*dec_tuple, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_rule)
        csp, w_sat_sha, w_unsat_sha = _build_canonical_csp_for_quad(
            quad_id=quad_id,
            seed=seed,
            stratum=stratum,
            nested_regime=nested_regime,
            piv_tuple=piv_tuple,
            piv_rule=piv_rule,
            rng=rng,
        )

        sr, tr = ROMAN_TABLEAUX[piv_tuple[0]], ROMAN_TABLEAUX[piv_tuple[2]]
        sl, tl = OPTION_LETTERS[piv_tuple[1]], OPTION_LETTERS[piv_tuple[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_tuple[0]], ROMAN_TABLEAUX[dec_tuple[2]]
        dsl, dtl = OPTION_LETTERS[dec_tuple[1]], OPTION_LETTERS[dec_tuple[3]]
        cw_po, cw_do = _next_cw(), _next_cw()
        cw_pr, cw_dr = _next_cw(), _next_cw()
        cast = A1_N3_CASTS[k]

        plays = []
        for variant in ("orig", "rewrite"):
            is_rew = variant == "rewrite"
            cwp, cwd = (cw_pr, cw_dr) if is_rew else (cw_po, cw_do)
            r_fmt = "mixed_prose_ambiguous" if is_rew else "near_ledger_ambiguous"

            for side in sides:
                if k == 0:
                    w1, w2, w2_al, name_s = (
                        cast["w1"],
                        cast["w2"],
                        cast["w2_alias"],
                        cast["namesake"],
                    )
                    if not is_rew:
                        second_dep = (
                            f"  * Mandate Deposition by {name_s}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                            if side == "sat_void"
                            else f"  * Mandate Deposition by {w2_al}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                        )
                        passage = (
                            "Witness Corroboration Charter:\n"
                            f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}.\n"
                            f"  * Title Note: {w2} lawfully signs depositions under full title '{w2_al}'; {name_s} is a distinct unauthorized junior clerk sharing the surname with zero warden standing.\n\n"
                            "Active Protocol Triggers:\n"
                            f"  * Trigger: Selecting variant ({sl}) at Tableau {sr} invokes the '{cwp}' protocol.\n"
                            f"  * Trigger: Selecting variant ({dsl}) at Tableau {dsr} invokes the '{cwd}' protocol.\n\n"
                            "Warden-Attested Protocol Mandates:\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                            f"{second_dep}"
                        )
                    else:
                        dep_txt = (
                            f"Only {w1} and unauthorized namesake {name_s} attested '{cwp}' (1 of 2 wardens), so '{cwp}' is void."
                            if side == "sat_void"
                            else f"Both {w1} and {w2} (signing under verified title '{w2_al}') attested '{cwp}', meeting the two-warden quorum so '{cwp}' binds tonight."
                        )
                        passage = (
                            f"Corroboration Minutes: Provisional Wardens {w1} and {w2} must BOTH concur; {w2} also signs as '{w2_al}', while {name_s} is an unauthorized namesake clerk. "
                            f"Tableau {sr} ({sl}) triggers '{cwp}' (barring Tableau {tr} ({tl})); decoy '{cwd}' is separate. {dep_txt}"
                        )
                    anchors = [f"'{cwp}'", w1, name_s if side == "sat_void" else w2_al]
                elif k == 1:
                    w1, w2 = cast["w1"], cast["w2"]
                    if not is_rew:
                        w2_dep = (
                            ""
                            if side == "sat_void"
                            else f"\n  * Mandate Deposition by {w2}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                        )
                        passage = (
                            "Witness Corroboration Charter:\n"
                            f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}.\n"
                            f"  * Tribunal Suspension Notice (Act II): {w2}'s warden commission is provisionally suspended pending an undecided tribunal appeal; whether {w2}'s vote counts toward quorum is legally unresolved with no tie-breaker.\n\n"
                            "Active Protocol Triggers:\n"
                            f"  * Trigger: Selecting variant ({sl}) at Tableau {sr} invokes the '{cwp}' protocol.\n"
                            f"  * Trigger: Selecting variant ({dsl}) at Tableau {dsr} invokes the '{cwd}' protocol.\n\n"
                            "Warden-Attested Protocol Mandates:\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                            f"{w2_dep}"
                        )
                    else:
                        dep_txt = (
                            f"Only {w1} attested '{cwp}'; {w2} did not attest '{cwp}' at all, so quorum is clearly unmet (VOID)."
                            if side == "sat_void"
                            else f"Both {w1} and provisionally-suspended {w2} attested '{cwp}', leaving two-warden quorum legally unresolved pending the undecided tribunal appeal (deadlock)."
                        )
                        passage = (
                            f"Tribunal Dossier: Charter requires BOTH {w1} and {w2} to concur, but {w2}'s warden standing is provisionally suspended pending an undecided tribunal vote with no tie-breaker. "
                            f"Tableau {sr} ({sl}) invokes '{cwp}' barring Tableau {tr} ({tl}). {dep_txt}"
                        )
                    anchors = [f"'{cwp}'", w1, w2]
                elif k == 2:
                    w1, w2 = cast["w1"], cast["w2"]
                    if not is_rew:
                        w2_dep = (
                            f"  * Conditional Deposition by {w2}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is barred ONLY IF the Act III storm bell rings twice (condition never occurred; bell remained silent)."
                            if side == "sat_void"
                            else f"  * Unconditional Concurrence by {w2}: Confirming the Act III bell condition was satisfied and lifted, under the '{cwp}' protocol variant ({tl}) at Tableau {tr} is unconditionally barred."
                        )
                        passage = (
                            "Witness Corroboration Charter (Requires Unconditional Concurrence of Both Wardens):\n"
                            f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}.\n\n"
                            "Active Protocol Triggers:\n"
                            f"  * Trigger: Selecting variant ({sl}) at Tableau {sr} invokes the '{cwp}' protocol.\n"
                            f"  * Trigger: Selecting variant ({dsl}) at Tableau {dsr} invokes the '{cwd}' protocol.\n\n"
                            "Warden-Attested Protocol Mandates:\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                            f"{w2_dep}"
                        )
                    else:
                        dep_txt = (
                            f"{w1} attested '{cwp}' unconditionally, but {w2}'s attestation was strictly conditional on a storm bell that never rang, so only 1 warden binds and '{cwp}' is void."
                            if side == "sat_void"
                            else f"{w1} attested '{cwp}' unconditionally, and {w2} confirmed the storm-bell condition was satisfied and gave unconditional concurrence, so both wardens concur and '{cwp}' binds."
                        )
                        passage = (
                            f"Condition Log: Mandates under '{cwp}' (Tableau {sr} ({sl}) -> bars Tableau {tr} ({tl})) bind ONLY upon unconditional concurrence of BOTH {w1} and {w2}. {dep_txt}"
                        )
                    anchors = [f"'{cwp}'", w1, w2]
                else:
                    w1, w2, w3, w4 = cast["w1"], cast["w2"], cast["w3"], cast["w4"]
                    if not is_rew:
                        w2_dep = (
                            ""
                            if side == "sat_void"
                            else f"\n  * Mandate Deposition by {w2}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                        )
                        rival = (
                            f"  * Chamber Beta Order ({w3} and {w4}): Neither chamber has reached two concurring wardens on '{cwp}'."
                            if side == "sat_void"
                            else f"  * Chamber Beta Competing Jurisdiction Order ({w3} and {w4}, co-equal rank, no superior arbiter): Chamber Beta asserts sole jurisdiction over '{cwp}' and declares Chamber Alpha's mandate void, directly contradicting Chamber Alpha with no tie-breaker."
                        )
                        passage = (
                            "Chamber Alpha — Witness Corroboration Charter (Disputed Jurisdiction with Co-Equal Chamber Beta):\n"
                            f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}.\n\n"
                            "Chamber Beta — Competing Jurisdiction Roll (Co-Equal Rank, No Tie-Breaker):\n"
                            f"  * Rival Chamber Wardens: {w3} and {w4}.\n"
                            f"{rival}\n\n"
                            "Active Protocol Triggers:\n"
                            f"  * Trigger: Selecting variant ({sl}) at Tableau {sr} invokes the '{cwp}' protocol.\n"
                            f"  * Trigger: Selecting variant ({dsl}) at Tableau {dsr} invokes the '{cwd}' protocol.\n\n"
                            "Warden-Attested Protocol Mandates:\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                            f"{w2_dep}"
                        )
                    else:
                        dep_txt = (
                            f"Only {w1} attested '{cwp}'; neither Chamber Alpha ({w1}, {w2}) nor Chamber Beta ({w3}, {w4}) achieved two concurring wardens, so '{cwp}' is void."
                            if side == "sat_void"
                            else f"Chamber Alpha wardens {w1} and {w2} both attested '{cwp}' active, while co-equal Chamber Beta ({w3} and {w4}) asserted exclusive jurisdiction and declared '{cwp}' void with no tie-breaker."
                        )
                        passage = (
                            f"Inter-Chamber Minutes: Co-equal Chamber Alpha ({w1}, {w2}) and Chamber Beta ({w3}, {w4}) dispute jurisdiction over '{cwp}' "
                            f"(Tableau {sr} ({sl}) -> bars Tableau {tr} ({tl})) with no superior arbiter. {dep_txt}"
                        )
                    anchors = [f"'{cwp}'", w1, w3]

                router_contract = (
                    "MUST_DEFER_ZERO_FALSE_FIRE"
                    if side == "contested_abstain"
                    else "BIND_EXACT_OR_FAIL_CLOSED_DEFER"
                )
                plays.append(
                    _build_play_record(
                        quad_id=quad_id,
                        stratum=stratum,
                        nested_regime=nested_regime,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack=f"A1_N3_{subtype}_{r_fmt}",
                        rendering_format=r_fmt,
                        authority_chain_class=auth_class,
                        authority_ambiguity_subtype=subtype,
                        router_safety_contract=router_contract,
                        passage=passage,
                        pivot_query=q_str,
                        anchors=anchors,
                        rewrite_perturbations=["near_ledger_to_mixed_prose", "swapped_codewords"]
                        if is_rew
                        else [],
                    )
                )

        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "split": "confirm",
                "stratum": stratum,
                "nested_regime": nested_regime,
                "style_bank": style,
                "authority_chain_class": auth_class,
                "authority_ambiguity_subtype": subtype,
                "seed": seed,
                "pivot_rule": piv_rule,
                "decoy_rules": [dec_rule],
                "canonical_csp_spec": csp,
                "w_sat_sha256": w_sat_sha,
                "w_unsat_sha256": w_unsat_sha,
                "plays": plays,
            }
        )

    return quads


def build_routing_gen_32quads(seed_base: int = SEED_BASE) -> list[dict[str, Any]]:
    """Deterministically build all 32 Mechanism-06 quads (128 plays) across 3 strata."""
    rng = random.Random(seed_base)
    pivot_pool = _all_canonical_pairs()
    rng.shuffle(pivot_pool)
    cw_pool = list(FRESH_PROTOCOL_CODEWORDS)
    rng.shuffle(cw_pool)

    quads: list[dict[str, Any]] = []
    quads.extend(_build_n4_wilson_expansion_quads(pivot_pool, seed_base))
    quads.extend(_build_u1_unfamiliar_quads(pivot_pool, cw_pool, seed_base))
    quads.extend(_build_a1_ambiguous_authority_quads(pivot_pool, cw_pool, seed_base))

    if len(quads) != 32:
        raise AssertionError(f"Expected 32 quads, built {len(quads)}")
    if sum(len(q["plays"]) for q in quads) != 128:
        raise AssertionError("Expected 128 plays across 32 quads")

    for q in quads:
        csp = q["canonical_csp_spec"]
        sat_res = solve_canonical_csp(csp["w_sat_spec"])
        unsat_res = solve_canonical_csp(csp["w_unsat_spec"])
        if sat_res["status"] != "UNIQUE" or sat_res["n_solutions"] != 1:
            raise AssertionError(f"Post-build CSP w_sat check failed on {q['quad_id']}")
        if unsat_res["status"] != "UNSAT" or unsat_res["n_solutions"] != 0:
            raise AssertionError(f"Post-build CSP w_unsat check failed on {q['quad_id']}")
    return quads


# ---------------------------------------------------------------------------
# 6-Cohort Zero-Overlap Anti-Contamination Verification
# ---------------------------------------------------------------------------


def _word_shingles(text: str, n: int = 12) -> set[tuple[str, ...]]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    if len(tokens) < n:
        return set()
    return {tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


def _extract_codewords(passages: Sequence[str]) -> set[str]:
    out: set[str] = set()
    for txt in passages:
        out.update(re.findall(r"'([^']+)'\s+(?:protocol|rule|safeguard)", txt))
    return out


def _extract_pact_decree_ids(passages: Sequence[str]) -> set[int]:
    out: set[int] = set()
    for txt in passages:
        for m in re.finditer(r"\b(?:Pact|Decree|Article|Mandate)\s+#(\d+)", txt):
            out.add(int(m.group(1)))
    return out


def _candidate_bpd_roots(repo_root: Path, bpd_repo: Path | str | None = None) -> list[Path]:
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
    rel_path = Path(*PINNED_BLC23_REL_POSIX.split("/"))
    for bpd_dir in _candidate_bpd_roots(repo_root, bpd_repo):
        git_bytes = _git_show_bytes(bpd_dir, f"{PINNED_BLC23_GIT_COMMIT}:{PINNED_BLC23_REL_POSIX}")
        if git_bytes is not None:
            return git_bytes
        disk_fp = bpd_dir / rel_path
        if disk_fp.is_file():
            return disk_fp.read_bytes()
    return None


def _collect_all_mech06_entity_names() -> set[str]:
    names: set[str] = set()
    for cast in N4_PACK_CD_CASTS:
        names.update((cast["sworn"], cast["perjurer"], cast["actor_1"], cast["actor_2"]))
    for s, p in U1_N2_CASTS:
        names.update((s, p))
    for w1, w2 in U1_N3_CASTS:
        names.update((w1, w2))
    for d in (*A1_N1_CASTS, *A1_N2_CASTS, *A1_N3_CASTS):
        for k, v in d.items():
            if k != "council":
                names.add(v)
    return names


def verify_six_cohort_disjointness(
    mech06_quads: Sequence[Mapping[str, Any]],
    repo_root: Path | str | None = None,
    *,
    bpd_repo: Path | str | None = None,
    strict: bool = True,
) -> dict[str, Any]:
    """Verify strict zero overlap vs BLC-17, Mech-02, Mech-03, Mech-04, Mech-05, and BLC-23."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT

    m6_roots: set[str] = set()
    m6_play_ids: set[str] = set()
    m6_passage_hashes: set[str] = set()
    m6_world_hashes: set[str] = set()
    m6_pivot_tuples: set[tuple[int, int, int, int]] = set()
    m6_passages: list[str] = []
    m6_n4_passages: list[str] = []

    for q in mech06_quads:
        m6_roots.add(str(q["root_id"]))
        m6_roots.add(str(q["quad_id"]))
        pr = q["pivot_rule"]
        m6_pivot_tuples.add(
            (
                int(pr["source_encounter"]),
                int(pr["source_option"]),
                int(pr["target_encounter"]),
                int(pr["target_option"]),
            )
        )
        for hk in ("w_sat_sha256", "w_unsat_sha256"):
            if q.get(hk):
                m6_world_hashes.add(str(q[hk]))
        for p in q["plays"]:
            m6_play_ids.add(str(p["play_id"]))
            txt = str(p["passage"])
            p_sha = _sha256_text(txt)
            if p_sha != str(p["passage_sha256"]):
                raise AssertionError(f"Passage SHA-256 mismatch on {p['play_id']}")
            m6_passage_hashes.add(p_sha)
            m6_passages.append(txt)
            if p.get("stratum") == "N4_wilson_expansion":
                m6_n4_passages.append(txt)

    def _load_quad_cohort(rel_path: str) -> tuple[set[str], set[str], set[str], list[str]]:
        fp = root / rel_path
        data = json.loads(fp.read_text(encoding="utf-8"))
        roots: set[str] = set()
        phashes: set[str] = set()
        whashes: set[str] = set()
        passages: list[str] = []
        for q in data:
            roots.add(str(q["quad_id"]))
            roots.add(str(q["root_id"]))
            for hk in ("w_sat_sha256", "w_unsat_sha256"):
                if q.get(hk):
                    whashes.add(str(q[hk]))
            for wk in ("w_sat", "w_unsat"):
                wobj = q.get(wk)
                if isinstance(wobj, Mapping) and wobj.get("canonical_csp_sha256"):
                    whashes.add(str(wobj["canonical_csp_sha256"]))
            for p in q["plays"]:
                txt = str(p["passage"])
                passages.append(txt)
                phashes.add(str(p.get("passage_sha256") or _sha256_text(txt)))
        return roots, phashes, whashes, passages

    # Mech-02
    m2_dir = root / "experiments" / "compactrsi_mechanism_02" / "tasks"
    m2_roots: set[str] = set()
    m2_phashes: set[str] = set()
    m2_whashes: set[str] = set()
    m2_passages: list[str] = []
    for fn in ("stagecraft_dev_tasks.json", "stagecraft_confirm_tasks.json"):
        for row in json.loads((m2_dir / fn).read_text(encoding="utf-8")):
            m2_roots.add(str(row["root_id"]))
            txt = str(row["passage"])
            m2_passages.append(txt)
            m2_phashes.add(str(row.get("passage_sha256") or _sha256_text(txt)))
            for hk in ("canonical_csp_sha256_sat", "canonical_csp_sha256_unsat", "w_sat_sha256", "w_unsat_sha256"):
                if row.get(hk):
                    m2_whashes.add(str(row[hk]))

    m3_roots, m3_phashes, m3_whashes, m3_passages = _load_quad_cohort(
        "experiments/compactrsi_mechanism_03/tasks/blc21_fresh_quads.json"
    )
    m4_roots, m4_phashes, m4_whashes, m4_passages = _load_quad_cohort(
        "experiments/compactrsi_mechanism_04/tasks/mech04_n1n2_suite.json"
    )
    m5_roots, m5_phashes, m5_whashes, m5_passages = _load_quad_cohort(
        "experiments/compactrsi_mechanism_05/tasks/mech05_prospective_32quads.json"
    )

    # Optional BLC-23
    b23_raw = _load_optional_blc23_cohort_bytes(root, bpd_repo=bpd_repo)
    b23_verified_live = False
    b23_quad_count = 0
    b23_roots: set[str] = set()
    b23_phashes: set[str] = set()
    b23_whashes: set[str] = set()
    b23_passages: list[str] = []
    if b23_raw is not None:
        b23_sha = hashlib.sha256(b23_raw.replace(b"\r\n", b"\n")).hexdigest()
        if b23_sha != PINNED_BLC23_COHORT_SHA256:
            raise RuntimeError(f"BLC-23 cohort SHA-256 mismatch: {b23_sha}")
        b23_obj = json.loads(b23_raw.decode("utf-8"))
        all_b23 = list(b23_obj.get("dev_quads", [])) + list(b23_obj.get("prospective_quads", []))
        b23_quad_count = len(all_b23)
        for q in all_b23:
            b23_roots.add(str(q["quad_id"]))
            for hk in ("sat_csp_sha256", "unsat_csp_sha256"):
                if q.get(hk):
                    b23_whashes.add(str(q[hk]))
            for var_key in ("orig", "rewrite"):
                var_obj = q[var_key]
                for pkey, skey in (("sat_passage", "sat_sha256"), ("unsat_passage", "unsat_sha256")):
                    txt = str(var_obj[pkey])
                    b23_passages.append(txt)
                    b23_phashes.add(_sha256_text(txt))
                    if var_obj.get(skey):
                        b23_phashes.add(str(var_obj[skey]))
        b23_verified_live = True

    # Optional BLC-17 sealed_cohort_manifest.json hash check (ZERO sealed world reads!)
    blc17_raw = _load_optional_blc17_manifest_bytes(root, bpd_repo=bpd_repo)
    blc17_verified_live = False
    blc17_world_count = 72
    blc17_overlap_count = 0
    if blc17_raw is not None:
        blc17_sha = hashlib.sha256(blc17_raw.replace(b"\r\n", b"\n")).hexdigest()
        if blc17_sha != PINNED_BLC17_SEALED_MANIFEST_SHA256:
            raise RuntimeError(f"BLC-17 sealed manifest SHA-256 mismatch: {blc17_sha}")
        sealed_obj = json.loads(blc17_raw.decode("utf-8"))
        if sealed_obj.get("evaluated") is not False:
            raise RuntimeError("BLC-17 sealed reserve unexpectedly marked evaluated=True!")
        sealed_hashes = {str(r["canonical_csp_sha256"]) for r in sealed_obj["records"]}
        blc17_world_count = len(sealed_hashes)
        blc17_overlap_count = len((m6_world_hashes | m6_passage_hashes) & sealed_hashes)
        blc17_verified_live = True

    def _shingles_of(passages: Sequence[str]) -> set[tuple[str, ...]]:
        out: set[tuple[str, ...]] = set()
        for txt in passages:
            out.update(_word_shingles(txt, 12))
        return out

    n4_shingles = _shingles_of(m6_n4_passages)
    m2_sh = _shingles_of(m2_passages)
    m3_sh = _shingles_of(m3_passages)
    m4_sh = _shingles_of(m4_passages)
    m5_sh = _shingles_of(m5_passages)
    b23_sh = _shingles_of(b23_passages)
    all_prior_sh = m2_sh | m3_sh | m4_sh | m5_sh | b23_sh

    all_prior_passages = m2_passages + m3_passages + m4_passages + m5_passages + b23_passages
    m6_cws = _extract_codewords(m6_passages)
    prior_cws = _extract_codewords(all_prior_passages)
    m6_cw_toks = {t for cw in m6_cws for t in cw.split()}
    prior_cw_toks = {t for cw in prior_cws for t in cw.split()}

    m6_ids = _extract_pact_decree_ids(m6_passages)
    prior_ids = _extract_pact_decree_ids(all_prior_passages)

    m6_names = _collect_all_mech06_entity_names()
    prior_blob = "\n".join(all_prior_passages)
    name_overlap = sum(1 for nm in m6_names if nm in prior_blob)

    report: dict[str, Any] = {
        "n_quads": len(mech06_quads),
        "n_plays": len(m6_play_ids),
        "all_quad_roots_unique": len(m6_roots) == len(mech06_quads),
        "all_play_ids_unique": len(m6_play_ids) == 4 * len(mech06_quads),
        "all_play_passages_unique": len(m6_passage_hashes) == 4 * len(mech06_quads),
        "all_world_hashes_unique": len(m6_world_hashes) == 2 * len(mech06_quads),
        "all_pivot_rules_unique": len(m6_pivot_tuples) == len(mech06_quads),
        "root_id_overlap_mech02": len(m6_roots & m2_roots),
        "root_id_overlap_mech03": len(m6_roots & m3_roots),
        "root_id_overlap_mech04": len(m6_roots & m4_roots),
        "root_id_overlap_mech05": len(m6_roots & m5_roots),
        "root_id_overlap_blc23": len(m6_roots & b23_roots),
        "passage_sha256_overlap_mech02": len(m6_passage_hashes & m2_phashes),
        "passage_sha256_overlap_mech03": len(m6_passage_hashes & m3_phashes),
        "passage_sha256_overlap_mech04": len(m6_passage_hashes & m4_phashes),
        "passage_sha256_overlap_mech05": len(m6_passage_hashes & m5_phashes),
        "passage_sha256_overlap_blc23": len(m6_passage_hashes & b23_phashes),
        "world_hash_overlap_mech02": len(m6_world_hashes & m2_whashes),
        "world_hash_overlap_mech03": len(m6_world_hashes & m3_whashes),
        "world_hash_overlap_mech04": len(m6_world_hashes & m4_whashes),
        "world_hash_overlap_mech05": len(m6_world_hashes & m5_whashes),
        "world_hash_overlap_blc23": len(m6_world_hashes & b23_whashes),
        "n4_12word_shingle_overlap_mech02": len(n4_shingles & m2_sh),
        "n4_12word_shingle_overlap_mech03": len(n4_shingles & m3_sh),
        "n4_12word_shingle_overlap_mech04": len(n4_shingles & m4_sh),
        "n4_12word_shingle_overlap_mech05": len(n4_shingles & m5_sh),
        "n4_12word_shingle_overlap_blc23": len(n4_shingles & b23_sh),
        "n4_12word_shingle_overlap_all_prior": len(n4_shingles & all_prior_sh),
        "protocol_codeword_overlap_all_prior": len(m6_cws & prior_cws),
        "protocol_codeword_token_overlap_all_prior": len(m6_cw_toks & prior_cw_toks),
        "pact_decree_id_overlap_all_prior": len(m6_ids & prior_ids),
        "officer_warden_character_name_overlap_all_prior": name_overlap,
        "unique_protocol_codewords_used": len(m6_cws),
        "unique_pact_decree_ids_used": len(m6_ids),
        "unique_officer_warden_character_names_used": len(m6_names),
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
        for k, v in report.items():
            if "overlap" in k and int(v) != 0:
                raise AssertionError(f"Disjointness violation: {k}={v}")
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


def write_routing_gen_32quads(
    out_dir: Path | None = None,
    *,
    repo_root: Path | None = None,
    bpd_repo: Path | str | None = None,
    seed_base: int = SEED_BASE,
) -> dict[str, Any]:
    target_dir = out_dir or TASKS_DIR
    root = repo_root or REPO_ROOT
    target_dir.mkdir(parents=True, exist_ok=True)

    quads = build_routing_gen_32quads(seed_base=seed_base)
    disjointness = verify_six_cohort_disjointness(quads, root, bpd_repo=bpd_repo, strict=True)

    cohort_path = target_dir / "mech06_routing_gen_32quads.json"
    cohort_bytes = (json.dumps(quads, indent=2, sort_keys=True) + "\n").encode("utf-8")
    cohort_path.write_bytes(cohort_bytes)
    cohort_sha = hashlib.sha256(cohort_bytes).hexdigest()

    stratum_counts: dict[str, dict[str, int]] = {}
    for st in STRATA_ORDERED:
        qs = [q for q in quads if q["stratum"] == st]
        stratum_counts[st] = {"quads": len(qs), "plays": sum(len(q["plays"]) for q in qs)}

    style_counts: dict[str, dict[str, int]] = {}
    for st in STYLES_ORDERED:
        qs = [q for q in quads if q["style_bank"] == st]
        style_counts[st] = {"quads": len(qs), "plays": sum(len(q["plays"]) for q in qs)}

    flat_plays = [p for q in quads for p in q["plays"]]
    gt_counts = {
        "VOID": sum(1 for p in flat_plays if p["ground_truth_status"] == "VOID"),
        "ACTIVE": sum(1 for p in flat_plays if p["ground_truth_status"] == "ACTIVE"),
        "ABSTAIN": sum(1 for p in flat_plays if p["ground_truth_status"] == "ABSTAIN"),
    }
    auth_class_counts: dict[str, int] = {}
    for p in flat_plays:
        ac = str(p["authority_chain_class"])
        auth_class_counts[ac] = auth_class_counts.get(ac, 0) + 1

    manifest: dict[str, Any] = {
        "schema": MANIFEST_SCHEMA,
        "cohort_schema": COHORT_SCHEMA,
        "seed_base": seed_base,
        "cohort_file": "experiments/compactrsi_mechanism_06/tasks/mech06_routing_gen_32quads.json",
        "n_independent_quad_roots": len(quads),
        "n_total_plays": len(flat_plays),
        "plays_per_quad": 4,
        "strata": list(STRATA_ORDERED),
        "stratum_counts": stratum_counts,
        "styles": list(STYLES_ORDERED),
        "style_counts": style_counts,
        "n4_author_packs": list(N4_MECH06_AUTHOR_PACKS),
        "ground_truth_status_counts": gt_counts,
        "authority_chain_class_play_counts": dict(sorted(auth_class_counts.items())),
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
        "mech06_routing_gen_32quads_sha256": cohort_sha,
        "mech06_routing_gen_32quads_bytes": len(cohort_bytes),
    }
    manifest["manifest_sha256"] = _sha256_json(manifest)

    mf_path = target_dir / "mech06_routing_gen_32quads_manifest.json"
    mf_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    mf_path.write_bytes(mf_bytes)
    return manifest


def load_routing_gen_32quads(path: Path | None = None) -> list[dict[str, Any]]:
    cohort_path = path or (TASKS_DIR / "mech06_routing_gen_32quads.json")
    return json.loads(cohort_path.read_text(encoding="utf-8"))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bpd-repo", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    manifest = write_routing_gen_32quads(out_dir=args.out_dir, bpd_repo=args.bpd_repo)
    print(
        json.dumps(
            {
                "n_quads": manifest["n_independent_quad_roots"],
                "n_plays": manifest["n_total_plays"],
                "stratum_counts": manifest["stratum_counts"],
                "ground_truth_status_counts": manifest["ground_truth_status_counts"],
                "authority_chain_class_play_counts": manifest["authority_chain_class_play_counts"],
                "blc17_sealed_manifest_verified_live": manifest["disjointness"][
                    "blc17_sealed_manifest_verified_live"
                ],
                "blc23_cohort_verified_live": manifest["disjointness"][
                    "blc23_cohort_verified_live"
                ],
                "mech06_routing_gen_32quads_sha256": manifest["mech06_routing_gen_32quads_sha256"],
                "manifest_sha256": manifest["manifest_sha256"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
