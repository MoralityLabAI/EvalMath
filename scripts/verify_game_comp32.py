"""Independent tuple-posterior recurrence and full-score audit of lazy scoring."""
import argparse,json,statistics
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import numpy as np
import game_comp32 as m
import verify_game_comp31 as v
import verify_game_comp27 as a

class Audit:
    def __init__(self,r):
        self.u=v.Audit(r,'uniform');self.sol=self.u.sol;self.counts=Counter()
        self.menu=lru_cache(None)(self._menu);self.dp=lru_cache(None)(self._dp)
    def _menu(self,s):
        sol=self.sol;rs,n,f,_=self.u.stage(s);rr=rs[4];a0=rr[0][0]
        if len(rr)==1:return a0,a0,n,0,0,0
        exact={};best=None;work=0;pr=0;full=len(rr)
        for cell,cs,*_ in rr:
            scores={c:[sum(sol.impurity(z) for z in zs) for _,zs in sol.options(c)] for c in cs if not sol.leaf(c)}
            exact[cell]=sum(min(v) for v in scores.values());full+=sum(len(v) for v in scores.values());work+=1;partial=F(0)
            # Reconstruct the logical stopping point from complete, independently evaluated scores.
            for c in sorted(scores,key=lambda c:(-sol.mass(c),sum(1<<i for i in c))):
                if best is not None and (partial,cell)>=best:
                    assert (exact[cell],cell)>=best;pr+=1;break
                vs=scores[c];work+=vs.index(0)+1 if 0 in vs else len(vs);partial+=min(vs)
            else:
                assert partial==exact[cell];item=(partial,cell)
                if best is None or item<best:best=item
        assert best==min((r,c) for c,r in exact.items()) and work<=full
        self.counts['lazy_exact_checks']+=1
        return a0,best[1],n,full,work,pr
    def costs(self,s):
        sol=self.sol;mass=sol.mass(s);a,b,n,full,work,pr=self.menu(s);opts=dict(sol.options(s));out=[]
        for cell,w in ((a,n),(b,n+work)):
            children=[self.dp(c) for c in opts[cell]];out.append((mass+sum(x[0] for x in children),mass*w+sum(x[1] for x in children)))
        return out
    def _dp(self,s):
        self.counts['scalar_states']+=1
        if self.sol.leaf(s):return 0,0,0
        return min([(q,w,d) for d,(q,w) in enumerate(self.costs(s))],key=lambda x:(x[0]+m.P*x[1],x[1],x[2]))
    def root_label(self,r):
        sol=self.sol;s=sol.root;assert not sol.leaf(s);aa,bb,n,full,work,pr=self.menu(s);vals=self.costs(s);gain=(F(vals[0][0]-vals[1][0])+m.P*(vals[0][1]-vals[1][1]))/sol.mass(s)
        assert (gain>0)==r['positive'];assert (len(self.u.stage(s)[0][4])>1)==r['eligible']
        if r['eligible']:assert gain==F(r['gain']) and np.allclose(self.u.stage(s)[2],r['features'],atol=1e-12,rtol=0)
        else:assert gain==0
        self.counts['root_labels']+=1
        return gain,vals
    def replay(self,row,models):
        sol=self.sol
        for arm,tree in row['arms'].items():
            lookup={tuple(m.g.W.Solver.ids(int(r['mask'],16))):r for r in tree['tree']};seen=set();counts=Counter();assert len(lookup)==len(tree['tree'])
            def walk(s):
                assert s in lookup and s not in seen;seen.add(s);r=lookup[s]
                if sol.leaf(s):
                    assert tuple(r['label'])==sol.ps[s[0]] and 'cell' not in r;self.counts['leaves']+=1;self.counts['paths']+=len(s);return 0,0,0
                a,b,n,full,work,pr=self.menu(s);over=0;buy=False;pruned=0;cell=a;cost=n
                if arm!='terminal' and len(self.u.stage(s)[0][4])>1:
                    if arm=='full':cell=b;cost=n+full;buy=True
                    elif arm=='oracle':
                        d=self.dp(s)[2];buy=bool(d);cell=b if buy else a;cost=n+work if buy else n
                    else:
                        buy=True
                        if arm in models:
                            t=models[arm].tree_;i=0;over=1;f=self.u.stage(s)[2]
                            while t.children_left[i]>=0:
                                over+=2;i=t.children_left[i] if f[t.feature[i]]<=t.threshold[i] else t.children_right[i]
                            buy=bool(t.value[i,0,0]>float(m.P*over))
                        if buy:cell=b;cost=n+work;pruned=pr
                assert (cell,cost,over,pruned,buy)==(tuple(r['cell']),r['work'],r['over'],r['pruned'],r['buy'])
                counts['decisions']+=1;counts['purchases']+=buy;counts['pruned']+=pruned;self.counts['decisions']+=1
                vs=[walk(c) for c in dict(sol.options(s))[cell]];mass=sol.mass(s);return mass+sum(v[0] for v in vs),mass*cost+sum(v[1] for v in vs),mass*over+sum(v[2] for v in vs)
            result=walk(sol.root);assert list(result)==tree['pair'] and len(seen)==len(lookup) and dict(counts)==tree['counts']
            if arm=='oracle':assert result[:2]==self.dp(sol.root)[:2]
            self.counts['trees']+=1
        assert [(r['mask'],r.get('cell'),r.get('label')) for r in row['arms']['full']['tree']]==[(r['mask'],r.get('cell'),r.get('label')) for r in row['arms']['lazy']['tree']]
        self.counts['identical_trees']+=1
    def close(self):self.menu.cache_clear();self.dp.cache_clear();self.u.close()

def check(task):
    r,row,models=task;u=Audit(r);sol=u.sol;gain,vals=u.root_label(r);assert len(sol.root)==720
    if row:u.replay(row,models)
    export=None
    if r['kind']=='dev':
        export=dict(seed=r['seed'],task=dict(partial=r['k'],observations=r['o'],prior='uniform compatible permutations',price=str(m.P),features=r['features']),target=dict(net_voc=str(gain),positive=gain>0,conditional_pairs=vals,mass=720),evidence='independently audited exact restricted terminal/lazy lookahead continuation values')
    counts=dict(u.counts);u.close();return counts,export

def main(p,workers):
    states={k:json.loads((p/f'{k}.json').read_text()) for k in ('dev','main','diagnostic')};receipt=json.loads((p/'receipt32.json').read_text());rows=receipt['rows'];dev=states['dev']['accepted'];roots=dev+states['main']['accepted']+states['diagnostic']['accepted'];assert len(roots)==54 and len(dev)==16 and sum(r['positive'] for r in dev)==8
    assert [r['root'] for r in rows]==roots[len(dev):]
    # Every retained root has identical missing-entry counts and 720 worlds. An informative descendant has strictly smaller support; it cannot match a training root under relabeling.
    keys=[a.canon(r['k'],r['o']) for r in roots];assert len(set(keys))==len(keys) and len({r['seed'] for r in roots})==len(roots)
    for name in ('manifest.json','test_manifest.json','manifest29.json','manifest30.json','manifest31.json'):
        prev=json.loads((p/name).read_text());prev=prev if isinstance(prev,list) else prev['roots'];assert not set(keys)&{a.canon(r['k'],r['o']) for r in prev}
    for r in roots:
        assert sorted(sum(v<0 for v in row) for row in r['k'])==[3,5]
        assert m.root(r['seed'],r['kind'])['k']==r['k'] and m.root(r['seed'],r['kind'])['o']==r['o']
    # Check screen ledger arithmetic; only retained root labels are independently recomputed.
    for k,state in states.items():
        assert sum(state['counts'].values())==state['attempts'] and len(state['rows'])==sum(state['counts'].get(x,0) for x in ('unique','negative','positive'))
        assert sum(r['positive'] for r in state['rows'])==state['counts'].get('positive',0)
    models,prob=m.fit(states['dev']);assert prob==receipt['prob'];by={r['root']['seed']:r for r in rows};counts=Counter();export=[]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for c,e in pool.map(check,[(r,by.get(r['seed']),models) for r in roots]):
            counts.update(c)
            if e:export.append(e)
    assert len(export)==16 and counts['trees']==38*len(m.ARMS)
    f=p/'verified_dev.jsonl';f.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in export))
    summary={}
    for kind in ('main','diagnostic'):
        rr=[r for r in rows if r['root']['kind']==kind];summary[kind]={}
        for arm in m.ARMS:
            q,w,o=map(statistics.mean,zip(*[[F(v,r['mass']) for v in r['arms'][arm]['pair']] for r in rr]));summary[kind][arm]=dict(q=float(q),work=float(w),over=float(o),cost=float(q+m.P*(w+o)),cpu=sum(r['arms'][arm]['cpu'] for r in rr),purchases=sum(r['arms'][arm]['counts']['purchases'] for r in rr),root_purchases=sum(r['arms'][arm]['tree'][0]['buy'] for r in rr),root_positive_purchases=sum(r['root']['positive'] and r['arms'][arm]['tree'][0]['buy'] for r in rr))
    hashes={x.name:m.g.m.sha(x) for x in (p/'dev.json',p/'main.json',p/'diagnostic.json',p/'receipt32.json',f,Path(m.__file__),Path(__file__))}
    result=dict(counts=dict(counts),root_orbits=len(keys),summary=summary,prevalence=prob,sha256=hashes);m.g.m.dump(p/'audit32.json',result);print(json.dumps(result,indent=2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--workers',type=int,default=4);r=p.parse_args();main(r.directory,r.workers)
