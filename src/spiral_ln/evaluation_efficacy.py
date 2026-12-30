"""EET-01--03: exact finite fault detection and differential calibration."""
from fractions import Fraction as Q
from itertools import product


def probability(x):
    if type(x) not in (int, Q) or not 0 <= x <= 1:
        raise ValueError("expected rational probability")
    return Q(x)


def law(weights):
    p = {z: probability(v) for z, v in weights.items()}
    if sum(p.values()) != 1:
        raise ValueError("law must sum to one")
    return p


def pushforward(p, observe):
    out = {}
    for z, mass in law(p).items():
        y = observe(z)
        out[y] = out.get(y, Q(0)) + mass
    return out


def tv(clean, faulty):
    p, q = law(clean), law(faulty)
    return sum((abs(p.get(z, 0) - q.get(z, 0)) for z in p.keys() | q.keys()), Q(0)) / 2


def balanced_accuracy(clean, faulty):
    return (1 + tv(clean, faulty)) / 2


def detection_frontier(clean, faulty, alpha):
    """Max true-positive rate among randomized tests with FPR <= alpha."""
    p, q = law(clean), law(faulty)
    remaining = probability(alpha)
    # Fault-only symbols are free; positive-clean-mass symbols are fractional knapsack.
    hit = sum((q[z] for z in q if not p.get(z, 0)), Q(0))
    rows = [(q.get(z, Q(0)) / mass, mass, q.get(z, Q(0)))
            for z, mass in p.items() if mass]
    for _, mass, fault_mass in sorted(rows, reverse=True):
        spent = min(remaining, mass)
        hit += spent * fault_mass / mass
        remaining -= spent
    return hit


def parity_laws(n):
    if type(n) is not int or n < 1:
        raise ValueError("positive integer trace length required")
    mass = Q(1, 2 ** (n - 1))
    traces = list(product((0, 1), repeat=n))
    return tuple({t: mass for t in traces if sum(t) % 2 == bit} for bit in (0, 1))


def projected_parity(n, indices):
    indices = tuple(indices)
    if len(set(indices)) != len(indices) or any(type(i) is not int or not 0 <= i < n for i in indices):
        raise ValueError("invalid projection indices")
    return tuple(pushforward(p, lambda t: tuple(t[i] for i in indices)) for p in parity_laws(n))


def reported_score(prevalence, sensitivity, false_positive):
    p, s, f = map(probability, (prevalence, sensitivity, false_positive))
    return s * p + f * (1 - p)


def calibration_interval(score, sensitivity, false_positive):
    """Sharp feasible prevalence interval for rectangular calibration bounds."""
    q = probability(score)
    sl, sh = map(probability, sensitivity)
    fl, fh = map(probability, false_positive)
    if not fl <= fh < sl <= sh:
        raise ValueError("require ordered bounds and uniformly informative judge")
    lo = max(Q(0), (q - fh) / (sh - fh))
    hi = min(Q(1), (q - fl) / (sl - fl))
    if lo > hi:
        raise ValueError("score is inconsistent with calibration bounds")
    return lo, hi
