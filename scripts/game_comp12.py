"""GAME-COMP-12: exact quotient certificates for partial permutations."""
import argparse
import hashlib
import itertools
import json
import random
from pathlib import Path
import numpy as np
import game_comp11 as prior
import game_comp10 as base


def blocks(p):
    return [np.flatnonzero(p == c).tolist() for c in range(int(max(p)) + 1)]


def complete_row(row, fixed=()):
    result = list(map(int, row))
    for x, y in fixed:
        assert result[x] in (-1, y)
        result[x] = y
    used = [y for y in result if y >= 0]
    assert len(used) == len(set(used))
    free = iter(sorted(set(range(len(row))) - set(used)))
    return [next(free) if y < 0 else y for y in result]


def closure(k, p):
    """Return forced quotient transitions or a compatible violating completion."""
    bs = blocks(p)
    q = np.full((len(k), len(bs)), -1, dtype=int)
    for a, row in enumerate(k):
        free = sorted(set(range(len(p))) - set(row[row >= 0]))
        free_classes = {int(p[y]) for y in free}
        for c, members in enumerate(bs):
            known = [x for x in members if row[x] >= 0]
            unknown = [x for x in members if row[x] < 0]
            possible = {int(p[row[x]]) for x in known}
            if unknown:
                possible |= free_classes
            if len(possible) == 1:
                q[a, c] = next(iter(possible))
            if len(members) < 2 or len(possible) <= 1:
                continue
            for x, z in itertools.combinations(members, 2):
                ys = [int(row[x])] if row[x] >= 0 else free
                zs = [int(row[z])] if row[z] >= 0 else free
                for y, w in itertools.product(ys, zs):
                    if y != w and p[y] != p[w]:
                        out = complete_row(row, ((x, y), (z, w)))
                        return q, dict(action=a, pair=[x, z], completion=out,
                                       observed=bool(row[x] >= 0 and row[z] >= 0))
            raise AssertionError('missing counterexample')
    return q, None


def observed_conflict(k, p):
    for row in k:
        targets = {}
        for x in np.flatnonzero(row >= 0):
            c, t = int(p[x]), int(p[row[x]])
            if c in targets and targets[c] != t:
                return True
            targets[c] = t
    return False


def distinctions(q, obs):
    d = obs[:, None] != obs[None, :]
    while True:
        old = d.copy()
        for row in q:
            v = row >= 0; r = np.maximum(row, 0)
            d |= v[:, None] & v[None, :] & old[np.ix_(r, r)]
        if np.array_equal(d, old):
            return d


def certificate(k, p, obs):
    bs = blocks(p)
    if any(len({int(obs[x]) for x in block}) != 1 for block in bs):
        return False, None, None
    q, bad = closure(k, p)
    if bad is not None:
        return False, q, bad
    d = distinctions(q, obs[[b[0] for b in bs]])
    return bool(d.sum() == len(bs)*(len(bs)-1)), q, None


def infer(k):
    out = k.copy()
    for row in out:
        missing = np.flatnonzero(row < 0)
        if len(missing) == 1:
            row[missing[0]] = next(iter(set(range(len(row))) - set(row[row >= 0])))
    return out


class Oracle(base.Oracle):
    def query(self, a, x):
        row = self.k[a]
        if row[x] < 0 and int((row < 0).sum()) == 1:
            return next(iter(set(range(len(row))) - set(row[row >= 0])))
        return super().query(a, x)


def lower_bound(p, actions):
    sizes = [len(b) for b in blocks(p)]
    return actions * (len(p) - max(max(sizes), sum(s == 1 for s in sizes)))


def target(k, p, rng, bad):
    bs = blocks(p)
    if bad is not None:
        a = bad['action']; missing = set(np.flatnonzero(k[a] < 0).tolist())
        exempt = max([missing & set(b) for b in bs if len(b)>1] +
                     [missing & {b[0] for b in bs if len(b)==1}], key=len)
        choices = sorted(missing - exempt)
        if choices:
            return a, rng.choice(choices)
    a = min((a for a in range(len(k)) if np.any(k[a] < 0)),
            key=lambda a: int((k[a] < 0).sum()))
    return a, rng.choice(np.flatnonzero(k[a] < 0).tolist())


def finish(oracle):
    for a in range(len(oracle.k)):
        for x in np.flatnonzero(oracle.k[a] < 0)[:-1]:
            oracle.query(a, int(x))
    return infer(oracle.k)


def run(t, obs, truth, policy, seed):
    rng = random.Random(seed); oracle = Oracle(t); stages=[]
    degrees = ('gold',) if policy == 'gold_target' else (1, 2)
    for degree in degrees:
        p = truth.copy() if degree == 'gold' else base.refine(prior.fit(oracle, degree), obs)
        rec = dict(degree=degree, partition=p.tolist(), start=len(oracle.trace), status='')
        stages.append(rec)
        while True:
            k = infer(oracle.k)
            if observed_conflict(k, p):
                rec['status']='conflict'; break
            ok, _, bad = certificate(k, p, obs)
            if bad is not None and 'initial_counterexample' not in rec:
                rec['initial_counterexample'] = dict(at=len(oracle.trace), **bad)
            if ok:
                rec['status']='certified'; rec['end']=len(oracle.trace)
                return dict(policy=policy, queries=len(oracle.trace), partition=p.tolist(),
                            trace=oracle.trace, stages=stages, fallback=False)
            missing=np.argwhere(k<0)
            if not len(missing):
                rec['status']='nonminimal'; break
            if policy=='uniform':
                a,x=rng.choice(missing.tolist())
            else:
                a,x=target(k,p,rng,bad)
            oracle.query(int(a),int(x))
        rec['end']=len(oracle.trace)
    k=finish(oracle); p=base.refine(k,obs)
    assert certificate(k,p,obs)[0]
    return dict(policy=policy,queries=len(oracle.trace),partition=p.tolist(),trace=oracle.trace,stages=stages,fallback=True)


def campaign():
    roots=[]
    for rank in (2,3,5):
        for j in range(4):
            seed=71200+rank*10+j
            for family in prior.FAMILIES:
                t,o,p=prior.world(rank,seed,family)
                runs=[run(t,o,p,policy,seed+123) for policy in ('target','uniform','gold_target')]
                for r in runs:
                    q=np.array(r['partition']); assert np.array_equal(q[:,None]==q[None,:],p[:,None]==p[None,:])
                    assert lower_bound(p,len(t))<=r['queries']<=len(t)*(len(p)-1)
                roots.append(dict(rank=rank,seed=seed,family=family,table=t.tolist(),obs=o.tolist(),gold=p.tolist(),
                                  closure_lower_bound=lower_bound(p,len(t)),runs=runs))
            print(rank,seed,flush=True)
    return dict(roots=roots,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.write_text(json.dumps(campaign(),separators=(',',':'))+'\n')
