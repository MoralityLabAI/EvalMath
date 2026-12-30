"""Compute-bounded repair and propagated coarsening search (CPU only)."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import itertools
import json
from pathlib import Path
import random
import time
import numpy as np
import game_comp10 as base
import game_comp11 as prior
import game_comp12 as old
import game_comp13 as prev

POLICIES = ('fallback', 'affine', 'quadratic', 'adaptive', 'adaptive_bounded')
PER_CALL, TOTAL_NODES = 32, 256


def merge(p, x, y):
    a, b = p[x], p[y]
    ids = {}
    return tuple(ids.setdefault(a if c == b else c, len(ids)) for c in p)


def propagated(k, p, obs, cap=None):
    """Complete if uncapped; no certificate from an exhausted search."""
    p = np.asarray(p); obs = np.asarray(obs)
    q, bad = old.closure(np.asarray(k), p)
    if bad is not None:
        return dict(status='not_closed', nodes=0, method='closure', witness=bad)
    bs = old.blocks(p); n = len(bs); weights = list(map(len, bs))
    qo = obs[[b[0] for b in bs]]
    assert all(len(set(obs[b])) == 1 for b in bs)
    d = old.distinctions(q, qo)
    if d.sum() == n*(n-1):
        return dict(status='certified', nodes=0, method='forward')
    d = prev.reversible_distinctions(q, qo)
    if d.sum() == n*(n-1):
        return dict(status='certified', nodes=0, method='inverse')
    forbidden = [(i,j) for i,j in itertools.combinations(range(n),2) if d[i,j]]
    edges = [[(i,int(j)) for i,j in enumerate(row) if j>=0] for row in q]
    nodes = 0; exhausted = False; failed = set()

    def close(c):
        while True:
            if any(c[i] == c[j] for i,j in forbidden): return None
            change = None
            for row in edges:
                f, inv = {}, {}
                for i,j in row:
                    if c[i] in f and c[f[c[i]]] != c[j]:
                        change = (f[c[i]],j); break
                    if c[j] in inv and c[inv[c[j]]] != c[i]:
                        change = (inv[c[j]],i); break
                    f[c[i]], inv[c[j]] = j,i
                if change: break
            if change is None: return c
            c = merge(c,*change)

    def dfs(c):
        nonlocal nodes, exhausted
        if cap is not None and nodes >= cap:
            exhausted = True; return None
        nodes += 1
        c = close(c)
        if c is None or c in failed: return None
        sizes = [0]*(max(c)+1)
        for i,w in enumerate(weights): sizes[c[i]] += w
        smaller = None
        for row in edges:
            for i,j in row:
                if sizes[c[i]] != sizes[c[j]]:
                    smaller = c[i] if sizes[c[i]] < sizes[c[j]] else c[j]
                    break
            if smaller is not None: break
        if smaller is None:
            physical = [c[int(v)] for v in p]
            completion = prev.compatible_completion(k, physical)
            assert completion is not None
            return dict(partition=physical, completion=completion)
        i = c.index(smaller)
        for other in range(len(sizes)):
            if other == smaller: continue
            j = c.index(other)
            if any(d[x,y] for x in range(n) if c[x]==smaller for y in range(n) if c[y]==other): continue
            witness = dfs(merge(c,i,j))
            if witness is not None or exhausted: return witness
        failed.add(c)
        return None

    initial = tuple(range(n))
    for i,j in itertools.combinations(range(n),2):
        if d[i,j]: continue
        witness = dfs(merge(initial,i,j))
        if witness is not None:
            return dict(status='refuted', nodes=nodes, method='propagation', witness=witness)
        if exhausted: return dict(status='unknown', nodes=nodes, method='propagation')
    return dict(status='certified', nodes=nodes, method='propagation')


def run(t, obs, truth, policy, seed):
    start = time.perf_counter()
    if policy == 'fallback':
        result = old.run(t,obs,truth,'target',seed)
        return dict(result,nodes=0,seconds=time.perf_counter()-start,final_method='forward',degree=None)
    oracle = old.Oracle(t); rng = random.Random(seed)
    degree = 2 if policy == 'quadratic' else 1
    pred = prior.fit(oracle,degree); nodes = 0; calls = 0; unknown = 0; decisions = []; proposals=set()
    while True:
        k = old.infer(oracle.k)
        low = sum(k[a,x]>=0 and k[a,x]!=pred[a,x] for a in range(len(k)) for x in prior.supports(2))
        if policy.startswith('adaptive') and degree==1 and low>=1:
            before=len(oracle.trace); pred=prior.fit(oracle,2); degree=2
            decisions.append(dict(at=before,kind='escalate',contradictions=int(low),end=len(oracle.trace)))
            k=old.infer(oracle.k)
        candidate=prev.repair(pred,k); p=base.refine(candidate,obs); proposals.add(tuple(p))
        q,bad=old.closure(k,p); result=None
        if bad is None:
            if policy=='adaptive_bounded':
                result=propagated(k,p,obs,cap=min(PER_CALL,TOTAL_NODES-nodes))
                calls+=1; nodes+=result['nodes']; unknown+=result['status']=='unknown'
            else:
                ok,_,_=old.certificate(k,p,obs)
                result=dict(status='certified' if ok else 'unknown',method='forward',nodes=0)
            if result['status']=='certified':
                return dict(queries=len(oracle.trace),partition=p.tolist(),trace=oracle.trace,
                            nodes=nodes,calls=calls,unknown=unknown,degree=degree,decisions=decisions,
                            proposals=len(proposals),final_method=result['method'],seconds=time.perf_counter()-start)
            if result['status']=='refuted':
                w=np.asarray(result['witness']['completion']); opts=np.argwhere((w!=candidate)&(k<0))
                assert len(opts); a,x=rng.choice(opts.tolist())
            else: a,x=old.target(k,p,rng,None)
        else: a,x=old.target(k,p,rng,bad)
        before=len(oracle.trace); y=oracle.query(int(a),int(x)); assert len(oracle.trace)==before+1
        if bad is not None and sum(v['kind']=='closure_query' for v in decisions)<4:
            decisions.append(dict(at=before,kind='closure_query',partition=p.tolist(),witness=bad,query=[int(a),int(x)],response=int(y)))


def job(item):
    rank,j,family=item; seed=71400+rank*10+j
    t,o,g=prior.world(rank,seed,family)
    runs={policy:run(t,o,g,policy,seed+123) for policy in POLICIES}
    for r in runs.values():
        p=np.array(r['partition'])
        assert np.array_equal(p[:,None]==p[None,:],g[:,None]==g[None,:])
        assert old.lower_bound(g,len(t))<=r['queries']<=len(t)*(len(g)-1)
    print(rank,j,family,{k:(v['queries'],v['nodes']) for k,v in runs.items()},flush=True)
    return dict(rank=rank,seed=seed,split='dev' if j==0 else 'confirm',family=family,table=t.tolist(),obs=o.tolist(),gold=g.tolist(),runs=runs)


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--out',type=Path,required=True); ap.add_argument('--reps',type=int,default=2); ap.add_argument('--workers',type=int,default=3); a=ap.parse_args()
    jobs=[(r,j,f) for r in (2,3,5) for j in range(a.reps) for f in prior.FAMILIES]
    roots=[]; a.out.parent.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for root in pool.map(job,jobs):
            roots.append(root)
            a.out.write_text(json.dumps(dict(roots=roots,policies=POLICIES,node_cap=TOTAL_NODES,per_call=PER_CALL,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),separators=(',',':'))+'\n')


if __name__=='__main__': main()
