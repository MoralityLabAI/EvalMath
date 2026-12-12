"""Replay certificate and decision audits; root-level paired cost analysis."""
import argparse, hashlib, itertools, json, multiprocessing as mp
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import game_comp20 as m
import game_comp17 as g
import game_comp15 as oldg
import game_comp11 as prior
import verify_game_comp16 as audit
import verify_game_comp13 as oldaudit


def check(root):
    t,o,gold=root['table'],root['obs'],root['gold'];n=len(o);T,O=np.array(t),np.array(o)
    pairs=list(itertools.combinations(range(n),2));truth=audit.distinguish(t,o);counts=Counter();cache={}
    assert all(sorted(row)==list(range(n)) for row in t)
    assert truth=={(x,y) for x,y in pairs if gold[x]!=gold[y]}
    assert len(root['streams'])==m.REPS
    for rep,s in enumerate(root['streams']):
        assert s['rep']==rep and s['stream']==root['seed']*1000+rep+200
        assert set(s['runs'])==set(m.ARMS)
        for arm,v in s['runs'].items():
            p=v['partition'];trace=v['trace'];k=[[-1]*n for _ in t]
            assert len(trace)==v['queries']<=252
            assert truth=={(x,y) for x,y in pairs if p[x]!=p[y]}
            for a,x,y in trace:
                assert 0<=a<len(t) and 0<=x<n and k[a][x]==-1 and y not in k[a] and t[a][x]==y
                k[a][x]=y
            key=(tuple(p),tuple(map(tuple,k)))
            if key not in cache:
                q,qo=oldaudit.independent_forced(k,p,o);nc=len(qo);target=set(itertools.combinations(range(nc),2));d=audit.distinguish(q,qo)
                assert all(o[x]==qo[p[x]] for x in range(n))
                if d==target:method='forward'
                else:
                    inv=[[-1]*nc for _ in q]
                    for i,row in enumerate(q):
                        for x,y in enumerate(row):
                            if y>=0:inv[i][y]=x
                    d=audit.distinguish(q+inv,qo)
                    if d==target:method='inverse'
                    else:
                        ok,nodes=audit.no_coarsening(q,[p.count(i) for i in range(nc)],d);assert ok
                        counts['independent_nodes']+=nodes;method='coarsening'
                cache[key]=method
            counts[cache[key]]+=1;counts['certificates']+=1;counts['queries']+=len(trace)
            assert sum(e['nodes'] for e in v['events'])==v['nodes']
            degree=1;end=0
            for e in v['events']:
                at=e['at'];assert degree==e['degree'] and end<=at<=e['end']<=len(trace) and 0<=e['nodes']<=g.CAP
                oracle=oldg.oracle_from(T,trace[:at]);pred=prior.fit(oracle,degree)
                f=g.features(oracle,pred,O,degree);assert len(oracle.trace)==at and f==e['features']
                assert e['action']==m.choice(f,arm) and e['action'] in g.available(f)
                if e['action']=='quadratic':degree=2
                if e['action']=='prove':assert e['status'] in ('certified','refuted','unknown')
                else:assert e['nodes']==0
                end=e['end'];counts['events']+=1
    counts['unique_certificates']=len(cache);return dict(counts)


def analyze(roots):
    base='conservative';rows={};by_root=[]
    for r in roots:
        costs={a:dict(q=float(np.mean([s['runs'][a]['queries'] for s in r['streams']])),nodes=float(np.mean([s['runs'][a]['nodes'] for s in r['streams']])),cpu=float(np.mean([s['runs'][a]['seconds'] for s in r['streams']]))) for a in m.ARMS}
        for v in costs.values():v['cost']=v['q']+m.PRICE*v['nodes']
        by_root.append(dict(seed=r['seed'],family=r['family'],rank=r['rank'],arms=costs))
    rng=np.random.default_rng(72299)
    # Stratified root bootstrap: preserve nine independent roots per family; streams stay grouped.
    idx=np.array([rng.choice(np.flatnonzero([r['family']==f for r in roots]),size=(10000,9),replace=True) for f in m.FAMILIES]).transpose(1,0,2).reshape(10000,len(roots))
    for a in m.ARMS:
        d=np.array([r['arms'][base]['cost']-r['arms'][a]['cost'] for r in by_root]);bs=d[idx].mean(1)
        rows[a]={k:float(np.mean([r['arms'][a][k] for r in by_root])) for k in ('q','nodes','cpu','cost')}
        rows[a].update(mean_gain=float(d.mean()),root_wins=int((d>0).sum()),root_ties=int((d==0).sum()),root_losses=int((d<0).sum()),downside=float(np.maximum(-d,0).mean()),upside=float(np.maximum(d,0).mean()),bootstrap_95=[float(v) for v in np.quantile(bs,[.025,.975])],optional_proofs=sum(e['action']=='prove' and m.p.eligible(e['features']) for r in roots for s in r['streams'] for e in s['runs'][a]['events']),families={f:float(np.mean([r['arms'][a]['cost'] for r in by_root if r['family']==f])) for f in m.FAMILIES})
    return dict(policies=rows,by_root=by_root)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('base',type=Path);ap.add_argument('fresh',type=Path);ap.add_argument('directory',type=Path);ap.add_argument('--workers',type=int,default=4);a=ap.parse_args()
    r=json.loads((a.directory/'receipt.json').read_text());meta=m.fit(a.base,a.fresh);assert meta==r['fit'];assert r['source_sha256']==m.sha(m.__file__)
    roots=r['roots'];assert [(x['seed'],x['rank'],x['family']) for x in roots]==m.manifest()
    counts=Counter()
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=mp.get_context('fork')) as pool:
        for i,v in enumerate(pool.map(check,roots)):
            counts.update(v)
            if i%12==11:print('audited',i+1,dict(counts),flush=True)
    assert counts['certificates']==len(roots)*m.REPS*len(m.ARMS)
    result=dict(counts=dict(counts),**analyze(roots),sha256={p.name:m.sha(p) for p in (a.directory/'receipt.json',a.directory/'manifest.json',Path(m.__file__),Path(__file__))})
    (a.directory/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='by_root'},indent=2))


if __name__=='__main__':main()
