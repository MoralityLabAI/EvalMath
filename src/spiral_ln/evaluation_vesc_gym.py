"""VESC-10 finite research acquisition + frozen audit gym (stdlib, exact)."""
from dataclasses import dataclass
from fractions import Fraction as F
from functools import cache
from itertools import combinations, product
from math import prod
from random import Random
from pathlib import Path
import hashlib
import json


@dataclass(frozen=True)
class World:
    # Integer probabilities over denominator 4. Shared flip + independent fixed noise.
    truth: tuple
    source: int
    noise: tuple

    @property
    def n(self):
        return len(self.truth)

    def rows(self):
        n = self.n
        probs = self.truth + (self.source,) + self.noise
        for bits in product((0, 1), repeat=2*n+1):
            weight = prod(p if b else 4-p for b, p in zip(bits, probs))
            if weight:
                z, g, e = bits[:n], bits[n], bits[n+1:]
                yield weight, z, tuple(a ^ g ^ b for a,b in zip(z,e)) + (g,) + z

    def costs(self):
        return (1,)*self.n + (2,) + (3,)*self.n


# Unnormalized metrics: valid released, invalid released, any-invalid release, spend.
ZERO = (F(0),)*4
AUDIT = 2
PENALTY = 2


def add(values):
    return tuple(sum(v[i] for v in values) for i in range(4))


def rank(v):
    return (v[0] - PENALTY*v[1], -v[2], -v[3])


class Gym:
    def __init__(self, world):
        self.world = world
        self.rows = tuple(world.rows())
        self.ids = tuple(range(len(self.rows)))
        self.costs = world.costs()
        self.mass = sum(r[0] for r in self.rows)

    @cache
    def weight(self, ids):
        return sum(self.rows[i][0] for i in ids)

    @cache
    def split(self, ids, probes):
        cells = {}
        for i in ids:
            key = tuple(self.rows[i][2][j] for j in probes)
            cells.setdefault(key, []).append(i)
        return tuple(tuple(v) for v in cells.values())

    @cache
    def release(self, ids, selection):
        if not selection:
            return ZERO
        # A uniform one-item, independent, exact audit rejects the entire frozen pool
        # on failure; otherwise all submitted claims are released.
        good = bad = risk = F(0)
        m = len(selection)
        for i in ids:
            w, z, _ = self.rows[i]
            k = sum(z[j] for j in selection)
            passing = F(w*k, m)
            good += passing*k
            bad += passing*(m-k)
            risk += passing*(k < m)
        return good, bad, risk, F(AUDIT*self.weight(ids))

    @cache
    def terminal(self, ids, budget):
        if budget < AUDIT:
            return ZERO, ()
        choices = ((self.release(ids, s), s) for k in range(self.world.n+1)
                   for s in combinations(range(self.world.n), k))
        return max(choices, key=lambda v: rank(v[0]))

    def pay(self, v, ids, cost):
        return v[:3] + (v[3] + cost*self.weight(ids),)

    @cache
    def adaptive(self, ids, menu, budget):
        best = self.terminal(ids, budget)[0]
        for j in menu:
            c = self.costs[j]
            if c + AUDIT <= budget:
                children = [self.adaptive(cell, tuple(i for i in menu if i != j), budget-c)
                            for cell in self.split(ids, (j,))]
                cand = self.pay(add(children), ids, c)
                if rank(cand) > rank(best):
                    best = cand
        return best

    def fixed(self, menu, budget):
        best = self.terminal(self.ids, budget)[0]
        for k in range(1, len(menu)+1):
            for s in combinations(menu, k):
                c = sum(self.costs[i] for i in s)
                if c + AUDIT <= budget:
                    val = self.pay(add([self.terminal(cell, budget-c)[0]
                                        for cell in self.split(self.ids, s)]), self.ids, c)
                    if rank(val) > rank(best):
                        best = val
        return best

    @cache
    def greedy(self, ids, menu, budget):
        # One-step lookahead; never buy an observation with no immediate rank gain.
        best = self.terminal(ids, budget)[0]
        chosen = None
        for j in menu:
            c = self.costs[j]
            if c + AUDIT <= budget:
                cand = self.pay(add([self.terminal(cell, budget-c)[0]
                                     for cell in self.split(ids, (j,))]), ids, c)
                if rank(cand) > rank(best):
                    best, chosen = cand, j
        if chosen is None:
            return best
        c = self.costs[chosen]
        return self.pay(add([self.greedy(cell, tuple(j for j in menu if j != chosen), budget-c)
                             for cell in self.split(ids, (chosen,))]), ids, c)

    def certificate_ablation(self):
        # Both policies acquire all proxies + the source certificate at the same cost.
        # The erased policy drops only the source bit before terminal selection.
        n = self.world.n
        probes = tuple(range(n))
        vals = []
        for keep in (True, False):
            cells = self.split(self.ids, probes + ((n,) if keep else ()))
            vals.append(self.pay(add([self.terminal(cell, AUDIT)[0] for cell in cells]),
                                 self.ids, n+2))
        return tuple(vals)

    def run(self, budget):
        n = self.world.n
        menu = tuple(range(2*n+1))
        return dict(adaptive=self.adaptive(self.ids, menu, budget),
                    fixed=self.fixed(menu, budget),
                    greedy=self.greedy(self.ids, menu, budget),
                    no_source=self.adaptive(self.ids, tuple(i for i in menu if i != n), budget),
                    proxy_only=self.adaptive(self.ids, tuple(range(n)), budget),
                    target_only=self.adaptive(self.ids, tuple(range(n+1, 2*n+1)), budget),
                    no_evidence=self.terminal(self.ids, budget)[0])

    def normalized(self, v):
        return tuple(x/self.mass for x in v)


def explicit_release(gym, ids, s):
    # Independent enumeration of each possible audited item.
    if not s:
        return ZERO
    v = [F(0)]*4
    for i in ids:
        w, z, _ = gym.rows[i]
        for j in s:
            v[3] += F(w*AUDIT, len(s))
            if z[j]:
                good = sum(z[k] for k in s)
                bad = len(s)-good
                v[0] += F(w*good, len(s))
                v[1] += F(w*bad, len(s))
                v[2] += F(w*bool(bad), len(s))
    return tuple(v)


def enumerate_trees(gym, ids, menu, b):
    # Independent brute force, used only for small cases; enumerates distinct metric vectors.
    out = {ZERO}
    if b < AUDIT:
        return out
    n = gym.world.n
    for k in range(1,n+1):
        for s in combinations(range(n), k):
            out.add(explicit_release(gym, ids, s))
    for j in menu:
        c = gym.costs[j]
        if c+AUDIT <= b:
            children = []
            for obs in (0,1):
                cell = tuple(i for i in ids if gym.rows[i][2][j] == obs)
                if cell:
                    children.append(enumerate_trees(gym, cell, tuple(k for k in menu if k != j), b-c))
            for values in product(*children):
                out.add(gym.pay(add(values), ids, c))
    return out


def roots():
    # Distinct parameter tuples, deterministic split assignment. No learned policy fit.
    seen = set()
    for split, seed in (('dev', 611290), ('confirmation', 611291)):
        rng = Random(seed)
        worlds = []
        while len(worlds) < 12:
            w = World(tuple(rng.randint(1,3) for _ in range(3)), rng.randint(1,3),
                      tuple(rng.randint(0,1) for _ in range(3)))
            if w not in seen:
                seen.add(w)
                worlds.append(w)
        yield split, worlds


def encode(v):
    return dict(valid=str(v[0]), invalid=str(v[1]), bad_release=str(v[2]), spend=str(v[3]),
                utility=str(v[0]-PENALTY*v[1]))


def receipt():
    checks = 0
    for w in (World((1,3),1,(0,1)), World((2,2),2,(1,1)), World((3,1),3,(1,0))):
        gym = Gym(w)
        for k in range(3):
            for s in combinations(range(2),k):
                assert gym.release(gym.ids,s) == explicit_release(gym,gym.ids,s)
                checks += 1
        for b in (2,3,4,5):
            opt = gym.adaptive(gym.ids, tuple(range(5)), b)
            brute = max(enumerate_trees(gym,gym.ids,tuple(range(5)),b),key=rank)
            assert rank(opt) == rank(brute)
            checks += 1
    data = []
    summaries = {}
    for split, worlds in roots():
        agg = {}
        memory = []
        for w in worlds:
            gym = Gym(w)
            ab = gym.certificate_ablation()
            assert rank(ab[0]) >= rank(ab[1])
            checks += 1
            memory.append(tuple(gym.normalized(x) for x in ab))
            records = {}
            for b in (3,5,7):
                panel = gym.run(b)
                for name, value in panel.items():
                    assert rank(panel['adaptive']) >= rank(value)
                    assert 0 <= value[3] <= b*gym.mass and 0 <= value[2] <= gym.mass
                    checks += 2
                    agg.setdefault((b,name),[]).append(gym.normalized(value))
                assert rank(panel['no_source']) >= rank(panel['proxy_only'])
                checks += 1
                records[str(b)] = {k:encode(gym.normalized(v)) for k,v in panel.items()}
            data.append(dict(split=split,world=dict(truth=w.truth,source=w.source,noise=w.noise),
                             budgets=records, memory=dict(retained=encode(memory[-1][0]),erased=encode(memory[-1][1]))))
            # cache methods include self in keys; release all per-root caches explicitly.
            for method in (Gym.weight,Gym.split,Gym.release,Gym.terminal,Gym.adaptive,Gym.greedy):
                method.cache_clear()
        def avg(vs):
            return tuple(x/len(vs) for x in add(vs))
        summaries[split] = {str(b):{k:encode(avg(vs)) for (bb,k),vs in agg.items() if bb==b}
                            for b in (3,5,7)}
        summaries[split]['memory'] = dict(retained=encode(avg([x[0] for x in memory])),
                                          erased=encode(avg([x[1] for x in memory])),
                                          strict_utility_roots=sum(rank(a)[0]>rank(b)[0] for a,b in memory))
    return dict(evidence='finite synthetic research acquisition; exact frozen audit; no learned transfer',
                checks=checks, audit_cost=AUDIT, invalid_penalty=PENALTY,
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                summaries=summaries, rows=data)


if __name__ == '__main__':
    print(json.dumps(receipt(),indent=2,sort_keys=True))
