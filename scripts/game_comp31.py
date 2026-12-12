"""Incremental compute after shared one-step scores; exact staged-menu oracle."""
import argparse, json, time, hashlib
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import game_comp29 as m

MODES=('response','gini','terminal','gini2','pruned')
PRICES=tuple(map(F,('0','1/10000','1/1000','1/100')))
STRATA=((5,(4,3)),(6,(4,3)),(7,(5,3)))
ARMS=(*MODES,'lex_bypass','heuristic','tree','charged','oracle')
G=m.g; W=m.w

def cheap(sol,s):
    mass=sol.mass(s);rows=[]
    for a,cs in sol.opts(s):
        stop=sum(sol.mass(c) for c in cs if sol.leaf(c));risk=sum(sol.impurity(c) for c in cs);resp=-sum(sol.mass(c)**2 for c in cs)
        rows.append((a,cs,stop,risk,resp))
    gi=sorted(rows,key=lambda r:(r[3],-r[4],r[0]));te=sorted(rows,key=lambda r:(-r[2],r[3],-r[4],r[0]));re=sorted(rows,key=lambda r:(-r[4],r[3],r[0]))
    def tied(xs):return [r for r in xs if r[2]==max(z[2] for z in xs)]
    candidates=(re[:1],gi[:1],te[:1],tied(gi[:2]),tied(te));n=len(rows)
    f=[len(sol.ws[0][0]),s.bit_count(),n,sum(bool(s&h) for h in sol.labels),float(F(te[0][2],mass)),float(F(gi[0][2],mass)),float((gi[1][3]-gi[0][3])/mass),len(candidates[3]),len(candidates[4]),len({r[0] for r in (re[0],gi[0],te[0])}),float(sol.impurity(s)/mass)]
    return candidates,n,f

def expand(sol,candidates):
    # Unique maximizer of primary stop criterion needs no secondary score.
    if len(candidates)==1:return candidates[0][0],0
    values=[];work=len(candidates)
    for a,cs,stop,_,_ in candidates:
        risk=F(0)
        for c in cs:
            if sol.leaf(c):continue
            work+=len(sol.opts(c));risk+=sum(sol.impurity(z) for z in sol.children(c,sol.gini(c)))
        values.append((risk,a))
    return min(values)[1],work

class Meta:
    def __init__(self,sol):
        self.sol=sol
        self.stage=lru_cache(None)(lambda s:cheap(sol,s));self.menu=lru_cache(None)(self._menu);self.dp=lru_cache(None)(self._dp)
    def _menu(self,s):
        rs,n,_=self.stage(s);return [(a,n+c) for a,c in (expand(self.sol,r) for r in rs)]
    def costs(self,s,p):
        sol=self.sol;mass=sol.mass(s);out=[]
        for i,(a,c) in enumerate(self.menu(s)):
            vs=[self.dp(t,p) for t in sol.children(s,a)];q=mass+sum(v[0] for v in vs);w=mass*c+sum(v[1] for v in vs);out.append((q,w,i))
        return out
    def _dp(self,s,p):
        if self.sol.leaf(s):return 0,0,-1
        return min(self.costs(s,p),key=lambda z:(z[0]+p*z[1],z[1],z[0],z[2]))
    def clear(self):self.stage.cache_clear();self.menu.cache_clear();self.dp.cache_clear()

def root(seed,n,holes,kind):
    k,o=G.old.make_case(n,holes,seed);return dict(seed=seed,kind=kind,k=k,o=o)

def generate(path):
    prior=json.loads((path/'manifest.json').read_text())+json.loads((path/'test_manifest.json').read_text())+json.loads((path/'manifest29.json').read_text())['roots']+json.loads((path/'manifest30.json').read_text())['roots']
    used={G.canonical(r['k'],r['o']) for r in prior};out=[];screen=Counter()
    for kind,start in [('dev',64000000),('main',65000000)]:
        for j,(n,holes) in enumerate(STRATA):
            count=0
            for i in range(5000):
                r=root(start+j*100000+i,n,holes,kind);sol=W.Solver(r['k'],r['o'],'uniform',r['seed']);screen[kind+'_attempts']+=1
                if sol.leaf(sol.full):sol.clear();continue
                key=G.canonical(G.known(sol,sol.full),r['o']);sol.clear()
                if key in used:continue
                used.add(key);out.append(r);count+=1
                if count==4:break
            assert count==4
    # Positive incremental-benefit stratum, separate from ordinary roots.
    for kind,start in [('dev_deep',66000000),('fresh_deep',67000000)]:
        count=0
        for i in range(1200):
            r=root(start+i,7,(5,3),kind);sol=W.Solver(r['k'],r['o'],'uniform',r['seed']);screen[kind+'_attempts']+=1;s=sol.full
            if sol.leaf(s):sol.clear();continue
            meta=Meta(sol);modes=meta.menu(s)
            if set(a for a,c in modes[3:])-set(a for a,c in modes[:3]):
                key=G.canonical(G.known(sol,s),r['o'])
                if key not in used:
                    p=F(1,10000);v=[q+p*c for q,c,d in meta.costs(s,p)];gap=(min(v[:3])-min(v[3:]))/sol.mass(s)
                    if gap>0:
                        used.add(key);r['gap']=str(gap);out.append(r);count+=1;print('deep',kind,r['seed'],gap,flush=True)
            meta.clear();sol.clear()
            if count==4:break
        screen[kind+'_accepted']=count
    for r in prior:
        if r.get('kind')=='diagnostic':out.append(dict(r,kind='prior_deep'))
    assert len({r['seed'] for r in out})==len(out)
    m.dump(path/'manifest31.json',dict(roots=out,screen=dict(screen)));return out

def collect(r):
    records=[]
    for prior in m.PRIORS:
        sol=W.Solver(r['k'],r['o'],prior,r['seed']);meta=Meta(sol);s=sol.full;states={s}
        # Sample from all first-mode continuations, not merely oracle trees.
        for d in range(len(MODES)):
            todo=[s];seen=set()
            while todo:
                x=todo.pop()
                if x in seen or sol.leaf(x):continue
                seen.add(x);states.add(x);todo.extend(sol.children(x,meta.menu(x)[d][0]))
        states=sorted(states,key=lambda x:(x!=s,hashlib.sha256(f'{r["seed"]}:{x:x}'.encode()).digest()))[:20]
        for x in states:
            rs,n,fs=meta.stage(x);mass=sol.mass(x);targets=[]
            for p in PRICES:
                vals=meta.costs(x,p);z=[q+p*c for q,c,d in vals];targets.append(dict(price=str(p),regret=[str((v-min(z))/mass) for v in z],cost=[str(v/mass) for v in z],mode_pairs=[list(v[:2]) for v in vals],voc=str((min(z[:3])-min(z[3:]))/mass)))
            records.append(dict(seed=r['seed'],prior=prior,mask=hex(x),partial=G.known(sol,x),observations=r['o'],weights=[sol.w[i] for i in sol.ids(x)],features=fs,targets=targets))
        meta.clear();sol.clear()
    print('train',r['seed'],len(records),flush=True);return records

def split(records,roots):
    buckets=defaultdict(set)
    for r in records:buckets[G.invariant(r['partial'],r['observations'])].add(G.canonical(r['partial'],r['observations']))
    bad=set();counts=Counter()
    for r in roots:
        if r['kind'].startswith('dev'):continue
        if not any(i[0]==len(r['o']) and i[1]==len(r['k']) for i in buckets):continue
        sol=W.Solver(r['k'],r['o'],'uniform',r['seed']);seen=set();todo=[sol.full]
        while todo:
            s=todo.pop()
            if s in seen or sol.leaf(s):continue
            seen.add(s);counts['reachable']+=1;k=G.known(sol,s);i=G.invariant(k,r['o'])
            if i in buckets:
                counts['comparisons']+=1;key=G.canonical(k,r['o'])
                if key in buckets[i]:bad.add(key)
            for _,cs in sol.opts(s):todo.extend(cs)
        sol.clear()
    keep=[r for r in records if G.canonical(r['partial'],r['observations']) not in bad];counts['removed']=len(records)-len(keep);return keep,dict(counts)

def fit(records,charged):
    X=[];Y=[];weights=[];groups=Counter(r['seed'] for r in records)
    for r in records:
        for t in r['targets']:
            X.append([float(F(t['price'])),*r['features']]);Y.append([float(F(v)) for v in t['regret']]);weights.append(1/(groups[r['seed']]*len(r['targets'])))
    X,Y,w=map(np.asarray,(X,Y,weights))
    def grow(ids,depth):
        losses=(Y[ids]*w[ids,None]).sum(0);d=int(np.argmin(losses));best=losses[d];node={'mode':d};chosen=None
        if depth==4:return node
        for j in range(X.shape[1]):
            for x in np.unique(X[ids,j])[:-1]:
                mask=X[ids,j]<=x;l=ids[mask];r=ids[~mask]
                if min(len(l),len(r))<16:continue
                cost=min((Y[l]*w[l,None]).sum(0))+min((Y[r]*w[r,None]).sum(0))+(2*sum(w[ids]*X[ids,0]) if charged else 0)
                if cost<best-1e-12:best=cost;chosen=(j,float(x),l,r)
        if chosen is None:return node
        j,x,l,r=chosen;return dict(feature=j,threshold=x,left=grow(l,depth+1),right=grow(r,depth+1))
    return grow(np.arange(len(X)),0)

def select(tree,x):
    over=1
    while 'mode' not in tree:
        over+=2;tree=tree['left'] if x[tree['feature']]<=tree['threshold'] else tree['right']
    return tree['mode'],over

def decision(sol,s,p,arm,models,meta=None):
    if arm=='lex_bypass':return sol.opts(s)[0][0],1,0,-1
    if arm=='oracle':q,c,d=meta.dp(s,p);a,work=meta.menu(s)[d];return a,work,0,d
    rs,n,f=cheap(sol,s);over=0
    if arm in MODES:d=MODES.index(arm)
    elif arm=='heuristic':d=4 if f[8]>1 and p<=F(1,1000) else 2;over=5
    else:d,over=select(models[arm],[float(p),*f])
    a,c=expand(sol,rs[d]);return a,n+c,over,d

def run(sol,p,arm,models,meta=None):
    counts=Counter();tree=[];start=time.process_time()
    def walk(s):
        if sol.leaf(s):tree.append(dict(mask=hex(s),label=sol.parts[next(i for i,h in enumerate(sol.labels) if s&h==s)]));return 0,0,0
        a,c,h,d=decision(sol,s,p,arm,models,meta);tree.append(dict(mask=hex(s),cell=a,mode=d,work=c,over=h));counts[str(d)]+=1;mass=sol.mass(s);vs=[walk(z) for z in sol.children(s,a)];return mass+sum(v[0] for v in vs),mass*c+sum(v[1] for v in vs),mass*h+sum(v[2] for v in vs)
    val=walk(sol.full);return dict(pair=val,tree=tree,counts=dict(counts),cpu=time.process_time()-start)

def test(args):
    r,models=args;reports={}
    for prior in m.PRIORS:
        sol=W.Solver(r['k'],r['o'],prior,r['seed']);meta=Meta(sol);rows={};s=sol.full
        for p in PRICES:
            arms={}
            for arm in ARMS:
                if p!=0 and arm in (*MODES,'lex_bypass'):continue
                arms[arm]=run(sol,p,arm,models,meta)
            rows[str(p)]=arms
        reports[prior]=dict(mass=sol.mass(s),rows=rows,states=meta.dp.cache_info().currsize,root_costs={str(p):meta.costs(s,p) for p in PRICES});meta.clear();sol.clear()
    print('test',r['kind'],r['seed'],flush=True);return dict(root=r,reports=reports)

def main(path,workers,batch):
    mf=path/'manifest31.json';roots=json.loads(mf.read_text())['roots'] if mf.exists() else generate(path)
    tf=path/'train31.json';cf=path/'candidates31.json'
    if tf.exists():train=json.loads(tf.read_text())['records']
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:records=[r for rs in pool.map(collect,[r for r in roots if r['kind'].startswith('dev')]) for r in rs]
        m.dump(cf,records);train,stats=split(records,roots);m.dump(tf,dict(records=train,split=stats));print('filtered',len(records),len(train),stats,flush=True)
    models={a:fit(train,a=='charged') for a in ('tree','charged')};m.dump(path/'models31.json',models);print('fit',models,flush=True)
    file=path/'receipt31.json';rows=json.loads(file.read_text()) if file.exists() else [];tests=[r for r in roots if not r['kind'].startswith('dev')];assert [v['root'] for v in rows]==tests[:len(rows)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for row in pool.map(test,[(r,models) for r in tests[len(rows):len(rows)+batch]]):rows.append(row);m.dump(file,rows)
    print('completed',len(rows),len(tests),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('directory',type=Path);ap.add_argument('--workers',type=int,default=4);ap.add_argument('--batch',type=int,default=4);a=ap.parse_args();main(a.directory,a.workers,a.batch)
