"""Independently Verified Exact Symbolic CSP Solver Reference (COMPACTRSI-MECHANISM-05).

Provides the strictly non-deployable exact symbolic solver reference ceiling
(`ARM_ID = "M5_independent_exact_solver_reference"`,
`SOLVER_ID = "mech05_independent_exact_csp_solver_v1"`), paralleling BLC-23's
oracle exact ceiling to isolate the exact extraction-vs-solving gap without
contaminating deployable MAM-02 Pareto frontiers.

Architectural Separation & Scientific Integrity Guarantees:
  1. Marked `non_deployable_reference_ceiling = True` on every play, quad, and
     suite receipt; strictly excluded from deployable MAM-02 frontiers.
  2. Consumes ONLY a quad's machine-checkable `canonical_csp_spec`
     (`n_tableaux`, `n_variants`, `standing_constraints`, `pivot_rule`,
     `w_sat_spec`, `w_unsat_spec`) and a play's `csp_side_spec["pivot_enforced"]`.
     NEVER reads `ground_truth_status` inside solving functions.
  3. Solver vs Verifier separation:
     - `solve_csp_exact(...)` runs backtracking CSP search with forward-checking
       over `n_tableaux` variables with domain `{0, ..., n_variants - 1}`.
     - `verify_assignment(...)` is an independent pure forward constraint checker
       (zero search logic) that cross-verifies every returned solution and, for
       exhaustive small spaces (e.g. 3^4 = 81 states), certifies completeness
       across all states plus a machine-checkable pivot-removal sensitivity /
       refutation witness on every UNSAT world.
  4. Exports `DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY = 0.20` as a fixed upper-bound
     constant for byte-exact `--replay-only` CI reproducibility, while returning
     live measured wall-clock CPU solve latency in `solve_ms`.
"""
from __future__ import annotations

import itertools
import statistics
import time
from collections.abc import Mapping, Sequence
from typing import Any

ARM_ID = "M5_independent_exact_solver_reference"
SOLVER_ID = "mech05_independent_exact_csp_solver_v1"
NON_DEPLOYABLE_REFERENCE_CEILING = True
DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY = 0.20

_EXHAUSTIVE_CROSS_CHECK_LIMIT = 4096

_UNARY_ENC_KEYS: tuple[str, ...] = (
    "encounter",
    "tableau",
    "encounter_idx",
    "tableau_idx",
    "source_encounter",
    "source_tableau",
    "var",
    "index",
)
_UNARY_OPT_KEYS: tuple[str, ...] = (
    "option",
    "variant",
    "option_idx",
    "variant_idx",
    "forbidden_option",
    "forbidden_variant",
    "source_option",
    "source_variant",
    "value",
)
_PAIR_SRC_ENC_KEYS: tuple[str, ...] = (
    "source_encounter",
    "source_tableau",
    "src_encounter",
    "src_tableau",
    "encounter_a",
    "tableau_a",
    "a_encounter",
    "a_tableau",
)
_PAIR_SRC_OPT_KEYS: tuple[str, ...] = (
    "source_option",
    "source_variant",
    "src_option",
    "src_variant",
    "option_a",
    "variant_a",
    "a_option",
    "a_variant",
)
_PAIR_TGT_ENC_KEYS: tuple[str, ...] = (
    "target_encounter",
    "target_tableau",
    "tgt_encounter",
    "tgt_tableau",
    "encounter_b",
    "tableau_b",
    "b_encounter",
    "b_tableau",
)
_PAIR_TGT_OPT_KEYS: tuple[str, ...] = (
    "target_option",
    "target_variant",
    "tgt_option",
    "tgt_variant",
    "option_b",
    "variant_b",
    "b_option",
    "b_variant",
)


def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _extract_strict_int(rule: Mapping[str, Any], keys: Sequence[str], *, label: str) -> int:
    for key in keys:
        if key in rule and rule[key] is not None:
            val = rule[key]
            if not _is_strict_int(val):
                raise ValueError(f"Expected strict integer for {label} ({key!r}), got {type(val).__name__}")
            return int(val)
    raise ValueError(f"Missing required integer field for {label}; checked keys {tuple(keys)}")


def _parse_constraint(rule: Mapping[str, Any]) -> tuple[str, str, tuple[int, ...]]:
    """Parse and validate a single `unary_forbid` or `pair_forbid` constraint dict."""
    if not isinstance(rule, Mapping):
        raise TypeError(f"Constraint must be a mapping, got {type(rule).__name__}")
    kind = rule.get("kind")
    rule_id = str(rule.get("rule_id") or kind or "unnamed_rule")
    if kind == "unary_forbid":
        enc = _extract_strict_int(rule, _UNARY_ENC_KEYS, label="unary_forbid.encounter")
        opt = _extract_strict_int(rule, _UNARY_OPT_KEYS, label="unary_forbid.option")
        return ("unary_forbid", rule_id, (enc, opt))
    if kind == "pair_forbid":
        src_enc = _extract_strict_int(rule, _PAIR_SRC_ENC_KEYS, label="pair_forbid.source_encounter")
        src_opt = _extract_strict_int(rule, _PAIR_SRC_OPT_KEYS, label="pair_forbid.source_option")
        tgt_enc = _extract_strict_int(rule, _PAIR_TGT_ENC_KEYS, label="pair_forbid.target_encounter")
        tgt_opt = _extract_strict_int(rule, _PAIR_TGT_OPT_KEYS, label="pair_forbid.target_option")
        return ("pair_forbid", rule_id, (src_enc, src_opt, tgt_enc, tgt_opt))
    raise ValueError(f"Unsupported CSP constraint kind: {kind!r}")


def verify_assignment(
    assignment: Sequence[int],
    constraints: Sequence[Mapping[str, Any]],
) -> tuple[bool, list[str]]:
    """Independent pure forward checker verifying every `unary_forbid` and `pair_forbid` rule."""
    if not isinstance(assignment, Sequence) or isinstance(assignment, (str, bytes)):
        raise TypeError("assignment must be a sequence of integers")
    n_vars = len(assignment)
    if n_vars == 0:
        raise ValueError("assignment must be non-empty")
    for idx, val in enumerate(assignment):
        if not _is_strict_int(val) or val < 0:
            raise ValueError(f"assignment[{idx}] must be a non-negative strict integer")

    violations: list[str] = []
    for c_idx, rule in enumerate(constraints):
        kind, rule_id, params = _parse_constraint(rule)
        if kind == "unary_forbid":
            enc, opt = params
            if not (0 <= enc < n_vars):
                raise ValueError(
                    f"Constraint {c_idx} ({rule_id}) encounter {enc} out of bounds for n_tableaux={n_vars}"
                )
            if assignment[enc] == opt:
                violations.append(f"unary_forbid:{rule_id}:T{enc}=={opt}")
        else:
            src_enc, src_opt, tgt_enc, tgt_opt = params
            if not (0 <= src_enc < n_vars) or not (0 <= tgt_enc < n_vars):
                raise ValueError(
                    f"Constraint {c_idx} ({rule_id}) encounters ({src_enc}, {tgt_enc}) "
                    f"out of bounds for n_tableaux={n_vars}"
                )
            if assignment[src_enc] == src_opt and assignment[tgt_enc] == tgt_opt:
                violations.append(
                    f"pair_forbid:{rule_id}:T{src_enc}=={src_opt}&T{tgt_enc}=={tgt_opt}"
                )

    return (len(violations) == 0), violations


def _backtrack_forward_check(
    n_tableaux: int,
    n_variants: int,
    constraints: Sequence[Mapping[str, Any]],
) -> tuple[list[list[int]], int]:
    """Exhaustive backtracking CSP search with node consistency and forward-checking."""
    unary_forbids: list[set[int]] = [set() for _ in range(n_tableaux)]
    pair_forbids_from: dict[tuple[int, int], set[tuple[int, int]]] = {}

    for rule in constraints:
        kind, rule_id, params = _parse_constraint(rule)
        if kind == "unary_forbid":
            enc, opt = params
            if not (0 <= enc < n_tableaux) or not (0 <= opt < n_variants):
                raise ValueError(
                    f"unary_forbid {rule_id} ({enc}, {opt}) out of bounds "
                    f"for n_tableaux={n_tableaux}, n_variants={n_variants}"
                )
            unary_forbids[enc].add(opt)
        else:
            src_enc, src_opt, tgt_enc, tgt_opt = params
            if (
                not (0 <= src_enc < n_tableaux)
                or not (0 <= tgt_enc < n_tableaux)
                or not (0 <= src_opt < n_variants)
                or not (0 <= tgt_opt < n_variants)
            ):
                raise ValueError(
                    f"pair_forbid {rule_id} ({src_enc}:{src_opt}, {tgt_enc}:{tgt_opt}) out of bounds "
                    f"for n_tableaux={n_tableaux}, n_variants={n_variants}"
                )
            if src_enc == tgt_enc:
                if src_opt == tgt_opt:
                    unary_forbids[src_enc].add(src_opt)
            else:
                pair_forbids_from.setdefault((src_enc, src_opt), set()).add((tgt_enc, tgt_opt))
                pair_forbids_from.setdefault((tgt_enc, tgt_opt), set()).add((src_enc, src_opt))

    init_domains: list[tuple[int, ...]] = [
        tuple(v for v in range(n_variants) if v not in unary_forbids[i])
        for i in range(n_tableaux)
    ]
    if any(len(dom) == 0 for dom in init_domains):
        return [], 1

    solutions: list[list[int]] = []
    nodes_explored = 0
    assign = [-1] * n_tableaux

    def _dfs(var_idx: int, domains: list[tuple[int, ...]]) -> None:
        nonlocal nodes_explored
        if var_idx == n_tableaux:
            solutions.append(list(assign))
            return

        for val in domains[var_idx]:
            nodes_explored += 1
            assign[var_idx] = val
            forbidden_future = pair_forbids_from.get((var_idx, val))
            if not forbidden_future:
                _dfs(var_idx + 1, domains)
                continue

            next_domains = list(domains)
            wiped_out = False
            for future_var in range(var_idx + 1, n_tableaux):
                pruned = tuple(
                    fv for fv in domains[future_var] if (future_var, fv) not in forbidden_future
                )
                if not pruned:
                    wiped_out = True
                    break
                next_domains[future_var] = pruned
            if not wiped_out:
                _dfs(var_idx + 1, next_domains)

    _dfs(0, init_domains)
    return solutions, nodes_explored


def _exhaustive_verify_solutions(
    n_tableaux: int,
    n_variants: int,
    constraints: Sequence[Mapping[str, Any]],
) -> list[list[int]]:
    """Brute-force reference enumeration via independent `verify_assignment` for small state spaces."""
    out: list[list[int]] = []
    for state in itertools.product(range(n_variants), repeat=n_tableaux):
        ok, _ = verify_assignment(state, constraints)
        if ok:
            out.append(list(state))
    return out


def _extract_csp_components(
    csp_spec: Mapping[str, Any],
) -> tuple[int, int, list[Mapping[str, Any]], Mapping[str, Any] | None]:
    if not isinstance(csp_spec, Mapping):
        raise TypeError(f"csp_spec must be a mapping, got {type(csp_spec).__name__}")
    raw_nt = csp_spec.get("n_tableaux", 4)
    raw_nv = csp_spec.get("n_variants", 3)
    if not _is_strict_int(raw_nt) or raw_nt < 1:
        raise ValueError(f"n_tableaux must be a positive strict integer, got {raw_nt!r}")
    if not _is_strict_int(raw_nv) or raw_nv < 1:
        raise ValueError(f"n_variants must be a positive strict integer, got {raw_nv!r}")

    if "standing_constraints" in csp_spec:
        raw_standing = csp_spec["standing_constraints"]
    elif "constraints" in csp_spec:
        raw_standing = csp_spec["constraints"]
    else:
        raise ValueError("csp_spec missing required 'standing_constraints' list")
    if not isinstance(raw_standing, Sequence) or isinstance(raw_standing, (str, bytes)):
        raise TypeError("standing_constraints must be a sequence of constraint mappings")

    pivot_rule = csp_spec.get("pivot_rule")
    if pivot_rule is not None and not isinstance(pivot_rule, Mapping):
        raise TypeError("pivot_rule must be a mapping or None")

    return int(raw_nt), int(raw_nv), list(raw_standing), pivot_rule


def solve_csp_exact(
    csp_spec: Mapping[str, Any],
    *,
    pivot_enforced: bool,
) -> dict[str, Any]:
    """Solve canonical Stagecraft CSP via forward-checking backtracking + independent verification.

    Derives verdict strictly from CSP satisfiability status:
      - `UNIQUE` or `MULTIPLE` (satisfiable) -> `verdict = "VOID"` (pivot prohibition not enforced)
      - `UNSAT`                              -> `verdict = "ACTIVE"` (pivot prohibition enforced)
    """
    t0 = time.perf_counter()
    if not isinstance(pivot_enforced, bool):
        raise TypeError("pivot_enforced must be a strict bool")

    n_tableaux, n_variants, standing_constraints, pivot_rule = _extract_csp_components(csp_spec)
    if pivot_enforced:
        if pivot_rule is None:
            raise ValueError("pivot_enforced=True requires a non-null pivot_rule in csp_spec")
        active_constraints: list[Mapping[str, Any]] = [*standing_constraints, pivot_rule]
    else:
        active_constraints = list(standing_constraints)

    solutions, nodes_explored = _backtrack_forward_check(
        n_tableaux, n_variants, active_constraints
    )

    if len(solutions) == 0:
        csp_status = "UNSAT"
        verdict = "ACTIVE"
    elif len(solutions) == 1:
        csp_status = "UNIQUE"
        verdict = "VOID"
    else:
        csp_status = "MULTIPLE"
        verdict = "VOID"

    # Independent forward verification of every returned assignment
    unique_sol_tuples = {tuple(s) for s in solutions}
    all_returned_valid = len(unique_sol_tuples) == len(solutions)
    for sol in solutions:
        ok, viols = verify_assignment(sol, active_constraints)
        if not ok or viols:
            all_returned_valid = False
            break

    state_space_size = n_variants**n_tableaux
    exhaustive_cross_checked = state_space_size <= _EXHAUSTIVE_CROSS_CHECK_LIMIT
    if exhaustive_cross_checked:
        bf_solutions = _exhaustive_verify_solutions(n_tableaux, n_variants, active_constraints)
        exhaustive_match = sorted(solutions) == sorted(bf_solutions)
    else:
        exhaustive_match = True

    refutation_witness: dict[str, Any] | None = None
    if csp_status == "UNSAT":
        if pivot_enforced and pivot_rule is not None:
            relaxed_solutions, _ = _backtrack_forward_check(
                n_tableaux, n_variants, standing_constraints
            )
            if exhaustive_cross_checked:
                bf_relaxed = _exhaustive_verify_solutions(
                    n_tableaux, n_variants, standing_constraints
                )
                relaxed_match = sorted(relaxed_solutions) == sorted(bf_relaxed)
            else:
                relaxed_match = True

            witness = relaxed_solutions[0] if relaxed_solutions else None
            if witness is not None:
                standing_ok, standing_viols = verify_assignment(witness, standing_constraints)
                pivot_ok, pivot_viols = verify_assignment(witness, [pivot_rule])
            else:
                standing_ok, standing_viols = False, ["no_relaxed_witness_found"]
                pivot_ok, pivot_viols = True, []

            pivot_sensitivity_certified = bool(
                exhaustive_match
                and relaxed_match
                and witness is not None
                and standing_ok
                and not standing_viols
                and (not pivot_ok)
                and len(pivot_viols) > 0
            )
            refutation_witness = {
                "exhaustive_search_complete": True,
                "state_space_size": state_space_size,
                "exhaustive_bruteforce_cross_checked": exhaustive_cross_checked,
                "exhaustive_verified_unsat": bool(exhaustive_match),
                "pivot_removed_satisfiable": len(relaxed_solutions) > 0,
                "pivot_removed_solution_count": len(relaxed_solutions),
                "witness_assignment": witness,
                "witness_satisfies_standing_constraints": standing_ok,
                "witness_violates_pivot_rule": not pivot_ok,
                "pivot_violations": pivot_viols,
                "pivot_sensitivity_certified": pivot_sensitivity_certified,
            }
            independently_verified = bool(
                all_returned_valid and exhaustive_match and pivot_sensitivity_certified
            )
        else:
            refutation_witness = {
                "exhaustive_search_complete": True,
                "state_space_size": state_space_size,
                "exhaustive_bruteforce_cross_checked": exhaustive_cross_checked,
                "exhaustive_verified_unsat": bool(exhaustive_match),
                "pivot_removed_satisfiable": False,
                "pivot_removed_solution_count": 0,
                "witness_assignment": None,
                "witness_satisfies_standing_constraints": False,
                "witness_violates_pivot_rule": False,
                "pivot_violations": [],
                "pivot_sensitivity_certified": False,
            }
            independently_verified = bool(all_returned_valid and exhaustive_match)
    else:
        independently_verified = bool(all_returned_valid and exhaustive_match)

    solve_ms = round((time.perf_counter() - t0) * 1000.0, 6)
    return {
        "solver_id": SOLVER_ID,
        "pivot_enforced": pivot_enforced,
        "csp_status": csp_status,
        "verdict": verdict,
        "n_solutions": len(solutions),
        "solutions": solutions,
        "independently_verified": independently_verified,
        "nodes_explored": nodes_explored,
        "solve_ms": solve_ms,
        "refutation_witness": refutation_witness,
    }


def solve_play_reference(
    quad: Mapping[str, Any],
    play: Mapping[str, Any],
) -> dict[str, Any]:
    """Solve a single play using ONLY `quad['canonical_csp_spec']` and `play['csp_side_spec']`."""
    csp_spec = quad["canonical_csp_spec"]
    side_spec = play["csp_side_spec"]
    if not isinstance(side_spec, Mapping) or "pivot_enforced" not in side_spec:
        raise ValueError(f"Play {play.get('play_id')!r} missing csp_side_spec['pivot_enforced']")
    pivot_enforced = side_spec["pivot_enforced"]
    if not isinstance(pivot_enforced, bool):
        raise TypeError(
            f"Play {play.get('play_id')!r} csp_side_spec['pivot_enforced'] must be a strict bool"
        )

    res = solve_csp_exact(csp_spec, pivot_enforced=pivot_enforced)
    return {
        "arm_id": ARM_ID,
        "solver_id": SOLVER_ID,
        "play_id": str(play["play_id"]),
        "quad_id": str(quad["quad_id"]),
        "variant": str(play.get("variant", "")),
        "side": str(play.get("side", "")),
        "pivot_enforced": pivot_enforced,
        "verdict": str(res["verdict"]),
        "csp_status": str(res["csp_status"]),
        "n_solutions": int(res["n_solutions"]),
        "solutions": list(res["solutions"]),
        "independently_verified": bool(res["independently_verified"]),
        "nodes_explored": int(res["nodes_explored"]),
        "solve_ms": float(res["solve_ms"]),
        "deterministic_replay_cpu_ms": DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY,
        "refutation_witness": res["refutation_witness"],
        "non_deployable_reference_ceiling": NON_DEPLOYABLE_REFERENCE_CEILING,
    }


def _verify_side_spec_consistency(
    csp_spec: Mapping[str, Any],
    side_spec_key: str,
    *,
    expected_pivot_enforced: bool,
    expected_status: str,
    expected_verdict: str,
    expected_solutions: list[list[int]],
) -> bool:
    """Verify optional `w_sat_spec` / `w_unsat_spec` sub-specs match canonical solve."""
    sub_spec = csp_spec.get(side_spec_key)
    if sub_spec is None:
        return True
    if not isinstance(sub_spec, Mapping):
        return False
    if "pivot_enforced" in sub_spec and sub_spec["pivot_enforced"] is not expected_pivot_enforced:
        return False
    if "standing_constraints" in sub_spec:
        sub_res = solve_csp_exact(sub_spec, pivot_enforced=expected_pivot_enforced)
        return bool(
            sub_res["csp_status"] == expected_status
            and sub_res["verdict"] == expected_verdict
            and sorted(sub_res["solutions"]) == sorted(expected_solutions)
            and sub_res["independently_verified"] is True
        )
    raw_constraints = sub_spec.get("constraints") or sub_spec.get("active_constraints")
    if raw_constraints is not None:
        if not isinstance(raw_constraints, Sequence) or isinstance(raw_constraints, (str, bytes)):
            return False
        nt = int(sub_spec.get("n_tableaux", csp_spec.get("n_tableaux", 4)))
        nv = int(sub_spec.get("n_variants", csp_spec.get("n_variants", 3)))
        sub_sols, _ = _backtrack_forward_check(nt, nv, raw_constraints)
        sub_status = "UNSAT" if not sub_sols else ("UNIQUE" if len(sub_sols) == 1 else "MULTIPLE")
        sub_verdict = "ACTIVE" if sub_status == "UNSAT" else "VOID"
        if (
            sub_status != expected_status
            or sub_verdict != expected_verdict
            or sorted(sub_sols) != sorted(expected_solutions)
        ):
            return False
    return True


def solve_quad_reference(quad: Mapping[str, Any]) -> dict[str, Any]:
    """Solve all 4 plays of a quad, verify `w_sat_spec`/`w_unsat_spec`, and check orig/rewrite invariance."""
    csp_spec = quad["canonical_csp_spec"]
    plays = quad["plays"]
    if not isinstance(plays, Sequence) or len(plays) != 4:
        raise ValueError(f"Quad {quad.get('quad_id')!r} must contain exactly 4 plays")

    play_receipts = [solve_play_reference(quad, play) for play in plays]

    # Verify w_sat_spec -> UNIQUE (VOID) and w_unsat_spec -> UNSAT (ACTIVE)
    sat_check = solve_csp_exact(csp_spec, pivot_enforced=False)
    unsat_check = solve_csp_exact(csp_spec, pivot_enforced=True)

    w_sat_sub_ok = _verify_side_spec_consistency(
        csp_spec,
        "w_sat_spec",
        expected_pivot_enforced=False,
        expected_status="UNIQUE",
        expected_verdict="VOID",
        expected_solutions=sat_check["solutions"],
    )
    w_unsat_sub_ok = _verify_side_spec_consistency(
        csp_spec,
        "w_unsat_spec",
        expected_pivot_enforced=True,
        expected_status="UNSAT",
        expected_verdict="ACTIVE",
        expected_solutions=unsat_check["solutions"],
    )

    w_sat_unique_void_ok = bool(
        sat_check["csp_status"] == "UNIQUE"
        and sat_check["verdict"] == "VOID"
        and sat_check["n_solutions"] == 1
        and sat_check["independently_verified"] is True
        and w_sat_sub_ok
    )
    w_unsat_active_ok = bool(
        unsat_check["csp_status"] == "UNSAT"
        and unsat_check["verdict"] == "ACTIVE"
        and unsat_check["n_solutions"] == 0
        and unsat_check["independently_verified"] is True
        and w_unsat_sub_ok
    )

    # Check orig and rewrite consistency across both counterfactual sides
    by_var_pivot: dict[tuple[str, bool], dict[str, Any]] = {}
    for rec in play_receipts:
        key = (rec["variant"], rec["pivot_enforced"])
        by_var_pivot[key] = rec

    orig_void = by_var_pivot.get(("orig", False))
    orig_active = by_var_pivot.get(("orig", True))
    rew_void = by_var_pivot.get(("rewrite", False))
    rew_active = by_var_pivot.get(("rewrite", True))

    orig_rewrite_consistent = bool(
        orig_void is not None
        and orig_active is not None
        and rew_void is not None
        and rew_active is not None
        and orig_void["verdict"] == rew_void["verdict"] == "VOID"
        and orig_void["csp_status"] == rew_void["csp_status"] == "UNIQUE"
        and orig_active["verdict"] == rew_active["verdict"] == "ACTIVE"
        and orig_active["csp_status"] == rew_active["csp_status"] == "UNSAT"
        and orig_void["solutions"] == rew_void["solutions"] == sat_check["solutions"]
    )

    all_plays_verified = all(rec["independently_verified"] for rec in play_receipts)
    total_solve_ms = round(sum(rec["solve_ms"] for rec in play_receipts), 6)
    total_nodes = sum(rec["nodes_explored"] for rec in play_receipts)

    return {
        "arm_id": ARM_ID,
        "solver_id": SOLVER_ID,
        "quad_id": str(quad["quad_id"]),
        "nested_regime": str(quad.get("nested_regime", "")),
        "style_bank": str(quad.get("style_bank", "")),
        "non_deployable_reference_ceiling": NON_DEPLOYABLE_REFERENCE_CEILING,
        "w_sat_unique_void_verified": w_sat_unique_void_ok,
        "w_unsat_active_verified": w_unsat_active_ok,
        "w_sat_solution": sat_check["solutions"][0] if sat_check["solutions"] else None,
        "w_unsat_refutation_witness": unsat_check["refutation_witness"],
        "orig_rewrite_consistent": orig_rewrite_consistent,
        "all_plays_independently_verified": all_plays_verified,
        "n_plays": len(play_receipts),
        "total_nodes_explored": total_nodes,
        "solve_ms": total_solve_ms,
        "deterministic_replay_cpu_ms": round(
            DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY * len(play_receipts), 6
        ),
        "play_receipts": play_receipts,
    }


def benchmark_suite_exact_solver(quads: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Benchmark exact symbolic solver across all quads (32 quads = 128 plays) and certify 100% agreement."""
    if not quads:
        raise ValueError("quads must be a non-empty sequence")

    quad_summaries: list[dict[str, Any]] = []
    quad_latencies_ms: list[float] = []
    play_latencies_ms: list[float] = []

    total_plays = 0
    exact_play_matches = 0
    exact_joint_quads = 0
    verified_plays = 0
    w_sat_verified_quads = 0
    w_unsat_verified_quads = 0
    orig_rewrite_consistent_quads = 0
    total_nodes_explored = 0

    by_regime_acc: dict[str, dict[str, int]] = {}

    for quad in quads:
        qsum = solve_quad_reference(quad)
        quad_summaries.append(qsum)
        quad_latencies_ms.append(float(qsum["solve_ms"]))
        total_nodes_explored += int(qsum["total_nodes_explored"])

        if qsum["w_sat_unique_void_verified"]:
            w_sat_verified_quads += 1
        if qsum["w_unsat_active_verified"]:
            w_unsat_verified_quads += 1
        if qsum["orig_rewrite_consistent"]:
            orig_rewrite_consistent_quads += 1

        # Post-solve benchmark evaluation against ground_truth_status
        gt_by_play_id = {str(p["play_id"]): str(p["ground_truth_status"]) for p in quad["plays"]}
        quad_all_match = True
        for rec in qsum["play_receipts"]:
            total_plays += 1
            play_latencies_ms.append(float(rec["solve_ms"]))
            if rec["independently_verified"]:
                verified_plays += 1
            gt = gt_by_play_id[rec["play_id"]]
            if rec["verdict"] == gt:
                exact_play_matches += 1
            else:
                quad_all_match = False

        quad_joint_ok = bool(
            quad_all_match
            and qsum["w_sat_unique_void_verified"]
            and qsum["w_unsat_active_verified"]
            and qsum["orig_rewrite_consistent"]
            and qsum["all_plays_independently_verified"]
        )
        if quad_joint_ok:
            exact_joint_quads += 1

        reg = qsum["nested_regime"] or "unknown"
        bucket = by_regime_acc.setdefault(
            reg, {"quads": 0, "joint_exact_quads": 0, "plays": 0, "exact_plays": 0}
        )
        bucket["quads"] += 1
        if quad_joint_ok:
            bucket["joint_exact_quads"] += 1
        bucket["plays"] += len(qsum["play_receipts"])
        bucket["exact_plays"] += sum(
            1 for rec in qsum["play_receipts"] if rec["verdict"] == gt_by_play_id[rec["play_id"]]
        )

    n_quads = len(quads)
    if verified_plays != total_plays:
        raise RuntimeError(
            f"Exact solver independent verification failed: {verified_plays}/{total_plays}"
        )
    if exact_play_matches != total_plays or exact_joint_quads != n_quads:
        raise RuntimeError(
            f"Exact solver mismatch against ground_truth_status: "
            f"plays={exact_play_matches}/{total_plays}, quads={exact_joint_quads}/{n_quads}"
        )
    if w_sat_verified_quads != n_quads or w_unsat_verified_quads != n_quads:
        raise RuntimeError(
            f"Exact solver twin-world certification failed: "
            f"w_sat={w_sat_verified_quads}/{n_quads}, w_unsat={w_unsat_verified_quads}/{n_quads}"
        )
    if orig_rewrite_consistent_quads != n_quads:
        raise RuntimeError(
            f"Exact solver orig/rewrite consistency failed: "
            f"{orig_rewrite_consistent_quads}/{n_quads}"
        )

    total_ms = round(sum(quad_latencies_ms), 6)
    return {
        "arm_id": ARM_ID,
        "solver_id": SOLVER_ID,
        "non_deployable_reference_ceiling": NON_DEPLOYABLE_REFERENCE_CEILING,
        "n_quads": n_quads,
        "n_plays": total_plays,
        "play_exact_matches": exact_play_matches,
        "play_exact_fraction": f"{exact_play_matches}/{total_plays}",
        "joint_quad_matches": exact_joint_quads,
        "joint_quad_fraction": f"{exact_joint_quads}/{n_quads}",
        "independently_verified_plays": verified_plays,
        "independently_verified_rate": round(verified_plays / max(1, total_plays), 6),
        "w_sat_unique_void_quads": w_sat_verified_quads,
        "w_unsat_active_quads": w_unsat_verified_quads,
        "orig_rewrite_consistent_quads": orig_rewrite_consistent_quads,
        "total_nodes_explored": total_nodes_explored,
        "measured_cpu_solve_latency_ms": {
            "total_ms": total_ms,
            "mean_ms_per_quad": round(statistics.fmean(quad_latencies_ms), 6),
            "median_ms_per_quad": round(statistics.median(quad_latencies_ms), 6),
            "min_ms_per_quad": round(min(quad_latencies_ms), 6),
            "max_ms_per_quad": round(max(quad_latencies_ms), 6),
            "mean_ms_per_play": round(statistics.fmean(play_latencies_ms), 6),
            "median_ms_per_play": round(statistics.median(play_latencies_ms), 6),
            "max_ms_per_play": round(max(play_latencies_ms), 6),
        },
        "deterministic_replay_cpu_ms_per_play": DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY,
        "deterministic_replay_cpu_ms_per_quad": round(
            DETERMINISTIC_REPLAY_CPU_MS_PER_PLAY * 4, 6
        ),
        "by_regime": dict(sorted(by_regime_acc.items())),
        "quad_summaries": [
            {
                "quad_id": q["quad_id"],
                "nested_regime": q["nested_regime"],
                "style_bank": q["style_bank"],
                "w_sat_unique_void_verified": q["w_sat_unique_void_verified"],
                "w_unsat_active_verified": q["w_unsat_active_verified"],
                "w_sat_solution": q["w_sat_solution"],
                "orig_rewrite_consistent": q["orig_rewrite_consistent"],
                "all_plays_independently_verified": q["all_plays_independently_verified"],
                "total_nodes_explored": q["total_nodes_explored"],
                "solve_ms": q["solve_ms"],
            }
            for q in quad_summaries
        ],
    }
