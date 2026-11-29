"""GAME-COMP-13: sparse repair and universal minimality."""
import argparse
import hashlib
import json
import random
from pathlib import Path
import numpy as np
import game_comp10 as base
import game_comp11 as prior
import game_comp12 as old


def compatible_completion(k, p):
    """Construct a partition-preserving permutation completion, if possible."""
    p = list(map(int, p))
    bs = [[x for x, c in enumerate(p) if c == i] for i in range(max(p)+1)]
    size = list(map(len, bs))
    result = []
    for row in k:
        row = list(map(int, row))
        f, inv = {}, {}
        for x, y in enumerate(row):
            if y < 0:
                continue
            c, d = p[x], p[y]
            if size[c] != size[d] or f.get(c, d) != d or inv.get(d, c) != c:
                return None
            f[c], inv[d] = d, c
        for c in range(len(bs)):
            if c not in f:
                d = next(d for d in range(len(bs)) if d not in inv and size[d] == size[c])
                f[c], inv[d] = d, c
        for c, xs in enumerate(bs):
            used = {row[x] for x in xs if row[x] >= 0}
            ys = iter(y for y in bs[f[c]] if y not in used)
            for x in xs:
                if row[x] < 0:
                    row[x] = next(ys)
        assert sorted(row) == list(range(len(p)))
        result.append(row)
    return result


def reversible_distinctions(q, obs):
    q = np.asarray(q, dtype=int)
    inv = np.full_like(q, -1)
    for a, row in enumerate(q):
        ix = np.flatnonzero(row >= 0)
        assert len(set(row[ix])) == len(ix)
        inv[a, row[ix]] = ix
    return old.distinctions(np.concatenate([q, inv]), np.asarray(obs))


def minimality(k, p, obs, cap=10000):
    """Complete with cap=None; bounded search returns unknown on exhaustion of cap."""
    q, bad = old.closure(np.asarray(k), np.asarray(p))
    if bad is not None:
        return dict(status='not_closed', witness=bad, nodes=0)
    bs = old.blocks(np.asarray(p))
    qo = np.asarray(obs)[[b[0] for b in bs]]
    assert all(len(set(np.asarray(obs)[b])) == 1 for b in bs)
    n = len(bs)
    d = old.distinctions(q, qo)
    if int(d.sum()) == n*(n-1):
        return dict(status='certified', method='forward', nodes=0)
    d = reversible_distinctions(q, qo)
    if int(d.sum()) == n*(n-1):
        return dict(status='certified', method='inverse', nodes=0)
    order = sorted(range(n), key=lambda i: (-int(d[i].sum()), i))
    groups = []
    nodes = 0
    unknown = False
    def dfs(i, merged):
        nonlocal nodes, unknown
        if cap is not None and nodes >= cap:
            unknown = True
            return None
        nodes += 1
        if i == n:
            if not merged:
                return None
            c = [0]*n
            for j, group in enumerate(groups):
                for v in group:
                    c[v] = j
            physical = [c[int(v)] for v in p]
            completion = compatible_completion(k, physical)
            if completion is not None:
                return dict(partition=physical, completion=completion)
            return None
        v = order[i]
        for group in groups:
            if not any(d[v, u] for u in group):
                group.append(v)
                result = dfs(i+1, True)
                group.pop()
                if result is not None or unknown:
                    return result
        groups.append([v])
        result = dfs(i+1, merged)
        groups.pop()
        return result
    witness = dfs(0, False)
    if witness is not None:
        return dict(status='refuted', method='coarsening', nodes=nodes, witness=witness)
    return dict(status='unknown' if unknown else 'certified', method='coarsening', nodes=nodes)


def repair(pred, k):
    """Maximize retained prior entries subject to known partial permutations."""
    out = []
    for guess, row in zip(pred, k):
        row = list(map(int, row))
        free = set(range(len(row))) - set(row)
        for x, y in enumerate(guess):
            if row[x] < 0 and int(y) in free:
                row[x] = int(y)
                free.remove(int(y))
        it = iter(sorted(free))
        row = [next(it) if v < 0 else v for v in row]
        assert sorted(row) == list(range(len(row)))
        out.append(row)
    return np.array(out)


def run_repair(t, obs, seed, enhanced):
    rng = random.Random(seed)
    oracle = old.Oracle(t)
    pred = prior.fit(oracle, 1)
    seen = set()
    methods = {}
    nodes = 0
    while True:
        k = old.infer(oracle.k)
        candidate = repair(pred, k)
        p = base.refine(candidate, obs)
        seen.add(tuple(p))
        q, bad = old.closure(k, p)
        if bad is None:
            if enhanced:
                result = minimality(k, p, obs, cap=1500)
            else:
                ok, _, _ = old.certificate(k, p, obs)
                result = dict(status='certified' if ok else 'unknown', method='forward', nodes=0)
            method = result['method'] + '/' + result['status']
            methods[method] = methods.get(method, 0)+1
            nodes += result['nodes']
            if result['status'] == 'certified':
                return dict(queries=len(oracle.trace), partition=p.tolist(), trace=oracle.trace,
                            methods=methods, nodes=nodes, partitions=len(seen),
                            final_method=result['method'])
            if result['status'] == 'refuted':
                witness = np.array(result['witness']['completion'])
                opts = np.argwhere((witness != candidate) & (k < 0))
                assert len(opts)
                a, x = rng.choice(opts.tolist())
            else:
                a, x = old.target(k, p, rng, None)
        else:
            a, x = old.target(k, p, rng, bad)
        oracle.query(int(a), int(x))


def campaign(reps):
    roots = []
    for r in (2,3,5):
        for j in range(reps):
            seed = 71300+r*10+j
            for family in prior.FAMILIES:
                t,o,g = prior.world(r,seed,family)
                runs = {'fallback': old.run(t,o,g,'target',seed+123),
                        'repair_forward': run_repair(t,o,seed+123,False),
                        'repair_exact': run_repair(t,o,seed+123,True)}
                for run in runs.values():
                    p = np.array(run['partition'])
                    assert np.array_equal(p[:,None]==p[None,:],g[:,None]==g[None,:])
                    assert old.lower_bound(g,len(t)) <= run['queries'] <= len(t)*(len(g)-1)
                roots.append(dict(rank=r,seed=seed,family=family,table=t.tolist(),obs=o.tolist(),gold=g.tolist(),runs=runs))
            print(r,seed,flush=True)
    return dict(roots=roots,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--reps',type=int,default=2);a=p.parse_args()
    a.out.write_text(json.dumps(campaign(a.reps),separators=(',',':'))+'\n')
