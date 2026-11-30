"""Independent tuple-posterior audit of initiation/halting labels and full trees."""
import argparse, hashlib, json, statistics
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import numpy as np
import game_comp35 as m
import verify_game_comp33 as v
import verify_game_comp31 as stages
import verify_game_comp27 as orbit
import verify_game_comp32 as old

class Audit(v.Audit):
    def __init__(self,r,prior):
        self.u=stages.Audit(r,prior);self.sol=self.u.sol;self.stats=Counter()
        self.tape=lru_cache(None)(self._tape);self.dp=lru_cache(None)(self._dp);self.values=lru_cache(None)(self._values)
    def schedule(self,s,sc):
        ts=self.tape(s);visits=0;out=[]
        for i,x in enumerate(ts):
            if x['done']:out.append((i,visits));break
            if i==0 or (sc=='incumbent' and x['cell']!=ts[i-1]['cell']):
                visits+=1;out.append((i,visits))
        return out
    def _values(self,s,sc,d,free):
        sol=self.sol;M=sol.mass(s);n=len(sol.options(s));ts=self.tape(s);bins=dict(sol.options(s));out=[]
        for i,k in self.schedule(s,sc):
            x=ts[i];vs=[self.dp(c,sc,d,free) for c in bins[x['cell']]]
            out.append((M+sum(z[0] for z in vs),M*(n+x['spent'])+sum(z[1] for z in vs),M*m.H*(0 if i==0 and free else k)+sum(z[2] for z in vs),i))
        return out
    @staticmethod
    def key(v,d):return (d*v[0]+v[1]+v[2],v[1]+v[2],v[3])
    def _dp(self,s,sc,d,free):
        self.stats['scalar_states']+=1
        if self.sol.leaf(s):return 0,0,0,-1
        vals=self.values(s,sc,d,free);best=vals[-1]
        for x in reversed(vals[:-1]):
            if self.key(x,d)<self.key(best,d):best=x
        return best
    def sample(self,seed):
        sol=self.sol;root=sol.root;selected=set()
        for full in (False,True):
            seen=set();todo=[root]
            while todo:
                s=todo.pop()
                if s in seen or sol.leaf(s):continue
                seen.add(s);ts=self.tape(s)
                if s!=root and len(ts)>1:selected.add(s)
                a=ts[-1 if full else 0]['cell'];todo.extend(dict(sol.options(s))[a])
        return [root]+sorted(selected,key=lambda s:hashlib.sha256(f'{seed}:{self.mask(s):x}'.encode()).digest())[:4]
    def labels(self,root,records):
        sol=self.sol;selected=self.sample(root['seed']);assert [self.mask(s) for s in selected]==[int(r['mask'],16) for r in records]
        for s,r in zip(selected,records):
            assert r['partial']==orbit.known(sol,s) and r['observations']==root['o'] and r['weights']==[sol.w[i] for i in s]
            ts=self.tape(s);M=sol.mass(s);assert [(z['schedule'],z['denom']) for z in r['rows']]==[(sc,d) for sc in m.SCHEDULES for d in m.DENOMS]
            for row in r['rows']:
                sc,d=row['schedule'],row['denom'];vs=self.values(s,sc,d,False);assert len(row['labels'])==len(vs)-1
                for j,label in enumerate(row['labels']):
                    q=vs[j];b=min(vs[j+1:],key=lambda z:self.key(z,d));i=q[3]
                    assert label['index']==i and label['stop']==list(q[:3]) and label['cont']==list(b[:3]);assert F(label['net'])==F(self.key(q,d)[0]-self.key(b,d)[0],M*d)
                    expected=ts[i]['features'][:11] if i==0 else ts[i]['features'];assert np.allclose(label['features'],expected,atol=1e-12,rtol=0)
                    self.stats['labels']+=1;self.stats['positive_labels']+=F(label['net'])>0
            self.stats['records']+=1
    def model_check(self,model,features):
        t=model.tree_;i=0;h=1;f=np.asarray(features,dtype=np.float32)
        while t.children_left[i]>=0:
            h+=2;i=t.children_left[i] if f[t.feature[i]]<=t.threshold[i] else t.children_right[i]
        val=float(t.value[i,0,0]);assert h<=m.H
        return val,h
    def replay(self,report,prior,models):
        sol=self.sol;assert report['mass']==sol.mass(sol.root)
        for ds,arms in report['reports'].items():
            d=int(ds);assert set(arms)==set(m.ARMS)
            for arm,rec in arms.items():
                lookup={tuple(m.W.Solver.ids(int(x['mask'],16))):x for x in rec['tree']};seen=set();assert len(lookup)==len(rec['tree'])
                def walk(s):
                    assert s in lookup and s not in seen;seen.add(s);x=lookup[s]
                    if sol.leaf(s):
                        assert tuple(x['label'])==sol.ps[s[0]] and 'cell' not in x;self.stats['leaves']+=1;self.stats['paths']+=len(s);return 0,0,0
                    ts=self.tape(s);i=0;h=0;checks=[];n=len(sol.options(s))
                    if len(ts)>1:
                        if arm=='lazy':i=len(ts)-1
                        elif arm.startswith(('paid_','free_')):
                            mode,sc=arm.split('_');free=mode=='free';i=self.dp(s,sc,d,free)[3];h=m.H*(0 if free and i==0 else dict(self.schedule(s,sc))[i])
                        elif arm.startswith('learn_'):
                            sc=arm.split('_')[1];f=ts[0]['features'][:11]+[int(prior=='anchor'),1/d];pred,depth=self.model_check(models[sc+'_entry'],f);h=m.H;checks.append([0,pred,depth])
                            if pred>0:
                                for i,k in self.schedule(s,sc)[1:]:
                                    if ts[i]['done']:break
                                    f=ts[i]['features']+[int(prior=='anchor'),1/d];pred,depth=self.model_check(models['incumbent_halt'],f);h+=m.H;checks.append([i,pred,depth])
                                    if pred<=0:break
                    a=ts[i]['cell'];w=n+ts[i]['spent'];assert (a,w,h,i)==(tuple(x['cell']),x['work'],x['over'],x['prefix']);assert len(checks)==len(x['checks'])
                    for j,k in zip(checks,x['checks']):assert j[0]==k[0] and j[2]==k[2] and abs(j[1]-k[1])<1e-12
                    self.stats['checks']+=len(checks);self.stats['decisions']+=1;M=sol.mass(s);vs=[walk(z) for z in dict(sol.options(s))[a]];pair=(M+sum(z[0] for z in vs),M*w+sum(z[1] for z in vs),M*h+sum(z[2] for z in vs))
                    if arm.startswith(('paid_','free_')):assert pair==self.dp(s,arm.split('_')[1],d,arm.startswith('free_'))[:3]
                    return pair
                assert list(walk(sol.root))==rec['pair'] and len(seen)==len(lookup);self.stats['trees']+=1
            # Optional zero-fee bypass includes the fixed terminal policy; both schedule classes nest.
            def cost(arm):q,w,h=arms[arm]['pair'];return d*q+w+h
            for sc in m.SCHEDULES:
                assert cost('free_'+sc)<=cost('paid_'+sc) and cost('free_'+sc)<=cost('terminal');self.stats['dominance_checks']+=2
            for mode in ('free','paid'):
                assert cost(mode+'_incumbent')<=cost(mode+'_root');self.stats['dominance_checks']+=1
    def close(self):self.tape.cache_clear();self.dp.cache_clear();self.values.cache_clear();self.u.close()

def job(args):
    root,train,test,models=args;counts=Counter(roots=1)
    for prior in m.PRIORS:
        u=Audit(root,prior);assert len(u.sol.root)==720
        if train:u.labels(root,[r for r in train['records'] if r['prior']==prior])
        if test:u.replay(test['reports'][prior],prior,models)
        counts.update(u.stats);u.close()
    if test:
        u=old.Audit(root);u.root_label(root);u.close()
    return dict(counts)

def split(records,tests,retained):
    buckets=defaultdict(set);bad=set();counts=Counter()
    for r in records:buckets[orbit.inv(r['partial'],r['observations'])].add(orbit.canon(r['partial'],r['observations']))
    for r in tests:
        sol=orbit.make_audit(r,'uniform');todo=[sol.root];seen=set()
        while todo:
            s=todo.pop()
            if s in seen or sol.leaf(s):continue
            seen.add(s);counts['reachable']+=1;k=orbit.known(sol,s);i=orbit.inv(k,r['o'])
            if i in buckets:
                counts['comparisons']+=1;key=orbit.canon(k,r['o'])
                if key in buckets[i]:bad.add(key)
            for _,cs in sol.options(s):todo.extend(cs)
        sol.close()
    keep=[r for r in records if orbit.canon(r['partial'],r['observations']) not in bad];assert keep==retained['records'];counts['removed']=len(records)-len(keep);counts['bad_orbits']=len(bad);assert dict(counts)==retained['split'];return dict(counts)

def summarize(rows):
    out={}
    for kind in ('ordinary','diagnostic'):
        rr=[r['reports'] for r in rows if r['root']['kind']==kind];out[kind]={}
        for prior in m.PRIORS:
            out[kind][prior]={}
            for d in m.DENOMS:
                rs=[r[prior] for r in rr];ar={}
                for a in m.ARMS:
                    vs=[r['reports'][str(d)][a] for r in rs];q,w,h=map(statistics.mean,zip(*[[F(z,r['mass']) for z in v['pair']] for r,v in zip(rs,vs)]));ar[a]=dict(q=float(q),work=float(w),over=float(h),cost=float(q+(w+h)/d),root_purchases=sum(v['tree'][0]['prefix']>0 for v in vs),purchases=sum(x.get('prefix',0)>0 for v in vs for x in v['tree']),checks=sum(len(x.get('checks',[])) for v in vs for x in v['tree']),cpu=sum(v['cpu'] for v in vs))
                out[kind][prior][str(d)]=ar
    return out

def main(p,workers,batch):
    train=json.loads((p/'train35.json').read_text());ret=json.loads((p/'retained35.json').read_text());tests=json.loads((p/'manifest35.json').read_text())['roots'];rows=json.loads((p/'receipt35.json').read_text());roots=m.g.read_train(p);assert [r['root'] for r in train]==roots and [r['root'] for r in rows]==tests
    keys=[orbit.canon(r['k'],r['o']) for r in roots+tests];assert len(set(keys))==len(keys)==len({r['seed'] for r in roots+tests})==255
    for name in ('manifest.json','test_manifest.json','manifest29.json','manifest30.json','manifest31.json','manifest33.json','manifest34.json','dev.json','main.json','diagnostic.json'):
        z=json.loads((p/name).read_text());rs=z if isinstance(z,list) else z.get('roots',z.get('rows'));assert not set(keys[len(roots):])&{orbit.canon(r['k'],r['o']) for r in rs}
    models=m.fit(ret['records']);tasks=[(r['root'],r,None,models) for r in train]+[(r['root'],None,r,models) for r in rows];file=p/'audit_partial35.json';sha=m.g.g.g.m.sha;hashes={x.name:sha(x) for x in (p/'train35.json',p/'retained35.json',p/'receipt35.json',p/'manifest35.json',p/'verified_screen_dev.jsonl',Path(m.__file__),Path(__file__))}
    if file.exists():saved=json.loads(file.read_text());assert saved['sha256']==hashes;parts=saved['parts'];sp=saved['split']
    else:parts=[];sp=split([r for x in train for r in x['records']],tests,ret);print('independent split',sp,flush=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for c in pool.map(job,tasks[len(parts):len(parts)+batch]):
            parts.append(c);m.dump(file,dict(sha256=hashes,parts=parts,split=sp))
            if len(parts)%32==0:print('audit',len(parts),len(tasks),flush=True)
    if len(parts)<len(tasks):print('partial',len(parts),len(tasks),flush=True);return
    counts=Counter()
    for x in parts:counts.update(x)
    assert counts['trees']==28*2*2*len(m.ARMS) and counts['records']==sum(len(r['records']) for r in train)
    export=p/'verified_dev35.jsonl';export.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in ret['records']));hashes[export.name]=sha(export)
    m.dump(p/'audit35.json',dict(counts=dict(counts),split=sp,root_orbits=len(keys),summary=summarize(rows),sha256=hashes));print('PASS',dict(counts),flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('directory',type=Path);a.add_argument('--workers',type=int,default=4);a.add_argument('--batch',type=int,default=80);r=a.parse_args();main(r.directory,r.workers,r.batch)
