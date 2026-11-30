"""Independent tuple-posterior Bellman audit, tree replay and exhaustive tiny census."""
import argparse, hashlib, itertools, json, statistics
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
import game_comp25 as g


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def worlds(k):
    n=len(k[0]); perms=list(itertools.permutations(range(n)))
    return list(itertools.product(*[[p for p in perms if all(y<0 or p[x]==y for x,y in enumerate(row))] for row in k]))


def separated(table,obs,x,y):
    pending=[(x,y)]; seen=set()
    while pending:
        u,v=pending.pop()
        if (u,v) in seen: continue
        seen.add((u,v))
        if obs[u]!=obs[v]: return True
        for row in table:
            if row[u]>=0 and row[v]>=0: pending.append((row[u],row[v]))
    return False


def partition(t,o):
    ids={}; reps=[next(j for j in range(i+1) if not separated(t,o,i,j)) for i in range(len(o))]
    return tuple(ids.setdefault(x,len(ids)) for x in reps)


class Audit:
    def __init__(self,k,o):
        self.ws=worlds(k); self.o=o; self.ps=[partition(t,o) for t in self.ws]
        self.root=tuple(range(len(self.ws))); self.cells=list(itertools.product(range(len(k)),range(len(o))))
        self.dp=lru_cache(None)(self.solve); self.witness=lru_cache(None)(self.dist)
    def bins(self,s,cell):
        a,x=cell; groups=defaultdict(list)
        for i in s: groups[self.ws[i][a][x]].append(i)
        return list(map(tuple,groups.values()))
    def options(self,s):
        for cell in self.cells:
            cs=self.bins(s,cell)
            if len(cs)>1: yield cell,cs
    def leaf(self,s): return len({self.ps[i] for i in s})==1
    def solve(self,s):
        if self.leaf(s): return 0,0
        vals=[(len(s)+sum(self.dp(c)[0] for c in cs),1+max(self.dp(c)[1] for c in cs)) for _,cs in self.options(s)]
        return min(v[0] for v in vals), min(v[1] for v in vals)
    def actions(self,s):
        return {a:(len(s)+sum(self.dp(c)[0] for c in cs),1+max(self.dp(c)[1] for c in cs)) for a,cs in self.options(s)}
    def known(self,s):
        r=[[-1]*len(self.o) for _ in self.ws[0]]
        for a,x in self.cells:
            ys={self.ws[i][a][x] for i in s}
            if len(ys)==1:r[a][x]=ys.pop()
        return r
    def dist(self,s):
        k=self.known(s);inv=[[-1]*len(self.o) for _ in k]
        for a,row in enumerate(k):
            for x,y in enumerate(row):
                if y>=0:inv[a][y]=x
        return sum(separated(k+inv,self.o,x,y) for x,y in itertools.combinations(range(len(self.o)),2))
    def choose(self,s,policy):
        if policy in ('optimal_mean','optimal_worst'):
            index=0 if policy=='optimal_mean' else 1
            return min(self.actions(s).items(),key=lambda v:(v[1][index],v[0]))[0]
        if policy=='lex':return min(a for a,_ in self.options(s))
        prior=Counter(self.ps[i] for i in s);m=len(s);values=[]
        for a,cs in self.options(s):
            if policy=='witness':
                d=[self.witness(c) for c in cs];score=(min(d),Fraction(sum(d),len(d)))
            else:
                # Posterior variance formula, independent of the implementation's Gini subtraction.
                q=Fraction(0)
                for c in cs:
                    hist=Counter(self.ps[i] for i in c)
                    q+=Fraction(len(c),m)*sum((Fraction(hist[p],len(c))-Fraction(prior[p],m))**2 for p in prior)
                r=1-sum(Fraction(len(c),m)**2 for c in cs)
                score=(q,r) if policy=='gini' else (r,q)
            values.append((score,a))
        return max(values,key=lambda v:(v[0],-v[1][0],-v[1][1]))[1]
    def replay(self,tree,policy,primary,counts):
        # Receipt masks refer to the primary enumeration order. Reindex by table.
        ids={w:i for i,w in enumerate(self.ws)}
        index=[ids[w] for w in primary]
        lookup={tuple(sorted(index[j] for j in range(len(index)) if int(v['mask'],16)>>j&1)):v for v in tree}
        assert len(lookup)==len(tree); visited=set()
        def walk(s):
            assert s in lookup and s not in visited;visited.add(s);v=lookup[s]
            if self.leaf(s):
                assert tuple(v['partition'])==self.ps[s[0]] and 'cell' not in v
                counts['terminal_leaves']+=1; counts['certified_completion_paths']+=len(s); return 0,0
            a=tuple(v['cell']);assert a==self.choose(s,policy);counts['policy_decisions']+=1
            vals=[walk(c) for c in self.bins(s,a)];return len(s)+sum(v[0] for v in vals),1+max(v[1] for v in vals)
        result=walk(self.root);assert len(visited)==len(tree);return result
    def close(self): self.dp.cache_clear();self.witness.cache_clear()


def tiny():
    partials=set()
    for t in itertools.permutations(range(4)):
        for mask in range(16):partials.add(tuple(y if mask>>x&1 else -1 for x,y in enumerate(t)))
    counts=Counter()
    for k in sorted(partials):
        for o in itertools.product(range(2),repeat=4):
            a=Audit([k],o);b=g.Solver([k],o);assert set(a.ws)==set(b.worlds)
            assert all(partition(t,o)==g.partition(t,o) for t in a.ws)
            assert a.dp(a.root)==b.bellman(b.full)[:2]
            assert a.actions(a.root)=={tuple(v['cell']):(v['sum_cost'],v['worst_cost']) for v in b.actions(b.full)} if not a.leaf(a.root) else b.terminal(b.full)
            counts['cases']+=1;counts['nonterminal']+=not a.leaf(a.root);counts['completion_labels']+=len(a.ws)
            a.close();b.clear()
    return dict(counts)


def main(directory):
    receipt=json.loads((directory/'receipt.json').read_text());counts=Counter();export=[json.loads(s) for s in (directory/'dev_candidates.jsonl').read_text().splitlines()];by_root=defaultdict(list)
    assert receipt['source_sha256']==sha(g.__file__)
    for e in export:by_root[e['root']].append(e)
    assert len({r['seed'] for r in receipt['records']})==len(receipt['records'])
    for root in receipt['records']:
        k,o=root['partial'],root['observations'];a=Audit(k,o);primary=g.completions(k);assert set(primary)==set(a.ws)
        assert len(a.ws)==root['completions'] and len(set(a.ps))==root['hypotheses']
        assert all(partition(t,o)==g.partition(t,o) for t in a.ws)
        expected=a.dp(a.root);assert expected==(root['optimal_sum'],root['optimal_worst'])
        assert a.actions(a.root)=={tuple(v['cell']):(v['sum_cost'],v['worst_cost']) for v in root['actions']}
        for policy,r in root['policies'].items():
            val=a.replay(r['tree'],policy,primary,counts);assert val==(r['sum_cost'],r['worst']) and Fraction(val[0],len(a.ws))==Fraction(r['mean'])
        if root['split']=='dev':
            states=[v for v in root['policies']['optimal_mean']['tree'] if 'cell' in v]
            assert len(states)==len(by_root[root['root']]);index={t:i for i,t in enumerate(a.ws)}
            for state,e in zip(states,by_root[root['root']]):
                s=tuple(sorted(index[t] for j,t in enumerate(primary) if int(state['mask'],16)>>j&1));v=e['target'];m=len(s);opt,worst=a.dp(s)
                assert e['task']['partial']==a.known(s) and e['task']['observations']==o
                assert v['completions']==m and Fraction(v['optimal_mean'])==Fraction(opt,m) and v['optimal_worst']==worst
                acts=a.actions(s);assert set(acts)=={tuple(x['cell']) for x in v['actions']}
                for x in v['actions']:
                    cost,w=acts[tuple(x['cell'])];assert Fraction(x['expected'])==Fraction(cost,m) and x['worst']==w
                    assert Fraction(x['expected_regret'])==Fraction(cost-opt,m) and x['worst_regret']==w-worst
                    counts['export_action_labels']+=1
                counts['export_records']+=1
        else:assert root['root'] not in by_root
        counts['roots']+=1;counts['completion_labels']+=len(a.ws);counts['independent_dp_states']+=a.dp.cache_info().currsize;a.close()
    assert counts['export_records']==len(export)
    tc=tiny();out=directory/'verified_dev.jsonl';out.write_bytes((directory/'dev_candidates.jsonl').read_bytes())
    summary={}
    for split in ('dev','confirm'):
        roots=[r for r in receipt['records'] if r['split']==split];summary[split]={}
        for policy in g.POLICIES:
            means=[Fraction(r['policies'][policy]['mean']) for r in roots];worsts=[r['policies'][policy]['worst'] for r in roots];reg=[v-Fraction(r['optimal_sum'],r['completions']) for v,r in zip(means,roots)]
            summary[split][policy]=dict(mean=float(statistics.mean(means)),worst_mean=statistics.mean(worsts),mean_regret=float(statistics.mean(reg)),mean_optimal_roots=sum(v==0 for v in reg),worst_optimal_roots=sum(v==r['optimal_worst'] for v,r in zip(worsts,roots)),max_mean_regret=str(max(reg)))
    audit=dict(counts=dict(counts),tiny=tc,summary=summary,sha256={p.name:sha(p) for p in (directory/'receipt.json',out,Path(g.__file__),Path(__file__))})
    (directory/'audit.json').write_text(json.dumps(audit,indent=2)+'\n');print(json.dumps(audit,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args();main(a.directory)
