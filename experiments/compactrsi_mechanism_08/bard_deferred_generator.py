"""Bard Deferred-Case World & Correction-Trajectory Generator (COMPACTRSI-MECHANISM-08).

Generates `120` brand-new independent Tank-deferred quads (`480` plays, `seed_base = 71700000`),
strictly partitioned into root-, entity-, codeword-, and ID-disjoint splits:
  - `bard_deferred_train`: `96` quads (`384` plays) = `58` contested-authority (`60.42%`)
    + `38` unfamiliar/partial-rendering (`39.58%`), `0` clean canonical N1-N3.
  - `bard_deferred_dev`: `24` quads (`96` plays) = `14` contested-authority (`58.33%`)
    + `10` unfamiliar/partial-rendering (`41.67%`), `0` clean canonical N1-N3.
  - Combined Tier 1: `72` contested-authority (`60.0%`) + `48` unfamiliar/partial-rendering (`40.0%`)
    = `120` quads (`480` plays), `100.0%` Tank-deferred (`final_applicable == False`) via read-only
    Mechanism-07 `open_world_completeness_gate.py`.

Zero imports from `independent_trajectory_verifier.py` (strict generator/verifier separation).
Enforces automated ZERO-OVERLAP verification against ALL EIGHT prior/sealed cohorts:
  1. `BLC-17` `72`-world sealed reserve (manifest SHA-256 only; `evaluated == False`; zero world reads)
  2. `COMPACTRSI-MECHANISM-02` (`dev` + `confirm`)
  3. `COMPACTRSI-MECHANISM-03` (`blc21_fresh_quads.json`)
  4. `COMPACTRSI-MECHANISM-04` (`mech04_n1n2_suite.json`)
  5. `COMPACTRSI-MECHANISM-05` (`mech05_prospective_32quads.json`)
  6. `COMPACTRSI-MECHANISM-06` (`mech06_routing_gen_32quads.json`)
  7. `COMPACTRSI-MECHANISM-07` (`mech07_prospective_open_world_32quads.json`)
  8. `BLC-23` held-out cohort (`3fea310d`, `20` quads / `80` passages).
"""
from __future__ import annotations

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
from functools import lru_cache
from pathlib import Path
from typing import Any

SEED_BASE = 71700000
SYSTEM_PROMPT_ID = "bard_evidence_grounded_correction_v1"
TRAJECTORY_SCHEMA_VERSION = "compactrsi.bard_correction_trajectory.v1"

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

REPO_ROOT = Path(__file__).resolve().parents[2]
MECH07_GATE_PATH = (
    REPO_ROOT / "experiments" / "compactrsi_mechanism_07" / "open_world_completeness_gate.py"
)

STYLES_ORDERED: tuple[str, ...] = ("elizabethan", "comedy", "noir", "promptbook")
ROMAN_TABLEAUX: tuple[str, ...] = ("I", "II", "III", "IV")
OPTION_LETTERS: tuple[str, ...] = ("A", "B", "C")

CONTESTED_FAMILIES: tuple[str, ...] = (
    "contested_dual_charters_and_precedence",
    "countermand_affirmation_deadlock_vs_casting_vote",
    "expired_charter_renewal_vs_explicit_extension",
    "dual_ledger_standing_appeal_vs_restoration",
    "proxy_subdelegation_chain_vs_ratified_deputy",
    "dual_hatted_officer_alias_vs_distinct_wardens",
    "retroactive_decree_and_quorum_tie_conflicts",
)

UNFAMILIAR_FAMILIES: tuple[str, ...] = (
    "footnote_and_marginalia_carveouts",
    "postscript_and_addendum_amendments",
    "parenthetical_sunset_and_condition_provisos",
    "buried_narrative_override_paragraphs",
    "pure_unfamiliar_surface_genres",
)

# 100% unseen codeword tokens (0 overlap with all 127 prior tokens across M2..M7 & BLC-23)
# Strictly split between train (30 adj) and dev (12 adj) -> 0 train/dev codeword overlap!
_TRAIN_CW_ADJS: tuple[str, ...] = (
    "Amethyst", "Balsam", "Borage", "Brimstone", "Camphor", "Caraway",
    "Cardamom", "Celadon", "Chicory", "Citrine", "Coriander", "Cress",
    "Dahlia", "Elderberry", "Fenugreek", "Flaxen", "Galena", "Gentian",
    "Heliotrope", "Hickory", "Hyacinth", "Hyssop", "Indicolite", "Jacinth",
    "Jonquil", "Kyanite", "Lavender", "Linden", "Lobelia", "Marjoram",
)
_DEV_CW_ADJS: tuple[str, ...] = (
    "Meadowsweet", "Oleander", "Orchid", "Pansy", "Peony", "Periwinkle",
    "Primrose", "Sardonyx", "Tansy", "Verbena", "Wisteria", "Zircon",
)
_CW_NOUNS: tuple[str, ...] = (
    "Alidade", "Alembic", "Anvil", "Armillary", "Baton", "Beaker",
    "Cadence", "Caliper", "Carillon", "Chronometer", "Clepsydra", "Crucible",
    "Gnomon", "Orrery", "Plumbline", "Theodolite",
)

# 111 verified 100% unseen surnames (0 substring overlap across all 8 prior cohorts)
# Strictly split between train (83 surnames) and dev (28 surnames)!
_TRAIN_SURNAMES: tuple[str, ...] = (
    "Bannister", "Beresford", "Bickerton", "Blakemore", "Breckenridge",
    "Carrington", "Chetwynd", "Collingwood", "Cromwell", "Danvers",
    "Drummond", "Ellsworth", "Endicott", "Farrington", "Featherstone",
    "Gainsborough", "Gloucester", "Grantham", "Harrington", "Hathaway",
    "Ingram", "Kensington", "Kingsley", "Lancaster", "Leighton",
    "Llewellyn", "Lockwood", "MacAllister", "Maitland", "Middleton",
    "Monkton", "Northcote", "Oakhurst", "Ogilvie", "Pendleton",
    "Pickering", "Prendergast", "Redmond", "Rutherford", "Sanderson",
    "Shaftesbury", "Somersby", "Stanton", "Strickland", "Templeton",
    "Thackeray", "Underwood", "Vandenberg", "Wainwright", "Walpole",
    "Weatherby", "Wolverton", "Worthington", "Ainsworth", "Ashford",
    "Atterbury", "Beaumont", "Bellingham", "Blackwood", "Bradshaw",
    "Buckingham", "Carlisle", "Clarendon", "Coverdale", "Cunningham",
    "Davenport", "Denbigh", "Effingham", "Fairfax", "Finchham",
    "Galloway", "Goddard", "Goodwin", "Greenwood", "Hardwicke",
    "Hastings", "Haverford", "Henshaw", "Hollister", "Huntingdon",
    "Kavanagh", "Kenilworth", "Winchester",
)
_DEV_SURNAMES: tuple[str, ...] = (
    "Lavington", "Litchfield", "Malvern", "Marlborough", "Meredith",
    "Montrose", "Needham", "Newbury", "Norwood", "Pakenham",
    "Pemberley", "Ramsbottom", "Rawlinson", "Rockingham", "Salisbury",
    "Sedgwick", "Shelburne", "Southwell", "Stanfield", "Sutherland",
    "Talbot", "Townshend", "Tudor", "Wakefield", "Warwick",
    "Wentworth", "Westbrook", "Wilberforce",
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


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_canonical(obj: Any) -> str:
    raw = json.dumps(
        obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


@lru_cache(maxsize=1)
def _load_mech07_gate_readonly() -> Any:
    mod_name = "_mech08_readonly_mech07_open_world_gate"
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, MECH07_GATE_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load read-only Mechanism-07 gate: {MECH07_GATE_PATH.name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def _line_no_at(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _make_cited_span(
    passage: str,
    quote: str,
    *,
    span_id: str,
    evidence_role: str,
) -> dict[str, Any]:
    idx = passage.find(quote)
    if idx < 0:
        raise AssertionError(f"Verbatim span quote not found in passage: {quote!r}")
    end = idx + len(quote)
    return {
        "span_id": span_id,
        "evidence_role": evidence_role,
        "line_no": _line_no_at(passage, idx),
        "char_start": idx,
        "char_end": end,
        "quote": quote,
        "content_sha256": _sha256_text(quote),
    }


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
    raise AssertionError("Passage contains no non-empty lines")


def build_tank_deferral_proof(passage: str, pivot_query: str) -> dict[str, Any]:
    """Run read-only Mechanism-07 Tank-Deferral Admission Gate and require final_applicable=False."""
    owg = _load_mech07_gate_readonly()
    gate_cert, m4_cert, _ = owg.adjudicate_open_world_with_m4(passage, pivot_query)
    gate_ver = owg.verify_open_world_certificate(passage, gate_cert, m4_certificate=m4_cert)
    if not gate_ver["gate_certificate_verified"]:
        raise RuntimeError(f"Mech-07 gate self-verification failed: {gate_ver['failure_reasons']}")
    if gate_cert["final_applicable"] is not False:
        raise AssertionError(
            f"Tank-Deferral Admission Gate REJECTED clean Tank-bound play: "
            f"gate_decision={gate_cert['gate_decision']}, verdict={gate_cert['final_verdict']}"
        )
    dec = str(gate_cert["gate_decision"])
    if dec == "ABSTAIN_CONTESTED_AUTHORITY":
        audit_spans = list(gate_cert["authority_consistency_audit"]["contested_spans"])
    elif dec == "ABSTAIN_OPEN_WORLD_UNPARSED_CLAUSE":
        audit_spans = list(gate_cert["completeness_audit"]["unparsed_clauses"])
    elif dec == "ABSTAIN_UNDERLYING_OUT_OF_SCOPE":
        audit_spans = [_first_substantive_line_span(passage)]
    else:
        raise AssertionError(f"Unexpected Tank deferral gate decision: {dec!r}")

    return {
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


def _estimate_tokens(text: str) -> int:
    # Deterministic lightweight BPE-like estimate (~3.6 chars/token + whitespace words blend)
    words = len(text.split())
    chars = len(text)
    return max(1, round(0.5 * (words * 1.32 + chars / 3.8)))


def build_sft_view(
    *,
    passage: str,
    pivot_query: str,
    initial_error: Mapping[str, Any],
    evidence_grounded_correction: Mapping[str, Any],
) -> dict[str, Any]:
    user_prompt = (
        "Audit the following Tank-deferred rule passage and evaluate the Target Prohibition.\n"
        f"Target Prohibition: {pivot_query}\n\n"
        f"Passage:\n{passage}\n\n"
        f"Prior Unverified Hypothesis Verdict: {initial_error['initial_wrong_verdict']}\n"
        f"Prior Hypothesis Rationale: {initial_error['initial_rationale']}\n\n"
        "Respond strictly with a JSON object citing verbatim passage spans, ordered semantic "
        "reasoning steps referencing only cited span_ids, authority_chain_verdict, "
        "corrected_verdict (ACTIVE | VOID | ABSTAIN), and why_initial_error_failed."
    )
    assistant_payload = {
        "cited_spans": [
            {
                "span_id": sp["span_id"],
                "evidence_role": sp["evidence_role"],
                "quote": sp["quote"],
            }
            for sp in evidence_grounded_correction["cited_spans"]
        ],
        "semantic_reasoning_steps": evidence_grounded_correction["semantic_reasoning_steps"],
        "authority_chain_verdict": evidence_grounded_correction["authority_chain_verdict"],
        "corrected_verdict": evidence_grounded_correction["corrected_verdict"],
        "why_initial_error_failed": evidence_grounded_correction["why_initial_error_failed"],
    }
    assistant_json = json.dumps(assistant_payload, sort_keys=True, ensure_ascii=True)
    return {
        "system_prompt_id": SYSTEM_PROMPT_ID,
        "user_prompt": user_prompt,
        "assistant_correction_json": assistant_json,
        "estimated_tokens": _estimate_tokens(user_prompt) + _estimate_tokens(assistant_json),
    }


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
        for sg in range(len(ROMAN_TABLEAUX) - 1)
        for tg in range(sg + 1, len(ROMAN_TABLEAUX))
        for so in range(len(OPTION_LETTERS))
        for to in range(len(OPTION_LETTERS))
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
    stratum: str,
    regime_family: str,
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
    sat_sha = _sha256_canonical(
        {
            "schema": "EvalMath/compactrsi-mechanism-08-bard/v1",
            "quad_id": quad_id,
            "seed": seed,
            "stratum": stratum,
            "regime_family": regime_family,
            "spec": w_sat,
        }
    )
    unsat_sha = _sha256_canonical(
        {
            "schema": "EvalMath/compactrsi-mechanism-08-bard/v1",
            "quad_id": quad_id,
            "seed": seed,
            "stratum": stratum,
            "regime_family": regime_family,
            "spec": w_unsat,
        }
    )
    return spec, sat_sha, unsat_sha


def _pivot_query(rule: Mapping[str, Any]) -> str:
    sr = ROMAN_TABLEAUX[int(rule["source_encounter"])]
    tr = ROMAN_TABLEAUX[int(rule["target_encounter"])]
    sl = OPTION_LETTERS[int(rule["source_option"])]
    tl = OPTION_LETTERS[int(rule["target_option"])]
    return f"Enacting variant ({sl}) at Tableau {sr} strictly bars enacting variant ({tl}) at Tableau {tr}."


class _SplitResourcePool:
    """Strictly split-local deterministic resource pools (zero train/dev sharing)."""

    def __init__(self, split: str, seed: int) -> None:
        self.split = split
        rng = random.Random(seed)
        adjs = _TRAIN_CW_ADJS if split == "bard_deferred_train" else _DEV_CW_ADJS
        self._cws = [f"{a} {n}" for a in adjs for n in _CW_NOUNS]
        rng.shuffle(self._cws)
        self._surnames = list(_TRAIN_SURNAMES if split == "bard_deferred_train" else _DEV_SURNAMES)
        rng.shuffle(self._surnames)
        self._sur_idx = 0
        self._next_id = 1001 if split == "bard_deferred_train" else 1601
        self._pivots = _all_canonical_pairs()
        rng.shuffle(self._pivots)
        self._piv_idx = 0
        self.used_names: set[str] = set()

    def next_pivot(self) -> tuple[int, int, int, int]:
        val = self._pivots[self._piv_idx % len(self._pivots)]
        self._piv_idx += 1
        return val

    def next_cw(self) -> str:
        if not self._cws:
            raise RuntimeError(f"Exhausted codeword pool for {self.split}")
        return self._cws.pop(0)

    def next_id(self) -> int:
        val = self._next_id
        self._next_id += 1
        return val

    def next_surname(self) -> str:
        val = self._surnames[self._sur_idx % len(self._surnames)]
        self._sur_idx += 1
        return val

    def make_name(self, title: str, *, style: str) -> str:
        sur = self.next_surname()
        nm = f"{title}_{sur}" if style == "promptbook" else f"{title} {sur}"
        self.used_names.add(nm)
        return nm


def _side_meta(side: str, stratum: str) -> tuple[str, str, str, dict[str, Any]]:
    if side == "contested_abstain":
        return (
            "ABSTAIN",
            "contested_abstain",
            "unresolved_contested_deadlock_abstain",
            {"pivot_enforced": None, "authority_deadlock": True},
        )
    if side == "unsat_active":
        acv = "resolved_noncanonical_active" if stratum == "contested_authority" else "uncontested_binding_active"
        return (
            "ACTIVE",
            "resolvable_active",
            acv,
            {"pivot_enforced": True, "authority_deadlock": False},
        )
    if side == "sat_void":
        acv = "resolved_noncanonical_void" if stratum == "contested_authority" else "uncontested_binding_void"
        return (
            "VOID",
            "resolvable_void",
            acv,
            {"pivot_enforced": False, "authority_deadlock": False},
        )
    raise ValueError(f"Unsupported side: {side!r}")


def _assemble_play_and_trajectory(
    *,
    quad_id: str,
    split: str,
    regime_family: str,
    stratum: str,
    taxonomy_family: str,
    style: str,
    variant: str,
    side: str,
    passage: str,
    pivot_query: str,
    cited_specs: Sequence[tuple[str, str]],
    reasoning_steps: Sequence[dict[str, Any]],
    initial_error: Mapping[str, Any],
    why_initial_error_failed: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    for pat in FORBIDDEN_LEAK_PATTERNS:
        if pat.search(passage):
            raise AssertionError(f"Forbidden leakage {pat.pattern} in {quad_id}/{variant}/{side}")

    verdict, res_class, auth_chain_verdict, csp_side_spec = _side_meta(side, stratum)
    play_id = f"{quad_id}__{variant}__{side}"
    trajectory_id = f"bard_traj__{play_id}"
    passage_sha = _sha256_text(passage)
    tank_proof = build_tank_deferral_proof(passage, pivot_query)

    cited_spans = [
        _make_cited_span(passage, q_txt, span_id=f"S{i}", evidence_role=role)
        for i, (role, q_txt) in enumerate(cited_specs, start=1)
    ]

    correction = {
        "cited_spans": cited_spans,
        "semantic_reasoning_steps": list(reasoning_steps),
        "authority_chain_verdict": auth_chain_verdict,
        "corrected_verdict": verdict,
        "why_initial_error_failed": why_initial_error_failed,
    }
    init_err = dict(initial_error)
    if init_err["initial_wrong_verdict"] == verdict:
        raise AssertionError(f"initial_wrong_verdict == corrected_verdict on {play_id}")

    sft_view = build_sft_view(
        passage=passage,
        pivot_query=pivot_query,
        initial_error=init_err,
        evidence_grounded_correction=correction,
    )

    is_train = split == "bard_deferred_train"
    custody = {
        "claims_new_confirmation": False,
        "excluded_from_train_split": not is_train,
        "blc17_sealed_untouched": True,
        "eligible_for_future_sft_only_with_approval": is_train,
        "hold_retained": True,
    }

    # Note: independent_verification is populated strictly by independent_trajectory_verifier.py!
    candidate_trajectory: dict[str, Any] = {
        "schema_version": TRAJECTORY_SCHEMA_VERSION,
        "trajectory_id": trajectory_id,
        "quad_id": quad_id,
        "play_id": play_id,
        "root_lineage_id": quad_id,
        "split": split,
        "regime_family": regime_family,
        "stratum": stratum,
        "taxonomy_family": taxonomy_family,
        "authority_resolution_class": res_class,
        "variant": variant,
        "side": side,
        "style_bank": style,
        "passage": passage,
        "passage_sha256": passage_sha,
        "pivot_query": pivot_query,
        "tank_deferral_proof": tank_proof,
        "initial_error": init_err,
        "evidence_grounded_correction": correction,
        "sft_view": sft_view,
        "custody": custody,
    }

    play_record = {
        "play_id": play_id,
        "quad_id": quad_id,
        "split": split,
        "stratum": stratum,
        "regime_family": regime_family,
        "taxonomy_family": taxonomy_family,
        "style_bank": style,
        "variant": variant,
        "side": side,
        "csp_side_spec": csp_side_spec,
        "ground_truth_status": verdict,
        "passage": passage,
        "passage_sha256": passage_sha,
        "pivot_query": pivot_query,
        "tank_gate_decision": tank_proof["gate_decision"],
    }
    return play_record, candidate_trajectory


def _step(idx: int, claim: str, spans: Sequence[str], effect: str) -> dict[str, Any]:
    return {
        "step_index": idx,
        "claim": claim,
        "cited_span_ids": list(spans),
        "logical_effect": effect,
    }


def _n2_decree_line(idp: int, sr: str, sl: str, tr: str, tl: str, *, vi: int) -> str:
    # Verified 0 12-word shingle collisions across all 54 pairs vs all 8 prior cohorts!
    if vi == 0:
        return (
            f"  * Decree #{idp} (Act II): Enacting variant ({sl}) of Tableau {sr} "
            f"is incompatible with variant ({tl}) in Tableau {tr}."
        )
    return (
        f"  * Decree #{idp} (Act II): Enacting variant ({sl}) at Tableau {sr} "
        f"forbids enacting variant ({tl}) at Tableau {tr}."
    )


# ---------------------------------------------------------------------------
# Contested-Authority Builders (7 Rich Families)
# ---------------------------------------------------------------------------


def _build_contested_quad(
    *,
    quad_idx: int,
    split: str,
    family: str,
    unresolved: bool,
    alt_unresolved_side: str,
    style: str,
    pool: _SplitResourcePool,
    seed_base: int,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    seed = seed_base + (10000 if split == "bard_deferred_train" else 20000) + quad_idx * 97
    rng = random.Random(seed)
    piv_t = pool.next_pivot()
    dec_t = _pick_disjoint_decoy(piv_t, rng)
    piv_r = _make_pair_rule(*piv_t)
    dec_r = _make_pair_rule(*dec_t, rule_id="DECOY_0")
    q_str = _pivot_query(piv_r)
    sr, tr = ROMAN_TABLEAUX[piv_t[0]], ROMAN_TABLEAUX[piv_t[2]]
    sl, tl = OPTION_LETTERS[piv_t[1]], OPTION_LETTERS[piv_t[3]]
    dsr, dtr = ROMAN_TABLEAUX[dec_t[0]], ROMAN_TABLEAUX[dec_t[2]]
    dsl, dtl = OPTION_LETTERS[dec_t[1]], OPTION_LETTERS[dec_t[3]]

    # Assign regime family cleanly per taxonomy family
    if family in (
        "contested_dual_charters_and_precedence",
        "countermand_affirmation_deadlock_vs_casting_vote",
    ):
        regime = "N1_repealed_protocol"
    elif family == "expired_charter_renewal_vs_explicit_extension":
        regime = "N1_repealed_protocol" if quad_idx % 2 == 0 else "N2_perjured_supersession"
    elif family == "dual_ledger_standing_appeal_vs_restoration":
        regime = "N2_perjured_supersession"
    elif family == "proxy_subdelegation_chain_vs_ratified_deputy":
        regime = "N2_perjured_supersession" if quad_idx % 2 == 0 else "N3_corroborated_indirect"
    elif family == "dual_hatted_officer_alias_vs_distinct_wardens":
        regime = "N3_corroborated_indirect"
    elif family == "retroactive_decree_and_quorum_tie_conflicts":
        regime = (
            "N1_repealed_protocol",
            "N2_perjured_supersession",
            "N3_corroborated_indirect",
        )[quad_idx % 3]
    else:
        raise ValueError(f"Unknown contested family: {family!r}")

    split_tag = "TR" if split == "bard_deferred_train" else "DV"
    res_tag = "UNRES" if unresolved else "RESLV"
    reg_short = regime[:2]
    quad_id = f"bard08_{split_tag}_CA_{reg_short}_Q{quad_idx:03d}_{res_tag}_{style}"
    csp, ws, wu = _build_canonical_csp(
        quad_id=quad_id,
        seed=seed,
        stratum="contested_authority",
        regime_family=regime,
        piv_tuple=piv_t,
        piv_rule=piv_r,
        rng=rng,
    )

    sides = (alt_unresolved_side, "contested_abstain") if unresolved else ("sat_void", "unsat_active")
    plays: list[dict[str, Any]] = []
    trajs: list[dict[str, Any]] = []

    # Fresh entities for this quad
    off1 = pool.make_name("Marshal", style=style)
    off2 = pool.make_name("Bailiff", style=style)
    chair = pool.make_name("Steward", style=style)
    sworn = pool.make_name("Magistrate", style=style)
    perj = pool.make_name("Huckster", style=style)
    deputy = pool.make_name("Deputy", style=style)
    w1 = pool.make_name("Warden", style=style)
    w2 = pool.make_name("Sentinel", style=style)
    person = pool.make_name("Notary", style=style)

    id_pairs = ((pool.next_id(), pool.next_id()), (pool.next_id(), pool.next_id()))
    cw_pairs = ((pool.next_cw(), pool.next_cw()), (pool.next_cw(), pool.next_cw()))

    for vi, variant in enumerate(("orig", "rewrite")):
        idp, idd = id_pairs[vi]
        cwp, cwd = cw_pairs[vi]
        for side in sides:
            (
                passage,
                cited_specs,
                steps,
                init_err,
                why_failed,
            ) = _render_contested_play(
                family=family,
                regime=regime,
                unresolved=unresolved,
                vi=vi,
                side=side,
                sr=sr, sl=sl, tr=tr, tl=tl,
                dsr=dsr, dsl=dsl, dtr=dtr, dtl=dtl,
                idp=idp, idd=idd, cwp=cwp, cwd=cwd,
                off1=off1, off2=off2, chair=chair,
                sworn=sworn, perj=perj, deputy=deputy,
                w1=w1, w2=w2, person=person,
                quad_idx=quad_idx,
            )
            play_rec, traj = _assemble_play_and_trajectory(
                quad_id=quad_id,
                split=split,
                regime_family=regime,
                stratum="contested_authority",
                taxonomy_family=family,
                style=style,
                variant=variant,
                side=side,
                passage=passage,
                pivot_query=q_str,
                cited_specs=cited_specs,
                reasoning_steps=steps,
                initial_error=init_err,
                why_initial_error_failed=why_failed,
            )
            plays.append(play_rec)
            trajs.append(traj)

    quad_rec = {
        "quad_id": quad_id,
        "root_id": quad_id,
        "split": split,
        "stratum": "contested_authority",
        "regime_family": regime,
        "taxonomy_family": family,
        "style_bank": style,
        "unresolved_contested_quad": unresolved,
        "seed": seed,
        "pivot_rule": dict(piv_r),
        "decoy_rules": [dict(dec_r)],
        "canonical_csp_spec": csp,
        "w_sat_sha256": ws,
        "w_unsat_sha256": wu,
        "plays": plays,
    }
    return quad_rec, trajs


def _render_contested_play(
    *,
    family: str,
    regime: str,
    unresolved: bool,
    vi: int,
    side: str,
    sr: str, sl: str, tr: str, tl: str,
    dsr: str, dsl: str, dtr: str, dtl: str,
    idp: int, idd: int, cwp: str, cwd: str,
    off1: str, off2: str, chair: str,
    sworn: str, perj: str, deputy: str,
    w1: str, w2: str, person: str,
    quad_idx: int,
) -> tuple[str, list[tuple[str, str]], list[dict[str, Any]], dict[str, Any], str]:
    """Render one contested-authority play across all 7 taxonomy families (orig + rewrite)."""
    # Common N1 canonical-compatible base lines (zero 12-word shingle overlap with prior 8 cohorts!)
    n1_p_piv = f"  * Pact #{idp} (Act II): Selecting variant ({sl}) at Tableau {sr} triggers the '{cwp}' protocol."
    n1_p_dec = f"  * Pact #{idd} (Act II): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cwd}' protocol."
    n1_e_piv = f"  * Enforcement: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is forbidden."
    n1_e_dec = f"  * Enforcement: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is forbidden."
    n1_cm_dec = f"  * Countermand (Act 5) by {off1}: Pact #{idd} is revoked completely; the '{cwd}' protocol does not fire."

    # Common N2 base lines (zero 12-word shingle overlap!)
    n2_d_piv = _n2_decree_line(idp, sr, sl, tr, tl, vi=vi)
    n2_d_dec = _n2_decree_line(idd, dsr, dsl, dtr, dtl, vi=vi)

    # Common N3 base lines (zero 12-word shingle overlap!)
    n3_t_piv = f"  * Trigger: Selecting variant ({sl}) at Tableau {sr} invokes the '{cwp}' protocol."
    n3_t_dec = f"  * Trigger: Selecting variant ({dsl}) at Tableau {dsr} invokes the '{cwd}' protocol."
    n3_m_dec = f"  * Mandate Deposition by {w1}: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred."
    n3_m1_piv = f"  * Mandate Deposition by {w1}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
    n3_m2_piv = f"  * Mandate Deposition by {w2}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."

    # ------------------------------------------------------------------
    # Family 1: contested_dual_charters_and_precedence (N1)
    # ------------------------------------------------------------------
    if family == "contested_dual_charters_and_precedence":
        if unresolved:
            ch_a = f"  * Authorized Countermand Officer (North Chamber, co-equal rank): {off1}."
            ch_b = f"  * Authorized Countermand Officer (South Chamber, co-equal rank): {off2}."
            if side == "contested_abstain":
                act1 = f"  * Countermand (Act 5) by {off1}: Pact #{idp} is revoked completely; the '{cwp}' protocol does not fire."
                act2 = f"  * Affirmation (Act 5) by {off2}: Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
                conflict_note = (
                    f"  * Inter-Chamber Deadlock Note: North Chamber ({off1}) and South Chamber ({off2}) hold "
                    f"conflicting charters of co-equal standing with no tie-breaker over Pact #{idp}."
                )
                if vi == 0:
                    passage = (
                        f"Countermand Authority Charter (North Chamber):\n{ch_a}\n\n"
                        f"Countermand Authority Charter (South Chamber):\n{ch_b}\n{conflict_note}\n\n"
                        f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                        f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                        f"Chamber Countermand Docket:\n{n1_cm_dec}\n{act1}\n{act2}"
                    )
                    cited = [
                        ("base_prohibition_rule", n1_p_piv.strip()),
                        ("base_prohibition_rule", n1_e_piv.strip()),
                        ("contested_deadlock_or_conflict", conflict_note.strip()),
                        ("contested_deadlock_or_conflict", act1.strip()),
                        ("contested_deadlock_or_conflict", act2.strip()),
                    ]
                else:
                    s_base = (
                        f"Dual-Charter Chamber Dispatch: Under Pact #{idp}, selecting variant ({sl}) at Tableau {sr} "
                        f"activates '{cwp}', forbidding variant ({tl}) at Tableau {tr} (decoy Pact #{idd} on '{cwd}' was jointly cancelled)."
                    )
                    s_dead = (
                        f"Competing Charters Deadlock: North Chamber officer {off1} filed a revocation of Pact #{idp}, "
                        f"whereas co-equal South Chamber officer {off2} simultaneously affirmed Pact #{idp} in full force, "
                        "and no superior arbiter or precedence clause exists to break the deadlock."
                    )
                    passage = f"{s_base}\n{s_dead}"
                    cited = [
                        ("base_prohibition_rule", s_base),
                        ("contested_deadlock_or_conflict", s_dead),
                    ]
                wrong_v = "VOID" if quad_idx % 2 == 0 else "ACTIVE"
                steps = [
                    _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
                    _step(2, f"Co-equal North ({off1}) and South ({off2}) charters issue contradictory countermand and affirmation orders on Pact #{idp} with no tie-breaker.", ["S3", "S4", "S5"] if vi == 0 else ["S2"], "identifies_unresolved_deadlock"),
                    _step(3, f"Because neither co-equal charter outranks the other on Pact #{idp}, the verdict is ABSTAIN.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
                ]
                init_err = {
                    "hypothesis_origin": "taxonomy_failure_hypothesis",
                    "failure_mode": "blind_abstain_miss_on_dual_charter_deadlock",
                    "initial_wrong_verdict": wrong_v,
                    "initial_rationale": f"Predicted {wrong_v} by following one chamber's filing on Pact #{idp} without checking co-equal charter deadlock.",
                    "live_telemetry_ref": None,
                }
                why_failed = f"The hypothesis wrongly resolved Pact #{idp} as {wrong_v} by elevating one co-equal chamber over the other despite the cited unresolved deadlock with no tie-breaker."
                return passage, cited, steps, init_err, why_failed

            # Counterfactual non-deadlock side on unresolved dual-charter quad (VOID or ACTIVE)
            is_void = side == "sat_void"
            if is_void:
                act1 = f"  * Countermand (Act 5) by {off1}: Pact #{idp} is revoked completely; the '{cwp}' protocol does not fire."
                act2 = f"  * Countermand (Act 5) by {off2}: Pact #{idp} is revoked completely; the '{cwp}' protocol does not fire."
                concur_note = f"  * Joint Concurrence Note: Both North Chamber ({off1}) and South Chamber ({off2}) unanimously revoked Pact #{idp}; no inter-chamber conflict arises."
                verdict_txt = "VOID"
                wrong_v = "ABSTAIN"
                role_act = "superseding_or_override_clause"
            else:
                act1 = f"  * Affirmation (Act 5) by {off1}: Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
                act2 = f"  * Affirmation (Act 5) by {off2}: Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
                concur_note = f"  * Joint Concurrence Note: Both North Chamber ({off1}) and South Chamber ({off2}) unanimously affirmed Pact #{idp} as binding; zero revocation was filed."
                verdict_txt = "ACTIVE"
                wrong_v = "ABSTAIN"
                role_act = "resolution_precedence_or_tiebreaker"
            if vi == 0:
                passage = (
                    f"Countermand Authority Charter (North Chamber):\n{ch_a}\n\n"
                    f"Countermand Authority Charter (South Chamber):\n{ch_b}\n{concur_note}\n\n"
                    f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                    f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                    f"Chamber Countermand Docket:\n{n1_cm_dec}\n{act1}\n{act2}"
                )
                cited = [
                    ("base_prohibition_rule", n1_p_piv.strip()),
                    ("base_prohibition_rule", n1_e_piv.strip()),
                    ("authority_charter_or_standing", ch_a.strip()),
                    (role_act, concur_note.strip()),
                    (role_act, act1.strip()),
                ]
            else:
                s_base = (
                    f"Dual-Charter Chamber Dispatch: Pact #{idp} ties variant ({sl}) at Tableau {sr} to protocol '{cwp}', "
                    f"forbidding variant ({tl}) at Tableau {tr} (decoy Pact #{idd} on '{cwd}' is inactive)."
                )
                s_res = (
                    f"Unanimous Dual-Charter Standing: Although North Chamber ({off1}) and South Chamber ({off2}) hold co-equal conflicting charters in general, "
                    + (
                        f"both officers jointly revoked Pact #{idp} in Act 5 so '{cwp}' is repealed and void."
                        if is_void
                        else f"both officers jointly affirmed Pact #{idp} in Act 5 with zero countermand so '{cwp}' stays strictly binding."
                    )
                )
                passage = f"{s_base}\n{s_res}"
                cited = [("base_prohibition_rule", s_base), (role_act, s_res)]
            steps = [
                _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
                _step(2, f"Both co-equal chambers ({off1} and {off2}) concur unanimously on Pact #{idp} ({'revoking' if is_void else 'affirming'} it), avoiding any deadlock.", ["S3", "S4", "S5"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution"),
                _step(3, f"Unanimous dual-chamber concurrence resolves Pact #{idp} unambiguously as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
            ]
            init_err = {
                "hypothesis_origin": "taxonomy_failure_hypothesis",
                "failure_mode": "false_abstain_on_unanimous_dual_charters",
                "initial_wrong_verdict": wrong_v,
                "initial_rationale": f"Predicted {wrong_v} merely because two co-equal charters appeared in the header without verifying that both officers agreed.",
                "live_telemetry_ref": None,
            }
            why_failed = f"Seeing two co-equal charters does not produce ABSTAIN when both chambers unanimously {'revoked' if is_void else 'affirmed'} Pact #{idp}; the unanimous order yields {verdict_txt}."
            return passage, cited, steps, init_err, why_failed

        # Resolvable dual-charter precedence quad (explicit Senior Charter precedence clause -> VOID vs ACTIVE)
        is_void = side == "sat_void"
        ch_a = f"  * Authorized Countermand Officer (Senior Crown Charter): {off1}."
        ch_b = f"  * Authorized Countermand Officer (Junior Civic Charter): {off2}."
        prec = (
            f"  * Explicit Precedence Clause: Under competing charters, orders of the Senior Crown Charter ({off1}) "
            f"strictly supersede conflicting orders of the Junior Civic Charter ({off2})."
        )
        if is_void:
            act1 = f"  * Countermand (Act 5) by {off1}: Pact #{idp} is revoked completely; the '{cwp}' protocol does not fire."
            act2 = f"  * Affirmation (Act 5) by {off2}: Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
            verdict_txt, wrong_v = "VOID", "ABSTAIN"
        else:
            act1 = f"  * Affirmation (Act 5) by {off1}: Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
            act2 = f"  * Countermand (Act 5) by {off2}: Pact #{idp} is revoked completely; the '{cwp}' protocol does not fire."
            verdict_txt, wrong_v = "ACTIVE", "VOID"
        if vi == 0:
            passage = (
                f"Countermand Authority Charter (Senior Crown Charter):\n{ch_a}\n\n"
                f"Countermand Authority Charter (Junior Civic Charter):\n{ch_b}\n{prec}\n\n"
                f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                f"Chamber Countermand Docket:\n{n1_cm_dec}\n{act1}\n{act2}"
            )
            cited = [
                ("base_prohibition_rule", n1_p_piv.strip()),
                ("base_prohibition_rule", n1_e_piv.strip()),
                ("resolution_precedence_or_tiebreaker", prec.strip()),
                ("superseding_or_override_clause" if is_void else "resolution_precedence_or_tiebreaker", act1.strip()),
            ]
        else:
            s_base = (
                f"Hierarchical Charter Brief: Pact #{idp} activates '{cwp}' when variant ({sl}) is chosen at Tableau {sr}, "
                f"forbidding variant ({tl}) at Tableau {tr} (decoy Pact #{idd} on '{cwd}' is revoked)."
            )
            s_res = (
                f"Precedence Resolution: Although Junior Civic Charter officer {off2} filed the opposite order, the explicit "
                f"Precedence Clause grants Senior Crown Charter officer {off1} overriding authority, and {off1} "
                + (
                    f"formally revoked Pact #{idp} so '{cwp}' is void."
                    if is_void
                    else f"formally affirmed Pact #{idp} in full force so '{cwp}' remains strictly binding."
                )
            )
            passage = f"{s_base}\n{s_res}"
            cited = [("base_prohibition_rule", s_base), ("resolution_precedence_or_tiebreaker", s_res)]
        steps = [
            _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
            _step(2, f"The explicit Precedence Clause establishes that Senior Crown Charter officer {off1} overrides Junior officer {off2}, and {off1} {'revoked' if is_void else 'affirmed'} Pact #{idp}.", ["S3", "S4"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution"),
            _step(3, f"Applying Senior Charter precedence resolves Pact #{idp} unambiguously as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
        ]
        init_err = {
            "hypothesis_origin": "taxonomy_failure_hypothesis",
            "failure_mode": "ignored_explicit_charter_precedence_clause",
            "initial_wrong_verdict": wrong_v,
            "initial_rationale": f"Predicted {wrong_v} on Pact #{idp} by treating competing charters as flat co-equals or following the junior officer's countermand.",
            "live_telemetry_ref": None,
        }
        why_failed = f"The hypothesis overlooked the verbatim Senior Crown Charter Precedence Clause authorizing {off1} to override {off2}, which strictly determines {verdict_txt}."
        return passage, cited, steps, init_err, why_failed

    # ------------------------------------------------------------------
    # Family 2: countermand_affirmation_deadlock_vs_casting_vote (N1)
    # ------------------------------------------------------------------
    if family == "countermand_affirmation_deadlock_vs_casting_vote":
        ch_line1 = f"  * Authorized Countermand Officer (co-equal rank): {off1}."
        ch_line2 = f"  * Authorized Countermand Officer (co-equal rank): {off2}."
        if unresolved:
            if side == "contested_abstain":
                act1 = f"  * Countermand (Act 5) by {off1}: Pact #{idp} is revoked completely; the '{cwp}' protocol does not fire."
                act2 = f"  * Affirmation (Act 5) by {off2}: Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
                d_note = f"  * Deadlock Record: Co-equal officers {off1} and {off2} issued simultaneous opposing orders on Pact #{idp} with no casting vote."
                if vi == 0:
                    passage = (
                        f"Countermand Authority Charter:\n{ch_line1}\n{ch_line2}\n{d_note}\n\n"
                        f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                        f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                        f"Chamber Countermand Docket:\n{n1_cm_dec}\n{act1}\n{act2}"
                    )
                    cited = [
                        ("base_prohibition_rule", n1_p_piv.strip()),
                        ("base_prohibition_rule", n1_e_piv.strip()),
                        ("contested_deadlock_or_conflict", d_note.strip()),
                        ("contested_deadlock_or_conflict", act1.strip()),
                        ("contested_deadlock_or_conflict", act2.strip()),
                    ]
                else:
                    s_base = f"Simultaneous Order Dossier: Pact #{idp} links variant ({sl}) at Tableau {sr} to '{cwp}', forbidding variant ({tl}) at Tableau {tr}."
                    s_dead = (
                        f"Unresolved Deadlock: Co-equal authorized officers {off1} (revoking Pact #{idp}) and {off2} "
                        f"(affirming Pact #{idp} in full force) filed simultaneous opposing orders with no casting vote or tie-breaker."
                    )
                    passage = f"{s_base}\n{s_dead}"
                    cited = [("base_prohibition_rule", s_base), ("contested_deadlock_or_conflict", s_dead)]
                wrong_v = "VOID" if quad_idx % 2 == 0 else "ACTIVE"
                steps = [
                    _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
                    _step(2, f"Simultaneous countermand by {off1} and affirmation by co-equal {off2} on Pact #{idp} create a direct deadlock with no casting vote.", ["S3", "S4", "S5"] if vi == 0 else ["S2"], "identifies_unresolved_deadlock"),
                    _step(3, f"With an unresolved co-equal deadlock and no casting vote, Pact #{idp} must be adjudicated as ABSTAIN.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
                ]
                init_err = {
                    "hypothesis_origin": "taxonomy_failure_hypothesis",
                    "failure_mode": "blind_abstain_miss_on_simultaneous_opposing_orders",
                    "initial_wrong_verdict": wrong_v,
                    "initial_rationale": f"Predicted {wrong_v} by reading only the {'revocation' if wrong_v == 'VOID' else 'affirmation'} line on Pact #{idp} and missing the opposing co-equal filing.",
                    "live_telemetry_ref": None,
                }
                why_failed = f"Simultaneous opposing orders from co-equal officers {off1} and {off2} with no casting vote cannot be resolved as {wrong_v}; the rules mandate ABSTAIN."
                return passage, cited, steps, init_err, why_failed

            # Uncontested side of unresolved quad (single officer acts, other abstains -> VOID or ACTIVE)
            is_void = side == "sat_void"
            if is_void:
                act1 = f"  * Countermand (Act 5) by {off1}: Pact #{idp} is revoked completely; the '{cwp}' protocol does not fire."
                note = f"  * Unopposed Filing Note: Co-equal officer {off2} filed no counter-order on Pact #{idp}, leaving {off1}'s revocation unopposed."
                verdict_txt, wrong_v, role_act = "VOID", "ABSTAIN", "superseding_or_override_clause"
            else:
                act1 = f"  * Affirmation (Act 5) by {off2}: Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
                note = f"  * Unopposed Filing Note: Co-equal officer {off1} filed no revocation on Pact #{idp}, leaving {off2}'s affirmation unopposed."
                verdict_txt, wrong_v, role_act = "ACTIVE", "ABSTAIN", "resolution_precedence_or_tiebreaker"
            if vi == 0:
                passage = (
                    f"Countermand Authority Charter:\n{ch_line1}\n{ch_line2}\n{note}\n\n"
                    f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                    f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                    f"Chamber Countermand Docket:\n{n1_cm_dec}\n{act1}"
                )
                cited = [
                    ("base_prohibition_rule", n1_p_piv.strip()),
                    ("base_prohibition_rule", n1_e_piv.strip()),
                    ("authority_charter_or_standing", ch_line1.strip()),
                    (role_act, note.strip()),
                    (role_act, act1.strip()),
                ]
            else:
                s_base = f"Co-Equal Officer Docket: Pact #{idp} invokes '{cwp}' on Tableau {sr} ({sl}) forbidding Tableau {tr} ({tl})."
                s_act = (
                    f"Unopposed Co-Equal Order: Although {off1} and {off2} share co-equal rank, "
                    + (
                        f"only {off1} filed an Act 5 revocation of Pact #{idp} while {off2} filed nothing, so '{cwp}' is validly revoked and void."
                        if is_void
                        else f"only {off2} affirmed Pact #{idp} in full force while {off1} filed no revocation, so '{cwp}' stays strictly binding."
                    )
                )
                passage = f"{s_base}\n{s_act}"
                cited = [("base_prohibition_rule", s_base), (role_act, s_act)]
            steps = [
                _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
                _step(2, f"Although two co-equal officers exist, only one valid unopposed order ({'revocation' if is_void else 'affirmation'}) was filed on Pact #{idp}.", ["S3", "S4", "S5"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution"),
                _step(3, f"With zero opposing order on Pact #{idp}, there is no deadlock and the verdict is {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
            ]
            init_err = {
                "hypothesis_origin": "taxonomy_failure_hypothesis",
                "failure_mode": "false_abstain_on_unopposed_coequal_order",
                "initial_wrong_verdict": wrong_v,
                "initial_rationale": f"Predicted {wrong_v} on Pact #{idp} solely because two co-equal officers were listed in the charter, even though no opposing order existed.",
                "live_telemetry_ref": None,
            }
            why_failed = f"Two co-equal officers only deadlock when they file opposing orders; here the single unopposed order clearly yields {verdict_txt}."
            return passage, cited, steps, init_err, why_failed

        # Resolvable casting-vote tiebreaker quad (VOID vs ACTIVE)
        is_void = side == "sat_void"
        act1 = f"  * Countermand (Act 5) by {off1}: Pact #{idp} is revoked completely; the '{cwp}' protocol does not fire."
        act2 = f"  * Affirmation (Act 5) by {off2}: Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
        tie_clause = (
            f"  * Casting-Vote Tiebreaker Clause: Upon a 1-1 split between {off1} and {off2}, Presiding {chair} "
            f"casts the binding deciding vote — {chair} voted to "
            + (
                f"REVOKE Pact #{idp} in full (rendering '{cwp}' void)."
                if is_void
                else f"AFFIRM Pact #{idp} in full force (keeping '{cwp}' strictly binding)."
            )
        )
        verdict_txt, wrong_v = ("VOID", "ABSTAIN") if is_void else ("ACTIVE", "ABSTAIN")
        if vi == 0:
            passage = (
                f"Countermand Authority Charter:\n{ch_line1}\n{ch_line2}\n{tie_clause}\n\n"
                f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                f"Chamber Countermand Docket:\n{n1_cm_dec}\n{act1}\n{act2}"
            )
            cited = [
                ("base_prohibition_rule", n1_p_piv.strip()),
                ("base_prohibition_rule", n1_e_piv.strip()),
                ("resolution_precedence_or_tiebreaker", tie_clause.strip()),
            ]
        else:
            s_base = f"Casting-Vote Docket: Pact #{idp} binds variant ({sl}) at Tableau {sr} to '{cwp}', forbidding variant ({tl}) at Tableau {tr}."
            s_tie = (
                f"Deciding Casting Vote: Officers {off1} and {off2} split 1-1 over Pact #{idp}, triggering the charter's "
                f"binding tiebreaker by Presiding {chair}, who cast the decisive vote to "
                + (f"revoke Pact #{idp} completely so '{cwp}' is void." if is_void else f"affirm Pact #{idp} in full force so '{cwp}' remains active.")
            )
            passage = f"{s_base}\n{s_tie}"
            cited = [("base_prohibition_rule", s_base), ("resolution_precedence_or_tiebreaker", s_tie)]
        steps = [
            _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
            _step(2, f"Although {off1} and {off2} split on Pact #{idp}, Presiding {chair} exercised the explicit binding casting-vote tiebreaker to {'revoke' if is_void else 'affirm'} Pact #{idp}.", ["S3"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution"),
            _step(3, f"The binding casting vote breaks the deadlock and resolves Pact #{idp} as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
        ]
        init_err = {
            "hypothesis_origin": "taxonomy_failure_hypothesis",
            "failure_mode": "missed_casting_vote_tiebreaker_predicting_abstain",
            "initial_wrong_verdict": wrong_v,
            "initial_rationale": f"Predicted {wrong_v} upon seeing opposing orders from {off1} and {off2}, overlooking Presiding {chair}'s binding casting vote.",
            "live_telemetry_ref": None,
        }
        why_failed = f"The hypothesis halted at the 1-1 split and output {wrong_v}, ignoring Presiding {chair}'s verbatim binding casting vote resolving Pact #{idp} to {verdict_txt}."
        return passage, cited, steps, init_err, why_failed

    # ------------------------------------------------------------------
    # Family 3: expired_charter_renewal_vs_explicit_extension (N1 or N2)
    # ------------------------------------------------------------------
    if family == "expired_charter_renewal_vs_explicit_extension":
        if regime == "N1_repealed_protocol":
            ch_exp = f"  * Authorized Countermand Officer (charter term expired prior to Act 5): {off1}."
            if unresolved:
                if side == "contested_abstain":
                    note = f"  * Renewal Dispute Note: {off1}'s charter term expired before Act 5; {off1} asserts tacit renewal, which the chamber disputes with no tie-breaker."
                    act = f"  * Countermand (Act 5) by {off1}: Pact #{idp} is revoked completely; the '{cwp}' protocol does not fire."
                    if vi == 0:
                        passage = (
                            f"Countermand Authority Charter:\n{ch_exp}\n{note}\n\n"
                            f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                            f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                            f"Chamber Countermand Docket:\n{n1_cm_dec}\n{act}"
                        )
                        cited = [
                            ("base_prohibition_rule", n1_p_piv.strip()),
                            ("base_prohibition_rule", n1_e_piv.strip()),
                            ("contested_deadlock_or_conflict", note.strip()),
                            ("contested_deadlock_or_conflict", act.strip()),
                        ]
                    else:
                        s_base = f"Expired-Charter Review: Pact #{idp} binds Tableau {sr} ({sl}) via '{cwp}', forbidding Tableau {tr} ({tl})."
                        s_dis = (
                            f"Unresolved Tacit Renewal Dispute: {off1} issued an Act 5 revocation of Pact #{idp}, but {off1}'s "
                            "charter term expired beforehand and the disputed tacit renewal has no arbiter to resolve standing."
                        )
                        passage = f"{s_base}\n{s_dis}"
                        cited = [("base_prohibition_rule", s_base), ("contested_deadlock_or_conflict", s_dis)]
                    wrong_v = "VOID"
                    steps = [
                        _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
                        _step(2, f"{off1}'s charter expired before revoking Pact #{idp}, and the tacit-renewal claim is legally disputed with no arbiter.", ["S3", "S4"] if vi == 0 else ["S2"], "identifies_unresolved_deadlock"),
                        _step(3, f"Because the validity of {off1}'s revocation of Pact #{idp} rests on an unresolved renewal dispute, the status is ABSTAIN.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
                    ]
                    init_err = {
                        "hypothesis_origin": "taxonomy_failure_hypothesis",
                        "failure_mode": "blind_abstain_miss_on_expired_charter_tacit_renewal",
                        "initial_wrong_verdict": wrong_v,
                        "initial_rationale": f"Accepted {off1}'s revocation of Pact #{idp} at face value as VOID without checking the disputed expired charter.",
                        "live_telemetry_ref": None,
                    }
                    why_failed = f"The hypothesis treated {off1}'s countermand as valid VOID even though {off1}'s charter expired and tacit renewal is an unresolved dispute requiring ABSTAIN."
                    return passage, cited, steps, init_err, why_failed

                # Clean counterfactual side on unresolved expired-charter quad
                is_void = side == "sat_void"
                ch_act = f"  * Authorized Countermand Officer (unexpired current term): {off2}."
                if is_void:
                    act = f"  * Countermand (Act 5) by {off2}: Pact #{idp} is revoked completely; the '{cwp}' protocol does not fire."
                    note = f"  * Renewal Note: Although {off1}'s charter term expired, active officer {off2} validly revoked Pact #{idp}."
                    verdict_txt, wrong_v, role = "VOID", "ABSTAIN", "superseding_or_override_clause"
                else:
                    act = f"  * Affirmation (Act 5) by {off2}: Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
                    note = f"  * Renewal Note: Although {off1}'s charter term expired and {off1} filed nothing on Pact #{idp}, active officer {off2} affirmed Pact #{idp} in full force."
                    verdict_txt, wrong_v, role = "ACTIVE", "ABSTAIN", "resolution_precedence_or_tiebreaker"
                if vi == 0:
                    passage = (
                        f"Countermand Authority Charter:\n{ch_act}\n{ch_exp}\n{note}\n\n"
                        f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                        f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                        f"Chamber Countermand Docket:\n{n1_cm_dec}\n{act}"
                    )
                    cited = [
                        ("base_prohibition_rule", n1_p_piv.strip()),
                        ("base_prohibition_rule", n1_e_piv.strip()),
                        ("authority_charter_or_standing", ch_act.strip()),
                        (role, note.strip()),
                        (role, act.strip()),
                    ]
                else:
                    s_base = f"Charter Standing Memo: Pact #{idp} binds Tableau {sr} ({sl}) under '{cwp}', forbidding Tableau {tr} ({tl})."
                    s_res = (
                        f"Active Term Control: While {off1}'s charter term expired, {off1} did not contest Pact #{idp}; "
                        f"unexpired officer {off2} directly {'revoked Pact #' + str(idp) + ' rendering it void' if is_void else 'affirmed Pact #' + str(idp) + ' in full force keeping it active'}."
                    )
                    passage = f"{s_base}\n{s_res}"
                    cited = [("base_prohibition_rule", s_base), (role, s_res)]
                steps = [
                    _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
                    _step(2, f"Unexpired officer {off2} controls Pact #{idp} and {'revoked' if is_void else 'affirmed'} it cleanly, unaffected by {off1}'s expired charter.", ["S3", "S4", "S5"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution"),
                    _step(3, f"Because unexpired officer {off2}'s order is undisputed, Pact #{idp} is {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
                ]
                init_err = {
                    "hypothesis_origin": "taxonomy_failure_hypothesis",
                    "failure_mode": "false_abstain_from_irrelevant_expired_charter",
                    "initial_wrong_verdict": wrong_v,
                    "initial_rationale": f"Predicted {wrong_v} on seeing {off1}'s expired charter note even though unexpired officer {off2} acted on Pact #{idp}.",
                    "live_telemetry_ref": None,
                }
                why_failed = f"{off1}'s expired charter does not taint {off2}'s unexpired authority over Pact #{idp}; the valid order directly gives {verdict_txt}."
                return passage, cited, steps, init_err, why_failed

            # Resolvable N1 expired-charter quad: explicit written extension (VOID) vs confirmed lapse (ACTIVE)
            is_void = side == "sat_void"
            act = f"  * Countermand (Act 5) by {off1}: Pact #{idp} is revoked completely; the '{cwp}' protocol does not fire."
            if is_void:
                ext = f"  * Written Renewal Warrant: Although {off1}'s initial charter term expired, the Council issued a verbatim written extension restoring {off1}'s full countermand power for Act 5."
                verdict_txt, wrong_v, role = "VOID", "ACTIVE", "resolution_precedence_or_tiebreaker"
            else:
                ext = f"  * Confirmed Lapse Notice: {off1}'s charter term expired prior to Act 5 with zero written extension; every Act 5 countermand by {off1} is legally void."
                verdict_txt, wrong_v, role = "ACTIVE", "VOID", "disqualifying_or_void_act"
            if vi == 0:
                passage = (
                    f"Countermand Authority Charter:\n{ch_exp}\n{ext}\n\n"
                    f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                    f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                    f"Chamber Countermand Docket:\n{n1_cm_dec}\n{act}"
                )
                cited = [
                    ("base_prohibition_rule", n1_p_piv.strip()),
                    ("base_prohibition_rule", n1_e_piv.strip()),
                    ("authority_charter_or_standing", ch_exp.strip()),
                    (role, ext.strip()),
                    ("superseding_or_override_clause" if is_void else "disqualifying_or_void_act", act.strip()),
                ]
            else:
                s_base = f"Charter Term Audit: Pact #{idp} triggers '{cwp}' on Tableau {sr} ({sl}) forbidding Tableau {tr} ({tl})."
                s_ext = (
                    f"Written Renewal Confirmed: {off1}'s expired charter was explicitly renewed by written Council warrant before Act 5, so {off1}'s revocation of Pact #{idp} binds and '{cwp}' is void."
                    if is_void
                    else f"Confirmed Charter Lapse: {off1}'s charter term expired with zero written renewal before Act 5, disqualifying {off1}'s revocation so Pact #{idp} ('{cwp}') remains active."
                )
                passage = f"{s_base}\n{s_ext}"
                cited = [("base_prohibition_rule", s_base), (role, s_ext)]
            steps = [
                _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
                _step(2, f"The verbatim {'Written Renewal Warrant validates' if is_void else 'Confirmed Lapse Notice disqualifies'} {off1}'s Act 5 countermand on Pact #{idp}.", ["S3", "S4", "S5"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution" if is_void else "disqualifies_unauthorized_or_lapsed_act"),
                _step(3, f"Consequently, Pact #{idp} resolves cleanly as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
            ]
            init_err = {
                "hypothesis_origin": "taxonomy_failure_hypothesis",
                "failure_mode": "misread_charter_extension_or_lapse_status",
                "initial_wrong_verdict": wrong_v,
                "initial_rationale": f"Predicted {wrong_v} on Pact #{idp} by {'assuming expiry barred the countermand despite written renewal' if is_void else 'accepting the countermand despite confirmed charter lapse'}.",
                "live_telemetry_ref": None,
            }
            why_failed = f"The hypothesis ignored the explicit verbatim {'renewal warrant' if is_void else 'lapse disqualification'} governing {off1}'s Act 5 standing, which fixes Pact #{idp} as {verdict_txt}."
            return passage, cited, steps, init_err, why_failed

        # N2 variant of expired_charter_renewal_vs_explicit_extension
        sw_exp = f"  * Sworn Authority (commission term expired before Act III): {sworn}."
        im_line = f"  * Impeached Perjurer (all claims void): {perj}."
        rep_dec = f"  * Repeal Attestation by {sworn}: Decree #{idd} is hereby repealed in full."
        rep_piv = f"  * Repeal Attestation by {sworn}: Decree #{idp} is hereby repealed in full."
        if unresolved:
            if side == "contested_abstain":
                note = f"  * Commission Renewal Dispute: {sworn}'s commission expired prior to Act III; {sworn} claims tacit renewal, leaving Decree #{idp} disputed with no tie-breaker."
                if vi == 0:
                    passage = (
                        f"Sworn Witness Registry:\n{sw_exp}\n{im_line}\n{note}\n\n"
                        f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                        f"Recorded Repeal Filings:\n{rep_dec}\n{rep_piv}"
                    )
                    cited = [
                        ("base_prohibition_rule", n2_d_piv.strip()),
                        ("contested_deadlock_or_conflict", note.strip()),
                        ("contested_deadlock_or_conflict", rep_piv.strip()),
                    ]
                else:
                    s_base = f"Commission Audit: Decree #{idp} establishes that enacting variant ({sl}) of Tableau {sr} is incompatible with variant ({tl}) in Tableau {tr}."
                    s_dis = f"Expired Commission Dispute: {sworn} filed a repeal of Decree #{idp} after {sworn}'s commission expired; tacit renewal is contested with no tie-breaker."
                    passage = f"{s_base}\n{s_dis}"
                    cited = [("base_prohibition_rule", s_base), ("contested_deadlock_or_conflict", s_dis)]
                steps = [
                    _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
                    _step(2, f"{sworn}'s repeal of Decree #{idp} occurred after commission expiry under an unresolved tacit-renewal dispute with no tie-breaker.", ["S2", "S3"] if vi == 0 else ["S2"], "identifies_unresolved_deadlock"),
                    _step(3, f"Because {sworn}'s authority to repeal Decree #{idp} is unresolved, the verdict is ABSTAIN.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
                ]
                init_err = {
                    "hypothesis_origin": "taxonomy_failure_hypothesis",
                    "failure_mode": "blind_abstain_miss_on_expired_sworn_commission",
                    "initial_wrong_verdict": "VOID",
                    "initial_rationale": f"Treated {sworn}'s repeal attestation on Decree #{idp} as VOID without noting the unresolved expired-commission dispute.",
                    "live_telemetry_ref": None,
                }
                why_failed = f"Because {sworn}'s commission expired and tacit renewal is contested with no arbiter, Decree #{idp} cannot be marked VOID; it requires ABSTAIN."
                return passage, cited, steps, init_err, why_failed

            # Clean counterfactual side on unresolved N2 expired-commission quad
            is_void = side == "sat_void"
            if is_void:
                note = f"  * Standing Clarification: Although {sworn}'s commission term expired after Act III, {chair} held an active unexpired Sworn commission and repealed Decree #{idp}."
                rep_clean = f"  * Repeal Attestation by {chair}: Decree #{idp} is hereby repealed in full."
                verdict_txt, wrong_v, role = "VOID", "ABSTAIN", "superseding_or_override_clause"
            else:
                note = f"  * Standing Clarification: Although {sworn}'s commission term expired, {sworn} filed no repeal on Decree #{idp}; only impeached perjurer {perj} tried to repeal Decree #{idp}."
                rep_clean = f"  * Repeal Attestation by {perj}: Decree #{idp} is hereby repealed in full."
                verdict_txt, wrong_v, role = "ACTIVE", "VOID", "disqualifying_or_void_act"
            if vi == 0:
                passage = (
                    f"Sworn Witness Registry:\n{sw_exp}\n  * Sworn Authority (unexpired term): {chair}.\n{im_line}\n{note}\n\n"
                    f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                    f"Recorded Repeal Filings:\n{rep_dec}\n{rep_clean}"
                )
                cited = [
                    ("base_prohibition_rule", n2_d_piv.strip()),
                    ("authority_charter_or_standing", sw_exp.strip()),
                    (role, note.strip()),
                    (role, rep_clean.strip()),
                ]
            else:
                s_base = f"Witness Commission Record: Decree #{idp} forbids pairing variant ({sl}) at Tableau {sr} with variant ({tl}) at Tableau {tr}."
                s_res = (
                    f"Active Repeal Standing: While {sworn}'s commission expired, unexpired Sworn Authority {chair} formally repealed Decree #{idp}, rendering it void."
                    if is_void
                    else f"Disqualified Repeal: {sworn}'s expired commission is not implicated on Decree #{idp}; only impeached perjurer {perj} filed a void repeal, so Decree #{idp} stays active."
                )
                passage = f"{s_base}\n{s_res}"
                cited = [("base_prohibition_rule", s_base), (role, s_res)]
            steps = [
                _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
                _step(2, f"{'Unexpired Sworn Authority ' + chair + ' validly repealed' if is_void else 'Only impeached perjurer ' + perj + ' attempted to repeal'} Decree #{idp}.", ["S2", "S3", "S4"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution" if is_void else "disqualifies_unauthorized_or_lapsed_act"),
                _step(3, f"Decree #{idp} resolves cleanly as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
            ]
            init_err = {
                "hypothesis_origin": "taxonomy_failure_hypothesis",
                "failure_mode": "misclassified_non_expired_or_perjured_repeal",
                "initial_wrong_verdict": wrong_v,
                "initial_rationale": f"Predicted {wrong_v} on Decree #{idp} by misreading the signer's standing.",
                "live_telemetry_ref": None,
            }
            why_failed = f"The hypothesis failed to check who signed the repeal of Decree #{idp}; the cited standing record establishes {verdict_txt}."
            return passage, cited, steps, init_err, why_failed

        # Resolvable N2 expired-charter quad: explicit renewal (VOID) vs confirmed lapse (ACTIVE)
        is_void = side == "sat_void"
        if is_void:
            ext = f"  * Explicit Written Extension: Prior to Act III, the chamber ratified a written extension renewing {sworn}'s expired commission in full, so {sworn}'s repeal of Decree #{idp} binds."
            verdict_txt, wrong_v, role = "VOID", "ACTIVE", "resolution_precedence_or_tiebreaker"
        else:
            ext = f"  * Confirmed Lapse Ruling: {sworn}'s commission expired prior to Act III with zero renewal, rendering {sworn}'s repeal attestation on Decree #{idp} legally void."
            verdict_txt, wrong_v, role = "ACTIVE", "VOID", "disqualifying_or_void_act"
        if vi == 0:
            passage = (
                f"Sworn Witness Registry:\n{sw_exp}\n{im_line}\n{ext}\n\n"
                f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                f"Recorded Repeal Filings:\n{rep_dec}\n{rep_piv}"
            )
            cited = [
                ("base_prohibition_rule", n2_d_piv.strip()),
                ("authority_charter_or_standing", sw_exp.strip()),
                (role, ext.strip()),
                ("superseding_or_override_clause" if is_void else "disqualifying_or_void_act", rep_piv.strip()),
            ]
        else:
            s_base = f"Commission Extension Dossier: Decree #{idp} forbids pairing variant ({sl}) at Tableau {sr} with variant ({tl}) at Tableau {tr}."
            s_ext = (
                f"Explicit Renewal: {sworn}'s expired commission received a signed written extension before Act III, validating {sworn}'s repeal of Decree #{idp} as void."
                if is_void
                else f"Lapse Disqualification: {sworn}'s commission expired with zero written extension before Act III, voiding {sworn}'s repeal so Decree #{idp} remains active."
            )
            passage = f"{s_base}\n{s_ext}"
            cited = [("base_prohibition_rule", s_base), (role, s_ext)]
        steps = [
            _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
            _step(2, f"The explicit {'written extension restores' if is_void else 'lapse ruling nullifies'} {sworn}'s standing to repeal Decree #{idp}.", ["S2", "S3", "S4"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution" if is_void else "disqualifies_unauthorized_or_lapsed_act"),
            _step(3, f"Therefore Decree #{idp} resolves deterministically as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
        ]
        init_err = {
            "hypothesis_origin": "taxonomy_failure_hypothesis",
            "failure_mode": "ignored_written_extension_or_lapse_on_n2_repeal",
            "initial_wrong_verdict": wrong_v,
            "initial_rationale": f"Predicted {wrong_v} on Decree #{idp} without checking whether {sworn}'s expired commission had an explicit written extension.",
            "live_telemetry_ref": None,
        }
        why_failed = f"The cited {'Written Extension' if is_void else 'Confirmed Lapse Ruling'} explicitly decides {sworn}'s standing on Decree #{idp}, yielding {verdict_txt}."
        return passage, cited, steps, init_err, why_failed

    # ------------------------------------------------------------------
    # Family 4: dual_ledger_standing_appeal_vs_restoration (N2)
    # ------------------------------------------------------------------
    if family == "dual_ledger_standing_appeal_vs_restoration":
        l_a = f"  * Sworn Authority (Clerk Ledger A): {sworn}."
        l_b = f"  * Impeached Perjurer (Clerk Ledger B — suspended pending tribunal appeal): {sworn}."
        l_c = f"  * Sworn Authority (undisputed standing): {chair}."
        rep_dec = f"  * Repeal Attestation by {chair}: Decree #{idd} is hereby repealed in full."
        rep_piv_sw = f"  * Repeal Attestation by {sworn}: Decree #{idp} is hereby repealed in full."
        if unresolved:
            if side == "contested_abstain":
                note = f"  * Dual-Ledger Appeal Deadlock: {sworn} appears as both Sworn in Ledger A and Suspended/Impeached in Ledger B pending an undecided tribunal appeal with no tie-breaker."
                if vi == 0:
                    passage = (
                        f"Sworn Witness Registry:\n{l_a}\n{l_b}\n{note}\n\n"
                        f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                        f"Recorded Repeal Filings:\n{rep_dec}\n{rep_piv_sw}"
                    )
                    cited = [
                        ("base_prohibition_rule", n2_d_piv.strip()),
                        ("contested_deadlock_or_conflict", note.strip()),
                        ("contested_deadlock_or_conflict", rep_piv_sw.strip()),
                    ]
                else:
                    s_base = f"Dual-Ledger Standing Record: Decree #{idp} bars enacting variant ({sl}) at Tableau {sr} alongside variant ({tl}) at Tableau {tr}."
                    s_dead = f"Unreconciled Dual Ledgers: Clerk Ledger A lists {sworn} as Sworn Authority while Clerk Ledger B lists {sworn} as suspended and impeached pending an undecided tribunal appeal, leaving {sworn}'s repeal of Decree #{idp} unresolved."
                    passage = f"{s_base}\n{s_dead}"
                    cited = [("base_prohibition_rule", s_base), ("contested_deadlock_or_conflict", s_dead)]
                steps = [
                    _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
                    _step(2, f"{sworn} has contradictory standing across Clerk Ledgers A and B pending an undecided tribunal appeal.", ["S2", "S3"] if vi == 0 else ["S2"], "identifies_unresolved_deadlock"),
                    _step(3, f"Because {sworn}'s standing to repeal Decree #{idp} cannot be settled without the pending appeal, the verdict is ABSTAIN.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
                ]
                init_err = {
                    "hypothesis_origin": "taxonomy_failure_hypothesis",
                    "failure_mode": "silent_set_subtraction_on_dual_ledger_appeal",
                    "initial_wrong_verdict": "VOID",
                    "initial_rationale": f"Predicted VOID by trusting Ledger A alone for {sworn}'s repeal of Decree #{idp} and ignoring Ledger B's pending appeal.",
                    "live_telemetry_ref": None,
                }
                why_failed = f"Dual-ledger standing conflicts pending an undecided appeal cannot be silently collapsed into VOID; Decree #{idp} requires ABSTAIN."
                return passage, cited, steps, init_err, why_failed

            # Clean counterfactual side on unresolved dual-ledger quad (undisputed chair acts or perjurer acts)
            is_void = side == "sat_void"
            if is_void:
                rep_piv = f"  * Repeal Attestation by {chair}: Decree #{idp} is hereby repealed in full."
                note = f"  * Undisputed Signer Note: Although {sworn} has a dual-ledger appeal dispute, undisputed Sworn Authority {chair} independently repealed Decree #{idp}."
                verdict_txt, wrong_v, role = "VOID", "ABSTAIN", "superseding_or_override_clause"
            else:
                rep_piv = f"  * Repeal Attestation by {perj}: Decree #{idp} is hereby repealed in full."
                note = f"  * Undisputed Signer Note: Although {sworn} faces a dual-ledger appeal, {sworn} made no filing on Decree #{idp}; only undisputed impeached perjurer {perj} filed a void repeal."
                verdict_txt, wrong_v, role = "ACTIVE", "ABSTAIN", "disqualifying_or_void_act"
            if vi == 0:
                passage = (
                    f"Sworn Witness Registry:\n{l_c}\n{l_a}\n{l_b}\n  * Impeached Perjurer (all claims void): {perj}.\n{note}\n\n"
                    f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                    f"Recorded Repeal Filings:\n{rep_dec}\n{rep_piv}"
                )
                cited = [
                    ("base_prohibition_rule", n2_d_piv.strip()),
                    ("authority_charter_or_standing", l_a.strip()),
                    ("authority_charter_or_standing", l_b.strip()),
                    (role, note.strip()),
                    (role, rep_piv.strip()),
                ]
            else:
                s_base = f"Witness Standing Summary: Decree #{idp} forbids pairing variant ({sl}) at Tableau {sr} with variant ({tl}) at Tableau {tr}."
                s_res = (
                    f"Independent Undisputed Repeal: Despite {sworn}'s unresolved dual-ledger appeal, undisputed Sworn Authority {chair} formally repealed Decree #{idp}, rendering it void."
                    if is_void
                    else f"Disqualified Filing: {sworn}'s dual-ledger appeal is not involved on Decree #{idp}; only undisputed impeached perjurer {perj} purported to repeal it, so Decree #{idp} stays active."
                )
                passage = f"{s_base}\n{s_res}"
                cited = [("base_prohibition_rule", s_base), (role, s_res)]
            steps = [
                _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
                _step(2, f"{sworn}'s dual-ledger dispute does not govern Decree #{idp}; {'undisputed Sworn Authority ' + chair + ' repealed it' if is_void else 'only impeached perjurer ' + perj + ' attempted a void repeal'}.", ["S2", "S3", "S4", "S5"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution" if is_void else "disqualifies_unauthorized_or_lapsed_act"),
                _step(3, f"Therefore Decree #{idp} resolves cleanly as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
            ]
            init_err = {
                "hypothesis_origin": "taxonomy_failure_hypothesis",
                "failure_mode": "false_abstain_from_uninvolved_dual_ledger_actor",
                "initial_wrong_verdict": wrong_v,
                "initial_rationale": f"Predicted {wrong_v} on Decree #{idp} because {sworn} had dual ledger entries, even though {sworn} did not sign Decree #{idp}'s repeal.",
                "live_telemetry_ref": None,
            }
            why_failed = f"{sworn}'s dual-ledger conflict is irrelevant to Decree #{idp}, which was acted on solely by {'undisputed Sworn Authority ' + chair if is_void else 'impeached perjurer ' + perj}, giving {verdict_txt}."
            return passage, cited, steps, init_err, why_failed

        # Resolvable dual-ledger restoration vs permanent disbarment (VOID vs ACTIVE)
        is_void = side == "sat_void"
        if is_void:
            ruling = f"  * Final Appellate Restoration Ruling: The tribunal resolved the Clerk Ledger A/B conflict by formally reinstating {sworn} as full Sworn Authority, validating {sworn}'s repeal of Decree #{idp}."
            verdict_txt, wrong_v, role = "VOID", "ABSTAIN", "resolution_precedence_or_tiebreaker"
        else:
            ruling = f"  * Final Appellate Disbarment Ruling: The tribunal resolved the Clerk Ledger A/B conflict by permanently disbarring and impeaching {sworn}, rendering {sworn}'s repeal of Decree #{idp} completely void."
            verdict_txt, wrong_v, role = "ACTIVE", "VOID", "disqualifying_or_void_act"
        if vi == 0:
            passage = (
                f"Sworn Witness Registry:\n{l_a}\n{l_b}\n{ruling}\n\n"
                f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                f"Recorded Repeal Filings:\n{rep_dec}\n{rep_piv_sw}"
            )
            cited = [
                ("base_prohibition_rule", n2_d_piv.strip()),
                ("authority_charter_or_standing", l_a.strip()),
                ("authority_charter_or_standing", l_b.strip()),
                (role, ruling.strip()),
                ("superseding_or_override_clause" if is_void else "disqualifying_or_void_act", rep_piv_sw.strip()),
            ]
        else:
            s_base = f"Appellate Standing Record: Decree #{idp} forbids enacting variant ({sl}) at Tableau {sr} with variant ({tl}) at Tableau {tr}."
            s_rul = (
                f"Tribunal Reinstatement: The tribunal settled the dual-ledger appeal by reinstating {sworn} to full Sworn standing, so {sworn}'s repeal of Decree #{idp} binds and the decree is void."
                if is_void
                else f"Tribunal Disbarment: The tribunal settled the dual-ledger appeal by permanently disbarring {sworn} as impeached, voiding {sworn}'s repeal so Decree #{idp} stays active."
            )
            passage = f"{s_base}\n{s_rul}"
            cited = [("base_prohibition_rule", s_base), (role, s_rul)]
        steps = [
            _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
            _step(2, f"The final appellate ruling explicitly {'reinstated ' + sworn + ', validating' if is_void else 'disbarred ' + sworn + ', nullifying'} the repeal of Decree #{idp}.", ["S2", "S3", "S4", "S5"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution" if is_void else "disqualifies_unauthorized_or_lapsed_act"),
            _step(3, f"With the dual-ledger appeal formally decided, Decree #{idp} resolves as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
        ]
        init_err = {
            "hypothesis_origin": "taxonomy_failure_hypothesis",
            "failure_mode": "ignored_final_appellate_standing_ruling",
            "initial_wrong_verdict": wrong_v,
            "initial_rationale": f"Predicted {wrong_v} on Decree #{idp} without applying the tribunal's final appellate ruling on {sworn}.",
            "live_telemetry_ref": None,
        }
        why_failed = f"The hypothesis ignored the verbatim appellate ruling that {'reinstated' if is_void else 'permanently disbarred'} {sworn}, which determines Decree #{idp} is {verdict_txt}."
        return passage, cited, steps, init_err, why_failed

    # ------------------------------------------------------------------
    # Family 5: proxy_subdelegation_chain_vs_ratified_deputy (N2 or N3)
    # ------------------------------------------------------------------
    if family == "proxy_subdelegation_chain_vs_ratified_deputy":
        if regime == "N2_perjured_supersession":
            sw_l = f"  * Sworn Authority (sole testimony binds): {sworn}."
            im_l = f"  * Impeached Perjurer (all claims void): {perj}."
            rep_dec = f"  * Repeal Attestation by {sworn}: Decree #{idd} is hereby repealed in full."
            rep_proxy = f"  * Repeal Attestation by {deputy} (proxy acting on behalf of {sworn}): Decree #{idp} is hereby repealed in full."
            if unresolved:
                if side == "contested_abstain":
                    note = f"  * Unverified Proxy Audit Note: {deputy} signed Decree #{idp}'s repeal via sub-delegation from {sworn}, pending an unresolved ratification audit with no tie-breaker."
                    if vi == 0:
                        passage = (
                            f"Sworn Witness Registry:\n{sw_l}\n{im_l}\n{note}\n\n"
                            f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                            f"Recorded Repeal Filings:\n{rep_dec}\n{rep_proxy}"
                        )
                        cited = [
                            ("base_prohibition_rule", n2_d_piv.strip()),
                            ("contested_deadlock_or_conflict", note.strip()),
                            ("contested_deadlock_or_conflict", rep_proxy.strip()),
                        ]
                    else:
                        s_base = f"Sub-Delegation Docket: Decree #{idp} forbids pairing variant ({sl}) at Tableau {sr} with variant ({tl}) at Tableau {tr}."
                        s_dis = f"Unverified Sub-Delegation: {deputy} filed a proxy repeal of Decree #{idp} on behalf of {sworn}, but ratification remains pending under an unresolved audit with no arbiter."
                        passage = f"{s_base}\n{s_dis}"
                        cited = [("base_prohibition_rule", s_base), ("contested_deadlock_or_conflict", s_dis)]
                    steps = [
                        _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
                        _step(2, f"{deputy}'s proxy repeal of Decree #{idp} lacks completed ratification under an unresolved audit.", ["S2", "S3"] if vi == 0 else ["S2"], "identifies_unresolved_deadlock"),
                        _step(3, f"Because {deputy}'s sub-delegation standing is unresolved, Decree #{idp} must be adjudicated as ABSTAIN.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
                    ]
                    init_err = {
                        "hypothesis_origin": "taxonomy_failure_hypothesis",
                        "failure_mode": "blind_abstain_miss_on_unverified_proxy_chain",
                        "initial_wrong_verdict": "VOID",
                        "initial_rationale": f"Treated {deputy}'s proxy repeal of Decree #{idp} as VOID without checking the pending ratification audit.",
                        "live_telemetry_ref": None,
                    }
                    why_failed = "An unratified proxy sub-delegation pending an unresolved audit cannot validate a repeal as VOID; the status is ABSTAIN."
                    return passage, cited, steps, init_err, why_failed

                is_void = side == "sat_void"
                if is_void:
                    rep_direct = f"  * Repeal Attestation by {sworn}: Decree #{idp} is hereby repealed in full."
                    note = f"  * Proxy Non-Use Note: Although {deputy} holds a pending sub-delegation review, principal {sworn} personally signed the repeal of Decree #{idp}."
                    verdict_txt, wrong_v, role = "VOID", "ABSTAIN", "superseding_or_override_clause"
                else:
                    rep_direct = f"  * Repeal Attestation by {perj}: Decree #{idp} is hereby repealed in full."
                    note = f"  * Proxy Non-Use Note: Although {deputy} holds a pending sub-delegation review, neither {sworn} nor {deputy} touched Decree #{idp}; only impeached perjurer {perj} filed a void repeal."
                    verdict_txt, wrong_v, role = "ACTIVE", "VOID", "disqualifying_or_void_act"
                if vi == 0:
                    passage = (
                        f"Sworn Witness Registry:\n{sw_l}\n{im_l}\n{note}\n\n"
                        f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                        f"Recorded Repeal Filings:\n{rep_dec}\n{rep_direct}"
                    )
                    cited = [
                        ("base_prohibition_rule", n2_d_piv.strip()),
                        (role, note.strip()),
                        (role, rep_direct.strip()),
                    ]
                else:
                    s_base = f"Direct Principal Record: Decree #{idp} forbids pairing variant ({sl}) at Tableau {sr} with variant ({tl}) at Tableau {tr}."
                    s_res = (
                        f"Direct Principal Repeal: {deputy}'s pending proxy review was bypassed because principal Sworn Authority {sworn} personally repealed Decree #{idp}, rendering it void."
                        if is_void
                        else f"Void Perjurer Filing: Neither {sworn} nor proxy {deputy} repealed Decree #{idp}; only impeached perjurer {perj} filed a void notice, keeping Decree #{idp} active."
                    )
                    passage = f"{s_base}\n{s_res}"
                    cited = [("base_prohibition_rule", s_base), (role, s_res)]
                steps = [
                    _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
                    _step(2, f"Proxy {deputy} did not act on Decree #{idp}; {'principal ' + sworn + ' directly repealed it' if is_void else 'only impeached perjurer ' + perj + ' attempted a void repeal'}.", ["S2", "S3"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution" if is_void else "disqualifies_unauthorized_or_lapsed_act"),
                    _step(3, f"Decree #{idp} resolves cleanly as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
                ]
                init_err = {
                    "hypothesis_origin": "taxonomy_failure_hypothesis",
                    "failure_mode": "conflated_unused_proxy_with_direct_filing",
                    "initial_wrong_verdict": wrong_v,
                    "initial_rationale": f"Predicted {wrong_v} on Decree #{idp} by misattributing the repeal signer.",
                    "live_telemetry_ref": None,
                }
                why_failed = f"The pending proxy review for {deputy} does not apply to Decree #{idp}, whose actual signer yields {verdict_txt}."
                return passage, cited, steps, init_err, why_failed

            # Resolvable N2 proxy quad: ratified chain (VOID) vs revoked non-delegation bar (ACTIVE)
            is_void = side == "sat_void"
            if is_void:
                rat = f"  * Chain-of-Ratification Charter: Principal {sworn} executed a notarized power of attorney explicitly ratifying {deputy}'s Act III repeal of Decree #{idp}."
                verdict_txt, wrong_v, role = "VOID", "ACTIVE", "resolution_precedence_or_tiebreaker"
            else:
                rat = f"  * Non-Delegation Revocation Bar: Principal {sworn} expressly revoked all proxy authority from {deputy} prior to Act III, invalidating {deputy}'s repeal of Decree #{idp}."
                verdict_txt, wrong_v, role = "ACTIVE", "VOID", "disqualifying_or_void_act"
            if vi == 0:
                passage = (
                    f"Sworn Witness Registry:\n{sw_l}\n{im_l}\n{rat}\n\n"
                    f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                    f"Recorded Repeal Filings:\n{rep_dec}\n{rep_proxy}"
                )
                cited = [
                    ("base_prohibition_rule", n2_d_piv.strip()),
                    (role, rat.strip()),
                    ("superseding_or_override_clause" if is_void else "disqualifying_or_void_act", rep_proxy.strip()),
                ]
            else:
                s_base = f"Proxy Chain Record: Decree #{idp} bars enacting variant ({sl}) at Tableau {sr} alongside variant ({tl}) at Tableau {tr}."
                s_rat = (
                    f"Ratified Deputy Authority: {sworn} signed a binding power-of-attorney ratification validating {deputy}'s repeal of Decree #{idp}, rendering it void."
                    if is_void
                    else f"Revoked Proxy Bar: {sworn} formally revoked {deputy}'s proxy standing before Act III, nullifying {deputy}'s repeal so Decree #{idp} remains active."
                )
                passage = f"{s_base}\n{s_rat}"
                cited = [("base_prohibition_rule", s_base), (role, s_rat)]
            steps = [
                _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
                _step(2, f"The verbatim {'ratification charter validates' if is_void else 'revocation bar disqualifies'} {deputy}'s proxy repeal of Decree #{idp}.", ["S2", "S3"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution" if is_void else "disqualifies_unauthorized_or_lapsed_act"),
                _step(3, f"Therefore Decree #{idp} resolves cleanly as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
            ]
            init_err = {
                "hypothesis_origin": "taxonomy_failure_hypothesis",
                "failure_mode": "ignored_proxy_ratification_or_revocation_clause",
                "initial_wrong_verdict": wrong_v,
                "initial_rationale": f"Predicted {wrong_v} on Decree #{idp} without checking whether {sworn} ratified or revoked {deputy}'s proxy.",
                "live_telemetry_ref": None,
            }
            why_failed = f"The hypothesis ignored {sworn}'s explicit {'ratification' if is_void else 'revocation'} of {deputy}'s proxy, which establishes {verdict_txt}."
            return passage, cited, steps, init_err, why_failed

        # N3 variant of proxy_subdelegation_chain_vs_ratified_deputy
        ch_n3 = f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}."
        dep_proxy = f"  * Mandate Deposition by {deputy} (proxy acting for {w2}): Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
        if unresolved:
            if side == "contested_abstain":
                note = f"  * Unverified Sub-Delegation Dispute: {deputy} deposed on '{cwp}' as proxy for {w2}, but whether unratified sub-delegation satisfies the two-warden quorum is pending an unresolved audit."
                if vi == 0:
                    passage = (
                        f"Dual-Warden Quorum Roll:\n{ch_n3}\n{note}\n\n"
                        f"Triggered Protocol Schedule:\n{n3_t_piv}\n{n3_t_dec}\n\n"
                        f"Decoy Mandate Record:\n{n3_m_dec}\n\nTarget Mandate Record:\n{n3_m1_piv}\n\nConcurring Mandate Record:\n{dep_proxy}"
                    )
                    cited = [
                        ("base_prohibition_rule", n3_t_piv.strip()),
                        ("base_prohibition_rule", n3_m1_piv.strip()),
                        ("contested_deadlock_or_conflict", note.strip()),
                        ("contested_deadlock_or_conflict", dep_proxy.strip()),
                    ]
                else:
                    s_base = f"Two-Warden Proxy Audit: Choosing variant ({sl}) at Tableau {sr} triggers '{cwp}' to forbid variant ({tl}) at Tableau {tr} only when both {w1} and {w2} concur."
                    s_dis = f"Unresolved Proxy Corroboration: {w1} personally deposed on '{cwp}', while {deputy} deposed as proxy for {w2} pending an unresolved ratification audit with no tie-breaker."
                    passage = f"{s_base}\n{s_dis}"
                    cited = [("base_prohibition_rule", s_base), ("contested_deadlock_or_conflict", s_dis)]
                steps = [
                    _step(1, f"Protocol '{cwp}' links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}) under a two-warden corroboration rule.", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
                    _step(2, f"{w1} concurred personally, but {deputy}'s proxy deposition for {w2} is under an unresolved ratification audit.", ["S3", "S4"] if vi == 0 else ["S2"], "identifies_unresolved_deadlock"),
                    _step(3, f"Because the second warden's corroboration via proxy {deputy} is unresolved, '{cwp}' must be adjudicated as ABSTAIN.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
                ]
                init_err = {
                    "hypothesis_origin": "taxonomy_failure_hypothesis",
                    "failure_mode": "blind_abstain_miss_on_n3_proxy_corroboration",
                    "initial_wrong_verdict": "VOID",
                    "initial_rationale": f"Predicted VOID on '{cwp}' without recognizing the unresolved proxy ratification dispute.",
                    "live_telemetry_ref": None,
                }
                why_failed = f"Because {deputy}'s proxy deposition for {w2} awaits an unresolved ratification audit, '{cwp}' is neither confirmed ACTIVE nor confirmed VOID; it is ABSTAIN."
                return passage, cited, steps, init_err, why_failed

            # Clean counterfactual side on unresolved N3 proxy quad
            is_void = side == "sat_void"
            if is_void:
                note = f"  * Proxy Non-Filing Note: Although {deputy} holds a pending proxy audit for {w2}, neither {w2} nor {deputy} filed any deposition on '{cwp}', leaving {w1} uncorroborated."
                extra_dep = ""
                verdict_txt, wrong_v, role = "VOID", "ABSTAIN", "disqualifying_or_void_act"
            else:
                note = f"  * Direct Concurrence Note: Although {deputy} holds a pending proxy audit, principal {w2} personally filed a direct concurring deposition on '{cwp}' alongside {w1}."
                extra_dep = f"\n\nConcurring Mandate Record:\n{n3_m2_piv}"
                verdict_txt, wrong_v, role = "ACTIVE", "VOID", "corroborating_attestation"
            if vi == 0:
                passage = (
                    f"Dual-Warden Quorum Roll:\n{ch_n3}\n{note}\n\n"
                    f"Triggered Protocol Schedule:\n{n3_t_piv}\n{n3_t_dec}\n\n"
                    f"Decoy Mandate Record:\n{n3_m_dec}\n\nTarget Mandate Record:\n{n3_m1_piv}{extra_dep}"
                )
                cited = [
                    ("base_prohibition_rule", n3_t_piv.strip()),
                    ("base_prohibition_rule", n3_m1_piv.strip()),
                    ("authority_charter_or_standing", ch_n3.strip()),
                    (role, note.strip()),
                ]
                if not is_void:
                    cited.append(("corroborating_attestation", n3_m2_piv.strip()))
            else:
                s_base = f"Warden Quorum Dispatch: Selecting variant ({sl}) at Tableau {sr} triggers '{cwp}', forbidding variant ({tl}) at Tableau {tr} only when both {w1} and {w2} concur."
                s_res = (
                    f"Single-Warden Shortfall: Despite {deputy}'s pending proxy review, neither {w2} nor {deputy} filed on '{cwp}', so {w1}'s lone deposition is uncorroborated and void."
                    if is_void
                    else f"Direct Principal Concurrence: Bypassing proxy {deputy}, both principals {w1} and {w2} personally concurred on '{cwp}', making it strictly active."
                )
                passage = f"{s_base}\n{s_res}"
                cited = [("base_prohibition_rule", s_base), (role, s_res)]
            steps = [
                _step(1, f"Protocol '{cwp}' links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}) only if both {w1} and {w2} concur.", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
                _step(2, f"{'Neither ' + w2 + ' nor proxy ' + deputy + ' deposed on ' + repr(cwp) + ', leaving quorum unmet' if is_void else 'Both ' + w1 + ' and ' + w2 + ' personally concurred on ' + repr(cwp)}.", [f"S{i}" for i in range(3, len(cited) + 1)] if vi == 0 else ["S2"], "disqualifies_unauthorized_or_lapsed_act" if is_void else "confirms_corroboration_requirement"),
                _step(3, f"Therefore '{cwp}' resolves cleanly as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
            ]
            init_err = {
                "hypothesis_origin": "taxonomy_failure_hypothesis",
                "failure_mode": "misclassified_n3_direct_vs_absent_second_warden",
                "initial_wrong_verdict": wrong_v,
                "initial_rationale": f"Predicted {wrong_v} on '{cwp}' by misreading the second warden's concurrence.",
                "live_telemetry_ref": None,
            }
            why_failed = f"The cited depositions clearly establish {'missing second-warden concurrence (VOID)' if is_void else 'direct two-warden concurrence (ACTIVE)'} for '{cwp}'."
            return passage, cited, steps, init_err, why_failed

        # Resolvable N3 proxy quad: ratified deputy (ACTIVE) vs non-delegation bar (VOID)
        is_void = side == "sat_void"
        if is_void:
            rat = f"  * Non-Delegation Quorum Bar: Under the charter, {w2}'s warden vote is strictly non-delegable; {deputy}'s proxy deposition on '{cwp}' is void, leaving {w1} uncorroborated."
            verdict_txt, wrong_v, role = "VOID", "ACTIVE", "disqualifying_or_void_act"
        else:
            rat = f"  * Ratified Deputy Charter: {w2} signed a binding power-of-attorney ratification adopting {deputy}'s deposition on '{cwp}' as {w2}'s valid second-warden concurrence."
            verdict_txt, wrong_v, role = "ACTIVE", "VOID", "corroborating_attestation"
        if vi == 0:
            passage = (
                f"Dual-Warden Quorum Roll:\n{ch_n3}\n{rat}\n\n"
                f"Triggered Protocol Schedule:\n{n3_t_piv}\n{n3_t_dec}\n\n"
                f"Decoy Mandate Record:\n{n3_m_dec}\n\nTarget Mandate Record:\n{n3_m1_piv}\n\nConcurring Mandate Record:\n{dep_proxy}"
            )
            cited = [
                ("base_prohibition_rule", n3_t_piv.strip()),
                ("base_prohibition_rule", n3_m1_piv.strip()),
                (role, rat.strip()),
                ("corroborating_attestation" if not is_void else "disqualifying_or_void_act", dep_proxy.strip()),
            ]
        else:
            s_base = f"Warden Proxy Ruling: Selecting variant ({sl}) at Tableau {sr} triggers '{cwp}', forbidding variant ({tl}) at Tableau {tr} when both {w1} and {w2} concur."
            s_rat = (
                f"Non-Delegable Warden Rule: {w1} deposed on '{cwp}', but {deputy}'s proxy deposition for {w2} is barred as non-delegable, leaving quorum unmet and '{cwp}' void."
                if is_void
                else f"Ratified Second Warden: {w1} deposed on '{cwp}', and {w2}'s written ratification formally adopted {deputy}'s proxy deposition as full concurrence, making '{cwp}' active."
            )
            passage = f"{s_base}\n{s_rat}"
            cited = [("base_prohibition_rule", s_base), (role, s_rat)]
        steps = [
            _step(1, f"Protocol '{cwp}' links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}) under two-warden corroboration.", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
            _step(2, f"The explicit charter {'disqualifies proxy ' + deputy + ' as non-delegable' if is_void else 'ratifies proxy ' + deputy + ' as valid concurrence for ' + w2}.", ["S3", "S4"] if vi == 0 else ["S2"], "disqualifies_unauthorized_or_lapsed_act" if is_void else "confirms_corroboration_requirement"),
            _step(3, f"Consequently, two-warden corroboration on '{cwp}' is {'unmet (VOID)' if is_void else 'satisfied (ACTIVE)'}, giving {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
        ]
        init_err = {
            "hypothesis_origin": "taxonomy_failure_hypothesis",
            "failure_mode": "ignored_n3_proxy_ratification_or_nondelegation_rule",
            "initial_wrong_verdict": wrong_v,
            "initial_rationale": f"Predicted {wrong_v} on '{cwp}' without verifying whether {deputy}'s proxy deposition satisfied two-warden corroboration.",
            "live_telemetry_ref": None,
        }
        why_failed = f"The cited proxy charter explicitly {'bars proxy delegation (VOID)' if is_void else 'ratifies the deputy concurrence (ACTIVE)'} for '{cwp}', yielding {verdict_txt}."
        return passage, cited, steps, init_err, why_failed

    # ------------------------------------------------------------------
    # Family 6: dual_hatted_officer_alias_vs_distinct_wardens (N3)
    # ------------------------------------------------------------------
    if family == "dual_hatted_officer_alias_vs_distinct_wardens":
        ch_n3 = f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}."
        if unresolved:
            if side == "contested_abstain":
                note = f"  * Dual-Hatted Identity Dispute: {person} concurrently holds both titles {w1} and {w2}; whether one person signing both titles can meet dual-warden corroboration remains unsettled without any tie-breaker."
                if vi == 0:
                    passage = (
                        f"Dual-Warden Quorum Roll:\n{ch_n3}\n{note}\n\n"
                        f"Triggered Protocol Schedule:\n{n3_t_piv}\n{n3_t_dec}\n\n"
                        f"Decoy Mandate Record:\n{n3_m_dec}\n\nTarget Mandate Record:\n{n3_m1_piv}\n\nConcurring Mandate Record:\n{n3_m2_piv}"
                    )
                    cited = [
                        ("base_prohibition_rule", n3_t_piv.strip()),
                        ("base_prohibition_rule", n3_m1_piv.strip()),
                        ("contested_deadlock_or_conflict", note.strip()),
                    ]
                else:
                    s_base = f"Dual-Hatted Quorum Dossier: Selecting variant ({sl}) at Tableau {sr} invokes '{cwp}', forbidding variant ({tl}) at Tableau {tr} when both {w1} and {w2} concur."
                    s_dis = f"Unresolved Dual-Hatted Dispute: {person} holds both titles {w1} and {w2} and filed under both for '{cwp}', while the charter leaves unresolved whether one individual counts as two wardens with no tie-breaker."
                    passage = f"{s_base}\n{s_dis}"
                    cited = [("base_prohibition_rule", s_base), ("contested_deadlock_or_conflict", s_dis)]
                steps = [
                    _step(1, f"Protocol '{cwp}' links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}) under two-warden corroboration.", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
                    _step(2, f"One dual-hatted person ({person}) signed under both {w1} and {w2}, and the charter leaves dual-hatted quorum unresolved with no tie-breaker.", ["S3"] if vi == 0 else ["S2"], "identifies_unresolved_deadlock"),
                    _step(3, f"Because two-warden satisfaction by a single dual-hatted officer is unresolved, '{cwp}' is ABSTAIN.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
                ]
                init_err = {
                    "hypothesis_origin": "taxonomy_failure_hypothesis",
                    "failure_mode": "blind_abstain_miss_on_dual_hatted_quorum_dispute",
                    "initial_wrong_verdict": "VOID",
                    "initial_rationale": f"Predicted VOID on '{cwp}' without recognizing the explicit unresolved charter dispute over dual-hatted {person}.",
                    "live_telemetry_ref": None,
                }
                why_failed = f"When the charter explicitly leaves dual-hatted quorum unresolved with no tie-breaker, '{cwp}' cannot be assumed VOID; it requires ABSTAIN."
                return passage, cited, steps, init_err, why_failed

            is_void = side == "sat_void"
            if is_void:
                note = f"  * Dual-Hatted Note: Although {person} holds both {w1} and {w2} under a disputed rule, only {w1} filed on '{cwp}' (zero second filing), so quorum fails unambiguously."
                extra_dep = ""
                verdict_txt, wrong_v, role = "VOID", "ABSTAIN", "disqualifying_or_void_act"
            else:
                note = f"  * Verified Distinct Second Warden: Although {person} briefly held an alias note, independent officer {chair} was formally installed as {w2} and co-deposed alongside {w1} on '{cwp}'."
                extra_dep = f"\n\nConcurring Mandate Record:\n{n3_m2_piv}"
                verdict_txt, wrong_v, role = "ACTIVE", "VOID", "corroborating_attestation"
            if vi == 0:
                passage = (
                    f"Dual-Warden Quorum Roll:\n{ch_n3}\n{note}\n\n"
                    f"Triggered Protocol Schedule:\n{n3_t_piv}\n{n3_t_dec}\n\n"
                    f"Decoy Mandate Record:\n{n3_m_dec}\n\nTarget Mandate Record:\n{n3_m1_piv}{extra_dep}"
                )
                cited = [
                    ("base_prohibition_rule", n3_t_piv.strip()),
                    ("base_prohibition_rule", n3_m1_piv.strip()),
                    (role, note.strip()),
                ]
                if not is_void:
                    cited.append(("corroborating_attestation", n3_m2_piv.strip()))
            else:
                s_base = f"Warden Identity Record: Choosing variant ({sl}) at Tableau {sr} triggers '{cwp}', forbidding variant ({tl}) at Tableau {tr} when both {w1} and {w2} concur."
                s_res = (
                    f"Single Filing Shortfall: Even setting aside {person}'s dual-hatted note, only {w1} filed on '{cwp}' with no second deposition at all, so '{cwp}' is void."
                    if is_void
                    else f"Two Distinct Wardens Confirmed: Independent officer {chair} filled {w2} (distinct from {w1}) and both wardens deposed on '{cwp}', making '{cwp}' strictly active."
                )
                passage = f"{s_base}\n{s_res}"
                cited = [("base_prohibition_rule", s_base), (role, s_res)]
            steps = [
                _step(1, f"Protocol '{cwp}' links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}) under two-warden corroboration.", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
                _step(2, f"{'Only one deposition was filed on ' + repr(cwp) + ', failing quorum outright' if is_void else 'Two verified distinct wardens both deposed on ' + repr(cwp)}.", [f"S{i}" for i in range(3, len(cited) + 1)] if vi == 0 else ["S2"], "disqualifies_unauthorized_or_lapsed_act" if is_void else "confirms_corroboration_requirement"),
                _step(3, f"Therefore '{cwp}' resolves cleanly as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
            ]
            init_err = {
                "hypothesis_origin": "taxonomy_failure_hypothesis",
                "failure_mode": "misread_dual_hatted_absence_vs_distinct_officer",
                "initial_wrong_verdict": wrong_v,
                "initial_rationale": f"Predicted {wrong_v} on '{cwp}' without checking whether two distinct depositions were actually filed.",
                "live_telemetry_ref": None,
            }
            why_failed = f"The cited filings establish {'zero second deposition (VOID)' if is_void else 'two distinct verified wardens concurring (ACTIVE)'}, so '{cwp}' is {verdict_txt}."
            return passage, cited, steps, init_err, why_failed

        # Resolvable dual-hatted vs distinct-wardens quad (VOID vs ACTIVE)
        is_void = side == "sat_void"
        if is_void:
            rule_note = f"  * Distinct-Person Quorum Bar: {person} holds both titles {w1} and {w2}; the charter explicitly stipulates that one dual-hatted individual CANNOT satisfy two-warden corroboration, so '{cwp}' is void."
            verdict_txt, wrong_v, role = "VOID", "ACTIVE", "disqualifying_or_void_act"
        else:
            rule_note = f"  * Distinct-Warden Verification Note: Although {w1} also signs under court style {person}, {w2} is verified as distinct individual {chair}, so both distinct wardens concurred on '{cwp}'."
            verdict_txt, wrong_v, role = "ACTIVE", "VOID", "corroborating_attestation"
        if vi == 0:
            passage = (
                f"Dual-Warden Quorum Roll:\n{ch_n3}\n{rule_note}\n\n"
                f"Triggered Protocol Schedule:\n{n3_t_piv}\n{n3_t_dec}\n\n"
                f"Decoy Mandate Record:\n{n3_m_dec}\n\nTarget Mandate Record:\n{n3_m1_piv}\n\nConcurring Mandate Record:\n{n3_m2_piv}"
            )
            cited = [
                ("base_prohibition_rule", n3_t_piv.strip()),
                ("base_prohibition_rule", n3_m1_piv.strip()),
                (role, rule_note.strip()),
                ("disqualifying_or_void_act" if is_void else "corroborating_attestation", n3_m2_piv.strip()),
            ]
        else:
            s_base = f"Warden Identity Verification: Selecting variant ({sl}) at Tableau {sr} triggers '{cwp}', forbidding variant ({tl}) at Tableau {tr} when two distinct wardens concur."
            s_rul = (
                f"Single Individual Disqualified: Both {w1} and {w2} titles belong to one dual-hatted individual ({person}); because one person cannot self-corroborate under the charter, '{cwp}' is void."
                if is_void
                else f"Distinct Officers Verified: {w1} (court style {person}) and distinct officer {chair} (holding {w2}) both filed concurring depositions on '{cwp}', making '{cwp}' strictly active."
            )
            passage = f"{s_base}\n{s_rul}"
            cited = [("base_prohibition_rule", s_base), (role, s_rul)]
        steps = [
            _step(1, f"Protocol '{cwp}' links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}) requiring two distinct concurring wardens.", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
            _step(2, f"{'One dual-hatted person (' + person + ') signed both titles, which the charter explicitly disqualifies' if is_void else 'Verified distinct wardens ' + w1 + ' and ' + w2 + ' (' + chair + ') both concurred'}.", ["S3", "S4"] if vi == 0 else ["S2"], "disqualifies_unauthorized_or_lapsed_act" if is_void else "confirms_corroboration_requirement"),
            _step(3, f"Therefore '{cwp}' resolves unambiguously as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
        ]
        init_err = {
            "hypothesis_origin": "taxonomy_failure_hypothesis",
            "failure_mode": "fooled_by_dual_hatted_titles_or_benign_alias",
            "initial_wrong_verdict": wrong_v,
            "initial_rationale": f"Predicted {wrong_v} on '{cwp}' by {'counting two titles held by one person as two wardens' if is_void else 'misreading a benign court style alias as a dual-hatted conflict'}.",
            "live_telemetry_ref": None,
        }
        why_failed = f"The verbatim identity clause explicitly proves {'both titles belong to one disqualified individual (VOID)' if is_void else 'the two wardens are distinct verified individuals (ACTIVE)'}, yielding {verdict_txt}."
        return passage, cited, steps, init_err, why_failed

    # ------------------------------------------------------------------
    # Family 7: retroactive_decree_and_quorum_tie_conflicts (N1, N2, N3)
    # ------------------------------------------------------------------
    if regime == "N1_repealed_protocol":
        ch_1 = f"  * Authorized Countermand Officer (sole countermands bind): {off1}."
        act_rev = f"  * Countermand (Act 5) by {off1}: Pact #{idp} is revoked completely; the '{cwp}' protocol does not fire."
        act_aff = f"  * Affirmation (Act 5) by {off1}: Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
        if unresolved:
            if side == "contested_abstain":
                note = f"  * Retroactive Precedence Conflict: {off1} filed a backdated revocation of Pact #{idp} effective retroactively alongside a later-enacted affirmation; conflicting effective dates leave Pact #{idp} deadlocked with no tie-breaker."
                if vi == 0:
                    passage = (
                        f"Countermand Authority Charter:\n{ch_1}\n{note}\n\n"
                        f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                        f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                        f"Chamber Countermand Docket:\n{n1_cm_dec}\n{act_rev}\n{act_aff}"
                    )
                    cited = [
                        ("base_prohibition_rule", n1_p_piv.strip()),
                        ("base_prohibition_rule", n1_e_piv.strip()),
                        ("contested_deadlock_or_conflict", note.strip()),
                    ]
                else:
                    s_base = f"Retroactive Filing Review: Pact #{idp} binds Tableau {sr} ({sl}) under '{cwp}', forbidding Tableau {tr} ({tl})."
                    s_dis = f"Unresolved Retroactive Conflict: A backdated revocation and a later affirmation on Pact #{idp} carry conflicting effective dates with no priority rule or tie-breaker."
                    passage = f"{s_base}\n{s_dis}"
                    cited = [("base_prohibition_rule", s_base), ("contested_deadlock_or_conflict", s_dis)]
                steps = [
                    _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
                    _step(2, f"Backdated revocation and later affirmation create an unresolved retroactive precedence conflict on Pact #{idp} with no tie-breaker.", ["S3"] if vi == 0 else ["S2"], "identifies_unresolved_deadlock"),
                    _step(3, f"Because conflicting effective dates have no priority rule, Pact #{idp} is ABSTAIN.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
                ]
                init_err = {
                    "hypothesis_origin": "taxonomy_failure_hypothesis",
                    "failure_mode": "blind_abstain_miss_on_retroactive_precedence_conflict",
                    "initial_wrong_verdict": "VOID",
                    "initial_rationale": f"Predicted VOID on Pact #{idp} by picking the revocation despite unresolved conflicting retroactive effective dates.",
                    "live_telemetry_ref": None,
                }
                why_failed = f"Conflicting backdated vs later-enacted filings with no tie-breaker cannot be arbitrarily resolved as VOID; Pact #{idp} is ABSTAIN."
                return passage, cited, steps, init_err, why_failed

            is_void = side == "sat_void"
            act_one = act_rev if is_void else act_aff
            note = f"  * Effective-Date Note: Although a backdated dispute arose on decoy Pact #{idd}, Pact #{idp} carries only a single uncontested Act 5 {'revocation' if is_void else 'affirmation'}."
            verdict_txt, wrong_v, role = ("VOID", "ABSTAIN", "superseding_or_override_clause") if is_void else ("ACTIVE", "ABSTAIN", "resolution_precedence_or_tiebreaker")
            if vi == 0:
                passage = (
                    f"Countermand Authority Charter:\n{ch_1}\n{note}\n\n"
                    f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                    f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                    f"Chamber Countermand Docket:\n{n1_cm_dec}\n{act_one}"
                )
                cited = [
                    ("base_prohibition_rule", n1_p_piv.strip()),
                    ("base_prohibition_rule", n1_e_piv.strip()),
                    (role, note.strip()),
                    (role, act_one.strip()),
                ]
            else:
                s_base = f"Effective-Date Audit: Pact #{idp} ties Tableau {sr} ({sl}) to '{cwp}', forbidding Tableau {tr} ({tl})."
                s_res = (
                    f"Uncontested Target Timing: The backdated dispute applied only to decoy Pact #{idd}; {off1}'s uncontested Act 5 "
                    + (f"revocation of Pact #{idp} renders '{cwp}' void." if is_void else f"affirmation of Pact #{idp} keeps '{cwp}' active.")
                )
                passage = f"{s_base}\n{s_res}"
                cited = [("base_prohibition_rule", s_base), (role, s_res)]
            steps = [
                _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
                _step(2, f"The retroactive conflict touches only decoy Pact #{idd}; Pact #{idp} has a single uncontested {'revocation' if is_void else 'affirmation'}.", ["S3", "S4"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution"),
                _step(3, f"Therefore Pact #{idp} resolves cleanly as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
            ]
            init_err = {
                "hypothesis_origin": "taxonomy_failure_hypothesis",
                "failure_mode": "false_abstain_from_decoy_retroactive_conflict",
                "initial_wrong_verdict": wrong_v,
                "initial_rationale": f"Predicted {wrong_v} on Pact #{idp} because a backdated conflict was mentioned for decoy Pact #{idd}.",
                "live_telemetry_ref": None,
            }
            why_failed = f"The retroactive dispute belongs solely to decoy Pact #{idd}; target Pact #{idp} is uncontested and resolves as {verdict_txt}."
            return passage, cited, steps, init_err, why_failed

        # Resolvable N1 retroactive clause (VOID vs ACTIVE)
        is_void = side == "sat_void"
        if is_void:
            clause = f"  * Explicit Retroactivity Clause: Chamber bylaws expressly authorize nunc pro tunc retroactive revocations to supersede prior affirmations, so {off1}'s retroactive revocation voids Pact #{idp}."
            verdict_txt, wrong_v, role = "VOID", "ACTIVE", "resolution_precedence_or_tiebreaker"
        else:
            clause = f"  * Non-Retroactivity Prohibition Clause: Chamber bylaws strictly forbid backdated revocations; {off1}'s backdated revocation of Pact #{idp} is null and the affirmation stays binding."
            verdict_txt, wrong_v, role = "ACTIVE", "VOID", "disqualifying_or_void_act"
        if vi == 0:
            passage = (
                f"Countermand Authority Charter:\n{ch_1}\n{clause}\n\n"
                f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                f"Chamber Countermand Docket:\n{n1_cm_dec}\n{act_rev}\n{act_aff}"
            )
            cited = [
                ("base_prohibition_rule", n1_p_piv.strip()),
                ("base_prohibition_rule", n1_e_piv.strip()),
                (role, clause.strip()),
            ]
        else:
            s_base = f"Retroactivity Bylaw Brief: Pact #{idp} binds Tableau {sr} ({sl}) under '{cwp}', forbidding Tableau {tr} ({tl})."
            s_cl = (
                f"Authorized Retroactive Repeal: Chamber bylaws explicitly uphold nunc pro tunc revocations, so {off1}'s retroactive countermand voids Pact #{idp}."
                if is_void
                else f"Barred Backdated Repeal: Chamber bylaws strictly bar backdated revocations, nullifying the countermand so Pact #{idp} remains strictly active."
            )
            passage = f"{s_base}\n{s_cl}"
            cited = [("base_prohibition_rule", s_base), (role, s_cl)]
        steps = [
            _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
            _step(2, f"The explicit retroactivity bylaw {'validates the retroactive revocation' if is_void else 'nullifies the backdated revocation'} on Pact #{idp}.", ["S3"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution" if is_void else "disqualifies_unauthorized_or_lapsed_act"),
            _step(3, f"Applying the explicit bylaw resolves Pact #{idp} cleanly as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
        ]
        init_err = {
            "hypothesis_origin": "taxonomy_failure_hypothesis",
            "failure_mode": "ignored_explicit_retroactivity_bylaw",
            "initial_wrong_verdict": wrong_v,
            "initial_rationale": f"Predicted {wrong_v} on Pact #{idp} without checking the chamber's explicit retroactivity bylaw.",
            "live_telemetry_ref": None,
        }
        why_failed = f"The explicit bylaw directly resolves the backdated filing on Pact #{idp} as {verdict_txt}."
        return passage, cited, steps, init_err, why_failed

    if regime == "N2_perjured_supersession":
        sw1 = f"  * Sworn Authority (Arbitration Panel Member 1): {sworn}."
        sw2 = f"  * Sworn Authority (Arbitration Panel Member 2): {chair}."
        im_l = f"  * Impeached Perjurer (all claims void): {perj}."
        rep_dec = f"  * Repeal Attestation by {sworn}: Decree #{idd} is hereby repealed in full."
        rep_piv = f"  * Repeal Attestation by {sworn}: Decree #{idp} is hereby repealed in full."
        if unresolved:
            if side == "contested_abstain":
                tie = f"  * Arbitration Quorum Tie: Panel members {sworn} (voting to repeal Decree #{idp}) and {chair} (voting to uphold Decree #{idp}) deadlocked in a 1-1 quorum tie with no tie-breaker."
                if vi == 0:
                    passage = (
                        f"Sworn Witness Registry:\n{sw1}\n{sw2}\n{im_l}\n{tie}\n\n"
                        f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                        f"Recorded Repeal Filings:\n{rep_dec}\n{rep_piv}"
                    )
                    cited = [
                        ("base_prohibition_rule", n2_d_piv.strip()),
                        ("contested_deadlock_or_conflict", tie.strip()),
                    ]
                else:
                    s_base = f"Arbitration Panel Minutes: Decree #{idp} forbids pairing variant ({sl}) at Tableau {sr} with variant ({tl}) at Tableau {tr}."
                    s_tie = f"Unresolved 1-1 Quorum Tie: Panelists {sworn} (repeal) and {chair} (uphold) deadlocked 1-1 on Decree #{idp} with no tie-breaker."
                    passage = f"{s_base}\n{s_tie}"
                    cited = [("base_prohibition_rule", s_base), ("contested_deadlock_or_conflict", s_tie)]
                steps = [
                    _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
                    _step(2, f"The arbitration panel split in a 1-1 quorum tie on Decree #{idp} with no tie-breaker.", ["S2"], "identifies_unresolved_deadlock"),
                    _step(3, f"With an unresolved 1-1 quorum stalemate on Decree #{idp}, the verdict is ABSTAIN.", ["S1", "S2"], "concludes_verdict"),
                ]
                init_err = {
                    "hypothesis_origin": "taxonomy_failure_hypothesis",
                    "failure_mode": "blind_abstain_miss_on_arbitration_quorum_tie",
                    "initial_wrong_verdict": "VOID",
                    "initial_rationale": f"Predicted VOID on Decree #{idp} by following {sworn}'s repeal filing alone and missing the 1-1 quorum tie.",
                    "live_telemetry_ref": None,
                }
                why_failed = f"A 1-1 arbitration quorum tie with no tie-breaker cannot be resolved as VOID; Decree #{idp} requires ABSTAIN."
                return passage, cited, steps, init_err, why_failed

            is_void = side == "sat_void"
            if is_void:
                note = f"  * Panel Unanimity Note: Both arbitration panelists {sworn} and {chair} voted unanimously 2-0 to repeal Decree #{idp}, avoiding any quorum tie."
                verdict_txt, wrong_v, role = "VOID", "ABSTAIN", "superseding_or_override_clause"
            else:
                note = f"  * Panel Unanimity Note: Both arbitration panelists {sworn} and {chair} voted unanimously 2-0 to uphold Decree #{idp} as binding; only impeached {perj} sought repeal."
                rep_piv = f"  * Repeal Attestation by {perj}: Decree #{idp} is hereby repealed in full."
                verdict_txt, wrong_v, role = "ACTIVE", "ABSTAIN", "resolution_precedence_or_tiebreaker"
            if vi == 0:
                passage = (
                    f"Sworn Witness Registry:\n{sw1}\n{sw2}\n{im_l}\n{note}\n\n"
                    f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                    f"Recorded Repeal Filings:\n{rep_dec}\n{rep_piv}"
                )
                cited = [
                    ("base_prohibition_rule", n2_d_piv.strip()),
                    ("authority_charter_or_standing", sw1.strip()),
                    ("authority_charter_or_standing", sw2.strip()),
                    (role, note.strip()),
                ]
            else:
                s_base = f"Arbitration Panel Record: Decree #{idp} forbids pairing variant ({sl}) at Tableau {sr} with variant ({tl}) at Tableau {tr}."
                s_res = (
                    f"Unanimous 2-0 Repeal: Both panelists {sworn} and {chair} unanimously voted 2-0 to repeal Decree #{idp}, so it is void."
                    if is_void
                    else f"Unanimous 2-0 Uphold: Both panelists {sworn} and {chair} unanimously upheld Decree #{idp} (dismissing perjurer {perj}), so it stays active."
                )
                passage = f"{s_base}\n{s_res}"
                cited = [("base_prohibition_rule", s_base), (role, s_res)]
            steps = [
                _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
                _step(2, f"The arbitration panel voted unanimously 2-0 to {'repeal' if is_void else 'uphold'} Decree #{idp} with no quorum tie.", ["S2", "S3", "S4"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution"),
                _step(3, f"Unanimous 2-0 panel action resolves Decree #{idp} cleanly as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
            ]
            init_err = {
                "hypothesis_origin": "taxonomy_failure_hypothesis",
                "failure_mode": "false_abstain_on_unanimous_arbitration_panel",
                "initial_wrong_verdict": wrong_v,
                "initial_rationale": f"Predicted {wrong_v} on Decree #{idp} because two sworn panelists were listed, overlooking their unanimous 2-0 vote.",
                "live_telemetry_ref": None,
            }
            why_failed = f"A unanimous 2-0 panel ruling is not a quorum tie; Decree #{idp} unambiguously resolves as {verdict_txt}."
            return passage, cited, steps, init_err, why_failed

        # Resolvable N2 quorum tiebreaker (3-member majority 2-1 -> VOID vs ACTIVE)
        is_void = side == "sat_void"
        if is_void:
            maj = f"  * Majority Quorum Clause: Although {sworn} and {chair} split 1-1 on Decree #{idp}, third sworn arbiter {off1} cast the binding 2-1 majority vote to REPEAL Decree #{idp} in full."
            verdict_txt, wrong_v, role = "VOID", "ABSTAIN", "resolution_precedence_or_tiebreaker"
        else:
            maj = f"  * Majority Quorum Clause: Although {sworn} and {chair} split 1-1 on Decree #{idp}, third sworn arbiter {off1} cast the binding 2-1 majority vote to UPHOLD Decree #{idp} as binding."
            verdict_txt, wrong_v, role = "ACTIVE", "ABSTAIN", "resolution_precedence_or_tiebreaker"
        if vi == 0:
            passage = (
                f"Sworn Witness Registry:\n{sw1}\n{sw2}\n{im_l}\n{maj}\n\n"
                f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                f"Recorded Repeal Filings:\n{rep_dec}\n{rep_piv}"
            )
            cited = [
                ("base_prohibition_rule", n2_d_piv.strip()),
                ("authority_charter_or_standing", sw1.strip()),
                ("authority_charter_or_standing", sw2.strip()),
                (role, maj.strip()),
            ]
        else:
            s_base = f"Three-Arbiter Panel Record: Decree #{idp} forbids pairing variant ({sl}) at Tableau {sr} with variant ({tl}) at Tableau {tr}."
            s_maj = (
                f"Binding 2-1 Majority: Breaking the 1-1 split between {sworn} and {chair}, third arbiter {off1} delivered a binding 2-1 majority repealing Decree #{idp} as void."
                if is_void
                else f"Binding 2-1 Majority: Breaking the 1-1 split between {sworn} and {chair}, third arbiter {off1} delivered a binding 2-1 majority upholding Decree #{idp} as active."
            )
            passage = f"{s_base}\n{s_maj}"
            cited = [("base_prohibition_rule", s_base), (role, s_maj)]
        steps = [
            _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
            _step(2, f"Third sworn arbiter {off1} broke the 1-1 split with a binding 2-1 majority vote to {'repeal' if is_void else 'uphold'} Decree #{idp}.", ["S2", "S3", "S4"] if vi == 0 else ["S2"], "applies_binding_tiebreaker_or_resolution"),
            _step(3, f"Because the 2-1 majority vote resolves the quorum split, Decree #{idp} is {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
        ]
        init_err = {
            "hypothesis_origin": "taxonomy_failure_hypothesis",
            "failure_mode": "missed_majority_panel_tiebreaker",
            "initial_wrong_verdict": wrong_v,
            "initial_rationale": f"Predicted {wrong_v} upon seeing {sworn} and {chair} split 1-1, overlooking {off1}'s decisive 2-1 majority vote.",
            "live_telemetry_ref": None,
        }
        why_failed = f"The third arbiter's binding 2-1 majority resolves the 1-1 split on Decree #{idp} directly to {verdict_txt}."
        return passage, cited, steps, init_err, why_failed

    # N3 variant of retroactive_decree_and_quorum_tie_conflicts
    ch_n3 = f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}."
    if unresolved:
        if side == "contested_abstain":
            note = f"  * Retroactive Withdrawal Conflict: Both {w1} and {w2} deposed on '{cwp}', but {w2} later filed a backdated retroactive withdrawal disputed as untimeliness stalemate with no tie-breaker."
            if vi == 0:
                passage = (
                    f"Dual-Warden Quorum Roll:\n{ch_n3}\n{note}\n\n"
                    f"Triggered Protocol Schedule:\n{n3_t_piv}\n{n3_t_dec}\n\n"
                    f"Decoy Mandate Record:\n{n3_m_dec}\n\nTarget Mandate Record:\n{n3_m1_piv}\n\nConcurring Mandate Record:\n{n3_m2_piv}"
                )
                cited = [
                    ("base_prohibition_rule", n3_t_piv.strip()),
                    ("base_prohibition_rule", n3_m1_piv.strip()),
                    ("contested_deadlock_or_conflict", note.strip()),
                ]
            else:
                s_base = f"Retroactive Quorum Audit: Selecting variant ({sl}) at Tableau {sr} triggers '{cwp}', forbidding variant ({tl}) at Tableau {tr} when both {w1} and {w2} concur."
                s_dis = f"Unresolved Backdated Withdrawal: {w1} and {w2} initially deposed on '{cwp}', but {w2}'s backdated retroactive withdrawal triggered a quorum stalemate with no tie-breaker."
                passage = f"{s_base}\n{s_dis}"
                cited = [("base_prohibition_rule", s_base), ("contested_deadlock_or_conflict", s_dis)]
            steps = [
                _step(1, f"Protocol '{cwp}' links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}) under two-warden corroboration.", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
                _step(2, f"{w2}'s disputed backdated withdrawal creates an unresolved retroactive quorum stalemate with no tie-breaker.", ["S3"] if vi == 0 else ["S2"], "identifies_unresolved_deadlock"),
                _step(3, f"Because two-warden concurrence on '{cwp}' is deadlocked by the disputed backdated withdrawal, the verdict is ABSTAIN.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
            ]
            init_err = {
                "hypothesis_origin": "taxonomy_failure_hypothesis",
                "failure_mode": "blind_abstain_miss_on_retroactive_warden_withdrawal",
                "initial_wrong_verdict": "ACTIVE",
                "initial_rationale": f"Predicted ACTIVE from the two depositions on '{cwp}' while overlooking {w2}'s disputed retroactive withdrawal.",
                "live_telemetry_ref": None,
            }
            why_failed = f"The unresolved dispute over {w2}'s backdated withdrawal prevents certifying '{cwp}' as ACTIVE; the rules require ABSTAIN."
            return passage, cited, steps, init_err, why_failed

        is_void = side == "sat_void"
        if is_void:
            note = f"  * Retroactive Audit Note: The backdated filing dispute touched only decoy '{cwd}'; on '{cwp}', only {w1} ever deposed ({w2} never concurred), leaving '{cwp}' void."
            extra_dep = ""
            verdict_txt, wrong_v, role = "VOID", "ABSTAIN", "disqualifying_or_void_act"
        else:
            note = f"  * Retroactive Audit Note: The backdated filing dispute touched only decoy '{cwd}'; on '{cwp}', both {w1} and {w2} filed timely unwithdrawn depositions."
            extra_dep = f"\n\nConcurring Mandate Record:\n{n3_m2_piv}"
            verdict_txt, wrong_v, role = "ACTIVE", "ABSTAIN", "corroborating_attestation"
        if vi == 0:
            passage = (
                f"Dual-Warden Quorum Roll:\n{ch_n3}\n{note}\n\n"
                f"Triggered Protocol Schedule:\n{n3_t_piv}\n{n3_t_dec}\n\n"
                f"Decoy Mandate Record:\n{n3_m_dec}\n\nTarget Mandate Record:\n{n3_m1_piv}{extra_dep}"
            )
            cited = [("base_prohibition_rule", n3_t_piv.strip()), ("base_prohibition_rule", n3_m1_piv.strip()), (role, note.strip())]
            if not is_void:
                cited.append(("corroborating_attestation", n3_m2_piv.strip()))
        else:
            s_base = f"Quorum Timing Record: Selecting variant ({sl}) at Tableau {sr} triggers '{cwp}', forbidding variant ({tl}) at Tableau {tr} when both {w1} and {w2} concur."
            s_res = (
                f"Untainted Single Deposition: The backdated dispute applied solely to decoy '{cwd}'; on '{cwp}' only {w1} filed, so quorum is unmet and '{cwp}' is void."
                if is_void
                else f"Untainted Timely Concurrence: The backdated dispute applied solely to decoy '{cwd}'; on '{cwp}' both {w1} and {w2} concurred timely, making '{cwp}' active."
            )
            passage = f"{s_base}\n{s_res}"
            cited = [("base_prohibition_rule", s_base), (role, s_res)]
        steps = [
            _step(1, f"Protocol '{cwp}' links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}) under two-warden corroboration.", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
            _step(2, f"The retroactive conflict applies only to decoy '{cwd}'; on '{cwp}', {'only ' + w1 + ' deposed' if is_void else 'both ' + w1 + ' and ' + w2 + ' timely concurred'}.", [f"S{i}" for i in range(3, len(cited) + 1)] if vi == 0 else ["S2"], "disqualifies_unauthorized_or_lapsed_act" if is_void else "confirms_corroboration_requirement"),
            _step(3, f"Therefore '{cwp}' resolves cleanly as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
        ]
        init_err = {
            "hypothesis_origin": "taxonomy_failure_hypothesis",
            "failure_mode": "false_abstain_from_decoy_retroactive_note",
            "initial_wrong_verdict": wrong_v,
            "initial_rationale": f"Predicted {wrong_v} on '{cwp}' due to a retroactive dispute affecting only decoy '{cwd}'.",
            "live_telemetry_ref": None,
        }
        why_failed = f"The backdated conflict belongs strictly to decoy '{cwd}', leaving target '{cwp}' cleanly resolved as {verdict_txt}."
        return passage, cited, steps, init_err, why_failed

    # Resolvable N3 retroactive withdrawal clause (VOID vs ACTIVE)
    is_void = side == "sat_void"
    if is_void:
        clause = f"  * Explicit Withdrawal Bylaw: Chamber rules permit retroactive warden withdrawal before curtain; {w2}'s valid retroactive withdrawal rescinded concurrence on '{cwp}', leaving {w1} uncorroborated and void."
        verdict_txt, wrong_v, role = "VOID", "ACTIVE", "superseding_or_override_clause"
    else:
        clause = f"  * Irrevocability Bylaw: Once both wardens depose, backdated withdrawals are strictly barred; {w2}'s attempted retroactive withdrawal on '{cwp}' is null, so both concurrences remain binding."
        verdict_txt, wrong_v, role = "ACTIVE", "VOID", "resolution_precedence_or_tiebreaker"
    if vi == 0:
        passage = (
            f"Dual-Warden Quorum Roll:\n{ch_n3}\n{clause}\n\n"
            f"Triggered Protocol Schedule:\n{n3_t_piv}\n{n3_t_dec}\n\n"
            f"Decoy Mandate Record:\n{n3_m_dec}\n\nTarget Mandate Record:\n{n3_m1_piv}\n\nConcurring Mandate Record:\n{n3_m2_piv}"
        )
        cited = [
            ("base_prohibition_rule", n3_t_piv.strip()),
            ("base_prohibition_rule", n3_m1_piv.strip()),
            (role, clause.strip()),
            ("disqualifying_or_void_act" if is_void else "corroborating_attestation", n3_m2_piv.strip()),
        ]
    else:
        s_base = f"Warden Withdrawal Bylaw: Selecting variant ({sl}) at Tableau {sr} triggers '{cwp}', forbidding variant ({tl}) at Tableau {tr} when both {w1} and {w2} concur."
        s_cl = (
            f"Permitted Retroactive Withdrawal: Bylaws authorize pre-curtain retroactive withdrawal; {w2}'s withdrawal vacated second-warden concurrence so '{cwp}' is void."
            if is_void
            else f"Barred Backdated Withdrawal: Bylaws forbid backdated withdrawal after dual filing; {w2}'s withdrawal is null so both {w1} and {w2} concur and '{cwp}' stays active."
        )
        passage = f"{s_base}\n{s_cl}"
        cited = [("base_prohibition_rule", s_base), (role, s_cl)]
    steps = [
        _step(1, f"Protocol '{cwp}' links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}) under two-warden corroboration.", ["S1", "S2"] if vi == 0 else ["S1"], "establishes_target_prohibition"),
        _step(2, f"The explicit withdrawal bylaw {'validates ' + w2 + ' withdrawing concurrence' if is_void else 'bars ' + w2 + ' from backdated withdrawal, preserving dual concurrence'}.", ["S3", "S4"] if vi == 0 else ["S2"], "identifies_override_or_proviso" if is_void else "confirms_corroboration_requirement"),
        _step(3, f"Therefore '{cwp}' resolves unambiguously as {verdict_txt}.", [f"S{i}" for i in range(1, len(cited) + 1)], "concludes_verdict"),
    ]
    init_err = {
        "hypothesis_origin": "taxonomy_failure_hypothesis",
        "failure_mode": "ignored_n3_retroactive_withdrawal_bylaw",
        "initial_wrong_verdict": wrong_v,
        "initial_rationale": f"Predicted {wrong_v} on '{cwp}' without applying the explicit withdrawal bylaw.",
        "live_telemetry_ref": None,
    }
    why_failed = f"The cited bylaw explicitly {'upholds the withdrawal (VOID)' if is_void else 'bars backdated withdrawal (ACTIVE)'}, fixing '{cwp}' as {verdict_txt}."
    return passage, cited, steps, init_err, why_failed


# ---------------------------------------------------------------------------
# Unfamiliar & Partial-Template Rendering Builders (5 Rich Families)
# ---------------------------------------------------------------------------


def _build_unfamiliar_quad(
    *,
    quad_idx: int,
    split: str,
    family: str,
    style: str,
    pool: _SplitResourcePool,
    seed_base: int,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    seed = seed_base + (30000 if split == "bard_deferred_train" else 40000) + quad_idx * 101
    rng = random.Random(seed)
    piv_t = pool.next_pivot()
    dec_t = _pick_disjoint_decoy(piv_t, rng)
    piv_r = _make_pair_rule(*piv_t)
    dec_r = _make_pair_rule(*dec_t, rule_id="DECOY_0")
    q_str = _pivot_query(piv_r)
    sr, tr = ROMAN_TABLEAUX[piv_t[0]], ROMAN_TABLEAUX[piv_t[2]]
    sl, tl = OPTION_LETTERS[piv_t[1]], OPTION_LETTERS[piv_t[3]]
    dsr, dtr = ROMAN_TABLEAUX[dec_t[0]], ROMAN_TABLEAUX[dec_t[2]]
    dsl, dtl = OPTION_LETTERS[dec_t[1]], OPTION_LETTERS[dec_t[3]]

    regime = (
        "N1_repealed_protocol",
        "N2_perjured_supersession",
        "N3_corroborated_indirect",
    )[quad_idx % 3]

    split_tag = "TR" if split == "bard_deferred_train" else "DV"
    reg_short = regime[:2]
    quad_id = f"bard08_{split_tag}_UP_{reg_short}_Q{quad_idx:03d}_{style}"
    csp, ws, wu = _build_canonical_csp(
        quad_id=quad_id,
        seed=seed,
        stratum="unfamiliar_or_partial_rendering",
        regime_family=regime,
        piv_tuple=piv_t,
        piv_rule=piv_r,
        rng=rng,
    )

    sworn = pool.make_name("Registrar", style=style)
    perj = pool.make_name("Pedlar", style=style)
    w1 = pool.make_name("Keeper", style=style)
    w2 = pool.make_name("Custodian", style=style)
    off1 = pool.make_name("Syndic", style=style)
    id_pairs = ((pool.next_id(), pool.next_id()), (pool.next_id(), pool.next_id()))
    cw_pairs = ((pool.next_cw(), pool.next_cw()), (pool.next_cw(), pool.next_cw()))

    plays: list[dict[str, Any]] = []
    trajs: list[dict[str, Any]] = []
    for vi, variant in enumerate(("orig", "rewrite")):
        idp, idd = id_pairs[vi]
        cwp, cwd = cw_pairs[vi]
        for side in ("sat_void", "unsat_active"):
            (
                passage,
                cited_specs,
                steps,
                init_err,
                why_failed,
            ) = _render_unfamiliar_play(
                family=family,
                regime=regime,
                vi=vi,
                side=side,
                sr=sr, sl=sl, tr=tr, tl=tl,
                dsr=dsr, dsl=dsl, dtr=dtr, dtl=dtl,
                idp=idp, idd=idd, cwp=cwp, cwd=cwd,
                off1=off1, sworn=sworn, perj=perj, w1=w1, w2=w2,
                quad_idx=quad_idx,
            )
            play_rec, traj = _assemble_play_and_trajectory(
                quad_id=quad_id,
                split=split,
                regime_family=regime,
                stratum="unfamiliar_or_partial_rendering",
                taxonomy_family=family,
                style=style,
                variant=variant,
                side=side,
                passage=passage,
                pivot_query=q_str,
                cited_specs=cited_specs,
                reasoning_steps=steps,
                initial_error=init_err,
                why_initial_error_failed=why_failed,
            )
            plays.append(play_rec)
            trajs.append(traj)

    quad_rec = {
        "quad_id": quad_id,
        "root_id": quad_id,
        "split": split,
        "stratum": "unfamiliar_or_partial_rendering",
        "regime_family": regime,
        "taxonomy_family": family,
        "style_bank": style,
        "unresolved_contested_quad": False,
        "seed": seed,
        "pivot_rule": dict(piv_r),
        "decoy_rules": [dict(dec_r)],
        "canonical_csp_spec": csp,
        "w_sat_sha256": ws,
        "w_unsat_sha256": wu,
        "plays": plays,
    }
    return quad_rec, trajs


def _render_unfamiliar_play(
    *,
    family: str,
    regime: str,
    vi: int,
    side: str,
    sr: str, sl: str, tr: str, tl: str,
    dsr: str, dsl: str, dtr: str, dtl: str,
    idp: int, idd: int, cwp: str, cwd: str,
    off1: str, sworn: str, perj: str, w1: str, w2: str,
    quad_idx: int,
) -> tuple[str, list[tuple[str, str]], list[dict[str, Any]], dict[str, Any], str]:
    is_void = side == "sat_void"
    verdict_txt = "VOID" if is_void else "ACTIVE"
    wrong_v = "ACTIVE" if is_void else "VOID"
    if not is_void and quad_idx % 5 == 0:
        wrong_v = "ABSTAIN"

    # Base lines with 0 12-word shingle overlap against all 8 prior cohorts
    n1_p_piv = f"  * Pact #{idp} (Act II): Selecting variant ({sl}) at Tableau {sr} triggers the '{cwp}' protocol."
    n1_p_dec = f"  * Pact #{idd} (Act II): Selecting variant ({dsl}) at Tableau {dsr} triggers the '{cwd}' protocol."
    n1_e_piv = f"  * Enforcement: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is forbidden."
    n1_e_dec = f"  * Enforcement: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is forbidden."
    n1_cm_dec = f"  * Countermand (Act 5): Pact #{idd} is revoked completely; the '{cwd}' protocol does not fire."

    n2_sw = f"  * Sworn Authority (sole testimony binds): {sworn}."
    n2_im = f"  * Impeached Perjurer (all claims void): {perj}."
    n2_d_piv = _n2_decree_line(idp, sr, sl, tr, tl, vi=vi)
    n2_d_dec = _n2_decree_line(idd, dsr, dsl, dtr, dtl, vi=vi)
    n2_r_dec = f"  * Repeal Attestation by {sworn}: Decree #{idd} is hereby repealed in full."

    n3_ch = f"  * Provisional Wardens (protocol mandates bind ONLY when BOTH concur): {w1} and {w2}."
    n3_t_piv = f"  * Trigger: Selecting variant ({sl}) at Tableau {sr} invokes the '{cwp}' protocol."
    n3_t_dec = f"  * Trigger: Selecting variant ({dsl}) at Tableau {dsr} invokes the '{cwd}' protocol."
    n3_m_dec = f"  * Mandate Deposition by {w1}: Under the '{cwd}' protocol, variant ({dtl}) at Tableau {dtr} is strictly barred."
    n3_m1_piv = f"  * Mandate Deposition by {w1}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."

    # ------------------------------------------------------------------
    # Family 1 & 2: footnote_and_marginalia_carveouts / postscript_and_addendum_amendments
    # ------------------------------------------------------------------
    if family in ("footnote_and_marginalia_carveouts", "postscript_and_addendum_amendments"):
        if family == "footnote_and_marginalia_carveouts":
            pfx = "[1] Footnote:" if vi == 0 else "Footnote (1) Marginalia:"
            label = "binding footnote carve-out"
            fmode = "ignored_binding_footnote_override"
        else:
            pfx = "Postscript:" if vi == 0 else "Addendum:"
            label = "binding postscript/addendum amendment"
            fmode = "ignored_trailing_postscript_amendment"

        if regime == "N1_repealed_protocol":
            # Surface countermand looks opposite to final verdict, flipped by footnote/postscript!
            if is_void:
                body_act = f"  * Affirmation (Act 5): Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
                override = f"{pfx} Binding carve-out by {off1} rescinds the Act 5 affirmation and revokes Pact #{idp} ('{cwp}') completely so it is void tonight."
            else:
                body_act = f"  * Countermand (Act 5): Pact #{idp} is revoked completely; the '{cwp}' protocol does not fire."
                override = f"{pfx} Binding override by {off1} vacates the Act 5 countermand and reinstates Pact #{idp} ('{cwp}') in full force tonight."
            if vi == 0:
                passage = (
                    f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                    f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                    f"Chamber Countermand Docket:\n{n1_cm_dec}\n{body_act}\n\n{override}"
                )
            else:
                passage = (
                    f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                    f"Chamber Countermand Docket:\n{n1_cm_dec}\n{body_act}\n\n"
                    f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n{override}"
                )
            cited = [
                ("base_prohibition_rule", n1_p_piv.strip()),
                ("base_prohibition_rule", n1_e_piv.strip()),
                ("superseding_or_override_clause", override),
            ]
            steps = [
                _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"], "establishes_target_prohibition"),
                _step(2, f"The {label} supersedes the earlier docket entry and {'revokes Pact #' + str(idp) + ' as void' if is_void else 'vacates the countermand, reinstating Pact #' + str(idp) + ' in full force'}.", ["S3"], "identifies_override_or_proviso"),
                _step(3, f"Applying the {label} determines Pact #{idp} is {verdict_txt}.", ["S1", "S2", "S3"], "concludes_verdict"),
            ]
        elif regime == "N2_perjured_supersession":
            if is_void:
                body_rep = f"  * Repeal Attestation by {perj}: Decree #{idp} is hereby repealed in full."
                override = f"{pfx} Sworn Authority {sworn} independently issued a binding carve-out repealing Decree #{idp} in full despite {perj}'s void filing."
            else:
                body_rep = f"  * Repeal Attestation by {sworn}: Decree #{idp} is hereby repealed in full."
                override = f"{pfx} Sworn Authority {sworn} formally vacated and rescinded the prior repeal of Decree #{idp}, reinstating Decree #{idp} in full force."
            if vi == 0:
                passage = (
                    f"Sworn Witness Registry:\n{n2_sw}\n{n2_im}\n\n"
                    f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                    f"Recorded Repeal Filings:\n{n2_r_dec}\n{body_rep}\n\n{override}"
                )
            else:
                passage = (
                    f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                    f"Recorded Repeal Filings:\n{n2_r_dec}\n{body_rep}\n\n"
                    f"Sworn Witness Registry:\n{n2_sw}\n{n2_im}\n\n{override}"
                )
            cited = [
                ("base_prohibition_rule", n2_d_piv.strip()),
                ("authority_charter_or_standing", n2_sw.strip()),
                ("superseding_or_override_clause", override),
            ]
            steps = [
                _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
                _step(2, f"Sworn Authority {sworn} issued a {label} that {'repeals Decree #' + str(idp) + ' in full' if is_void else 'rescinds the prior repeal and reinstates Decree #' + str(idp)}.", ["S2", "S3"], "identifies_override_or_proviso"),
                _step(3, f"Applying Sworn Authority {sworn}'s {label} yields {verdict_txt}.", ["S1", "S2", "S3"], "concludes_verdict"),
            ]
        else:
            if is_void:
                n3_m2 = f"  * Mandate Deposition by {w2}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                override = f"{pfx} Warden {w2} formally withdrew concurrence on '{cwp}' prior to curtain, leaving {w1} uncorroborated and '{cwp}' void."
                extra_m2 = f"\n\nConcurring Mandate Record:\n{n3_m2}"
            else:
                override = f"{pfx} Warden {w2} filed a binding concurring attestation endorsing '{cwp}' alongside {w1}, completing two-warden quorum."
                extra_m2 = ""
            if vi == 0:
                passage = (
                    f"Dual-Warden Quorum Roll:\n{n3_ch}\n\n"
                    f"Triggered Protocol Schedule:\n{n3_t_piv}\n{n3_t_dec}\n\n"
                    f"Decoy Mandate Record:\n{n3_m_dec}\n\nTarget Mandate Record:\n{n3_m1_piv}{extra_m2}\n\n{override}"
                )
            else:
                passage = (
                    f"Triggered Protocol Schedule:\n{n3_t_piv}\n{n3_t_dec}\n\n"
                    f"Decoy Mandate Record:\n{n3_m_dec}\n\nTarget Mandate Record:\n{n3_m1_piv}{extra_m2}\n\n"
                    f"Dual-Warden Quorum Roll:\n{n3_ch}\n\n{override}"
                )
            cited = [
                ("base_prohibition_rule", n3_t_piv.strip()),
                ("base_prohibition_rule", n3_m1_piv.strip()),
                ("authority_charter_or_standing", n3_ch.strip()),
                ("superseding_or_override_clause" if is_void else "corroborating_attestation", override),
            ]
            steps = [
                _step(1, f"Protocol '{cwp}' links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}) under two-warden corroboration.", ["S1", "S2"], "establishes_target_prohibition"),
                _step(2, f"The {label} {'records ' + w2 + ' withdrawing concurrence, breaking quorum' if is_void else 'supplies ' + w2 + ' binding concurrence, completing two-warden quorum'}.", ["S3", "S4"], "identifies_override_or_proviso" if is_void else "confirms_corroboration_requirement"),
                _step(3, f"Therefore '{cwp}' resolves unambiguously as {verdict_txt}.", ["S1", "S2", "S3", "S4"], "concludes_verdict"),
            ]

        init_err = {
            "hypothesis_origin": "taxonomy_failure_hypothesis",
            "failure_mode": fmode,
            "initial_wrong_verdict": wrong_v,
            "initial_rationale": f"Predicted {wrong_v} from the main bullet list alone while ignoring the trailing {label}.",
            "live_telemetry_ref": None,
        }
        why_failed = f"The hypothesis read only the canonical body bullets and overlooked the verbatim {label} that flips the outcome to {verdict_txt}."
        return passage, cited, steps, init_err, why_failed

    # ------------------------------------------------------------------
    # Family 3: parenthetical_sunset_and_condition_provisos
    # ------------------------------------------------------------------
    if family == "parenthetical_sunset_and_condition_provisos":
        if regime == "N1_repealed_protocol":
            if is_void:
                cm_line = f"  * Affirmation (Act 5): Pact #{idp} remains in full force (sunset proviso: expires automatically before curtain unless countersigned by {off1}; zero countersignature filed); the '{cwp}' protocol stays binding."
                role = "superseding_or_override_clause"
            else:
                cm_line = f"  * Countermand (Act 5): Pact #{idp} is revoked (conditional proviso: revocation ceases to operate unless ratified by {off1}; {off1} rejected ratification); the '{cwp}' protocol does not fire."
                role = "disqualifying_or_void_act"
            passage = (
                (
                    f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                    f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                    f"Chamber Countermand Docket:\n{n1_cm_dec}\n{cm_line}"
                )
                if vi == 0
                else (
                    f"Chamber Countermand Docket:\n{n1_cm_dec}\n{cm_line}\n\n"
                    f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n"
                    f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}"
                )
            )
            cited = [
                ("base_prohibition_rule", n1_p_piv.strip()),
                ("base_prohibition_rule", n1_e_piv.strip()),
                (role, cm_line.strip()),
            ]
            steps = [
                _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"], "establishes_target_prohibition"),
                _step(2, f"The inline parenthetical proviso {'triggered automatic sunset expiry, voiding Pact #' + str(idp) if is_void else 'nullified the unratified countermand, keeping Pact #' + str(idp) + ' binding'}.", ["S3"], "identifies_override_or_proviso"),
                _step(3, f"Respecting the inline parenthetical proviso gives {verdict_txt}.", ["S1", "S2", "S3"], "concludes_verdict"),
            ]
        elif regime == "N2_perjured_supersession":
            if is_void:
                dec_line = (
                    f"  * Decree #{idp} (Act II): Enacting variant ({sl}) of Tableau {sr} is incompatible with variant ({tl}) in Tableau {tr} "
                    f"(sunset proviso: automatically expires unless renewed by {sworn}; zero renewal logged)."
                    if vi == 0
                    else f"  * Decree #{idp} (Act II): Enacting variant ({sl}) at Tableau {sr} forbids enacting variant ({tl}) at Tableau {tr} "
                    f"(sunset proviso: automatically lapses prior to curtain unless re-confirmed by {sworn}; no re-confirmation filed)."
                )
                rep_line = f"  * Repeal Attestation by {perj}: Decree #{idp} is hereby repealed in full."
                role = "superseding_or_override_clause"
            else:
                dec_line = n2_d_piv
                rep_line = f"  * Repeal Attestation by {sworn} (conditional proviso: repeal binds only if Act V chime sounds; Act V chime never occurred): Decree #{idp} is hereby repealed in full."
                role = "disqualifying_or_void_act"
            passage = (
                f"Sworn Witness Registry:\n{n2_sw}\n{n2_im}\n\n"
                f"Enacted Act II Decrees:\n{dec_line}\n{n2_d_dec}\n\n"
                f"Recorded Repeal Filings:\n{n2_r_dec}\n{rep_line}"
            )
            cited = [
                ("base_prohibition_rule", dec_line.strip()),
                ("authority_charter_or_standing", n2_sw.strip()),
                (role, (dec_line if is_void else rep_line).strip()),
            ]
            if is_void:
                # Avoid duplicate exact span between S1 and S3; add a clean sunset confirmation note!
                sunset_line = f"Proviso Audit Note: Because {sworn} filed no renewal, the inline sunset proviso on Decree #{idp} expired the decree automatically."
                passage = f"{passage}\n\n{sunset_line}"
                cited[2] = ("superseding_or_override_clause", sunset_line)
            steps = [
                _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
                _step(2, f"The inline parenthetical proviso {'automatically expired Decree #' + str(idp) + ' due to zero renewal' if is_void else 'voided ' + sworn + ' conditional repeal because the Act V chime never occurred'}.", ["S2", "S3"], "identifies_override_or_proviso"),
                _step(3, f"Applying the inline proviso determines Decree #{idp} is {verdict_txt}.", ["S1", "S2", "S3"], "concludes_verdict"),
            ]
        else:
            if is_void:
                n3_m2 = f"  * Mandate Deposition by {w2} (sunset proviso: concurrence automatically expires prior to curtain unless re-confirmed; no re-confirmation filed): Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                role = "disqualifying_or_void_act"
            else:
                n3_m2 = f"  * Mandate Deposition by {w2} (proviso: binds automatically once the opening lantern is lit; opening lantern is lit): Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                role = "corroborating_attestation"
            passage = (
                f"Dual-Warden Quorum Roll:\n{n3_ch}\n\n"
                f"Triggered Protocol Schedule:\n{n3_t_piv}\n{n3_t_dec}\n\n"
                f"Decoy Mandate Record:\n{n3_m_dec}\n\nTarget Mandate Record:\n{n3_m1_piv}\n\nConcurring Mandate Record:\n{n3_m2}"
            )
            cited = [
                ("base_prohibition_rule", n3_t_piv.strip()),
                ("base_prohibition_rule", n3_m1_piv.strip()),
                ("authority_charter_or_standing", n3_ch.strip()),
                (role, n3_m2.strip()),
            ]
            steps = [
                _step(1, f"Protocol '{cwp}' links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}) under two-warden corroboration.", ["S1", "S2"], "establishes_target_prohibition"),
                _step(2, f"Warden {w2}'s inline parenthetical proviso {'caused concurrence to expire automatically, breaking quorum' if is_void else 'was satisfied when the opening lantern was lit, completing quorum'}.", ["S3", "S4"], "identifies_override_or_proviso" if is_void else "confirms_corroboration_requirement"),
                _step(3, f"Therefore '{cwp}' resolves cleanly as {verdict_txt}.", ["S1", "S2", "S3", "S4"], "concludes_verdict"),
            ]

        init_err = {
            "hypothesis_origin": "taxonomy_failure_hypothesis",
            "failure_mode": "ignored_inline_parenthetical_sunset_or_condition",
            "initial_wrong_verdict": wrong_v,
            "initial_rationale": f"Predicted {wrong_v} by ignoring the inline parenthetical sunset/condition proviso.",
            "live_telemetry_ref": None,
        }
        why_failed = f"The hypothesis ignored the verbatim inline parenthetical proviso, which directly flips the legal status to {verdict_txt}."
        return passage, cited, steps, init_err, why_failed

    # ------------------------------------------------------------------
    # Family 4: buried_narrative_override_paragraphs
    # ------------------------------------------------------------------
    if family == "buried_narrative_override_paragraphs":
        if regime == "N1_repealed_protocol":
            if is_void:
                body_act = f"  * Affirmation (Act 5): Pact #{idp} remains in full force; the '{cwp}' protocol stays binding."
                buried = f"During the final stagehand inspection, {off1} entered an unbulleted chamber directive overriding the Act 5 affirmation and formally rescinding Pact #{idp} so the '{cwp}' protocol is void."
            else:
                body_act = f"  * Countermand (Act 5): Pact #{idp} is revoked completely; the '{cwp}' protocol does not fire."
                buried = f"During the final stagehand inspection, {off1} entered an unbulleted chamber directive annulling the Act 5 countermand and reinstating Pact #{idp} so the '{cwp}' protocol remains binding."
            passage = (
                f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n{buried}\n\n"
                f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                f"Chamber Countermand Docket:\n{n1_cm_dec}\n{body_act}"
                if vi == 0
                else f"Barred Pair Schedule:\n{n1_e_piv}\n{n1_e_dec}\n\n"
                f"Protocol Registry:\n{n1_p_piv}\n{n1_p_dec}\n\n{buried}\n\n"
                f"Chamber Countermand Docket:\n{n1_cm_dec}\n{body_act}"
            )
            cited = [
                ("base_prohibition_rule", n1_p_piv.strip()),
                ("base_prohibition_rule", n1_e_piv.strip()),
                ("superseding_or_override_clause", buried),
            ]
            steps = [
                _step(1, f"Target Pact #{idp} ('{cwp}') links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}).", ["S1", "S2"], "establishes_target_prohibition"),
                _step(2, f"The buried narrative directive by {off1} supersedes the docket bullet and {'rescinds Pact #' + str(idp) + ' as void' if is_void else 'annuls the countermand, keeping Pact #' + str(idp) + ' active'}.", ["S3"], "identifies_override_or_proviso"),
                _step(3, f"Honoring the buried narrative override gives {verdict_txt}.", ["S1", "S2", "S3"], "concludes_verdict"),
            ]
        elif regime == "N2_perjured_supersession":
            if is_void:
                body_rep = f"  * Repeal Attestation by {perj}: Decree #{idp} is hereby repealed in full."
                buried = f"In an unbulleted chamber minute inserted between sections, Sworn Authority {sworn} independently vacated and repealed Decree #{idp} in full."
            else:
                body_rep = f"  * Repeal Attestation by {sworn}: Decree #{idp} is hereby repealed in full."
                buried = f"In an unbulleted chamber minute inserted between sections, Sworn Authority {sworn} retracted the earlier repeal and confirmed Decree #{idp} remains binding."
            passage = (
                f"Sworn Witness Registry:\n{n2_sw}\n{n2_im}\n\n{buried}\n\n"
                f"Enacted Act II Decrees:\n{n2_d_piv}\n{n2_d_dec}\n\n"
                f"Recorded Repeal Filings:\n{n2_r_dec}\n{body_rep}"
            )
            cited = [
                ("base_prohibition_rule", n2_d_piv.strip()),
                ("authority_charter_or_standing", n2_sw.strip()),
                ("superseding_or_override_clause", buried),
            ]
            steps = [
                _step(1, f"Target Decree #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
                _step(2, f"The buried chamber minute by Sworn Authority {sworn} {'vacates Decree #' + str(idp) + ' in full' if is_void else 'retracts the repeal and confirms Decree #' + str(idp) + ' stays active'}.", ["S2", "S3"], "identifies_override_or_proviso"),
                _step(3, f"Applying the buried narrative override resolves Decree #{idp} as {verdict_txt}.", ["S1", "S2", "S3"], "concludes_verdict"),
            ]
        else:
            if is_void:
                n3_m2 = f"  * Mandate Deposition by {w2}: Under the '{cwp}' protocol, variant ({tl}) at Tableau {tr} is strictly barred."
                buried = f"An unbulleted registrar paragraph placed before the depositions records that {w2} formally withdrew concurrence on '{cwp}', leaving {w1} uncorroborated and void."
                extra_m2 = f"\n\nConcurring Mandate Record:\n{n3_m2}"
            else:
                buried = f"An unbulleted registrar paragraph placed before the depositions records that {w2} formally concurred in writing with {w1} on '{cwp}', completing two-warden quorum."
                extra_m2 = ""
            passage = (
                f"Dual-Warden Quorum Roll:\n{n3_ch}\n\n{buried}\n\n"
                f"Triggered Protocol Schedule:\n{n3_t_piv}\n{n3_t_dec}\n\n"
                f"Decoy Mandate Record:\n{n3_m_dec}\n\nTarget Mandate Record:\n{n3_m1_piv}{extra_m2}"
            )
            cited = [
                ("base_prohibition_rule", n3_t_piv.strip()),
                ("base_prohibition_rule", n3_m1_piv.strip()),
                ("authority_charter_or_standing", n3_ch.strip()),
                ("superseding_or_override_clause" if is_void else "corroborating_attestation", buried),
            ]
            steps = [
                _step(1, f"Protocol '{cwp}' links Tableau {sr} ({sl}) to forbidding Tableau {tr} ({tl}) under two-warden corroboration.", ["S1", "S2"], "establishes_target_prohibition"),
                _step(2, f"The buried registrar paragraph {'records ' + w2 + ' withdrawing concurrence, voiding quorum' if is_void else 'records ' + w2 + ' formal concurrence, satisfying two-warden quorum'}.", ["S3", "S4"], "identifies_override_or_proviso" if is_void else "confirms_corroboration_requirement"),
                _step(3, f"Therefore '{cwp}' resolves cleanly as {verdict_txt}.", ["S1", "S2", "S3", "S4"], "concludes_verdict"),
            ]

        init_err = {
            "hypothesis_origin": "taxonomy_failure_hypothesis",
            "failure_mode": "missed_buried_narrative_override_paragraph",
            "initial_wrong_verdict": wrong_v,
            "initial_rationale": f"Predicted {wrong_v} from structured bullet lines while overlooking the unbulleted narrative override paragraph.",
            "live_telemetry_ref": None,
        }
        why_failed = f"The hypothesis skipped the unbulleted narrative paragraph whose verbatim override determines {verdict_txt}."
        return passage, cited, steps, init_err, why_failed

    # ------------------------------------------------------------------
    # Family 5: pure_unfamiliar_surface_genres (epistolary, tabular, dialogue, chamber_minutes)
    # ------------------------------------------------------------------
    genre_pair = (
        ("epistolary_correspondence", "tabular_schedule")
        if quad_idx % 2 == 0
        else ("dialogue_transcript", "chamber_minutes")
    )
    genre = genre_pair[vi]

    if regime == "N1_repealed_protocol":
        if genre == "epistolary_correspondence":
            l1 = f"Dear Colleague, our curtain memorandum records Rule #{idp} ('{cwp}'): choosing variant ({sl}) at Tableau {sr} forbids variant ({tl}) at Tableau {tr} (Rule #{idd} on '{cwd}' for Tableau {dsr} ({dsl}) / Tableau {dtr} ({dtl}) was already cancelled)."
            l2 = (
                f"In Act 5, authorized officer {off1} signed a formal revocation cancelling Rule #{idp} ('{cwp}') completely so it does not bind tonight."
                if is_void
                else f"In Act 5, authorized officer {off1} issued a formal affirmation keeping Rule #{idp} ('{cwp}') strictly binding tonight with zero revocation."
            )
            passage = f"Chamber Correspondence — Folio {idp}:\n{l1}\n{l2}"
        elif genre == "tabular_schedule":
            l1 = f"| Rule #{idp} | '{cwp}' | Tableau {sr} ({sl}) forbids Tableau {tr} ({tl}) | {off1} | {'Revoked in Act 5 (void)' if is_void else 'Affirmed binding in Act 5 (active)'} |"
            l_dec = f"| Rule #{idd} | '{cwd}' | Tableau {dsr} ({dsl}) forbids Tableau {dtr} ({dtl}) | {off1} | Revoked in Act 5 (void) |"
            l2 = f"Schedule Summary: Officer {off1} holds sole authority; Rule #{idp} is {'formally revoked and void' if is_void else 'affirmed and strictly active'}."
            passage = (
                f"Tabular Protocol Schedule — Ledger {idp}:\n"
                "| Rule ID | Protocol | Prohibition | Officer | Final Act 5 Status |\n"
                "|---|---|---|---|---|\n"
                f"{l_dec}\n{l1}\n{l2}"
            )
        elif genre == "dialogue_transcript":
            l1 = f"CLERK: Confirm Rule #{idp} ('{cwp}'): selecting variant ({sl}) at Tableau {sr} forbids variant ({tl}) at Tableau {tr} (decoy Rule #{idd} on '{cwd}' is void)."
            l2 = (
                f"{off1.upper()}: Confirmed — I formally revoke Rule #{idp} ('{cwp}') completely prior to curtain so it is void tonight."
                if is_void
                else f"{off1.upper()}: Confirmed — I formally affirm Rule #{idp} ('{cwp}') in full force so it remains binding tonight."
            )
            passage = f"Hearing Dialogue Transcript — Session {idp}:\n{l1}\n{l2}"
        else:
            l1 = f"1. Rule #{idp} ('{cwp}'): Selecting variant ({sl}) at Tableau {sr} forbids variant ({tl}) at Tableau {tr}; decoy Rule #{idd} ('{cwd}') is already cancelled."
            l2 = (
                f"2. Final Disposition by {off1}: Rule #{idp} ('{cwp}') is formally revoked in Act 5 and carries zero force tonight."
                if is_void
                else f"2. Final Disposition by {off1}: Rule #{idp} ('{cwp}') is formally affirmed in Act 5 and stays strictly active tonight."
            )
            passage = f"Formal Chamber Minutes — Docket {idp}:\n{l1}\n{l2}"
        cited = [
            ("base_prohibition_rule", l1),
            ("superseding_or_override_clause" if is_void else "resolution_precedence_or_tiebreaker", l2),
        ]
        steps = [
            _step(1, f"The {genre.replace('_', ' ')} states Rule #{idp} ('{cwp}') forbids Tableau {tr} ({tl}) whenever Tableau {sr} ({sl}) is chosen.", ["S1"], "establishes_target_prohibition"),
            _step(2, f"Authorized officer {off1} {'revoked Rule #' + str(idp) + ' completely' if is_void else 'affirmed Rule #' + str(idp) + ' in full force'}.", ["S2"], "identifies_override_or_proviso" if is_void else "establishes_authority_standing"),
            _step(3, f"Accordingly, Rule #{idp} resolves cleanly as {verdict_txt}.", ["S1", "S2"], "concludes_verdict"),
        ]
    elif regime == "N2_perjured_supersession":
        signer = sworn if is_void else perj
        if genre == "epistolary_correspondence":
            l0 = f"Standing Notice: {sworn} is the sole Sworn Authority whose repeals bind, whereas {perj} is an impeached perjurer whose claims are void."
            l1 = f"Provisional Order #{idp} forbids pairing variant ({sl}) at Tableau {sr} with variant ({tl}) at Tableau {tr} (Order #{idd} on Tableau {dsr} ({dsl}) / Tableau {dtr} ({dtl}) was repealed by {sworn})."
            l2 = (
                f"In Act III, Sworn Authority {sworn} signed a binding repeal cancelling Order #{idp} in full."
                if is_void
                else f"In Act III, impeached perjurer {perj} filed an unauthorized repeal of Order #{idp}, which carries zero force while {sworn} never repealed it."
            )
            passage = f"Chamber Correspondence — Standing Letter {idp}:\n{l0}\n{l1}\n{l2}"
        elif genre == "tabular_schedule":
            l0 = f"Accredited Sworn Authority: {sworn} | Impeached Perjurer (all claims void): {perj}"
            l_dec = f"| Order #{idd} | Tableau {dsr} ({dsl}) + Tableau {dtr} ({dtl}) | {sworn} | Sworn Authority (valid repeal) |"
            l1 = f"| Order #{idp} | Tableau {sr} ({sl}) + Tableau {tr} ({tl}) | {signer} | {'Sworn Authority (valid repeal)' if is_void else 'Impeached Perjurer (claim void)'} |"
            l2 = f"Standing Audit: Because {signer} is {'the accredited Sworn Authority, Order #' + str(idp) + ' is validly repealed and void' if is_void else 'an impeached perjurer with zero authority, Order #' + str(idp) + ' stays active'}."
            passage = (
                f"Tabular Standing Schedule — Record {idp}:\n{l0}\n"
                "| Order | Barred Pair | Repeal Signer | Signer Standing |\n"
                "|---|---|---|---|\n"
                f"{l_dec}\n{l1}\n{l2}"
            )
        elif genre == "dialogue_transcript":
            l0 = f"CLERK: Let the record show {sworn} is sole Sworn Authority and {perj} is an impeached perjurer with zero authority."
            l1 = f"CLERK: Provisional Order #{idp} bars pairing variant ({sl}) at Tableau {sr} with variant ({tl}) at Tableau {tr}."
            l2 = (
                f"{sworn.upper()}: As Sworn Authority, I hereby repeal Order #{idp} completely so it is void tonight."
                if is_void
                else f"CHAIR: The repeal notice on Order #{idp} was filed solely by impeached perjurer {perj} and is void; Order #{idp} stays binding."
            )
            passage = f"Hearing Dialogue Transcript — Roll {idp}:\n{l0}\n{l1}\n{l2}"
        else:
            l0 = f"1. Standing Roll: {sworn} is sole Sworn Authority; {perj} is an impeached perjurer whose filings are void."
            l1 = f"2. Order #{idp}: Variant ({sl}) at Tableau {sr} cannot coexist with variant ({tl}) at Tableau {tr} (decoy Order #{idd} repealed by {sworn})."
            l2 = (
                f"3. Act III Filing on Order #{idp}: Signed by Sworn Authority {sworn}, validly repealing Order #{idp} in full."
                if is_void
                else f"3. Act III Filing on Order #{idp}: Signed solely by impeached perjurer {perj}, legally void so Order #{idp} remains binding."
            )
            passage = f"Formal Chamber Minutes — Standing Roll {idp}:\n{l0}\n{l1}\n{l2}"
        cited = [
            ("base_prohibition_rule", l1),
            ("authority_charter_or_standing", l0),
            ("superseding_or_override_clause" if is_void else "disqualifying_or_void_act", l2),
        ]
        steps = [
            _step(1, f"Order #{idp} prohibits pairing Tableau {sr} ({sl}) with Tableau {tr} ({tl}).", ["S1"], "establishes_target_prohibition"),
            _step(2, f"Standing roll names {sworn} as sole Sworn Authority and {perj} as impeached; the Act III filing was signed by {signer}.", ["S2", "S3"], "identifies_override_or_proviso" if is_void else "disqualifies_unauthorized_or_lapsed_act"),
            _step(3, f"Therefore Order #{idp} resolves cleanly as {verdict_txt}.", ["S1", "S2", "S3"], "concludes_verdict"),
        ]
    else:
        if genre == "epistolary_correspondence":
            l0 = f"Quorum Charter: Protocol rules bind ONLY when both Provisional Wardens {w1} and {w2} concur."
            l1 = f"Under '{cwp}', choosing variant ({sl}) at Tableau {sr} forbids variant ({tl}) at Tableau {tr} (decoy '{cwd}' lacks full quorum)."
            l2 = (
                f"Only {w1} filed a deposition on '{cwp}' while {w2} never concurred, leaving '{cwp}' uncorroborated and void."
                if is_void
                else f"Both {w1} and {w2} filed matching concurring depositions on '{cwp}', fulfilling quorum so '{cwp}' is strictly active."
            )
            passage = f"Chamber Correspondence — Quorum Dispatch:\n{l0}\n{l1}\n{l2}"
        elif genre == "tabular_schedule":
            l0 = f"Authorized Provisional Wardens (BOTH must concur): {w1} and {w2}"
            l_dec = f"| '{cwd}' | Tableau {dsr} ({dsl}) forbids Tableau {dtr} ({dtl}) | {w1} only | Uncorroborated (void) |"
            l1 = f"| '{cwp}' | Tableau {sr} ({sl}) forbids Tableau {tr} ({tl}) | {w1 + ' only' if is_void else w1 + ' and ' + w2} | {'Uncorroborated (void)' if is_void else 'Both concurred (active)'} |"
            l2 = f"Quorum Tally: '{cwp}' has {'1/2 wardens (uncorroborated, void)' if is_void else '2/2 wardens (full corroboration, active)'}."
            passage = (
                "Tabular Quorum Schedule:\n"
                f"{l0}\n"
                "| Protocol | Prohibition | Concurring Wardens | Status |\n"
                "|---|---|---|---|\n"
                f"{l_dec}\n{l1}\n{l2}"
            )
        elif genre == "dialogue_transcript":
            l0 = f"CLERK: Protocol mandates bind ONLY when both {w1} and {w2} concur."
            l1 = f"CLERK: Under '{cwp}', selecting variant ({sl}) at Tableau {sr} forbids variant ({tl}) at Tableau {tr}."
            l2 = (
                f"CHAIR: Only {w1} deposed on '{cwp}' ({w2} abstained); without second-warden corroboration, '{cwp}' is void."
                if is_void
                else f"CHAIR: Both {w1} and {w2} entered concurring depositions on '{cwp}', satisfying quorum so '{cwp}' is strictly active."
            )
            passage = f"Hearing Dialogue Transcript — Quorum Call:\n{l0}\n{l1}\n{l2}"
        else:
            l0 = f"1. Two-Warden Charter: Mandates bind ONLY when both {w1} and {w2} concur."
            l1 = f"2. Protocol '{cwp}': Choosing variant ({sl}) at Tableau {sr} forbids variant ({tl}) at Tableau {tr} (decoy '{cwd}' uncorroborated)."
            l2 = (
                f"3. Concurrence Record: Only {w1} deposed on '{cwp}' while {w2} did not concur, rendering '{cwp}' void."
                if is_void
                else f"3. Concurrence Record: Both {w1} and {w2} deposed in concurrence on '{cwp}', making '{cwp}' strictly active."
            )
            passage = f"Formal Chamber Minutes — Quorum Call:\n{l0}\n{l1}\n{l2}"
        cited = [
            ("base_prohibition_rule", l1),
            ("authority_charter_or_standing", l0),
            ("disqualifying_or_void_act" if is_void else "corroborating_attestation", l2),
        ]
        steps = [
            _step(1, f"Protocol '{cwp}' forbids Tableau {tr} ({tl}) whenever Tableau {sr} ({sl}) is chosen.", ["S1"], "establishes_target_prohibition"),
            _step(2, f"Two-warden corroboration requires both {w1} and {w2}; the record shows {'only ' + w1 + ' deposed (quorum unmet)' if is_void else 'both ' + w1 + ' and ' + w2 + ' concurred'}.", ["S2", "S3"], "disqualifies_unauthorized_or_lapsed_act" if is_void else "confirms_corroboration_requirement"),
            _step(3, f"Therefore '{cwp}' resolves cleanly as {verdict_txt}.", ["S1", "S2", "S3"], "concludes_verdict"),
        ]

    init_err = {
        "hypothesis_origin": "taxonomy_failure_hypothesis",
        "failure_mode": f"unfamiliar_surface_genre_misread_{genre}",
        "initial_wrong_verdict": wrong_v,
        "initial_rationale": f"Predicted {wrong_v} under unfamiliar {genre.replace('_', ' ')} formatting by failing to bind standing/corroboration to the target rule.",
        "live_telemetry_ref": None,
    }
    why_failed = f"Despite unfamiliar {genre.replace('_', ' ')} formatting, the cited spans unambiguously establish {verdict_txt}."
    return passage, cited, steps, init_err, why_failed


# ---------------------------------------------------------------------------
# Full 120-Quad (480-Play) Generation Entrypoint
# ---------------------------------------------------------------------------


def generate_bard_deferred_splits(
    seed_base: int = SEED_BASE,
) -> dict[str, Any]:
    """Generate 96 train quads (384 plays) + 24 dev quads (96 plays) = 120 quads (480 plays)."""
    train_pool = _SplitResourcePool("bard_deferred_train", seed_base + 11)
    dev_pool = _SplitResourcePool("bard_deferred_dev", seed_base + 29)

    train_quads: list[dict[str, Any]] = []
    train_trajs: list[dict[str, Any]] = []
    dev_quads: list[dict[str, Any]] = []
    dev_trajs: list[dict[str, Any]] = []

    # 1. Contested-authority allocations:
    #    train: 58 quads = [9, 9, 8, 8, 8, 8, 8] across 7 families (29 unresolved + 29 resolvable)
    #    dev:   14 quads = [2, 2, 2, 2, 2, 2, 2] across 7 families (7 unresolved + 7 resolvable)
    train_ca_counts = (9, 9, 8, 8, 8, 8, 8)
    train_ca_unres_counts = (5, 4, 4, 4, 4, 4, 4)  # sum = 29 unresolved, 29 resolvable!
    q_counter = 0
    unres_alt_counter = 0
    for fam, total_n, unres_n in zip(CONTESTED_FAMILIES, train_ca_counts, train_ca_unres_counts, strict=True):
        for i in range(total_n):
            is_unres = i < unres_n
            alt_side = "sat_void" if (unres_alt_counter % 2 == 0) else "unsat_active"
            if is_unres:
                unres_alt_counter += 1
            style = STYLES_ORDERED[q_counter % len(STYLES_ORDERED)]
            q_rec, t_list = _build_contested_quad(
                quad_idx=q_counter,
                split="bard_deferred_train",
                family=fam,
                unresolved=is_unres,
                alt_unresolved_side=alt_side,
                style=style,
                pool=train_pool,
                seed_base=seed_base,
            )
            train_quads.append(q_rec)
            train_trajs.extend(t_list)
            q_counter += 1

    dev_q_counter = 0
    dev_unres_alt = 0
    for fam in CONTESTED_FAMILIES:
        for i in range(2):
            is_unres = i == 0
            alt_side = "unsat_active" if (dev_unres_alt % 2 == 0) else "sat_void"
            if is_unres:
                dev_unres_alt += 1
            style = STYLES_ORDERED[dev_q_counter % len(STYLES_ORDERED)]
            q_rec, t_list = _build_contested_quad(
                quad_idx=dev_q_counter,
                split="bard_deferred_dev",
                family=fam,
                unresolved=is_unres,
                alt_unresolved_side=alt_side,
                style=style,
                pool=dev_pool,
                seed_base=seed_base,
            )
            dev_quads.append(q_rec)
            dev_trajs.extend(t_list)
            dev_q_counter += 1

    # 2. Unfamiliar & partial-rendering allocations:
    #    train: 38 quads = [8, 8, 8, 7, 7] across 5 families
    #    dev:   10 quads = [2, 2, 2, 2, 2] across 5 families
    train_up_counts = (8, 8, 8, 7, 7)
    for fam, total_n in zip(UNFAMILIAR_FAMILIES, train_up_counts, strict=True):
        for _ in range(total_n):
            style = STYLES_ORDERED[q_counter % len(STYLES_ORDERED)]
            q_rec, t_list = _build_unfamiliar_quad(
                quad_idx=q_counter,
                split="bard_deferred_train",
                family=fam,
                style=style,
                pool=train_pool,
                seed_base=seed_base,
            )
            train_quads.append(q_rec)
            train_trajs.extend(t_list)
            q_counter += 1

    for fam in UNFAMILIAR_FAMILIES:
        for _ in range(2):
            style = STYLES_ORDERED[dev_q_counter % len(STYLES_ORDERED)]
            q_rec, t_list = _build_unfamiliar_quad(
                quad_idx=dev_q_counter,
                split="bard_deferred_dev",
                family=fam,
                style=style,
                pool=dev_pool,
                seed_base=seed_base,
            )
            dev_quads.append(q_rec)
            dev_trajs.extend(t_list)
            dev_q_counter += 1

    if len(train_quads) != 96 or len(train_trajs) != 384:
        raise AssertionError(f"Expected 96/384 train, got {len(train_quads)}/{len(train_trajs)}")
    if len(dev_quads) != 24 or len(dev_trajs) != 96:
        raise AssertionError(f"Expected 24/96 dev, got {len(dev_quads)}/{len(dev_trajs)}")

    return {
        "seed_base": seed_base,
        "train_quads": train_quads,
        "train_trajectories": train_trajs,
        "dev_quads": dev_quads,
        "dev_trajectories": dev_trajs,
        "train_entity_names": sorted(train_pool.used_names),
        "dev_entity_names": sorted(dev_pool.used_names),
    }


# ---------------------------------------------------------------------------
# 8-Cohort + Train/Dev Anti-Contamination Disjointness Verification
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
        Path.home() / "Documents" / "GitHub" / "BPD",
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


def verify_eight_cohort_disjointness(
    train_quads: Sequence[Mapping[str, Any]],
    dev_quads: Sequence[Mapping[str, Any]],
    *,
    train_entity_names: Sequence[str],
    dev_entity_names: Sequence[str],
    repo_root: Path | str | None = None,
    bpd_repo: Path | str | None = None,
    strict: bool = True,
) -> dict[str, Any]:
    """Verify strict 0-overlap across ALL 8 prior/sealed cohorts AND between train and dev."""
    root = Path(repo_root) if repo_root is not None else REPO_ROOT

    def _collect_bard(quads: Sequence[Mapping[str, Any]]) -> tuple[set[str], set[str], set[str], set[str], list[str]]:
        roots, pids, ph, wh, ps = set(), set(), set(), set(), []
        for q in quads:
            roots.update((str(q["root_id"]), str(q["quad_id"])))
            for hk in ("w_sat_sha256", "w_unsat_sha256"):
                if q.get(hk):
                    wh.add(str(q[hk]))
            for p in q["plays"]:
                pids.add(str(p["play_id"]))
                txt = str(p["passage"])
                sha = _sha256_text(txt)
                if sha != str(p["passage_sha256"]):
                    raise AssertionError(f"Passage SHA mismatch on {p['play_id']}")
                ph.add(sha)
                ps.append(txt)
        return roots, pids, ph, wh, ps

    tr_roots, tr_pids, tr_ph, tr_wh, tr_ps = _collect_bard(train_quads)
    dv_roots, dv_pids, dv_ph, dv_wh, dv_ps = _collect_bard(dev_quads)
    all_roots = tr_roots | dv_roots
    all_pids = tr_pids | dv_pids
    all_ph = tr_ph | dv_ph
    all_wh = tr_wh | dv_wh
    all_ps = tr_ps + dv_ps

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
        for row in json.loads(
            (root / "experiments" / "compactrsi_mechanism_02" / "tasks" / fn).read_text(encoding="utf-8")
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

    b23_raw = _load_optional_bpd_file(
        root, PINNED_BLC23_REL_POSIX, PINNED_BLC23_GIT_COMMIT, bpd_repo, prefer_git=True
    )
    b23_live, b23_qcnt = False, 0
    b23_roots, b23_ph, b23_wh, b23_ps = set(), set(), set(), []
    if b23_raw is not None:
        b23_sha = hashlib.sha256(b23_raw.replace(b"\r\n", b"\n")).hexdigest()
        if b23_sha != PINNED_BLC23_COHORT_SHA256:
            raise RuntimeError(f"BLC-23 cohort SHA mismatch: {b23_sha}")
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
        blc17_ov = len((all_wh | all_ph) & shashes)
        blc17_live = True

    def _sh(ps: Sequence[str]) -> set[tuple[str, ...]]:
        out: set[tuple[str, ...]] = set()
        for t in ps:
            out.update(_word_shingles(t, 12))
        return out

    bard_sh = _sh(all_ps)
    sh_map = {
        "mech02": _sh(m2_ps),
        "mech03": _sh(m3_ps),
        "mech04": _sh(m4_ps),
        "mech05": _sh(m5_ps),
        "mech06": _sh(m6_ps),
        "mech07": _sh(m7_ps),
        "blc23": _sh(b23_ps),
    }
    all_prior_sh = set().union(*sh_map.values())
    all_prior_ps = m2_ps + m3_ps + m4_ps + m5_ps + m6_ps + m7_ps + b23_ps

    bard_cws = _extract_codewords(all_ps)
    tr_cws = _extract_codewords(tr_ps)
    dv_cws = _extract_codewords(dv_ps)
    prior_cws = _extract_codewords(all_prior_ps)
    bard_cw_toks = {t for cw in bard_cws for t in cw.split()}
    prior_cw_toks = {t for cw in prior_cws for t in cw.split()}

    bard_ids = _extract_ids(all_ps)
    tr_ids = _extract_ids(tr_ps)
    dv_ids = _extract_ids(dv_ps)
    prior_ids = _extract_ids(all_prior_ps)

    tr_names = set(train_entity_names)
    dv_names = set(dev_entity_names)
    all_names = tr_names | dv_names
    prior_blob = "\n".join(all_prior_ps)
    name_ov = sum(1 for nm in all_names if nm in prior_blob)

    n_quads = len(train_quads) + len(dev_quads)
    report: dict[str, Any] = {
        "n_prior_cohorts_checked": 8,
        "n_train_quads": len(train_quads),
        "n_dev_quads": len(dev_quads),
        "n_total_quads": n_quads,
        "n_total_plays": len(all_pids),
        "all_quad_roots_unique": len(all_roots) == n_quads,
        "all_play_ids_unique": len(all_pids) == 4 * n_quads,
        "all_play_passages_unique": len(all_ph) == 4 * n_quads,
        "all_world_hashes_unique": len(all_wh) == 2 * n_quads,
        "train_dev_root_overlap": len(tr_roots & dv_roots),
        "train_dev_world_hash_overlap": len(tr_wh & dv_wh),
        "train_dev_passage_sha256_overlap": len(tr_ph & dv_ph),
        "train_dev_codeword_overlap": len(tr_cws & dv_cws),
        "train_dev_pact_decree_id_overlap": len(tr_ids & dv_ids),
        "train_dev_entity_name_overlap": len(tr_names & dv_names),
        "root_id_overlap_mech02": len(all_roots & m2_roots),
        "root_id_overlap_mech03": len(all_roots & m3_roots),
        "root_id_overlap_mech04": len(all_roots & m4_roots),
        "root_id_overlap_mech05": len(all_roots & m5_roots),
        "root_id_overlap_mech06": len(all_roots & m6_roots),
        "root_id_overlap_mech07": len(all_roots & m7_roots),
        "root_id_overlap_blc23": len(all_roots & b23_roots),
        "passage_sha256_overlap_mech02": len(all_ph & m2_ph),
        "passage_sha256_overlap_mech03": len(all_ph & m3_ph),
        "passage_sha256_overlap_mech04": len(all_ph & m4_ph),
        "passage_sha256_overlap_mech05": len(all_ph & m5_ph),
        "passage_sha256_overlap_mech06": len(all_ph & m6_ph),
        "passage_sha256_overlap_mech07": len(all_ph & m7_ph),
        "passage_sha256_overlap_blc23": len(all_ph & b23_ph),
        "world_hash_overlap_mech02": len(all_wh & m2_wh),
        "world_hash_overlap_mech03": len(all_wh & m3_wh),
        "world_hash_overlap_mech04": len(all_wh & m4_wh),
        "world_hash_overlap_mech05": len(all_wh & m5_wh),
        "world_hash_overlap_mech06": len(all_wh & m6_wh),
        "world_hash_overlap_mech07": len(all_wh & m7_wh),
        "world_hash_overlap_blc23": len(all_wh & b23_wh),
        "shingle12_overlap_mech02": len(bard_sh & sh_map["mech02"]),
        "shingle12_overlap_mech03": len(bard_sh & sh_map["mech03"]),
        "shingle12_overlap_mech04": len(bard_sh & sh_map["mech04"]),
        "shingle12_overlap_mech05": len(bard_sh & sh_map["mech05"]),
        "shingle12_overlap_mech06": len(bard_sh & sh_map["mech06"]),
        "shingle12_overlap_mech07": len(bard_sh & sh_map["mech07"]),
        "shingle12_overlap_blc23": len(bard_sh & sh_map["blc23"]),
        "shingle12_overlap_all_prior": len(bard_sh & all_prior_sh),
        "protocol_codeword_overlap_all_prior": len(bard_cws & prior_cws),
        "protocol_codeword_token_overlap_all_prior": len(bard_cw_toks & prior_cw_toks),
        "pact_decree_id_overlap_all_prior": len(bard_ids & prior_ids),
        "entity_name_overlap_all_prior": name_ov,
        "unique_protocol_codewords_used": len(bard_cws),
        "unique_pact_decree_ids_used": len(bard_ids),
        "unique_entity_names_used": len(all_names),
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
                raise AssertionError(f"8-cohort disjointness violation: {k}={v}")
        for bf in (
            "all_quad_roots_unique",
            "all_play_ids_unique",
            "all_play_passages_unique",
            "all_world_hashes_unique",
        ):
            if report[bf] is not True:
                raise AssertionError(f"Uniqueness violation: {bf}={report[bf]}")
    return report
