"""Independent tuple-posterior recurrence, pair-reachability and policy replay."""
import argparse, hashlib, itertools, json, random, statistics
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import numpy as np

ARMS=('optimal','worst','gini','sample16','sample64','look2','uniform_gini','lex')

def enumerate_tables(k):
    # Generate output bijections in ascending lexicographic order.
    rows=[]
    for r in k:
        slots=[i for i,v in enumerate(r) if v<0];free=sorted(set(range(len(r)))-set(r));options=[]
        assert len(slots)==len(free) and len(set(v for v in r if v>=0))==len(r)-len(slots)
        for values in itertools.permutations(free):
            v=r.copy()
            for i,y in zip(slots,values):v[i]=y
            assert sorted(v)==list(range(len(v)));options.append(tuple(v))
        rows.append(options)
    return list(itertools.product(*rows))

def label(t,o):
    # Least fixed point of distinguishability on the product graph.
    o=np.asarray(o);d=o[:,None]!=o[None,:];t=np.asarray(t)
    while True:
        dd=d.copy()
        for row in t:dd|=d[row[:,None],row[None,:]]
        if np.array_equal(dd,d):break
        d=dd
    reps=np.argmax(~d,axis=1).tolist();ids={}
    return tuple(ids.setdefault(v,len(ids)) for v in reps)

class Audit:
    def __init__(self,ws,ps,k,prior,seed):
        self.ws=ws;self.ps=ps;self.seed=seed;self.root=tuple(range(len(ws)))
        self.cells=[(a,x) for a,r in enumerate(k) for x,v in enumerate(r) if v<0]
        self.responses={a:tuple(w[a[0]][a[1]] for w in ws) for a in self.cells}
        self.w=[1 if prior=='uniform' else 2**sum(w[a][x]==ws[0][a][x] for a,x in self.cells) for w in ws]
        for name in ('mass','leaf','options','dp','impurity','gini','pick'):
            setattr(self,name,lru_cache(None)(getattr(self,name)))
    def mass(self,s):return sum(self.w[i] for i in s)
    def leaf(self,s):return len({self.ps[i] for i in s})==1
    def options(self,s):
        rows=[]
        for a,ys in self.responses.items():
            bins=defaultdict(list)
            for i in s:bins[ys[i]].append(i)
            if len(bins)>1:rows.append((a,tuple(map(tuple,bins.values()))))
        return rows
    def dp(self,s):
        if self.leaf(s):return 0,0
        vals=[(self.mass(s)+sum(self.dp(c)[0] for c in cs),1+max(self.dp(c)[1] for c in cs)) for a,cs in self.options(s)]
        return min(v[0] for v in vals),min(v[1] for v in vals)
    def action_costs(self,s):
        mean,worst=self.dp(s);w=self.mass(s)
        return {a:(F(w+sum(self.dp(c)[0] for c in cs),w),F(w+sum(self.dp(c)[0] for c in cs)-mean,w),1+max(self.dp(c)[1] for c in cs),1+max(self.dp(c)[1] for c in cs)-worst) for a,cs in self.options(s)}
    def impurity(self,s):
        counts=Counter()
        for i in s:counts[self.ps[i]]+=self.w[i]
        return self.mass(s)-sum(F(v*v,self.mass(s)) for v in counts.values())
    def gini(self,s,mode='weighted'):
        if mode=='uniform':w={i:1 for i in s}
        elif mode=='weighted':w={i:self.w[i] for i in s}
        else:
            n=int(mode);mask=sum(1<<i for i in s);seed=int.from_bytes(hashlib.sha256(f'{self.seed}:{mask:x}:{n}'.encode()).digest()[:8],'big')
            w=Counter(random.Random(seed).choices(list(s),weights=[self.w[i] for i in s],k=n))
        mass=sum(w.values());prior=Counter()
        for i,v in w.items():prior[self.ps[i]]+=v
        def score(row):
            a,cs=row;gain=F(0);response=F(1)
            for c in cs:
                hist=Counter()
                for i in c:hist[self.ps[i]]+=w.get(i,0)
                m=sum(hist.values())
                if not m:continue
                # Posterior quadratic risk improvement, not original score subtraction.
                gain+=F(m,mass)*sum((F(hist[h],m)-F(prior[h],mass))**2 for h in prior)
                response-=F(m*m,mass*mass)
            return gain,response,-a[0],-a[1]
        return max(self.options(s),key=score)[0]
    def pick(self,s,arm):
        if arm in ('optimal','worst'):
            i=0 if arm=='optimal' else 2
            return min(self.action_costs(s).items(),key=lambda r:(r[1][i],r[0]))[0]
        if arm=='lex':return min(a for a,cs in self.options(s))
        if arm=='gini':return self.gini(s)
        if arm=='uniform_gini':return self.gini(s,'uniform')
        if arm.startswith('sample'):return self.gini(s,arm[6:])
        assert arm=='look2'
        def score(v):
            a,cs=v;cost=self.mass(s);risk=F(0)
            for c in cs:
                if self.leaf(c):continue
                cost+=self.mass(c)
                # All second actions have the same one-step cost. Compute minimum residual impurity directly.
                risk+=min(sum(self.impurity(z) for z in zs) for _,zs in self.options(c))
            return cost,risk,a
        return min(self.options(s),key=score)[0]
    def replay(self,arm,tree,counts):
        records={tuple(i for i in range(len(self.ws)) if int(v['mask'],16)>>i&1):v for v in tree};seen=set();assert len(records)==len(tree)
        def walk(s):
            assert s in records and s not in seen;seen.add(s);r=records[s]
            if self.leaf(s):
                assert tuple(r['label'])==self.ps[s[0]] and 'cell' not in r
                counts['leaves']+=1;counts['completion_paths']+=len(s);return 0,0
            a=tuple(r['cell']);assert a==self.pick(s,arm);cs=dict(self.options(s))[a];counts['policy_decisions']+=1
            val=[walk(c) for c in cs];return self.mass(s)+sum(v[0] for v in val),1+max(v[1] for v in val)
        result=walk(self.root);assert len(seen)==len(records);return result
    def close(self):
        for name in ('mass','leaf','options','dp','impurity','gini','pick'):getattr(self,name).cache_clear()

def check(row):
    r=row['root'];k,o=r['k'],r['obs'];ws=enumerate_tables(k);ps=[label(w,o) for w in ws];counts=Counter(roots=1,completion_labels=len(ws));assert len(set(ps))>1
    if r['kind']=='physical':
        p=r['projection'];pk=r['physical'];po=r['physical_obs'];reps=[p.index(i) for i in range(len(o))]
        assert all(po[i]==o[p[i]] for i in range(len(p)))
        actual=enumerate_tables(pk);assert len(actual)==len(ws);projected=set()
        for t in actual:
            q=tuple(tuple(p[v[i]] for i in reps) for v in t);assert all(p[v[i]]==q[a][p[i]] for a,v in enumerate(t) for i in range(len(p)))
            projected.add(q);lp=label(t,po);lq=label(q,o);ids={};lift=tuple(ids.setdefault(lq[v],len(ids)) for v in p);assert lp==lift
            counts['physical_lifts']+=1
        assert projected==set(ws)
    for prior,report in row['reports'].items():
        a=Audit(ws,ps,k,prior,r['seed']);assert a.w==report['weights'] and a.mass(a.root)==report['weight']
        assert a.dp(a.root)==(report['opt'],report['worst']);assert len(set(ps))==report['hypotheses']
        actions=a.action_costs(a.root);assert actions=={tuple(v['cell']):(F(v['expected']),F(v['regret']),v['worst'],v['worst_regret']) for v in report['actions']};counts['root_action_labels']+=len(actions)
        for arm,out in report['arms'].items():
            val=a.replay(arm,out['tree'],counts);assert val==(out['total'],out['worst'])
            assert F(out['mean'])==F(val[0],report['weight']) and F(out['regret'])==F(val[0]-report['opt'],report['weight'])
        counts['dp_states']+=a.dp.cache_info().currsize;counts['prior_roots']+=1;a.close()
    return dict(counts)

def main(directory,workers):
    path=directory/'receipt.json';rows=json.loads(path.read_text());counts=Counter()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i,result in enumerate(pool.map(check,rows)):
            counts.update(result)
            if i%8==7:print('audited',i+1,dict(counts),flush=True)
    assert counts['roots']==48 and counts['prior_roots']==96
    summary={}
    for name,rs in [('all',rows),('small',[r for r in rows if r['root']['kind']=='small']),('64',[r for r in rows if r['root'].get('width')==6]),('128',[r for r in rows if r['root'].get('width')==7])]:
        summary[name]={}
        for prior in ('uniform','anchor'):
            result={}
            for arm in ARMS:
                vals=[r['reports'][prior]['arms'][arm] for r in rs];reg=[F(v['regret']) for v in vals]
                result[arm]=dict(mean=float(statistics.mean(F(v['mean']) for v in vals)),regret=float(statistics.mean(reg)),opt_roots=sum(v==0 for v in reg),worst_mean=statistics.mean(v['worst'] for v in vals),max_regret=str(max(reg)))
            summary[name][prior]=result
    result=dict(counts=counts,summary=summary,sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (path,directory/'game_comp26.py',Path(__file__))})
    (directory/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(counts),indent=2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--workers',type=int,default=4);a=p.parse_args();main(a.directory,a.workers)
