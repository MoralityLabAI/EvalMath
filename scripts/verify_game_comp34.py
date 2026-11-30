"""Independent full-score tape reconstruction and charged stopping recurrence."""
import argparse, json, statistics
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import numpy as np
import game_comp34 as m
import verify_game_comp33 as v
import verify_game_comp31 as stages
import verify_game_comp32 as old
import verify_game_comp27 as orbit

class Audit(v.Audit):
    def __init__(self,r,prior):
        self.u=stages.Audit(r,prior);self.sol=self.u.sol;self.stats=Counter();self.tape=lru_cache(None)(self._tape);self.dp=lru_cache(None)(self._dp);self.values=lru_cache(None)(self._values)
    def schedule(self,s,sc):
        tape=self.tape(s);count=0;prev=None;out=[]
        for i,r in enumerate(tape):
            end=r['done']
            active=not end and (i==0 or sc=='every' or (sc=='boundary' and r['features'][12]!=prev['features'][12]) or (sc=='incumbent' and r['cell']!=prev['cell']) or (sc=='block4' and i%4==0))
            if active:count+=1
            if active or end:out.append((i,count))
            prev=r
        return out
    def _values(self,s,sc,d):
        sol=self.sol;M=sol.mass(s);n=len(sol.options(s));bins=dict(sol.options(s));tape=self.tape(s);rows=[]
        for i,h in self.schedule(s,sc):
            r=tape[i];vs=[self.dp(z,sc,d) for z in bins[r['cell']]]
            rows.append((M+sum(x[0] for x in vs),M*(n+r['spent'])+sum(x[1] for x in vs),M*m.H*h+sum(x[2] for x in vs),i))
        return rows
    def key(self,v,d):return d*v[0]+v[1]+v[2],v[1]+v[2],v[3]
    def _dp(self,s,sc,d):
        self.stats['scalar_states']+=1
        if self.sol.leaf(s):return 0,0,0,-1
        # Backward stopping recursion (stop now, or continue to next allowed check).
        values=self.values(s,sc,d);best=values[-1]
        for z in reversed(values[:-1]):
            if self.key(z,d)<self.key(best,d):best=z
        return best
    def train(self,r):
        sol=self.sol;s=sol.root;tape=self.tape(s);M=sol.mass(s)
        for z in r:
            sc,d=z['schedule'],z['denom'];values=self.values(s,sc,d);assert tuple(z['opt'])==self.dp(s,sc,d);assert len(z['labels'])==len(values)-1
            for j,label in enumerate(z['labels']):
                a=values[j];b=min(values[j+1:],key=lambda x:self.key(x,d));assert label['index']==a[3] and label['stop']==list(a[:3]) and label['cont']==list(b[:3]);assert F(label['net'])==F(self.key(a,d)[0]-self.key(b,d)[0],M*d);assert np.allclose(label['features'],tape[a[3]]['features'],rtol=0,atol=1e-12);self.stats['training_labels']+=1
    def replay(self,report,prior,models):
        sol=self.sol;assert sol.mass(sol.root)==report['mass']
        for ds,arms in report['reports'].items():
            d=int(ds)
            for arm,rec in arms.items():
                lookup={tuple(m.g.g.g.W.Solver.ids(int(x['mask'],16))):x for x in rec['tree']};seen=set();assert len(lookup)==len(rec['tree'])
                def walk(s):
                    assert s in lookup and s not in seen;seen.add(s);x=lookup[s]
                    if sol.leaf(s):
                        assert tuple(x['label'])==sol.ps[s[0]] and 'cell' not in x;self.stats['leaves']+=1;self.stats['paths']+=len(s);return 0,0,0
                    ts=self.tape(s);n=len(sol.options(s));over=0;i=0;checks=[]
                    if arm=='lazy':i=len(ts)-1
                    elif arm.startswith('opt_'):
                        sc=arm[4:];i=self.dp(s,sc,d)[3];over=m.H*dict(self.schedule(s,sc))[i]
                    elif arm!='terminal':
                        for i,h in self.schedule(s,arm):
                            if ts[i]['done']:break
                            tree=models[arm].tree_;j=0;actual=1;f=ts[i]['features']+[int(prior=='anchor'),1/d]
                            while tree.children_left[j]>=0:
                                actual+=2;j=tree.children_left[j] if np.float32(f[tree.feature[j]])<=tree.threshold[j] else tree.children_right[j]
                            pred=float(tree.value[j,0,0]);checks.append([i,pred,actual]);over+=m.H
                            if pred<=0:break
                    state=ts[i];cell=state['cell'];w=n+state['spent'];assert (cell,w,over,i)==(tuple(x['cell']),x['work'],x['over'],x['prefix']);assert len(checks)==len(x['checks'])
                    for a,b in zip(checks,x['checks']):assert a[0]==b[0] and a[2]==b[2] and abs(a[1]-b[1])<1e-12
                    self.stats['gate_checks']+=len(checks);self.stats['decisions']+=1;M=sol.mass(s);vs=[walk(z) for z in dict(sol.options(s))[cell]];pair=(M+sum(v[0] for v in vs),M*w+sum(v[1] for v in vs),M*over+sum(v[2] for v in vs))
                    if arm.startswith('opt_'):assert pair==self.dp(s,arm[4:],d)[:3]
                    return pair
                assert list(walk(sol.root))==rec['pair'] and len(seen)==len(lookup);self.stats['trees']+=1
            # Mathematical dominance of incumbent checks over every and boundary.
            for sc in ('every','boundary'):
                assert self.key(self.dp(sol.root,'incumbent',d),d)[0]<=self.key(self.dp(sol.root,sc,d),d)[0]
                self.stats['dominance_checks']+=1
    def close(self):self.tape.cache_clear();self.dp.cache_clear();self.values.cache_clear();self.u.close()

def job(task):
    root,train,report,models=task;counts=Counter(roots=1)
    for prior in m.PRIORS:
        u=Audit(root,prior);assert len(u.sol.root)==720
        if train:u.train([r for r in train['rows'] if r['prior']==prior])
        if report:u.replay(report['reports'][prior],prior,models)
        counts.update(u.stats);u.close()
    if report:
        a=old.Audit(root);a.root_label(root);a.close()
    return dict(counts)

def summarize(rows):
    result={}
    for kind in ('ordinary','diagnostic'):
        rr=[r['reports'] for r in rows if r['root']['kind']==kind];result[kind]={}
        for prior in m.PRIORS:
            result[kind][prior]={}
            for d in m.DENOMS:
                out={};rs=[r[prior] for r in rr]
                for arm in m.ARMS:
                    vals=[r['reports'][str(d)][arm] for r in rs];q,w,h=map(statistics.mean,zip(*[[F(v,r['mass']) for v in v['pair']] for r,v in zip(rs,vals)]));cost=q+(w+h)/d
                    gains=[F(d*(r['reports'][str(d)]['lazy']['pair'][0]-v['pair'][0])+sum(r['reports'][str(d)]['lazy']['pair'][1:])-sum(v['pair'][1:]),d*r['mass']) for r,v in zip(rs,vals)]
                    out[arm]=dict(q=float(q),work=float(w),overhead=float(h),cost=float(cost),cpu=sum(v['cpu'] for v in vals),root_purchases=sum(v['tree'][0]['prefix']>0 for v in vals),checks=sum(len(x.get('checks',[])) for v in vals for x in v['tree']),wins_ties_losses=[sum(x>0 for x in gains),sum(x==0 for x in gains),sum(x<0 for x in gains)])
                result[kind][prior][str(d)]=out
    return result

def main(p,workers,batch):
    train=json.loads((p/'train34.json').read_text());tests=json.loads((p/'manifest34.json').read_text())['roots'];rows=json.loads((p/'receipt34.json').read_text());assert [r['root'] for r in train]==m.dev_roots(p) and [r['root'] for r in rows]==tests
    roots=[r['root'] for r in train]+tests;keys=[orbit.canon(r['k'],r['o']) for r in roots];assert len(set(keys))==len(roots)==len({r['seed'] for r in roots})==60
    for r in roots:assert sorted(sum(x<0 for x in row) for row in r['k'])==[3,5]
    for name in ('manifest.json','test_manifest.json','manifest29.json','manifest30.json','manifest31.json','manifest33.json','dev.json','main.json','diagnostic.json'):
        z=json.loads((p/name).read_text());rs=z if isinstance(z,list) else z.get('roots',z.get('rows'));assert not set(keys[len(train):])&{orbit.canon(r['k'],r['o']) for r in rs}
    models=m.fit(train);tasks=[(r['root'],r,None,models) for r in train]+[(r['root'],None,r,models) for r in rows];file=p/'audit_partial34.json';sha=m.g.g.g.m.sha;hashes={x.name:sha(x) for x in (p/'train34.json',p/'receipt34.json',p/'manifest34.json',Path(m.__file__),Path(__file__))}
    if file.exists():saved=json.loads(file.read_text());assert saved['sha256']==hashes;parts=saved['parts']
    else:parts=[]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for x in pool.map(job,tasks[len(parts):len(parts)+batch]):
            parts.append(x);m.dump(file,dict(sha256=hashes,parts=parts));print('audit',len(parts),len(tasks),flush=True)
    if len(parts)<len(tasks):return
    counts=Counter()
    for c in parts:counts.update(c)
    assert counts['training_labels']==sum(len(z['labels']) for r in train for z in r['rows']) and counts['trees']==28*2*2*len(m.ARMS)
    export=p/'verified_dev34.jsonl';export.write_text(''.join(json.dumps(dict(seed=r['root']['seed'],task=dict(partial=r['root']['k'],observations=r['root']['o'],check_work=m.H,prior='specified per row; uniform or GC26 anchor'),target=r['rows']),separators=(',',':'))+'\n' for r in train));hashes[export.name]=sha(export)
    m.dump(p/'audit34.json',dict(counts=dict(counts),root_orbits=len(keys),summary=summarize(rows),sha256=hashes));print('PASS',dict(counts),flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('directory',type=Path);a.add_argument('--workers',type=int,default=4);a.add_argument('--batch',type=int,default=20);p=a.parse_args();main(p.directory,p.workers,p.batch)
