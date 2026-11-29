"""Budgeted finite behavioral quotient discovery. NumPy; no model calls."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
B,N,A=6,64,4
BUDGETS=(0,16,32,64,96,128,192,256)
POLICIES=('uniform','walk','suffix_sweep','pair_targeted')
def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def refine(t,o):
    p=list(map(int,o))
    while True:
        ids={};q=[ids.setdefault((p[x],*(p[t[a,x]] for a in range(A))),len(ids)) for x in range(N)]
        if q==p:return np.array(q)
        p=q

def world(r,seed,opaque):
    rng=np.random.default_rng(seed);rows=[1<<i for i in range(B)]
    for _ in range(32):
        i,j=rng.choice(B,2,replace=False);rows[i]^=rows[j]
    rng.shuffle(rows);enc=np.array([sum(((v&x).bit_count()&1)<<i for i,v in enumerate(rows)) for x in range(N)])
    if opaque:enc=enc[rng.permutation(N)]
    inv=np.argsort(enc);mask=(1<<r)-1;i,j=map(int,rng.choice(r,2,replace=False));k,l=map(int,rng.choice(r,2,replace=False))
    def step(y,a):
        y=int(y)
        if a==0:z=(y&~mask)|((y>>1)&(mask>>1))|((y&1)<<(r-1))
        elif a==1:z=y^(((y>>j)&1)<<i)
        elif a==2:z=y^(((y>>l)&1)<<k)
        else:z=y^((y&1)<<r)
        if a<3 and r+1<B:z^=((y>>r)&1)<<(r+1)
        return z
    t=np.array([[inv[step(y,int(a))] for y in enc] for a in rng.permutation(A)]);o=enc&1;g=refine(t,o)
    assert len(set(g))==1<<r and all(len(set(x))==N for x in t)
    assert np.array_equal(g[:,None]==g[None,:],(enc&mask)[:,None]==(enc&mask)[None,:])
    return t,o,g

class Oracle:
    def __init__(self,t):self.t=t;self.k=np.full((A,N),-1,dtype=int);self.trace=[]
    def query(self,a,x):
        if self.k[a,x]<0:self.k[a,x]=self.t[a,x];self.trace.append((int(a),int(x),int(self.k[a,x])))
        return int(self.k[a,x])

def distinguish(k,o):
    """Shortest known separating words; -1 means unresolved, not equal."""
    depth=np.where(o[:,None]!=o[None,:],0,-1);valid=k>=0;safe=np.maximum(k,0);h=0
    while True:
        d=depth>=0;new=d.copy()
        for a in range(A):new|=valid[a,:,None]&valid[a,None,:]&d[np.ix_(safe[a],safe[a])]
        fresh=new&~d
        if not fresh.any():return depth
        h+=1;depth[fresh]=h

def verify_witnesses(depth,k,o):
    count=0
    for x,y in zip(*np.where(np.triu(depth>=0,1))):
        h=depth[x,y]
        while h:
            for a in range(A):
                u,v=k[a,x],k[a,y]
                if u>=0 and v>=0 and depth[u,v]==h-1:x,y=u,v;h-=1;break
            else:raise AssertionError('no witnessed continuation')
        assert o[x]!=o[y];count+=1
    return count

def color(d):
    p=np.full(N,-1,dtype=int)
    for x in sorted(range(N),key=lambda x:(-int(d[x].sum()),x)):
        used=set(p[d[x]]);c=0
        while c in used:c+=1
        p[x]=c
    assert not np.any(d&(p[:,None]==p[None,:]));return p

def clique(d):
    best=[];degree=d.sum(1);order=sorted(range(N),key=lambda x:(-degree[x],x))
    for x in order[:8]:
        cand=[x]
        for y in order:
            if all(d[y,z] for z in cand):cand.append(y)
        if len(cand)>len(best):best=cand
    assert all(d[x,y] for i,x in enumerate(best) for y in best[i+1:]);return best

def assess(k,o,g):
    depth=distinguish(k,o);d=depth>=0;p=color(d);gs=g[:,None]==g[None,:];hs=p[:,None]==p[None,:]
    assert not np.any(d&gs);w=verify_witnesses(depth,k,o);assert w==int(d.sum())//2
    merge=int((hs&~gs).sum())//2;split=int((~hs&gs).sum())//2;conflicts=0
    for a in range(A):
        v=k[a]>=0;h=p[np.maximum(k[a],0)];conflicts+=int((hs&v[:,None]&v[None,:]&(h[:,None]!=h[None,:])).sum())//2
    complete=bool(np.all(k>=0));assert not complete or merge==split==conflicts==0
    c=clique(d)
    return dict(witnessed=w,distinct_pairs=int((~gs).sum())//2,clique_size=len(c),clique=c,hypothesis_classes=len(set(p)),false_merge_pairs=merge,false_split_pairs=split,observed_closure_conflicts=conflicts,identified=merge==split==0,certified=complete,unobserved=int((k<0).sum()),max_witness_length=int(depth.max()))

def run_policy(t,o,g,seed,policy):
    rng=np.random.default_rng(seed);oracle=Oracle(t);history={};pilot=[(a,int(x)) for a in range(A) for x in rng.choice(N,4,replace=False)];rng.shuffle(pilot)
    x=int(rng.integers(N));walk_steps=0;sweep=None
    for b in range(A*N+1):
        if b in BUDGETS:history[str(b)]=assess(oracle.k,o,g)
        if b==A*N:break
        k=oracle.k;missing=np.argwhere(k<0)
        if b<len(pilot):a,x0=pilot[b]
        elif policy=='uniform':a,x0=missing[int(rng.integers(len(missing)))]
        elif policy=='walk':
            for _ in range(64):
                if walk_steps>=8:x=int(rng.integers(N));walk_steps=0
                a=int(rng.integers(A));x0=x;walk_steps+=1
                if k[a,x]<0:break
                x=int(k[a,x])
            else:a,x0=missing[int(rng.integers(len(missing)))];walk_steps=8
        elif policy=='suffix_sweep':
            if sweep is None or np.all(k[sweep]>=0):
                d=distinguish(k,o)>=0;scores=[]
                for a in range(A):
                    v=np.flatnonzero(k[a]>=0)
                    if len(v)==N:scores.append(-1.);continue
                    same=o[v,None]==o[None,v];dd=d[np.ix_(k[a,v],k[a,v])];scores.append(float((same&dd).sum())/max(1,int(same.sum())-len(v)))
                sweep=int(rng.choice(np.flatnonzero(np.array(scores)==max(scores))))
            a=sweep;x0=int(rng.choice(np.flatnonzero(k[a]<0)))
        else:
            d=distinguish(k,o)>=0;p=color(d);same=p[:,None]==p[None,:];degree=d.mean(0);scores=np.full((A,N),-1.)
            for a in range(A):
                valid=k[a]>=0;w=np.where(valid,degree[np.maximum(k[a],0)],0.);potential=(same@w)+.25*((~d)@w)
                scores[a,~valid]=potential[~valid]+.01*valid.sum()
            opts=np.argwhere(scores==scores.max());a,x0=opts[int(rng.integers(len(opts))) ]
        nxt=oracle.query(int(a),int(x0))
        if policy=='walk' and b>=len(pilot):x=nxt
        assert len(oracle.trace)==b+1
    return dict(history=history,trace=oracle.trace)

def linear_probe(t,o,g,seed):
    oracle=Oracle(t);pred=np.zeros_like(t)
    for a in range(A):
        oracle.query(a,0);cols=[oracle.query(a,1<<j) for j in range(B)]
        for x in range(N):
            for j,v in enumerate(cols):
                if x>>j&1:pred[a,x]^=v
    p=refine(pred,o);rng=np.random.default_rng(seed);missing=np.argwhere(oracle.k<0);rng.shuffle(missing)
    for a,x in missing[:16]:oracle.query(int(a),int(x))
    v=oracle.k>=0
    return dict(fit_queries=A*(B+1),validation_queries=16,violations=int((v&(oracle.k!=pred)).sum()),table_errors=int((t!=pred).sum()),quotient_identified=bool(np.array_equal(p[:,None]==p[None,:],g[:,None]==g[None,:])),trace=oracle.trace)

def campaign():
    roots=[]
    for r in (2,3,5):
        for j in range(4):
            seed=71000+r*10+j
            for opaque in (False,True):
                t,o,g=world(r,seed,opaque);root=dict(rank=r,seed=seed,opaque=opaque,table_sha256=digest(t.tolist()),obs=o.tolist(),gold=g.tolist(),policies={})
                for p in POLICIES:root['policies'][p]=run_policy(t,o,g,seed+1000,p)
                root['linear_probe']=linear_probe(t,o,g,seed+2000)
                if not opaque:assert root['linear_probe']['table_errors']==0 and root['linear_probe']['quotient_identified']
                roots.append(root);print(r,seed,opaque,flush=True)
    return dict(roots=roots,budgets=BUDGETS,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),numpy=np.__version__)

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(campaign(),separators=(',',':'))+'\n')
if __name__=='__main__':main()
