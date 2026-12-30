"""VESC-13: exact column generation for hard-budget worst-item audit coverage."""
from fractions import Fraction as F
from itertools import product
from random import Random


def knapsack(costs, budget, weights):
    """Exact additive pricing; returns (weight, selected indices). Empty allowed."""
    if len(costs) != len(weights) or budget < 0 or any(c <= 0 for c in costs):
        raise ValueError('invalid knapsack')
    cap = min(budget, sum(costs))
    dp = [(F(0), ()) for _ in range(cap + 1)]
    for i, (c, w) in enumerate(zip(costs, weights)):
        for b in range(cap, c - 1, -1):
            v, a = dp[b - c]
            cand = (v + w, a + (i,))
            if cand[0] > dp[b][0]:
                dp[b] = cand
    return dp[cap]


def restricted(columns, n):
    """Exact packing LP max sum y_i, sum_{i in A} y_i <= 1.

    Singleton constraints guarantee boundedness. Bland's rule for both pivots.
    Return packing y, dual cover x, objective, number of pivots.
    """
    m = len(columns)
    tab = [[F(int(i in a)) for i in range(n)] + [F(int(j == k)) for k in range(m)] + [F(1)]
           for j, a in enumerate(columns)]
    obj = [F(-1)] * n + [F(0)] * (m + 1)
    basis = list(range(n, n + m))
    pivots = 0
    while True:
        j = next((j for j, x in enumerate(obj[:-1]) if x < 0), None)
        if j is None:
            break
        i = min((i for i in range(m) if tab[i][j] > 0),
                key=lambda i: (tab[i][-1] / tab[i][j], basis[i]))
        row = [x / tab[i][j] for x in tab[i]]
        tab[i] = row
        for k, other in enumerate(tab):
            if k != i and other[j]:
                q = other[j]
                tab[k] = [x - q * z for x, z in zip(other, row)]
        if obj[j]:
            q = obj[j]
            obj = [x - q * z for x, z in zip(obj, row)]
        basis[i] = j
        pivots += 1
    y = [F(0)] * n
    for i, j in enumerate(basis):
        if j < n:
            y[j] = tab[i][-1]
    x = tuple(obj[n:n + m])
    assert sum(y) == sum(x) == obj[-1]
    assert min(y) >= 0 and min(x) >= 0
    assert all(sum(y[i] for i in a) <= 1 for a in columns)
    assert all(sum(v for a, v in zip(columns, x) if i in a) >= 1 for i in range(n))
    return tuple(y), x, obj[-1], pivots


def certify(costs, budget, t, mix, adversary):
    n = len(costs)
    assert len(adversary) == n and sum(adversary) == 1 and min(adversary) >= 0
    assert sum(p for _, p in mix) == 1 and all(p > 0 for _, p in mix)
    assert all(len(a) == len(set(a)) and all(0 <= i < n for i in a)
               and sum(costs[i] for i in a) <= budget for a, _ in mix)
    assert all(sum(p for a, p in mix if i in a) >= t for i in range(n))
    assert knapsack(costs, budget, adversary)[0] == t
    return True


def solve(costs, budget):
    """Maximize minimum inclusion over distributions of nonempty affordable subsets.

    If no nonempty subset is affordable, return None. Exact global certificates
    are checked via the knapsack pricing oracle. No iteration cap or poly-time claim.
    """
    costs = tuple(costs)
    if not costs or any(c <= 0 for c in costs) or budget < 0:
        raise ValueError('invalid costs or budget')
    n = len(costs)
    fit = tuple(i for i,c in enumerate(costs) if c <= budget)
    if not fit:
        return None
    if len(fit) < n:
        t = F(0)
        mix = (((fit[0],), F(1)),)
        adversary = tuple(F(i == next(j for j in range(n) if j not in fit)) for i in range(n))
        assert certify(costs,budget,t,mix,adversary)
        return dict(value=t, mix=mix, adversary=adversary, columns=1, rounds=0, pivots=0)
    # Seed singletons and deterministic cyclic greedy feasible sets.
    columns = [(i,) for i in range(n)]
    seen = set(columns)
    order = tuple(sorted(range(n), key=lambda i: (costs[i], i)))
    for k in range(n):
        left = budget
        a = []
        for i in order[k:] + order[:k]:
            if costs[i] <= left:
                a.append(i)
                left -= costs[i]
        a = tuple(sorted(a))
        if a not in seen:
            seen.add(a)
            columns.append(a)
    pivots = rounds = 0
    while True:
        y, x, z, p = restricted(columns,n)
        rounds += 1
        pivots += p
        price, a = knapsack(costs,budget,y)
        if price <= 1:
            t = 1/z
            mix = tuple((a, v/z) for a,v in zip(columns,x) if v)
            adversary = tuple(v/z for v in y)
            assert certify(costs,budget,t,mix,adversary)
            return dict(value=t,mix=mix,adversary=adversary,columns=len(columns),rounds=rounds,pivots=pivots)
        assert a and a not in seen
        columns.append(a)
        seen.add(a)


def full_columns(costs,budget):
    return tuple(tuple(i for i,b in enumerate(bits) if b) for bits in product((0,1),repeat=len(costs))
                 if any(bits) and sum(c*b for c,b in zip(costs,bits))<=budget)


def exhaustive_value(costs,budget):
    cols = full_columns(costs,budget)
    if not cols:
        return None
    if max(costs)>budget:
        return F(0)
    return 1/restricted(cols,len(costs))[2]


def receipt():
    checks=0
    for n in range(1,5):
        for c in product((1,2,3),repeat=n):
            for b in range(1,sum(c)+1):
                v=solve(c,b)
                assert (None if v is None else v['value']) == exhaustive_value(c,b)
                checks+=1
    rng=Random(611303)
    panels=[]
    for n in (8,12,16,20,24):
        c=tuple(rng.randint(1,9) for _ in range(n))
        b=max(max(c),sum(c)//2)
        v=solve(c,b)
        assert certify(c,b,v['value'],v['mix'],v['adversary'])
        checks+=1
        # Count feasible subsets by integer DP without enumeration.
        counts=[1]+[0]*b
        for cost in c:
            for j in range(b,cost-1,-1):
                counts[j]+=counts[j-cost]
        panels.append(dict(n=n,costs=c,budget=b,value=str(v['value']),columns=v['columns'],
                           rounds=v['rounds'],pivots=v['pivots'],feasible_subsets=sum(counts)-1,
                           support=len(v['mix']),mix=[[a,str(p)] for a,p in v['mix']],
                           adversary=list(map(str,v['adversary']))))
    return dict(evidence='exact rational coverage optimization; synthetic costs; no utility or wall-time speedup claim',checks=checks,panels=panels)


if __name__=='__main__':
    import json
    print(json.dumps(receipt(),sort_keys=True,indent=2))
