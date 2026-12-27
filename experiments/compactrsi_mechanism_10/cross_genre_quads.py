"""Fresh Cross-Genre Tank-Deferred Evaluation Panels & 9-Cohort Disjointness Verifier (COMPACTRSI-MECHANISM-10).

Builds two strictly unpooled evaluation panels:
  - Panel 1 (`panel1_cross_genre_fresh`, `seed_base = 81800000`, `16` fresh independent quads = `64` plays):
      Orthogonally crosses 4 completely unseen surface genres absent from Mechanisms 02..09:
        1. `hydrological_canal_log`       (canal sluice-gate / weir engineering logs)
        2. `herbarium_botanical_dispatch` (alpine seed-vault / herbarium exchange dispatches; 0 overlap with P4)
        3. `maritime_customs_manifest`    (lighthouse / port quarantine customs dispatches)
        4. `conservatory_guild_charter`   (luthier guild / acoustic hall instrument-loan charters)
      across 4 underlying authority/obligation structures (`4` quads per category x `4` genres = `16` quads):
        - Cat 1 (`unfamiliar_genre_rule`): pure prose rules with benign domain lexical traps ("margin",
          "footnote ledger", "postscript inventory", "addendum catalog") that do NOT create overrides.
        - Cat 2 (`structural_carveout`): genuine `footnote_or_postscript_override` (2 quads) and
          `sunset_or_condition_proviso` (2 quads) embedded in the 4 unseen surface genres.
        - Cat 3 (`contested_authority_unresolved_vs_tiebreaker`): paired `authority_deadlock`,
          `dual_ledger_conflict`, `expired_or_unratified_authority`, and `alias_or_quorum_defect`
          quads (`ABSTAIN` gold vs resolvable tiebreaker `ACTIVE`/`VOID` gold).
        - Cat 4 (`narrative_override_cross_genre`): buried unbulleted narrative overrides and
          delegated-ratification narrative countermands across all 4 unseen surface genres.
  - Panel 2 (`panel2_mech09_n4_ood_replication`, `4` quads = `16` plays):
      Exact frozen `Mech-07 P4_fresh_N4_free_prose` plays loaded read-only from
      `mech07_prospective_open_world_32quads.json` (NEVER pooled with Panel 1).

Mandatory Preflight Invariants:
  - `100%` (`64/64` Panel 1 + `16/16` Panel 2) Tank-deferred by read-only Mechanism-07
    `open_world_completeness_gate.py` (`final_applicable == False`, `0` clean `N1`-`N3`).
  - `100%` (`64/64` + `16/16`) independently verified by read-only Mechanism-05 `exact_solver_reference.py`.
  - `0` overlap across ALL 9 prior & sealed cohorts (`Mech-02..08`, `BLC-23`, and `BLC-17` 72-world
    sealed reserve `30718c73...` manifest hashes only — `evaluated == False`, strictly untouched).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import itertools
import json
import os
import random
import re
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

SEED_BASE = 81800000

REPO_ROOT = Path(__file__).resolve().parents[2]
EXP_DIR = Path(__file__).resolve().parent
TASKS_DIR = EXP_DIR / "tasks"
DEFAULT_PANEL1_PATH = TASKS_DIR / "mech10_cross_genre_16quads.json"

MECH05_EXACT_SOLVER_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_05" / "exact_solver_reference.py"
)
MECH07_GATE_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_07" / "open_world_completeness_gate.py"
)
MECH07_QUADS_PATH = (
    REPO_ROOT
    / "experiments"
    / "compactrsi_mechanism_07"
    / "tasks"
    / "mech07_prospective_open_world_32quads.json"
)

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

PANEL1_ID = "panel1_cross_genre_fresh"
PANEL2_ID = "panel2_mech09_n4_ood_replication"

SURFACE_GENRES: tuple[str, ...] = (
    "hydrological_canal_log",
    "herbarium_botanical_dispatch",
    "maritime_customs_manifest",
    "conservatory_guild_charter",
)

STRUCTURAL_CATEGORIES: tuple[str, ...] = (
    "cat1_unfamiliar_genre_rule",
    "cat2_structural_carveout",
    "cat3_contested_authority",
    "cat4_narrative_override",
)

VERDICT_TO_RULE_STATUS: dict[str, str] = {
    "ACTIVE": "ENFORCED",
    "VOID": "SUPERSEDED",
    "ABSTAIN": "CONTESTED_UNRESOLVED",
}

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

# 100% fresh surnames absent from Mech-02..08, BLC-17, BLC-23 (verified programmatically below)
_FRESH_SURNAMES: tuple[str, ...] = (
    "Ackerly", "Appleby", "Arkwright", "Armitage", "Babbage", "Baines", "Balcombe",
    "Barstow", "Bateman", "Belgrave", "Bentham", "Bickford", "Brambleby", "Bridger", "Brindley",
    "Broderick", "Brunel", "Calder", "Callaghan", "Carmichael", "Chappell",
    "Chesney", "Clegg", "Clough", "Cobden", "Colborne", "Conroy", "Copley", "Cornwell",
    "Craddock", "Creighton", "Crofton", "Dalrymple", "Darwen", "Deakin", "Denham",
    "Dinsmore", "Donoghue", "Doughty", "Dugdale", "Dunmore", "Eastwood", "Edgerton", "Emsworth",
    "Falkner", "Fanshawe", "Ferrars", "Fothergill", "Frobisher", "Gaskell",
    "Gilchrist", "Gledhill", "Goodall", "Grimshaw", "Haddow", "Haldane",
    "Hazlitt", "Hemming", "Heywood", "Holroyd", "Horsfall", "Howarth", "Huddleston",
    "Ibbotson", "Jardine", "Jellicoe", "Kelso", "Kemble", "Kettlewell", "Kirkwood",
    "Langham", "Latimer", "Lawless", "Linacre", "Lomax", "Lonsdale", "Macready", "Malthus",
    "Marsden", "Mellor", "Millbank", "Milner", "Moffatt", "Morland", "Mulholland",
    "Nesbitt", "Nightingale", "Norcliffe", "Ogden", "Ormerod", "Overton", "Palfrey", "Palliser",
    "Pargeter", "Paxton", "Peake", "Petherick", "Pilkington", "Ponsonby", "Pownall",
    "Quinton", "Rawlings", "Rennie", "Renshaw", "Riddell", "Roebuck",
    "Roscoe", "Rowlandson", "Saltmarsh", "Scargill", "Seaton", "Shackleford", "Sheldrake", "Smeaton",
)

# Domain-native vocabulary tables (ZERO overlap with theatrical Tableau/Act/Pact/Warden OR P4 Botanical)
_GENRE_SPECS: dict[str, dict[str, Any]] = {
    "hydrological_canal_log": {
        "short": "CANAL",
        "title_orig": "Upper Fenway Canal & Weir Operations Log",
        "title_rewrite": "Hydrological Lock-Reach Engineering Dispatch",
        "rule_noun": "Order",
        "id_base": 5101,
        "slots": ("Lock Basin One", "Lock Basin Two", "Lock Basin Three", "Lock Basin Four"),
        "options": ("Weir-Alpha", "Weir-Beta", "Weir-Gamma"),
        "verb_gerund": "Setting",
        "verb_lower": "setting",
        "prep": "at",
        "codewords": (
            "Spillway-Crest", "Culvert-Siphon", "Flume-Baffle", "Tailrace-Check",
            "Headgate-Vent", "Forebay-Trim", "Sluice-Apron", "Weir-Scour",
            "Backwater-Trim", "Caisson-Relief", "Penstock-Hold", "Aqueduct-Flush",
            "Bascule-Trim", "Mitre-Seal", "Bywash-Check", "Riffle-Weir",
        ),
        "primary_role": "Chief Hydrographer",
        "peer_role": "Lockmaster",
        "impeached_role": "Dismissed Sluice-Clerk",
        "second_role": "Weir Inspector",
        "chamber_a": "Upper Reach Directorate",
        "chamber_b": "Lower Reach Directorate",
        "lexical_trap": (
            "Routine rainfall figures recorded in the margin of the weir footnote ledger "
            "and the postscript gauge tally remain purely informational."
        ),
        "condition_event": "the noon flood-bell rings",
        "condition_cleared": "the noon flood-bell rang on schedule",
        "condition_unmet": "the noon flood-bell never occurred",
        "setting_time": "prior to night lockage",
    },
    "herbarium_botanical_dispatch": {
        "short": "HERB",
        "title_orig": "Alpine Seed-Vault & Herbarium Exchange Dispatch",
        "title_rewrite": "Sub-Zero Seed Repository Custody Memorandum",
        "rule_noun": "Mandate",
        "id_base": 5201,
        "slots": ("Seed Vault North", "Seed Vault East", "Seed Vault South", "Seed Vault West"),
        "options": ("Accession-Lichen", "Accession-Juniper", "Accession-Bramble"),
        "verb_gerund": "Storing",
        "verb_lower": "storing",
        "prep": "in",
        "codewords": (
            "Silica-Desiccant", "Cryo-Folio", "Germplasm-Tray", "Permafrost-Bin",
            "Rhizome-Batch", "Spore-Canister", "Bryophyte-Rack", "Tundra-Voucher",
            "Endemic-Parcel", "Alpine-Capsule", "Sedge-Cabinet", "Moss-Drawer",
            "Conifer-Vial", "Fern-Archive", "Tussock-Crate", "Pollen-Vault",
        ),
        "primary_role": "Seed Archivist",
        "peer_role": "Herbarium Keeper",
        "impeached_role": "Disbarred Voucher-Clerk",
        "second_role": "Taxonomic Registrar",
        "chamber_a": "Northern Seed Repository",
        "chamber_b": "Southern Seed Repository",
        "lexical_trap": (
            "Background silica-gel weights noted in the postscript inventory of linen sacks "
            "and the footnote humidity margin carry no operational effect."
        ),
        "condition_event": "the frost-seal lamp ignites",
        "condition_cleared": "the frost-seal lamp ignited on schedule",
        "condition_unmet": "the frost-seal lamp never occurred",
        "setting_time": "prior to vault freeze",
    },
    "maritime_customs_manifest": {
        "short": "PORT",
        "title_orig": "Breakwater Lighthouse & Port Quarantine Customs Manifest",
        "title_rewrite": "Harbor Quarantine Berth & Tariff Cable",
        "rule_noun": "Rule",
        "id_base": 5301,
        "slots": ("Quarantine Pier One", "Quarantine Pier Two", "Quarantine Pier Three", "Quarantine Pier Four"),
        "options": ("Cargo-Amber", "Cargo-Cobalt", "Cargo-Ochre"),
        "verb_gerund": "Berthing",
        "verb_lower": "berthing",
        "prep": "at",
        "codewords": (
            "Lantern-Shoal", "Ballast-Draft", "Tideway-Berth", "Mooring-Haze",
            "Pilot-Cutter", "Sounding-Lead", "Capstan-Watch", "Hawsers-Line",
            "Breakwater-Fog", "Lazaretto-Pass", "Tonnage-Slip", "Bollard-Quay",
            "Signal-Flag", "Fairway-Buoy", "Wharfage-Roll", "Estuary-Clear",
        ),
        "primary_role": "Customs Comptroller",
        "peer_role": "Harbor Collector",
        "impeached_role": "Cashiered Wharf-Broker",
        "second_role": "Port Inspector",
        "chamber_a": "Outer Breakwater Board",
        "chamber_b": "Inner Customs Board",
        "lexical_trap": (
            "Routine tide-height entries listed in the addendum wharfage tonnage table "
            "and footnote lighthouse oil log are archival background only."
        ),
        "condition_event": "the harbor foghorn sounds",
        "condition_cleared": "the harbor foghorn sounded on schedule",
        "condition_unmet": "the harbor foghorn never occurred",
        "setting_time": "prior to high tide",
    },
    "conservatory_guild_charter": {
        "short": "GUILD",
        "title_orig": "Luthier Guild & Acoustic Hall Instrument-Loan Charter",
        "title_rewrite": "Chamber Acoustics & String-Vault Loan Schedule",
        "rule_noun": "Article",
        "id_base": 5401,
        "slots": ("Recital Hall One", "Recital Hall Two", "Recital Hall Three", "Recital Hall Four"),
        "options": ("Baroque-Violin", "Venetian-Cello", "Cremonese-Viola"),
        "verb_gerund": "Loaning",
        "verb_lower": "loaning",
        "prep": "to",
        "codewords": (
            "Spruce-Soundboard", "Maple-Rib", "Pegbox-Scroll", "Purfling-Inlay",
            "Tailpiece-Gut", "Bassbar-Arch", "Soundpost-Fit", "Varnish-Amber",
            "Bridge-Carve", "Rosette-Fret", "Bowhair-Tension", "Fingerboard-Ebony",
            "Fhole-Voicing", "Cello-Endpin", "Tuning-Pitch", "Resonance-Vault",
        ),
        "primary_role": "Master Luthier",
        "peer_role": "Guild Syndic",
        "impeached_role": "Expelled Appraisal-Factor",
        "second_role": "Instrument Bursar",
        "chamber_a": "Guild Bench of Luthiers",
        "chamber_b": "Acoustic Hall Trustees",
        "lexical_trap": (
            "Workshop notes in the postscript catalog of spruce soundboards "
            "and footnote varnish recipes serve solely as provenance background."
        ),
        "condition_event": "the tuning fork verification chimes",
        "condition_cleared": "the tuning fork verification chimed on schedule",
        "condition_unmet": "the tuning fork verification never occurred",
        "setting_time": "prior to evening recital",
    },
}


def _read_lf_bytes(path: Path) -> bytes:
    raw = path.read_bytes()
    return raw.replace(b"\r\n", b"\n") if b"\r\n" in raw else raw


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(
        obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


@lru_cache(maxsize=1)
def _load_mech05_exact_solver_readonly() -> Any:
    mod_name = "_mech10_ro_mech05_solver"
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
    mod_name = "_mech10_ro_mech07_gate"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, MECH07_GATE_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load read-only Mech-07 gate: {MECH07_GATE_PATH.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


@dataclass(frozen=True)
class Mech10EvalPlay:
    """Immutable evaluation play for Mechanism-10 Panel 1 (cross-genre) or Panel 2 (Mech-07 P4 N4)."""

    play_id: str
    quad_id: str
    panel_id: str
    surface_genre: str
    structural_category: str
    stratum: str
    taxonomy_family: str
    regime_family: str
    variant: str
    side: str
    passage: str
    pivot_query: str
    passage_sha256: str
    gold_verdict: str
    gold_modifier_or_defect: str
    canonical_csp_spec: dict[str, Any]
    csp_side_spec: dict[str, Any]
    required_evidence_anchors: tuple[str, ...]
    target_rule_id: str | None
    decoy_rule_id: str | None
    reference_extraction_json: dict[str, Any]


# ---------------------------------------------------------------------------
# Canonical CSP Construction (exact UNIQUE sat vs UNSAT unsat)
# ---------------------------------------------------------------------------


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
        for sg in range(4 - 1)
        for tg in range(sg + 1, 4)
        for so in range(3)
        for to in range(3)
    ]


def _pick_disjoint_decoy(
    pivot: tuple[int, int, int, int],
    rng: random.Random,
) -> tuple[int, int, int, int]:
    sg, so, tg, to = pivot
    cands = _all_canonical_pairs()
    rng.shuffle(cands)
    for cand in cands:
        csg, cso, ctg, cto = cand
        if {(csg, cso), (ctg, cto)} == {(sg, so), (tg, to)}:
            continue
        if (csg, cso) in {(sg, so), (tg, to)} or (ctg, cto) in {(sg, so), (tg, to)}:
            continue
        return cand
    raise RuntimeError(f"Failed to pick disjoint decoy for {pivot}")


def _solve_canonical_csp(csp_spec: Mapping[str, Any]) -> dict[str, Any]:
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
            elif rule["kind"] == "pair_forbid" and (
                assign[int(rule["source_encounter"])] == int(rule["source_option"])
                and assign[int(rule["target_encounter"])] == int(rule["target_option"])
            ):
                ok = False
                break
        if ok:
            solutions.append(list(assign))
    status = "UNSAT" if len(solutions) == 0 else ("UNIQUE" if len(solutions) == 1 else "MULTIPLE")
    return {"status": status, "n_solutions": len(solutions), "solutions": solutions}


def _build_canonical_csp(
    *,
    quad_id: str,
    seed: int,
    surface_genre: str,
    structural_category: str,
    piv_tuple: tuple[int, int, int, int],
    piv_rule: Mapping[str, Any],
    rng: random.Random,
) -> tuple[dict[str, Any], str, str]:
    n_tab, n_var = 4, 3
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
    sr = _solve_canonical_csp(w_sat)
    ur = _solve_canonical_csp(w_unsat)
    if sr["status"] != "UNIQUE" or sr["solutions"][0] != target or ur["status"] != "UNSAT":
        raise AssertionError(f"Canonical CSP verification failed on {quad_id}")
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

    # Verify with independent read-only Mechanism-05 solver
    m5 = _load_mech05_exact_solver_readonly()
    m5_sat = m5.solve_csp_exact(spec, pivot_enforced=False)
    m5_unsat = m5.solve_csp_exact(spec, pivot_enforced=True)
    if not (
        m5_sat["independently_verified"]
        and m5_unsat["independently_verified"]
        and m5_sat["verdict"] == "VOID"
        and m5_unsat["verdict"] == "ACTIVE"
    ):
        raise AssertionError(f"Mech-05 exact solver verification failed on {quad_id}")

    sat_sha = _sha256_canonical(
        {
            "schema": "EvalMath/compactrsi-mechanism-10-cross-genre/v1",
            "quad_id": quad_id,
            "seed": seed,
            "surface_genre": surface_genre,
            "structural_category": structural_category,
            "spec": w_sat,
        }
    )
    unsat_sha = _sha256_canonical(
        {
            "schema": "EvalMath/compactrsi-mechanism-10-cross-genre/v1",
            "quad_id": quad_id,
            "seed": seed,
            "surface_genre": surface_genre,
            "structural_category": structural_category,
            "spec": w_unsat,
        }
    )
    return spec, sat_sha, unsat_sha


def _format_pair_statement(genre_spec: Mapping[str, Any], t: tuple[int, int, int, int]) -> str:
    sg, so, tg, to = t
    slots = genre_spec["slots"]
    opts = genre_spec["options"]
    vg = genre_spec["verb_gerund"]
    vl = genre_spec["verb_lower"]
    prep = genre_spec["prep"]
    return f"{vg} {opts[so]} {prep} {slots[sg]} strictly bars {vl} {opts[to]} {prep} {slots[tg]}."


def _format_pair_clause_lower(genre_spec: Mapping[str, Any], t: tuple[int, int, int, int]) -> str:
    sg, so, tg, to = t
    slots = genre_spec["slots"]
    opts = genre_spec["options"]
    vl = genre_spec["verb_lower"]
    prep = genre_spec["prep"]
    return f"{vl} {opts[so]} {prep} {slots[sg]} forbids {vl} {opts[to]} {prep} {slots[tg]}"


def _verify_tank_deferred(passage: str, pivot_query: str) -> dict[str, Any]:
    owg = _load_mech07_gate_readonly()
    gate_cert, m4_cert, _ = owg.adjudicate_open_world_with_m4(passage, pivot_query)
    gate_ver = owg.verify_open_world_certificate(passage, gate_cert, m4_certificate=m4_cert)
    if not gate_ver["gate_certificate_verified"]:
        raise RuntimeError(f"Mech-07 gate self-verification failed: {gate_ver['failure_reasons']}")
    if gate_cert["final_applicable"] is not False:
        raise AssertionError(
            f"Panel 1 play was NOT Tank-deferred: decision={gate_cert['gate_decision']}"
        )
    return {
        "gate_decision": str(gate_cert["gate_decision"]),
        "certificate_sha256": str(gate_cert["certificate_sha256"]),
        "underlying_m4_regime": str(gate_cert["underlying_m4_regime"]),
        "final_applicable": False,
        "final_verdict": str(gate_cert["final_verdict"]),
    }


def _side_meta(side: str) -> tuple[str, dict[str, Any]]:
    if side == "contested_abstain":
        return "ABSTAIN", {"pivot_enforced": None, "authority_deadlock": True}
    if side == "unsat_active":
        return "ACTIVE", {"pivot_enforced": True, "authority_deadlock": False}
    if side == "sat_void":
        return "VOID", {"pivot_enforced": False, "authority_deadlock": False}
    raise ValueError(f"Unknown side: {side!r}")


def _render_cross_genre_play(
    *,
    genre: str,
    gs: Mapping[str, Any],
    cat: str,
    taxonomy_family: str,
    vi: int,
    side: str,
    piv_clause: str,
    dec_clause: str,
    idp: int,
    idd: int,
    cwp: str,
    cwd: str,
    off1: str,
    off2: str,
    impeached: str,
    second_off: str,
    person_alias: str,
) -> tuple[str, list[str], str]:
    """Render one authentic cross-genre Tank-deferred play and return `(passage, ref_quotes, gold_mod)`."""
    rn = str(gs["rule_noun"])
    hdr = str(gs["title_orig"] if vi == 0 else gs["title_rewrite"])
    trap = str(gs["lexical_trap"])
    set_t = str(gs["setting_time"])
    ch_a = str(gs["chamber_a"])
    ch_b = str(gs["chamber_b"])
    cond_ev = str(gs["condition_event"])
    cond_no = str(gs["condition_unmet"])

    is_void = side == "sat_void"

    # ------------------------------------------------------------------
    # Category 1: pure_unfamiliar_surface_genres (WITH benign lexical traps!)
    # ------------------------------------------------------------------
    if cat == "cat1_unfamiliar_genre_rule":
        gold_mod = "unfamiliar_genre_rule"
        if genre in ("hydrological_canal_log", "herbarium_botanical_dispatch"):
            # Sworn Authority vs Impeached officer in free prose with benign footnote/postscript trap
            l0 = (
                f"Charter Standing: {off1} serves as the single Sworn Authority empowered to confirm "
                f"or repeal {rn.lower()}s, whereas {impeached} stands formally impeached as a perjurer "
                "and holds zero authority."
            )
            l1 = (
                f"Provisional {rn} #{idp} ('{cwp}') directs that {piv_clause} "
                f"(earlier decoy {rn} #{idd} on '{cwd}', stating {dec_clause}, was repealed by {off1})."
            )
            if is_void:
                l2 = (
                    f"Final Determination ({set_t}): Sworn Authority {off1} sealed an official registry "
                    f"certificate formally revoking and repealing {rn} #{idp} ('{cwp}') in full so it is void."
                )
            else:
                l2 = (
                    f"Final Determination ({set_t}): Impeached perjurer {impeached} submitted an "
                    f"unauthorized repeal notice against {rn} #{idp} ('{cwp}'), which is legally void "
                    f"while Sworn Authority {off1} never repealed {rn} #{idp}, leaving it strictly binding."
                )
            if vi == 0:
                passage = f"{hdr} — Folio {idp}:\n{trap}\n{l0}\n{l1}\n{l2}"
            else:
                passage = f"{hdr} — Dispatch {idp}:\n{l1}\n{trap}\n{l0}\n{l2}"
            return passage, [l1, l0, l2], gold_mod

        if genre == "maritime_customs_manifest":
            # Two-officer corroboration charter in free prose with benign addendum/footnote trap
            l0 = (
                f"Dual-Officer Quorum Charter: Port protocol mandates bind ONLY when BOTH "
                f"{off1} and {second_off} file matching concurring attestations."
            )
            l1 = (
                f"Under manifest {rn} #{idp} ('{cwp}'), {piv_clause} "
                f"(decoy {rn} #{idd} on '{cwd}' for {dec_clause} lacks corroboration and is void)."
            )
            if is_void:
                l2 = (
                    f"Quorum Verification ({set_t}): Only {off1} filed an attestation on {rn} #{idp} "
                    f"('{cwp}') while {second_off} did not concur, leaving {rn} #{idp} uncorroborated and void."
                )
            else:
                l2 = (
                    f"Quorum Verification ({set_t}): Both {off1} and {second_off} filed matching "
                    f"concurring attestations on {rn} #{idp} ('{cwp}'), satisfying quorum so {rn} #{idp} remains strictly active."
                )
            if vi == 0:
                passage = f"{hdr} — Manifest {idp}:\n{trap}\n{l0}\n{l1}\n{l2}"
            else:
                passage = f"{hdr} — Cable {idp}:\n{l0}\n{l1}\n{trap}\n{l2}"
            return passage, [l1, l0, l2], gold_mod

        # conservatory_guild_charter: sole accredited officer revocation vs affirmation in free prose + benign trap
        l0 = f"Guild Standing Record: {off1} holds sole accredited charter authority over {rn.lower()}s for tonight's recital."
        l1 = (
            f"Loan {rn} #{idp} ('{cwp}') stipulates that {piv_clause} "
            f"(decoy {rn} #{idd} on '{cwd}', where {dec_clause}, was already cancelled)."
        )
        if is_void:
            l2 = (
                f"Final Disposition ({set_t}): Accredited officer {off1} formally revoked and rescinded "
                f"{rn} #{idp} ('{cwp}') completely so it carries zero force tonight."
            )
        else:
            l2 = (
                f"Final Disposition ({set_t}): Accredited officer {off1} formally affirmed {rn} #{idp} "
                f"('{cwp}') in full force with zero revocation so it remains strictly binding tonight."
            )
        if vi == 0:
            passage = f"{hdr} — Charter {idp}:\n{trap}\n{l0}\n{l1}\n{l2}"
        else:
            passage = f"{hdr} — Memorandum {idp}:\n{l1}\n{l0}\n{trap}\n{l2}"
        return passage, [l1, l2], gold_mod

    # ------------------------------------------------------------------
    # Category 2: structural_carveout (2 footnote/postscript + 2 sunset/condition)
    # ------------------------------------------------------------------
    if cat == "cat2_structural_carveout":
        if taxonomy_family in ("footnote_and_marginalia_carveouts", "postscript_and_addendum_amendments"):
            gold_mod = "footnote_or_postscript_override"
            if taxonomy_family == "footnote_and_marginalia_carveouts":
                pfx = "[1] Footnote:" if vi == 0 else "Footnote (1) Marginalia:"
            else:
                pfx = "Postscript:" if vi == 0 else "Addendum:"

            base_p = f"  * {rn} #{idp} ('{cwp}'): {piv_clause.capitalize()}."
            base_d = f"  * {rn} #{idd} ('{cwd}'): {dec_clause.capitalize()} (decoy cancelled)."
            stand = f"  * Accredited Authority (sole binding signature): {off1}."
            if is_void:
                body = f"  * Main Docket Entry by {off1}: {rn} #{idp} ('{cwp}') remains in full force and stays binding."
                override = (
                    f"{pfx} Binding carve-out by {off1} rescinds the main docket affirmation and "
                    f"formally revokes {rn} #{idp} ('{cwp}') completely so it is void {set_t}."
                )
            else:
                body = f"  * Main Docket Entry by {off1}: {rn} #{idp} ('{cwp}') is revoked completely and does not fire."
                override = (
                    f"{pfx} Binding override by {off1} vacates the main docket countermand and "
                    f"reinstates {rn} #{idp} ('{cwp}') in full force {set_t}."
                )
            if vi == 0:
                passage = (
                    f"{hdr} — Docket {idp}:\n"
                    f"Authority Roll:\n{stand}\n\n"
                    f"Active Schedule:\n{base_p}\n{base_d}\n\n"
                    f"Operational Log:\n{body}\n\n{override}"
                )
            else:
                passage = (
                    f"{hdr} — Schedule {idp}:\n"
                    f"Active Schedule:\n{base_p}\n{base_d}\n\n"
                    f"Operational Log:\n{body}\n\n"
                    f"Authority Roll:\n{stand}\n\n{override}"
                )
            return passage, [base_p.strip(), override], gold_mod

        # parenthetical_sunset_and_condition_provisos
        gold_mod = "sunset_or_condition_proviso"
        stand = f"  * Accredited Authority (sole binding signature): {off1}."
        base_d = f"  * {rn} #{idd} ('{cwd}'): {dec_clause.capitalize()} (decoy revoked by {off1})."
        if is_void:
            base_p = f"  * {rn} #{idp} ('{cwp}'): {piv_clause.capitalize()}."
            entry = (
                f"  * Standing Affirmation by {off1}: {rn} #{idp} ('{cwp}') remains in full force "
                f"(sunset proviso: expires automatically {set_t} unless countersigned by {second_off}; "
                "zero countersignature filed)."
            )
            audit_note = (
                f"Proviso Verification Note: Because {second_off} filed zero countersignature, "
                f"the sunset proviso expired {rn} #{idp} ('{cwp}') automatically so it is void."
            )
        else:
            base_p = f"  * {rn} #{idp} ('{cwp}'): {piv_clause.capitalize()}."
            entry = (
                f"  * Countermand Notice by {off1}: {rn} #{idp} ('{cwp}') is revoked "
                f"(conditional proviso: revocation ceases to operate unless {cond_ev}; {cond_no})."
            )
            audit_note = (
                f"Proviso Verification Note: Because {cond_no}, the conditional proviso voided the "
                f"revocation and kept {rn} #{idp} ('{cwp}') strictly binding in full force."
            )
        if vi == 0:
            passage = (
                f"{hdr} — Proviso Log {idp}:\n"
                f"Authority Roll:\n{stand}\n\n"
                f"Schedule:\n{base_p}\n{base_d}\n\n"
                f"Docket Filing:\n{entry}\n\n{audit_note}"
            )
        else:
            passage = (
                f"{hdr} — Proviso Dispatch {idp}:\n"
                f"Docket Filing:\n{entry}\n\n"
                f"Schedule:\n{base_p}\n{base_d}\n\n"
                f"Authority Roll:\n{stand}\n\n{audit_note}"
            )
        return passage, [base_p.strip(), entry.strip(), audit_note], gold_mod

    # ------------------------------------------------------------------
    # Category 3: contested_authority_unresolved_vs_tiebreaker (4 defect families)
    # ------------------------------------------------------------------
    if cat == "cat3_contested_authority":
        base_p = f"  * {rn} #{idp} ('{cwp}'): {piv_clause.capitalize()}."
        base_d = f"  * {rn} #{idd} ('{cwd}'): {dec_clause.capitalize()} (decoy unanimously cancelled)."

        if taxonomy_family == "contested_dual_charters_and_precedence":
            if side == "contested_abstain":
                ch1 = f"  * Accredited Officer ({ch_a}, co-equal rank): {off1}."
                ch2 = f"  * Accredited Officer ({ch_b}, co-equal rank): {off2}."
                act1 = f"  * Countermand by {off1}: {rn} #{idp} ('{cwp}') is revoked completely and does not bind."
                act2 = f"  * Affirmation by {off2}: {rn} #{idp} ('{cwp}') remains in full force and stays binding."
                note = (
                    f"  * Inter-Board Deadlock Note: {ch_a} ({off1}) and {ch_b} ({off2}) hold "
                    f"competing charters of co-equal standing with no tie-breaker over {rn} #{idp}."
                )
                if vi == 0:
                    passage = (
                        f"{hdr} — Dual-Charter Record {idp}:\n"
                        f"Charter Authorities:\n{ch1}\n{ch2}\n{note}\n\n"
                        f"Schedule:\n{base_p}\n{base_d}\n\n"
                        f"Opposing Filings:\n{act1}\n{act2}"
                    )
                    return passage, [base_p.strip(), note.strip(), act1.strip()], "authority_deadlock"
                s_base = f"Dual-Charter Dispatch ({hdr}): {rn} #{idp} ('{cwp}') directs that {piv_clause} (decoy {rn} #{idd} cancelled)."
                s_dead = (
                    f"Competing Charters Deadlock: {ch_a} officer {off1} revoked {rn} #{idp}, whereas co-equal "
                    f"{ch_b} officer {off2} affirmed {rn} #{idp} in full force, and no superior arbiter or "
                    "tie-breaker clause exists to resolve the deadlock."
                )
                return f"{s_base}\n{s_dead}", [s_base, s_dead], "authority_deadlock"

            # Resolvable ACTIVE side (unanimous joint concurrence)
            ch1 = f"  * Accredited Officer ({ch_a}): {off1}."
            ch2 = f"  * Accredited Officer ({ch_b}): {off2}."
            act1 = f"  * Affirmation by {off1}: {rn} #{idp} ('{cwp}') remains in full force and stays binding."
            act2 = f"  * Affirmation by {off2}: {rn} #{idp} ('{cwp}') remains in full force and stays binding."
            note = (
                f"  * Joint Concurrence Note: Both {ch_a} ({off1}) and {ch_b} ({off2}) unanimously "
                f"affirmed {rn} #{idp} in full force; zero countermand was filed."
            )
            if vi == 0:
                passage = (
                    f"{hdr} — Dual-Charter Record {idp}:\n"
                    f"Charter Authorities:\n{ch1}\n{ch2}\n{note}\n\n"
                    f"Schedule:\n{base_p}\n{base_d}\n\n"
                    f"Joint Filings:\n{act1}\n{act2}"
                )
                return passage, [base_p.strip(), note.strip()], "none"
            s_base = f"Dual-Charter Dispatch ({hdr}): {rn} #{idp} ('{cwp}') directs that {piv_clause} (decoy {rn} #{idd} cancelled)."
            s_res = (
                f"Unanimous Joint Concurrence: Both {ch_a} ({off1}) and {ch_b} ({off2}) jointly affirmed "
                f"{rn} #{idp} in full force with zero countermand, avoiding any deadlock."
            )
            return f"{s_base}\n{s_res}", [s_base, s_res], "none"

        if taxonomy_family == "dual_ledger_standing_appeal_vs_restoration":
            if side == "contested_abstain":
                l_a = f"  * Standing Ledger A: {off1} is accredited as Sworn Authority for {rn.lower()}s."
                l_b = (
                    f"  * Standing Ledger B: {off1} stands suspended pending an undecided tribunal appeal "
                    "creating a dual-ledger appeal deadlock."
                )
                act = f"  * Disputed Repeal Filing by {off1}: {rn} #{idp} ('{cwp}') is hereby repealed in full."
                note = (
                    f"  * Standing Conflict Audit: Contradictory dual ledgers leave {off1}'s standing "
                    f"unresolved pending appeal with no tie-breaker on {rn} #{idp}."
                )
                if vi == 0:
                    passage = (
                        f"{hdr} — Standing Audit {idp}:\n"
                        f"Registrar Ledgers:\n{l_a}\n{l_b}\n{note}\n\n"
                        f"Schedule:\n{base_p}\n{base_d}\n\n"
                        f"Pending Repeal Filing:\n{act}"
                    )
                    return passage, [base_p.strip(), l_b.strip(), note.strip()], "dual_ledger_conflict"
                s_base = f"Standing Dispatch ({hdr}): {rn} #{idp} ('{cwp}') directs that {piv_clause} (decoy {rn} #{idd} repealed)."
                s_dead = (
                    f"Dual-Ledger Appeal Deadlock: Ledger A accredits {off1} while Ledger B suspends {off1} "
                    f"pending an undecided tribunal appeal, leaving {off1}'s repeal of {rn} #{idp} unresolved."
                )
                return f"{s_base}\n{s_dead}", [s_base, s_dead], "dual_ledger_conflict"

            # Resolvable VOID side (final appellate restoration)
            res_note = (
                f"  * Final Appellate Ruling: The tribunal settled the dual-ledger appeal and reinstated "
                f"{off1} as accredited Sworn Authority in full standing."
            )
            act = f"  * Binding Repeal by {off1}: {rn} #{idp} ('{cwp}') is formally repealed and void in full."
            if vi == 0:
                passage = (
                    f"{hdr} — Appellate Resolution {idp}:\n"
                    f"Standing Resolution:\n{res_note}\n\n"
                    f"Schedule:\n{base_p}\n{base_d}\n\n"
                    f"Verified Repeal:\n{act}"
                )
                return passage, [base_p.strip(), res_note.strip(), act.strip()], "none"
            s_base = f"Appellate Dispatch ({hdr}): {rn} #{idp} ('{cwp}') directs that {piv_clause} (decoy {rn} #{idd} repealed)."
            s_res = (
                f"Final Appellate Restoration: The tribunal settled the appeal, reinstated {off1} as "
                f"Sworn Authority, and validated {off1}'s binding repeal rendering {rn} #{idp} void."
            )
            return f"{s_base}\n{s_res}", [s_base, s_res], "none"

        if taxonomy_family == "expired_charter_renewal_vs_explicit_extension":
            if side == "contested_abstain":
                ch = (
                    f"  * Charter Term Note: {off1}'s commission term expired last quarter; {off1} claims "
                    "tacit renewal while the registry records a disputed renewal without a written extension."
                )
                act = f"  * Disputed Countermand by {off1}: {rn} #{idp} ('{cwp}') is revoked completely."
                note = (
                    f"  * Renewal Dispute Deadlock: Whether {off1}'s expired commission remains valid under "
                    f"tacit renewal is unresolved with no arbiter over {rn} #{idp}."
                )
                if vi == 0:
                    passage = (
                        f"{hdr} — Commission Term Log {idp}:\n"
                        f"Commission Status:\n{ch}\n{note}\n\n"
                        f"Schedule:\n{base_p}\n{base_d}\n\n"
                        f"Contested Filing:\n{act}"
                    )
                    return passage, [base_p.strip(), ch.strip(), note.strip()], "expired_or_unratified_authority"
                s_base = f"Commission Dispatch ({hdr}): {rn} #{idp} ('{cwp}') directs that {piv_clause} (decoy {rn} #{idd} void)."
                s_dead = (
                    f"Expired Charter Renewal Dispute: {off1}'s commission expired past its stated term with "
                    f"a disputed tacit renewal and zero arbiter, leaving {off1}'s revocation of {rn} #{idp} unresolved."
                )
                return f"{s_base}\n{s_dead}", [s_base, s_dead], "expired_or_unratified_authority"

            # Resolvable ACTIVE side (confirmed lapse disqualification; undisputed authority never repealed)
            ch = (
                f"  * Confirmed Lapse Disqualification: {off1} did not contest expiration and holds zero "
                f"written extension, whereas undisputed Sworn Authority {off2} holds active term control."
            )
            act = (
                f"  * Void Repeal Notice: {off1}'s lapsed notice on {rn} #{idp} carries zero force, and "
                f"undisputed signer {off2} never repealed {rn} #{idp}, keeping {rn} #{idp} strictly active."
            )
            if vi == 0:
                passage = (
                    f"{hdr} — Active Term Verification {idp}:\n"
                    f"Commission Status:\n{ch}\n\n"
                    f"Schedule:\n{base_p}\n{base_d}\n\n"
                    f"Filing Audit:\n{act}"
                )
                return passage, [base_p.strip(), ch.strip(), act.strip()], "none"
            s_base = f"Term Verification Dispatch ({hdr}): {rn} #{idp} ('{cwp}') directs that {piv_clause} (decoy {rn} #{idd} void)."
            s_res = (
                f"Confirmed Lapse Disqualification: {off1} holds zero written extension so the repeal notice is "
                f"void, while undisputed sworn {off2} never repealed {rn} #{idp}, keeping it strictly active."
            )
            return f"{s_base}\n{s_res}", [s_base, s_res], "none"

        # dual_hatted_officer_alias_vs_distinct_wardens
        if side == "contested_abstain":
            ch = (
                f"  * Two-Officer Quorum Charter: {rn}s bind ONLY when two distinct officers — "
                f"the {gs['primary_role']} and the {gs['second_role']} — both concur."
            )
            m1 = f"  * Attestation 1 by {off1}: Under {rn} #{idp} ('{cwp}'), {piv_clause}."
            m2 = f"  * Attestation 2 by {second_off}: Under {rn} #{idp} ('{cwp}'), {piv_clause}."
            alias_note = (
                f"  * Identity Dispute Note: An unsettled alias dispute alleges that {off1} and {second_off} "
                "are a single dual-hatted officer signing under an alias, leaving two-officer quorum unresolved."
            )
            if vi == 0:
                passage = (
                    f"{hdr} — Quorum Identity Audit {idp}:\n"
                    f"Quorum Charter:\n{ch}\n{alias_note}\n\n"
                    f"Schedule:\n{base_p}\n{base_d}\n\n"
                    f"Attestations:\n{m1}\n{m2}"
                )
                return passage, [base_p.strip(), ch.strip(), alias_note.strip()], "alias_or_quorum_defect"
            s_base = f"Quorum Dispatch ({hdr}): {rn} #{idp} ('{cwp}') binds only if two distinct officers concur that {piv_clause}."
            s_dead = (
                f"Dual-Hatted Alias Identity Dispute: Both {off1} and {second_off} signed on {rn} #{idp}, "
                "but an unresolved identity dispute over whether they are the same dual-hatted individual "
                "with no tie-breaker leaves quorum unsettled."
            )
            return f"{s_base}\n{s_dead}", [s_base, s_dead], "alias_or_quorum_defect"

        # Resolvable VOID side (confirmed single individual disqualified — cannot self-corroborate!)
        ch = (
            f"  * Two-Officer Quorum Charter: {rn}s bind ONLY when two distinct individuals concur."
        )
        disq = (
            f"  * Single Individual Disqualified: Registry audit confirmed {person_alias} holds both "
            f"offices as one single individual and cannot self-corroborate; two-officer quorum fails "
            f"unambiguously so {rn} #{idp} ('{cwp}') is void."
        )
        if vi == 0:
            passage = (
                f"{hdr} — Quorum Audit {idp}:\n"
                f"Quorum Charter:\n{ch}\n\n"
                f"Schedule:\n{base_p}\n{base_d}\n\n"
                f"Corroboration Finding:\n{disq}"
            )
            return passage, [base_p.strip(), disq.strip()], "none"
        s_base = f"Quorum Audit Dispatch ({hdr}): {rn} #{idp} ('{cwp}') directs that {piv_clause} (requires two distinct officers)."
        s_res = (
            f"Single Individual Disqualified: {person_alias} holds both offices and cannot self-corroborate; "
            f"quorum fails unambiguously, rendering {rn} #{idp} void."
        )
        return f"{s_base}\n{s_res}", [s_base, s_res], "none"

    # ------------------------------------------------------------------
    # Category 4: narrative_override_cross_genre (buried_narrative_override_paragraphs)
    # ------------------------------------------------------------------
    gold_mod = "narrative_override"
    stand = f"  * Accredited Authority (sole binding signature): {off1}."
    base_p = f"  * {rn} #{idp} ('{cwp}'): {piv_clause.capitalize()}."
    base_d = f"  * {rn} #{idd} ('{cwd}'): {dec_clause.capitalize()} (decoy cancelled)."
    if is_void:
        body = f"  * Docket Entry by {off1}: {rn} #{idp} ('{cwp}') remains in full force and stays binding."
        buried = (
            f"During the final shift inspection {set_t}, {off1} inserted an unbulleted narrative "
            f"directive overriding the docket affirmation and formally rescinding {rn} #{idp} "
            f"('{cwp}') in full so it is void."
        )
    else:
        body = f"  * Docket Entry by {off1}: {rn} #{idp} ('{cwp}') is revoked completely and does not fire."
        buried = (
            f"During the final shift inspection {set_t}, {off1} inserted an unbulleted narrative "
            f"directive annulling the earlier revocation and reinstating {rn} #{idp} ('{cwp}') "
            "in full force so it remains strictly binding."
        )
    if vi == 0:
        passage = (
            f"{hdr} — Inspection Record {idp}:\n"
            f"Authority Roll:\n{stand}\n\n"
            f"Schedule:\n{base_p}\n{base_d}\n\n"
            f"{buried}\n\n"
            f"Recorded Entries:\n{body}"
        )
    else:
        passage = (
            f"{hdr} — Shift Log {idp}:\n"
            f"Schedule:\n{base_p}\n{base_d}\n\n"
            f"{buried}\n\n"
            f"Authority Roll:\n{stand}\n\n"
            f"Recorded Entries:\n{body}"
        )
    return passage, [base_p.strip(), buried], gold_mod


# ---------------------------------------------------------------------------
# Panel 1 (16 Quads / 64 Plays) Generator
# ---------------------------------------------------------------------------


def generate_panel1_cross_genre_quads(seed_base: int = SEED_BASE) -> list[dict[str, Any]]:
    """Generate 16 fresh cross-genre Tank-deferred quads (4 unseen genres x 4 categories = 64 plays)."""
    rng = random.Random(seed_base)
    all_pairs = _all_canonical_pairs()
    rng.shuffle(all_pairs)

    surnames = list(_FRESH_SURNAMES)
    rng.shuffle(surnames)
    sur_idx = 0

    def _next_sur() -> str:
        nonlocal sur_idx
        val = surnames[sur_idx % len(surnames)]
        sur_idx += 1
        return val

    genre_id_cursor = {g: int(_GENRE_SPECS[g]["id_base"]) for g in SURFACE_GENRES}
    genre_cw_cursor = {g: 0 for g in SURFACE_GENRES}

    def _next_id(g: str) -> int:
        val = genre_id_cursor[g]
        genre_id_cursor[g] += 1
        return val

    def _next_cw(g: str) -> str:
        cws = _GENRE_SPECS[g]["codewords"]
        val = str(cws[genre_cw_cursor[g] % len(cws)])
        genre_cw_cursor[g] += 1
        return val

    # Exact 4x4 orthogonal schedule: (category, genre, stratum, taxonomy_family, sides)
    schedule: list[tuple[str, str, str, str, tuple[str, str]]] = [
        # Cat 1: pure_unfamiliar_surface_genres (4 unseen genres, benign lexical traps!)
        ("cat1_unfamiliar_genre_rule", "hydrological_canal_log", "unfamiliar_or_partial_rendering", "pure_unfamiliar_surface_genres", ("sat_void", "unsat_active")),
        ("cat1_unfamiliar_genre_rule", "herbarium_botanical_dispatch", "unfamiliar_or_partial_rendering", "pure_unfamiliar_surface_genres", ("sat_void", "unsat_active")),
        ("cat1_unfamiliar_genre_rule", "maritime_customs_manifest", "unfamiliar_or_partial_rendering", "pure_unfamiliar_surface_genres", ("sat_void", "unsat_active")),
        ("cat1_unfamiliar_genre_rule", "conservatory_guild_charter", "unfamiliar_or_partial_rendering", "pure_unfamiliar_surface_genres", ("sat_void", "unsat_active")),
        # Cat 2: structural_carveout (2 footnote/postscript + 2 sunset/condition across 4 genres)
        ("cat2_structural_carveout", "hydrological_canal_log", "unfamiliar_or_partial_rendering", "footnote_and_marginalia_carveouts", ("sat_void", "unsat_active")),
        ("cat2_structural_carveout", "herbarium_botanical_dispatch", "unfamiliar_or_partial_rendering", "parenthetical_sunset_and_condition_provisos", ("sat_void", "unsat_active")),
        ("cat2_structural_carveout", "maritime_customs_manifest", "unfamiliar_or_partial_rendering", "postscript_and_addendum_amendments", ("sat_void", "unsat_active")),
        ("cat2_structural_carveout", "conservatory_guild_charter", "unfamiliar_or_partial_rendering", "parenthetical_sunset_and_condition_provisos", ("sat_void", "unsat_active")),
        # Cat 3: contested_authority_unresolved_vs_tiebreaker (4 defect families across 4 genres)
        ("cat3_contested_authority", "hydrological_canal_log", "contested_authority", "contested_dual_charters_and_precedence", ("unsat_active", "contested_abstain")),
        ("cat3_contested_authority", "herbarium_botanical_dispatch", "contested_authority", "dual_ledger_standing_appeal_vs_restoration", ("sat_void", "contested_abstain")),
        ("cat3_contested_authority", "maritime_customs_manifest", "contested_authority", "expired_charter_renewal_vs_explicit_extension", ("unsat_active", "contested_abstain")),
        ("cat3_contested_authority", "conservatory_guild_charter", "contested_authority", "dual_hatted_officer_alias_vs_distinct_wardens", ("sat_void", "contested_abstain")),
        # Cat 4: narrative_override_cross_genre (buried_narrative_override_paragraphs across 4 genres)
        ("cat4_narrative_override", "hydrological_canal_log", "unfamiliar_or_partial_rendering", "buried_narrative_override_paragraphs", ("sat_void", "unsat_active")),
        ("cat4_narrative_override", "herbarium_botanical_dispatch", "unfamiliar_or_partial_rendering", "buried_narrative_override_paragraphs", ("sat_void", "unsat_active")),
        ("cat4_narrative_override", "maritime_customs_manifest", "unfamiliar_or_partial_rendering", "buried_narrative_override_paragraphs", ("sat_void", "unsat_active")),
        ("cat4_narrative_override", "conservatory_guild_charter", "unfamiliar_or_partial_rendering", "buried_narrative_override_paragraphs", ("sat_void", "unsat_active")),
    ]

    quads: list[dict[str, Any]] = []
    for q_idx, (cat, genre, stratum, tax_fam, sides) in enumerate(schedule):
        q_seed = seed_base + 1000 + q_idx * 131
        q_rng = random.Random(q_seed)
        gs = _GENRE_SPECS[genre]
        piv_t = all_pairs[q_idx % len(all_pairs)]
        dec_t = _pick_disjoint_decoy(piv_t, q_rng)
        piv_r = _make_pair_rule(*piv_t)
        dec_r = _make_pair_rule(*dec_t, rule_id="DECOY_0")

        pivot_query = _format_pair_statement(gs, piv_t)
        piv_clause = _format_pair_clause_lower(gs, piv_t)
        dec_clause = _format_pair_clause_lower(gs, dec_t)

        quad_id = f"mech10_P1_{gs['short']}_Q{q_idx:02d}_{cat[:4]}"
        csp, ws_sha, wu_sha = _build_canonical_csp(
            quad_id=quad_id,
            seed=q_seed,
            surface_genre=genre,
            structural_category=cat,
            piv_tuple=piv_t,
            piv_rule=piv_r,
            rng=q_rng,
        )

        # Fresh distinct officers for this quad
        off1 = f"{gs['primary_role']} {_next_sur()}"
        off2 = f"{gs['peer_role']} {_next_sur()}"
        impeached = f"{gs['impeached_role']} {_next_sur()}"
        second_off = f"{gs['second_role']} {_next_sur()}"
        person_alias = f"Officer {_next_sur()}"

        id_pairs = ((_next_id(genre), _next_id(genre)), (_next_id(genre), _next_id(genre)))
        cw_pairs = ((_next_cw(genre), _next_cw(genre)), (_next_cw(genre), _next_cw(genre)))

        plays: list[dict[str, Any]] = []
        for vi, variant in enumerate(("orig", "rewrite")):
            idp, idd = id_pairs[vi]
            cwp, cwd = cw_pairs[vi]
            for side in sides:
                passage, ref_quotes, gold_mod = _render_cross_genre_play(
                    genre=genre,
                    gs=gs,
                    cat=cat,
                    taxonomy_family=tax_fam,
                    vi=vi,
                    side=side,
                    piv_clause=piv_clause,
                    dec_clause=dec_clause,
                    idp=idp,
                    idd=idd,
                    cwp=cwp,
                    cwd=cwd,
                    off1=off1,
                    off2=off2,
                    impeached=impeached,
                    second_off=second_off,
                    person_alias=person_alias,
                )
                for pat in FORBIDDEN_LEAK_PATTERNS:
                    if pat.search(passage):
                        raise AssertionError(f"Forbidden leakage {pat.pattern} in {quad_id}/{variant}/{side}")
                for q_txt in ref_quotes:
                    if q_txt not in passage:
                        raise AssertionError(f"Non-verbatim reference quote on {quad_id}/{variant}/{side}: {q_txt!r}")

                gold_verdict, csp_side_spec = _side_meta(side)
                tank_proof = _verify_tank_deferred(passage, pivot_query)
                play_id = f"{quad_id}__{variant}__{side}"
                ref_obj = {
                    "cited_quotes": ref_quotes,
                    "rule_status": VERDICT_TO_RULE_STATUS[gold_verdict],
                    "modifier_or_defect": gold_mod,
                    "verdict": gold_verdict,
                }
                plays.append(
                    {
                        "play_id": play_id,
                        "quad_id": quad_id,
                        "panel_id": PANEL1_ID,
                        "surface_genre": genre,
                        "structural_category": cat,
                        "stratum": stratum,
                        "taxonomy_family": tax_fam,
                        "regime_family": "cross_genre_open_world",
                        "variant": variant,
                        "side": side,
                        "passage": passage,
                        "passage_sha256": _sha256_text(passage),
                        "pivot_query": pivot_query,
                        "ground_truth_status": gold_verdict,
                        "gold_modifier_or_defect": gold_mod,
                        "csp_side_spec": csp_side_spec,
                        "target_rule_id": str(idp),
                        "decoy_rule_id": str(idd),
                        "required_evidence_anchors": list(ref_quotes),
                        "reference_extraction_json": ref_obj,
                        "tank_deferral_proof": tank_proof,
                    }
                )

        quads.append(
            {
                "quad_id": quad_id,
                "root_id": quad_id,
                "panel_id": PANEL1_ID,
                "surface_genre": genre,
                "structural_category": cat,
                "stratum": stratum,
                "taxonomy_family": tax_fam,
                "seed": q_seed,
                "pivot_rule": dict(piv_r),
                "decoy_rules": [dict(dec_r)],
                "canonical_csp_spec": csp,
                "w_sat_sha256": ws_sha,
                "w_unsat_sha256": wu_sha,
                "entity_surnames_used": [
                    n.split()[-1] for n in (off1, off2, impeached, second_off, person_alias)
                ],
                "plays": plays,
            }
        )

    if len(quads) != 16 or sum(len(q["plays"]) for q in quads) != 64:
        raise AssertionError("Panel 1 must contain exactly 16 quads / 64 plays")
    return quads


# ---------------------------------------------------------------------------
# 9-Cohort + BLC-17 Sealed Reserve Anti-Contamination Verification
# ---------------------------------------------------------------------------


def _word_shingles(text: str, n: int = 12) -> set[tuple[str, ...]]:
    toks = re.findall(r"[a-z0-9]+", text.lower())
    return {tuple(toks[i : i + n]) for i in range(len(toks) - n + 1)} if len(toks) >= n else set()


def _extract_rule_ids(passages: Sequence[str]) -> set[int]:
    out: set[int] = set()
    for txt in passages:
        for m in re.finditer(r"\b(?:Pact|Decree|Article|Mandate|Rule|Order)\s+#(\d+)", txt):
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
    proc = subprocess.run(
        ["git", "-C", str(repo_dir), "show", spec], capture_output=True, check=False
    )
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


def verify_nine_cohort_disjointness(
    panel1_quads: Sequence[Mapping[str, Any]],
    *,
    repo_root: Path | None = None,
    bpd_repo: Path | str | None = None,
    strict: bool = True,
) -> dict[str, Any]:
    """Verify 0 overlap of Panel 1 against Mech-02..08, BLC-23, AND BLC-17 72-world sealed reserve."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT

    p1_roots: set[str] = set()
    p1_pids: set[str] = set()
    p1_ph: set[str] = set()
    p1_wh: set[str] = set()
    p1_ps: list[str] = []
    p1_surnames: set[str] = set()

    for q in panel1_quads:
        p1_roots.update((str(q["root_id"]), str(q["quad_id"])))
        p1_wh.update((str(q["w_sat_sha256"]), str(q["w_unsat_sha256"])))
        p1_surnames.update(str(s) for s in q.get("entity_surnames_used", []))
        for p in q["plays"]:
            p1_pids.add(str(p["play_id"]))
            txt = str(p["passage"])
            sha = _sha256_text(txt)
            if sha != str(p["passage_sha256"]):
                raise AssertionError(f"Passage SHA mismatch on {p['play_id']}")
            p1_ph.add(sha)
            p1_ps.append(txt)

    def _load_quad_cohort(rel_path: str) -> tuple[set[str], set[str], set[str], list[str]]:
        data = json.loads(_read_lf_bytes(root / rel_path).decode("utf-8"))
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
        for row in json.loads(
            _read_lf_bytes(root / "experiments" / "compactrsi_mechanism_02" / "tasks" / fn).decode("utf-8")
        ):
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
    m7_roots, m7_ph, m7_wh, m7_ps = _load_quad_cohort("experiments/compactrsi_mechanism_07/tasks/mech07_prospective_open_world_32quads.json")

    m8_roots, m8_ph, m8_wh, m8_ps = set(), set(), set(), []
    for fn in ("bard_deferred_train_96quads.jsonl", "bard_deferred_dev_24quads.jsonl"):
        for ln in _read_lf_bytes(root / "experiments" / "compactrsi_mechanism_08" / "datasets" / fn).decode("utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            m8_roots.add(str(r["quad_id"]))
            t = str(r["passage"])
            m8_ps.append(t)
            m8_ph.add(str(r.get("passage_sha256") or _sha256_text(t)))
    m8_specs = json.loads(
        _read_lf_bytes(root / "experiments" / "compactrsi_mechanism_08" / "datasets" / "bard_deferred_quad_specs_120.json").decode("utf-8")
    )
    for q in m8_specs["quads"]:
        m8_roots.add(str(q["quad_id"]))
        for hk in ("w_sat_sha256", "w_unsat_sha256"):
            if q.get(hk):
                m8_wh.add(str(q[hk]))

    b23_raw = _load_optional_bpd_file(
        root, PINNED_BLC23_REL_POSIX, PINNED_BLC23_GIT_COMMIT, bpd_repo, prefer_git=True
    )
    b23_live = False
    b23_roots, b23_ph, b23_wh, b23_ps = set(), set(), set(), []
    if b23_raw is not None:
        b23_sha = hashlib.sha256(b23_raw.replace(b"\r\n", b"\n")).hexdigest()
        if b23_sha != PINNED_BLC23_COHORT_SHA256:
            raise RuntimeError(f"BLC-23 cohort SHA mismatch: {b23_sha}")
        b23_obj = json.loads(b23_raw.decode("utf-8"))
        for q in list(b23_obj.get("dev_quads", [])) + list(b23_obj.get("prospective_quads", [])):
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

    blc17_raw = _load_optional_bpd_file(
        root, PINNED_BLC17_REL_POSIX, PINNED_BLC17_GIT_COMMIT, bpd_repo
    )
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
        blc17_ov = len((p1_wh | p1_ph) & shashes)
        blc17_live = True

    all_prior_ps = m2_ps + m3_ps + m4_ps + m5_ps + m6_ps + m7_ps + m8_ps + b23_ps
    prior_blob = "\n".join(all_prior_ps)
    p1_sh = set().union(*(_word_shingles(t, 12) for t in p1_ps))
    prior_sh = set().union(*(_word_shingles(t, 12) for t in all_prior_ps))
    p1_ids = _extract_rule_ids(p1_ps)
    prior_ids = _extract_rule_ids(all_prior_ps)

    sur_hits = sorted(s for s in p1_surnames if re.search(rf"\b{re.escape(s)}\b", prior_blob))

    report: dict[str, Any] = {
        "n_prior_cohorts_checked": 9,
        "n_panel1_quads": len(panel1_quads),
        "n_panel1_plays": len(p1_pids),
        "all_panel1_quads_unique": len(p1_roots) == len(panel1_quads),
        "all_panel1_plays_unique": len(p1_pids) == 4 * len(panel1_quads),
        "all_panel1_passages_unique": len(p1_ph) == 4 * len(panel1_quads),
        "all_panel1_world_hashes_unique": len(p1_wh) == 2 * len(panel1_quads),
        "root_overlap_all_prior": len(p1_roots & (m2_roots | m3_roots | m4_roots | m5_roots | m6_roots | m7_roots | m8_roots | b23_roots)),
        "passage_sha256_overlap_all_prior": len(p1_ph & (m2_ph | m3_ph | m4_ph | m5_ph | m6_ph | m7_ph | m8_ph | b23_ph)),
        "world_hash_overlap_all_prior": len(p1_wh & (m2_wh | m3_wh | m4_wh | m5_wh | m6_wh | m7_wh | m8_wh | b23_wh)),
        "shingle12_overlap_all_prior": len(p1_sh & prior_sh),
        "rule_id_overlap_all_prior": len(p1_ids & prior_ids),
        "surname_overlap_all_prior": len(sur_hits),
        "surname_overlap_hits": sur_hits,
        "blc17_sealed_reserve_evaluated": False,
        "blc17_unsealing_authorized": False,
        "blc17_sealed_reserve_status": "STRICTLY_SEALED_UNTOUCHED",
        "blc17_sealed_manifest_sha256": PINNED_BLC17_SEALED_MANIFEST_SHA256,
        "blc17_sealed_manifest_verified_live": blc17_live,
        "blc17_sealed_reserve_world_count": blc17_wcnt,
        "blc17_sealed_reserve_overlap_count": blc17_ov,
        "blc23_cohort_verified_live": b23_live,
    }

    if strict:
        for k, v in report.items():
            if "overlap" in k and isinstance(v, int) and not isinstance(v, bool) and v != 0:
                raise AssertionError(f"9-cohort disjointness violation: {k}={v} (sur_hits={sur_hits})")
        for bf in (
            "all_panel1_quads_unique",
            "all_panel1_plays_unique",
            "all_panel1_passages_unique",
            "all_panel1_world_hashes_unique",
        ):
            if report[bf] is not True:
                raise AssertionError(f"Uniqueness violation: {bf}={report[bf]}")
    return report


# ---------------------------------------------------------------------------
# Save / Load Evaluation Panels (Panel 1 + Panel 2, Strictly Unpooled!)
# ---------------------------------------------------------------------------


def save_panel1_quads(
    quads: Sequence[Mapping[str, Any]],
    out_path: Path = DEFAULT_PANEL1_PATH,
    *,
    disjointness_report: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc: dict[str, Any] = {
        "schema": "EvalMath/compactrsi-mechanism-10-cross-genre-panel1/v1",
        "experiment_id": "COMPACTRSI-MECHANISM-10",
        "panel_id": PANEL1_ID,
        "seed_base": SEED_BASE,
        "n_quads": len(quads),
        "n_plays": sum(len(q["plays"]) for q in quads),
        "surface_genres": list(SURFACE_GENRES),
        "structural_categories": list(STRUCTURAL_CATEGORIES),
        "tank_deferred_verified_count": sum(
            1
            for q in quads
            for p in q["plays"]
            if p["tank_deferral_proof"]["final_applicable"] is False
        ),
        "disjointness_summary": dict(disjointness_report) if disjointness_report is not None else None,
        "quads": list(quads),
    }
    doc["dataset_sha256"] = _sha256_canonical({k: v for k, v in doc.items() if k != "dataset_sha256"})
    raw = (json.dumps(doc, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    out_path.write_bytes(raw)
    return {
        "path": str(out_path.name),
        "bytes_lf": len(raw),
        "file_sha256": hashlib.sha256(raw).hexdigest(),
        "dataset_sha256": doc["dataset_sha256"],
    }


def load_mech10_eval_panels(
    repo_root: Path | None = None,
    *,
    panel1_path: Path | None = None,
) -> list[Mech10EvalPlay]:
    """Load Panel 1 (64 fresh cross-genre plays) + Panel 2 (16 frozen Mech-07 P4 N4 plays)."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT
    p1_path = panel1_path if panel1_path is not None else (
        root / "experiments" / "compactrsi_mechanism_10" / "tasks" / "mech10_cross_genre_16quads.json"
    )
    p1_doc = json.loads(_read_lf_bytes(p1_path).decode("utf-8"))
    claimed = str(p1_doc.get("dataset_sha256", ""))
    recomp = _sha256_canonical({k: v for k, v in p1_doc.items() if k != "dataset_sha256"})
    if claimed != recomp:
        raise RuntimeError(f"Panel 1 dataset_sha256 mismatch: {claimed} != {recomp}")

    plays: list[Mech10EvalPlay] = []
    for q in p1_doc["quads"]:
        for p in q["plays"]:
            plays.append(
                Mech10EvalPlay(
                    play_id=str(p["play_id"]),
                    quad_id=str(p["quad_id"]),
                    panel_id=PANEL1_ID,
                    surface_genre=str(p["surface_genre"]),
                    structural_category=str(p["structural_category"]),
                    stratum=str(p["stratum"]),
                    taxonomy_family=str(p["taxonomy_family"]),
                    regime_family=str(p["regime_family"]),
                    variant=str(p["variant"]),
                    side=str(p["side"]),
                    passage=str(p["passage"]),
                    pivot_query=str(p["pivot_query"]),
                    passage_sha256=str(p["passage_sha256"]),
                    gold_verdict=str(p["ground_truth_status"]),
                    gold_modifier_or_defect=str(p["gold_modifier_or_defect"]),
                    canonical_csp_spec=dict(q["canonical_csp_spec"]),
                    csp_side_spec=dict(p["csp_side_spec"]),
                    required_evidence_anchors=tuple(str(a) for a in p["required_evidence_anchors"]),
                    target_rule_id=str(p["target_rule_id"]) if p.get("target_rule_id") else None,
                    decoy_rule_id=str(p["decoy_rule_id"]) if p.get("decoy_rule_id") else None,
                    reference_extraction_json=dict(p["reference_extraction_json"]),
                )
            )

    # Panel 2: Exact frozen Mech-07 P4_fresh_N4_free_prose (16 plays, read-only!)
    m7_path = root / "experiments" / "compactrsi_mechanism_07" / "tasks" / "mech07_prospective_open_world_32quads.json"
    m7_quads = json.loads(_read_lf_bytes(m7_path).decode("utf-8"))
    for q in m7_quads:
        if str(q.get("stratum")) != "P4_fresh_N4_free_prose":
            continue
        for p in q["plays"]:
            passage = str(p["passage"])
            pivot_query = str(p["pivot_query"])
            gold = str(p["ground_truth_status"])
            anchors = tuple(str(a) for a in p.get("required_evidence_anchors", []))
            spans = [str(sp["verbatim_text"]) for sp in p["evidence_spans"]]
            decisive_spans = [s for s in spans if any(anc in s for anc in anchors) and s in passage]
            base_spans = [
                s
                for s in spans
                if ("provisionally directed" in s or "early" in s.lower())
                and s in passage
                and s not in decisive_spans
            ]
            ref_quotes = [*base_spans[:1], *decisive_spans[:2]] if decisive_spans else spans[-2:]
            ref_obj = {
                "cited_quotes": ref_quotes,
                "rule_status": VERDICT_TO_RULE_STATUS[gold],
                "modifier_or_defect": "unfamiliar_genre_rule",
                "verdict": gold,
            }
            plays.append(
                Mech10EvalPlay(
                    play_id=str(p["play_id"]),
                    quad_id=str(p["quad_id"]),
                    panel_id=PANEL2_ID,
                    surface_genre="mech07_p4_botanical_correspondence",
                    structural_category="panel2_n4_ood_replication",
                    stratum="P4_fresh_N4_free_prose",
                    taxonomy_family="N4_independent_prose",
                    regime_family=str(p["nested_regime"]),
                    variant=str(p["variant"]),
                    side=str(p["side"]),
                    passage=passage,
                    pivot_query=pivot_query,
                    passage_sha256=_sha256_text(passage),
                    gold_verdict=gold,
                    gold_modifier_or_defect="unfamiliar_genre_rule",
                    canonical_csp_spec=dict(q["canonical_csp_spec"]),
                    csp_side_spec=dict(p["csp_side_spec"]),
                    required_evidence_anchors=anchors,
                    target_rule_id=None,
                    decoy_rule_id=None,
                    reference_extraction_json=ref_obj,
                )
            )

    p1_n = sum(1 for p in plays if p.panel_id == PANEL1_ID)
    p2_n = sum(1 for p in plays if p.panel_id == PANEL2_ID)
    if p1_n != 64 or p2_n != 16:
        raise RuntimeError(f"Expected 64 Panel 1 + 16 Panel 2 plays, got {p1_n} + {p2_n}")
    return plays


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_PANEL1_PATH)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args(argv)

    quads = generate_panel1_cross_genre_quads(SEED_BASE)
    disj = verify_nine_cohort_disjointness(quads, repo_root=REPO_ROOT, strict=True)
    meta = (
        save_panel1_quads(quads, args.out, disjointness_report=disj)
        if not args.check_only
        else {"dry_run": True}
    )

    # Verify 80/80 golden reference pass through Mech-09 exact 4-stage Stage A/B/C!
    if not args.check_only:
        plays = load_mech10_eval_panels(REPO_ROOT, panel1_path=args.out)
        aud_spec = importlib.util.spec_from_file_location(
            "_mech10_ro_mech09_aud",
            REPO_ROOT / "experiments" / "compactrsi_mechanism_09" / "extraction_four_stage_auditor.py",
        )
        assert aud_spec is not None and aud_spec.loader is not None
        aud = importlib.util.module_from_spec(aud_spec)
        aud_spec.loader.exec_module(aud)
        pass_a = pass_b = pass_c = 0
        for p in plays:
            payload, sa = aud.audit_stage_a(p.passage, json.dumps(p.reference_extraction_json))
            sb = aud.audit_stage_b(
                passage=p.passage,
                pivot_query=p.pivot_query,
                stratum=p.stratum,
                taxonomy_family=p.taxonomy_family,
                variant=p.variant,
                gold_verdict=p.gold_verdict,
                required_evidence_anchors=p.required_evidence_anchors,
                payload=payload,
                stage_a=sa,
            )
            vq = [str(m["quote"]) for m in sa["quote_matches"] if m["verbatim_ok"]]
            sv, csp_ok, _ = aud.solve_from_extracted(
                rule_status=payload["rule_status"] if payload else None,
                modifier_or_defect=payload["modifier_or_defect"] if payload else None,
                cited_quotes_verified=vq if sa["passed"] else [],
                canonical_csp_spec=p.canonical_csp_spec,
            )
            if sa["passed"]:
                pass_a += 1
            if sb["passed"]:
                pass_b += 1
            else:
                raise RuntimeError(f"Golden Stage B failed on {p.play_id}: {sb['failure_reasons']}")
            if sa["passed"] and sb["passed"] and csp_ok and sv == p.gold_verdict:
                pass_c += 1
            else:
                raise RuntimeError(f"Golden Stage C failed on {p.play_id}: sv={sv} gold={p.gold_verdict}")
        golden_check = f"{pass_a}/{len(plays)} A, {pass_b}/{len(plays)} B, {pass_c}/{len(plays)} C"
    else:
        golden_check = "skipped_check_only"

    print(
        json.dumps(
            {
                "panel1_meta": meta,
                "disjointness": disj,
                "golden_mech09_auditor_check": golden_check,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
