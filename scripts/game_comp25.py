"""Exact finite decision trees for identifying a behavioral partition (stdlib)."""
import argparse, hashlib, itertools, json, random, time
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

POLICIES = ('optimal_mean', 'optimal_worst', 'gini', 'response', 'witness', 'lex')
STRATA = ((4,(4,)), (5,(4,)), (6,(4,)), (5,(4,3)), (6,(4,3)), (7,(3,3,3)))


def partition(table, obs):
    p = tuple(obs)
    while True:
        ids = {}
        q = tuple(ids.setdefault((p[x], *(p[row[x]] for row in table)), len(ids)) for x in range(len(obs)))
        if q == p: return p
        p = q


def completions(k):
    n = len(k[0]); choices = []
    for row in k:
        missing = [x for x,y in enumerate(row) if y == -1]
        known = [y for y in row if y != -1]
        assert len(set(known)) == len(known) and all(0 <= y < n for y in known)
        free = sorted(set(range(n)) - set(known)); rows = []
        for ys in itertools.permutations(free):
            r = list(row)
            for x,y in zip(missing,ys): r[x] = y
            rows.append(tuple(r))
        choices.append(rows)
    return list(itertools.product(*choices))


def forced_distinctions(k, obs):
    n = len(obs); inv = []
    for row in k:
        r = [-1]*n
        for x,y in enumerate(row):
            if y >= 0: r[y] = x
        inv.append(r)
    pairs = list(itertools.combinations(range(n),2))
    d = {(x,y) for x,y in pairs if obs[x] != obs[y]}
    while True:
        new = d | {(x,y) for x,y in pairs if any(r[x]>=0 and r[y]>=0 and tuple(sorted((r[x],r[y]))) in d for r in list(k)+inv)}
        if new == d: return len(d)
        d = new


class Solver:
    def __init__(self,k,obs):
        self.obs=tuple(obs); self.k=k; self.worlds=completions(k)
        self.full=(1<<len(self.worlds))-1; self.labels={}; self.cells={}; self.n=len(obs); self.a=len(k)
        for i,t in enumerate(self.worlds):
            p=partition(t,obs); bit=1<<i; self.labels[p]=self.labels.get(p,0)|bit
            for a,row in enumerate(t):
                for x,y in enumerate(row):
                    cell=self.cells.setdefault((a,x),{}); cell[y]=cell.get(y,0)|bit
        self.bellman=lru_cache(None)(self._bellman); self.known=lru_cache(None)(self._known)
        self.dist=lru_cache(None)(lambda s:forced_distinctions(self.known(s),self.obs))
        self.evaluate=lru_cache(None)(self._evaluate)

    def terminal(self,s): return any(s&m==s for m in self.labels.values())

    def options(self,s):
        for cell,ys in self.cells.items():
            children=tuple(s&m for m in ys.values() if s&m)
            if len(children)>1: yield cell,children

    def _known(self,s):
        rows=[[-1]*self.n for _ in range(self.a)]
        for (a,x),ys in self.cells.items():
            v=[y for y,m in ys.items() if m&s]
            if len(v)==1: rows[a][x]=v[0]
        return rows

    def _bellman(self,s):
        if self.terminal(s): return 0,0,None,None
        records=[]
        for cell,children in self.options(s):
            sub=[self.bellman(c) for c in children]
            records.append((s.bit_count()+sum(x[0] for x in sub),1+max(x[1] for x in sub),cell))
        assert records
        mean=min(records,key=lambda v:(v[0],v[2])); worst=min(records,key=lambda v:(v[1],v[2]))
        return mean[0],worst[1],mean[2],worst[2]

    def choose(self,s,policy):
        if policy in ('optimal_mean','optimal_worst'): return self.bellman(s)[2 if policy=='optimal_mean' else 3]
        if policy=='lex': return min(cell for cell,_ in self.options(s))
        candidates=[]
        for cell,children in self.options(s):
            if policy=='witness':
                ds=[self.dist(c) for c in children]; score=(min(ds),Fraction(sum(ds),len(ds)))
            else:
                gini=sum(Fraction(sum((c&mask).bit_count()**2 for mask in self.labels.values()),c.bit_count()) for c in children)
                diversity=-sum(c.bit_count()**2 for c in children)
                score=(gini,diversity) if policy=='gini' else (diversity,gini)
            candidates.append((score,cell))
        return max(candidates,key=lambda t:(*t[0],-t[1][0],-t[1][1]))[1]

    def _evaluate(self,s,policy):
        if self.terminal(s): return 0,0
        cell=self.choose(s,policy); children=[s&m for m in self.cells[cell].values() if s&m]
        assert len(children)>1
        vs=[self.evaluate(c,policy) for c in children]
        return s.bit_count()+sum(v[0] for v in vs),1+max(v[1] for v in vs)

    def actions(self,s):
        return [dict(cell=cell,sum_cost=s.bit_count()+sum(self.bellman(c)[0] for c in cs),worst_cost=1+max(self.bellman(c)[1] for c in cs)) for cell,cs in self.options(s)]

    def tree(self,policy):
        rows=[]
        def rec(s):
            if self.terminal(s):
                p=next(p for p,m in self.labels.items() if s&m==s); rows.append(dict(mask=hex(s),partition=p)); return
            a,x=self.choose(s,policy); rows.append(dict(mask=hex(s),cell=[a,x]))
            for m in self.cells[a,x].values():
                if s&m: rec(s&m)
        rec(self.full); return rows

    def report(self,root,export):
        s=self.full; opt=self.bellman(s); policies={}
        for policy in POLICIES:
            total,worst=self.evaluate(s,policy)
            policies[policy]=dict(sum_cost=total,mean=str(Fraction(total,len(self.worlds))),worst=worst,tree=self.tree(policy))
        assert policies['optimal_mean']['sum_cost']==opt[0] and policies['optimal_worst']['worst']==opt[1]
        if export is not None:
            for item in policies['optimal_mean']['tree']:
                state=int(item['mask'],16)
                if self.terminal(state): continue
                mean,worst,_,_=self.bellman(state); count=state.bit_count()
                export.append(dict(root=root,task=dict(partial=self.known(state),observations=self.obs,promise='independent permutation actions',prior='uniform compatible completions',objective='identify minimal observation congruence'),target=dict(completions=count,optimal_mean=str(Fraction(mean,count)),optimal_worst=worst,actions=[dict(cell=a['cell'],expected=str(Fraction(a['sum_cost'],count)),worst=a['worst_cost'],expected_regret=str(Fraction(a['sum_cost']-mean,count)),worst_regret=a['worst_cost']-worst) for a in self.actions(state)])))
        out=dict(completions=len(self.worlds),hypotheses=len(self.labels),optimal_sum=opt[0],optimal_worst=opt[1],actions=self.actions(s),policies=policies,dp_states=self.bellman.cache_info().currsize)
        self.clear(); return out

    def clear(self):
        for fn in (self.bellman,self.known,self.dist,self.evaluate): fn.cache_clear()


def make_case(n,unknown,seed):
    rng=random.Random(seed); k=[]
    for u in unknown:
        row=list(range(n)); rng.shuffle(row)
        for x in rng.sample(range(n),u): row[x]=-1
        k.append(row)
    obs=[0]*(n//2)+[1]*(n-n//2); rng.shuffle(obs); return k,obs


def campaign(out,per_split=8):
    records=[]; export=[]; screened=Counter(); start=time.perf_counter()
    for split,offset in [('dev',72900),('confirm',73900)]:
        for si,(n,unknown) in enumerate(STRATA):
            accepted=0; attempt=0
            while accepted<per_split:
                seed=offset*1000+si*10000+attempt; attempt+=1; assert attempt<10000
                k,obs=make_case(n,unknown,seed); solver=Solver(k,obs); screened[split,si]+=1
                if solver.terminal(solver.full): solver.clear(); continue
                root=f'{split}-{si}-{seed}'; report=solver.report(root,export if split=='dev' else None)
                records.append(dict(root=root,split=split,stratum=si,seed=seed,partial=k,observations=obs,**report)); accepted+=1
            print(split,si,'accepted',accepted,'screened',attempt,flush=True)
    out.mkdir(parents=True,exist_ok=True)
    receipt=dict(records=records,screened={f'{k[0]}/{k[1]}':v for k,v in screened.items()},strata=STRATA,per_split=per_split,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),elapsed_seconds=time.perf_counter()-start)
    (out/'receipt.json').write_text(json.dumps(receipt,separators=(',',':'))+'\n')
    (out/'dev_candidates.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in export))
    print('roots',len(records),'export candidates',len(export),'seconds',receipt['elapsed_seconds'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,required=True); p.add_argument('--per-split',type=int,default=8); a=p.parse_args()
    campaign(a.out,a.per_split)
