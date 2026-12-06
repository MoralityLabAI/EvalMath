"""CV-01: exact design arithmetic and exploratory paired-loss resampling.

A planning model, not a significance test or substitute for independent worlds.
Keys are (root, split, fit); fit identifiers are nested within split.
"""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations

FACTORS = ('root', 'split', 'fit', 'root_split', 'residual')
CELLS = ('same_root_split', 'different_root_same_fit',
         'different_root_same_split', 'same_root_different_split',
         'different_root_different_split')


def validate(keys):
    keys = tuple(keys)
    if not keys or any(not isinstance(k, tuple) or len(k) != 3 or
                       any(not isinstance(x, str) or not x for x in k) for k in keys):
        raise ValueError('nonempty (root, split, fit) string tuples required')
    if len(set(keys)) != len(keys):
        raise ValueError('duplicate root/split/fit observation')
    return keys


def levels(k):
    r, s, f = k
    return r, s, (s, f), (r, s), k


def design_coefficients(keys):
    """Exact variance multipliers for the equally weighted row mean."""
    keys = validate(keys)
    counts = [Counter() for _ in FACTORS]
    for k in keys:
        for c, v in zip(counts, levels(k)):
            c[v] += 1
    return {name: F(sum(n*n for n in c.values()), len(keys)**2)
            for name, c in zip(FACTORS, counts)}


def projected_variance(keys, variances):
    if set(variances) != set(FACTORS):
        raise ValueError('five named variance components required')
    v = {k: F(x) for k, x in variances.items()}
    if min(v.values()) < 0:
        raise ValueError('variance components must be nonnegative')
    return sum((c*v[k] for k, c in design_coefficients(keys).items()), F(0))


def pair_cell(a, b):
    r, s, f = a
    t, u, g = b
    if a == b:
        raise ValueError('distinct observations required')
    if s == u:
        if r == t:
            return CELLS[0]
        return CELLS[1] if f == g else CELLS[2]
    return CELLS[3] if r == t else CELLS[4]


def estimate_components(effects):
    """Method of moments from half squared paired-effect differences.

    Expectations are exact under the independent additive random-effects model;
    pairs sharing observations are dependent. Counts are support, not degrees
    of freedom. Negative estimates are retained and clipped for planning only.
    """
    keys = validate(effects)
    y = {k: F(v) for k, v in effects.items()}
    sums = dict.fromkeys(CELLS, F(0))
    counts = dict.fromkeys(CELLS, 0)
    for a, b in combinations(keys, 2):
        c = pair_cell(a, b)
        sums[c] += (y[a]-y[b])**2 / 2
        counts[c] += 1
    if not all(counts.values()):
        raise ValueError('pilot lacks one or more pair categories')
    p, q, r, s, t = (sums[c]/counts[c] for c in CELLS)
    a, b, c = t-s, t-r, r-q
    d, e = s-p-b, p-c
    raw = dict(zip(FACTORS, (a, b, c, d, e)))
    return {'raw': raw, 'clipped': {k: max(F(0), v) for k, v in raw.items()},
            'pair_counts': counts, 'pair_moments': {k: sums[k]/counts[k] for k in CELLS}}


def audit_manifest(keys, train_by_split, development_roots, confirmation_roots):
    """Validate declared group custody, not the truth of its provenance."""
    keys = validate(keys)
    dev, confirm = set(development_roots), set(confirmation_roots)
    if not dev or not confirm or dev & confirm:
        raise ValueError('nonempty disjoint development and confirmation groups required')
    if set(train_by_split) != {s for _, s, _ in keys}:
        raise ValueError('training manifest must cover exactly the declared splits')
    held = {}
    for r, s, f in keys:
        train = set(train_by_split[s])
        if not train or not train <= dev or r not in dev or r in train:
            raise ValueError('training/validation group leakage or undeclared group')
        held.setdefault((s, f), set()).add(r)
    for s in train_by_split:
        supports = [v for (split, _), v in held.items() if split == s]
        if any(v != supports[0] for v in supports):
            raise ValueError('fit seeds within a split must share held-out roots')
    return {'development_groups': len(dev), 'confirmation_groups': len(confirm),
            'observed_groups': len({r for r, _, _ in keys}), 'rows': len(keys)}


def allocate(effects, plans, mechanistic_floor=0):
    """Rank preregistered extension designs by projected variance gain / cost.

    plans: mapping action -> (complete extended design keys, positive cost).
    All effects must be oriented paired differences, reduced to one value per
    independent root/split/fit. Costs use a common caller-declared unit.
    No outcome from this function authorizes opening confirmation data.
    """
    base = set(validate(effects))
    floor = F(mechanistic_floor)
    if floor < 0:
        raise ValueError('mechanistic floor must be nonnegative')
    mean = sum((F(v) for v in effects.values()), F(0))/len(base)
    if mean <= floor:
        return {'decision': 'REDESIGN_INTERVENTION', 'mean': mean,
                'reason': 'pilot_effect_not_above_mechanistic_floor'}
    fit = estimate_components(effects)
    prior = projected_variance(base, fit['clipped'])
    if prior == 0:
        return {'decision': 'PILOT_ONLY', 'mean': mean,
                'reason': 'zero_estimated_variance_uninformative', 'fit': fit}
    roots = {r for r, _, _ in base}
    splits = {s for _, s, _ in base}
    fits = {(s, f) for _, s, f in base}
    rows = []
    for action, (keys, cost) in sorted(plans.items()):
        keys, cost = set(validate(keys)), F(cost)
        if not base < keys or cost <= 0:
            raise ValueError('extension must retain pilot and have positive cost')
        added = keys-base
        if action == 'ADD_FRESH_ROOTS':
            valid = all(r not in roots and (s, f) in fits for r, s, f in added)
        elif action == 'ADD_FIT_SEEDS':
            valid = all(r in roots and s in splits and (s, f) not in fits for r, s, f in added)
        elif action == 'RESAMPLE_SPLITS':
            valid = all(r in roots and s not in splits for r, s, f in added)
        else:
            raise ValueError('unknown action')
        if not valid:
            raise ValueError('extension does not match action')
        post = projected_variance(keys, fit['clipped'])
        rows.append({'action': action, 'cost': cost, 'variance': post,
                     'gain_per_cost': (prior-post)/cost, 'added_rows': len(added)})
    rows.sort(key=lambda x: (-x['gain_per_cost'], x['action']))
    return {'decision': rows[0]['action'] if rows and rows[0]['gain_per_cost'] > 0 else 'PILOT_ONLY',
            'mean': mean, 'variance': prior, 'fit': fit, 'ranked': rows,
            'evidence': 'EXPLORATORY_ALLOCATION_ONLY'}
