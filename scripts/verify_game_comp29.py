"""Independent scalar Bellman/chord frontier, tree and export audit."""
import argparse, hashlib, json, statistics
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import verify_game_comp26 as v
import verify_game_comp27 as a
import game_comp29 as m

class Audit:
    def __init__(self,root,prior):
        ws=v.enumerate_tables(root['k']);ps=[v.label(t,root['o']) for t in ws];self.sol=v.Audit(ws,ps,root['k'],prior,root['seed']);self.counts=Counter()
        for name in ('modes','solve','fixed'):setattr(self,name,lru_cache(None)(getattr(self,name)))
    def modes(self,s):
        sol=self.sol;rows=a.features(sol,s);n=len(rows);gi=sorted(rows,key=lambda r:(-r[3][1],-r[3][2],r[0]));te=sorted(rows,key=lambda r:(-r[3][0],-r[3][1],-r[3][2],r[0]))
        def look(rs):
            if len(rs)==1:return rs[0][0],n
            scores=[];work=n+len(rs)
            for cell,cs,_,(stop,_,_) in rs:
                risk=F(0)
                for c in cs:
                    if sol.leaf(c):continue
                    ops=sol.options(c);work+=len(ops);risk+=min(sum(sol.impurity(z) for z in zs) for _,zs in ops)
                scores.append((-stop,risk,cell))
            return min(scores)[2],work
        response=min(rows,key=lambda r:(-r[3][2],-r[3][1],r[0]))[0]
        return ((min(r[0] for r in rows),1),(response,n),(gi[0][0],n),(te[0][0],n),look(gi[:2]),look([r for r in rows if r[3][0]==te[0][3][0]]))
    def child(self,s,mode):return dict(self.sol.options(s))[self.modes(s)[mode][0]]
    def conditional(self,s,price,mode):
        mass=self.sol.mass(s);a,c=self.modes(s)[mode];vs=[self.solve(x,price) for x in self.child(s,mode)]
        return mass+sum(v[0] for v in vs),mass*c+sum(v[1] for v in vs),mode
    def solve(self,s,price):
        self.counts['scalar_states']+=1
        if self.sol.leaf(s):return 0,0,-1
        vals=[self.conditional(s,price,d) for d in range(len(m.MODES))]
        if price is None:return min(vals,key=lambda v:(v[1],v[0],v[2]))
        return min(vals,key=lambda v:(v[0]+price*v[1],v[1],v[0],v[2]))
    def fixed(self,s,d):
        if self.sol.leaf(s):return 0,0
        mass=self.sol.mass(s);vs=[self.fixed(x,d) for x in self.child(s,d)];return mass+sum(v[0] for v in vs),mass*self.modes(s)[d][1]+sum(v[1] for v in vs)
    def frontier(self,s):
        """Discover the supported envelope using scalar oracle chord intersections."""
        lo=self.solve(s,F(0));hi=self.solve(s,None)
        def rec(left,right):
            if left[:2]==right[:2]:return [left]
            assert left[0]<right[0] and left[1]>right[1]
            t=F(right[0]-left[0],left[1]-right[1]);z=self.solve(s,t);self.counts['chord_checks']+=1
            if z[0]+t*z[1]==left[0]+t*left[1]:
                assert z[:2]==right[:2];return [left,right]
            assert z[0]+t*z[1]<left[0]+t*left[1]
            return rec(left,z)[:-1]+rec(z,right)
        points=rec(lo,hi);out=[]
        for i,(q,c,d) in enumerate(points):
            t=F(0) if i==0 else F(q-points[i-1][0],points[i-1][1]-c)
            z=self.solve(s,t);assert z==(q,c,d)
            out.append([str(t),q,c,m.MODES[d]])
        return out
    def replay(self,tree,price):
        sol=self.sol;lookup={tuple(i for i in sol.root if int(x['mask'],16)>>i&1):x for x in tree['tree']};visited=set();counts=Counter()
        assert len(lookup)==len(tree['tree'])
        def rec(s):
            assert s in lookup and s not in visited;visited.add(s);v0=lookup[s]
            if sol.leaf(s):
                assert tuple(v0['label'])==sol.ps[s[0]] and 'mode' not in v0;counts['leaves']+=1;self.counts['completion_paths']+=len(s);return 0,0
            q,c,d=self.solve(s,price);cell,local=self.modes(s)[d];assert v0['mode']==m.MODES[d] and tuple(v0['cell'])==cell and v0['local_work']==local
            counts[m.MODES[d]]+=1;self.counts['tree_decisions']+=1;mass=sol.mass(s);vs=[rec(x) for x in self.child(s,d)];pair=(mass+sum(v[0] for v in vs),mass*local+sum(v[1] for v in vs));assert pair==(q,c);return pair
        assert list(rec(sol.root))==tree['pair'] and dict(counts)==tree['counts'] and len(visited)==len(lookup);self.counts['trees']+=1;self.counts['leaves']+=counts['leaves']
    def export(self,r):
        sol=self.sol;s=tuple(i for i in sol.root if int(r['mask'],16)>>i&1);assert not sol.leaf(s);t=r['task'];assert t['partial']==a.known(sol,s) and t['weights']==[sol.w[i] for i in s] and t['mass']==sol.mass(s)
        for label in r['target']:
            p=F(label['price']);q,c,d=self.solve(s,p);val=q+p*c;assert F(label['optimal_value'])==val/t['mass'] and label['chosen']==m.MODES[d]
            for i,v0 in enumerate(label['modes']):
                aa,local=self.modes(s)[i];qq,cc,_=self.conditional(s,p,i);z=qq+p*cc
                assert v0['mode']==m.MODES[i] and tuple(v0['cell'])==aa and v0['local_work']==local and (qq,cc)==(v0['queries'],v0['work']) and F(v0['value'])==z and F(v0['regret'])==(z-val)/t['mass'];self.counts['mode_labels']+=1
            self.counts['price_labels']+=1
        self.counts['export_records']+=1
    def clear(self):
        for name in ('modes','solve','fixed'):getattr(self,name).cache_clear()
        self.sol.close()

def check(args):
    row,records=args;root=row['root'];total=Counter(roots=1)
    for prior,report in row['reports'].items():
        u=Audit(root,prior);sol=u.sol;s=sol.root;assert len(s)==report['support'] and sol.mass(s)==report['mass'] and len(set(sol.ps))==report['labels'] and sol.dp(s)[0]==report['query_opt']
        assert u.frontier(s)==report['front'];u.counts['frontier_segments']+=len(report['front'])
        for d,name in enumerate(m.MODES):assert list(u.fixed(s,d))==report['fixed'][name]
        for price,tree in report['policies'].items():u.replay(tree,F(price))
        for r in records:
            if r['prior']==prior:
                assert root['split']=='dev' and r['task']['observations']==root['o'];u.export(r)
        total.update(u.counts);total['root_priors']+=1;total['completion_incidences']+=len(s);u.clear()
    return dict(total)

def split_audit(roots,records,retained,declared,previous):
    keys=set();prior_keys={a.canon(r['k'],r['o']) for r in previous};assert len({r['seed'] for r in roots})==len(roots);assert not {r['seed'] for r in roots}&{r['seed'] for r in previous}
    buckets=defaultdict(set)
    for r in records:
        t=r['task'];buckets[a.inv(t['partial'],t['observations'])].add(a.canon(t['partial'],t['observations']))
    forbidden=set();counts=Counter()
    for r in roots:
        sol=a.make_audit(r,'uniform');key=a.canon(a.known(sol,sol.root),r['o']);assert key not in keys and key not in prior_keys;keys.add(key)
        if r['split']=='confirm':
            todo=[sol.root];seen=set()
            while todo:
                s=todo.pop()
                if s in seen:continue
                seen.add(s)
                if sol.leaf(s):continue
                counts['reachable']+=1;k=a.known(sol,s);i=a.inv(k,r['o'])
                if i in buckets:
                    counts['canonical_checks']+=1;key=a.canon(k,r['o'])
                    if key in buckets[i]:forbidden.add(key)
                for _,cs in sol.options(s):todo.extend(cs)
        sol.close()
    expect=[r for r in records if a.canon(r['task']['partial'],r['task']['observations']) not in forbidden];assert expect==retained
    counts['removed']=len(records)-len(expect);counts['forbidden_orbits']=len(forbidden);assert dict(counts)==declared
    return dict(counts,root_orbits=len(keys),retained=len(retained),retained_mode_labels=sum(len(x['modes']) for r in retained for x in r['target']))

def summary(rows):
    out={}
    for split in ('dev','confirm'):
        out[split]={}
        for prior in m.PRIORS:
            rs=[r['reports'][prior] for r in rows if r['root']['split']==split];pr={};avg=lambda xs:float(statistics.mean(xs))
            for price in m.PRICES:
                p=str(price);q=[F(r['policies'][p]['pair'][0],r['mass']) for r in rs];w=[F(r['policies'][p]['pair'][1],r['mass']) for r in rs];c=[x+price*y for x,y in zip(q,w)];fixed={d:avg(F(r['fixed'][d][0],r['mass'])+price*F(r['fixed'][d][1],r['mass']) for r in rs) for d in m.MODES};oracle=avg(min(F(q0,r['mass'])+price*F(c0,r['mass']) for q0,c0 in r['fixed'].values()) for r in rs);counts=Counter()
                for r in rs:counts.update(r['policies'][p]['counts'])
                counts.pop('leaves',None);pr[p]=dict(queries=avg(q),work=avg(w),cost=avg(c),fixed=fixed,best_fixed=min(fixed,key=fixed.get),per_root_best_fixed=oracle,modes=dict(counts))
            out[split][prior]=dict(prices=pr,unrestricted_query_opt=avg(F(r['query_opt'],r['mass']) for r in rs),segments=sum(len(r['front']) for r in rs),max_segments=max(len(r['front']) for r in rs),fixed_query_work={d:[avg(F(r['fixed'][d][j],r['mass']) for r in rs) for j in (0,1)] for d in m.MODES})
    return out

def main(p,workers):
    manifest=json.loads((p/'manifest29.json').read_text());roots=manifest['roots'];rows=json.loads((p/'receipt29.json').read_text());records=json.loads((p/'candidates29.json').read_text());retained=[json.loads(x) for x in (p/'verified_dev.jsonl').read_text().splitlines()];assert manifest['source']==m.sha(m.__file__) and [r['root'] for r in rows]==roots
    by=defaultdict(list)
    for r in records:by[r['seed']].append(r)
    counts=Counter()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i,x in enumerate(pool.map(check,[(r,by[r['root']['seed']]) for r in rows])):
            counts.update(x);print('audited',i+1,dict(counts),flush=True)
    assert counts['export_records']==len(records)
    previous=json.loads((p/'manifest.json').read_text())+json.loads((p/'test_manifest.json').read_text());split=split_audit(roots,records,retained,json.loads((p/'split29.json').read_text()),previous)
    result=dict(counts=dict(counts),split=split,summary=summary(rows),sha256={x.name:m.sha(x) for x in (p/'manifest29.json',p/'receipt29.json',p/'candidates29.json',p/'verified_dev.jsonl',Path(m.__file__),Path(__file__))});m.dump(p/'audit29.json',result);print('PASS',dict(counts),split,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--workers',type=int,default=4);args=p.parse_args();main(args.directory,args.workers)
