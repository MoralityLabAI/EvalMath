"""VESC finite static-world exact decision and acquisition oracle (stdlib only)."""
from fractions import Fraction as F
from itertools import product, combinations
from functools import lru_cache
from pathlib import Path
import hashlib
import json


def worlds():
    # row = (integer mass, target bit, tuple of deterministic observations)
    routing = [(1, z, (f, z if f == 0 else x, z if f == 1 else x, z))
               for f, z, x in product(range(2), repeat=3)]
    reversal = [(3 if m == 0 else 1, z, (z ^ m, m, z))
                for z, m in product(range(2), repeat=2)]
    return {"routing": (routing, (1, 2, 2, 4)),
            "reversal": (reversal, (1, 2, 4))}


def mass(rows, ids):
    return sum(rows[i][0] for i in ids)


def stop(rows, ids):
    return max(sum(rows[i][0] for i in ids if rows[i][1] == z) for z in (0, 1))


def split(rows, ids, probes):
    cells = {}
    for i in ids:
        key = tuple(rows[i][2][p] for p in probes)
        cells.setdefault(key, []).append(i)
    return tuple(tuple(c) for c in cells.values())


def adaptive(rows, costs, budget):
    """Return exact accuracy and expected spend; maximize accuracy, then minimize spend."""
    @lru_cache(None)
    def dp(ids, available, b):
        best = (stop(rows, ids), 0)
        for p in available:
            if costs[p] > b:
                continue
            rest = tuple(j for j in available if j != p)
            children = [dp(c, rest, b - costs[p]) for c in split(rows, ids, (p,))]
            cand = (sum(a for a, _ in children), mass(rows, ids)*costs[p] + sum(s for _, s in children))
            if (cand[0], -cand[1]) > (best[0], -best[1]):
                best = cand
        return best
    ids = tuple(range(len(rows)))
    return tuple(F(v, mass(rows, ids)) for v in dp(ids, tuple(range(len(costs))), budget))


def fixed(rows, costs, budget):
    ids = tuple(range(len(rows)))
    best = (0, 0)
    for n in range(len(costs)+1):
        for ps in combinations(range(len(costs)), n):
            c = sum(costs[p] for p in ps)
            if c <= budget:
                cand = (sum(stop(rows, cell) for cell in split(rows, ids, ps)), -c)
                best = max(best, cand)
    return F(best[0], mass(rows, ids)), -best[1]


def exhaustive(rows, costs, budget):
    """Independent feasible adaptive-tree outcome enumeration (no Bellman maximization)."""
    def visit(ids, remaining, b):
        total = sum(rows[i][0] for i in ids)
        out = {(sum(rows[i][0] for i in ids if rows[i][1] == y), 0) for y in (0, 1)}
        for p in remaining:
            if costs[p] > b:
                continue
            obs = sorted({rows[i][2][p] for i in ids})
            sub = [visit(tuple(i for i in ids if rows[i][2][p] == o),
                         remaining - {p}, b-costs[p]) for o in obs]
            for choice in product(*sub):
                out.add((sum(a for a, _ in choice), total*costs[p]+sum(s for _, s in choice)))
        return out
    ids = tuple(range(len(rows)))
    a, s = max(visit(ids, set(range(len(costs))), budget), key=lambda v: (v[0], -v[1]))
    return F(a, mass(rows, ids)), F(s, mass(rows, ids))


def squared_risk(rows, probes):
    ids = tuple(range(len(rows)))
    risk = F(0)
    for cell in split(rows, ids, probes):
        m = mass(rows, cell)
        p = F(sum(rows[i][0]*rows[i][1] for i in cell), m)
        risk += F(m, mass(rows, ids))*p*(1-p)
    return risk


def receipt():
    panels = {}
    checks = 0
    for name, (rows, costs) in worlds().items():
        panel = []
        previous = F(0)
        for b in range(5):
            a, spend = adaptive(rows, costs, b)
            f, fs = fixed(rows, costs, b)
            assert (a, spend) == exhaustive(rows, costs, b)
            assert a >= f and a >= previous and 0 <= spend <= b
            checks += 2
            previous = a
            panel.append(dict(budget=b, adaptive=str(a), fixed=str(f),
                              adaptive_spend=str(spend), fixed_spend=str(fs)))
        panels[name] = panel
    assert [x['adaptive'] for x in panels['routing']] == ['1/2','1/2','3/4','1','1']
    assert [x['fixed'] for x in panels['routing']] == ['1/2','1/2','3/4','3/4','1']
    assert [x['adaptive'] for x in panels['reversal']] == ['1/2','3/4','3/4','1','1']
    rows, _ = worlds()['routing']
    assert squared_risk(rows, ()) == squared_risk(rows, (0,)) == F(1,4)
    assert squared_risk(rows, (1,)) == F(3,16)
    assert squared_risk(rows, (0,1,2)) == 0
    checks += 6
    return dict(evidence='exact finite synthetic worlds; no learned or scale-transfer result',
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                checks=checks, panels=panels)


if __name__ == '__main__':
    print(json.dumps(receipt(), indent=2, sort_keys=True))
