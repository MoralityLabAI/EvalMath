"""Sequential research policy fitted on behavior trajectories; CPU only."""
import argparse, hashlib, json, multiprocessing as mp, random, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
import game_comp10 as base
import game_comp11 as prior
import game_comp12 as old
import game_comp14 as proof
import game_comp15 as g
import game_comp16 as previous

PRICE=.25; CAP=32; CHECKPOINTS=(64,128,192)
ORDER=('query','quadratic','prove','finish')
DEV=('linear','quadratic','opaque','sparse8','cubic','random_sparse')
CONF=('quadratic','opaque','sparse8','cubic','quartic','mixed_sparse')
ARMS=('finish','query','conservative','proof_if_closed','learned','gated')
MODELS=None; KEYS=None


def world(rank,seed,family):
    if family in previous.FAMILIES:return previous.world(rank,seed,family)
    t,o,_=prior.world(rank,seed,'linear'); rng=random.Random(seed+17001)
    if family=='quartic':
        i,*js=rng.sample(range(6),5); a=rng.randrange(4)
        t[a]=t[a,[x^((1<<i) if all(x>>j&1 for j in js) else 0) for x in range(64)]]
    elif family=='mixed_sparse':
        for a in rng.sample(range(4),2):
            xs=rng.sample(range(64),4)
            for x,y in zip(xs[::2],xs[1::2]):t[a,x],t[a,y]=t[a,y],t[a,x]
    else:raise ValueError(family)
    assert all(len(set(row))==64 for row in t)
    return t,o,base.refine(t,o)


def features(orc,pred,o,degree):return dict(g.features(orc,pred,o),degree=degree)
def available(f):return [a for a in ORDER if (a!='quadratic' or f['degree']==1) and (a!='prove' or f['closed'])]
def conservative(f):
    if f['closed'] and f['inverse_fraction']==1:return 'prove'
    if f['degree']==1 and f['low_contradictions'] and f['missing_quadratic']<=24:return 'quadratic'
    return 'query'


def choice(f,policy):
    if policy=='query':return 'query'
    if policy=='early_quadratic':return 'quadratic' if f['degree']==1 else 'query'
    if policy=='conservative':return conservative(f)
    if policy=='proof_if_closed':return 'prove' if f['closed'] else conservative(f)
    if policy in ('learned','gated'):
        remain=252-f['queries']; scores={'finish':remain}; preds={}; x=np.array([[f[k] for k in KEYS]])
        for a in available(f):
            if a=='finish':continue
            vals=np.array([tree.predict(x)[0] for tree in MODELS[a].estimators_])
            costs=remain-np.clip(vals[:,0],0,remain)+PRICE*np.clip(vals[:,1],0,160)
            preds[a]=costs; scores[a]=float(costs.mean())
        a=min(scores,key=lambda a:(scores[a],ORDER.index(a)))
        if policy=='gated' and a!=conservative(f):
            baseline=conservative(f); margin=scores[baseline]-scores[a]
            sd=float(np.std(preds[a])) if a in preds else 0.
            if margin<=max(.5,sd):return baseline
        return a
    raise ValueError(policy)


def run(t,o,policy,seed,context=None,forced=None,collect=False):
    start=time.process_time(); rng=random.Random(seed); events=[]; cases=[]; nodes=0; method='forward'
    if context is None:
        orc=old.Oracle(t);degree=1;pred=prior.fit(orc,1); seen=set(); special=set()
    else:
        orc=g.oracle_from(t,context['prefix']);degree=context['features']['degree'];pred=prior.fit(orc,degree)
        assert len(orc.trace)==len(context['prefix']);seen={tuple(v) for v in context['seen']};special=set(context['special'])
    if policy=='finish' and forced is None:p=base.refine(old.finish(orc),o)
    else:
        while True:
            k,c,p,q,bad=g.state(orc,pred,o)
            if g.forward(q,p,o,bad):break
            n=len(orc.trace); first_closed=bad is None and degree not in special
            if first_closed:special.add(degree)
            active=((n in CHECKPOINTS or first_closed) and (n,degree) not in seen) or forced is not None
            if not active:g.charged(orc,*old.target(k,p,rng,bad));continue
            seen.add((n,degree)); f=features(orc,pred,o,degree)
            if collect:cases.append(dict(prefix=list(orc.trace),features=f,seen=sorted(seen),special=sorted(special)))
            a=forced if forced is not None else choice(f,policy);forced=None
            assert a in available(f)
            e=dict(at=n,degree=degree,features=f,action=a,nodes=0);events.append(e)
            if a=='finish':p=base.refine(old.finish(orc),o);e['end']=len(orc.trace);break
            if a=='quadratic':pred=prior.fit(orc,2);degree=2;e['end']=len(orc.trace);continue
            if a=='prove':
                res=proof.propagated(k,p,o,cap=CAP);nodes+=res['nodes'];e.update(nodes=res['nodes'],status=res['status'])
                if res['status']=='certified':method=res['method'];e['end']=len(orc.trace);break
                if res['status']=='refuted':
                    opts=np.argwhere((np.asarray(res['witness']['completion'])!=c)&(k<0));assert len(opts)
                    g.charged(orc,*rng.choice(opts.tolist()))
                else:g.charged(orc,*old.target(k,p,rng,None))
            else:g.charged(orc,*old.target(k,p,rng,bad))
            e['end']=len(orc.trace)
    return dict(partition=p.tolist(),trace=orc.trace,queries=len(orc.trace),nodes=nodes,method=method,events=events,seconds=time.process_time()-start),cases


def dev_job(item):
    rank,j,family=item;seed=71700+rank*10+j;t,o,p=world(rank,seed,family);cases=[];seen=set()
    for behavior in ('query','early_quadratic','proof_if_closed'):
        _,cs=run(t,o,behavior,seed+123,collect=True)
        for c in cs:
            key=base.digest([c['prefix'],c['features']['degree'],c['seen'],c['special']]);
            if key in seen:continue
            seen.add(key);c['behavior']=behavior;c['runs']={}
            for a in available(c['features']):
                v,_=run(t,o,'conservative',seed*1000+len(c['prefix'])*2,context=c,forced=a)
                assert v['trace'][:len(c['prefix'])]==c['prefix']
                assert np.array_equal(np.equal.outer(v['partition'],v['partition']),np.equal.outer(p,p))
                c['runs'][a]=v
            cases.append(c)
    print('dev',seed,family,len(cases),flush=True)
    return dict(rank=rank,seed=seed,family=family,table=t.tolist(),obs=o.tolist(),gold=p.tolist(),cases=cases)


def fit(roots):
    cases=[c for root in roots for c in root['cases']];keys=list(cases[0]['features']);models={}
    for a in ORDER[:-1]:
        data=[c for c in cases if a in c['runs']];X=[[c['features'][k] for k in keys] for c in data]
        y=[[252-c['runs'][a]['queries'],c['runs'][a]['nodes']] for c in data]
        model=ExtraTreesRegressor(n_estimators=24,max_depth=5,min_samples_leaf=4,random_state=71799,n_jobs=1)
        model.fit(X,y);models[a]=model
    return models,keys


def confirm_job(item):
    rank,j,family=item;seed=71700+rank*10+j;t,o,p=world(rank,seed,family)
    runs={a:run(t,o,a,seed+123)[0] for a in ARMS}
    for v in runs.values():assert np.array_equal(np.equal.outer(v['partition'],v['partition']),np.equal.outer(p,p))
    print('confirm',seed,family,{a:v['queries'] for a,v in runs.items()},flush=True)
    return dict(rank=rank,seed=seed,family=family,table=t.tolist(),obs=o.tolist(),gold=p.tolist(),runs=runs)


def main():
    global MODELS,KEYS
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=4);p.add_argument('--seeds',type=int,default=1);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    devjobs=[(r,j,f) for r in (2,3,5) for j in range(a.seeds) for f in DEV]
    confjobs=[(r,j,f) for r in (2,3,5) for j in range(2,2+a.seeds) for f in CONF]
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=mp.get_context('fork')) as pool:
        roots=list(pool.map(dev_job,devjobs))
    (a.out/'dev.json').write_text(json.dumps({'roots':roots},separators=(',',':'))+'\n')
    MODELS,KEYS=fit(roots);print('fit',sum(len(r['cases']) for r in roots),flush=True)
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=mp.get_context('fork')) as pool:
        results=list(pool.map(confirm_job,confjobs))
    (a.out/'confirm.json').write_text(json.dumps({'roots':results,'price':PRICE,'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},separators=(',',':'))+'\n')

if __name__=='__main__':main()
