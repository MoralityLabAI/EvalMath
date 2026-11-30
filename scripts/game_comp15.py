"""Matched research-decision rollouts from identical partial transcripts."""
import argparse, hashlib, json, random, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import game_comp10 as base
import game_comp11 as prior
import game_comp12 as old
import game_comp13 as repair
import game_comp14 as proof
ACTIONS=('query','quadratic','prove','finish')
CHECKPOINTS=(64,128,192)
CAP=64
REPS=2

def oracle_from(t,trace):
    oracle=old.Oracle(t)
    for a,x,y in trace: assert oracle.query(a,x)==y
    assert len(oracle.trace)==len(trace)
    return oracle

def state(oracle,pred,o):
    k=old.infer(oracle.k); c=repair.repair(pred,k); p=base.refine(c,o)
    q,bad=old.closure(k,p)
    return k,c,p,q,bad

def forward(q,p,o,bad):
    if bad is not None:return False
    qo=o[[b[0] for b in old.blocks(p)]]
    return bool(old.distinctions(q,qo).sum()==len(qo)*(len(qo)-1))

def features(oracle,pred,o):
    k,c,p,q,bad=state(oracle,pred,o)
    sizes=np.bincount(p); missing=(k<0).sum(axis=1); known=k>=0
    low=np.array([x.bit_count()<=2 for x in range(len(o))]); contrad=known&(k!=pred)
    n=len(sizes); qo=o[[b[0] for b in old.blocks(p)]]; total=n*(n-1)
    fd=old.distinctions(q,qo) if bad is None else np.zeros((n,n),bool)
    inv=repair.reversible_distinctions(q,qo) if bad is None else fd
    return dict(queries=len(oracle.trace),classes=n,largest=int(max(sizes)),singletons=int((sizes==1).sum()),unknown=int(missing.sum()),min_unknown=int(min(missing)),max_unknown=int(max(missing)),contradictions=int(contrad.sum()),low_contradictions=int(contrad[:,low].sum()),missing_quadratic=int((~known[:,low]).sum()),repair_cells=int((c!=pred).sum()),closed=int(bad is None),forced=int((q>=0).sum()) if bad is None else 0,forward_fraction=float(fd.sum()/max(1,total)),inverse_fraction=float(inv.sum()/max(1,total)))

def charged(oracle,a,x):
    before=len(oracle.trace);oracle.query(int(a),int(x));assert len(oracle.trace)==before+1

def branch(t,o,trace,action,seed):
    start=time.perf_counter(); oracle=oracle_from(t,trace); pred=prior.fit(oracle,1)
    assert len(oracle.trace)==len(trace)
    rng=random.Random(seed); nodes=0; proof_status=None; method='forward'; degree=1
    if action=='finish':
        k=old.finish(oracle);p=base.refine(k,o);assert old.certificate(k,p,o)[0]
    else:
        k,c,p,q,bad=state(oracle,pred,o)
        if action=='quadratic':
            pred=prior.fit(oracle,2);degree=2
        elif action=='prove':
            assert bad is None
            res=proof.propagated(k,p,o,cap=CAP);nodes=res['nodes'];proof_status=res['status']
            if res['status']=='certified':method=res['method']
            elif res['status']=='refuted':
                opts=np.argwhere((np.asarray(res['witness']['completion'])!=c)&(k<0));assert len(opts)
                charged(oracle,*rng.choice(opts.tolist()))
            else:charged(oracle,*old.target(k,p,rng,None))
        elif action=='query':charged(oracle,*old.target(k,p,rng,bad))
        else:raise ValueError(action)
        if proof_status!='certified':
            while True:
                k,c,p,q,bad=state(oracle,pred,o)
                if forward(q,p,o,bad):break
                charged(oracle,*old.target(k,p,rng,bad))
    return dict(action=action,seed=seed,queries=len(oracle.trace)-len(trace),nodes=nodes,seconds=time.perf_counter()-start,partition=p.tolist(),extension=oracle.trace[len(trace):],method=method,proof_status=proof_status,degree=degree)

def checkpoints(t,o,seed):
    oracle=old.Oracle(t);pred=prior.fit(oracle,1);rng=random.Random(seed);out=[];special=False
    while True:
        k,c,p,q,bad=state(oracle,pred,o)
        if forward(q,p,o,bad):break
        tags=[]
        if len(oracle.trace) in CHECKPOINTS:tags.append('fixed')
        if bad is None and not special:tags.append('first_closed');special=True
        if tags:out.append(dict(prefix=list(oracle.trace),features=features(oracle,pred,o),tags=tags))
        charged(oracle,*old.target(k,p,rng,bad))
    return out

def job(item):
    r,j,family=item;seed=71500+r*10+j;t,o,g=prior.world(r,seed,family)
    cases=checkpoints(t,o,seed+123)
    for case in cases:
        trace=case['prefix'];f=case['features'];available=['query','quadratic','finish']+(['prove'] if f['closed'] else [])
        case['runs']={a:[] for a in available}
        for rep in range(REPS):
            s=seed*10000+len(trace)*10+rep
            for a in available:
                run=branch(t,o,trace,a,s);p=np.asarray(run['partition']);assert np.array_equal(p[:,None]==p[None,:],g[:,None]==g[None,:]);assert len(trace)+run['queries']<=252
                case['runs'][a].append(run)
    print(r,j,family,len(cases),flush=True)
    return dict(rank=r,seed=seed,split='dev' if j<2 else 'confirm',family=family,table=t.tolist(),obs=o.tolist(),gold=g.tolist(),cases=cases)

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=4);p.add_argument('--seeds-per-rank',type=int,default=4);a=p.parse_args()
    jobs=[(r,j,f) for r in (2,3,5) for j in range(a.seeds_per_rank) for f in prior.FAMILIES];roots=[]
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for root in pool.map(job,jobs):
            roots.append(root);a.out.write_text(json.dumps(dict(roots=roots,cap=CAP,reps=REPS,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),separators=(',',':'))+'\n')
if __name__=='__main__':main()
