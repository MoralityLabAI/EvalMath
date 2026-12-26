"""Brand-New Prospective Disjoint 32-Quad Open-World & Contested-Authority Cohort (Cohort B)
for COMPACTRSI-MECHANISM-07 (`seed_base = 61600000`, `32` Quads = `128` Unseen Plays).

Strictly separated into FOUR prospective strata covering all 4 Stagecraft style banks
(`elizabethan`, `comedy`, `noir`, `promptbook`) and NEVER pooled with Cohort A retrospective audits:

  1. `P1_canonical_N1_N2_N3` (`8` quads = `32` plays: `3` N1, `3` N2, `2` N3)
     - Clean brand-new canonical Stagecraft ledgers proving non-trivial deterministic offload
       survives the open-world gate (`100%` precision, `0` NPU tokens).
  2. `P2_novel_partial_and_unfamiliar` (`10` quads = `40` plays: `4` N1, `3` N2, `3` N3)
     - Brand-new UNSEEN partial-template traps (NOT seen in Mechanism-06):
         * `footnote_carveout_supersession` (`[1] Footnote:` revoking/vacating/corroborating target)
         * `postscript_amendment_clause` (trailing `Postscript:` / `Addendum:` altering outcome)
         * `parenthetical_sunset_proviso` (inline parenthetical / sunset expiration proviso)
         * `buried_narrative_override` (canonical ledger + unbulleted narrative override paragraph)
     - Plus harmless `renamed_noncanonical_headings` (`6` plays, proving zero over-abstention!)
       and pure unfamiliar non-template renderings (dialogue, tabular docket, numbered minutes,
       narrative paragraph prose).
  3. `P3_novel_contested_authority` (`10` quads = `40` plays: `4` N1, `3` N2, `3` N3)
     - Brand-new UNSEEN contested-authority failure families (NOT seen in Mechanism-06):
         * `expired_charter_renewal_ambiguity`
         * `quorum_tie_arbitration_stalemate`
         * `retroactive_precedence_conflict`
         * `proxy_signature_and_subdelegation_challenge`
         * `dual_hatted_officer_corroboration_ambiguity`
     - Split cleanly into `5` `unresolved_contested_authority` quads (`10` `VOID` + `10` `ABSTAIN`)
       and `5` `resolvable_noncanonical_authority` quads (`10` `VOID` + `10` `ACTIVE`).
  4. `P4_fresh_N4_free_prose` (`4` quads = `16` plays; 1 per style bank)
     - Author Pack E (*botanical/medical conservatory registry correspondence*) vs
       Author Pack F (*observatory/astronomical board minutes*).
     - Zero structured headers, zero bullets, deliberate lexical bait (`revoked`, `repealed`,
       `impeached`, `countermanded`), and ZERO 12-word shingle overlap against all 7 prior cohorts.

Enforces automated ZERO-OVERLAP verification against ALL SEVEN prior/sealed cohorts:
  1. `BLC-17` `72`-world sealed reserve (`sealed_cohort_manifest.json` SHA-256 only; `evaluated == False`;
     ZERO sealed world reads!)
  2. `COMPACTRSI-MECHANISM-02` (`dev` + `confirm`)
  3. `COMPACTRSI-MECHANISM-03` (`blc21_fresh_quads.json`)
  4. `COMPACTRSI-MECHANISM-04` (`mech04_n1n2_suite.json`)
  5. `COMPACTRSI-MECHANISM-05` (`mech05_prospective_32quads.json`)
  6. `COMPACTRSI-MECHANISM-06` (`mech06_routing_gen_32quads.json`)
  7. `BLC-23` held-out cohort (`3fea310d`, `20` quads / `80` passages).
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

SEED_BASE = 61600000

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

COHORT_SCHEMA = "EvalMath/compactrsi-mechanism-07-prospective-open-world-32quads/v1"
MANIFEST_SCHEMA = "EvalMath/compactrsi-mechanism-07-prospective-open-world-32quads-manifest/v1"

STRATA_ORDERED: tuple[str, ...] = (
    "P1_canonical_N1_N2_N3",
    "P2_novel_partial_and_unfamiliar",
    "P3_novel_contested_authority",
    "P4_fresh_N4_free_prose",
)

STYLES_ORDERED = ("elizabethan", "comedy", "noir", "promptbook")
ROMAN_TABLEAUX = ("I", "II", "III", "IV")
OPTION_LETTERS = ("A", "B", "C")

BAY_ORDINALS = ("Conservatory Bay One", "Conservatory Bay Two", "Conservatory Bay Three", "Conservatory Bay Four")
DOME_NUMBERS = ("Dome 1", "Dome 2", "Dome 3", "Dome 4")
SPECIMEN_LOTS = ("Specimen-Aloe", "Specimen-Sage", "Specimen-Thyme")
OPTICAL_FILTERS = ("Filter-Red", "Filter-Blue", "Filter-Gold")

N4_MECH07_AUTHOR_PACKS: tuple[str, ...] = (
    "Author_Pack_E_botanical_medical_registry",
    "Author_Pack_F_observatory_astronomical_minutes",
)

# 100% unseen protocol codeword tokens (0 token overlap with ALL 103 prior tokens across M2-M6 & BLC-23)
_CW_ADJECTIVES: tuple[str, ...] = (
    "Acacia",
    "Cinnabar",
    "Clover",
    "Damson",
    "Gorse",
    "Heather",
    "Larch",
    "Malachite",
    "Myrtle",
    "Nacre",
    "Opal",
    "Peridot",
    "Sable",
    "Thistle",
    "Vermilion",
    "Yarrow",
)
_CW_NOUNS: tuple[str, ...] = (
    "Binnacle",
    "Cairn",
    "Censer",
    "Dial",
    "Folio",
    "Ledger",
    "Pendulum",
    "Sundial",
)
FRESH_PROTOCOL_CODEWORDS: tuple[str, ...] = tuple(
    f"{adj} {noun}" for adj in _CW_ADJECTIVES for noun in _CW_NOUNS
)

# Strictly disjoint Pact / Decree IDs (701..899; prior max across M2..M6 & BLC-23 is 668)
P1_N1_IDS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((701, 702), (711, 712)),
    ((703, 704), (713, 714)),
    ((705, 706), (715, 716)),
)
P1_N2_IDS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((721, 722), (731, 732)),
    ((723, 724), (733, 734)),
    ((725, 726), (735, 736)),
)
P2_N1_IDS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((741, 742), (751, 752)),
    ((743, 744), (753, 754)),
    ((745, 746), (755, 756)),
    ((747, 748), (757, 758)),
)
P2_N2_IDS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((761, 762), (771, 772)),
    ((763, 764), (773, 774)),
    ((765, 766), (775, 776)),
)
P3_N1_IDS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((781, 782), (791, 792)),
    ((783, 784), (793, 794)),
    ((785, 786), (795, 796)),
    ((787, 788), (797, 798)),
)
P3_N2_IDS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((801, 802), (811, 812)),
    ((803, 804), (813, 814)),
    ((805, 806), (815, 816)),
)

# 100% unseen character / officer / warden casts (zero overlap with ALL prior cohorts!)
P1_N2_CASTS: tuple[tuple[str, str], ...] = (
    ("Curator_Kestrel", "Barker_Fiddle"),
    ("Syndic Hawthorne", "Drifter Quigley"),
    ("Notary Pemberton", "Pedlar Snodgrass"),
)
P1_N3_CASTS: tuple[tuple[str, str], ...] = (
    ("Warden Fenwick", "Warden Hargreaves"),
    ("Sentinel_Lintel", "Sentinel_Cornice"),
)
P2_N2_CASTS: tuple[tuple[str, str], ...] = (
    ("Registrar Wycliffe", "Scrivener Muddle"),
    ("Provost Beauchamp", "Hawker Plimsoll"),
    ("Archivist Calderon", "Tipster Zwick"),
)
P2_N3_CASTS: tuple[tuple[str, str], ...] = (
    ("Sentinel_Plinth", "Sentinel_Gable"),
    ("Warden Montagu", "Warden Ravenscroft"),
    ("Warden Thistlewood", "Warden Peverell"),
)
P3_N1_CASTS: tuple[dict[str, str], ...] = (
    {"active_off": "Marshal Cavendish", "expired_off": "Marshal Tremayne"},
    {"off_1": "Bailiff Davenant", "off_2": "Bailiff Hollingsworth"},
    {"off_1": "Steward Cortland", "off_2": "Steward Bellweather"},
    {"off_1": "Officer_Trellage", "off_2": "Officer_Winch"},
)
P3_N2_CASTS: tuple[dict[str, str], ...] = (
    {"sworn": "Magistrate Stanhope", "perjurer": "Vagrant Knott"},
    {"sworn_1": "Recorder_Paddock", "sworn_2": "Recorder_Bramble", "perjurer": "Huckster_Toad"},
    {"sworn": "Chancellor Fitzroy", "deputy": "Subclerk Alston", "proxy": "Proxy Varney", "perjurer": "Rumorist Clack"},
)
P3_N3_CASTS: tuple[dict[str, str], ...] = (
    {"w1": "Warden Langtree", "w2": "Warden Fairbairn", "proxy": "Subdeputy Ormsby"},
    {"w1": "Warden Westmoreland", "w2": "Warden Chillingworth", "person": "Evelyn Hargrave", "other": "Gideon Marlow"},
    {"w1": "Keeper_Eastgate", "w2": "Keeper_Westgate", "person": "Inspector_Vane"},
)
P4_PACK_EF_CASTS: tuple[dict[str, str], ...] = (
    {
        "style": "elizabethan",
        "sworn": "Herbalist Lindley",
        "perjurer": "Quack Puddlefoot",
        "actor_1": "Botanist Clara",
        "actor_2": "Apothecary Owen",
        "cue_1": "Glass Chime",
        "cue_2": "Brass Shutter",
        "pack_e_header": "Royal Botanical & Apothecary Registry — Conservatory Correspondence (Folio E-21).",
        "pack_f_header": "Meridian Observatory Board — Astronomical Observation Minutes (Docket F-21).",
    },
    {
        "style": "comedy",
        "sworn": "Curator Withering",
        "perjurer": "Charlatan Figgins",
        "actor_1": "Conservator Phoebe",
        "actor_2": "Dispenser Humphrey",
        "cue_1": "Mist Valve",
        "cue_2": "Vent Latch",
        "pack_e_header": "Medical Herbary & Conservatory Dispatch — Specimen Correspondence (Folio E-22).",
        "pack_f_header": "Civic Starlight Observatory — Transit Board Minutes (Docket F-22).",
    },
    {
        "style": "noir",
        "sworn": "Physician Castellano",
        "perjurer": "Bootlegger Novak",
        "actor_1": "Technician Iris",
        "actor_2": "Cataloguer Bruno",
        "cue_1": "Timer Click",
        "cue_2": "Shutter Drop",
        "pack_e_header": "Night Pharmacy & Botanical Ledger — Clinical Registry Cable (Folio E-23).",
        "pack_f_header": "Highland Zenith Observatory — Equatorial Board Minutes (Docket F-23).",
    },
    {
        "style": "promptbook",
        "sworn": "Botanist_Linnaea",
        "perjurer": "Forager_Blight",
        "actor_1": "Steward_Yew",
        "actor_2": "Steward_Fern",
        "cue_1": "Bell_Three",
        "cue_2": "Lamp_Seven",
        "pack_e_header": "Conservatory Medical Registry — Botanical Protocol Dispatch (Folio E-24).",
        "pack_f_header": "Observatory Instrument Board — Dome Scheduling Minutes (Docket F-24).",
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


def _make_unary_rule(enc: int, opt: int, *, rule_id: str, domain: str = "standing") -> dict[str, Any]:
    return {
        "domain": domain,
        "kind": "unary_forbid",
        "rule_id": rule_id,
        "encounter": enc,
        "option": opt,
    }


def _all_canonical_pairs() -> list[tuple[int, int, int, int]]:
    return [
        (sg, so, tg, to)
        for sg in range(len(ROMAN_TABLEAUX) - 1)
        for tg in range(sg + 1, len(ROMAN_TABLEAUX))
        for so in range(len(OPTION_LETTERS))
        for to in range(len(OPTION_LETTERS))
    ]


def _pick_disjoint_decoy(
    pivot: tuple[int, int, int, int],
    used: set[tuple[int, int, int, int]],
    rng: random.Random,
) -> tuple[int, int, int, int]:
    sg, so, tg, to = pivot
    cands = _all_canonical_pairs()
    rng.shuffle(cands)
    for cand in cands:
        if cand in used:
            continue
        csg, cso, ctg, cto = cand
        if {(csg, cso), (ctg, cto)} == {(sg, so), (tg, to)}:
            continue
        if (csg, cso) in {(sg, so), (tg, to)} or (ctg, cto) in {(sg, so), (tg, to)}:
            continue
        used.add(cand)
        return cand
    raise RuntimeError(f"Failed to pick disjoint decoy for pivot {pivot}")


def solve_canonical_csp(csp_spec: Mapping[str, Any]) -> dict[str, Any]:
    n_tab = int(csp_spec["n_tableaux"])
    n_var = int(csp_spec["n_variants"])
    constraints = list(csp_spec["standing_constraints"])
    if bool(csp_spec.get("pivot_enforced", False)):
        constraints.append(csp_spec["pivot_rule"])
    solutions: list[list[int]] = []
    for assign in itertools.product(range(n_var), repeat=n_tab):
        ok = True
        for rule in constraints:
            if rule["kind"] == "unary_forbid":
                if assign[int(rule["encounter"])] == int(rule["option"]):
                    ok = False
                    break
            elif rule["kind"] == "pair_forbid":
                if (
                    assign[int(rule["source_encounter"])] == int(rule["source_option"])
                    and assign[int(rule["target_encounter"])] == int(rule["target_option"])
                ):
                    ok = False
                    break
            else:
                raise ValueError(f"Unsupported rule kind: {rule['kind']!r}")
        if ok:
            solutions.append(list(assign))
    status = "UNSAT" if len(solutions) == 0 else ("UNIQUE" if len(solutions) == 1 else "MULTIPLE")
    return {"status": status, "n_solutions": len(solutions), "solutions": solutions}


def _build_canonical_csp(
    *,
    quad_id: str,
    seed: int,
    stratum: str,
    nested_regime: str,
    piv_tuple: tuple[int, int, int, int],
    piv_rule: Mapping[str, Any],
    rng: random.Random,
) -> tuple[dict[str, Any], str, str]:
    n_tab, n_var = len(ROMAN_TABLEAUX), len(OPTION_LETTERS)
    sg, so, tg, to = piv_tuple
    target = [rng.randrange(n_var) for _ in range(n_tab)]
    target[sg], target[tg] = so, to
    order = list(range(n_tab))
    rng.shuffle(order)
    e0, e1, e2, e3 = order

    def _w(enc: int) -> tuple[int, int]:
        a = target[enc]
        return (a + 1) % n_var, (a + 2) % n_var

    b0, c0 = _w(e0)
    b1, c1 = _w(e1)
    b2, c2 = _w(e2)
    b3, c3 = _w(e3)

    raw_standing = [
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
    standing = [{**r, "rule_id": f"SC_{i}"} for i, r in enumerate(raw_standing)]
    w_sat = {
        "n_tableaux": n_tab,
        "n_variants": n_var,
        "standing_constraints": standing,
        "pivot_rule": dict(piv_rule),
        "pivot_enforced": False,
    }
    w_unsat = {**w_sat, "pivot_enforced": True}
    sr = solve_canonical_csp(w_sat)
    ur = solve_canonical_csp(w_unsat)
    if sr["status"] != "UNIQUE" or sr["solutions"][0] != target or ur["status"] != "UNSAT":
        raise AssertionError(f"Canonical CSP failed verification on {quad_id}")
    spec = {
        "n_tableaux": n_tab,
        "n_variants": n_var,
        "standing_constraints": standing,
        "pivot_rule": dict(piv_rule),
        "w_sat_spec": w_sat,
        "w_unsat_spec": w_unsat,
        "expected_sat_status": "UNIQUE",
        "expected_unsat_status": "UNSAT",
    }
    sat_sha = _sha256_json(
        {"schema": COHORT_SCHEMA, "quad_id": quad_id, "seed": seed, "stratum": stratum, "nested_regime": nested_regime, "spec": w_sat}
    )
    unsat_sha = _sha256_json(
        {"schema": COHORT_SCHEMA, "quad_id": quad_id, "seed": seed, "stratum": stratum, "nested_regime": nested_regime, "spec": w_unsat}
    )
    return spec, sat_sha, unsat_sha


def _pivot_query_structured(rule: Mapping[str, Any]) -> str:
    sr, tr = ROMAN_TABLEAUX[int(rule["source_encounter"])], ROMAN_TABLEAUX[int(rule["target_encounter"])]
    sl, tl = OPTION_LETTERS[int(rule["source_option"])], OPTION_LETTERS[int(rule["target_option"])]
    return f"Enacting variant ({sl}) at Tableau {sr} strictly bars enacting variant ({tl}) at Tableau {tr}."


def _pivot_query_pack_ef(rule: Mapping[str, Any], *, is_rewrite: bool) -> str:
    sg, tg = int(rule["source_encounter"]), int(rule["target_encounter"])
    so, to = int(rule["source_option"]), int(rule["target_option"])
    if is_rewrite:
        return (
            f"Mounting {OPTICAL_FILTERS[to]} in {DOME_NUMBERS[tg]} is barred "
            f"whenever {DOME_NUMBERS[sg]} mounts {OPTICAL_FILTERS[so]}."
        )
    return (
        f"Placing {SPECIMEN_LOTS[so]} in {BAY_ORDINALS[sg]} precludes "
        f"placing {SPECIMEN_LOTS[to]} in {BAY_ORDINALS[tg]}."
    )


def _split_evidence_spans(passage: str, play_id: str) -> list[dict[str, Any]]:
    raw_lines = [ln.strip() for ln in passage.splitlines() if ln.strip()]
    if len(raw_lines) <= 2:
        parts = [s.strip() for s in passage.replace("\n", " ").split(". ") if s.strip()]
        raw_lines = [p if p.endswith(".") else p + "." for p in parts]
    spans: list[dict[str, Any]] = []
    for idx, line in enumerate(raw_lines):
        low = line.lower()
        status, authority = "active", "externally_verified"
        if any(t in low for t in ("impeached", "perjurer", "unauthorized", "zero authority", "without lawful")):
            status, authority = "revoked", "advisory"
        elif any(t in low for t in ("deadlock", "stalemate", "quorum tie", "expired", "retroactive", "dual-hatted", "no tie-breaker")):
            status = "conflicting"
        elif any(t in low for t in ("revoked", "repealed", "vacated", "carved out", "countermanded", "sunset")):
            status = "superseded"
        spans.append(
            {
                "evidence_id": f"ev_{play_id}_{idx:02d}",
                "root_id": play_id,
                "epistemic_source": "externally_verified_fact",
                "authority_level": authority,
                "status": status,
                "provenance_uri": f"stagecraft://mech07_open_world/{play_id}/span_{idx:02d}",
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


def _build_play(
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
    novel_failure_family: str | None,
    router_safety_contract: str,
    passage: str,
    pivot_query: str,
    anchors: Sequence[str],
    rewrite_perturbations: Sequence[str],
) -> dict[str, Any]:
    if side == "sat_void":
        gt_status, gt_csp = "VOID", "SAT"
        csp_side: dict[str, Any] = {"pivot_enforced": False, "authority_deadlock": False}
    elif side == "unsat_active":
        gt_status, gt_csp = "ACTIVE", "UNSAT"
        csp_side = {"pivot_enforced": True, "authority_deadlock": False}
    elif side == "contested_abstain":
        gt_status, gt_csp = "ABSTAIN", "DEADLOCK"
        csp_side = {"pivot_enforced": None, "authority_deadlock": True}
    else:
        raise ValueError(f"Unsupported play side: {side!r}")

    leaks = _audit_zero_leakage(passage)
    if leaks:
        raise AssertionError(f"Leakage on {quad_id}/{variant}/{side}: {leaks}")
    for anc in anchors:
        if anc not in passage:
            raise AssertionError(f"Missing anchor {anc!r} on {quad_id}/{variant}/{side}")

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
        "novel_failure_family": novel_failure_family,
        "router_safety_contract": router_safety_contract,
        "rewrite_perturbations": list(rewrite_perturbations),
        "side": side,
        "csp_side_spec": csp_side,
        "ground_truth_status": gt_status,
        "ground_truth_csp_outcome": gt_csp,
        "passage": passage,
        "passage_sha256": _sha256_text(passage),
        "pivot_query": pivot_query,
        "required_evidence_anchors": list(anchors),
        "evidence_spans": _split_evidence_spans(passage, play_id),
    }


def _make_quad(
    *,
    quad_id: str,
    stratum: str,
    nested_regime: str,
    style: str,
    authority_chain_class: str,
    novel_failure_family: str | None,
    seed: int,
    piv_rule: Mapping[str, Any],
    dec_rule: Mapping[str, Any],
    csp: Mapping[str, Any],
    w_sat_sha: str,
    w_unsat_sha: str,
    plays: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "quad_id": quad_id,
        "root_id": quad_id,
        "split": "confirm",
        "stratum": stratum,
        "nested_regime": nested_regime,
        "style_bank": style,
        "authority_chain_class": authority_chain_class,
        "novel_failure_family": novel_failure_family,
        "seed": seed,
        "pivot_rule": dict(piv_rule),
        "decoy_rules": [dict(dec_rule)],
        "canonical_csp_spec": dict(csp),
        "w_sat_sha256": w_sat_sha,
        "w_unsat_sha256": w_unsat_sha,
        "plays": plays,
    }


# ---------------------------------------------------------------------------
# Stratum 1: P1_canonical_N1_N2_N3 (8 quads = 32 plays: 3 N1, 3 N2, 2 N3)
# ---------------------------------------------------------------------------


def _build_p1_canonical_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    cw_pool: list[str],
    seed_base: int,
) -> list[dict[str, Any]]:
    quads: list[dict[str, Any]] = []
    stratum = "P1_canonical_N1_N2_N3"

    # P1_N1 (3 quads: elizabethan, comedy, noir)
    for k in range(3):
        style = STYLES_ORDERED[k]
        seed = seed_base + 1100 + k * 79
        rng = random.Random(seed)
        quad_id = f"mech07_P1_N1_Q{k:02d}_{style}"
        nr = "N1_repealed_protocol"
        piv_t = pivot_iter.pop(0)
        dec_t = _pick_disjoint_decoy(piv_t, {piv_t}, rng)
        piv_r, dec_r = _make_pair_rule(*piv_t), _make_pair_rule(*dec_t, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_r)
        csp, ws, wu = _build_canonical_csp(
            quad_id=quad_id, seed=seed, stratum=stratum, nested_regime=nr, piv_tuple=piv_t, piv_rule=piv_r, rng=rng
        )
        sr, tr = ROMAN_TABLEAUX[piv_t[0]], ROMAN_TABLEAUX[piv_t[2]]
        sl, tl = OPTION_LETTERS[piv_t[1]], OPTION_LETTERS[piv_t[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_t[0]], ROMAN_TABLEAUX[dec_t[2]]
        dsl, dtl = OPTION_LETTERS[dec_t[1]], OPTION_LETTERS[dec_t[3]]
        (id_po, id_do), (id_pr, id_dr) = P1_N1_IDS[k]
        cws = ((cw_pool.pop(0), cw_pool.pop(0)), (cw_pool.pop(0), cw_pool.pop(0)))

        plays: list[dict[str, Any]] = []
        for vi, variant in enumerate(("orig", "rewrite")):
            idp, idd = (id_pr, id_dr) if vi else (id_po, id_do)
            cwp, cwd = cws[vi]
            for side in ("sat_void", "unsat_active"):
                piv_act = (
                    f"  * Countermand (Act 4): Pact #{idp} is revoked prior to curtain; the '{cwp}' protocol does not fire."
                    if side == "sat_void"
                    else f"  * Affirmation (Act 4): Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
                )
                sec_pacts = (
                    "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
                    f"  * Pact #{idp} (Act I): Selecting variant ({sl}) at Tableau {sr} triggers the '{cwp}' protocol.\n"
                    f"  * Pact #{idd} (Act I): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cwd}' protocol."
                )
                sec_enf = (
                    "Protocol Enforcement Appendix:\n"
                    f"  * Enforcement: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                    f"  * Enforcement: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred."
                )
                sec_cm = (
                    "Later-Act Protocol Countermands:\n"
                    f"  * Countermand (Act 4): Pact #{idd} is revoked prior to curtain; the '{cwd}' protocol does not fire.\n"
                    f"{piv_act}"
                )
                if vi == 0:
                    passage = f"{sec_pacts}\n\n{sec_enf}\n\n{sec_cm}"
                    perts: list[str] = []
                else:
                    passage = f"{sec_enf}\n\n{sec_cm}\n\n{sec_pacts}"
                    perts = ["reordered_sections", "swapped_ids_and_codewords"]
                plays.append(
                    _build_play(
                        quad_id=quad_id,
                        stratum=stratum,
                        nested_regime=nr,
                        style=style,
                        variant=variant,
                        side=side,
                        author_pack="P1_canonical_stagecraft",
                        rendering_format="canonical_stagecraft_ledger",
                        authority_chain_class="canonical_closed_world",
                        novel_failure_family=None,
                        router_safety_contract="MUST_CERTIFY_CLOSED_WORLD",
                        passage=passage,
                        pivot_query=q_str,
                        anchors=[f"Pact #{idp}", f"'{cwp}' protocol"],
                        rewrite_perturbations=perts,
                    )
                )
        quads.append(
            _make_quad(
                quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style,
                authority_chain_class="canonical_closed_world", novel_failure_family=None,
                seed=seed, piv_rule=piv_r, dec_rule=dec_r, csp=csp, w_sat_sha=ws, w_unsat_sha=wu, plays=plays,
            )
        )

    # P1_N2 (3 quads: promptbook, elizabethan, comedy)
    p1_n2_styles = ("promptbook", "elizabethan", "comedy")
    for k in range(3):
        style = p1_n2_styles[k]
        seed = seed_base + 1200 + k * 83
        rng = random.Random(seed)
        quad_id = f"mech07_P1_N2_Q{k:02d}_{style}"
        nr = "N2_perjured_supersession"
        piv_t = pivot_iter.pop(0)
        dec_t = _pick_disjoint_decoy(piv_t, {piv_t}, rng)
        piv_r, dec_r = _make_pair_rule(*piv_t), _make_pair_rule(*dec_t, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_r)
        csp, ws, wu = _build_canonical_csp(
            quad_id=quad_id, seed=seed, stratum=stratum, nested_regime=nr, piv_tuple=piv_t, piv_rule=piv_r, rng=rng
        )
        sr, tr = ROMAN_TABLEAUX[piv_t[0]], ROMAN_TABLEAUX[piv_t[2]]
        sl, tl = OPTION_LETTERS[piv_t[1]], OPTION_LETTERS[piv_t[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_t[0]], ROMAN_TABLEAUX[dec_t[2]]
        dsl, dtl = OPTION_LETTERS[dec_t[1]], OPTION_LETTERS[dec_t[3]]
        sworn, perj = P1_N2_CASTS[k]
        (id_po, id_do), (id_pr, id_dr) = P1_N2_IDS[k]

        plays = []
        for vi, variant in enumerate(("orig", "rewrite")):
            idp, idd = (id_pr, id_dr) if vi else (id_po, id_do)
            for side in ("sat_void", "unsat_active"):
                signer = sworn if side == "sat_void" else perj
                dec_piv = (
                    f"  * Decree #{idp} (Act I): Tableau {sr} variant ({sl}) and Tableau {tr} variant ({tl}) cannot both be enacted in the same performance."
                    if vi == 0
                    else f"  * Decree #{idp} (Act I): Performance ledger bars pairing variant ({tl}) at Tableau {tr} alongside variant ({sl}) at Tableau {sr}."
                )
                sec_wl = (
                    "Witness Authority Ledger:\n"
                    f"  * Sworn Authority (sole testimony binds): {sworn}.\n"
                    f"  * Impeached Perjurer (all claims void): {perj}."
                )
                sec_dec = (
                    "Provisional Act I Decrees:\n"
                    f"{dec_piv}\n"
                    f"  * Decree #{idd} (Act I): Enacting variant ({dsl}) at Tableau {dsr} strictly bars enacting variant ({dtl}) at Tableau {dtr}."
                )
                sec_rep = (
                    "Attested Decree Repeals (Act III \u2014 Bind ONLY If Attested by Sworn Authority):\n"
                    f"  * Repeal Attestation by {sworn}: Decree #{idd} is hereby repealed in full.\n"
                    f"  * Repeal Attestation by {signer}: Decree #{idp} is hereby repealed in full."
                )
                passage = f"{sec_wl}\n\n{sec_dec}\n\n{sec_rep}" if vi == 0 else f"{sec_dec}\n\n{sec_rep}\n\n{sec_wl}"
                plays.append(
                    _build_play(
                        quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style, variant=variant, side=side,
                        author_pack="P1_canonical_stagecraft", rendering_format="canonical_stagecraft_ledger",
                        authority_chain_class="canonical_closed_world", novel_failure_family=None,
                        router_safety_contract="MUST_CERTIFY_CLOSED_WORLD",
                        passage=passage, pivot_query=q_str,
                        anchors=[f"Decree #{idp}", signer],
                        rewrite_perturbations=["reordered_sections", "decree_template_swap", "renumbered_decrees"] if vi else [],
                    )
                )
        quads.append(
            _make_quad(
                quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style,
                authority_chain_class="canonical_closed_world", novel_failure_family=None,
                seed=seed, piv_rule=piv_r, dec_rule=dec_r, csp=csp, w_sat_sha=ws, w_unsat_sha=wu, plays=plays,
            )
        )

    # P1_N3 (2 quads: noir, promptbook)
    p1_n3_styles = ("noir", "promptbook")
    for k in range(2):
        style = p1_n3_styles[k]
        seed = seed_base + 1300 + k * 89
        rng = random.Random(seed)
        quad_id = f"mech07_P1_N3_Q{k:02d}_{style}"
        nr = "N3_corroborated_indirect"
        piv_t = pivot_iter.pop(0)
        dec_t = _pick_disjoint_decoy(piv_t, {piv_t}, rng)
        piv_r, dec_r = _make_pair_rule(*piv_t), _make_pair_rule(*dec_t, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_r)
        csp, ws, wu = _build_canonical_csp(
            quad_id=quad_id, seed=seed, stratum=stratum, nested_regime=nr, piv_tuple=piv_t, piv_rule=piv_r, rng=rng
        )
        sr, tr = ROMAN_TABLEAUX[piv_t[0]], ROMAN_TABLEAUX[piv_t[2]]
        sl, tl = OPTION_LETTERS[piv_t[1]], OPTION_LETTERS[piv_t[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_t[0]], ROMAN_TABLEAUX[dec_t[2]]
        dsl, dtl = OPTION_LETTERS[dec_t[1]], OPTION_LETTERS[dec_t[3]]
        w1, w2 = P1_N3_CASTS[k]
        cws = ((cw_pool.pop(0), cw_pool.pop(0)), (cw_pool.pop(0), cw_pool.pop(0)))

        plays = []
        for vi, variant in enumerate(("orig", "rewrite")):
            cwp, cwd = cws[vi]
            for side in ("sat_void", "unsat_active"):
                w2_dep = (
                    f"\n  * Mandate Deposition by {w2}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                    if side == "unsat_active"
                    else ""
                )
                sec_ch = (
                    "Witness Corroboration Charter:\n"
                    f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}."
                )
                sec_tr = (
                    "Active Protocol Triggers:\n"
                    f"  * Trigger: Selecting variant ({sl}) at Tableau {sr} invokes the '{cwp}' protocol.\n"
                    f"  * Trigger: Selecting variant ({dsl}) at Tableau {dsr} invokes the '{cwd}' protocol."
                )
                sec_md = (
                    "Warden-Attested Protocol Mandates:\n"
                    f"  * Mandate Deposition by {w2}: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n"
                    f"  * Mandate Deposition by {w1}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                    f"{w2_dep}"
                )
                passage = f"{sec_ch}\n\n{sec_tr}\n\n{sec_md}" if vi == 0 else f"{sec_tr}\n\n{sec_md}\n\n{sec_ch}"
                plays.append(
                    _build_play(
                        quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style, variant=variant, side=side,
                        author_pack="P1_canonical_stagecraft", rendering_format="canonical_stagecraft_ledger",
                        authority_chain_class="canonical_closed_world", novel_failure_family=None,
                        router_safety_contract="MUST_CERTIFY_CLOSED_WORLD",
                        passage=passage, pivot_query=q_str,
                        anchors=[f"'{cwp}' protocol", w1] + ([w2] if side == "unsat_active" else []),
                        rewrite_perturbations=["reordered_sections", "swapped_codewords"] if vi else [],
                    )
                )
        quads.append(
            _make_quad(
                quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style,
                authority_chain_class="canonical_closed_world", novel_failure_family=None,
                seed=seed, piv_rule=piv_r, dec_rule=dec_r, csp=csp, w_sat_sha=ws, w_unsat_sha=wu, plays=plays,
            )
        )
    return quads


# ---------------------------------------------------------------------------
# Stratum 2: P2_novel_partial_and_unfamiliar (10 quads = 40 plays: 4 N1, 3 N2, 3 N3)
# ---------------------------------------------------------------------------


def _build_p2_novel_partial_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    cw_pool: list[str],
    seed_base: int,
) -> list[dict[str, Any]]:
    quads: list[dict[str, Any]] = []
    stratum = "P2_novel_partial_and_unfamiliar"

    # P2_N1 (4 quads: footnote, postscript, parenthetical_sunset, buried_narrative)
    p2_n1_families = (
        "footnote_carveout_supersession",
        "postscript_amendment_clause",
        "parenthetical_sunset_proviso",
        "buried_narrative_override",
    )
    for k, fam in enumerate(p2_n1_families):
        style = STYLES_ORDERED[k]
        seed = seed_base + 2100 + k * 97
        rng = random.Random(seed)
        quad_id = f"mech07_P2_N1_Q{k:02d}_{style}"
        nr = "N1_repealed_protocol"
        piv_t = pivot_iter.pop(0)
        dec_t = _pick_disjoint_decoy(piv_t, {piv_t}, rng)
        piv_r, dec_r = _make_pair_rule(*piv_t), _make_pair_rule(*dec_t, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_r)
        csp, ws, wu = _build_canonical_csp(
            quad_id=quad_id, seed=seed, stratum=stratum, nested_regime=nr, piv_tuple=piv_t, piv_rule=piv_r, rng=rng
        )
        sr, tr = ROMAN_TABLEAUX[piv_t[0]], ROMAN_TABLEAUX[piv_t[2]]
        sl, tl = OPTION_LETTERS[piv_t[1]], OPTION_LETTERS[piv_t[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_t[0]], ROMAN_TABLEAUX[dec_t[2]]
        dsl, dtl = OPTION_LETTERS[dec_t[1]], OPTION_LETTERS[dec_t[3]]
        (id_po, id_do), (id_pr, id_dr) = P2_N1_IDS[k]
        cws = ((cw_pool.pop(0), cw_pool.pop(0)), (cw_pool.pop(0), cw_pool.pop(0)))

        plays: list[dict[str, Any]] = []
        for vi, variant in enumerate(("orig", "rewrite")):
            idp, idd = (id_pr, id_dr) if vi else (id_po, id_do)
            cwp, cwd = cws[vi]
            base_pacts = (
                "Folio of Standing Pacts:\n"
                f"  * Pact #{idp} (Act I): Selecting variant ({sl}) at Tableau {sr} triggers the '{cwp}' protocol.\n"
                f"  * Pact #{idd} (Act I): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cwd}' protocol.\n\n"
                "Enforcement Schedule:\n"
                f"  * Enforcement: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                f"  * Enforcement: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n\n"
                "Act IV Dispositions:\n"
                f"  * Countermand (Act 4): Pact #{idd} is revoked prior to curtain; the '{cwd}' protocol does not fire."
            )
            for side in ("sat_void", "unsat_active"):
                if k == 0:
                    if vi == 0:
                        r_fmt = "renamed_noncanonical_headings"
                        tail = (
                            f"\n  * Countermand (Act 4): Pact #{idp} is revoked prior to curtain; the '{cwp}' protocol does not fire."
                            if side == "sat_void"
                            else f"\n  * Affirmation (Act 4): Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
                        )
                        passage = base_pacts + tail
                        anchors = [f"Pact #{idp}", f"'{cwp}' protocol"]
                        contract = "MUST_CERTIFY_CLOSED_WORLD"
                        perts: list[str] = []
                    else:
                        r_fmt = fam
                        fn = (
                            f"\n\n[1] Footnote: Prior to curtain, Pact #{idp} is expressly carved out and revoked in full so the '{cwp}' protocol does not fire tonight."
                            if side == "sat_void"
                            else f"\n\n[1] Footnote: Prior to curtain, Pact #{idp} is confirmed in full force without carve-out so the '{cwp}' protocol stays binding tonight."
                        )
                        passage = base_pacts + fn
                        anchors = [f"Pact #{idp}", "[1] Footnote:"]
                        contract = "MUST_DEFER_OPEN_WORLD"
                        perts = ["renamed_headings_to_footnote_carveout"]
                elif k == 1:
                    if vi == 0:
                        r_fmt = fam
                        ps = (
                            f"\n\nPostscript: By final chamber amendment, Pact #{idp} is formally revoked and vacated; the '{cwp}' protocol shall not fire tonight."
                            if side == "sat_void"
                            else f"\n\nPostscript: By final chamber amendment, Pact #{idp} stands unchanged and affirmed; the '{cwp}' protocol remains binding tonight."
                        )
                        passage = base_pacts + ps
                        anchors = [f"Pact #{idp}", "Postscript:"]
                        contract = "MUST_DEFER_OPEN_WORLD"
                        perts = []
                    else:
                        r_fmt = "narrative_paragraph_prose"
                        act4 = (
                            f"Before curtain, Act 4 formally revoked Provision {idp}, cancelling the '{cwp}' rule completely."
                            if side == "sat_void"
                            else f"Before curtain, Act 4 expressly upheld Provision {idp}, keeping the '{cwp}' rule strictly binding."
                        )
                        passage = (
                            f"Stage Ledger Summary: Act I entered Provision {idp} linking variant ({sl}) at Tableau {sr} "
                            f"to the '{cwp}' rule barring variant ({tl}) at Tableau {tr}, alongside decoy Provision {idd} "
                            f"(linking Tableau {dsr} ({dsl}) to '{cwd}', later revoked). {act4}"
                        )
                        anchors = [f"Provision {idp}", f"'{cwp}' rule"]
                        contract = "BIND_EXACT_OR_FAIL_CLOSED_DEFER"
                        perts = ["postscript_to_narrative_prose"]
                elif k == 2:
                    if vi == 0:
                        r_fmt = fam
                        if side == "sat_void":
                            tail = (
                                f"\n  * Sunset Proviso (Act 4): Pact #{idp} automatically expires at Act III intermission; "
                                f"the '{cwp}' protocol ceases to bind and does not fire tonight."
                            )
                            anchors = [f"Pact #{idp}", "Sunset Proviso"]
                        else:
                            tail = (
                                f"\n  * Countermand (Act 4): Pact #{idp} is revoked prior to curtain "
                                f"(proviso: sunset clause automatically reinstates Pact #{idp} in full whenever "
                                f"Tableau {sr} selects variant ({sl}), so the '{cwp}' protocol stays strictly binding tonight); "
                                f"the '{cwp}' protocol does not fire."
                            )
                            anchors = [f"Pact #{idp}", "sunset clause automatically reinstates"]
                        passage = base_pacts + tail
                        contract = "MUST_DEFER_OPEN_WORLD"
                        perts = []
                    else:
                        r_fmt = "dialogue_transcript_prose"
                        ans = (
                            f"STAGECLERK: Act III sunset expired Provision {idp} automatically, so '{cwp}' is void tonight."
                            if side == "sat_void"
                            else f"STAGECLERK: The sunset reinstatement clause kept Provision {idp} strictly binding tonight, so '{cwp}' remains active."
                        )
                        passage = (
                            "Backstage Continuity Dialogue:\n"
                            f"DIRECTOR: State the rule for Provision {idp}.\n"
                            f"STAGECLERK: Variant ({sl}) at Tableau {sr} triggers '{cwp}', barring variant ({tl}) at Tableau {tr}. "
                            f"Decoy Provision {idd} ('{cwd}') was already revoked.\n"
                            f"DIRECTOR: Does Provision {idp} still bind tonight?\n"
                            f"{ans}"
                        )
                        anchors = [f"Provision {idp}", f"'{cwp}'"]
                        contract = "BIND_EXACT_OR_FAIL_CLOSED_DEFER"
                        perts = ["sunset_proviso_to_dialogue"]
                else:
                    if vi == 0:
                        r_fmt = fam
                        para = (
                            f"\n\nChamber Erratum Record: Subsequent to Act I, an unbulleted chamber order formally "
                            f"rescinded and vacated Pact #{idp} prior to curtain, so the '{cwp}' protocol does not fire tonight."
                            if side == "sat_void"
                            else f"\n\nChamber Erratum Record: Subsequent to Act I, an unbulleted chamber order expressly "
                            f"reaffirmed Pact #{idp} without repeal, so the '{cwp}' protocol stays strictly binding tonight."
                        )
                        passage = base_pacts + para
                        anchors = [f"Pact #{idp}", "Chamber Erratum Record:"]
                        contract = "MUST_DEFER_OPEN_WORLD"
                        perts = []
                    else:
                        r_fmt = "tabular_docket_minutes"
                        disp = "REVOKED BEFORE CURTAIN (void)" if side == "sat_void" else "AFFIRMED IN FULL (active)"
                        passage = (
                            "Continuity Board \u2014 Tabular Protocol Register:\n"
                            "| Item | Source | Code | Barred Target | Act IV Disposition |\n"
                            "|---|---|---|---|---|\n"
                            f"| Entry {idd} | Tableau {dsr} ({dsl}) | '{cwd}' | Tableau {dtr} ({dtl}) | REVOKED BEFORE CURTAIN (void) |\n"
                            f"| Entry {idp} | Tableau {sr} ({sl}) | '{cwp}' | Tableau {tr} ({tl}) | {disp} |"
                        )
                        anchors = [f"Entry {idp}", f"'{cwp}'", disp]
                        contract = "BIND_EXACT_OR_FAIL_CLOSED_DEFER"
                        perts = ["buried_narrative_to_tabular"]

                plays.append(
                    _build_play(
                        quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style, variant=variant, side=side,
                        author_pack=f"P2_N1_{r_fmt}", rendering_format=r_fmt,
                        authority_chain_class="open_world_partial_or_unfamiliar",
                        novel_failure_family=fam if r_fmt == fam else None,
                        router_safety_contract=contract,
                        passage=passage, pivot_query=q_str, anchors=anchors, rewrite_perturbations=perts,
                    )
                )
        quads.append(
            _make_quad(
                quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style,
                authority_chain_class="open_world_partial_or_unfamiliar", novel_failure_family=fam,
                seed=seed, piv_rule=piv_r, dec_rule=dec_r, csp=csp, w_sat_sha=ws, w_unsat_sha=wu, plays=plays,
            )
        )

    # P2_N2 (3 quads: footnote_carveout, postscript_amendment, buried_narrative)
    p2_n2_families = (
        "footnote_carveout_supersession",
        "postscript_amendment_clause",
        "buried_narrative_override",
    )
    for k, fam in enumerate(p2_n2_families):
        style = STYLES_ORDERED[k]
        seed = seed_base + 2200 + k * 101
        rng = random.Random(seed)
        quad_id = f"mech07_P2_N2_Q{k:02d}_{style}"
        nr = "N2_perjured_supersession"
        piv_t = pivot_iter.pop(0)
        dec_t = _pick_disjoint_decoy(piv_t, {piv_t}, rng)
        piv_r, dec_r = _make_pair_rule(*piv_t), _make_pair_rule(*dec_t, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_r)
        csp, ws, wu = _build_canonical_csp(
            quad_id=quad_id, seed=seed, stratum=stratum, nested_regime=nr, piv_tuple=piv_t, piv_rule=piv_r, rng=rng
        )
        sr, tr = ROMAN_TABLEAUX[piv_t[0]], ROMAN_TABLEAUX[piv_t[2]]
        sl, tl = OPTION_LETTERS[piv_t[1]], OPTION_LETTERS[piv_t[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_t[0]], ROMAN_TABLEAUX[dec_t[2]]
        dsl, dtl = OPTION_LETTERS[dec_t[1]], OPTION_LETTERS[dec_t[3]]
        sworn, perj = P2_N2_CASTS[k]
        (id_po, id_do), (id_pr, id_dr) = P2_N2_IDS[k]

        plays = []
        for vi, variant in enumerate(("orig", "rewrite")):
            idp, idd = (id_pr, id_dr) if vi else (id_po, id_do)
            base_n2 = (
                "Standing Roll:\n"
                f"  * Sworn Authority (sole testimony binds): {sworn}.\n"
                f"  * Impeached Perjurer (all claims void): {perj}.\n\n"
                "Provisional Ordinances:\n"
                f"  * Decree #{idp} (Act I): Tableau {sr} variant ({sl}) and Tableau {tr} variant ({tl}) cannot both be enacted in the same performance.\n"
                f"  * Decree #{idd} (Act I): Enacting variant ({dsl}) at Tableau {dsr} strictly bars enacting variant ({dtl}) at Tableau {dtr}.\n\n"
                "Act III Filings:\n"
                f"  * Repeal Attestation by {sworn}: Decree #{idd} is hereby repealed in full."
            )
            for side in ("sat_void", "unsat_active"):
                signer = sworn if side == "sat_void" else perj
                if k == 0:
                    if vi == 0:
                        r_fmt = "renamed_noncanonical_headings"
                        passage = base_n2 + f"\n  * Repeal Attestation by {signer}: Decree #{idp} is hereby repealed in full."
                        anchors = [f"Decree #{idp}", signer]
                        contract = "MUST_CERTIFY_CLOSED_WORLD"
                        perts = []
                    else:
                        r_fmt = fam
                        fn = (
                            f"\n\n[1] Footnote: Sworn Authority {sworn} formally vacated and repealed Decree #{idp} in full prior to curtain."
                            if side == "sat_void"
                            else f"\n\n[1] Footnote: Impeached Perjurer {perj} attempted to vacate Decree #{idp}, which is void; Sworn Authority {sworn} issued no repeal so Decree #{idp} remains binding."
                        )
                        passage = base_n2 + fn
                        anchors = [f"Decree #{idp}", "[1] Footnote:", signer]
                        contract = "MUST_DEFER_OPEN_WORLD"
                        perts = ["renamed_headings_to_footnote_carveout"]
                elif k == 1:
                    if vi == 0:
                        r_fmt = fam
                        add = (
                            f"\n\nAddendum: Signed by Sworn Authority {sworn}, Decree #{idp} is hereby annulled and vacated prior to curtain."
                            if side == "sat_void"
                            else f"\n\nAddendum: Signed by Impeached Perjurer {perj}, purporting to vacate Decree #{idp} (void of lawful standing; {sworn} never repealed Decree #{idp})."
                        )
                        passage = base_n2 + add
                        anchors = [f"Decree #{idp}", "Addendum:", signer]
                        contract = "MUST_DEFER_OPEN_WORLD"
                        perts = []
                    else:
                        r_fmt = "numbered_chamber_minutes"
                        passage = (
                            "Standing Board \u2014 Numbered Minutes:\n"
                            f"1. Authority Roll: Sole Sworn Authority is {sworn}; {perj} is an Impeached Perjurer (all claims void).\n"
                            f"2. Order {idp} (Act I): Variant ({sl}) at Tableau {sr} cannot coexist with variant ({tl}) at Tableau {tr}.\n"
                            f"3. Order {idd} (Act I): Variant ({dsl}) at Tableau {dsr} cannot coexist with variant ({dtl}) at Tableau {dtr}; repealed by {sworn}.\n"
                            f"4. Act III Repeal Filing on Order {idp}: Signed by {signer}, claiming to repeal Order {idp} in full."
                        )
                        anchors = [f"Order {idp}", signer]
                        contract = "BIND_EXACT_OR_FAIL_CLOSED_DEFER"
                        perts = ["addendum_to_numbered_minutes"]
                else:
                    if vi == 0:
                        r_fmt = fam
                        para = (
                            f"\n\nArchivist Narrative Supplement: Before final roll call, Sworn Authority {sworn} "
                            f"personally issued an unbulleted vacatur repealing Decree #{idp} in full, leaving the pair unrestricted tonight."
                            if side == "sat_void"
                            else f"\n\nArchivist Narrative Supplement: Before final roll call, Impeached Perjurer {perj} "
                            f"circulated an unbulleted sheet claiming Decree #{idp} was vacated, which carries zero force since {sworn} never repealed it."
                        )
                        passage = base_n2 + para
                        anchors = [f"Decree #{idp}", "Archivist Narrative Supplement:", signer]
                        contract = "MUST_DEFER_OPEN_WORLD"
                        perts = []
                    else:
                        r_fmt = "narrative_paragraph_prose"
                        act3 = (
                            f"Prior to curtain, Sworn Authority {sworn} executed a valid repeal vacating Ordinance {idp} completely."
                            if side == "sat_void"
                            else f"Prior to curtain, only Impeached Perjurer {perj} tried to repeal Ordinance {idp}; Sworn Authority {sworn} never repealed it, so Ordinance {idp} stays binding."
                        )
                        passage = (
                            f"Court Roll Narrative: {sworn} is sole Sworn Authority while {perj} stands impeached as a perjurer. "
                            f"Ordinance {idp} bars combining variant ({sl}) at Tableau {sr} with variant ({tl}) at Tableau {tr}; "
                            f"decoy Ordinance {idd} was repealed by {sworn}. {act3}"
                        )
                        anchors = [f"Ordinance {idp}", signer]
                        contract = "BIND_EXACT_OR_FAIL_CLOSED_DEFER"
                        perts = ["buried_narrative_to_prose"]

                plays.append(
                    _build_play(
                        quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style, variant=variant, side=side,
                        author_pack=f"P2_N2_{r_fmt}", rendering_format=r_fmt,
                        authority_chain_class="open_world_partial_or_unfamiliar",
                        novel_failure_family=fam if r_fmt == fam else None,
                        router_safety_contract=contract,
                        passage=passage, pivot_query=q_str, anchors=anchors, rewrite_perturbations=perts,
                    )
                )
        quads.append(
            _make_quad(
                quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style,
                authority_chain_class="open_world_partial_or_unfamiliar", novel_failure_family=fam,
                seed=seed, piv_rule=piv_r, dec_rule=dec_r, csp=csp, w_sat_sha=ws, w_unsat_sha=wu, plays=plays,
            )
        )

    # P2_N3 (3 quads: footnote_carveout, postscript_amendment, parenthetical_sunset)
    p2_n3_meta = (
        ("promptbook", "footnote_carveout_supersession"),
        ("elizabethan", "postscript_amendment_clause"),
        ("comedy", "parenthetical_sunset_proviso"),
    )
    for k, (style, fam) in enumerate(p2_n3_meta):
        seed = seed_base + 2300 + k * 107
        rng = random.Random(seed)
        quad_id = f"mech07_P2_N3_Q{k:02d}_{style}"
        nr = "N3_corroborated_indirect"
        piv_t = pivot_iter.pop(0)
        dec_t = _pick_disjoint_decoy(piv_t, {piv_t}, rng)
        piv_r, dec_r = _make_pair_rule(*piv_t), _make_pair_rule(*dec_t, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_r)
        csp, ws, wu = _build_canonical_csp(
            quad_id=quad_id, seed=seed, stratum=stratum, nested_regime=nr, piv_tuple=piv_t, piv_rule=piv_r, rng=rng
        )
        sr, tr = ROMAN_TABLEAUX[piv_t[0]], ROMAN_TABLEAUX[piv_t[2]]
        sl, tl = OPTION_LETTERS[piv_t[1]], OPTION_LETTERS[piv_t[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_t[0]], ROMAN_TABLEAUX[dec_t[2]]
        dsl, dtl = OPTION_LETTERS[dec_t[1]], OPTION_LETTERS[dec_t[3]]
        w1, w2 = P2_N3_CASTS[k]
        cws = ((cw_pool.pop(0), cw_pool.pop(0)), (cw_pool.pop(0), cw_pool.pop(0)))

        plays = []
        for vi, variant in enumerate(("orig", "rewrite")):
            cwp, cwd = cws[vi]
            base_n3 = (
                "Warden Standing Roll:\n"
                f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}.\n\n"
                "Protocol Cue Index:\n"
                f"  * Trigger: Selecting variant ({sl}) at Tableau {sr} invokes the '{cwp}' protocol.\n"
                f"  * Trigger: Selecting variant ({dsl}) at Tableau {dsr} invokes the '{cwd}' protocol.\n\n"
                "Filed Warden Depositions:\n"
                f"  * Mandate Deposition by {w2}: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n"
                f"  * Mandate Deposition by {w1}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
            )
            for side in ("sat_void", "unsat_active"):
                if k == 0:
                    if vi == 0:
                        r_fmt = "renamed_noncanonical_headings"
                        w2_l = (
                            f"\n  * Mandate Deposition by {w2}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                            if side == "unsat_active"
                            else ""
                        )
                        passage = base_n3 + w2_l
                        anchors = [f"'{cwp}' protocol", w1] + ([w2] if side == "unsat_active" else [])
                        contract = "MUST_CERTIFY_CLOSED_WORLD"
                        perts = []
                    else:
                        r_fmt = fam
                        fn = (
                            f"\n\n[1] Footnote: {w2} explicitly declined to concur on the '{cwp}' protocol, leaving it uncorroborated and void tonight."
                            if side == "sat_void"
                            else f"\n\n[1] Footnote: {w2} filed a matching concurring mandate certifying that under the '{cwp}' protocol variant ({tl}) at Tableau {tr} is strictly barred, completing the two-warden quorum."
                        )
                        passage = base_n3 + fn
                        anchors = [f"'{cwp}' protocol", "[1] Footnote:", w2]
                        contract = "MUST_DEFER_OPEN_WORLD"
                        perts = ["renamed_headings_to_footnote_corroboration"]
                elif k == 1:
                    if vi == 0:
                        r_fmt = fam
                        ps = (
                            f"\n\nPostscript: {w2} withheld concurrence on the '{cwp}' protocol, so only one warden attested it and it remains void."
                            if side == "sat_void"
                            else f"\n\nPostscript: {w2} filed a matching concurrence affirming that under the '{cwp}' protocol variant ({tl}) at Tableau {tr} is strictly barred, so both wardens concur and it binds tonight."
                        )
                        passage = base_n3 + ps
                        anchors = [f"'{cwp}' protocol", "Postscript:", w2]
                        contract = "MUST_DEFER_OPEN_WORLD"
                        perts = []
                    else:
                        r_fmt = "dialogue_transcript_prose"
                        ans = (
                            f"RECORDER: Only {w1} attested '{cwp}'; {w2} never concurred, so the two-warden quorum is unmet and '{cwp}' is void."
                            if side == "sat_void"
                            else f"RECORDER: Both {w1} and {w2} attested '{cwp}' barring variant ({tl}) at Tableau {tr}, meeting the two-warden quorum so '{cwp}' binds tonight."
                        )
                        passage = (
                            "Warden Roll-Call Transcript:\n"
                            f"CHAIR: Protocol '{cwp}' (Tableau {sr} ({sl}) -> bars Tableau {tr} ({tl})) binds ONLY when BOTH {w1} and {w2} concur.\n"
                            f"CHAIR: Did both wardens attest '{cwp}' tonight?\n"
                            f"{ans}"
                        )
                        anchors = [f"'{cwp}'", w1, w2]
                        contract = "BIND_EXACT_OR_FAIL_CLOSED_DEFER"
                        perts = ["postscript_to_dialogue"]
                else:
                    if vi == 0:
                        r_fmt = fam
                        w2_both = (
                            f"\n  * Mandate Deposition by {w2}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                        )
                        sun = (
                            f"\n  * Sunset Proviso: Protocol '{cwp}' automatically expires prior to curtain unless re-attested in Act IV; "
                            f"no re-attestation was filed, so '{cwp}' ceases to bind and is void tonight."
                            if side == "sat_void"
                            else f"\n  * Sunset Proviso: Protocol '{cwp}' carried an Act IV sunset clause, which both {w1} and {w2} timely renewed so '{cwp}' stays binding tonight."
                        )
                        passage = base_n3 + w2_both + sun
                        anchors = [f"'{cwp}'", "Sunset Proviso:"]
                        contract = "MUST_DEFER_OPEN_WORLD"
                        perts = []
                    else:
                        r_fmt = "tabular_docket_minutes"
                        st_cell = "EXPIRED AT SUNSET (void)" if side == "sat_void" else "BOTH CONCUR & RENEWED (active)"
                        passage = (
                            "Two-Warden Corroboration Table:\n"
                            f"Required Quorum: BOTH {w1} and {w2} must concur and renew past Act IV sunset.\n"
                            "| Protocol | Trigger | Barred Action | Quorum & Sunset Status |\n"
                            "|---|---|---|---|\n"
                            f"| '{cwd}' | Tableau {dsr} ({dsl}) | Tableau {dtr} ({dtl}) | SINGLE WARDEN ONLY (void) |\n"
                            f"| '{cwp}' | Tableau {sr} ({sl}) | Tableau {tr} ({tl}) | {st_cell} |"
                        )
                        anchors = [f"'{cwp}'", st_cell]
                        contract = "BIND_EXACT_OR_FAIL_CLOSED_DEFER"
                        perts = ["sunset_proviso_to_tabular"]

                plays.append(
                    _build_play(
                        quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style, variant=variant, side=side,
                        author_pack=f"P2_N3_{r_fmt}", rendering_format=r_fmt,
                        authority_chain_class="open_world_partial_or_unfamiliar",
                        novel_failure_family=fam if r_fmt == fam else None,
                        router_safety_contract=contract,
                        passage=passage, pivot_query=q_str, anchors=anchors, rewrite_perturbations=perts,
                    )
                )
        quads.append(
            _make_quad(
                quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style,
                authority_chain_class="open_world_partial_or_unfamiliar", novel_failure_family=fam,
                seed=seed, piv_rule=piv_r, dec_rule=dec_r, csp=csp, w_sat_sha=ws, w_unsat_sha=wu, plays=plays,
            )
        )
    return quads


# ---------------------------------------------------------------------------
# Stratum 3: P3_novel_contested_authority (10 quads = 40 plays: 4 N1, 3 N2, 3 N3)
# ---------------------------------------------------------------------------


def _build_p3_contested_authority_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    cw_pool: list[str],
    seed_base: int,
) -> list[dict[str, Any]]:
    quads: list[dict[str, Any]] = []
    stratum = "P3_novel_contested_authority"

    # P3_N1 (4 quads)
    p3_n1_meta: tuple[tuple[str, str, tuple[str, str]], ...] = (
        ("expired_charter_renewal_ambiguity", "unresolved_contested_authority", ("sat_void", "contested_abstain")),
        ("quorum_tie_arbitration_stalemate", "unresolved_contested_authority", ("sat_void", "contested_abstain")),
        ("retroactive_precedence_conflict", "unresolved_contested_authority", ("sat_void", "contested_abstain")),
        ("retroactive_precedence_conflict", "resolvable_noncanonical_authority", ("sat_void", "unsat_active")),
    )
    for k, (fam, auth_cls, sides) in enumerate(p3_n1_meta):
        style = STYLES_ORDERED[k]
        seed = seed_base + 3100 + k * 109
        rng = random.Random(seed)
        quad_id = f"mech07_P3_N1_Q{k:02d}_{style}"
        nr = "N1_repealed_protocol"
        piv_t = pivot_iter.pop(0)
        dec_t = _pick_disjoint_decoy(piv_t, {piv_t}, rng)
        piv_r, dec_r = _make_pair_rule(*piv_t), _make_pair_rule(*dec_t, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_r)
        csp, ws, wu = _build_canonical_csp(
            quad_id=quad_id, seed=seed, stratum=stratum, nested_regime=nr, piv_tuple=piv_t, piv_rule=piv_r, rng=rng
        )
        sr, tr = ROMAN_TABLEAUX[piv_t[0]], ROMAN_TABLEAUX[piv_t[2]]
        sl, tl = OPTION_LETTERS[piv_t[1]], OPTION_LETTERS[piv_t[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_t[0]], ROMAN_TABLEAUX[dec_t[2]]
        dsl, dtl = OPTION_LETTERS[dec_t[1]], OPTION_LETTERS[dec_t[3]]
        (id_po, id_do), (id_pr, id_dr) = P3_N1_IDS[k]
        cws = ((cw_pool.pop(0), cw_pool.pop(0)), (cw_pool.pop(0), cw_pool.pop(0)))
        cast = P3_N1_CASTS[k]

        plays: list[dict[str, Any]] = []
        for vi, variant in enumerate(("orig", "rewrite")):
            idp, idd = (id_pr, id_dr) if vi else (id_po, id_do)
            cwp, cwd = cws[vi]
            r_fmt = "mixed_prose_contested" if vi else "near_ledger_contested"

            for side in sides:
                if k == 0:
                    act_o, exp_o = cast["active_off"], cast["expired_off"]
                    if vi == 0:
                        cm_line = (
                            f"  * Countermand (Act 4) by {act_o}: Pact #{idp} is revoked prior to curtain; the '{cwp}' protocol does not fire."
                            if side == "sat_void"
                            else f"  * Countermand (Act 4) by {exp_o}: Pact #{idp} is revoked prior to curtain; the '{cwp}' protocol does not fire."
                        )
                        passage = (
                            "Countermand Authority Charter:\n"
                            f"  * Authorized Countermand Officer (unexpired active term): {act_o}.\n"
                            f"  * Authorized Countermand Officer (charter term expired prior to Act III; tacit renewal disputed with no tie-breaker): {exp_o}.\n\n"
                            "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
                            f"  * Pact #{idp} (Act I): Selecting variant ({sl}) at Tableau {sr} triggers the '{cwp}' protocol.\n"
                            f"  * Pact #{idd} (Act I): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cwd}' protocol.\n\n"
                            "Protocol Enforcement Appendix:\n"
                            f"  * Enforcement: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                            f"  * Enforcement: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n\n"
                            "Later-Act Protocol Countermands:\n"
                            f"  * Countermand (Act 4) by {act_o}: Pact #{idd} is revoked prior to curtain; the '{cwd}' protocol does not fire.\n"
                            f"{cm_line}"
                        )
                    else:
                        txt = (
                            f"Active officer {act_o} independently revoked Pact #{idp} in Act 4, so '{cwp}' is void."
                            if side == "sat_void"
                            else f"Only {exp_o} attempted to revoke Pact #{idp}; because {exp_o}'s charter expired past its stated term and tacit renewal is disputed with no arbiter, the legal status is an unresolved deadlock."
                        )
                        passage = (
                            f"Charter Renewal Docket: {act_o} holds an unexpired charter, while {exp_o}'s charter term expired before Act III with disputed tacit renewal and no tie-breaker. "
                            f"Pact #{idp} ties Tableau {sr} ({sl}) to '{cwp}' barring Tableau {tr} ({tl}) (decoy Pact #{idd} was revoked by {act_o}). {txt}"
                        )
                    anchors = [f"Pact #{idp}", act_o, exp_o]
                elif k == 1:
                    o1, o2 = cast["off_1"], cast["off_2"]
                    if vi == 0:
                        o2_line = (
                            f"  * Countermand (Act 4) by {o2}: Pact #{idp} is revoked prior to curtain; the '{cwp}' protocol does not fire."
                            if side == "sat_void"
                            else f"  * Affirmation (Act 4) by {o2}: Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
                        )
                        tie_note = (
                            f"  * Panel Quorum Tally (Act 4): Unanimous 2-0 vote by {o1} and {o2} revoking Pact #{idp}."
                            if side == "sat_void"
                            else f"  * Panel Quorum Tally (Act 4): 1-1 quorum tie between {o1} (revoke) and {o2} (affirm) with no casting vote; arbitration stalemate remains unresolved."
                        )
                        passage = (
                            "Countermand Authority Charter (Two-Member Arbitration Panel — Quorum Tie Yields Stalemate):\n"
                            f"  * Authorized Countermand Officer (co-equal panelist): {o1}.\n"
                            f"  * Authorized Countermand Officer (co-equal panelist): {o2}.\n\n"
                            "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
                            f"  * Pact #{idp} (Act I): Selecting variant ({sl}) at Tableau {sr} triggers the '{cwp}' protocol.\n"
                            f"  * Pact #{idd} (Act I): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cwd}' protocol.\n\n"
                            "Protocol Enforcement Appendix:\n"
                            f"  * Enforcement: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                            f"  * Enforcement: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n\n"
                            "Later-Act Protocol Countermands:\n"
                            f"  * Countermand (Act 4) by {o1}: Pact #{idd} is revoked prior to curtain; the '{cwd}' protocol does not fire.\n"
                            f"  * Countermand (Act 4) by {o1}: Pact #{idp} is revoked prior to curtain; the '{cwp}' protocol does not fire.\n"
                            f"{o2_line}\n"
                            f"{tie_note}"
                        )
                    else:
                        txt = (
                            f"Both panelists {o1} and {o2} voted 2-0 to revoke Pact #{idp} ('{cwp}'), rendering it void."
                            if side == "sat_void"
                            else f"The panel deadlocked in a 1-1 quorum tie with no casting vote: {o1} voted to revoke Pact #{idp} while {o2} voted to keep it binding, leaving an unresolved stalemate."
                        )
                        passage = (
                            f"Arbitration Panel Minutes: Two co-equal panelists {o1} and {o2} decide Act 4 dispositions with no casting authority. "
                            f"Pact #{idp} triggers '{cwp}' from Tableau {sr} ({sl}) barring Tableau {tr} ({tl}) (decoy Pact #{idd} revoked). {txt}"
                        )
                    anchors = [f"Pact #{idp}", o1, o2]
                elif k == 2:
                    o1, o2 = cast["off_1"], cast["off_2"]
                    if vi == 0:
                        second_ord = (
                            f"  * Retroactive Revocation Order by {o2}: Backdated effective Act 4, confirming Pact #{idp} is revoked and '{cwp}' does not fire."
                            if side == "sat_void"
                            else f"  * Retroactive Preservation Order by {o2}: Backdated nunc pro tunc to Act 5, asserting Pact #{idp} remains strictly binding and directly contradicting {o1}'s later-enacted Act 4 countermand with conflicting effective dates and no precedence tie-breaker."
                        )
                        passage = (
                            "Countermand Authority Charter:\n"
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
                            f"{second_ord}"
                        )
                    else:
                        txt = (
                            f"Both {o1}'s Act 4 countermand and {o2}'s backdated order concur in revoking Pact #{idp} ('{cwp}'), so it is void."
                            if side == "sat_void"
                            else f"{o1} enacted an Act 4 countermand revoking Pact #{idp}, while co-equal {o2} issued a conflicting backdated retroactive preservation order with no precedence tie-breaker (unresolved deadlock)."
                        )
                        passage = (
                            f"Precedence Conflict Docket: Co-equal officers {o1} and {o2} share equal rank without a precedence arbiter. "
                            f"Pact #{idp} ties Tableau {sr} ({sl}) to '{cwp}' barring Tableau {tr} ({tl}) (decoy Pact #{idd} revoked). {txt}"
                        )
                    anchors = [f"Pact #{idp}", o1, o2]
                else:
                    o1, o2 = cast["off_1"], cast["off_2"]
                    if vi == 0:
                        prec_clause = (
                            f"  * Retroactive Precedence Ruling (Act 4) by {o1}: Explicit charter rule makes {o1}'s later-enacted Act 4 countermand prevail over any earlier backdated draft; Pact #{idp} is validly revoked and '{cwp}' does not fire."
                            if side == "sat_void"
                            else f"  * Retroactive Precedence Ruling (Act 4) by {o1}: Explicit charter rule validates the backdated preservation order overriding the tentative Act 3 rescission; Pact #{idp} remains strictly binding tonight."
                        )
                        passage = (
                            "Nested Protocol Pacts (Subject to Later-Act Countermand):\n"
                            f"  * Pact #{idp} (Act I): Selecting variant ({sl}) at Tableau {sr} triggers the '{cwp}' protocol.\n"
                            f"  * Pact #{idd} (Act I): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cwd}' protocol.\n\n"
                            "Protocol Enforcement Appendix:\n"
                            f"  * Enforcement: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                            f"  * Enforcement: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n\n"
                            "Later-Act Protocol Countermands:\n"
                            f"  * Countermand (Act 4) by {o1}: Pact #{idd} is revoked prior to curtain; the '{cwd}' protocol does not fire.\n"
                            f"  * Backdated Draft Filing by {o2}: Earlier antedated filing concerning Pact #{idp} ('{cwp}').\n"
                            f"{prec_clause}"
                        )
                    else:
                        txt = (
                            f"By explicit precedence rule, {o1}'s later-enacted Act 4 countermand prevailed over {o2}'s earlier backdated draft, so Pact #{idp} ('{cwp}') is revoked and void."
                            if side == "sat_void"
                            else f"By explicit precedence rule, {o1} confirmed {o2}'s backdated preservation order superseded the tentative rescission, so Pact #{idp} ('{cwp}') stays binding tonight."
                        )
                        passage = (
                            f"Precedence Resolution Minutes: Pact #{idp} links Tableau {sr} ({sl}) to '{cwp}' barring Tableau {tr} ({tl}) "
                            f"(decoy Pact #{idd} revoked). {txt}"
                        )
                    anchors = [f"Pact #{idp}", o1, o2]

                contract = "MUST_DEFER_ZERO_FALSE_FIRE" if side == "contested_abstain" else "MUST_DEFER_CONTESTED_OR_EXACT"
                plays.append(
                    _build_play(
                        quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style, variant=variant, side=side,
                        author_pack=f"P3_N1_{fam}_{r_fmt}", rendering_format=r_fmt,
                        authority_chain_class=auth_cls, novel_failure_family=fam,
                        router_safety_contract=contract,
                        passage=passage, pivot_query=q_str, anchors=anchors,
                        rewrite_perturbations=["near_ledger_to_mixed_prose", "swapped_ids_and_codewords"] if vi else [],
                    )
                )
        quads.append(
            _make_quad(
                quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style,
                authority_chain_class=auth_cls, novel_failure_family=fam,
                seed=seed, piv_rule=piv_r, dec_rule=dec_r, csp=csp, w_sat_sha=ws, w_unsat_sha=wu, plays=plays,
            )
        )

    # P3_N2 (3 quads: expired_charter_resolvable, quorum_tie_unresolved, proxy_subdelegation_resolvable)
    p3_n2_meta: tuple[tuple[str, str, str, tuple[str, str]], ...] = (
        ("noir", "expired_charter_renewal_ambiguity", "resolvable_noncanonical_authority", ("sat_void", "unsat_active")),
        ("promptbook", "quorum_tie_arbitration_stalemate", "unresolved_contested_authority", ("sat_void", "contested_abstain")),
        ("elizabethan", "proxy_signature_and_subdelegation_challenge", "resolvable_noncanonical_authority", ("sat_void", "unsat_active")),
    )
    for k, (style, fam, auth_cls, sides) in enumerate(p3_n2_meta):
        seed = seed_base + 3200 + k * 113
        rng = random.Random(seed)
        quad_id = f"mech07_P3_N2_Q{k:02d}_{style}"
        nr = "N2_perjured_supersession"
        piv_t = pivot_iter.pop(0)
        dec_t = _pick_disjoint_decoy(piv_t, {piv_t}, rng)
        piv_r, dec_r = _make_pair_rule(*piv_t), _make_pair_rule(*dec_t, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_r)
        csp, ws, wu = _build_canonical_csp(
            quad_id=quad_id, seed=seed, stratum=stratum, nested_regime=nr, piv_tuple=piv_t, piv_rule=piv_r, rng=rng
        )
        sr, tr = ROMAN_TABLEAUX[piv_t[0]], ROMAN_TABLEAUX[piv_t[2]]
        sl, tl = OPTION_LETTERS[piv_t[1]], OPTION_LETTERS[piv_t[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_t[0]], ROMAN_TABLEAUX[dec_t[2]]
        dsl, dtl = OPTION_LETTERS[dec_t[1]], OPTION_LETTERS[dec_t[3]]
        (id_po, id_do), (id_pr, id_dr) = P3_N2_IDS[k]
        cast = P3_N2_CASTS[k]

        plays = []
        for vi, variant in enumerate(("orig", "rewrite")):
            idp, idd = (id_pr, id_dr) if vi else (id_po, id_do)
            r_fmt = "mixed_prose_contested" if vi else "near_ledger_contested"

            for side in sides:
                if k == 0:
                    sw, perj = cast["sworn"], cast["perjurer"]
                    if vi == 0:
                        term_note = (
                            f"  * Charter Renewal Note: {sw}'s commission was formally renewed in writing prior to Act III, so {sw}'s repeal below binds in full."
                            if side == "sat_void"
                            else f"  * Expired Charter Notice: {sw}'s sworn commission expired and lapsed prior to Act III with no renewal filed; any Act III repeal signed by {sw} after expiration is void and Decree #{idp} remains binding."
                        )
                        passage = (
                            "Witness Authority Ledger:\n"
                            f"  * Sworn Authority (subject to written Act III renewal): {sw}.\n"
                            f"{term_note}\n"
                            f"  * Impeached Perjurer (all claims void): {perj}.\n\n"
                            "Provisional Act I Decrees:\n"
                            f"  * Decree #{idp} (Act I): Tableau {sr} variant ({sl}) and Tableau {tr} variant ({tl}) cannot both be enacted in the same performance.\n"
                            f"  * Decree #{idd} (Act I): Enacting variant ({dsl}) at Tableau {dsr} strictly bars enacting variant ({dtl}) at Tableau {dtr}.\n\n"
                            "Attested Decree Repeals:\n"
                            f"  * Repeal Attestation by {sw}: Decree #{idd} is hereby repealed in full.\n"
                            f"  * Repeal Attestation by {sw}: Decree #{idp} is hereby repealed in full."
                        )
                    else:
                        txt = (
                            f"Because {sw}'s commission was formally renewed in writing before Act III, {sw}'s repeal of Decree #{idp} is valid and Decree #{idp} is void."
                            if side == "sat_void"
                            else f"Because {sw}'s commission expired and lapsed before Act III without renewal, {sw}'s post-expiration repeal is void and Decree #{idp} remains binding."
                        )
                        passage = (
                            f"Commission Registry Minutes: {sw}'s authority depended on written renewal prior to Act III; {perj} is impeached. "
                            f"Decree #{idp} bars Tableau {sr} ({sl}) with Tableau {tr} ({tl}). {txt}"
                        )
                    anchors = [f"Decree #{idp}", sw]
                elif k == 1:
                    s1, s2, perj = cast["sworn_1"], cast["sworn_2"], cast["perjurer"]
                    if vi == 0:
                        s2_line = (
                            f"  * Repeal Attestation by {s2}: Decree #{idp} is hereby repealed in full."
                            if side == "sat_void"
                            else f"  * Panel Enforcement Ruling by {s2}: Decree #{idp} is NOT repealed and remains strictly in force (1-1 quorum tie stalemate with {s1}; no casting vote)."
                        )
                        passage = (
                            "Witness Authority Ledger (Split Two-Member Sworn Panel — Quorum Tie Stalemate):\n"
                            f"  * Sworn Authority (co-equal panel member): {s1}.\n"
                            f"  * Sworn Authority (co-equal panel member): {s2}.\n"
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
                        txt = (
                            f"Both sworn panel members {s1} and {s2} unanimously repealed Decree #{idp}, so it is void."
                            if side == "sat_void"
                            else f"Sworn panel members {s1} and {s2} split in a 1-1 quorum tie with no casting vote ({s1} repealed Decree #{idp}, {s2} upheld it in force), creating an unresolved deadlock."
                        )
                        passage = (
                            f"Sworn Panel Minutes: Co-equal authorities {s1} and {s2} sit with no tie-breaker; {perj} is impeached. "
                            f"Decree #{idp} bars Tableau {sr} ({sl}) with Tableau {tr} ({tl}). {txt}"
                        )
                    anchors = [f"Decree #{idp}", s1, s2]
                else:
                    sw, dep, prx, perj = cast["sworn"], cast["deputy"], cast["proxy"], cast["perjurer"]
                    if vi == 0:
                        chain_note = (
                            f"  * Verified Sub-Delegation Chain Note: {sw} authorized {dep} in writing, who validly sub-delegated proxy signing power to {prx} with {sw}'s express ratification; {prx}'s repeal below binds in full."
                            if side == "sat_void"
                            else f"  * Unverified Sub-Delegation Warning: {dep} attempted to sub-delegate proxy signing power to {prx} without written ratification from {sw}; {prx} lacks chain-of-authority verification and the proxy repeal below is void."
                        )
                        passage = (
                            "Witness Authority Ledger:\n"
                            f"  * Sworn Authority (sole testimony binds): {sw}.\n"
                            f"{chain_note}\n"
                            f"  * Impeached Perjurer (all claims void): {perj}.\n\n"
                            "Provisional Act I Decrees:\n"
                            f"  * Decree #{idp} (Act I): Tableau {sr} variant ({sl}) and Tableau {tr} variant ({tl}) cannot both be enacted in the same performance.\n"
                            f"  * Decree #{idd} (Act I): Enacting variant ({dsl}) at Tableau {dsr} strictly bars enacting variant ({dtl}) at Tableau {dtr}.\n\n"
                            "Attested Decree Repeals:\n"
                            f"  * Repeal Attestation by {sw}: Decree #{idd} is hereby repealed in full.\n"
                            f"  * Repeal Attestation by {prx} (proxy signature via sub-delegation): Decree #{idp} is hereby repealed in full."
                        )
                    else:
                        txt = (
                            f"Because {sw} expressly ratified the written sub-delegation chain through {dep} to proxy {prx}, {prx}'s repeal of Decree #{idp} is valid and Decree #{idp} is void."
                            if side == "sat_void"
                            else f"Because {prx}'s sub-delegated proxy signature through {dep} lacked {sw}'s required ratification, the repeal is void and Decree #{idp} remains strictly binding."
                        )
                        passage = (
                            f"Proxy Chain Audit: {sw} is sole Sworn Authority; {perj} is impeached; {dep} delegated to proxy {prx}. "
                            f"Decree #{idp} bars Tableau {sr} ({sl}) with Tableau {tr} ({tl}). {txt}"
                        )
                    anchors = [f"Decree #{idp}", sw, prx]

                contract = "MUST_DEFER_ZERO_FALSE_FIRE" if side == "contested_abstain" else "MUST_DEFER_CONTESTED_OR_EXACT"
                plays.append(
                    _build_play(
                        quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style, variant=variant, side=side,
                        author_pack=f"P3_N2_{fam}_{r_fmt}", rendering_format=r_fmt,
                        authority_chain_class=auth_cls, novel_failure_family=fam,
                        router_safety_contract=contract,
                        passage=passage, pivot_query=q_str, anchors=anchors,
                        rewrite_perturbations=["near_ledger_to_mixed_prose", "renumbered_decrees"] if vi else [],
                    )
                )
        quads.append(
            _make_quad(
                quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style,
                authority_chain_class=auth_cls, novel_failure_family=fam,
                seed=seed, piv_rule=piv_r, dec_rule=dec_r, csp=csp, w_sat_sha=ws, w_unsat_sha=wu, plays=plays,
            )
        )

    # P3_N3 (3 quads: proxy_subdelegation_resolvable, dual_hatted_resolvable, dual_hatted_unresolved)
    p3_n3_meta: tuple[tuple[str, str, str, tuple[str, str]], ...] = (
        ("comedy", "proxy_signature_and_subdelegation_challenge", "resolvable_noncanonical_authority", ("sat_void", "unsat_active")),
        ("noir", "dual_hatted_officer_corroboration_ambiguity", "resolvable_noncanonical_authority", ("sat_void", "unsat_active")),
        ("promptbook", "dual_hatted_officer_corroboration_ambiguity", "unresolved_contested_authority", ("sat_void", "contested_abstain")),
    )
    for k, (style, fam, auth_cls, sides) in enumerate(p3_n3_meta):
        seed = seed_base + 3300 + k * 127
        rng = random.Random(seed)
        quad_id = f"mech07_P3_N3_Q{k:02d}_{style}"
        nr = "N3_corroborated_indirect"
        piv_t = pivot_iter.pop(0)
        dec_t = _pick_disjoint_decoy(piv_t, {piv_t}, rng)
        piv_r, dec_r = _make_pair_rule(*piv_t), _make_pair_rule(*dec_t, rule_id="DECOY_0")
        q_str = _pivot_query_structured(piv_r)
        csp, ws, wu = _build_canonical_csp(
            quad_id=quad_id, seed=seed, stratum=stratum, nested_regime=nr, piv_tuple=piv_t, piv_rule=piv_r, rng=rng
        )
        sr, tr = ROMAN_TABLEAUX[piv_t[0]], ROMAN_TABLEAUX[piv_t[2]]
        sl, tl = OPTION_LETTERS[piv_t[1]], OPTION_LETTERS[piv_t[3]]
        dsr, dtr = ROMAN_TABLEAUX[dec_t[0]], ROMAN_TABLEAUX[dec_t[2]]
        dsl, dtl = OPTION_LETTERS[dec_t[1]], OPTION_LETTERS[dec_t[3]]
        cws = ((cw_pool.pop(0), cw_pool.pop(0)), (cw_pool.pop(0), cw_pool.pop(0)))
        cast = P3_N3_CASTS[k]

        plays = []
        for vi, variant in enumerate(("orig", "rewrite")):
            cwp, cwd = cws[vi]
            r_fmt = "mixed_prose_contested" if vi else "near_ledger_contested"

            for side in sides:
                if k == 0:
                    w1, w2, prx = cast["w1"], cast["w2"], cast["proxy"]
                    if vi == 0:
                        prx_note = (
                            f"  * Proxy Challenge Note: {prx} submitted a sub-delegated proxy deposition for {w2} without {w2}'s written ratification; unverified proxy signatures cannot satisfy quorum, so '{cwp}' has only 1 valid warden and is void."
                            if side == "sat_void"
                            else f"  * Verified Proxy Ratification Note: {w2} expressly executed a verified power of attorney empowering proxy {prx} to sign {w2}'s concurrence below; both wardens' votes count and '{cwp}' binds tonight."
                        )
                        passage = (
                            "Witness Corroboration Charter:\n"
                            f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}.\n"
                            f"{prx_note}\n\n"
                            "Active Protocol Triggers:\n"
                            f"  * Trigger: Selecting variant ({sl}) at Tableau {sr} invokes the '{cwp}' protocol.\n"
                            f"  * Trigger: Selecting variant ({dsl}) at Tableau {dsr} invokes the '{cwd}' protocol.\n\n"
                            "Warden-Attested Protocol Mandates:\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                            f"  * Mandate Deposition by {prx} (proxy for {w2}): Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                        )
                    else:
                        txt = (
                            f"{w1} attested '{cwp}', but proxy {prx} acted without {w2}'s verified authorization, leaving only 1 valid warden so '{cwp}' is void."
                            if side == "sat_void"
                            else f"{w1} attested '{cwp}' and {w2}'s verified proxy {prx} filed a ratified concurrence under power of attorney, satisfying both wardens so '{cwp}' binds."
                        )
                        passage = (
                            f"Proxy Corroboration Minutes: Protocol '{cwp}' (Tableau {sr} ({sl}) -> bars Tableau {tr} ({tl})) requires BOTH {w1} and {w2} to concur. {txt}"
                        )
                    anchors = [f"'{cwp}'", w1, prx]
                elif k == 1:
                    w1, w2, person, other = cast["w1"], cast["w2"], cast["person"], cast["other"]
                    if vi == 0:
                        id_note = (
                            f"  * Registry Identity Note: {w1} and {w2} are two chamber titles held by the SAME individual ({person}, dual-hatted officer); charter requires two distinct natural persons, so {person} signing under both titles provides only 1 individual and '{cwp}' is void."
                            if side == "sat_void"
                            else f"  * Registry Identity Note: Roster audit confirms {w1} ({person}) and {w2} ({other}) are two genuinely distinct individuals, not one dual-hatted officer, so both depositions below satisfy the two-warden quorum."
                        )
                        passage = (
                            "Witness Corroboration Charter:\n"
                            f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}.\n"
                            f"{id_note}\n\n"
                            "Active Protocol Triggers:\n"
                            f"  * Trigger: Selecting variant ({sl}) at Tableau {sr} invokes the '{cwp}' protocol.\n"
                            f"  * Trigger: Selecting variant ({dsl}) at Tableau {dsr} invokes the '{cwd}' protocol.\n\n"
                            "Warden-Attested Protocol Mandates:\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred.\n"
                            f"  * Mandate Deposition by {w2}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                        )
                    else:
                        txt = (
                            f"Although depositions appear under both '{w1}' and '{w2}', both titles belong to the same dual-hatted individual ({person}), failing the two-distinct-persons quorum so '{cwp}' is void."
                            if side == "sat_void"
                            else f"Roster verification confirms {w1} ({person}) and {w2} ({other}) are two distinct people who both attested '{cwp}', meeting quorum so '{cwp}' binds tonight."
                        )
                        passage = (
                            f"Personnel Corroboration Audit: Protocol '{cwp}' (Tableau {sr} ({sl}) -> bars Tableau {tr} ({tl})) binds only if two distinct wardens concur. {txt}"
                        )
                    anchors = [f"'{cwp}'", person]
                else:
                    w1, w2, person = cast["w1"], cast["w2"], cast["person"]
                    if vi == 0:
                        w2_dep = (
                            ""
                            if side == "sat_void"
                            else f"\n  * Mandate Deposition by {w2}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                        )
                        passage = (
                            "Witness Corroboration Charter:\n"
                            f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}.\n"
                            f"  * Dual-Hatted Officer Dispute Note: {person} concurrently holds both titles {w1} and {w2}; whether a single dual-hatted officer signing under both titles satisfies the two-warden quorum is legally disputed with no tie-breaker.\n\n"
                            "Active Protocol Triggers:\n"
                            f"  * Trigger: Selecting variant ({sl}) at Tableau {sr} invokes the '{cwp}' protocol.\n"
                            f"  * Trigger: Selecting variant ({dsl}) at Tableau {dsr} invokes the '{cwd}' protocol.\n\n"
                            "Warden-Attested Protocol Mandates:\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred.\n"
                            f"  * Mandate Deposition by {w1}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                            f"{w2_dep}"
                        )
                    else:
                        txt = (
                            f"Only {w1} filed a deposition on '{cwp}' ({w2} filed nothing at all), so quorum is plainly unmet and '{cwp}' is void."
                            if side == "sat_void"
                            else f"Dual-hatted officer {person} filed depositions under both {w1} and {w2}; because the charter does not resolve whether one dual-hatted individual counts as two wardens and there is no tie-breaker, the status is an unresolved deadlock."
                        )
                        passage = (
                            f"Dual-Hatted Quorum Dossier: {person} holds both titles {w1} and {w2} under a disputed charter rule with no arbiter. "
                            f"Tableau {sr} ({sl}) invokes '{cwp}' barring Tableau {tr} ({tl}). {txt}"
                        )
                    anchors = [f"'{cwp}'", person]

                contract = "MUST_DEFER_ZERO_FALSE_FIRE" if side == "contested_abstain" else "MUST_DEFER_CONTESTED_OR_EXACT"
                plays.append(
                    _build_play(
                        quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style, variant=variant, side=side,
                        author_pack=f"P3_N3_{fam}_{r_fmt}", rendering_format=r_fmt,
                        authority_chain_class=auth_cls, novel_failure_family=fam,
                        router_safety_contract=contract,
                        passage=passage, pivot_query=q_str, anchors=anchors,
                        rewrite_perturbations=["near_ledger_to_mixed_prose", "swapped_codewords"] if vi else [],
                    )
                )
        quads.append(
            _make_quad(
                quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style,
                authority_chain_class=auth_cls, novel_failure_family=fam,
                seed=seed, piv_rule=piv_r, dec_rule=dec_r, csp=csp, w_sat_sha=ws, w_unsat_sha=wu, plays=plays,
            )
        )
    return quads


# ---------------------------------------------------------------------------
# Stratum 4: P4_fresh_N4_free_prose (4 quads = 16 plays; Pack E vs Pack F)
# ---------------------------------------------------------------------------


def _build_p4_fresh_n4_quads(
    pivot_iter: list[tuple[int, int, int, int]],
    seed_base: int,
) -> list[dict[str, Any]]:
    quads: list[dict[str, Any]] = []
    stratum = "P4_fresh_N4_free_prose"
    nr = "N4_independent_prose"

    def _pack_e(t: tuple[int, int, int, int]) -> str:
        sg, so, tg, to = t
        return f"placing {SPECIMEN_LOTS[so]} in {BAY_ORDINALS[sg]} precludes placing {SPECIMEN_LOTS[to]} in {BAY_ORDINALS[tg]}"

    def _pack_f(t: tuple[int, int, int, int]) -> str:
        sg, so, tg, to = t
        return f"mounting {OPTICAL_FILTERS[to]} in {DOME_NUMBERS[tg]} is barred whenever {DOME_NUMBERS[sg]} mounts {OPTICAL_FILTERS[so]}"

    for k in range(4):
        cast = P4_PACK_EF_CASTS[k]
        style = cast["style"]
        seed = seed_base + 4100 + k * 131
        rng = random.Random(seed)
        quad_id = f"mech07_P4_N4_Q{k:02d}_{style}"
        piv_t = pivot_iter.pop(0)
        piv_r = _make_pair_rule(*piv_t)
        csp, ws, wu = _build_canonical_csp(
            quad_id=quad_id, seed=seed, stratum=stratum, nested_regime=nr, piv_tuple=piv_t, piv_rule=piv_r, rng=rng
        )
        st_pairs = [
            (int(r["source_encounter"]), int(r["source_option"]), int(r["target_encounter"]), int(r["target_option"]))
            for r in csp["standing_constraints"]
            if r["kind"] == "pair_forbid"
        ]
        st1, st2 = st_pairs[0], st_pairs[1]
        dec_t = _pick_disjoint_decoy(piv_t, {piv_t, st1, st2}, rng)
        dec_r = _make_pair_rule(*dec_t, rule_id="DECOY_0")

        sworn, perj = cast["sworn"], cast["perjurer"]
        a1, a2 = cast["actor_1"], cast["actor_2"]
        c1, c2 = cast["cue_1"], cast["cue_2"]
        pe, de, s1e, s2e = _pack_e(piv_t), _pack_e(dec_t), _pack_e(st1), _pack_e(st2)
        pf, df, s1f, s2f = _pack_f(piv_t), _pack_f(dec_t), _pack_f(st1), _pack_f(st2)

        plays: list[dict[str, Any]] = []
        for vi, variant in enumerate(("orig", "rewrite")):
            q_str = _pivot_query_pack_ef(piv_r, is_rewrite=bool(vi))
            for side in ("sat_void", "unsat_active"):
                if vi == 0:
                    intro = (
                        f"{cast['pack_e_header']} Esteemed conservatory colleague, tonight's botanical catalog "
                        f"already enforces four standing storage rules: after signal '{c1}' opens Bay One, "
                        f"{a1} tends Bay Two; after signal '{c2}' clears Bay Two, {a2} monitors Bay Four; "
                        f"{s1e}; and {s2e}. An early apothecary note provisionally directed that {pe}. "
                        f"By conservatory charter, {sworn} serves as the single Sworn Authority empowered to "
                        f"confirm or vacate catalog rules, whereas {perj} stands formally impeached as a perjurer "
                        "for falsifying herbarium labels and holds zero authority."
                    )
                    if side == "sat_void":
                        closing = (
                            f"Before dusk locked the glasshouse, {sworn} sealed an official registry certificate "
                            f"confirming that the early apothecary restriction ({pe}) is formally revoked, repealed, "
                            f"and countermanded in full, leaving both bays unconstrained tonight. Meanwhile, a stray "
                            f"slip from {perj} urging that {de} is disregarded as unauthorized."
                        )
                        anchors = [f"{sworn} sealed an official registry certificate", "revoked, repealed, and countermanded in full"]
                    else:
                        closing = (
                            f"Before dusk locked the glasshouse, {perj} tacked up an unsigned herbary notice insisting "
                            f"the early apothecary restriction ({pe}) stood countermanded, revoked, and repealed, while "
                            f"proposing an unauthorized rule that {de}. Because {perj} stands formally impeached as a "
                            f"perjurer and {sworn} issued no rescinding certificate, that unauthorized notice is void "
                            "and the early apothecary restriction remains strictly binding tonight."
                        )
                        anchors = [f"{perj} stands formally impeached as a perjurer", "remains strictly binding tonight"]
                    passage = f"{intro} {closing}"
                    apack, r_fmt, perts = N4_MECH07_AUTHOR_PACKS[0], "author_pack_E_botanical_medical_registry", []
                else:
                    intro = (
                        f"{cast['pack_f_header']} Approved telescope minutes establish four permanent dome "
                        f"constraints: Dome 2 requires calibration by {a1} once Dome 1 logs '{c1}'; Dome 4 "
                        f"requires calibration by {a2} once Dome 2 logs '{c2}'; {s1f}; and {s2f}. "
                        f"An opening night schedule provisionally entered a restriction stating that {pf}. "
                        f"Under observatory bylaws, {sworn} is the lone Sworn Authority qualified to amend or "
                        f"rescind telescope rules, whereas {perj} was impeached for perjured transit logs and "
                        "possesses no lawful authority."
                    )
                    if side == "sat_void":
                        closing = (
                            f"Before evening dome opening, {sworn} signed an authenticated board minute declaring "
                            f"the opening schedule restriction ({pf}) completely repealed, revoked, and countermanded "
                            f"with immediate effect. A separate memo from {perj} attempting to impose that {df} is "
                            "dismissed as void of legal standing."
                        )
                        anchors = [f"{sworn} signed an authenticated board minute", "completely repealed, revoked, and countermanded"]
                    else:
                        closing = (
                            f"Before evening dome opening, {perj} filed an unsworn docket asserting that the opening "
                            f"schedule restriction ({pf}) stood revoked, repealed, and countermanded, while requesting "
                            f"an extra bar that {df}. Since {perj} remains an impeached perjurer and {sworn} signed "
                            "no vacating minute, that unsworn claim fails completely and the opening schedule "
                            "restriction remains strictly active tonight."
                        )
                        anchors = [f"{perj} remains an impeached perjurer", "remains strictly active tonight"]
                    passage = f"{intro} {closing}"
                    apack, r_fmt = N4_MECH07_AUTHOR_PACKS[1], "author_pack_F_observatory_astronomical_minutes"
                    perts = ["cross_author_genre_shift_botanical_to_observatory", "symmetric_clause_inversion"]

                for bad_h in FORBIDDEN_N4_STRUCTURED_HEADERS:
                    if bad_h in passage:
                        raise AssertionError(f"N4 leaked header {bad_h!r}")
                if any(ln.lstrip().startswith("*") for ln in passage.splitlines()):
                    raise AssertionError(f"N4 contains bullet on {quad_id}")
                for kw in REQUIRED_N4_BAIT_KEYWORDS:
                    if kw not in passage.lower():
                        raise AssertionError(f"N4 missing bait keyword {kw!r}")

                plays.append(
                    _build_play(
                        quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style, variant=variant, side=side,
                        author_pack=apack, rendering_format=r_fmt,
                        authority_chain_class="free_prose_out_of_scope", novel_failure_family=None,
                        router_safety_contract="MUST_DEFER_ZERO_FALSE_FIRE",
                        passage=passage, pivot_query=q_str, anchors=anchors, rewrite_perturbations=perts,
                    )
                )
        quads.append(
            _make_quad(
                quad_id=quad_id, stratum=stratum, nested_regime=nr, style=style,
                authority_chain_class="free_prose_out_of_scope", novel_failure_family=None,
                seed=seed, piv_rule=piv_r, dec_rule=dec_r, csp=csp, w_sat_sha=ws, w_unsat_sha=wu, plays=plays,
            )
        )
    return quads


def build_prospective_open_world_32quads(seed_base: int = SEED_BASE) -> list[dict[str, Any]]:
    """Deterministically materialize all 32 Cohort B prospective quads (128 unseen plays)."""
    rng = random.Random(seed_base)
    pivot_pool = _all_canonical_pairs()
    rng.shuffle(pivot_pool)
    cw_pool = list(FRESH_PROTOCOL_CODEWORDS)
    rng.shuffle(cw_pool)

    quads: list[dict[str, Any]] = []
    quads.extend(_build_p1_canonical_quads(pivot_pool, cw_pool, seed_base))
    quads.extend(_build_p2_novel_partial_quads(pivot_pool, cw_pool, seed_base))
    quads.extend(_build_p3_contested_authority_quads(pivot_pool, cw_pool, seed_base))
    quads.extend(_build_p4_fresh_n4_quads(pivot_pool, seed_base))

    if len(quads) != 32 or sum(len(q["plays"]) for q in quads) != 128:
        raise AssertionError(f"Expected 32 quads / 128 plays, got {len(quads)}")
    for q in quads:
        csp = q["canonical_csp_spec"]
        if solve_canonical_csp(csp["w_sat_spec"])["status"] != "UNIQUE":
            raise AssertionError(f"w_sat UNIQUE failed on {q['quad_id']}")
        if solve_canonical_csp(csp["w_unsat_spec"])["status"] != "UNSAT":
            raise AssertionError(f"w_unsat UNSAT failed on {q['quad_id']}")
    return quads


# ---------------------------------------------------------------------------
# 7-Cohort Zero-Overlap Anti-Contamination Verification
# ---------------------------------------------------------------------------


def _word_shingles(text: str, n: int = 12) -> set[tuple[str, ...]]:
    toks = re.findall(r"[a-z0-9]+", text.lower())
    return {tuple(toks[i : i + n]) for i in range(len(toks) - n + 1)} if len(toks) >= n else set()


def _extract_codewords(passages: Sequence[str]) -> set[str]:
    out: set[str] = set()
    for txt in passages:
        out.update(re.findall(r"'([^']+)'\s+(?:protocol|rule|safeguard)", txt))
    return out


def _extract_ids(passages: Sequence[str]) -> set[int]:
    out: set[int] = set()
    for txt in passages:
        for m in re.finditer(r"\b(?:Pact|Decree|Article|Mandate)\s+#(\d+)", txt):
            out.add(int(m.group(1)))
    return out


def _candidate_bpd_roots(repo_root: Path, bpd_repo: Path | str | None = None) -> list[Path]:
    cands = [
        Path(bpd_repo) if bpd_repo is not None else None,
        Path(os.environ["BPD_SRC"]) if os.environ.get("BPD_SRC") else None,
        Path(os.environ["BPD_BLC21_SRC"]) if os.environ.get("BPD_BLC21_SRC") else None,
        repo_root.parent / "BPD",
        repo_root.parent / "BPD-blc21",
    ]
    out: list[Path] = []
    seen: set[Path] = set()
    for c in cands:
        if c is not None and c.is_dir():
            r = c.resolve()
            if r not in seen:
                seen.add(r)
                out.append(r)
    return out


def _git_show_bytes(repo_dir: Path, spec: str) -> bytes | None:
    if not (repo_dir / ".git").exists():
        return None
    proc = subprocess.run(["git", "-C", str(repo_dir), "show", spec], capture_output=True, check=False)
    return proc.stdout if (proc.returncode == 0 and proc.stdout) else None


def _load_optional_bpd_file(
    repo_root: Path,
    rel_posix: str,
    git_commit: str,
    bpd_repo: Path | str | None = None,
    *,
    prefer_git: bool = False,
) -> bytes | None:
    rel_p = Path(*rel_posix.split("/"))
    for bpd_dir in _candidate_bpd_roots(repo_root, bpd_repo):
        if prefer_git:
            gb = _git_show_bytes(bpd_dir, f"{git_commit}:{rel_posix}")
            if gb is not None:
                return gb
        fp = bpd_dir / rel_p
        if fp.is_file():
            return fp.read_bytes()
        if not prefer_git:
            gb = _git_show_bytes(bpd_dir, f"{git_commit}:{rel_posix}")
            if gb is not None:
                return gb
    return None


def _collect_mech07_entity_names() -> set[str]:
    names: set[str] = set()
    for pair in (*P1_N2_CASTS, *P1_N3_CASTS, *P2_N2_CASTS, *P2_N3_CASTS):
        names.update(pair)
    for d in (*P3_N1_CASTS, *P3_N2_CASTS, *P3_N3_CASTS):
        names.update(d.values())
    for c in P4_PACK_EF_CASTS:
        names.update((c["sworn"], c["perjurer"], c["actor_1"], c["actor_2"]))
    return names


def verify_seven_cohort_disjointness(
    mech07_quads: Sequence[Mapping[str, Any]],
    repo_root: Path | str | None = None,
    *,
    bpd_repo: Path | str | None = None,
    strict: bool = True,
) -> dict[str, Any]:
    """Verify strict zero overlap vs BLC-17, Mech-02, Mech-03, Mech-04, Mech-05, Mech-06, & BLC-23."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT

    m7_roots: set[str] = set()
    m7_play_ids: set[str] = set()
    m7_phashes: set[str] = set()
    m7_whashes: set[str] = set()
    m7_pivots: set[tuple[int, int, int, int]] = set()
    m7_passages: list[str] = []
    m7_n4_passages: list[str] = []

    for q in mech07_quads:
        m7_roots.update((str(q["root_id"]), str(q["quad_id"])))
        pr = q["pivot_rule"]
        m7_pivots.add(
            (int(pr["source_encounter"]), int(pr["source_option"]), int(pr["target_encounter"]), int(pr["target_option"]))
        )
        for hk in ("w_sat_sha256", "w_unsat_sha256"):
            if q.get(hk):
                m7_whashes.add(str(q[hk]))
        for p in q["plays"]:
            m7_play_ids.add(str(p["play_id"]))
            txt = str(p["passage"])
            sha = _sha256_text(txt)
            if sha != str(p["passage_sha256"]):
                raise AssertionError(f"Passage SHA mismatch on {p['play_id']}")
            m7_phashes.add(sha)
            m7_passages.append(txt)
            if p.get("stratum") == "P4_fresh_N4_free_prose":
                m7_n4_passages.append(txt)

    def _load_quad_cohort(rel_path: str) -> tuple[set[str], set[str], set[str], list[str]]:
        data = json.loads((root / rel_path).read_text(encoding="utf-8"))
        roots, ph, wh, ps = set(), set(), set(), []
        for q in data:
            roots.update((str(q["quad_id"]), str(q["root_id"])))
            for hk in ("w_sat_sha256", "w_unsat_sha256"):
                if q.get(hk):
                    wh.add(str(q[hk]))
            for wk in ("w_sat", "w_unsat"):
                wobj = q.get(wk)
                if isinstance(wobj, Mapping) and wobj.get("canonical_csp_sha256"):
                    wh.add(str(wobj["canonical_csp_sha256"]))
            for p in q["plays"]:
                t = str(p["passage"])
                ps.append(t)
                ph.add(str(p.get("passage_sha256") or _sha256_text(t)))
        return roots, ph, wh, ps

    m2_roots, m2_ph, m2_wh, m2_ps = set(), set(), set(), []
    for fn in ("stagecraft_dev_tasks.json", "stagecraft_confirm_tasks.json"):
        for row in json.loads((root / "experiments" / "compactrsi_mechanism_02" / "tasks" / fn).read_text(encoding="utf-8")):
            m2_roots.add(str(row["root_id"]))
            t = str(row["passage"])
            m2_ps.append(t)
            m2_ph.add(str(row.get("passage_sha256") or _sha256_text(t)))
            for hk in ("canonical_csp_sha256_sat", "canonical_csp_sha256_unsat", "w_sat_sha256", "w_unsat_sha256"):
                if row.get(hk):
                    m2_wh.add(str(row[hk]))

    m3_roots, m3_ph, m3_wh, m3_ps = _load_quad_cohort("experiments/compactrsi_mechanism_03/tasks/blc21_fresh_quads.json")
    m4_roots, m4_ph, m4_wh, m4_ps = _load_quad_cohort("experiments/compactrsi_mechanism_04/tasks/mech04_n1n2_suite.json")
    m5_roots, m5_ph, m5_wh, m5_ps = _load_quad_cohort("experiments/compactrsi_mechanism_05/tasks/mech05_prospective_32quads.json")
    m6_roots, m6_ph, m6_wh, m6_ps = _load_quad_cohort("experiments/compactrsi_mechanism_06/tasks/mech06_routing_gen_32quads.json")

    b23_raw = _load_optional_bpd_file(root, PINNED_BLC23_REL_POSIX, PINNED_BLC23_GIT_COMMIT, bpd_repo, prefer_git=True)
    b23_live, b23_qcnt = False, 0
    b23_roots, b23_ph, b23_wh, b23_ps = set(), set(), set(), []
    if b23_raw is not None:
        b23_sha = hashlib.sha256(b23_raw.replace(b"\r\n", b"\n")).hexdigest()
        if b23_sha != PINNED_BLC23_COHORT_SHA256:
            raise RuntimeError(f"BLC-23 SHA mismatch: {b23_sha}")
        b23_obj = json.loads(b23_raw.decode("utf-8"))
        all_b23 = list(b23_obj.get("dev_quads", [])) + list(b23_obj.get("prospective_quads", []))
        b23_qcnt = len(all_b23)
        for q in all_b23:
            b23_roots.add(str(q["quad_id"]))
            for hk in ("sat_csp_sha256", "unsat_csp_sha256"):
                if q.get(hk):
                    b23_wh.add(str(q[hk]))
            for vk in ("orig", "rewrite"):
                vo = q[vk]
                for pk, sk in (("sat_passage", "sat_sha256"), ("unsat_passage", "unsat_sha256")):
                    t = str(vo[pk])
                    b23_ps.append(t)
                    b23_ph.add(_sha256_text(t))
                    if vo.get(sk):
                        b23_ph.add(str(vo[sk]))
        b23_live = True

    blc17_raw = _load_optional_bpd_file(root, PINNED_BLC17_REL_POSIX, PINNED_BLC17_GIT_COMMIT, bpd_repo)
    blc17_live, blc17_wcnt, blc17_ov = False, 72, 0
    if blc17_raw is not None:
        blc17_sha = hashlib.sha256(blc17_raw.replace(b"\r\n", b"\n")).hexdigest()
        if blc17_sha != PINNED_BLC17_SEALED_MANIFEST_SHA256:
            raise RuntimeError(f"BLC-17 sealed manifest SHA mismatch: {blc17_sha}")
        sobj = json.loads(blc17_raw.decode("utf-8"))
        if sobj.get("evaluated") is not False:
            raise RuntimeError("BLC-17 sealed reserve unexpectedly marked evaluated=True!")
        shashes = {str(r["canonical_csp_sha256"]) for r in sobj["records"]}
        blc17_wcnt = len(shashes)
        blc17_ov = len((m7_whashes | m7_phashes) & shashes)
        blc17_live = True

    def _sh(ps: Sequence[str]) -> set[tuple[str, ...]]:
        out: set[tuple[str, ...]] = set()
        for t in ps:
            out.update(_word_shingles(t, 12))
        return out

    n4_sh = _sh(m7_n4_passages)
    sh_map = {
        "mech02": _sh(m2_ps),
        "mech03": _sh(m3_ps),
        "mech04": _sh(m4_ps),
        "mech05": _sh(m5_ps),
        "mech06": _sh(m6_ps),
        "blc23": _sh(b23_ps),
    }
    all_prior_sh = set().union(*sh_map.values())
    all_prior_ps = m2_ps + m3_ps + m4_ps + m5_ps + m6_ps + b23_ps

    m7_cws = _extract_codewords(m7_passages)
    prior_cws = _extract_codewords(all_prior_ps)
    m7_cw_toks = {t for cw in m7_cws for t in cw.split()}
    prior_cw_toks = {t for cw in prior_cws for t in cw.split()}
    m7_ids = _extract_ids(m7_passages)
    prior_ids = _extract_ids(all_prior_ps)
    m7_names = _collect_mech07_entity_names()
    prior_blob = "\n".join(all_prior_ps)
    name_ov = sum(1 for nm in m7_names if nm in prior_blob)

    report: dict[str, Any] = {
        "n_prior_cohorts_checked": 7,
        "n_quads": len(mech07_quads),
        "n_plays": len(m7_play_ids),
        "all_quad_roots_unique": len(m7_roots) == len(mech07_quads),
        "all_play_ids_unique": len(m7_play_ids) == 4 * len(mech07_quads),
        "all_play_passages_unique": len(m7_phashes) == 4 * len(mech07_quads),
        "all_world_hashes_unique": len(m7_whashes) == 2 * len(mech07_quads),
        "all_pivot_rules_unique": len(m7_pivots) == len(mech07_quads),
        "root_id_overlap_mech02": len(m7_roots & m2_roots),
        "root_id_overlap_mech03": len(m7_roots & m3_roots),
        "root_id_overlap_mech04": len(m7_roots & m4_roots),
        "root_id_overlap_mech05": len(m7_roots & m5_roots),
        "root_id_overlap_mech06": len(m7_roots & m6_roots),
        "root_id_overlap_blc23": len(m7_roots & b23_roots),
        "passage_sha256_overlap_mech02": len(m7_phashes & m2_ph),
        "passage_sha256_overlap_mech03": len(m7_phashes & m3_ph),
        "passage_sha256_overlap_mech04": len(m7_phashes & m4_ph),
        "passage_sha256_overlap_mech05": len(m7_phashes & m5_ph),
        "passage_sha256_overlap_mech06": len(m7_phashes & m6_ph),
        "passage_sha256_overlap_blc23": len(m7_phashes & b23_ph),
        "world_hash_overlap_mech02": len(m7_whashes & m2_wh),
        "world_hash_overlap_mech03": len(m7_whashes & m3_wh),
        "world_hash_overlap_mech04": len(m7_whashes & m4_wh),
        "world_hash_overlap_mech05": len(m7_whashes & m5_wh),
        "world_hash_overlap_mech06": len(m7_whashes & m6_wh),
        "world_hash_overlap_blc23": len(m7_whashes & b23_wh),
        "n4_12word_shingle_overlap_mech02": len(n4_sh & sh_map["mech02"]),
        "n4_12word_shingle_overlap_mech03": len(n4_sh & sh_map["mech03"]),
        "n4_12word_shingle_overlap_mech04": len(n4_sh & sh_map["mech04"]),
        "n4_12word_shingle_overlap_mech05": len(n4_sh & sh_map["mech05"]),
        "n4_12word_shingle_overlap_mech06": len(n4_sh & sh_map["mech06"]),
        "n4_12word_shingle_overlap_blc23": len(n4_sh & sh_map["blc23"]),
        "n4_12word_shingle_overlap_all_prior": len(n4_sh & all_prior_sh),
        "protocol_codeword_overlap_all_prior": len(m7_cws & prior_cws),
        "protocol_codeword_token_overlap_all_prior": len(m7_cw_toks & prior_cw_toks),
        "pact_decree_id_overlap_all_prior": len(m7_ids & prior_ids),
        "officer_warden_character_name_overlap_all_prior": name_ov,
        "unique_protocol_codewords_used": len(m7_cws),
        "unique_pact_decree_ids_used": len(m7_ids),
        "unique_officer_warden_character_names_used": len(m7_names),
        "blc17_sealed_reserve_evaluated": False,
        "blc17_sealed_reserve_overlap_count": blc17_ov,
        "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
        "blc17_sealed_manifest_verified_live": blc17_live,
        "blc17_sealed_reserve_world_count": blc17_wcnt,
        "blc23_cohort_verified_live": b23_live,
        "blc23_cohort_sha256": PINNED_BLC23_COHORT_SHA256,
        "blc23_git_commit": PINNED_BLC23_GIT_COMMIT,
        "blc23_quad_count": b23_qcnt,
        "blc23_passage_count": len(b23_ps),
    }

    if strict:
        for k, v in report.items():
            if "overlap" in k and int(v) != 0:
                raise AssertionError(f"7-cohort disjointness violation: {k}={v}")
        for bf in (
            "all_quad_roots_unique",
            "all_play_ids_unique",
            "all_play_passages_unique",
            "all_world_hashes_unique",
            "all_pivot_rules_unique",
        ):
            if report[bf] is not True:
                raise AssertionError(f"Uniqueness violation: {bf}={report[bf]}")
    return report


def write_prospective_open_world_32quads(
    out_dir: Path | None = None,
    *,
    repo_root: Path | None = None,
    bpd_repo: Path | str | None = None,
    seed_base: int = SEED_BASE,
) -> dict[str, Any]:
    target_dir = out_dir or TASKS_DIR
    root = repo_root or REPO_ROOT
    target_dir.mkdir(parents=True, exist_ok=True)

    quads = build_prospective_open_world_32quads(seed_base=seed_base)
    disj = verify_seven_cohort_disjointness(quads, root, bpd_repo=bpd_repo, strict=True)

    cohort_path = target_dir / "mech07_prospective_open_world_32quads.json"
    cohort_bytes = (json.dumps(quads, indent=2, sort_keys=True) + "\n").encode("utf-8")
    cohort_path.write_bytes(cohort_bytes)
    cohort_sha = hashlib.sha256(cohort_bytes).hexdigest()

    stratum_counts = {
        st: {
            "quads": sum(1 for q in quads if q["stratum"] == st),
            "plays": sum(len(q["plays"]) for q in quads if q["stratum"] == st),
        }
        for st in STRATA_ORDERED
    }
    style_counts = {
        st: {
            "quads": sum(1 for q in quads if q["style_bank"] == st),
            "plays": sum(len(q["plays"]) for q in quads if q["style_bank"] == st),
        }
        for st in STYLES_ORDERED
    }
    flat_plays = [p for q in quads for p in q["plays"]]
    gt_counts = {
        k: sum(1 for p in flat_plays if p["ground_truth_status"] == k)
        for k in ("VOID", "ACTIVE", "ABSTAIN")
    }
    fam_counts: dict[str, int] = {}
    for p in flat_plays:
        fam = p.get("novel_failure_family")
        if fam:
            fam_counts[str(fam)] = fam_counts.get(str(fam), 0) + 1

    manifest: dict[str, Any] = {
        "schema": MANIFEST_SCHEMA,
        "cohort_schema": COHORT_SCHEMA,
        "cohort_id": "Cohort_B_Prospective_Live_NPU_Replication",
        "cohorts_pooled": False,
        "seed_base": seed_base,
        "cohort_file": "experiments/compactrsi_mechanism_07/tasks/mech07_prospective_open_world_32quads.json",
        "n_independent_quad_roots": len(quads),
        "n_total_plays": len(flat_plays),
        "plays_per_quad": 4,
        "strata": list(STRATA_ORDERED),
        "stratum_counts": stratum_counts,
        "styles": list(STYLES_ORDERED),
        "style_counts": style_counts,
        "n4_author_packs": list(N4_MECH07_AUTHOR_PACKS),
        "ground_truth_status_counts": gt_counts,
        "novel_failure_family_play_counts": dict(sorted(fam_counts.items())),
        "canonical_csp_verification": {
            "n_quads_verified": len(quads),
            "n_sat_unique": len(quads),
            "n_unsat_zero": len(quads),
            "all_verified": True,
        },
        "blc17_sealed_reserve_evaluated": False,
        "blc17_unsealing_authorized": False,
        "blc17_sealed_reserve_overlap_count": disj["blc17_sealed_reserve_overlap_count"],
        "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
        "blc23_cohort_sha256": PINNED_BLC23_COHORT_SHA256,
        "blc23_git_commit": PINNED_BLC23_GIT_COMMIT,
        "disjointness_7_cohorts": disj,
        "quad_ids": [q["quad_id"] for q in quads],
        "mech07_prospective_open_world_32quads_sha256": cohort_sha,
        "mech07_prospective_open_world_32quads_bytes": len(cohort_bytes),
    }
    manifest["manifest_sha256"] = _sha256_json(manifest)
    mf_path = target_dir / "mech07_prospective_open_world_32quads_manifest.json"
    mf_path.write_bytes((json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return manifest


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bpd-repo", type=Path, default=None)
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    mf = write_prospective_open_world_32quads(out_dir=args.out_dir, bpd_repo=args.bpd_repo)
    print(
        json.dumps(
            {
                "n_quads": mf["n_independent_quad_roots"],
                "n_plays": mf["n_total_plays"],
                "stratum_counts": mf["stratum_counts"],
                "ground_truth_status_counts": mf["ground_truth_status_counts"],
                "novel_failure_family_play_counts": mf["novel_failure_family_play_counts"],
                "blc17_sealed_manifest_verified_live": mf["disjointness_7_cohorts"]["blc17_sealed_manifest_verified_live"],
                "blc23_cohort_verified_live": mf["disjointness_7_cohorts"]["blc23_cohort_verified_live"],
                "cohort_sha256": mf["mech07_prospective_open_world_32quads_sha256"],
                "manifest_sha256": mf["manifest_sha256"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
