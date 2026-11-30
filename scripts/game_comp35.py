"""Separate initiation from halting on GC33's deterministic anytime tape."""
import argparse, hashlib, json, statistics, time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import numpy as np
from sklearn.tree import DecisionTreeRegressor
import game_comp33 as g
import game_comp34 as old
H=5; PRIORS=old.PRIORS; DENOMS=old.DENOMS; SCHEDULES=('root','incumbent')
ARMS=('terminal','lazy','learn_root','learn_incumbent','paid_root','paid_incumbent','free_root','free_incumbent')
W=g.g.g.W; G=g.g.g.G; dump=old.dump

def allowed(ts,sc):
    """Entry fee at 0; following checks only on incumbent changes; final automatic."""
    assert sc in SCHEDULES
    if len(ts)==1:return [(0,0)]
    out=[(0,1)];k=1
    for i,r in enumerate(ts[1:],1):
        if r['done']:out.append((i,k))
        elif sc=='incumbent' and r['cell']!=ts[i-1]['cell']:
            k+=1;out.append((i,k))
    return out

class Meta:
    def __init__(self,sol):
        self.sol=sol
        for f in ('stage','tape','values','dp'):setattr(self,f,lru_cache(None)(getattr(self,f)))
    def stage(self,s):return g.g.stage(self.sol,s)
    def tape(self,s):return list(g.tape(self.sol,s,prepared=self.stage(s)))
    @staticmethod
    def key(v,d):return (d*v[0]+v[1]+v[2],v[1]+v[2],v[3])
    def values(self,s,sc,d,free):
        sol=self.sol;m=sol.mass(s);n=self.stage(s)[1];ts=self.tape(s);cache={};out=[]
        for i,k in allowed(ts,sc):
            r=ts[i];a=r['cell']
            if a not in cache:
                vs=[self.dp(c,sc,d,free) for c in sol.children(s,a)]
                cache[a]=(m+sum(x[0] for x in vs),m*n+sum(x[1] for x in vs),sum(x[2] for x in vs))
            q,w,h=cache[a];out.append((q,w+m*r['spent'],h+m*H*(0 if i==0 and free else k),i))
        return out
    def dp(self,s,sc,d,free):
        if self.sol.leaf(s):return 0,0,0,-1
        return min(self.values(s,sc,d,free),key=lambda v:self.key(v,d))
    def labels(self,s,sc,d):
        vals=self.values(s,sc,d,False);ts=self.tape(s);M=self.sol.mass(s);out=[]
        if len(vals)==1:return out
        for j,v in enumerate(vals[:-1]):
            best=min(vals[j+1:],key=lambda x:self.key(x,d));i=v[3]
            net=F(self.key(v,d)[0]-self.key(best,d)[0],M*d)
            out.append(dict(index=i,features=ts[i]['features'][:11] if i==0 else ts[i]['features'],stop=list(v[:3]),cont=list(best[:3]),net=str(net)))
        return out
    def close(self):
        for f in ('stage','tape','values','dp'):getattr(self,f).cache_clear()
        self.sol.clear()

def states(sol,meta):
    """Root plus up to four distinct ambiguous tied-finalist descendants from fixed policies."""
    root=sol.full;seen=set();eligible=set()
    for full in (False,True):
        todo=[root];visited=set()
        while todo:
            s=todo.pop()
            if s in visited or sol.leaf(s):continue
            visited.add(s);rs,n,f=meta.stage(s)
            if s!=root and len(rs)>1:eligible.add(s)
            a=meta.tape(s)[-1]['cell'] if full and len(rs)>1 else rs[0][0]
            todo.extend(sol.children(s,a))
    return [root]+sorted(eligible,key=lambda s:hashlib.sha256(f'{sol.seed}:{s:x}'.encode()).digest())[:4]

def train_one(r):
    records=[]
    for prior in PRIORS:
        sol=W.Solver(r['k'],r['o'],prior,r['seed']);meta=Meta(sol)
        for s in states(sol,meta):
            labels=[]
            for sc in SCHEDULES:
                for d in DENOMS:
                    labels.append(dict(schedule=sc,denom=d,labels=meta.labels(s,sc,d)))
            records.append(dict(seed=r['seed'],prior=prior,mask=hex(s),partial=G.known(sol,s),observations=r['o'],weights=[sol.w[i] for i in sol.ids(s)],rows=labels))
        meta.close()
    return dict(root=r,records=records)

def generate(p):
    used=set()
    for name in ('manifest.json','test_manifest.json','manifest29.json','manifest30.json','manifest31.json','manifest33.json','manifest34.json','dev.json','main.json','diagnostic.json'):
        z=json.loads((p/name).read_text());rs=z if isinstance(z,list) else z.get('roots',z.get('rows'));used.update(G.canonical(r['k'],r['o']) for r in rs)
    roots=[];screen={}
    for kind,off,quota in [('ordinary',75000000,24),('diagnostic',76000000,4)]:
        counts=Counter();accepted=0
        for i in range(8000):
            status,r=g.g.inspect(g.g.root(off+i,kind),used);counts[status]+=1
            if r is None or (kind=='diagnostic' and status!='positive'):continue
            roots.append(r);accepted+=1
            if accepted==quota:break
        assert accepted==quota;screen[kind]=dict(counts);print(kind,screen[kind],flush=True)
    dump(p/'manifest35.json',dict(roots=roots,screen=screen));return roots

def filter_records(records,tests):
    buckets=defaultdict(set)
    for r in records:buckets[G.invariant(r['partial'],r['observations'])].add(G.canonical(r['partial'],r['observations']))
    # Root tasks have fixed support; only compare descendants if their invariant matches.
    bad=set();counts=Counter()
    for r in tests:
        sol=W.Solver(r['k'],r['o'],'uniform',r['seed']);todo=[sol.full];seen=set()
        while todo:
            s=todo.pop()
            if s in seen or sol.leaf(s):continue
            seen.add(s);counts['reachable']+=1;k=G.known(sol,s);i=G.invariant(k,r['o'])
            if i in buckets:
                counts['comparisons']+=1;key=G.canonical(k,r['o'])
                if key in buckets[i]:bad.add(key)
            for _,cs in sol.opts(s):todo.extend(cs)
        sol.clear()
    keep=[r for r in records if G.canonical(r['partial'],r['observations']) not in bad];counts['removed']=len(records)-len(keep);counts['bad_orbits']=len(bad)
    return keep,dict(counts)

def fit(records):
    models={}
    for sc,kind in [('root','entry'),('incumbent','entry'),('incumbent','halt')]:
        rows=[]
        for r in records:
            for row in r['rows']:
                if row['schedule']!=sc:continue
                for z in row['labels']:
                    if (z['index']==0)!=(kind=='entry'):continue
                    rows.append((r['seed'],z['features']+[int(r['prior']=='anchor'),1/row['denom']],float(F(z['net']))))
        cnt=Counter(seed for seed,_,_ in rows);assert rows
        model=DecisionTreeRegressor(max_depth=2,min_samples_leaf=8,random_state=35099)
        model.fit([f for _,f,_ in rows],[v for _,_,v in rows],sample_weight=[1/cnt[s] for s,_,_ in rows]);models[sc+'_'+kind]=model
    return models

def decide(sol,s,prior,d,arm,models,meta):
    rs,n,f=g.g.stage(sol,s);base=rs[0][0]
    if arm=='terminal' or len(rs)==1:return base,n,0,0,[]
    if arm.startswith(('paid_','free_')):
        mode,sc=arm.split('_');free=mode=='free';i=meta.dp(s,sc,d,free)[3];ts=meta.tape(s);k=dict(allowed(ts,sc))[i]
        return ts[i]['cell'],n+ts[i]['spent'],0 if free and i==0 else H*k,i,[]
    checks=[];over=0;sc=arm.removeprefix('learn_')
    if arm.startswith('learn_'):
        pred,h=g.predict(models[sc+'_entry'],f+[int(prior=='anchor'),1/d]);assert h<=H;over+=H;checks.append([0,pred,h])
        if pred<=0:return base,n,over,0,checks
    prev=None
    for i,r in enumerate(g.tape(sol,s,prepared=(rs,n,f))):
        if arm=='learn_incumbent' and i and not r['done'] and r['cell']!=prev['cell']:
            pred,h=g.predict(models['incumbent_halt'],r['features']+[int(prior=='anchor'),1/d]);assert h<=H;over+=H;checks.append([i,pred,h])
            if pred<=0:break
        prev=r
    return r['cell'],n+r['spent'],over,i,checks

def test_one(task):
    root,models=task;out={}
    for prior in PRIORS:
        shared=W.Solver(root['k'],root['o'],prior,root['seed']);meta=Meta(shared);mass=shared.mass(shared.full);reports={}
        for d in DENOMS:
            arms={}
            for arm in ARMS:
                sol=shared if arm.startswith(('paid_','free_')) else W.Solver(root['k'],root['o'],prior,root['seed']);tree=[];start=time.process_time()
                def walk(s):
                    if sol.leaf(s):tree.append(dict(mask=hex(s),label=sol.parts[next(i for i,h in enumerate(sol.labels) if s&h==s)]));return 0,0,0
                    a,w,h,i,checks=decide(sol,s,prior,d,arm,models,meta);tree.append(dict(mask=hex(s),cell=a,work=w,over=h,prefix=i,checks=checks));vs=[walk(c) for c in sol.children(s,a)];M=sol.mass(s);return M+sum(v[0] for v in vs),M*w+sum(v[1] for v in vs),M*h+sum(v[2] for v in vs)
                pair=walk(sol.full);arms[arm]=dict(pair=pair,tree=tree,cpu=time.process_time()-start)
                if arm.startswith(('paid_','free_')):assert pair==meta.dp(sol.full,arm.split('_')[1],d,arm.startswith('free_'))[:3]
                else:sol.clear()
            reports[str(d)]=arms
        out[prior]=dict(mass=mass,reports=reports);meta.close()
    return dict(root=root,reports=out)

def main(p,step,batch,workers):
    if step=='screen':generate(p);return
    if step=='filter':
        train=json.loads((p/'train35.json').read_text());assert len(train)==227;tests=json.loads((p/'manifest35.json').read_text())['roots'];records,split=filter_records([r for x in train for r in x['records']],tests);dump(p/'retained35.json',dict(records=records,split=split));print('split',len(records),split,flush=True);return
    if step=='train':roots=g.read_train(p);file=p/'train35.json';tasks=roots;fn=train_one
    else:
        roots=json.loads((p/'manifest35.json').read_text())['roots'];file=p/'receipt35.json';models=fit(json.loads((p/'retained35.json').read_text())['records']);tasks=[(r,models) for r in roots];fn=test_one
    rows=json.loads(file.read_text()) if file.exists() else [];assert [r['root'] for r in rows]==roots[:len(rows)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for row in pool.map(fn,tasks[len(rows):len(rows)+batch]):rows.append(row);dump(file,rows)
    print(step,len(rows),len(roots),flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('directory',type=Path);a.add_argument('step',choices=('train','screen','filter','test'));a.add_argument('--batch',type=int,default=32);a.add_argument('--workers',type=int,default=4);p=a.parse_args();main(p.directory,p.step,p.batch,p.workers)
