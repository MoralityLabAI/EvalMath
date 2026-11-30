"""Crossed size/action proof gates and paired post-refutation query test."""
import argparse, json, hashlib, random, time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import game_comp21 as g

ARMS=('query','absolute','density','weighted','absolute_target')
FAMILIES=('quadratic','sparse','opaque')
PRICE=.25
DENSITY=32/496


def gate(arm,p,d):
    u=int(np.triu(~d,1).sum());m=len(d);sizes=np.bincount(p)
    if arm=='query':return False
    if arm in ('absolute','absolute_target'):return 0<u<=g.CAP
    if arm=='density':return u>0 and u<=DENSITY*(m*(m-1)//2)
    weights=sizes[:,None]*sizes[None,:]
    mass=int(np.triu(weights,1).sum());unresolved=int((weights*np.triu(~d,1)).sum())
    if arm=='weighted':return u>0 and unresolved<=DENSITY*mass
    raise ValueError(arm)


def simulate(t,o,b,seed,arm,context=None,first=None):
    start=time.process_time();rng=random.Random(seed);orc=g.Oracle(t);nodes=0;events=[];seen=set();special=False;refutation=None
    if context:
        for a,x,y in context['prefix']:assert orc.query(a,x)==y
        seen=set(context['seen']);special=context['special']
    pred=g.fit_prior(orc,b);total=len(t)*(len(o)-1);checkpoints={int(total*v/8) for v in (2,4,6,7)}
    while True:
        k,c,p,q,bad=g.state(orc,pred,o);method='forward';at=len(orc.trace)
        if bad is None:
            qo=o[[v[0] for v in g.old.blocks(p)]];fd=g.old.distinctions(q,qo)
            if int(fd.sum())==len(qo)*(len(qo)-1):break
            d=g.prev.reversible_distinctions(q,qo)
            if int(d.sum())==len(qo)*(len(qo)-1):method='inverse';break
            if first is not None:
                s=g.Search(k,p,q,d);s.advance(g.CAP);assert s.status=='refuted'
                assert np.array_equal(s.witness,np.array(context['witness']))
                opts=np.argwhere((s.witness!=c)&(k<0));assert len(opts)
                a,x=rng.choice(opts.tolist()) if first=='witness' else g.old.target(k,p,rng,None)
                first=None
            else:
                active=(not special or at in checkpoints) and at not in seen;special=True
                if active:
                    seen.add(at);f=g.features(k,p,q,d,pred,b);s=g.Search(k,p,q,d)
                    attempted=gate(arm,p,d)
                    if attempted:s.advance(g.CAP)
                    nodes+=s.nodes;events.append(dict(at=at,features=f,nodes=s.nodes,status=s.status,attempted=attempted))
                    if s.status=='certified':method='coarsening';break
                    if s.status=='refuted':
                        if refutation is None:refutation=dict(prefix=list(orc.trace),seen=sorted(seen),special=special,witness=s.witness.tolist(),nodes=s.nodes,features=f)
                        opts=np.argwhere((s.witness!=c)&(k<0));assert len(opts)
                        a,x=g.old.target(k,p,rng,None) if arm=='absolute_target' else rng.choice(opts.tolist())
                    else:a,x=g.old.target(k,p,rng,None)
                else:a,x=g.old.target(k,p,rng,None)
        else:a,x=g.old.target(k,p,rng,bad)
        before=len(orc.trace);orc.query(int(a),int(x));assert len(orc.trace)==before+1
    return dict(trace=orc.trace,partition=p.tolist(),queries=len(orc.trace),nodes=nodes,events=events,method=method,cpu=time.process_time()-start,refutation=refutation)


def manifest():
    return [(b,a,r,72600+12*(b-6)+6*(a-4)+2*i+j,f) for b in (6,7) for a in (4,5) for i,f in enumerate(FAMILIES) for j,r in enumerate((2,5))]


def job(item):
    b,a,r,seed,f=item;t,o,p=g.world(*item);runs={arm:simulate(t,o,b,seed+123,arm) for arm in ARMS}
    ref=next((runs[arm]['refutation'] for arm in ('absolute','density','weighted') if runs[arm]['refutation'] is not None),None)
    paired=[]
    if ref:
        for rep in range(2):
            paired.append({arm:simulate(t,o,b,seed*1000+rep,'absolute',ref,arm) for arm in ('witness','target')})
    for v in list(runs.values())+[v for d in paired for v in d.values()]:
        assert np.array_equal(np.equal.outer(v['partition'],v['partition']),np.equal.outer(p,p))
    return dict(job=item,table=t.tolist(),obs=o.tolist(),gold=p.tolist(),runs=runs,refutation=ref,paired=paired)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--batch',type=int,default=8);ap.add_argument('--workers',type=int,default=4);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    file=a.out/'receipt.json';roots=json.loads(file.read_text()) if file.exists() else [];jobs=manifest();assert [tuple(r['job']) for r in roots]==jobs[:len(roots)]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for r in pool.map(job,jobs[len(roots):len(roots)+a.batch]):
            roots.append(r);tmp=file.with_suffix('.tmp');tmp.write_text(json.dumps(roots,separators=(',',':'))+'\n');tmp.replace(file)
            print(len(roots),r['job'],{k:(v['queries'],v['nodes']) for k,v in r['runs'].items()},'paired',len(r['paired']),flush=True)

if __name__=='__main__':main()
