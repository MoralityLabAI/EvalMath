"""Weighted exact quotient decisions, sampled scores and two-step lookahead."""
import argparse, hashlib, json, random, time, itertools
from collections import Counter, defaultdict
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
import game_comp25 as old

ARMS=('optimal','worst','gini','sample16','sample64','look2','uniform_gini','lex')
PRIORS=('uniform','anchor')
SMALL=((6,(5,)),(7,(6,)),(7,(4,4)),(8,(5,3)))

def weights(ws,k,prior):
    cells=[(a,x) for a,row in enumerate(k) for x,y in enumerate(row) if y<0]
    return [1 if prior=='uniform' else 2**sum(t[a][x]==ws[0][a][x] for a,x in cells) for t in ws]

class Solver:
    def __init__(self,k,o,prior,seed):
        self.o=tuple(o);self.seed=seed;self.ws=old.completions(k);self.w=weights(self.ws,k,prior);self.full=(1<<len(self.ws))-1
        labels=defaultdict(int);cells=defaultdict(lambda:defaultdict(int))
        for i,t in enumerate(self.ws):
            bit=1<<i;labels[old.partition(t,self.o)]|=bit
            for a,row in enumerate(k):
                for x,y in enumerate(row):
                    if y<0:cells[a,x][t[a][x]]|=bit
        self.labels=tuple(labels.values());self.parts=list(labels);self.cells=dict(sorted(cells.items()))
        for name in ('mass','opts','leaf','dp','impurity','gini','pick','evaluate'):
            setattr(self,name,lru_cache(None)(getattr(self,name)))
    @staticmethod
    def ids(s):
        while s:
            bit=s&-s;yield bit.bit_length()-1;s^=bit
    def mass(self,s):return sum(self.w[i] for i in self.ids(s))
    def children(self,s,a):return tuple(s&m for m in self.cells[a].values() if s&m)
    def opts(self,s):return [(a,cs) for a in self.cells if len(cs:=self.children(s,a))>1]
    def leaf(self,s):return any(s&m==s for m in self.labels)
    def dp(self,s):
        if self.leaf(s):return 0,0,None,None
        rows=[(self.mass(s)+sum(self.dp(c)[0] for c in cs),1+max(self.dp(c)[1] for c in cs),a) for a,cs in self.opts(s)]
        e=min(rows,key=lambda v:(v[0],v[2]));w=min(rows,key=lambda v:(v[1],v[2]));return e[0],w[1],e[2],w[2]
    def impurity(self,s):
        w=self.mass(s);return w-sum(F(self.mass(s&m)**2,w) for m in self.labels if s&m)
    def gini(self,s,mode='weighted'):
        if mode=='uniform':mass=int.bit_count
        elif mode=='weighted':mass=self.mass
        else:
            n=int(mode);seed=int.from_bytes(hashlib.sha256(f'{self.seed}:{s:x}:{n}'.encode()).digest()[:8],'big')
            ids=list(self.ids(s));draw=Counter(random.Random(seed).choices(ids,weights=[self.w[i] for i in ids],k=n))
            def mass(mask):return sum(v for i,v in draw.items() if mask>>i&1)
        def score(v):
            a,cs=v;cs=[c for c in cs if mass(c)]
            return (sum(F(sum(mass(c&m)**2 for m in self.labels if c&m),mass(c)) for c in cs),-sum(mass(c)**2 for c in cs),-a[0],-a[1])
        return max(self.opts(s),key=score)[0]
    def pick(self,s,arm):
        if arm=='optimal':return self.dp(s)[2]
        if arm=='worst':return self.dp(s)[3]
        if arm=='lex':return self.opts(s)[0][0]
        if arm=='gini':return self.gini(s)
        if arm=='uniform_gini':return self.gini(s,'uniform')
        if arm.startswith('sample'):return self.gini(s,arm[6:])
        assert arm=='look2'
        def score(v):
            a,cs=v;nt=[c for c in cs if not self.leaf(c)]
            cost=self.mass(s)+sum(self.mass(c) for c in nt)
            residual=sum(self.impurity(z) for c in nt for z in self.children(c,self.gini(c)))
            return cost,residual,a
        return min(self.opts(s),key=score)[0]
    def evaluate(self,s,arm):
        if self.leaf(s):return 0,0
        vs=[self.evaluate(c,arm) for c in self.children(s,self.pick(s,arm))]
        return self.mass(s)+sum(v[0] for v in vs),1+max(v[1] for v in vs)
    def actions(self,s):
        opt,worst,_,_=self.dp(s);w=self.mass(s)
        return [dict(cell=a,expected=str(F(w+sum(self.dp(c)[0] for c in cs),w)),regret=str(F(w+sum(self.dp(c)[0] for c in cs)-opt,w)),worst=1+max(self.dp(c)[1] for c in cs),worst_regret=1+max(self.dp(c)[1] for c in cs)-worst) for a,cs in self.opts(s)]
    def tree(self,arm):
        rows=[];todo=[self.full]
        while todo:
            s=todo.pop()
            if self.leaf(s):rows.append(dict(mask=hex(s),label=self.parts[next(i for i,m in enumerate(self.labels) if s&m==s)]));continue
            a=self.pick(s,arm);rows.append(dict(mask=hex(s),cell=a));todo.extend(self.children(s,a))
        return rows
    def report(self):
        start=time.process_time();s=self.full;opt,worst,_,_=self.dp(s);seconds=time.process_time()-start;w=self.mass(s);arms={}
        for arm in ARMS:
            start=time.process_time();total,mx=self.evaluate(s,arm);tree=self.tree(arm)
            arms[arm]=dict(total=total,worst=mx,mean=str(F(total,w)),regret=str(F(total-opt,w)),tree=tree,cpu=time.process_time()-start)
        return dict(weights=self.w,weight=w,hypotheses=len(self.labels),opt=opt,worst=worst,actions=self.actions(s),arms=arms,dp_states=self.dp.cache_info().currsize,optimal_cpu=seconds)
    def clear(self):
        for name in ('mass','opts','leaf','dp','impurity','gini','pick','evaluate'):getattr(self,name).cache_clear()

def small_roots():
    used=set();out=[]
    for si,(n,unknown) in enumerate(SMALL):
        count=0
        for attempt in range(20000):
            seed=760000+si*20000+attempt;k,o=old.make_case(n,unknown,seed);key=(tuple(map(tuple,k)),tuple(o))
            if key in used:continue
            if len({old.partition(w,o) for w in old.completions(k)})==1:continue
            used.add(key);out.append(dict(seed=seed,kind='small',stratum=si,k=k,obs=o));count+=1
            if count==8:break
        assert count==8
    return out

def physical_roots(b):
    """Offline ambiguity-conditioned masks of fresh physical worlds (privileged screening)."""
    import game_comp21 as g
    out=[];tested=0
    for i in range(5000):
        seed=860000+b*10000+i;r=(2,3,5)[i%3];family=('sparse','cluster','quadratic','opaque')[i%4]
        t,o,p=g.world(b,4,r,seed,family);p=p.tolist();t=t.tolist();o=o.tolist();reps=[p.index(j) for j in range(max(p)+1)]
        qo=[o[x] for x in reps];q=[[p[row[x]] for x in reps] for row in t];single=[j for j in range(len(reps)) if p.count(j)==1]
        if len(single)<5:continue
        rng=random.Random(seed+1);a=rng.randrange(4);selected=rng.sample(single,5);k=[row.copy() for row in q]
        for x in selected:k[a][x]=-1
        tested+=1;label=old.partition(q,qo);ambiguous=False
        for x,y in itertools.combinations(selected,2):
            z=[row.copy() for row in q];z[a][x],z[a][y]=z[a][y],z[a][x]
            if old.partition(z,qo)!=label:ambiguous=True;break
        if not ambiguous:continue
        physical=[row.copy() for row in t]
        for x in selected:physical[a][reps[x]]=-1
        out.append(dict(seed=seed,kind='physical',width=b,family=family,k=k,obs=qo,physical=physical,physical_obs=o,projection=p,screened=tested))
        if len(out)==8:break
    assert len(out)==8,(b,tested,len(out));return out

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--batch',type=int,default=48);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    manifest=small_roots()+physical_roots(6)+physical_roots(7);file=a.out/'receipt.json';rows=json.loads(file.read_text()) if file.exists() else []
    assert [r['seed'] for r in rows]==[r['seed'] for r in manifest[:len(rows)]]
    for root in manifest[len(rows):len(rows)+a.batch]:
        reports={}
        for prior in PRIORS:
            solver=Solver(root['k'],root['obs'],prior,root['seed']);assert not solver.leaf(solver.full)
            reports[prior]=solver.report();solver.clear()
        rows.append(dict(root,reports=reports));tmp=file.with_suffix('.tmp');tmp.write_text(json.dumps(rows,separators=(',',':'))+'\n');tmp.replace(file)
        print(len(rows),root['seed'],root['kind'],len(reports['uniform']['weights']),{p:{a:reports[p]['arms'][a]['mean'] for a in ('optimal','gini','sample16','look2')} for p in PRIORS},flush=True)

if __name__=='__main__':main()
