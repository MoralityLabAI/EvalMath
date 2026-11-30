"""Parameterized permutation worlds and residual proof scheduling."""
import argparse, hashlib, itertools, json, random, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
import game_comp12 as old
import game_comp13 as prev

PRICE=.25
CAP=32
PROBE=4
FAMILIES=('quadratic','sparse','opaque','cluster')
ARMS=('finish','query','structural','always','residual','probe')
MODELS={}


def world(b,a,r,seed,family):
    rng=random.Random(seed);n=1<<b;rows=[1<<i for i in range(b)]
    for _ in range(8*b):
        i,j=rng.sample(range(b),2);rows[i]^=rows[j]
    rng.shuffle(rows);enc=[sum(((v&x).bit_count()&1)<<i for i,v in enumerate(rows)) for x in range(n)]
    if family=='opaque':rng.shuffle(enc)
    inv=np.argsort(enc);mask=(1<<r)-1
    t=[]
    for z in range(a):
        i,j=rng.sample(range(r),2)
        if z==0:row=[(y&~mask)|((y>>1)&(mask>>1))|((y&1)<<(r-1)) for y in enc]
        elif z==a-1:row=[y^((y&1)<<r) for y in enc]
        else:row=[y^(((y>>j)&1)<<i) for y in enc]
        t.append(inv[row])
    t=np.array(t);o=np.array(enc)&1
    if family=='quadratic':
        i,j,k=rng.sample(range(b),3);z=rng.randrange(a);t[z]=t[z,[x^((1<<i) if x>>j&1 and x>>k&1 else 0) for x in range(n)]]
    if family in ('sparse','cluster'):
        z=rng.randrange(a);pool=list(range(n))
        if family=='cluster':
            fixed=rng.randrange(n)&~7;pool=list(range(fixed,fixed+8))
        xs=rng.sample(pool,4 if family=='sparse' else 8)
        for x,y in zip(xs[::2],xs[1::2]):t[z,x],t[z,y]=t[z,y],t[z,x]
    assert all(len(set(row))==n for row in t)
    return t,o,refine(t,o)


def refine(t,o):
    p=np.unique(o,return_inverse=True)[1]
    while True:
        q=np.unique(np.column_stack([p,p[t].T]),axis=0,return_inverse=True)[1]
        if len(set(q))==len(set(p)):return q
        p=q


def fit_prior(orc,b):
    n=1<<b;rows=[]
    for a in range(len(orc.k)):
        zero=orc.query(a,0);cols=[orc.query(a,1<<i)^zero for i in range(b)]
        rows.append([zero^xor([v for i,v in enumerate(cols) if x>>i&1]) for x in range(n)])
    return np.array(rows)


def xor(xs):
    out=0
    for x in xs:out^=x
    return out


def merge(p,i,j):
    a,b=p[i],p[j];ids={};return tuple(ids.setdefault(a if v==b else v,len(ids)) for v in p)


class Oracle(old.Oracle):
    def __init__(self,t):
        self.t=t;self.k=np.full(t.shape,-1,dtype=int);self.trace=[]


class Search:
    """Resumable, depth-first coarsening search; one charged node per pop."""
    def __init__(self,k,p,q,d):
        self.k=k;self.p=p;self.d=d;self.m=len(d);self.weights=np.bincount(p)
        self.edges=[[(i,int(j)) for i,j in enumerate(row) if j>=0] for row in q]
        self.forbidden=np.where(np.triu(d,1));self.seeds=iter((i,j) for i,j in itertools.combinations(range(self.m),2) if not d[i,j]);self.stack=[];self.seen=set()
        self.nodes=self.forced=self.rejected=self.branches=0;self.status='unknown';self.witness=None
    def step(self):
        while not self.stack:
            pair=next(self.seeds,None)
            if pair is None:self.status='certified';return
            self.stack.append(merge(tuple(range(self.m)),*pair))
        c=self.stack.pop();self.nodes+=1
        while True:
            v=np.array(c)
            if np.any(v[self.forbidden[0]]==v[self.forbidden[1]]):self.rejected+=1;return
            change=None
            for row in self.edges:
                f={};inv={}
                for i,j in row:
                    if c[i] in f and c[f[c[i]]]!=c[j]:change=(f[c[i]],j);break
                    if c[j] in inv and c[inv[c[j]]]!=c[i]:change=(inv[c[j]],i);break
                    f[c[i]]=j;inv[c[j]]=i
                if change:break
            if not change:break
            c=merge(c,*change);self.forced+=1
        if c in self.seen:self.rejected+=1;return
        self.seen.add(c);sizes=np.bincount(c,weights=self.weights);smaller=None
        for row in self.edges:
            for i,j in row:
                if sizes[c[i]]!=sizes[c[j]]:smaller=c[i] if sizes[c[i]]<sizes[c[j]] else c[j];break
            if smaller is not None:break
        if smaller is None:
            physical=[c[int(x)] for x in self.p];w=prev.compatible_completion(self.k,physical);assert w is not None
            self.status='refuted';self.witness=np.array(w);return
        i=c.index(smaller);v=np.array(c);children=[]
        for other in range(len(sizes)):
            if other!=smaller and not self.d[np.ix_(v==smaller,v==other)].any():children.append(merge(c,i,c.index(other)))
        self.branches+=len(children);self.stack.extend(reversed(children))
    def advance(self,limit):
        while self.status=='unknown' and self.nodes<limit:self.step()
        return self.status
    def stats(self):return [self.nodes,self.forced,self.rejected,self.branches,len(self.stack)]


def state(orc,pred,o):
    k=old.infer(orc.k);c=prev.repair(pred,k);p=refine(c,o);q,bad=old.closure(k,p)
    return k,c,p,q,bad


def features(k,p,q,d,pred,b):
    sizes=np.bincount(p);u=int((~d).sum()-len(d))//2
    # Features use only the partial table and proposed quotient.
    degree=(~d).sum(1)-1;weights=sizes[:,None]*sizes[None,:]
    return [b,len(k),len(p),len(d),u,u/max(1,len(d)*(len(d)-1)/2),int(degree.max()),float(degree.mean()),int((weights*np.triu(~d,1)).sum()),int((sizes==1).sum()),int(sizes.max()),int((k<0).sum()),int(((k>=0)&(k!=pred)).sum()),int((q>=0).sum())]


def run(t,o,b,seed,arm,context=None,first=None,collect=False):
    start=time.process_time();rng=random.Random(seed);orc=Oracle(t);nodes=0;events=[];cases=[];seen=set();special=False
    if context:
        for a,x,y in context['prefix']:assert orc.query(a,x)==y
        seen=set(context['seen']);special=context['special']
    pred=fit_prior(orc,b);n=len(o);total=len(t)*(n-1);checkpoints={int(total*v/8) for v in (2,4,6,7)}
    if arm=='finish':p=refine(old.finish(orc),o);method='forward'
    else:
        while True:
            k,c,p,q,bad=state(orc,pred,o);method='forward';at=len(orc.trace)
            if bad is None:
                qo=o[[v[0] for v in old.blocks(p)]];fd=old.distinctions(q,qo)
                if int(fd.sum())==len(qo)*(len(qo)-1):break
                d=prev.reversible_distinctions(q,qo);u=int((~d).sum()-len(d))//2
                if u==0:method='inverse';break
                active=first is not None or ((not special or at in checkpoints) and at not in seen)
                special=True
                if active:
                    seen.add(at);f=features(k,p,q,d,pred,b);base='prove' if u<=CAP else 'query';search=Search(k,p,q,d)
                    if collect:
                        search.advance(PROBE);cases.append(dict(prefix=list(orc.trace),seen=sorted(seen),special=special,f=f,probe=search.stats(),probe_status=search.status,baseline=base))
                        search=Search(k,p,q,d)
                    action=first if first is not None else base if arm=='structural' else 'prove' if arm=='always' else 'query';first=None
                    if arm=='residual':action='prove' if MODELS['static'].predict([f])[0]>0 else 'query'
                    if arm=='probe':
                        search.advance(PROBE)
                        action='prove' if search.status!='unknown' or MODELS['probe'].predict([f+search.stats()])[0]+PRICE*search.nodes>0 else 'query'
                    if action=='prove':search.advance(CAP)
                    nodes+=search.nodes;events.append(dict(at=at,features=f,action=action,nodes=search.nodes,status=search.status,baseline=base))
                    if search.status=='certified':method='coarsening';break
                    if search.status=='refuted':
                        opts=np.argwhere((search.witness!=c)&(k<0));assert len(opts);a,x=rng.choice(opts.tolist())
                    else:a,x=old.target(k,p,rng,None)
                else:a,x=old.target(k,p,rng,None)
            else:a,x=old.target(k,p,rng,bad)
            before=len(orc.trace);orc.query(int(a),int(x));assert len(orc.trace)==before+1
    return dict(trace=orc.trace,partition=p.tolist(),queries=len(orc.trace),nodes=nodes,events=events,method=method,cpu=time.process_time()-start),cases


def train_job(job):
    b,a,r,seed,family=job;t,o,p=world(*job);_,cases=run(t,o,b,seed+1,'query',collect=True)
    for case in cases:
        case['runs']={arm:run(t,o,b,seed+2,'structural',case,arm)[0] for arm in ('query','prove')}
    return dict(job=job,table=t.tolist(),obs=o.tolist(),gold=p.tolist(),cases=cases)


def train(roots):
    cases=[c for r in roots for c in r['cases']];models={}
    def gain(c):return c['runs']['query']['queries']-c['runs']['prove']['queries']+PRICE*(c['runs']['query']['nodes']-c['runs']['prove']['nodes'])
    for name in ('static','probe'):
        data=cases if name=='static' else [c for c in cases if c['probe_status']=='unknown']
        X=[c['f']+(c['probe'] if name=='probe' else []) for c in data];y=[gain(c) for c in data]
        if not data:X=[c['f']+[0]*5 for c in cases];y=[0]*len(cases)
        model=ExtraTreesRegressor(n_estimators=32,max_depth=4,min_samples_leaf=4,random_state=72399,n_jobs=1);model.fit(X,y);models[name]=model
    return models


def test_job(job):
    b,a,r,seed,family=job;t,o,p=world(*job)
    runs={arm:run(t,o,b,seed+123,arm)[0] for arm in ARMS}
    for v in runs.values():assert np.array_equal(np.equal.outer(v['partition'],v['partition']),np.equal.outer(p,p))
    return dict(job=job,table=t.tolist(),obs=o.tolist(),gold=p.tolist(),runs=runs)


def main():
    global MODELS
    import multiprocessing as mp
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--workers',type=int,default=4);ap.add_argument('--batch',type=int,default=8);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    train_jobs=[(6,4,(2,3,5)[i%3],72300+i,('quadratic','sparse','opaque')[i//8]) for i in range(24)]
    test_jobs=[(b,4 if b==6 else 5,(2,3,5)[j%3],72400+100*(b-6)+4*i+j,f) for b in (6,7) for i,f in enumerate(FAMILIES) for j in range(4)]
    ctx=mp.get_context('fork')
    train_path=a.out/'train.json';test_path=a.out/'test.json'
    if train_path.exists():roots=json.loads(train_path.read_text())
    else:
        with ProcessPoolExecutor(max_workers=a.workers,mp_context=ctx) as pool:roots=list(pool.map(train_job,train_jobs))
        train_path.write_text(json.dumps(roots,separators=(',',':'))+'\n')
    assert [tuple(r['job']) for r in roots]==train_jobs
    print('train cases',sum(len(r['cases']) for r in roots),flush=True);MODELS=train(roots)
    results=json.loads(test_path.read_text()) if test_path.exists() else []
    assert [tuple(r['job']) for r in results]==test_jobs[:len(results)]
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=ctx) as pool:
        for root in pool.map(test_job,test_jobs[len(results):len(results)+a.batch]):
            results.append(root);print(root['job'],{k:(v['queries'],v['nodes']) for k,v in root['runs'].items()},flush=True);tmp=test_path.with_suffix('.tmp');tmp.write_text(json.dumps(results,separators=(',',':'))+'\n');tmp.replace(test_path)


if __name__=='__main__':main()
