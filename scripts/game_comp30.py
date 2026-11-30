"""Price-conditioned regret tree with charged lazy feature tests and policy replay."""
import argparse, json, time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from pathlib import Path
import numpy as np
import game_comp29 as m

PRICES=tuple(map(F,('0','1/10000','1/1000','1/100','1/10','1')))
ARMS=(*m.MODES,'threshold','tree','charged_tree','oracle')
NAMES=('price','states','actions','support','informative','labels','anchor')
STRATA=((5,(4,3)),(6,(4,3)),(7,(5,3)),(8,(5,4)))
DIAG=(63000077,63000300,63000358,63000397)
MODELS=None

def get(sol,s,prior,price,i):
    if i==0:return float(price)
    if i==1:return len(sol.ws[0][0])
    if i==2:return len(sol.ws[0])
    if i==3:return s.bit_count()
    if i==4:return len(sol.opts(s))
    if i==5:return sum(bool(s&h) for h in sol.labels)
    if i==6:return int(prior=='anchor')
    raise ValueError(i)

def training(p):
    assert m.sha(p/'train29.jsonl')=='d82c49c6f5c2fea8c66aa25595a458350dd67d28854e7e9d6b8bd42f256b2b4a'
    rows=[json.loads(x) for x in (p/'train29.jsonl').read_text().splitlines()];roots={r['seed']:r for r in json.loads((p/'manifest29.json').read_text())['roots'] if r['split']=='dev'}
    counts=Counter(r['seed'] for r in rows);X=[];Y=[];W=[]
    for r in rows:
        root=roots[r['seed']];prior=r['prior'];sol=m.w.Solver(root['k'],root['o'],prior,root['seed']);s=int(r['mask'],16)
        assert m.g.known(sol,s)==r['task']['partial'] and [sol.w[i] for i in sol.ids(s)]==r['task']['weights']
        for target in r['target']:
            price=F(target['price']);X.append([get(sol,s,prior,price,i) for i in range(len(NAMES))]);Y.append([float(F(v['regret'])) for v in target['modes']]);W.append(1/(counts[r['seed']]*len(r['target'])))
        sol.clear()
    return np.array(X),np.array(Y),np.array(W),rows

def fit(X,Y,W,charged):
    # Greedy cost-sensitive tree: weighted regret, plus two work units per split.
    def grow(ids,depth):
        w=W[ids];cost=(Y[ids]*w[:,None]).sum(0);d=int(np.argmin(cost));best=float(cost[d]);node={'mode':d,'records':len(ids)}
        if depth>=4 or len(ids)<48:return node
        penalty=float(2*np.sum(w*X[ids,0])) if charged else 0.
        choice=None
        for j in range(X.shape[1]):
            vs=np.unique(X[ids,j])
            for v in vs[:-1]:
                mask=X[ids,j]<=v;l=ids[mask];r=ids[~mask]
                if min(len(l),len(r))<24:continue
                score=float(np.min((Y[l]*W[l,None]).sum(0))+np.min((Y[r]*W[r,None]).sum(0)))+penalty
                if score<best-1e-12:best=score;choice=(j,float(v),l,r)
        if choice is None:return node
        j,v,l,r=choice;return dict(feature=j,threshold=v,left=grow(l,depth+1),right=grow(r,depth+1),records=len(ids))
    return grow(np.arange(len(X)),0)

def select(tree,feature):
    work=1 # leaf dispatch, plus one feature read and comparison per visited split
    while 'mode' not in tree:
        work+=2;tree=tree['left'] if feature(tree['feature'])<=tree['threshold'] else tree['right']
    return tree['mode'],work

def mode(sol,s,d):
    opts=sol.opts(s);n=len(opts)
    if d==0:return opts[0][0],1
    rows=[]
    for a,cs in opts:
        stop=sum(sol.mass(c) for c in cs if sol.leaf(c));res=sum(sol.impurity(c) for c in cs);response=-sum(sol.mass(c)**2 for c in cs)
        rows.append((a,cs,stop,res,response))
    def key(r):return r[3],-r[4],r[0]
    if d==1:return min(rows,key=lambda r:(-r[4],r[3],r[0]))[0],n
    if d==2:return min(rows,key=key)[0],n
    if d==3:return min(rows,key=lambda r:(-r[2],*key(r)))[0],n
    rs=sorted(rows,key=key)[:2] if d==4 else [r for r in rows if r[2]==max(z[2] for z in rows)]
    if len(rs)==1:return rs[0][0],n
    work=n+len(rs);scores=[]
    for a,cs,stop,_,_ in rs:
        risk=F(0)
        for c in cs:
            if sol.leaf(c):continue
            work+=len(sol.opts(c));risk+=sum(sol.impurity(z) for z in sol.children(c,sol.gini(c)))
        scores.append((-stop,risk,a))
    return min(scores)[2],work

def controller(sol,s,prior,price,arm):
    if arm in m.MODES:return m.MODES.index(arm),0
    if arm=='threshold':return (0 if price*len(sol.opts(s))>=F(1,4) else 2),3
    return select(MODELS[arm],lambda j:get(sol,s,prior,price,j))

def evaluate(sol,prior,price,arm):
    counts=Counter();tree=[];start=time.process_time()
    def walk(s):
        if sol.leaf(s):
            tree.append(dict(mask=hex(s),label=sol.parts[next(i for i,h in enumerate(sol.labels) if s&h==s)]));return 0,0,0
        d,over=controller(sol,s,prior,price,arm);a,c=mode(sol,s,d);counts[m.MODES[d]]+=1
        tree.append(dict(mask=hex(s),mode=d,cell=a,local=c,over=over));vs=[walk(z) for z in sol.children(s,a)];mass=sol.mass(s)
        return mass+sum(v[0] for v in vs),mass*c+sum(v[1] for v in vs),mass*over+sum(v[2] for v in vs)
    pair=walk(sol.full);return dict(pair=pair,counts=dict(counts),tree=tree,cpu=time.process_time()-start)

def novelty(root,used,buckets):
    sol=m.w.Solver(root['k'],root['o'],'uniform',root['seed']);s=sol.full
    if sol.leaf(s):sol.clear();return 'terminal',0
    key=m.g.canonical(m.g.known(sol,s),root['o']);seen=set();checks=0
    if key in used:sol.clear();return 'root_overlap',0
    todo=[s] if any(v[0]==len(root['o']) and v[1]==len(root['k']) for v in buckets) else []
    while todo:
        x=todo.pop()
        if x in seen:continue
        seen.add(x)
        if sol.leaf(x):continue
        k=m.g.known(sol,x);i=m.g.invariant(k,root['o'])
        if i in buckets:
            checks+=1
            if m.g.canonical(k,root['o']) in buckets[i]:sol.clear();return 'posterior_overlap',checks
        for _,cs in sol.opts(x):todo.extend(cs)
    sol.clear();used.add(key);return 'accepted',checks

def generate(p,train):
    prev=json.loads((p/'manifest.json').read_text())+json.loads((p/'test_manifest.json').read_text())+json.loads((p/'manifest29.json').read_text())['roots']
    used={m.g.canonical(r['k'],r['o']) for r in prev};buckets=defaultdict(set);counts=Counter();roots=[]
    for r in train:
        t=r['task'];buckets[m.g.invariant(t['partial'],t['observations'])].add(m.g.canonical(t['partial'],t['observations']))
    for si,(n,holes) in enumerate(STRATA):
        for attempt in range(10000):
            seed=62000000+si*100000+attempt;k,o=m.g.old.make_case(n,holes,seed);r=dict(seed=seed,kind='main',stratum=si,k=k,o=o)
            result,checks=novelty(r,used,buckets);counts[result]+=1;counts['canonical_checks']+=checks
            if result=='accepted':roots.append(r)
            if sum(x['stratum']==si for x in roots)==4:break
        assert sum(x['stratum']==si for x in roots)==4
    for seed in DIAG:
        n,holes=(7,(5,3)) if seed%2==0 else (8,(5,4));k,o=m.g.old.make_case(n,holes,seed);r=dict(seed=seed,kind='diagnostic',stratum=2 if n==7 else 3,k=k,o=o)
        result,checks=novelty(r,used,buckets);counts['diagnostic_'+result]+=1;counts['canonical_checks']+=checks
        if result=='accepted':roots.append(r)
    return roots,dict(counts)

def job(root):
    reports={}
    for prior in m.PRIORS:
        sol=m.w.Solver(root['k'],root['o'],prior,root['seed']);meta=m.Meta(sol);mass=sol.mass(sol.full);front=meta.front(sol.full);rows={}
        if root['kind']=='diagnostic' and prior=='uniform':
            vals=meta.values(sol.full,F(1,10000));gap=(min(F(v['value']) for v in vals[:4])-min(F(v['value']) for v in vals[4:]))/mass;assert gap>0
        else:gap=None
        for price in PRICES:
            oracle=meta.policy(sol.full,price);rows[str(price)]={'oracle':dict(pair=(*oracle['pair'],0),counts=oracle['counts'],tree=oracle['tree'])}
            for arm in ARMS[:-1]:
                # fixed mode trees are price-independent; reuse their first receipt.
                if arm in m.MODES and price!=PRICES[0]:continue
                fresh=m.w.Solver(root['k'],root['o'],prior,root['seed']);rows[str(price)][arm]=evaluate(fresh,prior,price,arm);fresh.clear()
        reports[prior]=dict(mass=mass,diagnostic_gap=str(gap) if gap is not None else None,rows=rows,states=meta.front.cache_info().currsize);meta.clear();sol.clear()
    print('done',root['kind'],root['seed'],flush=True);return dict(root=root,reports=reports)

def main(p,workers):
    global MODELS
    X,Y,W,train=training(p);MODELS={'tree':fit(X,Y,W,False),'charged_tree':fit(X,Y,W,True)}
    m.dump(p/'models.json',MODELS);roots,screen=generate(p,train);m.dump(p/'manifest30.json',dict(roots=roots,screen=screen));print('manifest',len(roots),screen,MODELS,flush=True)
    rows=[]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for row in pool.map(job,roots):rows.append(row);m.dump(p/'receipt30.json',rows)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('directory',type=Path);a.add_argument('--workers',type=int,default=4);p=a.parse_args();main(p.directory,p.workers)
