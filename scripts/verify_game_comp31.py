"""Independent tuple-posterior audit of the staged menu, labels and policy trees."""
import argparse,json,statistics
from collections import Counter,defaultdict
from fractions import Fraction as F
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import game_comp31 as g
import verify_game_comp26 as v
import verify_game_comp27 as a

class Audit:
    def __init__(self,r,prior):
        self.sol=a.make_audit(r,prior);self.stage=lru_cache(None)(self._stage);self.menu=lru_cache(None)(self._menu);self.dp=lru_cache(None)(self._dp);self.stats=Counter()
    def _stage(self,s):
        sol=self.sol;M=sol.mass(s);rows=[]
        for cell,cs,_,(stop,gain,response) in a.features(sol,s):rows.append((cell,cs,stop,gain,response))
        gi=sorted(rows,key=lambda r:(-r[3],-r[4],r[0]));te=sorted(rows,key=lambda r:(-r[2],-r[3],-r[4],r[0]));re=sorted(rows,key=lambda r:(-r[4],-r[3],r[0]));tops=lambda rr:[x for x in rr if x[2]==max(z[2] for z in rr)]
        raw=(re[:1],gi[:1],te[:1],gi[:2],te);rs=(raw[0],raw[1],raw[2],tops(raw[3]),tops(raw[4]));n=len(rows)
        f=[len(sol.ws[0][0]),len(s),n,len({sol.ps[i] for i in s}),float(te[0][2]),float(gi[0][2]),float(gi[0][3]-gi[1][3]),len(rs[3]),len(rs[4]),len({r[0] for r in (re[0],gi[0],te[0])}),float(sol.impurity(s)/M)]
        return rs,n,f,raw
    def _menu(self,s):
        sol=self.sol;rs,n,f,raw=self.stage(s);out=[]
        # Directly minimize residual impurity among second queries, independently of Gini selection.
        for i,rr in enumerate(rs):
            if len(rr)==1:cell=rr[0][0];work=0
            else:
                values=[];work=len(rr)
                for cell,cs,*_ in rr:
                    nt=[c for c in cs if not sol.leaf(c)];work+=sum(len(sol.options(c)) for c in nt)
                    risk=sum(min(sum(sol.impurity(z) for z in zs) for _,zs in sol.options(c)) for c in nt)
                    values.append((risk,cell))
                cell=min(values)[1]
            out.append((cell,n+work))
            if i>=3:
                rr0=raw[i] if i==3 else rs[4]
                # Unpruned primary/secondary comparison: the discarded cells cannot win.
                if i==3 and len(rr0)>len(rr):
                    vals=[]
                    for b,cs,stop,*_ in rr0:
                        risk=sum(min(sum(sol.impurity(z) for z in zs) for _,zs in sol.options(c)) for c in cs if not sol.leaf(c));vals.append((-stop,risk,b))
                    assert cell==min(vals)[2];self.stats['shortlist_pruning_checks']+=1
        if any(a0 in {b for b,c in out[:3]} for a0,c0 in out[3:] if c0>n):self.stats['deep_same_cheap_states']+=1
        self.stats['menu_states']+=1;return out
    def costs(self,s,p):
        sol=self.sol;M=sol.mass(s);opts=dict(sol.options(s));vals=[]
        for i,(cell,c) in enumerate(self.menu(s)):
            vs=[self.dp(z,p) for z in opts[cell]];vals.append((M+sum(x[0] for x in vs),M*c+sum(x[1] for x in vs),i))
        return vals
    def _dp(self,s,p):
        self.stats['scalar_states']+=1
        if self.sol.leaf(s):return 0,0,-1
        return min(self.costs(s,p),key=lambda v:(v[0]+p*v[1],v[1],v[0],v[2]))
    def labels(self,r):
        sol=self.sol;s=tuple(g.W.Solver.ids(int(r['mask'],16)));assert s and not sol.leaf(s)
        assert a.known(sol,s)==r['partial'] and [sol.w[i] for i in s]==r['weights'];assert np.allclose(self.stage(s)[2],r['features'],rtol=0,atol=1e-12)
        M=sol.mass(s)
        for t in r['targets']:
            p=F(t['price']);vals=self.costs(s,p);z=[q+p*c for q,c,d in vals];assert [list(v[:2]) for v in vals]==t['mode_pairs']
            assert list(map(F,t['regret']))==[(v-min(z))/M for v in z] and list(map(F,t['cost']))==[v/M for v in z] and F(t['voc'])==(min(z[:3])-min(z[3:]))/M
            self.stats['mode_labels']+=len(vals)
        self.stats['training_states']+=1
    def replay(self,p,arm,tree,models):
        sol=self.sol;lookup={tuple(g.W.Solver.ids(int(x['mask'],16))):x for x in tree['tree']};seen=set();counts=Counter();assert len(lookup)==len(tree['tree'])
        def walk(s):
            assert s in lookup and s not in seen;seen.add(s);x=lookup[s]
            if sol.leaf(s):
                assert tuple(x['label'])==sol.ps[s[0]] and 'cell' not in x;self.stats['leaves']+=1;self.stats['paths']+=len(s);return 0,0,0
            over=0
            if arm=='lex_bypass':cell=min(a for a,cs in sol.options(s));c=1;d=-1
            else:
                if arm=='oracle':d=self.dp(s,p)[2]
                elif arm in g.MODES:d=g.MODES.index(arm)
                elif arm=='heuristic':d=4 if self.stage(s)[2][8]>1 and p<=F(1,1000) else 2;over=5
                else:
                    f=[float(p),*self.stage(s)[2]];node=models[arm];over=1
                    while 'mode' not in node:
                        over+=2;node=node['left'] if f[node['feature']]<=node['threshold'] else node['right']
                    d=node['mode']
                cell,c=self.menu(s)[d]
            assert (cell,c,over,d)==(tuple(x['cell']),x['work'],x['over'],x['mode']);counts[str(d)]+=1;self.stats['decisions']+=1;M=sol.mass(s);vs=[walk(z) for z in dict(sol.options(s))[cell]];pair=(M+sum(v[0] for v in vs),M*c+sum(v[1] for v in vs),M*over+sum(v[2] for v in vs))
            if arm=='oracle':assert pair[:2]==self.dp(s,p)[:2]
            return pair
        assert list(walk(sol.root))==tree['pair'] and len(seen)==len(lookup) and dict(counts)==tree['counts'];self.stats['trees']+=1
    def close(self):
        for f in (self.stage,self.menu,self.dp):f.cache_clear()
        self.sol.close()

def job(item):
    root,records,row,models=item;counts=Counter(roots=1)
    for prior in g.m.PRIORS:
        u=Audit(root,prior);sol=u.sol;s=sol.root;counts['completion_incidences']+=len(s);counts['root_priors']+=1
        if prior=='uniform' and 'gap' in root:
            p=F(1,10000);vals=[q+p*c for q,c,d in u.costs(s,p)];assert F(root['gap'])==(min(vals[:3])-min(vals[3:]))/sol.mass(s)>0;counts['strict_deep_roots']+=1
        for r in records:
            if r['prior']==prior:assert r['observations']==root['o'];u.labels(r)
        if row:
            report=row['reports'][prior];assert sol.mass(s)==report['mass']
            for p,vals in report['root_costs'].items():assert [list(v) for v in u.costs(s,F(p))]==vals
            for p,arms in report['rows'].items():
                for arm,tree in arms.items():u.replay(F(p),arm,tree,models)
        counts.update(u.stats);u.close()
    print('checked',root['kind'],root['seed'],flush=True);return dict(counts)

def split(path,roots,records,retained):
    buckets=defaultdict(set);bad=set();counts=Counter();keys=set();previous=json.loads((path/'manifest.json').read_text())+json.loads((path/'test_manifest.json').read_text())+json.loads((path/'manifest29.json').read_text())['roots']+json.loads((path/'manifest30.json').read_text())['roots'];old={a.canon(r['k'],r['o']) for r in previous};oldseeds={r['seed'] for r in previous}
    for r in records:buckets[a.inv(r['partial'],r['observations'])].add(a.canon(r['partial'],r['observations']))
    for r in roots:
        sol=a.make_audit(r,'uniform');key=a.canon(a.known(sol,sol.root),r['o']);assert key not in keys;keys.add(key)
        if r['kind']!='prior_deep':assert key not in old and r['seed'] not in oldseeds
        if not r['kind'].startswith('dev') and any(k[0]==len(r['o']) and k[1]==len(r['k']) for k in buckets):
            todo=[sol.root];seen=set()
            while todo:
                s=todo.pop()
                if s in seen or sol.leaf(s):continue
                seen.add(s);counts['reachable']+=1;k=a.known(sol,s);i=a.inv(k,r['o'])
                if i in buckets:
                    counts['comparisons']+=1;x=a.canon(k,r['o'])
                    if x in buckets[i]:bad.add(x)
                for _,cs in sol.options(s):todo.extend(cs)
        sol.close()
    keep=[r for r in records if a.canon(r['partial'],r['observations']) not in bad];assert retained==keep;counts['removed']=len(records)-len(keep);return dict(counts)

def summary(rows):
    out={}
    for kind in ('main','fresh_deep','prior_deep'):
        out[kind]={}
        for prior in g.m.PRIORS:
            rr=[r['reports'][prior] for r in rows if r['root']['kind']==kind];out[kind][prior]={}
            for price in g.PRICES:
                ans={}
                for arm in g.ARMS:
                    vals=[r['rows'][str(price)].get(arm,r['rows']['0'][arm]) for r in rr];q,c,o=map(statistics.mean,zip(*[[F(v,r['mass']) for v in a['pair']] for r,a in zip(rr,vals)]));counts=Counter()
                    for a0 in vals:counts.update(a0['counts'])
                    ans[arm]=dict(queries=float(q),mode_work=float(c),overhead=float(o),cost=float(q+price*(c+o)),cpu_seconds=sum(a0['cpu'] for a0 in vals),modes=dict(counts))
                out[kind][prior][str(price)]=ans
    return out

def main(path,workers,batch):
    roots=json.loads((path/'manifest31.json').read_text())['roots'];rows=json.loads((path/'receipt31.json').read_text());records=json.loads((path/'candidates31.json').read_text());train=json.loads((path/'train31.json').read_text());models=json.loads((path/'models31.json').read_text());assert [r['root'] for r in rows]==[r for r in roots if not r['kind'].startswith('dev')]
    assert models=={x:g.fit(train['records'],x=='charged') for x in ('tree','charged')}
    by=defaultdict(list)
    for r in records:by[r['seed']].append(r)
    reports={r['root']['seed']:r for r in rows};file=path/'audit_partial31.json';hashes={p.name:g.m.sha(p) for p in (path/'receipt31.json',path/'train31.json',path/'models31.json',path/'candidates31.json',path/'manifest31.json',Path(g.__file__),Path(__file__))}
    if file.exists():
        saved=json.loads(file.read_text());assert saved['sha256']==hashes;parts=saved['parts'];sp=saved['split']
    else:
        sp=split(path,roots,records,train['records']);assert sp==train['split'];parts=[];print('split',sp,flush=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for c in pool.map(job,[(r,by[r['seed']],reports.get(r['seed']),models) for r in roots[len(parts):len(parts)+batch]]):
            parts.append(c);g.m.dump(file,dict(sha256=hashes,parts=parts,split=sp))
    if len(parts)<len(roots):print('partial',len(parts),len(roots),flush=True);return
    counts=Counter()
    for c in parts:counts.update(c)
    assert counts['training_states']==len(records)
    export=path/'verified_dev.jsonl';export.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in train['records']));hashes[export.name]=g.m.sha(export)
    g.m.dump(path/'audit31.json',dict(counts=dict(counts),split=sp,summary=summary(rows),sha256=hashes));print('PASS',dict(counts),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--workers',type=int,default=4);p.add_argument('--batch',type=int,default=12);a0=p.parse_args();main(a0.directory,a0.workers,a0.batch)
