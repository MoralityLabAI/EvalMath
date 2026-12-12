"""Exact price-dependent metareasoning for finite permutation posteriors."""
import argparse, hashlib, itertools, json, time
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import game_comp27 as g
import game_comp26 as w

MODES=('lex','response','gini','terminal','gini2','pruned')
PRIORS=('uniform','anchor')
PRICES=tuple(map(F,('0','1/10000','1/1000','1/100','1/10','1')))
STRATA=((5,(4,3)),(6,(4,3)),(7,(5,3)))

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,x):
    tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(x,separators=(',',':'))+'\n');tmp.replace(p)

def hull(lines):
    """Lower envelope on lambda>=0. Lines (weighted queries, work, first mode)."""
    by={}
    for q,c,d in lines:
        x=(q,c,d)
        if c not in by or (q,d)<(by[c][0],by[c][2]):by[c]=x
    stack=[]
    for q,c,d in sorted(by.values(),key=lambda z:-z[1]):
        while stack:
            t,p,k,_=stack[-1];cross=F(q-p,k-c)
            if t is None or cross>t:break
            stack.pop()
        stack.append((cross if stack else None,q,c,d))
    i=max(i for i,r in enumerate(stack) if r[0] is None or r[0]<=0)
    return ((F(0),*stack[i][1:]),*stack[i+1:])

def at(front,price):
    return next((q,c,d) for t,q,c,d in reversed(front) if t<=price)

def mode_rows(sol,s):
    opts=sol.opts(s);n=len(opts);mass=sol.mass(s);rows=[]
    for a,cs in opts:
        stop=sum(sol.mass(c) for c in cs if sol.leaf(c));res=sum(sol.impurity(c) for c in cs);response=-sum(sol.mass(c)**2 for c in cs)
        rows.append((a,cs,stop,res,response))
    def gkey(r):return r[3],-r[4],r[0]
    gi=sorted(rows,key=gkey);term=sorted(rows,key=lambda r:(-r[2],*gkey(r)))
    def look(rs):
        if len(rs)==1:return rs[0][0],n
        vals=[];work=n+len(rs)
        for a,cs,stop,_,_ in rs:
            risk=F(0)
            for c in cs:
                if sol.leaf(c):continue
                work+=len(sol.opts(c));risk+=sum(sol.impurity(z) for z in sol.children(c,sol.gini(c)))
            vals.append((-stop,risk,a))
        return min(vals)[2],work
    return ((opts[0][0],1),(max(rows,key=lambda r:(r[4],-r[3],-r[0][0],-r[0][1]))[0],n),(gi[0][0],n),(term[0][0],n),look(gi[:2]),look([r for r in rows if r[2]==term[0][2]]))

class Meta:
    def __init__(self,sol):
        self.sol=sol
        for name in ('modes','front','fixed'):
            setattr(self,name,lru_cache(None)(getattr(self,name)))
    def modes(self,s):return mode_rows(self.sol,s)
    def option(self,s,d):
        sol=self.sol;a,c=self.modes(s)[d];children=sol.children(s,a);fronts=[self.front(z) for z in children];times=sorted({t for f in fronts for t,*_ in f});m=sol.mass(s)
        for t in times:
            vs=[at(f,t) for f in fronts]
            yield m+sum(v[0] for v in vs),m*c+sum(v[1] for v in vs),d
    def front(self,s):
        if self.sol.leaf(s):return ((F(0),0,0,-1),)
        # Same query at greater local work is dominated; retain earliest mode at equal work.
        best={}
        for d,(a,c) in enumerate(self.modes(s)):
            if a not in best or (c,d)<best[a]:best[a]=(c,d)
        return hull(v for _,d in best.values() for v in self.option(s,d))
    def fixed(self,s,d):
        if self.sol.leaf(s):return 0,0
        a,c=self.modes(s)[d];vs=[self.fixed(z,d) for z in self.sol.children(s,a)];m=self.sol.mass(s)
        return m+sum(v[0] for v in vs),m*c+sum(v[1] for v in vs)
    def values(self,s,price):
        sol=self.sol;m=sol.mass(s);v=[]
        for d,(a,c) in enumerate(self.modes(s)):
            z=[at(self.front(x),price) for x in sol.children(s,a)];q=m+sum(x[0] for x in z);work=m*c+sum(x[1] for x in z)
            v.append(dict(mode=MODES[d],cell=a,local_work=c,queries=q,work=work,value=str(F(q)+price*work)))
        return v
    def policy(self,s,price):
        # Reconstruct optimal meta-policy with exact label leaves.
        sol=self.sol;nodes=[];counts=Counter()
        def visit(x):
            if sol.leaf(x):
                label=sol.parts[next(i for i,m in enumerate(sol.labels) if x&m==x)];nodes.append(dict(mask=hex(x),label=label));counts['leaves']+=1;return 0,0
            q,c,d=at(self.front(x),price);a,local=self.modes(x)[d];nodes.append(dict(mask=hex(x),mode=MODES[d],cell=a,local_work=local));counts[MODES[d]]+=1
            vs=[visit(y) for y in sol.children(x,a)];m=sol.mass(x);pair=(m+sum(v[0] for v in vs),m*local+sum(v[1] for v in vs));assert pair==(q,c)
            return pair
        totals=visit(s);return dict(tree=nodes,counts=dict(counts),pair=totals)
    def clear(self):
        for name in ('modes','front','fixed'):getattr(self,name).cache_clear()

def generate(p,per):
    # Root novelty against archived earlier manifests (not all previous descendants).
    previous=json.loads((p/'manifest.json').read_text())+json.loads((p/'test_manifest.json').read_text())
    used={g.canonical(r['k'],r['o']) for r in previous};counts=Counter();out=[]
    for split,off in [('dev',49000000),('confirm',50000000)]:
        for si,(n,holes) in enumerate(STRATA):
            count=0
            for attempt in range(10000):
                seed=off+si*100000+attempt;k,o=g.old.make_case(n,holes,seed);counts['attempts']+=1
                sol=w.Solver(k,o,'uniform',seed)
                if sol.leaf(sol.full):counts['terminal']+=1;sol.clear();continue
                key=g.canonical(g.known(sol,sol.full),o);sol.clear()
                if key in used:counts['duplicate']+=1;continue
                used.add(key);out.append(dict(split=split,stratum=si,seed=seed,k=k,o=o));count+=1
                if count==per:break
            assert count==per
    return out,dict(counts)

def job(root):
    reports={};records=[]
    for prior in PRIORS:
        sol=w.Solver(root['k'],root['o'],prior,root['seed']);meta=Meta(sol);s=sol.full;start=time.process_time();front=meta.front(s);secs=time.process_time()-start;mass=sol.mass(s);fix={d:meta.fixed(s,i) for i,d in enumerate(MODES)};policies={str(price):meta.policy(s,price) for price in PRICES}
        # The unrestricted query oracle is a lower bound for all menu policies.
        opt=sol.dp(s)[0];assert front[0][1]>=opt
        reports[prior]=dict(mass=mass,support=len(sol.ws),labels=len(sol.labels),query_opt=opt,front=[[str(t),q,c,MODES[d]] for t,q,c,d in front],fixed=fix,policies=policies,states=meta.front.cache_info().currsize,unrestricted_states=sol.dp.cache_info().currsize,cpu=secs)
        if root['split']=='dev':
            states={int(v['mask'],16) for pol in policies.values() for v in pol['tree'] if 'cell' in v};states=sorted(states,key=lambda x:(x!=s,hashlib.sha256(f'{root["seed"]}:{x:x}'.encode()).digest()))[:12]
            for x in states:
                m=sol.mass(x);labels=[]
                for price in PRICES:
                    q,c,d=at(meta.front(x),price);optval=F(q)+price*c;vals=meta.values(x,price)
                    for v in vals:v['regret']=str((F(v['value'])-optval)/m)
                    assert min(F(v['value']) for v in vals)==optval
                    labels.append(dict(price=str(price),optimal_value=str(optval/m),chosen=MODES[d],modes=vals))
                records.append(dict(seed=root['seed'],prior=prior,mask=hex(x),task=dict(partial=g.known(sol,x),observations=root['o'],weights=[sol.w[i] for i in sol.ids(x)],mass=m,work_contract='lex=1; one-step=all informative candidate scores; two-step adds first lookahead and second-action scores'),target=labels))
        meta.clear();sol.clear()
    return dict(root=root,reports=reports),records

def filter_records(records,roots):
    buckets=defaultdict(set)
    for r in records:
        t=r['task'];buckets[g.invariant(t['partial'],t['observations'])].add(g.canonical(t['partial'],t['observations']))
    forbidden=set();counts=Counter()
    for r in roots:
        if r['split']!='confirm':continue
        sol=w.Solver(r['k'],r['o'],'uniform',r['seed']);todo=[sol.full];seen=set()
        while todo:
            s=todo.pop()
            if s in seen:continue
            seen.add(s)
            if sol.leaf(s):continue
            counts['reachable']+=1;k=g.known(sol,s);i=g.invariant(k,r['o'])
            if i in buckets:
                counts['canonical_checks']+=1;key=g.canonical(k,r['o'])
                if key in buckets[i]:forbidden.add(key)
            for _,cs in sol.opts(s):todo.extend(cs)
        sol.clear()
    keep=[r for r in records if g.canonical(r['task']['partial'],r['task']['observations']) not in forbidden];counts['removed']=len(records)-len(keep);counts['forbidden_orbits']=len(forbidden)
    return keep,dict(counts)

def main(p,per,workers):
    manifest=p/'manifest29.json';file=p/'receipt29.json';candidates=p/'candidates29.json'
    if manifest.exists():data=json.loads(manifest.read_text());roots=data['roots'];assert data['per']==per and data['source']==sha(__file__)
    else:
        roots,screen=generate(p,per);data=dict(roots=roots,screen=screen,per=per,source=sha(__file__));dump(manifest,data)
    rows=json.loads(file.read_text()) if file.exists() else [];records=json.loads(candidates.read_text()) if candidates.exists() else [];assert [r['root'] for r in rows]==roots[:len(rows)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for row,rs in pool.map(job,roots[len(rows):]):
            rows.append(row);records.extend(rs);dump(file,rows);dump(candidates,records);print(len(rows),row['root']['seed'],[(p,len(v['front']),v['states']) for p,v in row['reports'].items()],flush=True)
    keep,split=filter_records(records,roots);(p/'verified_dev.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in keep));dump(p/'split29.json',split);print('export',len(records),len(keep),split,flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('directory',type=Path);a.add_argument('--per',type=int,default=4);a.add_argument('--workers',type=int,default=4);p=a.parse_args();main(p.directory,p.per,p.workers)
