"""Independent tuple-support replay of GC37 labels, calibration and test trees."""
import argparse,json,hashlib,statistics
from pathlib import Path
from collections import Counter
from functools import lru_cache
from fractions import Fraction as F
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import game_comp37 as m
import verify_game_comp33 as v
import verify_game_comp31 as stages
import verify_game_comp27 as orbit

class Audit(v.Audit):
    def __init__(self,r,prior,d):
        self.u=stages.Audit(r,prior);self.sol=self.u.sol;self.stats=Counter();self.prior=prior;self.d=d
        for name in ('tape','base','halt','oracle'):setattr(self,name,lru_cache(None)(getattr(self,'_tape' if name=='tape' else '_'+name)))
    def stage(self,s):
        rr,n,f,_=self.u.stage(s);return rr[4],n,f
    def eligible(self,s):
        rr,_,_=self.stage(s);return len(rr)>1 and rr[0][2]<1
    def features(self,s):return self.stage(s)[2]+[int(self.prior=='anchor'),1/self.d]
    def pred(self,model,f):
        t=model.tree_;i=0;h=1;f=np.asarray(f,dtype=np.float32)
        while t.children_left[i]>=0:
            h+=2;i=t.children_left[i] if f[t.feature[i]]<=t.threshold[i] else t.children_right[i]
        assert h<=m.H;return t.value[i,:,0],h
    def _halt(self,s):
        rr,n,f=self.stage(s)
        if not self.eligible(s):return rr[0][0],n,0,0
        ts=self.tape(s);h=0
        for i,x in enumerate(ts):
            if i and not x['done'] and x['cell']!=ts[i-1]['cell']:
                pred,_=self.pred(m.FROZEN[0],x['features']+[int(self.prior=='anchor'),1/self.d]);h+=m.H;p=m.FROZEN[1]
                if p is None or pred[0]<=(1+p)*pred[1]:break
        self.stats['halt_checks']+=h//m.H
        return x['cell'],n+x['spent'],h,i
    def cost(self,p):return self.d*p[0]+p[1]+p[2]
    def sum(self,s,a,w,h,future):
        M=self.sol.mass(s);vs=[future(c) for c in dict(self.sol.options(s))[a]]
        return M+sum(x[0] for x in vs),M*w+sum(x[1] for x in vs),M*h+sum(x[2] for x in vs)
    def _base(self,s):
        if self.sol.leaf(s):return 0,0,0
        rr,n,_=self.stage(s);return self.sum(s,rr[0][0],n,0,self.base)
    def _oracle(self,s):
        if self.sol.leaf(s):return 0,0,0,False
        rr,n,_=self.stage(s);out=[(*self.sum(s,rr[0][0],n,0,self.oracle),False)]
        if self.eligible(s):
            a,w,h,i=self.halt(s);out.append((*self.sum(s,a,w,h+1+m.H,self.oracle),True))
        self.stats['oracle_states']+=1;return min(out,key=lambda z:(self.cost(z),z[1]+z[2],z[3]))
    def label(self,s):
        assert self.eligible(s);a,w,h,i=self.halt(s);buy=self.sum(s,a,w,h,self.base);skip=self.base(s);return skip,buy,F(self.cost(skip)-self.cost(buy),self.d*self.sol.mass(s)),i
    def selected(self,seed):
        sol=self.sol;s=sol.root;todo=[s]+[c for _,cs in sol.options(s) for c in cs];seen=set();eligible=set()
        while todo:
            x=todo.pop()
            if x in seen or sol.leaf(x):continue
            seen.add(x)
            if self.eligible(x):eligible.add(x)
            rr,_,_=self.stage(x);todo.extend(dict(sol.options(x))[rr[0][0]])
        return sorted(eligible,key=lambda x:(x!=s,hashlib.sha256(f'37:{seed}:{self.mask(x):x}'.encode()).digest()))[:9]
    def decision(self,s,arm,threshold):
        rr,n,_=self.stage(s);base=rr[0][0];trace=[]
        if arm in ('off','terminal'):return base,n,0,0,trace
        if arm=='lazy':
            ts=self.tape(s);return ts[-1]['cell'],n+ts[-1]['spent'],0,0,trace
        if arm=='oracle':
            if self.oracle(s)[3]:a,w,h,i=self.halt(s);return a,w,h+1+m.H,i,trace
            return base,n,0,0,trace
        if len(rr)==1:return base,n,0,0,trace
        if not self.eligible(s):return base,n,1,0,trace
        if arm=='forced_halt':a,w,h,i=self.halt(s);return a,w,h+1,i,trace
        pred,actual=self.pred(m.MODELS[arm],self.features(s));pred=float(pred[0]);buy=pred>threshold;trace=[pred,buy,actual]
        if buy:a,w,h,i=self.halt(s)
        else:a,w,h,i=base,n,0,0
        return a,w,h+1+m.H,i,trace
    def evaluate(self,arm,t,receipt=None):
        sol=self.sol;lookup=None;seen=set()
        if receipt is not None:
            lookup={tuple(m.W.Solver.ids(int(x['mask'],16))):x for x in receipt['tree']};assert len(lookup)==len(receipt['tree'])
        def walk(s):
            if lookup is not None:
                assert s in lookup and s not in seen;seen.add(s);x=lookup[s]
            if sol.leaf(s):
                if lookup is not None:
                    assert tuple(x['label'])==sol.ps[s[0]] and 'cell' not in x;self.stats['leaves']+=1;self.stats['paths']+=len(s)
                return 0,0,0
            a,w,h,i,tr=self.decision(s,arm,t)
            if lookup is not None:
                assert (a,w,h,i)==(tuple(x['cell']),x['work'],x['over'],x['prefix'])
                assert len(tr)==len(x['gate'])
                if tr:assert abs(tr[0]-x['gate'][0])<1e-12 and tr[1:]==x['gate'][1:]
                self.stats['decisions']+=1
            return self.sum(s,a,w,h,walk)
        p=walk(sol.root)
        if receipt is not None:
            assert list(p)==receipt['pair'] and len(seen)==len(lookup);self.stats['trees']+=1
            if arm=='oracle':assert p==self.oracle(sol.root)[:3] and self.cost(p)<=self.cost(self.base(sol.root));self.stats['oracle_dominance']+=1
        return p
    def close(self):
        for f in ('tape','base','halt','oracle'):getattr(self,f).cache_clear()
        self.u.close()

def train_job(row):
    r=row['root'];counts=Counter()
    for p in m.PRIORS:
        for d in m.DENOMS:
            a=Audit(r,p,d);sol=a.sol;records=[z for z in row['records'] if z['prior']==p and z['denom']==d];selected=a.selected(r['seed'])
            assert [a.mask(s) for s in selected]==[int(z['mask'],16) for z in records]
            for s,z in zip(selected,records):
                skip,buy,net,i=a.label(s);assert (list(skip),list(buy),str(net),i)==(z['skip'],z['buy'],z['net'],z['halt_prefix'])
                assert z['partial']==orbit.known(sol,s) and z['observations']==r['o'] and z['weights']==[sol.w[j] for j in s]
                assert np.allclose(a.features(s),z['features'],rtol=0,atol=1e-12);counts['labels']+=1;counts['positive']+=net>0
            counts.update(a.stats);a.close()
    return dict(counts)

def cal_job(root):
    grid=m.CAL['grid'];sums=[F(0) for _ in grid]
    for p in m.PRIORS:
        for d in m.DENOMS:
            a=Audit(root,p,d);mass=a.sol.mass(a.sol.root)
            for i,g in enumerate(grid):sums[i]+=F(a.cost(a.evaluate(g['arm'],g['threshold'])),d*mass)
            a.close()
    return [str(x) for x in sums]

def test_job(row):
    root=row['root'];counts=Counter()
    for p in m.PRIORS:
        for d in m.DENOMS:
            a=Audit(root,p,d);r=row['reports'][p][str(d)];assert r['mass']==a.sol.mass(a.sol.root)
            if p=='uniform' and d==10000 and root['kind']=='diagnostic':
                _,_,net,_=a.label(a.sol.root);assert net==F(root['diagnostic_net'])>F(1+m.H,d);counts['positive_diagnostics']+=1
            for arm,z in r['arms'].items():
                name=m.CAL['chosen']['arm'] if arm=='calibrated' else arm;t=m.CAL['chosen']['threshold'] if arm=='calibrated' else 0
                a.evaluate(name,t,z)
            counts.update(a.stats);a.close()
    return dict(counts)

def summary(rows):
    out={}
    for kind in ('ordinary','diagnostic'):
        rs=[r for r in rows if r['root']['kind']==kind];out[kind]={}
        for prior in m.PRIORS:
            out[kind][prior]={}
            for d in m.DENOMS:
                vals=[r['reports'][prior][str(d)] for r in rs];result={}
                for arm in m.ARMS:
                    q,w,h=map(statistics.mean,zip(*[[F(x,v['mass']) for x in v['arms'][arm]['pair']] for v in vals]));result[arm]=dict(q=float(q),work=float(w),over=float(h),cost=float(q+(w+h)/d),purchases=sum(bool(x.get('gate')) and x['gate'][1] for v in vals for x in v['arms'][arm]['tree']))
                out[kind][prior][str(d)]=result
    return out

def main(p,step,batch):
    held=m.load_frozen(p);train=json.loads((p/'train37.json').read_text());fit=json.loads((p/'fit37.json').read_text());assert sorted(held)==fit['held'];m.MODELS,meta=m.fit(train,held);assert meta==fit['fit'];m.CAL=fit['calibration'];rows=json.loads((p/'receipt37.json').read_text());tests=json.loads((p/'manifest37.json').read_text())['roots'];assert [r['root'] for r in rows]==tests
    assert len(train)==227 and len(tests)==36 and all(len(r['root']['o'])==7 for r in train) and all(len(r['o'])==8 for r in tests)
    # Every training state of both gates has width seven, hence every test posterior's orbit is disjoint.
    assert all(len(r['observations'])==7 for r in json.loads((p/'fit36.json').read_text())['records'])
    keys=[orbit.canon(r['k'],r['o']) for r in tests];assert len(set(keys))==36 and not {r['seed'] for r in tests}&{r['root']['seed'] for r in train}
    if step=='train':tasks=train;fn=train_job
    elif step=='cal':tasks=[r['root'] for r in train if r['root']['seed'] in held];fn=cal_job
    else:tasks=rows;fn=test_job
    file=p/f'audit37_{step}.json';sha=m.G.sha;hashes={x.name:sha(x) for x in (p/'train37.json',p/'fit37.json',p/'receipt37.json',p/'fit36.json',Path(m.__file__),Path(__file__))};parts=[]
    if file.exists():z=json.loads(file.read_text());assert z['hashes']==hashes;parts=z['parts']
    with ProcessPoolExecutor(max_workers=4) as pool:
        for r in pool.map(fn,tasks[len(parts):len(parts)+batch]):parts.append(r);m.m.g.dump(file,dict(parts=parts,hashes=hashes))
    print(step,len(parts),len(tasks),flush=True)
    if len(parts)!=len(tasks):return
    if step=='cal':
        costs=[str(sum(F(x[i]) for x in parts)/(len(tasks)*4)) for i in range(len(m.CAL['grid']))];assert costs==[x['cost'] for x in m.CAL['grid']];assert min(m.CAL['grid'],key=lambda r:F(r['cost']))==m.CAL['chosen'];print('calibration independently verified',flush=True)
    else:
        counts=Counter()
        for x in parts:counts.update(x)
        print('PASS',dict(counts),flush=True)
        if step=='test':assert counts['trees']==36*4*len(m.ARMS)
    if all((p/f'audit37_{s}.json').exists() for s in ('train','cal','test')):
        pieces={s:json.loads((p/f'audit37_{s}.json').read_text())['parts'] for s in ('train','cal','test')}
        if [len(pieces[s]) for s in ('train','cal','test')]==[227,56,36]:
            cost=[str(sum(F(x[i]) for x in pieces['cal'])/224) for i in range(len(m.CAL['grid']))];assert cost==[x['cost'] for x in m.CAL['grid']]
            counts=Counter()
            for s in ('train','test'):
                for x in pieces[s]:counts.update(x)
            assert counts['labels']==8004 and counts['trees']==1008
            export=p/'verified_dev37.jsonl';export.write_text(''.join(json.dumps(dict(z,group='calibration' if z['seed'] in held else 'fit'),separators=(',',':'))+'\n' for r in train for z in r['records']))
            hashes[export.name]=sha(export);hashes['manifest37.json']=sha(p/'manifest37.json');m.m.g.dump(p/'audit37.json',dict(counts=dict(counts),calibration=m.CAL,summary=summary(rows),sha256=hashes));print('FULL PASS',dict(counts),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('directory',type=Path);ap.add_argument('step',choices=('train','cal','test'));ap.add_argument('--batch',type=int,default=64);p=ap.parse_args();main(p.directory,p.step,p.batch)
