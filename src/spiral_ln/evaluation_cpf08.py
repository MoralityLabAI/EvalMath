"""Exact observability of a finite source panel. No distribution is fitted."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations, product

from .cpf08_sources import PRIMARY, between, head, modules

# Each projection reads ONLY the offered file pair. No filenames, IDs or outcomes.
QUERIES = ("head", "source", "parameters", "machine", "gap", "target")


def normal(text):
    return " ".join(text.split())


def readouts(model, theorem):
    record = between(model, "structure BinaryGapReduction", "end UniqueGamesTheorem.Explicit.")
    language = between(model, "def language ", "end UniqueGamesTheorem.BinaryLanguage")
    target = between(model, "structure Constraint ", "/-- Constraint occurrences")
    parameters, tail = record.split("  simpleBipartite :")
    before_gap, gap = tail.split("  completeness :")
    machine = before_gap.partition("  computation :")[2]
    return {
        "head": normal(head(theorem)),
        "source": normal(language),
        "parameters": normal(parameters),
        "machine": normal(machine),
        "gap": normal(gap),
        "target": normal(target),
        "record": normal(record),
    }


def finite_probes(view):
    """Partial interpreter for this fixed grammar. Reject unsupported readings."""
    def choose(field, alternatives):
        found = [value for token, value in alternatives if token in view[field]]
        if len(found) != 1:
            raise ValueError(f"cannot interpret {field}")
        return found[0]

    # parseClauses (length + 1) [] = none. A malformed input distinguishes True.
    malformed_yes = choose("source", [(":= True", True), ("decodeFormula input", False)])
    every = "∀ labeling,"
    some = "∃ labeling,"
    complete, sound = view["gap"].split("soundness :")
    if any(sum(x in clause for x in (some, every)) != 1 for clause in (complete, sound)):
        raise ValueError("unknown labeling quantifier")
    counts = [int(i == j) for i, j in product(range(2), repeat=2)]
    # One identity edge, at the two independent quarter thresholds.
    yes = (all if every in complete else any)(4 * n >= 3 for n in counts)
    no = (all if every in sound else any)(4 * n <= 1 for n in counts)
    # Can a row admit both outputs? Enumerate every Boolean 2x2 table.
    relation = choose("target", [("relation : Vector", True), ("permutation : PermutationTable", False)])
    admissible = []
    for a, b, c, d in product(range(2), repeat=4):
        if relation or (a + b == c + d == a + c == b + d == 1):
            admissible.append((a, b, c, d))
    return malformed_yes, yes, no, any(a and b for a, b, _, _ in admissible)


def channels(pair, axioms):
    """Progressive observations. Axioms belong to the contract declaration alone."""
    model, theorem = pair
    v = readouts(model, theorem)
    h = (v["head"],)
    r = h + (v["record"],)
    k = r + (tuple(sorted(axioms)),)
    w = k + finite_probes(v)
    return {
        "signature": h,
        "plus_record": r,
        "plus_contract_axioms": k,
        "plus_probes": w,
        "expanded": w + tuple(v[q] for q in QUERIES),
        "probes_alone": finite_probes(v),
        "contract_axioms_alone": tuple(sorted(axioms)),
    }


def score(observations, weights):
    """Optimal binary accuracy and best false-acceptance mass at perfect recall.

    weights[name] = (faithful mass, unfaithful mass), in arbitrary exact units.
    """
    if set(observations) != set(weights) or not observations:
        raise ValueError("need one observation per root")
    cells = defaultdict(Counter)
    for key, obs in observations.items():
        good, bad = weights[key]
        if any(type(x) not in (int, F) or x < 0 for x in (good, bad)):
            raise ValueError("nonnegative exact weights required")
        cells[obs].update(good=good, bad=bad)
    mass = sum(c.total() for c in cells.values())
    if not mass:
        raise ValueError("empty distribution")
    optimum = sum(max(c["good"], c["bad"]) for c in cells.values())
    false_mass = sum(c["bad"] for c in cells.values() if c["good"])
    negatives = sum(c["bad"] for c in cells.values())
    return {
        "ceiling": str(F(optimum, mass)),
        "min_false_accept_given_negative_at_full_recall":
            str(F(false_mass, negatives)) if negatives else None,
        "cells": sorted([[str(F(c["good"], mass)), str(F(c["bad"], mass))]
                         for c in cells.values() if c.total()]),
    }


def exhaustive(observations, weights):
    """Independent oracle enumerating every deterministic map from views to bits."""
    cells = list(dict.fromkeys(observations.values()))
    if len(cells) > 12:
        raise ValueError("bounded enumeration only")
    actions = product((0, 1), repeat=len(cells))
    total = sum(sum(pair) for pair in weights.values())
    best = 0
    for action in actions:
        guess = dict(zip(cells, action))
        best = max(best, sum(weights[name][guess[obs]] for name, obs in observations.items()))
    return str(F(best, total))


def analyze(axioms, families=PRIMARY):
    """Six equally likely families, and a fair original/mutant coin within each."""
    if len(set(families)) != len(families) or not families or "original" in families:
        raise ValueError("distinct mutants required")
    cases = modules()
    panel = {n: cases[n] for n in ("original", *families)}
    obs = {n: channels(pair, axioms["original" if n == "errors" else n])
           for n, pair in panel.items()}
    weights = {"original": (len(families), 0), **{n: (0, 1) for n in families}}
    curves = {}
    for label in obs["original"]:
        values = {n: row[label] for n, row in obs.items()}
        pooled = score(values, weights)
        if pooled["ceiling"] != exhaustive(values, weights):
            raise ArithmeticError(label)
        pairs = {}
        for n in families:
            pair = {"original": values["original"], n: values[n]}
            prior = {"original": (1, 0), n: (0, 1)}
            s = score(pair, prior)
            if s["ceiling"] != exhaustive(pair, prior):
                raise ArithmeticError((label, n))
            pairs[n] = s["ceiling"]
        curves[label] = {"pair": pairs, **pooled}
    return curves


def audit_bank():
    """Unit cost per named query. Optimize over all subsets, including the empty set."""
    cases = modules()
    rows = {n: readouts(*cases[n]) for n in ("original", *PRIMARY)}
    hits = {q: [n for n in PRIMARY if rows[n][q] != rows["original"][q]] for q in QUERIES}
    curve = []
    for budget in range(len(QUERIES) + 1):
        masks = list(combinations(QUERIES, budget))
        gains = [len(set().union(*(hits[q] for q in mask))) for mask in masks]
        best = max(gains)
        curve.append({"budget": budget, "separated": best,
                      "ceiling": str(F(1, 2) + F(best, 2 * len(PRIMARY))),
                      "min_false_accept_given_negative_at_full_recall":
                          str(1 - F(best, len(PRIMARY))),
                      "optimal": [list(m) for m, g in zip(masks, gains) if g == best]})
    # Independent dynamic program. Split on every transcript, including ties
    # and the stop action. No assumption that failed cases stop immediately.
    @lru_cache(None)
    def correct(survivors, remaining, budget):
        yes = len(PRIMARY) if "original" in survivors else 0
        no = len(survivors) - int("original" in survivors)
        best = max(yes, no)
        if budget:
            for q in remaining:
                branches = defaultdict(list)
                for n in survivors:
                    branches[rows[n][q]].append(n)
                rest = tuple(a for a in remaining if a != q)
                best = max(best, sum(correct(tuple(v), rest, budget - 1) for v in branches.values()))
        return best

    for r in curve:
        adaptive = F(correct(tuple(rows), QUERIES, r["budget"]), 2 * len(PRIMARY))
        if str(adaptive) != r["ceiling"]:
            raise ArithmeticError("adaptive and fixed optima differ")
        r["adaptive_ceiling"] = str(adaptive)
    return {"hits": hits, "curve": curve,
            "minimum": next(r["budget"] for r in curve if r["separated"] == len(PRIMARY))}
