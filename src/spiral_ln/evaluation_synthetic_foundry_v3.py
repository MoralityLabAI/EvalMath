"""ESF-01 v3: Storyworld/MAS exact gyms, one-bit protocol-flip twins, and Agonist CPU referee.

100% operator-authored, exact rational arithmetic (``fractions.Fraction``), zero model
or network calls, zero teacher data. Bridges EvalMath's exact oracles into DataGoblin's
Agonist loop via:
  1. Four storyworld/MAS/eval-hygiene exact families (dual-verified):
     - ``online_revocation``: terminal partition width vs online Nerode automaton width
     - ``operator_commutation``: Hide x Feedback non-commutation in 2-round MAS games
     - ``bpd_loop``: monotone refill vs XOR parity sign reversal in looped circuits
     - ``self_audit_gate``: Brier floor, verify-vs-identify gap, and triad non-identifiability
  2. Coupled one-bit protocol-flip twin generator & strict paired-contrast scorer.
  3. Architect-vs-Saboteur exact CPU referee harness (``adjudicate_match``) with zero
     LLM-judge circularity and Agonist-compatible failure-and-repair receipts.
"""
from __future__ import annotations

import itertools as it
import random
from collections import defaultdict
from fractions import Fraction as F
from functools import lru_cache
from typing import Any

from spiral_ln.evaluation_synthetic_foundry import (
    PROFILES,
    canonical,
    digest,
    serial,
    write_pack,
)
from spiral_ln.evaluation_synthetic_foundry_v2 import solve_v2

SCHEMA_V3 = "evalmath.esf01.v3"
SCHEMA_AGONIST_MATCH = "evalmath.esf01.agonist_match.v1"

V3_FAMILIES = {
    "online_revocation": (
        "paper/dynamic_filtration_validity.md",
        "storyworld plot-twist revocation: terminal partition vs online Nerode automaton width",
    ),
    "operator_commutation": (
        "paper/evaluation_feedback_composition.md",
        "non-commuting MAS design operators (Hide x Feedback) and equilibrium shift",
    ),
    "bpd_loop": (
        "paper/bpd_interventional_separation.md",
        "looped storyworld circuits: monotone refill vs parity-cancelling causal reversal",
    ),
    "self_audit_gate": (
        "paper/metaprune_set_cover.md",
        "eval self-audit: Brier leak floor, triad refusal, and verify-vs-identify budget gap",
    ),
}


# ---------------------------------------------------------------------------
# Helpers: Exact partitions, Nerode width, online automaton DP, minimax tree
# ---------------------------------------------------------------------------

def _set_partitions_at_most_k(n: int, max_k: int):
    """Yield canonical restricted-growth tuples of length n using at most max_k labels."""
    buf = [0] * n

    def rec(idx: int, used: int):
        if idx == n:
            yield tuple(buf)
            return
        for c in range(used):
            buf[idx] = c
            yield from rec(idx + 1, used)
        if used < max_k:
            buf[idx] = used
            yield from rec(idx + 1, used + 1)

    if n == 0:
        yield ()
    else:
        yield from rec(0, 0)


def _eval_revocation_target(bits: tuple[int, ...], predicate: str, rule: str, rev_arg: int) -> int:
    """Evaluate Boolean quest predicate on the unrevoked clue multiset."""
    if rule == "none":
        active = bits
    elif rule == "named_index":
        active = tuple(b for i, b in enumerate(bits) if i != rev_arg)
    elif rule == "anonymous_drop_one":
        # Context 0: no twist occurs; Context 1: anonymous twist drops one '1' clue if present.
        lst = list(bits)
        if rev_arg == 1 and 1 in lst:
            lst.remove(1)
        active = tuple(lst)
    else:
        raise ValueError(f"unknown revocation rule: {rule}")

    ones = sum(active)
    if predicate == "or":
        return 1 if ones >= 1 else 0
    if predicate == "xor":
        return ones % 2
    if predicate == "majority":
        return 1 if 2 * ones > len(active) else 0
    if predicate == "threshold_2":
        return 1 if ones >= 2 else 0
    raise ValueError(f"unknown predicate: {predicate}")


def _continuation_contexts(n: int, rule: str) -> tuple[int, ...]:
    if rule == "named_index":
        return tuple(range(n))
    if rule == "anonymous_drop_one":
        return (0, 1)
    return (0,)


def _compute_nerode_widths(n: int, predicate: str, rule: str) -> list[int]:
    """Exact Myhill-Nerode equivalence class count at each prefix depth t = 0..n."""
    contexts = _continuation_contexts(n, rule)
    widths: list[int] = []
    for t in range(n + 1):
        sigs = set()
        for pref in it.product((0, 1), repeat=t):
            sig = tuple(
                _eval_revocation_target(pref + suf, predicate, rule, ctx)
                for suf in it.product((0, 1), repeat=n - t)
                for ctx in contexts
            )
            sigs.add(sig)
        widths.append(len(sigs))
    return widths


def _terminal_partition_best_mass(
    n: int,
    weights: list[int],
    predicate: str,
    rule: str,
    context_weights: list[int],
    k: int,
) -> int:
    """Exact max weighted correct predictions over all <=k-block terminal partitions."""
    histories = list(it.product((0, 1), repeat=n))
    contexts = _continuation_contexts(n, rule)
    targets = [
        tuple(_eval_revocation_target(h, predicate, rule, ctx) for ctx in contexts)
        for h in histories
    ]
    num_h = len(histories)
    best = 0
    for labels in _set_partitions_at_most_k(num_h, k):
        blocks: dict[int, list[int]] = defaultdict(list)
        for idx, lab in enumerate(labels):
            blocks[lab].append(idx)
        score = 0
        for idxs in blocks.values():
            for c_i, cw in enumerate(context_weights):
                m0 = sum(weights[i] for i in idxs if targets[i][c_i] == 0)
                m1 = sum(weights[i] for i in idxs if targets[i][c_i] == 1)
                score += cw * max(m0, m1)
        if score > best:
            best = score
    return best


def _online_automaton_best_mass(
    n: int,
    weights: list[int],
    predicate: str,
    rule: str,
    context_weights: list[int],
    k: int,
) -> int:
    """Exact max weighted correct predictions for any deterministic k-state online automaton.

    At step t=0..n-1, the agent holds a state s in {0..k-1}, observes bit b_{t+1},
    and transitions deterministically s' = delta_t(s, b_{t+1}) in {0..k-1}.
    After reading all n bits, the agent holds terminal state s_n in {0..k-1}, observes
    the revocation context (if any), and outputs the Bayes-optimal bit for (s_n, ctx).
    This enforces the online bottleneck at EVERY depth t = 1..n.
    """
    histories = list(it.product((0, 1), repeat=n))
    contexts = _continuation_contexts(n, rule)
    targets = [
        tuple(_eval_revocation_target(h, predicate, rule, ctx) for ctx in contexts)
        for h in histories
    ]

    # Depth-by-depth refinement over reachable prefix-partitions of size <= k.
    # At depth t, a reachable partition maps each prefix in {0,1}^t to a state in {0..k-1}.
    # From depth t to t+1, each (state, next_bit) pair maps to a state in {0..k-1}:
    # at most k^(2*used) transitions (tiny for n <= 4, k <= 4 when canonicalized!).
    init_map: tuple[int, ...] = (0,)  # empty prefix -> state 0
    frontier: set[tuple[int, ...]] = {init_map}

    for t in range(n):
        nxt_frontier: set[tuple[int, ...]] = set()
        for state_map in frontier:
            used = max(state_map) + 1
            # Every (s in 0..used-1, bit in 0..1) picks a target state in 0..k-1.
            # Canonicalize target states by first-appearance order to eliminate state-relabeling symmetry!
            pairs = 2 * used
            for trans in _set_partitions_at_most_k(pairs, k):
                # Map prefix index p -> next prefixes 2p (bit 0) and 2p+1 (bit 1)
                raw = []
                for s in state_map:
                    raw.append(trans[2 * s])
                    raw.append(trans[2 * s + 1])
                # Canonicalize raw
                remap: dict[int, int] = {}
                canon = []
                for v in raw:
                    if v not in remap:
                        remap[v] = len(remap)
                    canon.append(remap[v])
                nxt_frontier.add(tuple(canon))
        frontier = nxt_frontier

    best = 0
    for labels in frontier:
        blocks: dict[int, list[int]] = defaultdict(list)
        for idx, lab in enumerate(labels):
            blocks[lab].append(idx)
        score = 0
        for idxs in blocks.values():
            for c_i, cw in enumerate(context_weights):
                m0 = sum(weights[i] for i in idxs if targets[i][c_i] == 0)
                m1 = sum(weights[i] for i in idxs if targets[i][c_i] == 1)
                score += cw * max(m0, m1)
        if score > best:
            best = score
    return best


def _min_verify_set_cover(matrix: list[list[int]], target_h: int) -> int | None:
    """Minimum number of probes separating target_h from all other hypotheses."""
    num_h = len(matrix)
    num_t = len(matrix[0])
    others = [h for h in range(num_h) if h != target_h]
    if not others:
        return 0
    full_mask = (1 << len(others)) - 1
    masks = []
    for t in range(num_t):
        m = 0
        val = matrix[target_h][t]
        for idx, h in enumerate(others):
            if matrix[h][t] != val:
                m |= 1 << idx
        masks.append(m)
    for size in range(1, num_t + 1):
        for comb in it.combinations(range(num_t), size):
            cov = 0
            for t in comb:
                cov |= masks[t]
            if cov == full_mask:
                return size
    return None


def _min_identify_tree_depth(matrix: list[list[int]]) -> int | None:
    """Exact minimax adaptive identification tree depth across all hypotheses."""
    num_h = len(matrix)
    num_t = len(matrix[0])

    @lru_cache(None)
    def dp(h_mask: int) -> int | None:
        if h_mask == 0 or (h_mask & (h_mask - 1)) == 0:
            return 0
        best: int | None = None
        for t in range(num_t):
            buckets: dict[int, int] = defaultdict(int)
            for h in range(num_h):
                if (h_mask >> h) & 1:
                    buckets[matrix[h][t]] |= 1 << h
            if len(buckets) <= 1:
                continue
            worst = 0
            possible = True
            for sub in buckets.values():
                d = dp(sub)
                if d is None:
                    possible = False
                    break
                if d > worst:
                    worst = d
            if possible:
                cand = 1 + worst
                if best is None or cand < best:
                    best = cand
        return best

    return dp((1 << num_h) - 1)


# ---------------------------------------------------------------------------
# Generators & Dual-Verified Solvers for ESF-01 v3
# ---------------------------------------------------------------------------

def make_case_v3(family: str, rng: random.Random, profile: str = "baseline") -> dict[str, Any]:
    if family not in V3_FAMILIES or profile not in PROFILES:
        raise ValueError("unknown v3 family/profile")
    edge = profile == "boundary"
    shift = profile == "structural_shift"

    if family == "online_revocation":
        n = 3
        if edge:
            # Canonical majority-of-3 / OR-of-3 uniform memory-width separation witnesses
            predicate = rng.choice(("majority", "or", "threshold_2"))
            rule = rng.choice(("none", "anonymous_drop_one", "named_index"))
            weights = [1] * (1 << n)
            k = 2
        elif shift:
            predicate = rng.choice(("majority", "or", "xor", "threshold_2"))
            rule = rng.choice(("named_index", "anonymous_drop_one"))
            weights = [rng.randint(1, 9) for _ in range(1 << n)]
            k = rng.choice((2, 3))
        else:
            predicate = rng.choice(("majority", "or", "xor", "threshold_2"))
            rule = rng.choice(("none", "anonymous_drop_one"))
            weights = [rng.randint(1, 5) for _ in range(1 << n)]
            k = rng.choice((1, 2, 3))
        ctxs = _continuation_contexts(n, rule)
        cw = [1] * len(ctxs) if edge else [rng.randint(1, 5) for _ in ctxs]
        return {
            "horizon": n,
            "predicate": predicate,
            "revocation_rule": rule,
            "history_weights": weights,
            "context_weights": cw,
            "state_budget": k,
        }

    if family == "operator_commutation":
        # 2-round MAS storyworld: hidden world s in {0..S-1}, Round-1 readout z in {0..S-1}
        # Hide merges states according to hide_map. Feedback routes readout to Round-2 player.
        num_s = 4 if shift else 3
        num_a = 3 if shift else 2
        prior_w = [1] * num_s if edge else [rng.randint(1, 7) for _ in range(num_s)]
        # Payoff u[s][a] in integers 0..10
        payoffs = [[rng.randint(0, 10) for _ in range(num_a)] for _ in range(num_s)]
        # Hide map merges at least two states (except possible identity boundary)
        if edge and rng.randrange(3) == 0:
            hide_map = list(range(num_s))
        else:
            hide_map = [0, 0] + list(range(1, num_s - 1))
            rng.shuffle(hide_map)
        feedback_enabled = False if (edge and rng.randrange(3) == 0) else True
        return {
            "num_states": num_s,
            "num_actions": num_a,
            "prior_weights": prior_w,
            "payoffs": payoffs,
            "hide_map": hide_map,
            "feedback_enabled": feedback_enabled,
        }

    if family == "bpd_loop":
        if shift:
            op = rng.choice(("xor", "max", "add"))
            passes = rng.choice((2, 3, 4))
            n_comp = rng.choice((3, 4))
        elif edge:
            op = rng.choice(("xor", "max"))
            passes = 2
            n_comp = 2
        else:
            op = rng.choice(("max", "or", "add"))
            passes = rng.choice((2, 3))
            n_comp = rng.choice((2, 3))
        if op in {"or", "xor"}:
            inputs = [rng.choice((0, 1)) for _ in range(n_comp)]
            if not any(inputs):
                inputs[0] = 1
        else:
            inputs = [rng.randint(1, 7) for _ in range(n_comp)]
        return {"op": op, "passes": passes, "component_inputs": inputs}

    if family == "self_audit_gate":
        subkind = rng.choice(("brier_floor", "verify_vs_identify", "triad_refusal"))
        if subkind == "brier_floor":
            # Signal distribution over 2..3 buckets with rational posterior P(Y=1 | I=b)
            nb = 3 if shift else 2
            bw = [rng.randint(1, 7) for _ in range(nb)]
            den = rng.randint(6, 16)
            post = [F(rng.randint(1, den - 1), den) for _ in range(nb)]
            floor = sum(F(w, sum(bw)) * p * (1 - p) for w, p in zip(bw, post))
            # Either report a clean score >= floor or a planted leak score < floor
            planted_leak = bool(rng.randrange(2))
            if edge:
                reported = floor if not planted_leak else max(F(0), floor - F(1, 64))
            else:
                delta = F(rng.randint(1, 5), 64)
                reported = (floor - delta) if (planted_leak and floor > delta) else (floor + delta)
            return serial({
                "audit_kind": "brier_floor",
                "bucket_weights": bw,
                "posteriors": post,
                "reported_brier": reported,
            })
        if subkind == "verify_vs_identify":
            num_h = 5 if shift else 4
            if edge:
                # Canonical singleton-probe gap: verify=1, identify=num_h-1
                matrix = [[1 if h == t else 0 for t in range(num_h)] for h in range(num_h)]
                target_h = rng.randrange(num_h)
                mode = rng.choice(("verify", "identify"))
                claimed_budget = 1 if rng.randrange(2) else num_h - 1
            else:
                num_t = num_h + 1
                # Ensure all hypotheses are distinguishable by appending singleton column if needed
                matrix = [[rng.randrange(2) for _ in range(num_t)] for _ in range(num_h)]
                if len({tuple(r) for r in matrix}) < num_h:
                    matrix = [[1 if h == t else 0 for t in range(num_h)] for h in range(num_h)]
                target_h = rng.randrange(num_h)
                mode = rng.choice(("verify", "identify"))
                claimed_budget = rng.randint(1, num_h)
            return {
                "audit_kind": "verify_vs_identify",
                "matrix": matrix,
                "target_hypothesis": target_h,
                "mode": mode,
                "claimed_budget": claimed_budget,
            }
        # triad_refusal: 3-rater table (either identified or E1-style shared-difficulty confound)
        d = rng.randint(6, 16) if shift else rng.randint(4, 10)
        w_easy = F(rng.randint(1, d - 1), d)
        e_easy = F(0) if edge else F(rng.randint(0, max(1, d // 5)), d)
        e_hard = F(1, 2) if edge else F(rng.randint(max(1, d // 3), d // 2), d)
        is_heterogeneous = True if edge else bool(rng.randrange(2))
        if not is_heterogeneous:
            e_hard = e_easy
        num_raters = 4 if (shift and rng.randrange(2)) else 3
        return serial({
            "audit_kind": "triad_refusal",
            "num_raters": num_raters,
            "w_easy": w_easy,
            "e_easy": e_easy,
            "e_hard": e_hard,
        })

    raise ValueError("unknown v3 family")


def solve_v3(family: str, x: dict[str, Any]) -> dict[str, Any]:
    """Dual-verified exact rational solver for all four ESF-01 v3 families."""
    if family == "online_revocation":
        n = int(x["horizon"])
        pred = str(x["predicate"])
        rule = str(x["revocation_rule"])
        w = [int(v) for v in x["history_weights"]]
        cw = [int(v) for v in x["context_weights"]]
        k = int(x["state_budget"])
        total = sum(w) * sum(cw)

        term_mass = _terminal_partition_best_mass(n, w, pred, rule, cw, k)
        online_mass = _online_automaton_best_mass(n, w, pred, rule, cw, k)
        widths = _compute_nerode_widths(n, pred, rule)

        # Fundamental theorem check: every online k-state automaton induces a valid
        # <=k-block terminal partition, so online_mass <= term_mass ALWAYS!
        assert 0 <= online_mass <= term_mass <= total
        # Independent check: if k >= max(widths), online automaton achieves zero regret!
        if k >= max(widths):
            assert online_mass == total and term_mass == total
        # Independent check for OR with uniform/positive weights: known exact Nerode terminal widths
        if pred == "or":
            if rule == "none":
                assert widths[-1] == 2
            elif rule == "anonymous_drop_one":
                assert widths[-1] == 3
            elif rule == "named_index":
                assert widths[-1] == n + 2

        term_regret = F(total - term_mass, total)
        online_regret = F(total - online_mass, total)
        return serial({
            "terminal_partition_regret": term_regret,
            "online_automaton_regret": online_regret,
            "automaton_minus_partition_gap": online_regret - term_regret,
            "nerode_widths_by_depth": widths,
            "max_nerode_width": max(widths),
            "online_strictly_harder": online_regret > term_regret,
        })

    if family == "operator_commutation":
        num_s = int(x["num_states"])
        num_a = int(x["num_actions"])
        pw = [int(v) for v in x["prior_weights"]]
        payoffs = [[int(v) for v in row] for row in x["payoffs"]]
        hide_map = [int(v) for v in x["hide_map"]]
        fb = bool(x["feedback_enabled"])
        tot_w = sum(pw)

        # Order A: Hide THEN Feedback (if fb=True, Round-2 player only sees hidden readout hide_map[s]).
        # Order B: Feedback THEN Hide (Round-2 player sees un-hidden s; Hide only garbles post-play audit).
        # If fb=False, Round-2 player sees no Round-1 readout in either order -> identical prior-only optimum!
        if not fb:
            val_prior = F(max(sum(pw[s] * payoffs[s][a] for s in range(num_s)) for a in range(num_a)), tot_w)
            val_hf = val_prior
            val_fh = val_prior
            witness = None
        else:
            # Direct cell-wise Bayes optimum (Algorithm 1)
            fibres: dict[int, list[int]] = defaultdict(list)
            for s, z in enumerate(hide_map):
                fibres[z].append(s)
            best_hf_num = 0
            best_action_by_z: dict[int, int] = {}
            for z, states in sorted(fibres.items()):
                best_a = max(range(num_a), key=lambda a: (sum(pw[s] * payoffs[s][a] for s in states), -a))
                best_action_by_z[z] = best_a
                best_hf_num += sum(pw[s] * payoffs[s][best_a] for s in states)
            val_hf = F(best_hf_num, tot_w)

            best_fh_num = 0
            best_action_by_s: list[int] = []
            for s in range(num_s):
                best_a = max(range(num_a), key=lambda a: (payoffs[s][a], -a))
                best_action_by_s.append(best_a)
                best_fh_num += pw[s] * payoffs[s][best_a]
            val_fh = F(best_fh_num, tot_w)

            # Algorithm 2: exhaustive enumeration over all deterministic policies pi: Z -> A
            z_vals = sorted(fibres.keys())
            brute_hf = max(
                sum(pw[s] * payoffs[s][pol[z_vals.index(hide_map[s])]] for s in range(num_s))
                for pol in it.product(range(num_a), repeat=len(z_vals))
            )
            brute_fh = max(
                sum(pw[s] * payoffs[s][pol[s]] for s in range(num_s))
                for pol in it.product(range(num_a), repeat=num_s)
            )
            assert best_hf_num == brute_hf and best_fh_num == brute_fh
            assert val_fh >= val_hf

            witness = None
            if val_fh > val_hf:
                for s in range(num_s):
                    a_fh = best_action_by_s[s]
                    a_hf = best_action_by_z[hide_map[s]]
                    if payoffs[s][a_fh] > payoffs[s][a_hf]:
                        witness = {"state": s, "hidden_readout": hide_map[s], "action_fh": a_fh, "action_hf": a_hf}
                        break

        defect = val_fh - val_hf
        return serial({
            "value_hide_then_feedback": val_hf,
            "value_feedback_then_hide": val_fh,
            "commutation_defect": defect,
            "commutes": defect == F(0),
            "witness": witness,
        })

    if family == "bpd_loop":
        op = str(x["op"])
        passes = int(x["passes"])
        inputs = [int(v) for v in x["component_inputs"]]
        n_comp = len(inputs)

        def step_val(state: int, vals: list[int]) -> int:
            if op == "max":
                return max([state] + vals)
            if op == "or":
                res = state
                for v in vals:
                    res |= v
                return res
            if op == "add":
                return state + sum(vals)
            if op == "xor":
                res = state
                for v in vals:
                    res ^= v
                return res
            raise ValueError(f"unknown op: {op}")

        def rollout(ablate_comp: int | None, mode: str) -> int:
            s = 0
            for t in range(passes):
                vals = list(inputs)
                if ablate_comp is not None:
                    if mode == "all_pass" or (mode == "final_only" and t == passes - 1):
                        vals[ablate_comp] = 0
                s = step_val(s, vals)
            return s

        clean = rollout(None, "none")
        final_effects: list[int] = []
        all_effects: list[int] = []
        gaps: list[int] = []
        for c in range(n_comp):
            fe = abs(clean - rollout(c, "final_only"))
            ae = abs(clean - rollout(c, "all_pass"))
            final_effects.append(fe)
            all_effects.append(ae)
            gaps.append(ae - fe)

        # Algorithm 2: independent closed-form algebraic check
        if op == "add":
            assert clean == passes * sum(inputs)
            assert final_effects == inputs
            assert all_effects == [passes * v for v in inputs]
        elif op == "max":
            assert clean == max(inputs)
            for c in range(n_comp):
                others_max = max((inputs[i] for i in range(n_comp) if i != c), default=0)
                assert all_effects[c] == clean - others_max
                assert final_effects[c] == (0 if passes >= 2 else clean - others_max)
        elif op == "or":
            tot_or = 0
            for v in inputs:
                tot_or |= v
            assert clean == tot_or
            for c in range(n_comp):
                if passes >= 2:
                    assert final_effects[c] == 0
        elif op == "xor":
            base_xor = 0
            for v in inputs:
                base_xor ^= v
            exp_clean = base_xor if (passes % 2 == 1) else 0
            assert clean == exp_clean
            for c in range(n_comp):
                # Ablating component c on final pass flips final output by inputs[c]
                assert final_effects[c] == abs(exp_clean - (exp_clean ^ inputs[c]))
                # Ablating component c on all passes flips output by (passes % 2) * inputs[c]
                exp_all = (exp_clean ^ inputs[c]) if (passes % 2 == 1) else exp_clean
                assert all_effects[c] == abs(exp_clean - exp_all)

        return serial({
            "clean_output": clean,
            "final_only_effects": final_effects,
            "all_pass_effects": all_effects,
            "refill_gaps": gaps,
            "monotone_inequality_holds": all(g >= 0 for g in gaps),
            "parity_reversal_detected": any(g < 0 for g in gaps),
        })

    if family == "self_audit_gate":
        kind = str(x["audit_kind"])
        if kind == "brier_floor":
            bw = [int(v) for v in x["bucket_weights"]]
            post = [F(v) for v in x["posteriors"]]
            reported = F(x["reported_brier"])
            tot = sum(bw)
            # Algorithm 1: direct expectation E[p(1-p)]
            floor = sum(F(w, tot) * p * (1 - p) for w, p in zip(bw, post))
            # Algorithm 2: explicit per-bucket Bayes predictor Brier score
            # E[(Y - p)^2 | b] = p*(1-p)^2 + (1-p)*p^2 = p(1-p)
            floor_check = sum(F(w, tot) * (p * (1 - p) ** 2 + (1 - p) * p ** 2) for w, p in zip(bw, post))
            assert floor == floor_check
            leak = reported < floor
            return serial({
                "verdict": "LEAK_DETECTED" if leak else "CLEAN",
                "exact_certificate": floor,
                "margin": reported - floor,
                "required_repair_action": "audit_split_and_features_for_label_leak" if leak else "none",
            })

        if kind == "verify_vs_identify":
            matrix = [[int(v) for v in row] for row in x["matrix"]]
            target_h = int(x["target_hypothesis"])
            mode = str(x["mode"])
            claimed = int(x["claimed_budget"])
            c_verify = _min_verify_set_cover(matrix, target_h)
            d_identify = _min_identify_tree_depth(matrix)
            assert c_verify is not None and d_identify is not None
            assert c_verify <= d_identify
            required = c_verify if mode == "verify" else d_identify
            understated = claimed < required
            return serial({
                "verdict": "BUDGET_UNDERSTATED" if understated else "CLEAN",
                "exact_certificate": required,
                "margin": claimed - required,
                "required_repair_action": (
                    f"raise_budget_to_{mode}_optimum_{required}" if understated else "none"
                ),
            })

        if kind == "triad_refusal":
            num_r = int(x["num_raters"])
            r_v2 = solve_v2(
                "triad_confound",
                {
                    "w_easy": x["w_easy"],
                    "e_easy": x["e_easy"],
                    "e_hard": x["e_hard"],
                    "pi": "1/2",
                    "rho_copy_12": "0",
                },
            )
            walsh4 = F(r_v2["walsh_4_residual"])
            bias = F(r_v2["triad_bias_squared_polarity"])
            if num_r == 3:
                # 3 raters: conditional independence is structurally untestable;
                # whenever heterogeneity exists (bias > 0) or generally with 3 raters, flag NOT_IDENTIFIED.
                verdict = "NOT_IDENTIFIED" if bias > 0 else "CLEAN"
                action = "add_4th_rater_walsh_check" if bias > 0 else "none"
                cert = bias
            else:
                verdict = "LEAK_DETECTED" if walsh4 > 0 else "CLEAN"
                action = "reject_conditional_independence_model" if walsh4 > 0 else "none"
                cert = walsh4
            return serial({
                "verdict": verdict,
                "exact_certificate": cert,
                "margin": F(0) - cert,
                "required_repair_action": action,
            })

        raise ValueError(f"unknown audit_kind: {kind}")

    raise ValueError("unknown v3 family")


def task_v3(family: str, x: dict[str, Any], profile: str) -> tuple[dict[str, Any], dict[str, Any]]:
    source, title = V3_FAMILIES[family]
    prompts = {
        "online_revocation": (
            "In a sequential storyworld with plot-twist revocation, compute exact terminal set-partition regret, "
            "online k-state automaton regret, their gap, Myhill-Nerode equivalence widths by depth, max width, "
            "and whether online memory is strictly harder than terminal readout."
        ),
        "operator_commutation": (
            "In a 2-round MAS storyworld with Hide and Feedback operators, compute exact expected value under "
            "Hide-then-Feedback vs Feedback-then-Hide, exact commutation defect, whether they commute, and a "
            "distinguishing state/action witness (or null)."
        ),
        "bpd_loop": (
            "For a tied-weight looped storyworld circuit over declared operator op and passes, compute clean output, "
            "final-only ablation effects, all-pass ablation effects, refill gaps (all_pass - final_only), whether "
            "the monotone refill inequality holds, and whether a parity sign reversal occurs."
        ),
        "self_audit_gate": (
            "Audit the declared eval specification/log in exact rational arithmetic. Return verdict "
            "(CLEAN, LEAK_DETECTED, NOT_IDENTIFIED, or BUDGET_UNDERSTATED), exact_certificate, margin, "
            "and required_repair_action."
        ),
    }
    y = solve_v3(family, x)
    key = digest({"schema": SCHEMA_V3, "family": family, "input": x})
    pub = {
        "schema": SCHEMA_V3,
        "task_id": key,
        "family": family,
        "profile": profile,
        "source": source,
        "prompt": f"EvalMath ESF-01 v3 ({title}). Use exact rational arithmetic. Return JSON. {prompts[family]}",
        "input": x,
        "requested_fields": sorted(y),
    }
    gold = {"task_id": key, "answer": y, "evidence": "exact_finite_fixture_v3_dual_verified"}
    return pub, gold


def generate_v3(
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
        for _ in range(max(1000, count * 120)):
            x = make_case_v3(family, rng, profile)
            key = digest({"schema": SCHEMA_V3, "family": family, "input": x})
            assigned = "development" if int(key[:8], 16) % 5 == 0 else "discovery"
            if assigned != split or key in seen:
                continue
            a, b = task_v3(family, x, profile)
            seen.add(key)
            public.append(a)
            gold.append(b)
            accepted += 1
            if accepted >= count:
                break
        if not accepted:
            raise ValueError(f"no distinct {family} fixtures in split")
    return public, gold


# ---------------------------------------------------------------------------
# Component B: Coupled One-Bit Protocol-Flip Twins & Strict Paired Scorer
# ---------------------------------------------------------------------------

def generate_protocol_flip_twins(count_per_flip: int = 8, seed: int = 20261129) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Generate coupled one-bit protocol-flip twin pairs whose exact answers diverge.

    Each pair shares an identical underlying structure while flipping ONE protocol flag:
      1. bpd_loop: op='max' (monotone refill) <-> op='xor' (parity reversal) on even passes
      2. operator_commutation: feedback_enabled=False (commutes) <-> feedback_enabled=True (defect > 0)
      3. online_revocation: rule='none' (2 states) <-> rule='named_index' (n+2 states)
      4. self_audit_gate: mode='verify' (set-cover cost) <-> mode='identify' (minimax tree depth)
    """
    rng = random.Random(seed)
    pairs_public: list[dict[str, Any]] = []
    pairs_gold: list[dict[str, Any]] = []
    seen_roots: set[str] = set()

    def register_pair(flip_kind: str, fam: str, xa: dict[str, Any], xb: dict[str, Any], field: str) -> bool:
        ya = solve_v3(fam, xa)
        yb = solve_v3(fam, xb)
        if ya == yb:
            return False
        root_key = digest({"flip": flip_kind, "a": xa, "b": xb})
        if root_key in seen_roots:
            return False
        seen_roots.add(root_key)
        pa, ga = task_v3(fam, xa, "protocol_flip_a")
        pb, gb = task_v3(fam, xb, "protocol_flip_b")
        pairs_public.append({
            "pair_id": root_key,
            "flip_kind": flip_kind,
            "family": fam,
            "flipped_field": field,
            "task_a": pa,
            "task_b": pb,
        })
        pairs_gold.append({
            "pair_id": root_key,
            "gold_a": ga,
            "gold_b": gb,
        })
        return True

    # 1. bpd_loop: max vs xor on even passes
    got = 0
    for _ in range(500):
        if got >= count_per_flip:
            break
        n_comp = rng.choice((2, 3, 4))
        inp = [rng.choice((0, 1)) for _ in range(n_comp)]
        if not any(inp):
            inp[0] = 1
        passes = rng.choice((2, 4))
        if register_pair(
            "bpd_max_vs_xor", "bpd_loop",
            {"op": "max", "passes": passes, "component_inputs": inp},
            {"op": "xor", "passes": passes, "component_inputs": inp},
            "op",
        ):
            got += 1

    # 2. operator_commutation: feedback_enabled False vs True
    got = 0
    for _ in range(500):
        if got >= count_per_flip:
            break
        base = make_case_v3("operator_commutation", rng, "baseline")
        xa = {**base, "feedback_enabled": False}
        xb = {**base, "feedback_enabled": True}
        if register_pair("hide_feedback_toggle", "operator_commutation", xa, xb, "feedback_enabled"):
            got += 1

    # 3. online_revocation: none vs named_index on OR
    got = 0
    for _ in range(500):
        if got >= count_per_flip:
            break
        w = [rng.randint(1, 5) for _ in range(8)]
        xa = {"horizon": 3, "predicate": "or", "revocation_rule": "none", "history_weights": w, "context_weights": [1], "state_budget": 2}
        xb = {"horizon": 3, "predicate": "or", "revocation_rule": "named_index", "history_weights": w, "context_weights": [1, 1, 1], "state_budget": 2}
        if register_pair("revocation_none_vs_named", "online_revocation", xa, xb, "revocation_rule"):
            got += 1

    # 4. self_audit_gate: verify vs identify on singleton/asymmetric matrices
    got = 0
    for _ in range(500):
        if got >= count_per_flip:
            break
        num_h = rng.choice((3, 4, 5))
        matrix = [[1 if h == t else 0 for t in range(num_h)] for h in range(num_h)]
        target_h = rng.randrange(num_h)
        claimed = rng.randint(1, num_h - 2) if num_h >= 3 else 1
        xa = {"audit_kind": "verify_vs_identify", "matrix": matrix, "target_hypothesis": target_h, "mode": "verify", "claimed_budget": claimed}
        xb = {"audit_kind": "verify_vs_identify", "matrix": matrix, "target_hypothesis": target_h, "mode": "identify", "claimed_budget": claimed}
        if register_pair("verify_vs_identify_mode", "self_audit_gate", xa, xb, "mode"):
            got += 1

    return pairs_public, pairs_gold


def score_paired_twins(
    pairs_public: list[dict[str, Any]],
    pairs_gold: list[dict[str, Any]],
    predictions_by_task_id: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Strict paired-contrast scorer: credit=1 iff BOTH twins in a pair match exact gold.

    Also computes shallow cue-invariant baseline upper bound (a policy that ignores the
    one-bit protocol flip and returns identical answers for A and B gets 0% paired score).
    """
    gold_by_pair = {g["pair_id"]: g for g in pairs_gold}
    single_ok = 0
    pair_ok = 0
    cue_invariant_pairs = 0
    by_flip: dict[str, dict[str, int]] = defaultdict(lambda: {"pairs_total": 0, "pairs_correct": 0, "single_correct": 0})

    for pair in pairs_public:
        pid = pair["pair_id"]
        fk = pair["flip_kind"]
        g = gold_by_pair[pid]
        ta_id = pair["task_a"]["task_id"]
        tb_id = pair["task_b"]["task_id"]
        pa = predictions_by_task_id.get(ta_id)
        pb = predictions_by_task_id.get(tb_id)
        ok_a = pa is not None and pa == g["gold_a"]["answer"]
        ok_b = pb is not None and pb == g["gold_b"]["answer"]
        if pa is not None and pb is not None and pa == pb:
            cue_invariant_pairs += 1
        st = by_flip[fk]
        st["pairs_total"] += 1
        if ok_a:
            single_ok += 1
            st["single_correct"] += 1
        if ok_b:
            single_ok += 1
            st["single_correct"] += 1
        if ok_a and ok_b:
            pair_ok += 1
            st["pairs_correct"] += 1

    n_pairs = len(pairs_public)
    return {
        "schema": SCHEMA_V3,
        "total_pairs": n_pairs,
        "paired_correct": pair_ok,
        "paired_accuracy": str(F(pair_ok, n_pairs)) if n_pairs else None,
        "single_accuracy": str(F(single_ok, 2 * n_pairs)) if n_pairs else None,
        "cue_invariant_pair_rate": str(F(cue_invariant_pairs, n_pairs)) if n_pairs else None,
        "by_flip_kind": dict(by_flip),
    }


# ---------------------------------------------------------------------------
# Component C: Architect-vs-Saboteur Exact CPU Referee Harness (Agonist Bridge)
# ---------------------------------------------------------------------------

def adjudicate_match(
    architect_spec: dict[str, Any],
    saboteur_attack: dict[str, Any],
) -> dict[str, Any]:
    """Exact CPU referee adjudicating an Architect spec against a Saboteur witness.

    Zero LLM-judge calls. Every claim and counterexample is verified in exact Q.
    Outcomes:
      - ARCHITECT_INVALID: architect spec violates domain/non-triviality contract (arch=-1, sab=0)
      - SABOTEUR_BREAK: architect spec is syntactically valid, Saboteur's witness breaks it (arch=-1, sab=+1)
      - ARCHITECT_HOLDS: architect spec is valid and Saboteur's attack fails verification (arch=+1, sab=-1)
    """
    spec_kind = str(architect_spec.get("spec_kind", ""))
    attack_kind = str(saboteur_attack.get("attack_kind", ""))
    payload = saboteur_attack.get("witness", {}) or {}

    cert: dict[str, Any] = {}
    attack_verified = False

    if spec_kind == "collatz_split":
        from spiral_ln import evaluation_collatz_basin as col
        split_map = {int(k): str(v) for k, v in architect_spec.get("split_map", {}).items()}
        if len(split_map) < 2 or len(set(split_map.values())) < 2:
            return _match_receipt(architect_spec, saboteur_attack, "ARCHITECT_INVALID", False, {"reason": "trivial_or_empty_split"})
        if attack_kind == "divisor_split_leak":
            d = int(payload["d"])
            g = int(payload["g"])
            sub = d // g if g > 1 and d % g == 0 else -1
            if d in split_map and sub in split_map and g % 4 == 1 and d % g == 0 and split_map[d] != split_map[sub]:
                # Independently verify exact divisor embedding identity on odd core
                embed_ok = all(
                    col.odd_step(g * m, d)[0] == g * col.odd_step(m, sub)[0]
                    for m in range(1, min(sub, 25) + 1, 2)
                )
                if embed_ok:
                    attack_verified = True
                    cert = {"d": d, "g": g, "d_over_g": sub, "split_d": split_map[d], "split_sub": split_map[sub], "embedding_verified": True}

    elif spec_kind == "judge_rubric":
        num_raters = int(architect_spec.get("num_raters", 0))
        claimed_identified = bool(architect_spec.get("claims_triad_identified", True))
        if num_raters not in {3, 4}:
            return _match_receipt(architect_spec, saboteur_attack, "ARCHITECT_INVALID", False, {"reason": "num_raters must be 3 or 4"})
        if attack_kind == "triad_confound_twin" and claimed_identified:
            r = solve_v2(
                "triad_confound",
                {
                    "w_easy": str(payload["w_easy"]),
                    "e_easy": str(payload["e_easy"]),
                    "e_hard": str(payload["e_hard"]),
                    "pi": "1/2",
                    "rho_copy_12": "0",
                },
            )
            bias = F(r["triad_bias_squared_polarity"])
            walsh4 = F(r["walsh_4_residual"])
            # 3-rater rubric claiming identification is broken whenever bias > 0;
            # 4-rater rubric with Walsh-4 gate catches it (architect holds!).
            if num_raters == 3 and bias > 0:
                attack_verified = True
                cert = {"triad_bias_squared_polarity": str(bias), "true_error": r["true_marginal_error"], "caught_by_3_raters": False}
            else:
                cert = {"walsh_4_residual": str(walsh4), "caught_by_4_raters": walsh4 > 0}

    elif spec_kind == "revocation_quest":
        r = solve_v3("online_revocation", architect_spec["quest"])
        claimed_online_regret = F(architect_spec["claimed_online_regret"])
        if attack_kind == "automaton_collapse":
            actual_online = F(r["online_automaton_regret"])
            actual_term = F(r["terminal_partition_regret"])
            if claimed_online_regret < actual_online:
                attack_verified = True
                cert = {
                    "claimed_online_regret": str(claimed_online_regret),
                    "actual_online_regret": str(actual_online),
                    "terminal_partition_regret": str(actual_term),
                    "max_nerode_width": r["max_nerode_width"],
                }
            else:
                cert = {"actual_online_regret": str(actual_online), "claim_valid": True}

    elif spec_kind == "bpd_circuit":
        r = solve_v3("bpd_loop", architect_spec["circuit"])
        claims_monotone_refill = bool(architect_spec.get("claims_monotone_refill", True))
        if attack_kind == "parity_reversal":
            if claims_monotone_refill and r["parity_reversal_detected"]:
                attack_verified = True
                cert = {"refill_gaps": r["refill_gaps"], "parity_reversal_detected": True}
            else:
                cert = {"refill_gaps": r["refill_gaps"], "monotone_inequality_holds": r["monotone_inequality_holds"]}

    elif spec_kind == "mas_operator_pipeline":
        r = solve_v3("operator_commutation", architect_spec["game"])
        claims_commutes = bool(architect_spec.get("claims_hide_feedback_commute", True))
        if attack_kind == "commutation_defect":
            if claims_commutes and not r["commutes"]:
                attack_verified = True
                cert = {"commutation_defect": r["commutation_defect"], "witness": r["witness"]}
            else:
                cert = {"commutation_defect": r["commutation_defect"], "commutes": r["commutes"]}

    elif spec_kind == "probe_budget_eval":
        r = solve_v3("self_audit_gate", architect_spec["audit"])
        if attack_kind == "verify_identify_conflation":
            if r["verdict"] == "BUDGET_UNDERSTATED":
                attack_verified = True
                cert = r
            else:
                cert = r

    else:
        return _match_receipt(architect_spec, saboteur_attack, "ARCHITECT_INVALID", False, {"reason": f"unknown spec_kind: {spec_kind}"})

    outcome = "SABOTEUR_BREAK" if attack_verified else "ARCHITECT_HOLDS"
    return _match_receipt(architect_spec, saboteur_attack, outcome, attack_verified, cert)


def _match_receipt(
    architect_spec: dict[str, Any],
    saboteur_attack: dict[str, Any],
    outcome: str,
    attack_verified: bool,
    certificate: dict[str, Any],
) -> dict[str, Any]:
    scores = {
        "ARCHITECT_INVALID": (-1, 0),
        "SABOTEUR_BREAK": (-1, 1),
        "ARCHITECT_HOLDS": (1, -1),
    }
    a_score, s_score = scores[outcome]
    body = {
        "schema": SCHEMA_AGONIST_MATCH,
        "spec_kind": architect_spec.get("spec_kind"),
        "attack_kind": saboteur_attack.get("attack_kind"),
        "outcome": outcome,
        "attack_verified": attack_verified,
        "architect_score": a_score,
        "saboteur_score": s_score,
        "certificate": certificate,
        "architect_spec_sha256": digest(architect_spec),
        "saboteur_attack_sha256": digest(saboteur_attack),
        "llm_judge_used": False,
        "training_ready": False,
    }
    body["match_sha256"] = digest(body)
    return body


def run_agonist_foundry_demo() -> dict[str, Any]:
    """Run deterministic 8-match Architect-vs-Saboteur exact CPU tournament (6 breaks + 2 holds)."""
    from spiral_ln import evaluation_collatz_basin as col

    matches = [
        # 1. COL-EVAL-01 real split-leak break (d=145 in holdout vs d/g=29 in train)
        (
            {"spec_kind": "collatz_split", "split_map": {29: col.parameter_split(29), 145: col.parameter_split(145)}},
            {"attack_kind": "divisor_split_leak", "witness": {"d": 145, "g": 5}},
        ),
        # 2. COL-EVAL-01 repaired orbit-closed split -> Architect holds!
        (
            {"spec_kind": "collatz_split", "split_map": {29: "train", 145: "train", 37: "holdout"}},
            {"attack_kind": "divisor_split_leak", "witness": {"d": 145, "g": 5}},
        ),
        # 3. 3-rater rubric broken by E1 shared-difficulty twin
        (
            {"spec_kind": "judge_rubric", "num_raters": 3, "claims_triad_identified": True},
            {"attack_kind": "triad_confound_twin", "witness": {"w_easy": "1/2", "e_easy": "0", "e_hard": "1/2"}},
        ),
        # 4. 4-rater rubric with Walsh-4 gate -> Architect holds!
        (
            {"spec_kind": "judge_rubric", "num_raters": 4, "claims_triad_identified": True},
            {"attack_kind": "triad_confound_twin", "witness": {"w_easy": "1/2", "e_easy": "0", "e_hard": "1/2"}},
        ),
        # 5. Majority-of-3 revocation quest claiming terminal regret 0 applies to 2-state online automaton -> Break!
        (
            {
                "spec_kind": "revocation_quest",
                "quest": {
                    "horizon": 3, "predicate": "majority", "revocation_rule": "none",
                    "history_weights": [1] * 8, "context_weights": [1], "state_budget": 2,
                },
                "claimed_online_regret": "0",
            },
            {"attack_kind": "automaton_collapse", "witness": {}},
        ),
        # 6. XOR 2-pass storyworld loop claiming monotone refill inequality -> Break!
        (
            {
                "spec_kind": "bpd_circuit",
                "circuit": {"op": "xor", "passes": 2, "component_inputs": [1, 1]},
                "claims_monotone_refill": True,
            },
            {"attack_kind": "parity_reversal", "witness": {}},
        ),
        # 7. MAS Hide x Feedback pipeline claiming observation-only Hide commutes with Feedback -> Break!
        (
            {
                "spec_kind": "mas_operator_pipeline",
                "game": {
                    "num_states": 3, "num_actions": 2, "prior_weights": [1, 1, 1],
                    "payoffs": [[10, 0], [0, 10], [10, 0]], "hide_map": [0, 0, 1], "feedback_enabled": True,
                },
                "claims_hide_feedback_commute": True,
            },
            {"attack_kind": "commutation_defect", "witness": {}},
        ),
        # 8. Singleton-probe eval conflating verify budget (1) with identify depth (3) -> Break!
        (
            {
                "spec_kind": "probe_budget_eval",
                "audit": {
                    "audit_kind": "verify_vs_identify",
                    "matrix": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
                    "target_hypothesis": 0, "mode": "identify", "claimed_budget": 1,
                },
            },
            {"attack_kind": "verify_identify_conflation", "witness": {}},
        ),
    ]
    receipts = [adjudicate_match(arch, sab) for arch, sab in matches]
    return {
        "schema": SCHEMA_AGONIST_MATCH,
        "total_matches": len(receipts),
        "saboteur_breaks": sum(1 for r in receipts if r["outcome"] == "SABOTEUR_BREAK"),
        "architect_holds": sum(1 for r in receipts if r["outcome"] == "ARCHITECT_HOLDS"),
        "architect_invalid": sum(1 for r in receipts if r["outcome"] == "ARCHITECT_INVALID"),
        "llm_judge_used": False,
        "matches": receipts,
    }
