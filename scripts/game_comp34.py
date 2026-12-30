"""Charged stopping-check schedules over the GC33 anytime tape."""
import argparse, hashlib, json, statistics, time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import numpy as np
from sklearn.tree import DecisionTreeRegressor
import game_comp33 as g
SCHEDULES=('every','boundary','incumbent','block4','root')
PRIORS=('uniform','anchor'); DENOMS=(10000,1000); H=5
ARMS=('terminal','lazy')+SCHEDULES+tuple('opt_'+s for s in SCHEDULES)

def dump(p,v):g.g.g.m.dump(p,v)
def check_at(schedule,i,r,prev):
    if r['done']:return False
    if i==0:return True
    if schedule=='every':return True
    if schedule=='root':return False
    if schedule=='block4':return i%4==0
    if schedule=='boundary':return r['features'][12]!=prev['features'][12]
    if schedule=='incumbent':return r['cell']!=prev['cell']
    raise ValueError(schedule)

def choices(tape,schedule):
    visits=0;out=[]
    for i,r in enumerate(tape):
        if check_at(schedule,i,r,tape[i-1] if i else None):visits+=1;out.append((i,visits))
        elif r['done']:out.append((i,visits))
    assert out[-1][0]==len(tape)-1
    return out

def fvec(r,prior,denom):return [*r['features'],int(prior=='anchor'),1/denom]

class Meta:
    def __init__(self,sol):
        self.sol=sol;self.tape=lru_cache(None)(lambda s:list(g.tape(sol,s)));self.dp=lru_cache(None)(self._dp);self.options=lru_cache(None)(self._options)
    def _options(self,s,sc,denom):
        sol=self.sol;m=sol.mass(s);n=len(sol.opts(s));ts=self.tape(s);cache={};out=[]
        for i,k in choices(ts,sc):
            r=ts[i];a=r['cell']
            if a not in cache:
                vs=[self.dp(c,sc,denom) for c in sol.children(s,a)];cache[a]=(m+sum(x[0] for x in vs),m*n+sum(x[1] for x in vs),sum(x[2] for x in vs))
            q,w,h=cache[a];out.append((q,w+m*r['spent'],h+m*H*k,i))
        return out
    @staticmethod
    def key(v,d):return (d*v[0]+v[1]+v[2],v[1]+v[2],v[3])
    def _dp(self,s,sc,d):
        if self.sol.leaf(s):return (0,0,0,-1)
        return min(self.options(s,sc,d),key=lambda v:self.key(v,d))
    def labels(self,s,sc,d):
        vs=self.options(s,sc,d);best=vs[-1];out=[];mass=self.sol.mass(s);ts=self.tape(s)
        for v in reversed(vs[:-1]):
            gain=F(self.key(v,d)[0]-self.key(best,d)[0],mass*d)
            out.append(dict(index=v[3],features=ts[v[3]]['features'],stop=list(v[:3]),cont=list(best[:3]),net=str(gain)))
            best=min(best,v,key=lambda x:self.key(x,d))
        return list(reversed(out))
    def close(self):self.tape.cache_clear();self.dp.cache_clear();self.options.cache_clear();self.sol.clear()

def dev_roots(p):
    roots=json.loads((p/'train33.json').read_text());pos=[r for r in roots if F(r['root_gain'])>0];neg=sorted((r for r in roots if F(r['root_gain'])<=0),key=lambda r:hashlib.sha256(str(r['root']['seed']).encode()).digest())[:24]
    assert len(pos)==8 and len(neg)==24
    return [r['root'] for r in pos+neg]

def train_one(root):
    out=[]
    for prior in PRIORS:
        sol=g.g.g.W.Solver(root['k'],root['o'],prior,root['seed']);meta=Meta(sol);s=sol.full
        for sc in SCHEDULES:
            for d in DENOMS:
                out.append(dict(prior=prior,schedule=sc,denom=d,labels=meta.labels(s,sc,d),opt=meta.dp(s,sc,d)))
        meta.close()
    return dict(root=root,rows=out)

def fit(rows):
    models={}
    for sc in SCHEDULES:
        X=[];Y=[];W=[]
        for root in rows:
            # Equal total training weight per root across its available schedule-specific records.
            groups=[r for r in root['rows'] if r['schedule']==sc];n=sum(len(r['labels']) for r in groups)
            for r in groups:
                for z in r['labels']:
                    X.append(fvec(z,r['prior'],r['denom']));Y.append(float(F(z['net'])));W.append(1/n)
        model=DecisionTreeRegressor(max_depth=2,min_samples_leaf=8,random_state=34099);model.fit(X,Y,sample_weight=W);models[sc]=model
    return models

def generate(p):
    used=set()
    for name in ('manifest.json','test_manifest.json','manifest29.json','manifest30.json','manifest31.json','manifest33.json','dev.json','main.json','diagnostic.json'):
        z=json.loads((p/name).read_text());rs=z if isinstance(z,list) else z.get('roots',z.get('rows'));used.update(g.g.g.G.canonical(r['k'],r['o']) for r in rs)
    out=[];stats={}
    for kind,start,quota in [('ordinary',73000000,24),('diagnostic',74000000,4)]:
        counts=Counter();accepted=0
        for i in range(6000):
            status,r=g.g.inspect(g.g.root(start+i,kind),used);counts[status]+=1
            if r is None or (kind=='diagnostic' and status!='positive'):continue
            out.append(r);accepted+=1
            if accepted==quota:break
        assert accepted==quota;stats[kind]=dict(counts);print(kind,stats[kind],flush=True)
    dump(p/'manifest34.json',dict(roots=out,screen=stats));return out

def decide(sol,s,prior,d,arm,models,meta):
    rs,n,f=g.g.stage(sol,s);base=rs[0][0]
    if arm=='terminal' or len(rs)==1:return base,n,0,0,[]
    if arm.startswith('opt_'):
        sc=arm[4:];i=meta.dp(s,sc,d)[3];ts=meta.tape(s);visits=next(k for j,k in choices(ts,sc) if j==i);return ts[i]['cell'],n+ts[i]['spent'],H*visits,i,[]
    prev=None;over=0;checks=[]
    for i,r in enumerate(g.tape(sol,s,prepared=(rs,n,f))):
        if arm!='lazy' and check_at(arm,i,r,prev):
            pred,h=g.predict(models[arm],fvec(r,prior,d));assert h<=H;over+=H;checks.append([i,pred,h])
            if pred<=0:break
        prev=r
    return r['cell'],n+r['spent'],over,i,checks

def eval_one(task):
    root,models=task;out={}
    for prior in PRIORS:
        # Keep exact oracle cache across schedules and prices, but give deployable policies fresh caches.
        shared=g.g.g.W.Solver(root['k'],root['o'],prior,root['seed']);meta=Meta(shared);mass=shared.mass(shared.full);reports={}
        for d in DENOMS:
            arms={}
            for arm in ARMS:
                if arm.startswith('opt_'):sol=shared;u=meta
                else:sol=g.g.g.W.Solver(root['k'],root['o'],prior,root['seed']);u=None
                tree=[];start=time.process_time()
                def walk(s):
                    if sol.leaf(s):tree.append(dict(mask=hex(s),label=sol.parts[next(i for i,h in enumerate(sol.labels) if s&h==s)]));return 0,0,0
                    cell,w,h,i,checks=decide(sol,s,prior,d,arm,models,u);tree.append(dict(mask=hex(s),cell=cell,work=w,over=h,prefix=i,checks=checks));vs=[walk(c) for c in sol.children(s,cell)];m=sol.mass(s);return m+sum(v[0] for v in vs),m*w+sum(v[1] for v in vs),m*h+sum(v[2] for v in vs)
                v=walk(sol.full);arms[arm]=dict(pair=v,tree=tree,cpu=time.process_time()-start)
                if arm.startswith('opt_'):assert v==meta.dp(sol.full,arm[4:],d)[:3]
                else:sol.clear()
            reports[str(d)]=arms
        out[prior]=dict(mass=mass,reports=reports);meta.close()
    return dict(root=root,reports=out)

def main(p,step,batch,workers):
    if step=='screen':generate(p);return
    file=p/('train34.json' if step=='train' else 'receipt34.json');rows=json.loads(file.read_text()) if file.exists() else []
    if step=='train':roots=dev_roots(p);tasks=roots;fn=train_one
    else:
        roots=json.loads((p/'manifest34.json').read_text())['roots'];models=fit(json.loads((p/'train34.json').read_text()));tasks=[(r,models) for r in roots];fn=eval_one
    assert [r['root'] for r in rows]==roots[:len(rows)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for r in pool.map(fn,tasks[len(rows):len(rows)+batch]):rows.append(r);dump(file,rows);print(step,len(rows),len(roots),r['root']['seed'],flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('directory',type=Path);a.add_argument('step',choices=('train','screen','test'));a.add_argument('--batch',type=int,default=8);a.add_argument('--workers',type=int,default=4);p=a.parse_args();main(p.directory,p.step,p.batch,p.workers)
