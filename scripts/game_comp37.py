"""Policy-conditional initiation with a frozen GC36 halting gate."""
import argparse,json,hashlib,time,statistics
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import numpy as np
from sklearn.tree import DecisionTreeRegressor
import game_comp36 as m
W,G=m.W,m.G
PRIORS=m.PRIORS;DENOMS=m.DENOMS;H=5
ARMS=('terminal','lazy','forced_halt','raw','balanced','calibrated','oracle')
FROZEN=MODELS=CAL=None


def load_frozen(p):
    global FROZEN
    f=json.loads((p/'fit36.json').read_text()); models,cal,held=m.train_models(f['records']);assert cal==f['calibration'] and held==f['held']
    FROZEN=(models['halt'],cal['halt']['chosen']);return set(held)

class Engine:
    def __init__(self,r,prior,d):
        self.sol=W.Solver(r['k'],r['o'],prior,r['seed']);self.prior=prior;self.d=d
        for f in ('stage','halt','baseline','oracle'):setattr(self,f,lru_cache(None)(getattr(self,f)))
    def stage(self,s):return m.g.g.g.stage(self.sol,s)
    def eligible(self,s):
        rr,n,f=self.stage(s);return len(rr)>1 and rr[0][2]<self.sol.mass(s)
    def feature(self,s):return self.stage(s)[2]+[int(self.prior=='anchor'),1/self.d]
    def halt(self,s):
        rr,n,f=self.stage(s);base=rr[0][0]
        if not self.eligible(s):return base,n,0,0
        prev=None;h=0
        for i,r in enumerate(m.g.g.tape(self.sol,s,prepared=(rr,n,f))):
            if i and not r['done'] and r['cell']!=prev['cell']:
                buy,actual,_=m.predict(FROZEN[0],r['features']+[int(self.prior=='anchor'),1/self.d],FROZEN[1]);assert actual<=H;h+=H
                if not buy:break
            prev=r
        return r['cell'],n+r['spent'],h,i
    def local(self,s,buy):
        rr,n,_=self.stage(s)
        return self.halt(s) if buy else (rr[0][0],n,0,0)
    def combine(self,s,a,w,h,future):
        M=self.sol.mass(s);vs=[future(c) for c in self.sol.children(s,a)]
        return (M+sum(v[0] for v in vs),M*w+sum(v[1] for v in vs),M*h+sum(v[2] for v in vs))
    def baseline(self,s):
        if self.sol.leaf(s):return (0,0,0)
        a,w,h,_=self.local(s,False);return self.combine(s,a,w,h,self.baseline)
    def label(self,s):
        assert self.eligible(s)
        a,w,h,i=self.halt(s);buy=self.combine(s,a,w,h,self.baseline);skip=self.baseline(s);M=self.sol.mass(s)
        gain=F(self.cost(skip)-self.cost(buy),M*self.d)
        return dict(skip=skip,buy=buy,net=str(gain),features=self.feature(s),halt_prefix=i)
    def cost(self,p):return self.d*p[0]+p[1]+p[2]
    def oracle(self,s):
        if self.sol.leaf(s):return 0,0,0,False
        a,w,h,_=self.local(s,False);skip=self.combine(s,a,w,h,self.oracle);out=[(*skip,False)]
        if self.eligible(s):
            a,w,h,_=self.halt(s);out.append((*self.combine(s,a,w,h+1+H,self.oracle),True))
        return min(out,key=lambda v:(self.cost(v),v[1]+v[2],v[3]))
    def close(self):
        for f in ('stage','halt','baseline','oracle'):getattr(self,f).cache_clear()
        self.sol.clear()

def collect(r):
    records=[]
    for prior in PRIORS:
        # Selection independent of prices/labels: root and up to eight eligible descendants
        # on terminal trees starting after every informative first query.
        e=Engine(r,prior,DENOMS[0]);sol=e.sol;s=sol.full;todo=[s]+[c for _,cs in sol.opts(s) for c in cs];seen=set();eligible=set()
        while todo:
            x=todo.pop()
            if x in seen or sol.leaf(x):continue
            seen.add(x)
            if e.eligible(x):eligible.add(x)
            a,_,_,_=e.local(x,False);todo.extend(sol.children(x,a))
        selected=sorted(eligible,key=lambda x:(x!=s,hashlib.sha256(f'37:{r["seed"]}:{x:x}'.encode()).digest()))[:9]
        e.close()
        for d in DENOMS:
            e=Engine(r,prior,d);sol=e.sol
            for x in selected:
                z=e.label(x);records.append(dict(seed=r['seed'],prior=prior,denom=d,mask=hex(x),partial=G.known(sol,x),observations=r['o'],weights=[sol.w[i] for i in sol.ids(x)],**z))
            e.close()
    return dict(root=r,records=records)

def fit(rows,held):
    rows=[z for r in rows for z in r['records'] if r['root']['seed'] not in held];groups=Counter(r['seed'] for r in rows);mass=Counter()
    for r in rows:mass[F(r['net'])>0]+=1/groups[r['seed']]
    X=[r['features'] for r in rows];Y=[float(F(r['net'])) for r in rows];models={}
    for name in ('raw','balanced'):
        weights=[1/groups[r['seed']]/(mass[F(r['net'])>0] if name=='balanced' else 1) for r in rows]
        t=DecisionTreeRegressor(max_depth=2,min_samples_leaf=8,random_state=37099);t.fit(X,Y,sample_weight=weights);models[name]=t
    return models,dict(records=len(rows),positive=sum(y>0 for y in Y),groups=len(groups))

def decide(e,s,arm,threshold=0):
    rr,n,f=e.stage(s);base=rr[0][0];trace=[]
    if arm=='terminal':return base,n,0,0,trace
    if arm=='lazy':a,w,_=m.g.g.g.lazy(e.sol,rr);return a,n+w,0,0,trace
    if arm=='oracle':buy=e.oracle(s)[3];a,w,h,i=e.local(s,buy);return a,w,h+(1+H if buy else 0),i,trace
    if arm=='off':return base,n,0,0,trace
    if len(rr)==1:return base,n,0,0,trace
    # Only charge the simple all-terminal comparison, not signature hashing.
    if not e.eligible(s):return base,n,1,0,trace
    if arm=='forced_halt':a,w,h,i=e.halt(s);return a,w,h+1,i,trace
    pred,actual=m.g.g.predict(MODELS[arm],e.feature(s));assert actual<=H
    buy=pred>threshold;trace=[pred,buy,actual];a,w,h,i=e.local(s,buy)
    return a,w,h+1+H,i,trace

def evaluate_arm(e,arm,threshold=0,tree=False):
    sol=e.sol;rows=[]
    def walk(s):
        if sol.leaf(s):
            if tree:rows.append(dict(mask=hex(s),label=sol.parts[next(i for i,h in enumerate(sol.labels) if s&h==s)]))
            return (0,0,0)
        a,w,h,i,tr=decide(e,s,arm,threshold)
        if tree:rows.append(dict(mask=hex(s),cell=a,work=w,over=h,prefix=i,gate=tr))
        return e.combine(s,a,w,h,walk)
    start=time.process_time();v=walk(sol.full)
    return dict(pair=v,tree=rows,cpu=time.process_time()-start)

def cal_job(root):
    grid=[('off',0)]+[(a,t) for a in ('raw','balanced') for t in (0,.001,.005,.02)]
    sums=[F(0) for _ in grid]
    for prior in PRIORS:
        for d in DENOMS:
            e=Engine(root,prior,d)
            for j,(arm,t) in enumerate(grid):
                p=evaluate_arm(e,arm,t)['pair'];sums[j]+=F(e.cost(p),d*e.sol.mass(e.sol.full))
            e.close()
    return [str(x) for x in sums]

def calibrate(rows,held):
    roots=[r['root'] for r in rows if r['root']['seed'] in held];grid=[('off',0)]+[(a,t) for a in ('raw','balanced') for t in (0,.001,.005,.02)]
    with ProcessPoolExecutor(max_workers=4) as pool:parts=list(pool.map(cal_job,roots))
    results=[dict(arm=a,threshold=t,cost=str(sum(F(p[j]) for p in parts)/(len(roots)*4))) for j,(a,t) in enumerate(grid)]
    for r in results:print('cal',r['arm'],r['threshold'],float(F(r['cost'])),flush=True)
    best=min(results,key=lambda r:F(r['cost']));return dict(grid=results,chosen=best,groups=len(roots))

def generate(p):
    # Fresh width-eight test avoids task-orbit overlap with every frozen width-seven training descendant.
    used=set()
    for name in ('manifest.json','test_manifest.json','manifest29.json','manifest30.json','manifest31.json','manifest33.json','manifest34.json','manifest35.json','manifest36.json','dev.json','main.json','diagnostic.json'):
        z=json.loads((p/name).read_text());rs=z if isinstance(z,list) else z.get('roots',z.get('rows'));used.update(G.canonical(r['k'],r['o']) for r in rs if len(r['o'])==8)
    out=[];stats=Counter()
    for i in range(32):
        r=m.g.g.g.g.root(79000000+i,8,(5,3),'ordinary');key=G.canonical(r['k'],r['o']);assert key not in used;used.add(key);out.append(r)
    for i in range(4000):
        r=m.g.g.g.g.root(80000000+i,8,(5,3),'diagnostic');stats['proposals']+=1;e=Engine(r,'uniform',DENOMS[0]);s=e.sol.full
        if e.sol.leaf(s):stats['terminal']+=1;e.close();continue
        if not e.eligible(s):stats['ineligible']+=1;e.close();continue
        z=e.label(s);e.close()
        # Exact positive realized one-shot gain including purchase fee, independent of fitted initiation.
        if F(z['net'])<=F(1+H,DENOMS[0]):stats['nonpositive']+=1;continue
        key=G.canonical(r['k'],r['o'])
        if key in used:stats['overlap']+=1;continue
        used.add(key);r['diagnostic_net']=z['net'];out.append(r);stats['positive']+=1;print('diagnostic',i,z['net'],flush=True)
        if stats['positive']==4:break
    assert stats['positive']==4,stats
    m.g.dump(p/'manifest37.json',dict(roots=out,screen=dict(stats)))

def test(r):
    reports={}
    for prior in PRIORS:
        reports[prior]={}
        for d in DENOMS:
            arms={}
            for arm in ARMS:
                e=Engine(r,prior,d);name=CAL['chosen']['arm'] if arm=='calibrated' else arm;t=CAL['chosen']['threshold'] if arm=='calibrated' else 0
                arms[arm]=evaluate_arm(e,name,t,True);mass=e.sol.mass(e.sol.full);e.close()
            reports[prior][str(d)]=dict(mass=mass,arms=arms)
    return dict(root=r,reports=reports)

def main(p,step,batch):
    global MODELS,CAL
    held=load_frozen(p)
    if step=='train':
        roots=m.g.g.read_train(p);file=p/'train37.json';rows=json.loads(file.read_text()) if file.exists() else [];assert [r['root'] for r in rows]==roots[:len(rows)]
        with ProcessPoolExecutor(max_workers=4) as pool:
            for r in pool.map(collect,roots[len(rows):len(rows)+batch]):rows.append(r);m.g.dump(file,rows)
        print('train',len(rows),sum(len(r['records']) for r in rows),flush=True);return
    if step=='screen':generate(p);return
    rows=json.loads((p/'train37.json').read_text());assert len(rows)==227
    MODELS,meta=fit(rows,held)
    if step=='calibrate':
        CAL=calibrate(rows,held);m.g.dump(p/'fit37.json',dict(calibration=CAL,fit=meta,held=sorted(held)));return
    CAL=json.loads((p/'fit37.json').read_text())['calibration'];roots=json.loads((p/'manifest37.json').read_text())['roots'];file=p/'receipt37.json';out=json.loads(file.read_text()) if file.exists() else [];assert [r['root'] for r in out]==roots[:len(out)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for r in pool.map(test,roots[len(out):len(out)+batch]):out.append(r);m.g.dump(file,out)
    print('test',len(out),len(roots),flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('directory',type=Path);a.add_argument('step',choices=('train','screen','calibrate','test'));a.add_argument('--batch',type=int,default=64);p=a.parse_args();main(p.directory,p.step,p.batch)
