"""GAME-COMP-24: quotient-space sampling and worst-case certificate progress."""
import argparse, hashlib, itertools, json, random, time
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from pathlib import Path
import numpy as np
import game_comp23 as prev
import game_comp21 as g

ARMS=('target','witness','physical','direct','minimax')
FAMILIES=('quadratic','sparse','opaque','cluster')
REPS=2; M=16; CAP=64; SHORTLIST=6

def manifest():
    return [(6,4,(2,3,5)[j%3],72800+12*i+j,f) for i,f in enumerate(FAMILIES) for j in range(12)]

def canon(p):
    ids={};return tuple(ids.setdefault(int(v),len(ids)) for v in p)

def complete(q,weights,p,rng):
    """Complete partial quotient permutations while preserving a coarsening."""
    m=len(p);bs=[[i for i in range(m) if p[i]==j] for j in range(max(p)+1)]
    sizes=[sum(weights[i] for i in xs) for xs in bs];out=[]
    for row0 in q:
        row=list(map(int,row0));f={};inv={}
        for x,y in enumerate(row):
            if y<0:continue
            i,j=p[x],p[y]
            if sizes[i]!=sizes[j] or f.get(i,j)!=j or inv.get(j,i)!=i:return None
            f[i]=j;inv[j]=i
        for s in sorted(set(sizes)):
            src=[i for i,w in enumerate(sizes) if w==s and i not in f];dst=[i for i,w in enumerate(sizes) if w==s and i not in inv]
            assert len(src)==len(dst);rng.shuffle(dst);f.update(zip(src,dst))
        for i,xs in enumerate(bs):
            missing=[x for x in xs if row[x]<0];used={row[x] for x in xs if row[x]>=0};ys=[y for y in bs[f[i]] if y not in used]
            assert len(missing)==len(ys) and all(weights[x]==1 for x in missing+ys)
            rng.shuffle(ys)
            for x,y in zip(missing,ys):row[x]=y
        assert sorted(row)==list(range(m));out.append(row)
    return np.array(out)

def merge(p,i,j):return canon([p[i] if v==p[j] else v for v in p])

def hypotheses(q,weights,d,witness,seed):
    """Bounded breadth-first search for diverse feasible coarsenings."""
    rng=random.Random(seed);m=len(weights);identity=tuple(range(m));found=[identity,witness];seen=set();nodes=0
    forbidden=list(zip(*np.where(np.triu(d,1))));edges=[[(i,int(y)) for i,y in enumerate(row) if y>=0] for row in q]
    seeds=[merge(identity,i,j) for i,j in itertools.combinations(range(m),2) if not d[i,j]];rng.shuffle(seeds);front=deque(seeds)
    while front and nodes<CAP and len(found)<8:
        p=front.popleft();nodes+=1
        while True:
            if any(p[i]==p[j] for i,j in forbidden):p=None;break
            change=None
            for row in edges:
                f={};inv={}
                for i,j in row:
                    if p[i] in f and p[f[p[i]]]!=p[j]:change=(f[p[i]],j);break
                    if p[j] in inv and p[inv[p[j]]]!=p[i]:change=(inv[p[j]],i);break
                    f[p[i]]=j;inv[p[j]]=i
                if change:break
            if change is None:break
            p=merge(p,*change)
        if p is None or p in seen:continue
        seen.add(p);sizes=[sum(w for i,w in enumerate(weights) if p[i]==j) for j in range(max(p)+1)];small=None
        for row in edges:
            for i,j in row:
                if sizes[p[i]]!=sizes[p[j]]:small=p[i] if sizes[p[i]]<sizes[p[j]] else p[j];break
            if small is not None:break
        if small is None:
            assert complete(q,weights,p,rng) is not None
            if p not in found:found.append(p)
        children=[]
        for i,j in itertools.combinations(range(len(sizes)),2):
            if small is not None and small not in (i,j):continue
            if any({p[x],p[y]}=={i,j} for x,y in forbidden):continue
            children.append(merge(p,p.index(i),p.index(j)))
        rng.shuffle(children);front.extend(children)
    return found,nodes

def informative(k,p,q):
    reps=[list(p).index(i) for i in range(len(q[0]))];weights=np.bincount(p);cells=[]
    for a,row in enumerate(q):
        free=sorted(set(range(len(row)))-set(row))
        for i in np.flatnonzero(row<0):
            assert weights[i]==1 and all(weights[y]==1 for y in free) and k[a,reps[i]]<0
            cells.append((a,reps[i],int(i),free))
    return cells

def draw(q,weights,groups,qo,seed):
    rng=random.Random(seed);tables=[];labels=[];ids={}
    # Balanced over feasible proposals; actual minimal quotients are recomputed.
    order=list(range(len(groups)));rng.shuffle(order)
    for i in range(M):
        t=complete(q,weights,groups[order[i%len(order)]],rng);assert t is not None
        tables.append(t);labels.append(ids.setdefault(canon(g.refine(t,qo)),len(ids)))
    return np.array(tables),labels

def direct_select(cells,tables,labels):
    scored=[]
    for a,x,i,free in cells:
        score=prev.scores(tables[:,a,i],labels);scored.append((*score,a,x))
    return list(max(scored,key=lambda v:(v[0],v[1],-v[2],-v[3]))[2:])

def minimax(q,qo,d,cells):
    """Worst-case exact forced-witness progress on a fixed six-cell shortlist."""
    degree=(~d).sum(1)-1;order=sorted(cells,key=lambda z:(-int(degree[z[2]]),len(z[3]),z[0],z[1]))[:SHORTLIST];rows=[];m=len(d);u=int(np.triu(~d,1).sum())
    for a,x,i,free in order:
        gains=[]
        for y in free:
            qq=q.copy();qq[a,i]=y;left=np.flatnonzero(qq[a]<0)
            if len(left)==1:qq[a,left[0]]=next(iter(set(range(m))-set(qq[a])))
            dd=g.prev.reversible_distinctions(qq,qo);gains.append(u-int(np.triu(~dd,1).sum()))
        assert min(gains)>=0
        rows.append(dict(cell=[a,x],worst=min(gains),mean=str(Fraction(sum(gains),len(gains))),responses=len(gains)))
    best=max(rows,key=lambda r:(r['worst'],Fraction(r['mean']),-r['cell'][0],-r['cell'][1]))
    return best['cell'],rows

def physical_score(cell,k,p,tables,labels):
    a,x=cell;return str(prev.scores(tables[:,a,x],labels)[0])

def direct_score(cell,p,tables,labels):
    a,x=cell;return str(prev.scores(tables[:,a,p[x]],labels)[0])

def job(item):
    b,na,r,seed,f=item;t,o,truth=g.world(*item);ctx,screen=prev.context(t,o,b,seed+123)
    result=dict(job=item,table=t.tolist(),obs=o.tolist(),gold=truth.tolist(),screen=screen,context=ctx,streams=[])
    if ctx is None:return result
    k,c,p,q=prev.reconstruct(t,o,b,ctx);p=list(map(int,p));reps=[p.index(i) for i in range(len(q[0]))];weights=np.bincount(p).tolist();qo=o[reps];d=g.prev.reversible_distinctions(q,qo);cells=informative(k,p,q);assert cells
    w=np.array(ctx['witness']);wp=g.refine(w,o);wgroup=canon([wp[x] for x in reps]);assert all(wp[x]==wp[reps[p[x]]] for x in range(len(p)))
    opts=np.argwhere((w!=c)&(k<0)).tolist();assert opts
    for rep in range(REPS):
        s=seed*1000+rep;times={};start=time.process_time();groups,nodes=hypotheses(q,weights,d,wgroup,s+10);fit,fl=draw(q,weights,groups,qo,s+11);dc=direct_select(cells,fit,fl);times['direct']=time.process_time()-start
        # Independent draws are evaluation only; do not charge them to selection.
        check,cl=draw(q,weights,groups,qo,s+12)
        start=time.process_time();pt,pl=prev.ensemble(k,c,w,o,s+13);pc,_=prev.select(k,pt,pl);times['physical']=time.process_time()-start
        ph,hl=prev.ensemble(k,c,w,o,s+14)
        start=time.process_time();mc,ms=minimax(q,qo,d,cells);times['minimax']=time.process_time()-start
        start=time.process_time();tc=list(map(int,g.old.target(k,np.array(p),random.Random(s+15),None)));times['target']=time.process_time()-start
        start=time.process_time();wc=random.Random(s+15).choice(opts);times['witness']=time.process_time()-start
        chosen=dict(target=tc,witness=wc,physical=pc['quotient'],direct=dc,minimax=mc);runs={}
        for arm,cell in chosen.items():
            a,x=cell;assert k[a,x]<0
            nextctx=dict(ctx,prefix=ctx['prefix']+[(int(a),int(x),int(t[a,x]))]);run,_=g.run(t,o,b,s+20,'structural',nextctx)
            assert canon(run['partition'])==canon(truth)
            run.update(first_cell=cell,direct_fit=direct_score(cell,p,fit,fl),direct_hold=direct_score(cell,p,check,cl),physical_fit=physical_score(cell,k,p,pt,pl),physical_hold=physical_score(cell,k,p,ph,hl));runs[arm]=run
        result['streams'].append(dict(rep=rep,groups=groups,search_nodes=nodes,fit=fit.tolist(),fit_labels=fl,hold=check.tolist(),hold_labels=cl,physical=pt.tolist(),physical_labels=pl,physical_hold=ph.tolist(),physical_hold_labels=hl,minimax=ms,selection_cpu=times,runs=runs))
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--workers',type=int,default=4);ap.add_argument('--batch',type=int,default=48);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    file=a.out/'receipt.json';roots=json.loads(file.read_text()) if file.exists() else [];jobs=manifest();assert [tuple(r['job']) for r in roots]==jobs[:len(roots)]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for root in pool.map(job,jobs[len(roots):len(roots)+a.batch]):
            roots.append(root);tmp=file.with_suffix('.tmp');tmp.write_text(json.dumps(roots,separators=(',',':'))+'\n');tmp.replace(file);print(len(roots),root['job'],root['screen']['status'],flush=True)

if __name__=='__main__':main()
