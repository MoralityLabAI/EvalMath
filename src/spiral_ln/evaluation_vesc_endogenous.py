"""VESC-09: finite minimax frozen-audit allocation; exact rational arithmetic."""
from fractions import Fraction as F
from itertools import combinations, product
from math import comb
from pathlib import Path
import hashlib
import json


def miss(n, k, m):
    """Hypergeometric probability of zero invalid items in m draws."""
    if not (0 <= k <= n and 0 <= m <= n):
        raise ValueError('invalid counts')
    return F(comb(n-k, m), comb(n, m))


def matrix(ns, costs, budget, k):
    if len(ns) != len(costs) or not ns or any(n < 1 for n in ns) or any(c < 1 for c in costs):
        raise ValueError('invalid strata')
    if budget < 0 or not 0 <= k <= sum(ns):
        raise ValueError('invalid budget or failure count')
    counts = list(product(*(range(n+1) for n in ns)))
    feasible = [m for m in counts if sum(a*c for a,c in zip(m,costs)) <= budget]
    # Coordinatewise dominated allocations never improve the all-pass guarantee.
    rows = [m for m in feasible if not any(m != v and all(a <= b for a,b in zip(m,v)) for v in feasible)]
    cols = [z for z in counts if sum(z) == k]
    a = [[prod(miss(n,z,m) for n,z,m in zip(ns,bad,sample)) for bad in cols] for sample in rows]
    return rows, cols, a


def prod(values):
    v = F(1)
    for x in values:
        v *= x
    return v


def linear(a, b):
    """Exact square linear solve; singular systems return None."""
    a = [[F(v) for v in row]+[F(rhs)] for row,rhs in zip(a,b)]
    n = len(a)
    for i in range(n):
        p = next((j for j in range(i,n) if a[j][i]), None)
        if p is None:
            return None
        a[i],a[p] = a[p],a[i]
        a[i] = [x/a[i][i] for x in a[i]]
        for j in range(n):
            if j != i:
                t = a[j][i]
                a[j] = [x-t*y for x,y in zip(a[j],a[i])]
    return tuple(row[-1] for row in a)


def primal(a):
    """Enumerate basic feasible minimax mixtures (row player minimizes)."""
    r,c = len(a),len(a[0])
    best = None
    for k in range(1,min(r,c)+1):
        for s in combinations(range(r),k):
            for t in combinations(range(c),k):
                sol = linear([[1]*k+[0]]+[[a[i][j] for i in s]+[-1] for j in t], [1]+[0]*k)
                if sol is None or min(sol[:-1]) < 0:
                    continue
                p = tuple(sol[s.index(i)] if i in s else F(0) for i in range(r))
                v = sol[-1]
                if any(sum(p[i]*a[i][j] for i in range(r)) > v for j in range(c)):
                    continue
                if best is None or v < best[0]:
                    best = (v,p)
    if best is None:
        raise AssertionError('no basic feasible solution')
    return best


def minimax(a):
    v,p = primal(a)
    neg_transpose = [[-x for x in row] for row in zip(*a)]
    w,q = primal(neg_transpose)
    assert v == -w
    # Explicit primal/dual certificate, independent of vertex selection.
    assert sum(p) == sum(q) == 1 and min(p) >= 0 and min(q) >= 0
    assert all(sum(p[i]*a[i][j] for i in range(len(p))) <= v for j in range(len(q)))
    assert all(sum(a[i][j]*q[j] for j in range(len(q))) >= v for i in range(len(p)))
    return v,p,q


def explicit_miss(n,k,m):
    bad = set(range(k))
    samples = list(combinations(range(n),m))
    return F(sum(not (bad & set(s)) for s in samples), len(samples))


def receipt():
    checks = 0
    for n in range(1,9):
        for k,m in product(range(n+1),repeat=2):
            assert miss(n,k,m) == explicit_miss(n,k,m)
            checks += 1
    panels = []
    for ns,costs,b in [((4,4),(1,2),4),((4,4),(1,2),5),((4,4),(1,2),6),
                       ((4,4),(1,1),4),((3,5),(1,2),5),((5,3),(1,2),5)]:
        for k in (1,2,3):
            rows,cols,a = matrix(ns,costs,b,k)
            v,p,q = minimax(a)
            fixed = min(max(row) for row in a)
            assert 0 <= v <= fixed <= 1
            checks += 1
            panels.append(dict(sizes=ns,costs=costs,budget=b,invalid=k,
                               fixed_miss=str(fixed), minimax_miss=str(v),
                               allocation_mix=[dict(counts=m,probability=str(x)) for m,x in zip(rows,p) if x],
                               least_favorable_mix=[dict(counts=m,probability=str(x)) for m,x in zip(cols,q) if x]))
    # Equal-cost case: uniform sample without replacement is globally minimax.
    for k in (1,2,3):
        _,_,a = matrix((4,4),(1,1),4,k)
        assert minimax(a)[0] == miss(8,k,4)
        checks += 1
    return dict(evidence='exact finite frozen audit game; perfect external labels; no learned-agent result',
                checks=checks, source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),panels=panels)


if __name__ == '__main__':
    print(json.dumps(receipt(),indent=2,sort_keys=True))
