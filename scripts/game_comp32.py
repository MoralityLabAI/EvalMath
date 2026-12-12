"""Balanced net-VOC roots and exact lazy evaluation of terminal finalists."""
import argparse,json,random,time,statistics
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import numpy as np
from sklearn.tree import DecisionTreeRegressor
import game_comp31 as g
P=F(1,10000)
ARMS=('terminal','full','lazy','balanced','weighted','oracle')

def stage(sol,s):
    rs,n,f=g.cheap(sol,s)
    # Sort the finalists by cheap Gini rank; terminal choice first.
    return rs[4],n,f

def lazy(sol,rs):
    if len(rs)==1:return rs[0][0],0,0
    best=None;work=0;pruned=0
    for a,cs,*_ in rs:
        work+=1;risk=F(0)
        # Larger children first: a deterministic order, independent of hidden truth.
        for c in sorted(cs,key=lambda z:(-sol.mass(z),z)):
            if sol.leaf(c):continue
            # Impurity is nonnegative; zero is a tight lower bound for unseen scores.
            if best is not None and (risk,a)>=best:
                pruned+=1;break
            value=None
            for b,zs in sol.opts(c):
                work+=1;v=sum(sol.impurity(z) for z in zs)
                if value is None or v<value:value=v
                if value==0:break
            assert value is not None;risk+=value
        else:
            item=(risk,a)
            if best is None or item<best:best=item
    assert best is not None
    return best[1],work,pruned

class Meta:
    def __init__(self,sol):
        self.sol=sol;self.stage=lru_cache(None)(lambda s:stage(sol,s));self.menu=lru_cache(None)(self._menu);self.dp=lru_cache(None)(self._dp)
    def _menu(self,s):
        rs,n,f=self.stage(s);a,w,p=lazy(self.sol,rs)
        return ((rs[0][0],n),(a,n+w))
    def costs(self,s):
        sol=self.sol;m=sol.mass(s);out=[]
        for a,w in self.menu(s):
            vs=[self.dp(c) for c in sol.children(s,a)];out.append((m+sum(v[0] for v in vs),m*w+sum(v[1] for v in vs)))
        return out
    def _dp(self,s):
        if self.sol.leaf(s):return (0,0,0)
        return min([(q,w,d) for d,(q,w) in enumerate(self.costs(s))],key=lambda x:(x[0]+P*x[1],x[1],x[2]))
    def label(self,s):
        a,b=self.costs(s);return F(a[0]-b[0]+P*(a[1]-b[1]),self.sol.mass(s))
    def close(self):
        for f in (self.stage,self.menu,self.dp):f.cache_clear()
        self.sol.clear()

def orbit(sol,s,o):return g.G.canonical(g.G.known(sol,s),o)
def root(seed,kind):return g.root(seed,7,(5,3),kind)
def inspect(r,used):
    sol=g.W.Solver(r['k'],r['o'],'uniform',r['seed']);s=sol.full
    if sol.leaf(s):sol.clear();return 'terminal',None
    key=orbit(sol,s,r['o'])
    if key in used:sol.clear();return 'overlap',None
    used.add(key);rs,n,f=stage(sol,s)
    if len(rs)==1:sol.clear();return 'unique',dict(r,positive=False,eligible=False)
    meta=Meta(sol);gain=meta.label(s);data=dict(r,positive=gain>0,eligible=True,gain=str(gain),features=f)
    meta.close();return ('positive' if gain>0 else 'negative'),data

def screen(path,kind,start,limit,accept):
    file=path/f'{kind}.json';state=json.loads(file.read_text()) if file.exists() else dict(attempts=0,counts={},rows=[],accepted=[])
    prev=[]
    for name in ('manifest.json','test_manifest.json','manifest29.json','manifest30.json','manifest31.json'):
        z=json.loads((path/name).read_text());prev.extend(z if isinstance(z,list) else z['roots'])
    used={g.G.canonical(r['k'],r['o']) for r in prev}
    for name in ('dev','main','diagnostic'):
        p=path/f'{name}.json'
        if p.exists():
            for r in json.loads(p.read_text())['rows']:used.add(g.G.canonical(r['k'],r['o']))
    counts=Counter(state['counts']);accepted=Counter(r['positive'] for r in state['accepted'])
    for i in range(state['attempts'],min(state['attempts']+limit,10000)):
        label,r=inspect(root(start+i,kind),used);counts[label]+=1;state['attempts']=i+1
        if r:
            state['rows'].append(r)
            if kind=='main' or (r['eligible'] and (kind=='dev' or r['positive']) and accepted[r['positive']]<accept):
                state['accepted'].append(r);accepted[r['positive']]+=1
        state['counts']=dict(counts)
        if i%16==15 or label=='positive':g.m.dump(file,state)
        if label=='positive':print(kind,i,counts,accepted,flush=True)
        if (kind=='main' and len(state['accepted'])>=accept) or (kind=='dev' and min(accepted[True],accepted[False])>=accept) or (kind=='diagnostic' and accepted[True]>=accept):break
    g.m.dump(file,state);print(kind,state['attempts'],counts,accepted,flush=True)

def fit(state):
    rows=state['accepted'];X=np.array([r['features'] for r in rows]);y=np.array([float(F(r['gain'])) for r in rows]);pos=sum(r['positive'] for r in rows);neg=len(rows)-pos
    c=state['counts'];# empirical screening prevalence conditional on eligible root
    prob=c['positive']/(c['positive']+c['negative']);models={}
    for arm in ('balanced','weighted'):
        weights=np.ones(len(rows)) if arm=='balanced' else np.array([prob/pos if r['positive'] else (1-prob)/neg for r in rows])*len(rows)
        model=DecisionTreeRegressor(max_depth=3,min_samples_leaf=3,random_state=32099);model.fit(X,y,sample_weight=weights);models[arm]=model
    return models,prob

def decision(sol,s,arm,models,meta):
    rs,n,f=stage(sol,s);a=rs[0][0];over=0;pr=0
    if arm=='terminal' or len(rs)==1:return a,n,over,pr,False
    if arm=='full':cell,w=g.expand(sol,rs);return cell,n+w,0,0,True
    if arm=='oracle':d=meta.dp(s)[2];cell,w=meta.menu(s)[d];return cell,w,0,0,bool(d)
    if arm in models:
        tree=models[arm].tree_;i=0;over=1
        while tree.children_left[i]>=0:
            over+=2;i=tree.children_left[i] if f[tree.feature[i]]<=tree.threshold[i] else tree.children_right[i]
        if tree.value[i,0,0]<=float(P*over):return a,n,over,0,False
    cell,w,pr=lazy(sol,rs);return cell,n+w,over,pr,True

def evaluate(r,models):
    arms={}
    for arm in ARMS:
        sol=g.W.Solver(r['k'],r['o'],'uniform',r['seed']);meta=Meta(sol);counts=Counter();tree=[];start=time.process_time()
        def walk(s):
            if sol.leaf(s):tree.append(dict(mask=hex(s),label=sol.parts[next(i for i,h in enumerate(sol.labels) if s&h==s)]));return 0,0,0
            a,w,o,pr,b=decision(sol,s,arm,models,meta);tree.append(dict(mask=hex(s),cell=a,work=w,over=o,pruned=pr,buy=b));counts['decisions']+=1;counts['purchases']+=b;counts['pruned']+=pr
            vs=[walk(c) for c in sol.children(s,a)];m=sol.mass(s);return m+sum(v[0] for v in vs),m*w+sum(v[1] for v in vs),m*o+sum(v[2] for v in vs)
        pair=walk(sol.full);elapsed=time.process_time()-start
        arms[arm]=dict(pair=pair,tree=tree,counts=dict(counts),cpu=elapsed);meta.close()
    assert [(x['mask'],x.get('cell'),x.get('label')) for x in arms['full']['tree']]==[(x['mask'],x.get('cell'),x.get('label')) for x in arms['lazy']['tree']]
    return dict(root=r,mass=720,arms=arms)

def main(p):
    models,prob=fit(json.loads((p/'dev.json').read_text()));rows=[]
    for kind in ('main','diagnostic'):
        for r in json.loads((p/f'{kind}.json').read_text())['accepted']:
            rows.append(evaluate(r,models));g.m.dump(p/'receipt32.json',dict(prob=prob,rows=rows));print('evaluated',kind,r['seed'],flush=True)
    for kind in ('main','diagnostic'):
        rr=[r for r in rows if r['root']['kind']==kind];print(kind,len(rr))
        for arm in ARMS:
            q,w,o=map(statistics.mean,zip(*[[F(v,r['mass']) for v in r['arms'][arm]['pair']] for r in rr]));print(arm,float(q),float(w),float(o),float(q+P*(w+o)),sum(r['arms'][arm]['counts']['purchases'] for r in rr),sum(r['arms'][arm]['cpu'] for r in rr))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('directory',type=Path);ap.add_argument('kind',choices=['dev','main','diagnostic','run']);ap.add_argument('--limit',type=int,default=256);ap.add_argument('--accept',type=int,default=8);a=ap.parse_args()
    if a.kind=='run':main(a.directory)
    else:screen(a.directory,a.kind,{'dev':68000000,'main':69000000,'diagnostic':70000000}[a.kind],a.limit,a.accept)
