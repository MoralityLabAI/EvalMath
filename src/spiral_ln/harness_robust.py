"""HG-HARNESS-06: robust posterior authorization for two compiled edges."""
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product

ARMS = ('stop', 'nominal', 'edgewise', 'union', 'joint', 'certificate')
WORLDS = tuple(product((0, 1), repeat=3))  # x0, x1, persistent flip
COSTS = (1, 1, 2, 3, 3)
ACTIONS = tuple(product((-1, 0, 1), repeat=2))  # -1: fallback
SCENARIOS = (
    ((Q(0), Q(0)), (Q(1, 20), Q(0))),
    ((Q(0), Q(0)), (Q(0), Q(1, 20)), (Q(1, 20), Q(0))),
    ((Q(0), Q(0)), (Q(1, 5), Q(0)), (Q(1, 20), Q(1, 20))),
)


def channel(w, j, z, e):
    x, y, f = w
    if j < 2:
        return 1-e if z == (w[j] ^ f) else e
    if j == 2:
        return Q(9, 10) if z == x ^ y else Q(1, 10)
    return Q(z == w[j-3])


def errors(weights, action):
    """Conditional edge and union errors under each positive-mass model."""
    out = []
    for row in weights:
        mass = sum(row)
        if mass:
            flags = [tuple(a >= 0 and a != w[i] for i, a in enumerate(action)) for w in WORLDS]
            out.append((*(sum(v*f[i] for v, f in zip(row, flags))/mass for i in range(2)),
                        sum(v*any(f) for v, f in zip(row, flags))/mass))
        else:
            out.append(None)
    return tuple(out)


def permitted(arm, risks, action, h, eps):
    if action == (-1, -1):
        return True
    if arm == 'stop':
        return False
    if arm == 'certificate':
        return all(a < 0 or (i+3, a) in h for i, a in enumerate(action))
    if arm == 'nominal':
        return risks[0] is not None and risks[0][2] <= eps
    live = [r for r in risks if r is not None]
    marg = [max(r[i] for r in live) for i in range(2)]
    if arm == 'edgewise':
        return max(marg) <= eps
    if arm == 'union':
        return sum(marg) <= eps
    if arm == 'joint':
        return max(r[2] for r in live) <= eps
    raise ValueError(arm)


def solve(models, traffic, eps, cap):
    """Optimize mixture expected cost with per-history robust risk constraints."""
    @lru_cache(None)
    def weights(h):
        rows = []
        for q, e in models:
            row = []
            for w in WORLDS:
                p = (q if w[2] else 1-q)/4
                for j, z in h:
                    p *= channel(w, j, z, e)
                row.append(p)
            rows.append(tuple(row))
        return tuple(rows)

    @lru_cache(None)
    def mass(h):
        return sum(map(sum, weights(h)))/len(models)

    @lru_cache(None)
    def risk(h, a):
        return errors(weights(h), a)

    def child(h, j, z):
        return tuple(sorted(h+((j, z),)))

    def one(arm):
        allowed = () if arm == 'stop' else (3, 4) if arm == 'certificate' else range(5)

        @lru_cache(None)
        def decide(h):
            m = mass(h)
            best = (Q(sum(traffic)), ('terminal', (-1, -1)))
            if not m:
                return best
            for a in ACTIONS:
                cost = sum(t for t, v in zip(traffic, a) if v < 0)
                if cost < best[0] and permitted(arm, risk(h, a), a, h, eps):
                    best = Q(cost), ('terminal', a)
            budget = cap-sum(COSTS[j] for j, _ in h)
            used = {j for j, _ in h}
            for j in allowed:
                if j not in used and COSTS[j] <= budget:
                    children = [child(h, j, z) for z in (0, 1)]
                    value = COSTS[j]+sum(mass(k)*decide(k)[0]/m for k in children if mass(k))
                    if value < best[0]:
                        best = value, ('probe', j)
            return best

        # Replay under each actual model. Direct latent-world enumeration checks
        # the mixture cost and leaf risks without using planner posterior weights.
        reports = []
        for q, e in models:
            leaves = {}
            paid = Q(0)
            peak = 0
            def visit(w, h, p, spent):
                nonlocal paid, peak
                if not p:
                    return
                peak = max(peak, spent)
                op, a = decide(h)[1]
                if op == 'probe':
                    paid += p*COSTS[a]
                    for z in (0, 1):
                        visit(w, child(h, a, z), p*channel(w, a, z, e), spent+COSTS[a])
                else:
                    row = leaves.setdefault((h, a), [Q(0), Q(0)])
                    row[0] += p
                    row[1] += p*any(v >= 0 and v != w[i] for i, v in enumerate(a))
            for w in WORLDS:
                visit(w, (), (q if w[2] else 1-q)/4, 0)
            assert sum(v[0] for v in leaves.values()) == 1
            residual = sum(v[0]*sum(t for t, a in zip(traffic, k[1]) if a < 0) for k, v in leaves.items())
            worst = max((v[1]/v[0] for v in leaves.values()), default=Q(0))
            wrong = sum(v[1] for v in leaves.values())
            violation = sum(v[0] for v in leaves.values() if v[1] > eps*v[0])
            reports.append(dict(cost=paid+residual, wrong=wrong, worst=worst, violating_mass=violation, peak=peak))
        mean = sum(r['cost'] for r in reports)/len(models)
        assert mean == decide(())[0]
        return dict(cost=mean, first=decide(())[1], reports=reports)

    return {a: one(a) for a in ARMS}


def census(split):
    for s, cap, t, eps in product(range(3), (0, 2, 4, 6) if split == 'audit' else (1, 3),
                                  ((2, 2), (3, 9), (10, 10)) if split == 'audit' else ((4, 4), (2, 7)),
                                  (Q(1, 20), Q(2, 25), Q(1, 10))):
        yield (f'{split}/{s}/{cap}/{t}/{eps}', cap, eps, t, solve(SCENARIOS[s], t, eps, cap))


def summarize(rows):
    return {a: dict(cost=str(sum(r[a]['cost'] for _, _, _, _, r in rows)),
                    violating_cells=sum(any(v['violating_mass'] for v in r[a]['reports']) for _, _, _, _, r in rows),
                    max_leaf_error=str(max(v['worst'] for _, _, _, _, r in rows for v in r[a]['reports']))) for a in ARMS}
