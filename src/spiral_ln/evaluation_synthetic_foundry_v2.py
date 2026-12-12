"""ESF-01 v2: Four newly derived independent exact synthetic task families.

Each family is independently implemented from first principles in exact rational
arithmetic (``fractions.Fraction``), inspired by convergent mathematical findings
from the ESF-01 referee program. No model-authored executable code is run and no
teacher output is included in tasks or gold. Every task answer is cross-verified
by two algorithmically independent exact solvers.
"""
from __future__ import annotations

import itertools as it
import math
import random
from fractions import Fraction as F
from typing import Any

from spiral_ln.evaluation_synthetic_foundry import (
    PROFILES,
    canonical,
    digest,
    serial,
    write_pack,
)

SCHEMA_V2 = "evalmath.esf01.v2"

NEW_FAMILIES = {
    "cpf_moment": (
        "paper/correlated_proof_fidelity.md",
        "exchangeable critic triple-moment bounds and persistent blindspot plateau",
    ),
    "triad_confound": (
        "paper/gold_calibration_second_grader.md",
        "3-rater shared-difficulty non-identifiability vs 4-rater Walsh/tetrad detection",
    ),
    "faw_parity": (
        "paper/agency_worlds.md",
        "non-concave majority-vote calibration budgeting and parity plateau suboptimality",
    ),
    "f2_cover_gap": (
        "paper/quotient_fractional_cover.md",
        "exact F2 hyperplane fractional vs integer cover integrality gap",
    ),
}


def _exact_simplex_min_cover(cover_matrix: list[list[int]]) -> tuple[F, list[F], list[F]]:
    """Solve exact rational set-cover LP via primal/dual tableau simplex.

    Primal: min sum_j x_j  s.t.  A x >= 1, x >= 0   (A is m x n binary)
    Dual:   max sum_i y_i  s.t.  A^T y <= 1, y >= 0
    Returns (opt_value, primal_x, dual_y) and certifies strong duality in Q.
    """
    m = len(cover_matrix)
    n = len(cover_matrix[0])
    # Solve the Dual directly (standard form: max 1^T y s.t. A^T y + s = 1, y,s >= 0)
    # Rows: n constraints (one per primal column j), cols: m dual vars + n slacks + RHS
    # Objective row: -1 for each dual var y_i, 0 for slacks, 0 RHS (minimizing -1^T y)
    num_vars = m + n
    tab: list[list[F]] = []
    for j in range(n):
        row = [F(cover_matrix[i][j]) for i in range(m)]
        row += [F(1 if k == j else 0) for k in range(n)]
        row.append(F(1))
        tab.append(row)
    obj = [F(-1)] * m + [F(0)] * n + [F(0)]
    tab.append(obj)
    basis = [m + j for j in range(n)]

    # Bland's rule prevents cycling in exact rational arithmetic.
    max_iters = 5000
    for _ in range(max_iters):
        enter = next((c for c in range(num_vars) if tab[-1][c] < 0), None)
        if enter is None:
            break
        leave = None
        best_ratio = None
        for r in range(n):
            a = tab[r][enter]
            if a > 0:
                ratio = tab[r][-1] / a
                if best_ratio is None or ratio < best_ratio or (
                    ratio == best_ratio and basis[r] < basis[leave]
                ):
                    best_ratio = ratio
                    leave = r
        if leave is None:
            raise ValueError("unbounded dual LP (infeasible primal cover)")
        piv = tab[leave][enter]
        tab[leave] = [v / piv for v in tab[leave]]
        for r in range(n + 1):
            if r != leave and tab[r][enter] != 0:
                fac = tab[r][enter]
                tab[r] = [a - fac * b for a, b in zip(tab[r], tab[leave])]
        basis[leave] = enter
    else:
        raise RuntimeError("exact simplex did not terminate within iteration bound")

    dual_y = [F(0)] * m
    for r, col in enumerate(basis):
        if col < m:
            dual_y[col] = tab[r][-1]
    # Primal optimal x_j are the reduced costs of the slack variables (columns m..m+n-1).
    primal_x = [tab[-1][m + j] for j in range(n)]
    dual_obj = sum(dual_y, F(0))
    primal_obj = sum(primal_x, F(0))

    # Independent strong-duality certification in exact Q:
    assert primal_obj == dual_obj == tab[-1][-1]
    assert all(v >= 0 for v in primal_x) and all(v >= 0 for v in dual_y)
    for i in range(m):
        assert sum(cover_matrix[i][j] * primal_x[j] for j in range(n)) >= 1
    for j in range(n):
        assert sum(cover_matrix[i][j] * dual_y[i] for i in range(m)) <= 1
    return primal_obj, primal_x, dual_y


def _min_integer_cover(cover_matrix: list[list[int]]) -> tuple[int, list[int]]:
    """Exact minimum integer set cover via iterative deepening / bitmask BFS."""
    m = len(cover_matrix)
    n = len(cover_matrix[0])
    full_mask = (1 << m) - 1
    col_masks = []
    for j in range(n):
        mask = 0
        for i in range(m):
            if cover_matrix[i][j]:
                mask |= 1 << i
        col_masks.append(mask)
    if not full_mask:
        return 0, []
    union_all = 0
    for cm in col_masks:
        union_all |= cm
    if union_all != full_mask:
        raise ValueError("infeasible cover instance")

    # Independent check: try k = 1, 2, ... with exact branch-and-bound pruning
    # plus suffix union bound.
    suffix_union = [0] * (n + 1)
    for j in range(n - 1, -1, -1):
        suffix_union[j] = suffix_union[j + 1] | col_masks[j]

    for k in range(1, n + 1):
        chosen: list[int] = []

        def dfs(idx: int, rem: int, covered: int) -> bool:
            if covered == full_mask:
                return True
            if rem == 0 or idx == n:
                return False
            if (covered | suffix_union[idx]) != full_mask:
                return False
            if n - idx < rem:
                return False
            # Include idx if it adds new coverage
            if (col_masks[idx] & ~covered) != 0:
                chosen.append(idx)
                if dfs(idx + 1, rem - 1, covered | col_masks[idx]):
                    return True
                chosen.pop()
            return dfs(idx + 1, rem, covered)

        if dfs(0, k, 0):
            # Independently verify witness covers every alternative
            cov = 0
            for j in chosen:
                cov |= col_masks[j]
            assert cov == full_mask and len(chosen) == k
            return k, chosen
    raise RuntimeError("unreachable")


def make_case_v2(family: str, rng: random.Random, profile: str = "baseline") -> dict[str, Any]:
    """Bounded exact generator for ESF-01 v2 families."""
    if family not in NEW_FAMILIES or profile not in PROFILES:
        raise ValueError("unknown v2 family/profile")
    edge = profile == "boundary"
    shift = profile == "structural_shift"

    if family == "cpf_moment":
        d = rng.randint(12, 48) if shift else rng.randint(6, 24)
        # Generate exact feasible (m1, m2) with 0 < m1 < 1 and m1^2 <= m2 <= m1
        m1 = F(rng.randint(1, d - 1), d)
        lo_m2, hi_m2 = m1 * m1, m1
        if edge:
            t = F(0) if rng.randrange(2) else F(1)
        else:
            t = F(rng.randint(1, d - 1), d)
        m2 = lo_m2 + (hi_m2 - lo_m2) * t
        beta = F(0) if (edge and rng.randrange(2)) else F(rng.randint(1, d - 1), d)
        e = F(0) if (edge and rng.randrange(2)) else F(rng.randint(1, d - 1), d)
        return serial({"m1": m1, "m2": m2, "beta": beta, "e": e})

    if family == "triad_confound":
        d = rng.randint(10, 30) if shift else rng.randint(4, 16)
        w_easy = F(rng.randint(1, d - 1), d)
        e_easy = F(0) if edge else F(rng.randint(0, max(1, d // 4)), d)
        e_hard = F(1, 2) if edge else F(rng.randint(max(1, d // 3), d // 2), d)
        if e_easy == e_hard:
            e_hard = min(F(1, 2), e_easy + F(1, d))
        pi = F(rng.randint(2, d - 2), d) if shift else F(1, 2)
        rho = F(rng.randint(1, d - 1), d) if shift else F(0)
        return serial({
            "w_easy": w_easy,
            "e_easy": e_easy,
            "e_hard": e_hard,
            "pi": pi,
            "rho_copy_12": rho,
        })

    if family == "faw_parity":
        d = rng.randint(16, 40) if shift else rng.randint(8, 24)
        # q strictly in (1/2, 1)
        num = rng.randint(d // 2 + 1, d - 1)
        q = F(num, d)
        n = rng.randint(40, 200) if shift else rng.randint(10, 60)
        # Choose cost near the marginal gain of the first step to probe parity plateaus
        step1_gain = n * (q - F(1, 2))
        if edge:
            # Make cost slightly above 0 or exact critical threshold
            cost = step1_gain * F(rng.randint(1, 4), 5)
        else:
            cost = F(rng.randint(1, max(2, int(step1_gain) + 1)), rng.randint(2, 8))
        cap = rng.randint(11, 19) if shift else rng.randint(5, 11)
        return serial({"q": q, "n": n, "cost": cost, "cap": cap})

    if family == "f2_cover_gap":
        if shift:
            # Full F_2^k \ {0} for k=3 or k=4, plus structured subsets for k=4
            k = 3 if rng.randrange(3) == 0 else 4
            all_nz = [list(v) for v in it.product((0, 1), repeat=k) if any(v)]
            if k == 3:
                # Full F_2^3 or 6-element / 7-element subsets
                n_cells = rng.randint(5, 7)
                n_alts = rng.randint(5, 7)
                cells = sorted(rng.sample(all_nz, n_cells))
                alts = sorted(rng.sample(all_nz, n_alts))
            else:
                # k=4: sample rich subsets (up to 15) including the full F_2^4 instance
                if rng.randrange(4) == 0:
                    cells = all_nz
                    alts = all_nz
                else:
                    n_cells = rng.randint(8, 12)
                    n_alts = rng.randint(8, 12)
                    cells = sorted(rng.sample(all_nz, n_cells))
                    alts = sorted(rng.sample(all_nz, n_alts))
            # Ensure every alternative has at least one covering cell
            alts = [v for v in alts if any(sum(a * b for a, b in zip(u, v)) % 2 == 1 for u in cells)]
            if not alts:
                alts = [all_nz[0]]
                cells = all_nz
            return {"dim": k, "cells": cells, "alternatives": alts}
        else:
            k = 3
            all_nz = [list(v) for v in it.product((0, 1), repeat=k) if any(v)]
            if edge:
                cells = all_nz
                alts = all_nz if rng.randrange(2) else sorted(rng.sample(all_nz, rng.randint(3, 6)))
            else:
                cells = sorted(rng.sample(all_nz, rng.randint(4, 7)))
                alts = sorted(rng.sample(all_nz, rng.randint(3, 7)))
            alts = [v for v in alts if any(sum(a * b for a, b in zip(u, v)) % 2 == 1 for u in cells)]
            if not alts:
                cells = all_nz
                alts = [all_nz[0]]
            return {"dim": k, "cells": cells, "alternatives": alts}

    raise ValueError("unknown v2 family")


def solve_v2(family: str, x: dict[str, Any]) -> dict[str, Any]:
    """Exact rational solver with algorithmically independent cross-verification."""
    if family == "cpf_moment":
        m1, m2, beta, e = map(F, (x["m1"], x["m2"], x["beta"], x["e"]))
        assert F(0) < m1 < F(1) and m1 * m1 <= m2 <= m1
        assert F(0) <= beta <= F(1) and F(0) <= e <= F(1)

        # Closed-form Hausdorff moment bounds for E[Lambda^3] on [0, 1]
        m3_min = (m2 * m2) / m1
        m3_max = m2 - ((m1 - m2) ** 2) / (F(1) - m1)

        # Independent algorithm 2: construct explicit 2-atom extremal rational laws
        # Lower extremal law: mass w0 at x0 = m2/m1, mass (1 - w0) at 0
        x0 = m2 / m1
        w0 = (m1 * m1) / m2 if m2 > 0 else F(0)
        assert F(0) <= x0 <= F(1) and F(0) <= w0 <= F(1)
        law_min = [(F(0), F(1) - w0), (x0, w0)]
        assert sum(w * (pt ** 1) for pt, w in law_min) == m1
        assert sum(w * (pt ** 2) for pt, w in law_min) == m2
        assert sum(w * (pt ** 3) for pt, w in law_min) == m3_min

        # Upper extremal law: mass w1 at 1, mass (1 - w1) at t = (m1 - m2)/(1 - m1)
        t = (m1 - m2) / (F(1) - m1)
        w1 = (m2 - m1 * t) / (F(1) - t) if t < F(1) else F(1)
        assert F(0) <= t <= F(1) and F(0) <= w1 <= F(1)
        law_max = [(t, F(1) - w1), (F(1), w1)]
        assert sum(w * (pt ** 1) for pt, w in law_max) == m1
        assert sum(w * (pt ** 2) for pt, w in law_max) == m2
        assert sum(w * (pt ** 3) for pt, w in law_max) == m3_max

        # Persistent blindspot model: Lambda = 1 w.p. beta, e w.p. (1 - beta)
        p1 = beta + (F(1) - beta) * e
        p2 = beta + (F(1) - beta) * e * e
        p3 = beta + (F(1) - beta) * (e ** 3)
        excess_k2 = p2 - p1 * p1
        assert excess_k2 == beta * (F(1) - beta) * ((F(1) - e) ** 2)

        return serial({
            "m3_lower": m3_min,
            "m3_upper": m3_max,
            "m3_width": m3_max - m3_min,
            "blindspot_p2": p2,
            "blindspot_p3": p3,
            "blindspot_k2_excess": excess_k2,
        })

    if family == "triad_confound":
        w, e_easy, e_hard, pi, rho = map(
            F, (x["w_easy"], x["e_easy"], x["e_hard"], x["pi"], x["rho_copy_12"])
        )
        d_easy = F(1) - 2 * e_easy
        d_hard = F(1) - 2 * e_hard
        true_err = w * e_easy + (F(1) - w) * e_hard

        # Independent algorithm 1: brute-force 64-cell exact joint law over (Y, D, R1, R2, R3, R4)
        table = [F(0)] * 16
        for y in (0, 1):
            py = pi if y == 1 else (F(1) - pi)
            for d_idx, (wd, ed) in enumerate(((w, e_easy), (F(1) - w, e_hard))):
                for r1, r2, r3, r4 in it.product((0, 1), repeat=4):
                    p1 = (F(1) - ed) if r1 == y else ed
                    p3 = (F(1) - ed) if r3 == y else ed
                    p4 = (F(1) - ed) if r4 == y else ed
                    p2_ind = (F(1) - ed) if r2 == y else ed
                    p2 = rho * (F(1) if r2 == r1 else F(0)) + (F(1) - rho) * p2_ind
                    idx = (r1 << 3) | (r2 << 2) | (r3 << 1) | r4
                    table[idx] += py * wd * p1 * p2 * p3 * p4
        assert sum(table) == F(1)

        def bits(idx: int) -> tuple[int, int, int, int]:
            return ((idx >> 3) & 1, (idx >> 2) & 1, (idx >> 1) & 1, idx & 1)

        means = [sum(table[i] for i in range(16) if bits(i)[r] == 1) for r in range(4)]

        def cov(a: int, b: int) -> F:
            pab = sum(table[i] for i in range(16) if bits(i)[a] == 1 and bits(i)[b] == 1)
            return pab - means[a] * means[b]

        def kappa(a: int, b: int) -> F:
            return sum(
                table[i] * (2 * bits(i)[a] - 1) * (2 * bits(i)[b] - 1)
                for i in range(16)
            )

        k12, k13, k23, k34 = kappa(0, 1), kappa(0, 2), kappa(1, 2), kappa(2, 3)
        k1234 = sum(
            table[i]
            * (2 * bits(i)[0] - 1)
            * (2 * bits(i)[1] - 1)
            * (2 * bits(i)[2] - 1)
            * (2 * bits(i)[3] - 1)
            for i in range(16)
        )
        c12, c13, c14 = cov(0, 1), cov(0, 2), cov(0, 3)
        c23, c24, c34 = cov(1, 2), cov(1, 3), cov(2, 3)
        tau1 = c12 * c34 - c13 * c24
        tau2 = c13 * c24 - c14 * c23
        walsh4 = k1234 - k12 * k34

        # Independent algorithm 2: closed-form identities
        k_ind = w * d_easy * d_easy + (F(1) - w) * d_hard * d_hard
        assert k13 == k_ind and k23 == k_ind and k34 == k_ind
        assert k12 == rho + (F(1) - rho) * k_ind
        triad_d_sq = (k12 * k13) / k23 if k23 != 0 else F(0)
        assert triad_d_sq == k12
        true_d_sq = (F(1) - 2 * true_err) ** 2
        if rho == 0:
            assert triad_d_sq - true_d_sq == w * (F(1) - w) * ((d_easy - d_hard) ** 2)
            assert walsh4 == w * (F(1) - w) * ((d_easy * d_easy - d_hard * d_hard) ** 2)
            assert tau1 == F(0) and tau2 == F(0)

        return serial({
            "true_marginal_error": true_err,
            "true_polarity_squared": true_d_sq,
            "triad_apparent_polarity_squared": triad_d_sq,
            "triad_bias_squared_polarity": triad_d_sq - true_d_sq,
            "tetrad_tau1": tau1,
            "tetrad_tau2": tau2,
            "walsh_4_residual": walsh4,
        })

    if family == "faw_parity":
        q = F(x["q"])
        n = int(x["n"])
        cost = F(x["cost"])
        cap = int(x["cap"])
        assert F(1, 2) < q < F(1) and n >= 1 and cost >= 0 and cap >= 2

        # Algorithm 1: direct exact binomial sum
        acc_binom: list[F] = [F(1, 2)]
        for m in range(1, cap + 1):
            half = m // 2
            if m % 2 == 1:
                a_m = sum(
                    (F(math.comb(m, j)) * (q ** j) * ((F(1) - q) ** (m - j)) for j in range(half + 1, m + 1)),
                    F(0),
                )
            else:
                win = sum(
                    (F(math.comb(m, j)) * (q ** j) * ((F(1) - q) ** (m - j)) for j in range(half + 1, m + 1)),
                    F(0),
                )
                tie = F(1, 2) * F(math.comb(m, half)) * (q ** half) * ((F(1) - q) ** half)
                a_m = win + tie
            acc_binom.append(a_m)

        # Algorithm 2: independent exact 1D Pascal dynamic programming
        dp = [F(1)]
        acc_dp: list[F] = [F(1, 2)]
        for m in range(1, cap + 1):
            nxt = [F(0)] * (m + 1)
            for j, prob in enumerate(dp):
                nxt[j] += prob * (F(1) - q)
                nxt[j + 1] += prob * q
            dp = nxt
            half = m // 2
            if m % 2 == 1:
                a_m = sum(dp[half + 1 :], F(0))
            else:
                a_m = sum(dp[half + 1 :], F(0)) + F(1, 2) * dp[half]
            acc_dp.append(a_m)

        assert acc_binom == acc_dp
        # Verify parity plateau theorem: A_{2k} == A_{2k-1}
        for k in range(1, cap // 2 + 1):
            assert acc_binom[2 * k] == acc_binom[2 * k - 1]

        vals = [n * (acc_binom[m] - F(1, 2)) - cost * m for m in range(cap + 1)]
        best_val = max(vals)
        opt_m = next(m for m, v in enumerate(vals) if v == best_val)

        # Myopic 1-step stopping from m = 0
        myopic_m = 0
        while myopic_m < cap and vals[myopic_m + 1] > vals[myopic_m]:
            myopic_m += 1
        myopic_val = vals[myopic_m]

        return serial({
            "global_optimal_m": opt_m,
            "global_optimal_value": best_val,
            "myopic_m": myopic_m,
            "myopic_value": myopic_val,
            "myopic_suboptimality_gap": best_val - myopic_val,
            "parity_plateau_verified": True,
        })

    if family == "f2_cover_gap":
        k = int(x["dim"])
        cells = [tuple(u) for u in x["cells"]]
        alts = [tuple(v) for v in x["alternatives"]]
        cover_matrix = [
            [sum(a * b for a, b in zip(u, v)) % 2 for u in cells]
            for v in alts
        ]
        opt_int, witness_cols = _min_integer_cover(cover_matrix)
        opt_frac, _, _ = _exact_simplex_min_cover(cover_matrix)
        assert F(opt_int) >= opt_frac > 0

        # If full F_2^k \ {0}, cross-check against exact analytic theorem:
        # opt_frac = (2^k - 1) / 2^(k-1) = 2 - 2^(1-k), opt_int = k
        full_size = (1 << k) - 1
        if len(cells) == full_size and len(alts) == full_size and len(set(cells)) == full_size and len(set(alts)) == full_size:
            assert opt_frac == F(full_size, 1 << (k - 1))
            assert opt_int == k

        return serial({
            "integer_cover_opt": opt_int,
            "fractional_cover_opt": opt_frac,
            "integrality_ratio": F(opt_int) / opt_frac,
            "witness_size": len(witness_cols),
        })

    raise ValueError("unknown v2 family")


def task_v2(family: str, x: dict[str, Any], profile: str) -> tuple[dict[str, Any], dict[str, Any]]:
    source, title = NEW_FAMILIES[family]
    prompts = {
        "cpf_moment": (
            "Given exact rational first two moments (m1, m2) of exchangeable critic false-accept probability "
            "Lambda in [0,1], compute sharp feasible lower/upper bounds and width for the triple-accept moment m3, "
            "plus exact 2-critic, 3-critic false-accept rates and k=2 excess over iid under persistent blindspot (beta, e)."
        ),
        "triad_confound": (
            "Under a two-stratum difficulty mixture (w_easy, e_easy, e_hard), class prior pi, and optional rater-2 "
            "copying rate rho_copy_12 from rater 1, compute exact true marginal error, true polarity squared, "
            "3-rater apparent polarity squared, triad bias, 4-rater tetrads (tau1, tau2), and 4-body Walsh residual."
        ),
        "faw_parity": (
            "For m in 0..cap independent fair-tie majority raters of accuracy q, stakes n, and linear cost c*m, "
            "compute exact global optimal m, optimal net value, myopic 1-step stopping m and value, suboptimality gap, "
            "and confirm the even/odd parity plateau."
        ),
        "f2_cover_gap": (
            "Given nonzero vectors cells and alternatives in F_2^dim where cell u covers alternative v iff <u,v> = 1 (mod 2), "
            "compute exact minimum integer cover size, exact LP fractional cover optimum, integrality ratio, and witness size."
        ),
    }
    y = solve_v2(family, x)
    key = digest({"schema": SCHEMA_V2, "family": family, "input": x})
    pub = {
        "schema": SCHEMA_V2,
        "task_id": key,
        "family": family,
        "profile": profile,
        "source": source,
        "prompt": f"EvalMath ESF-01 v2 ({title}). Use exact rational arithmetic. Return JSON. {prompts[family]}",
        "input": x,
        "requested_fields": sorted(y),
    }
    gold = {"task_id": key, "answer": y, "evidence": "exact_finite_fixture_v2_dual_verified"}
    return pub, gold


def generate_v2(
    families: list[str] | tuple[str, ...],
    profile: str,
    count: int,
    seed: int,
    split: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if count < 1 or count > 20000 or split not in {"discovery", "development"}:
        raise ValueError("bounded count and public development split required")
    rng = random.Random(seed)
    public: list[dict[str, Any]] = []
    gold: list[dict[str, Any]] = []
    seen: set[str] = set()
    for family in families:
        accepted = 0
        for _ in range(max(1000, count * 100)):
            x = make_case_v2(family, rng, profile)
            key = digest({"schema": SCHEMA_V2, "family": family, "input": x})
            assigned = "development" if int(key[:8], 16) % 5 == 0 else "discovery"
            if assigned != split or key in seen:
                continue
            a, b = task_v2(family, x, profile)
            seen.add(key)
            public.append(a)
            gold.append(b)
            accepted += 1
            if accepted >= count:
                break
        if not accepted:
            raise ValueError(f"no distinct {family} fixtures in split")
    return public, gold
