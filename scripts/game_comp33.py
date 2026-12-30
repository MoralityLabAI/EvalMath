"""Anytime finalist evaluation: pay for one response-child score at a time."""
import argparse,json,time,statistics
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import numpy as np
from sklearn.tree import DecisionTreeRegressor
import game_comp32 as g
P=g.P
ARMS=('terminal','lazy','reverse','root_gate','anytime','balanced','oracle')

def tape(sol,s,reverse=False,prepared=None):
    """Generator; no residual scores evaluated ahead of a yielded stopping state."""
    rs,n,f=g.stage(sol,s) if prepared is None else prepared;m=sol.mass(s);base=rs[0][0];spent=0;best=None
    def state(i,j,partial,child_count,skipped,done):
        cell=base if best is None else best[1]
        features=[*f,spent,i,j,child_count,float(partial/m),-1. if best is None else float(best[0]/m),int(cell!=base),skipped]
        return dict(cell=cell,spent=spent,features=features,done=done)
    yield state(0,0,F(0),0,0,len(rs)==1)
    if len(rs)==1:return
    skipped=0
    for i,(a,cs,*_) in enumerate(rs):
        spent+=1;partial=F(0);children=sorted([c for c in cs if not sol.leaf(c)],key=lambda c:(sol.mass(c) if reverse else -sol.mass(c),c));count=len(children)
        if not children:
            best=min(best,(F(0),a)) if best is not None else (F(0),a)
            yield state(i+1,0,partial,count,skipped,i+1==len(rs));continue
        for j,c in enumerate(children):
            if best is not None and (partial,a)>=best:
                skipped+=1;yield state(i+1,0,partial,count,skipped,i+1==len(rs));break
            value=None
            for b,zs in sol.opts(c):
                spent+=1;v=sum(sol.impurity(z) for z in zs);value=v if value is None else min(value,v)
                if value==0:break
            assert value is not None;partial+=value
            last=j+1==count
            if last:best=min(best,(partial,a)) if best is not None else (partial,a)
            yield state(i+1 if last else i,j+1,partial,count,skipped,last and i+1==len(rs))
    assert best is not None

class Meta:
    def __init__(self,sol):
        self.sol=sol;self.trace=lru_cache(None)(lambda s:list(tape(sol,s)));self.dp=lru_cache(None)(self._dp)
    def values(self,s):
        sol=self.sol;m=sol.mass(s);n=len(sol.opts(s));cache={};out=[]
        for i,r in enumerate(self.trace(s)):
            a=r['cell']
            if a not in cache:
                vs=[self.dp(c) for c in sol.children(s,a)];cache[a]=(m+sum(v[0] for v in vs),m*n+sum(v[1] for v in vs))
            q,w=cache[a];out.append((q,w+m*r['spent'],i))
        return out
    @staticmethod
    def key(x):return x[0]+P*x[1],x[1],x[2]
    def _dp(self,s):
        if self.sol.leaf(s):return 0,0,-1
        return min(self.values(s),key=self.key)
    def labels(self,s):
        vals=self.values(s);m=self.sol.mass(s);best=vals[-1];out=[]
        for i in range(len(vals)-2,-1,-1):
            q,w,_=vals[i];gain=(q+P*w-best[0]-P*best[1])/m
            out.append(dict(index=i,state=self.trace(s)[i],stop=list(vals[i][:2]),continue_pair=list(best[:2]),net=str(gain)))
            best=min(best,vals[i],key=self.key)
        return list(reversed(out))
    def close(self):self.trace.cache_clear();self.dp.cache_clear();self.sol.clear()

def read_train(p):
    file=p/'verified_screen_dev.jsonl';assert g.g.m.sha(file)=='eec799a6a3f0a1d4a3fdc6e537def1fbbffeab5c498513bbb85de84cb70cba20'
    return [dict(seed=r['seed'],kind='dev',k=r['task']['partial'],o=r['task']['observations'],old_gain=r['target']['net_voc'],features=r['task']['features']) for r in map(json.loads,file.read_text().splitlines())]

def train_job(r):
    sol=g.g.W.Solver(r['k'],r['o'],'uniform',r['seed']);meta=Meta(sol);s=sol.full;labels=meta.labels(s);assert labels
    # Relate to frozen GC32 target, without assuming the two-mode and prefix menus coincide.
    old=g.Meta(sol);assert old.label(s)==F(r['old_gain']);old.stage.cache_clear();old.menu.cache_clear();old.dp.cache_clear()
    root_gain=labels[0]['net'];out=dict(root=r,labels=labels,root_gain=root_gain,optimal=meta.dp(s),final=meta.trace(s)[-1]);meta.close();return out

def fit(rows):
    X=[];Y=[];W=[];B=[];pos=sum(F(r['root_gain'])>0 for r in rows);neg=len(rows)-pos
    for r in rows:
        p=F(r['root_gain'])>0;n=len(r['labels'])
        for z in r['labels']:
            X.append(z['state']['features']);Y.append(float(F(z['net'])));W.append(1/n);B.append(1/(n*(pos if p else neg)))
    models={}
    for arm,wt in [('anytime',W),('balanced',B)]:
        model=DecisionTreeRegressor(max_depth=4,min_samples_leaf=12,random_state=33099);model.fit(X,Y,sample_weight=wt);models[arm]=model
    old=[r['root'] for r in rows];model=DecisionTreeRegressor(max_depth=3,min_samples_leaf=3,random_state=32099);model.fit([r['features'] for r in old],[float(F(r['old_gain'])) for r in old]);models['root_gate']=model
    return models

def predict(model,f):
    t=model.tree_;i=0;over=1
    while t.children_left[i]>=0:
        over+=2;i=t.children_left[i] if np.float32(f[t.feature[i]])<=t.threshold[i] else t.children_right[i]
    return float(t.value[i,0,0]),over

def decide(sol,s,arm,models,meta):
    rs,n,f=g.stage(sol,s);base=rs[0][0]
    if arm=='terminal' or len(rs)==1:return base,n,0,0,[]
    if arm=='oracle':
        q,w,i=meta.dp(s);r=meta.trace(s)[i];return r['cell'],n+r['spent'],0,i,[]
    over=0;gates=[]
    if arm=='root_gate':
        pred,h=predict(models[arm],f);over+=h;gates.append([0,pred,h])
        if pred<=0:return base,n,over,0,gates
    for i,r in enumerate(tape(sol,s,arm=='reverse',(rs,n,f))):
        if r['done']:break
        if arm in ('anytime','balanced'):
            pred,h=predict(models[arm],r['features']);over+=h;gates.append([i,pred,h])
            if pred<=0:break
    return r['cell'],n+r['spent'],over,i,gates

def evaluate(task):
    r,models=task;arms={}
    for arm in ARMS:
        sol=g.g.W.Solver(r['k'],r['o'],'uniform',r['seed']);meta=Meta(sol);tree=[];start=time.process_time()
        def walk(s):
            if sol.leaf(s):tree.append(dict(mask=hex(s),label=sol.parts[next(i for i,h in enumerate(sol.labels) if s&h==s)]));return 0,0,0
            a,w,o,i,gates=decide(sol,s,arm,models,meta);tree.append(dict(mask=hex(s),cell=a,work=w,over=o,prefix=i,gates=gates));m=sol.mass(s);vs=[walk(c) for c in sol.children(s,a)];return m+sum(x[0] for x in vs),m*w+sum(x[1] for x in vs),m*o+sum(x[2] for x in vs)
        pair=walk(sol.full);arms[arm]=dict(pair=pair,tree=tree,cpu=time.process_time()-start);meta.close()
    def signature(a):return [(v['mask'],v.get('cell'),v.get('label')) for v in arms[a]['tree']]
    assert signature('lazy')==signature('reverse')
    return dict(root=r,arms=arms,mass=720)

def generate(p,main=32,diag=4):
    used=set()
    for name in ('manifest.json','test_manifest.json','manifest29.json','manifest30.json','manifest31.json'):
        z=json.loads((p/name).read_text());used.update(g.g.G.canonical(r['k'],r['o']) for r in (z if isinstance(z,list) else z['roots']))
    for name in ('dev','main','diagnostic'):
        used.update(g.g.G.canonical(r['k'],r['o']) for r in json.loads((p/f'{name}.json').read_text())['rows'])
    roots=[];screen={}
    for kind,start,num in [('ordinary',71000000,main),('diagnostic',72000000,diag)]:
        count=Counter();accepted=0
        for i in range(4000):
            r=g.root(start+i,kind);status,entry=g.inspect(r,used);count[status]+=1
            if entry is None or (kind=='diagnostic' and status!='positive'):continue
            # Positive diagnostic defined by old two-mode reference, independent of learner.
            roots.append(entry);accepted+=1
            if accepted==num:break
        assert accepted==num;screen[kind]=dict(count);print(kind,screen[kind],flush=True)
    g.g.m.dump(p/'manifest33.json',dict(roots=roots,screen=screen));return roots

def main(p,step,workers,batch):
    if step=='train':
        roots=read_train(p);file=p/'train33.json';rows=json.loads(file.read_text()) if file.exists() else [];assert [r['root'] for r in rows]==roots[:len(rows)]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for r in pool.map(train_job,roots[len(rows):len(rows)+batch]):rows.append(r);g.g.m.dump(file,rows)
        print('trained labels',len(rows),sum(len(r['labels']) for r in rows),flush=True);return
    if step=='screen':generate(p);return
    rows=json.loads((p/'train33.json').read_text());assert len(rows)==227;models=fit(rows);roots=json.loads((p/'manifest33.json').read_text())['roots'];file=p/'receipt33.json';out=json.loads(file.read_text()) if file.exists() else [];assert [r['root'] for r in out]==roots[:len(out)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for row in pool.map(evaluate,[(r,models) for r in roots[len(out):len(out)+batch]]):out.append(row);g.g.m.dump(file,out);print('test',len(out),row['root']['seed'],flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('directory',type=Path);a.add_argument('step',choices=('train','screen','test'));a.add_argument('--workers',type=int,default=4);a.add_argument('--batch',type=int,default=64);p=a.parse_args();main(p.directory,p.step,p.workers,p.batch)
