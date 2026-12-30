"""GAME-COMP-23: quotient-targeted experimental information value."""
import argparse, json, random, time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from pathlib import Path
import numpy as np
import game_comp21 as g

ARMS = ('target', 'witness', 'response', 'quotient')
FAMILIES = ('quadratic', 'sparse', 'opaque', 'cluster')
PRICE = Fraction(1,4)
REPS = 2
M = 16


def manifest():
    return [(6,4,(2,3,5)[j%3],72700+18*i+j,f)
            for i,f in enumerate(FAMILIES) for j in range(18)]


def canonical(p):
    ids = {}
    return tuple(ids.setdefault(int(v),len(ids)) for v in p)


def context(t,o,b,seed):
    """Screen on a fixed checkpoint schedule; stop at first bounded refutation."""
    orc=g.Oracle(t);rng=random.Random(seed);pred=g.fit_prior(orc,b)
    total=len(t)*(len(o)-1);checkpoints={int(total*v/8) for v in (2,4,6,7)}
    seen=set();special=False;nodes=0;attempts=[]
    while True:
        k,c,p,q,bad=g.state(orc,pred,o);at=len(orc.trace)
        if bad is None:
            qo=o[[v[0] for v in g.old.blocks(p)]]
            d=g.prev.reversible_distinctions(q,qo)
            if int(d.sum())==len(d)*(len(d)-1):
                return None,dict(trace=orc.trace,nodes=nodes,attempts=attempts,status='distinguished')
            active=(not special or at in checkpoints) and at not in seen;special=True
            if active:
                seen.add(at);s=g.Search(k,p,q,d);s.advance(g.CAP);nodes+=s.nodes
                attempts.append(dict(at=at,nodes=s.nodes,status=s.status))
                if s.status=='refuted':
                    ctx=dict(prefix=list(orc.trace),seen=sorted(seen),special=special,witness=s.witness.tolist())
                    return ctx,dict(trace=orc.trace,nodes=nodes,attempts=attempts,status='refuted')
                if s.status=='certified':return None,dict(trace=orc.trace,nodes=nodes,attempts=attempts,status='certified')
            a,x=g.old.target(k,p,rng,None)
        else:a,x=g.old.target(k,p,rng,bad)
        orc.query(int(a),int(x));assert len(orc.trace)==at+1


def reconstruct(t,o,b,ctx):
    orc=g.Oracle(t)
    for a,x,y in ctx['prefix']:assert orc.query(a,x)==y
    pred=g.fit_prior(orc,b);assert len(orc.trace)==len(ctx['prefix'])
    k,c,p,q,bad=g.state(orc,pred,o);assert bad is None
    return k,c,p,q


def sample_preserving(k,partition,rng):
    """Random compatible completion of a supplied feasible congruence."""
    p=canonical(partition);bs=[[x for x,v in enumerate(p) if v==i] for i in range(max(p)+1)]
    sizes=list(map(len,bs));result=[]
    for row in k:
        row=list(map(int,row));f={};inv={}
        for x,y in enumerate(row):
            if y<0:continue
            i,j=p[x],p[y]
            assert sizes[i]==sizes[j] and f.get(i,j)==j and inv.get(j,i)==i
            f[i]=j;inv[j]=i
        for size in sorted(set(sizes)):
            src=[i for i,s in enumerate(sizes) if s==size and i not in f]
            dst=[i for i,s in enumerate(sizes) if s==size and i not in inv]
            assert len(src)==len(dst);rng.shuffle(dst);f.update(zip(src,dst))
        for i,xs in enumerate(bs):
            used={row[x] for x in xs if row[x]>=0}
            ys=[y for y in bs[f[i]] if y not in used];rng.shuffle(ys)
            for x in xs:
                if row[x]<0:row[x]=ys.pop()
            assert not ys
        assert sorted(row)==list(range(len(p)));result.append(row)
    return np.array(result)


def ensemble(k,c,w,o,seed):
    """Fixed 16 completions: anchors, conditional draws, unrestricted draws."""
    rng=random.Random(seed);pc=g.refine(c,o);pw=g.refine(w,o)
    assert len(set(pw))<len(set(pc))
    tables=[c,w]
    for p in (pc,pw):
        tables.extend(sample_preserving(k,p,rng) for _ in range(4))
    tables.extend(sample_preserving(k,np.arange(len(o)),rng) for _ in range(6))
    assert len(tables)==M
    labels=[];ids={}
    for t in tables:
        assert np.all(t[k>=0]==k[k>=0]) and all(len(set(row))==len(o) for row in t)
        labels.append(ids.setdefault(canonical(g.refine(t,o)),len(ids)))
    return np.array(tables),labels


def scores(values,labels):
    """Exact empirical Gini information gain about partition, and response Gini."""
    m=len(labels);by={}
    for y,h in zip(values,labels):by.setdefault(int(y),Counter())[h]+=1
    prior=sum(v*v for v in Counter(labels).values())
    post=sum((Fraction(sum(v*v for v in hist.values()),sum(hist.values())) for hist in by.values()),Fraction(0))
    quotient=post/m-Fraction(prior,m*m)
    response=1-Fraction(sum(sum(hist.values())**2 for hist in by.values()),m*m)
    assert 0<=quotient<=1 and 0<=response<=1
    return quotient,response


def select(k,tables,labels):
    cells=np.argwhere(k<0).tolist();scored=[]
    for a,x in cells:
        q,r=scores(tables[:,a,x],labels);scored.append((q,r,a,x))
    q=max(scored,key=lambda s:(s[0],s[1],-s[2],-s[3]))
    r=max(scored,key=lambda s:(s[1],s[0],-s[2],-s[3]))
    return {'quotient':list(q[2:]),'response':list(r[2:])},scored


def job(item):
    b,a,r,seed,f=item;t,o,truth=g.world(*item)
    ctx,screen=context(t,o,b,seed+123)
    result=dict(job=item,table=t.tolist(),obs=o.tolist(),gold=truth.tolist(),screen=screen,context=ctx,streams=[])
    if ctx is None:return result
    k,c,p,q=reconstruct(t,o,b,ctx);w=np.array(ctx['witness']);opts=np.argwhere((w!=c)&(k<0)).tolist();assert opts
    for rep in range(REPS):
        s=seed*1000+rep
        begin=time.process_time();tables,labels=ensemble(k,c,w,o,s+300);chosen,scored=select(k,tables,labels);ensemble_cpu=time.process_time()-begin
        begin=time.process_time();target=list(map(int,g.old.target(k,p,random.Random(s+400),None)));target_cpu=time.process_time()-begin
        begin=time.process_time();witness=random.Random(s+400).choice(opts);witness_cpu=time.process_time()-begin
        chosen.update(target=target,witness=witness)
        scoremap={(a,x):(q,r) for q,r,a,x in scored}
        runs={}
        for arm,cell in chosen.items():
            a,x=cell;assert k[a,x]<0
            nextctx=dict(ctx,prefix=ctx['prefix']+[(int(a),int(x),int(t[a,x]))])
            run,_=g.run(t,o,b,s+500,'structural',nextctx)
            assert canonical(run['partition'])==canonical(truth)
            run['first_cell']=cell;run['quotient_score']=str(scoremap[tuple(cell)][0]);run['response_score']=str(scoremap[tuple(cell)][1]);runs[arm]=run
        result['streams'].append(dict(rep=rep,tables=tables.tolist(),labels=labels,distinct_partitions=len(set(labels)),distinct_tables=len(set(tuple(x.ravel()) for x in tables)),scored_cells=len(scored),ensemble_cpu=ensemble_cpu,target_cpu=target_cpu,witness_cpu=witness_cpu,runs=runs))
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=4);p.add_argument('--batch',type=int,default=72);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    file=a.out/'receipt.json';jobs=manifest();roots=json.loads(file.read_text()) if file.exists() else []
    assert [tuple(r['job']) for r in roots]==jobs[:len(roots)]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for root in pool.map(job,jobs[len(roots):len(roots)+a.batch]):
            roots.append(root);tmp=file.with_suffix('.tmp');tmp.write_text(json.dumps(roots,separators=(',',':'))+'\n');tmp.replace(file)
            print(len(roots),root['job'],root['screen']['status'],[(s['distinct_partitions'],{k:(v['queries'],v['nodes']) for k,v in s['runs'].items()}) for s in root['streams']],flush=True)

if __name__=='__main__':main()
