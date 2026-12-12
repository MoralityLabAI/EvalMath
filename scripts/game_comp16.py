"""Frozen GAME-COMP-15 policy on full sequential discovery episodes."""
import argparse, hashlib, json, random, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import game_comp10 as base
import game_comp11 as prior
import game_comp12 as old
import game_comp14 as proof
import game_comp15 as g
import analyze_game_comp15 as policy
import verify_game_comp13 as audit

PRICE=.25
FAMILIES=prior.FAMILIES+('random_sparse','cubic')
ARMS=('finish','query','adaptive','proof_if_closed','learned_once','learned_seq')
MODELS=KEYS=None


def world(rank,seed,family):
    if family in prior.FAMILIES: return prior.world(rank,seed,family)
    t,o,_=prior.world(rank,seed,'linear');rng=random.Random(seed+16001);a=rng.randrange(len(t))
    if family=='random_sparse':
        xs=rng.sample(range(len(o)),4)
        for x,y in zip(xs[::2],xs[1::2]):t[a,x],t[a,y]=t[a,y],t[a,x]
    else:
        i,j,k,l=rng.sample(range(6),4)
        perm=[x^((1<<i) if all(x>>v&1 for v in (j,k,l)) else 0) for x in range(64)]
        t[a]=t[a,perm]
    assert all(len(set(row))==len(o) for row in t)
    return t,o,base.refine(t,o)


def select(f,arm):
    available=['query','quadratic','finish']+(['prove'] if f['closed'] else [])
    choice={'features':f,'runs':{a:None for a in available}}
    return policy.pick(choice,MODELS,KEYS,PRICE,'learned' if arm.startswith('learned') else arm)


def run(t,o,arm,seed):
    start=time.process_time();rng=random.Random(seed);oracle=old.Oracle(t)
    nodes=0;events=[];degree=1;special=False;method='forward'
    if arm=='finish':p=base.refine(old.finish(oracle),o)
    else:
        pred=prior.fit(oracle,1)
        while True:
            k,c,p,q,bad=g.state(oracle,pred,o)
            if g.forward(q,p,o,bad):break
            n=len(oracle.trace);first_closed=bad is None and not special;special=special or first_closed
            active=degree==1 and (n in g.CHECKPOINTS or first_closed)
            active &= arm!='query' and (arm!='learned_once' or not events)
            if not active:
                g.charged(oracle,*old.target(k,p,rng,bad));continue
            f=g.features(oracle,pred,o);action=select(f,arm)
            event=dict(at=n,features=f,action=action,nodes=0);events.append(event)
            if action=='finish':
                p=base.refine(old.finish(oracle),o);event['end']=len(oracle.trace);break
            if action=='quadratic':
                pred=prior.fit(oracle,2);degree=2;event['end']=len(oracle.trace);continue
            if action=='prove':
                res=proof.propagated(k,p,o,cap=g.CAP);nodes+=res['nodes'];event.update(nodes=res['nodes'],status=res['status'])
                if res['status']=='certified':
                    method=res['method'];event['end']=len(oracle.trace);break
                if res['status']=='refuted':
                    opts=np.argwhere((np.asarray(res['witness']['completion'])!=c)&(k<0));assert len(opts)
                    g.charged(oracle,*rng.choice(opts.tolist()))
                else:g.charged(oracle,*old.target(k,p,rng,None))
            else:g.charged(oracle,*old.target(k,p,rng,bad))
            event['end']=len(oracle.trace)
    return dict(partition=p.tolist(),trace=oracle.trace,queries=len(oracle.trace),nodes=nodes,method=method,events=events,seconds=time.process_time()-start)


def job(item):
    rank,j,family=item;seed=71600+rank*10+j
    t,o,p=world(rank,seed,family);runs={a:run(t,o,a,seed+123) for a in ARMS}
    for r in runs.values():
        q=np.array(r['partition']);assert np.array_equal(q[:,None]==q[None,:],p[:,None]==p[None,:]);assert r['queries']<=252 and r['nodes']<=256
    return dict(rank=rank,seed=seed,family=family,table=t.tolist(),obs=o.tolist(),gold=p.tolist(),runs=runs)


def main():
    global MODELS,KEYS
    ap=argparse.ArgumentParser();ap.add_argument('training',type=Path);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--workers',type=int,default=3);a=ap.parse_args()
    training=json.loads(a.training.read_text());dev=policy.samples(training,'dev');KEYS=list(dev[0][1]['features']);MODELS=policy.fit(dev,KEYS)
    jobs=[(r,j,f) for r in (2,3,5) for j in range(2) for f in FAMILIES];roots=[]
    import multiprocessing as mp
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=mp.get_context('fork')) as pool:
        for root in pool.map(job,jobs):
            roots.append(root);print(root['seed'],root['family'],{k:v['queries'] for k,v in root['runs'].items()},flush=True)
    result=dict(roots=roots,price=PRICE,training_cases=len(dev),training_sha256=hashlib.sha256(a.training.read_bytes()).hexdigest(),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    a.out.write_text(json.dumps(result,separators=(',',':'))+'\n')
    result['audit']=audit.verify(a.out);a.out.write_text(json.dumps(result,separators=(',',':'))+'\n');print(result['audit'],flush=True)


if __name__=='__main__':main()
