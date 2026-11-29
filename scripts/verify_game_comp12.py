"""Independent product-graph receipt audit plus exhaustive tiny completion census."""
import argparse
from collections import Counter, deque
import itertools
import json
import hashlib
from pathlib import Path


def equivalence(t, obs):
    n=len(obs); pairs=list(itertools.combinations(range(n),2))
    rev={}
    for a,row in enumerate(t):
        for x,y in pairs:
            if row[x]>=0 and row[y]>=0:
                key=tuple(sorted((row[x],row[y])))
                rev.setdefault(key,[]).append((x,y))
    d={xy for xy in pairs if obs[xy[0]]!=obs[xy[1]]}; todo=deque(d)
    while todo:
        for v in rev.get(todo.popleft(),[]):
            if v not in d:d.add(v);todo.append(v)
    return d


def known_table(trace,n,a):
    k=[[-1]*n for _ in range(a)]
    for i,x,y in trace:
        assert k[i][x]==-1 and y not in k[i];k[i][x]=y
    return k


def universal(k,p):
    """Independently enumerate possible distinct successor pairs, not blocks."""
    n=len(p);b=max(p)+1;q=[[-1]*b for _ in k]
    for a,row in enumerate(k):
        free=set(range(n))-set(row);poss=[{y} if y>=0 else free for y in row]
        for x,y in itertools.combinations(range(n),2):
            if p[x]==p[y] and any(p[u]!=p[v] for u in poss[x] for v in poss[y] if u!=v):
                return False,q
        for c in range(b):
            xs=[x for x in range(n) if p[x]==c];ts={p[y] for x in xs for y in poss[x]}
            if len(ts)==1:q[a][c]=next(iter(ts))
    return True,q


def verify_receipt(path):
    data=json.loads(path.read_text());counts=Counter()
    for root in data['roots']:
        t,o,g=root['table'],root['obs'],root['gold'];n=len(o);a=len(t)
        assert all(sorted(row)==list(range(n)) for row in t)
        truth=equivalence(t,o);pairs=list(itertools.combinations(range(n),2))
        assert truth=={(x,y) for x,y in pairs if g[x]!=g[y]}
        sizes=Counter(g);bound=a*(n-max(max(sizes.values()),sum(v==1 for v in sizes.values())))
        assert root['closure_lower_bound']==bound
        for run in root['runs']:
            trace=run['trace'];p=run['partition'];k=known_table(trace,n,a)
            assert len(trace)==run['queries'] and bound<=len(trace)<=a*(n-1)
            assert all(t[i][x]==y for i,x,y in trace)
            assert truth=={(x,y) for x,y in pairs if p[x]!=p[y]}
            obs=[o[p.index(c)] for c in range(max(p)+1)]
            assert all(o[x]==obs[p[x]] for x in range(n))
            ok,q=universal(k,p);assert ok
            d=equivalence(q,obs);assert len(d)==len(obs)*(len(obs)-1)//2
            counts['distinguished_class_pairs']+=len(d)
            for stage in run['stages']:
                sp=stage['partition'];sk=known_table(trace[:stage['end']],n,a)
                if stage['status']=='conflict':
                    for row in sk:
                        if row.count(-1)==1:row[row.index(-1)]=next(iter(set(range(n))-set(row)))
                    assert any(sp[x]==sp[y] and row[x]>=0 and row[y]>=0 and sp[row[x]]!=sp[row[y]] for row in sk for x,y in pairs)
                elif stage['status']=='nonminimal':
                    assert all(row.count(-1)<=1 for row in sk)
                else:assert stage['status']=='certified' and sp==p and stage['end']==len(trace)
                counts['stages']+=1
                if 'initial_counterexample' in stage:
                    c=stage['initial_counterexample'];row=c['completion'];i=c['action'];x,y=c['pair'];pre=known_table(trace[:c['at']],n,a)[i]
                    assert sorted(row)==list(range(n)) and all(z<0 or z==v for z,v in zip(pre,row))
                    assert sp[x]==sp[y] and sp[row[x]]!=sp[row[y]]
                    counts['counterexamples']+=1
            counts.update(roots=0,episodes=1,queries=len(trace),certificates=1)
        counts['roots']+=1
    return dict(counts,receipt_sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def partitions(n):
    def gen(p):
        if len(p)==n:yield tuple(p);return
        for c in range(max(p)+2):yield from gen(p+[c])
    return gen([0])


def tiny_census():
    import numpy as np
    import game_comp12 as g
    n=4;perms=list(itertools.permutations(range(n)));partials={}
    for t in perms:
        for mask in range(1<<n):
            k=tuple(y if mask>>i&1 else -1 for i,y in enumerate(t))
            partials.setdefault(k,[]).append(t)
    counts=Counter()
    for p in partitions(n):
        def closed(t):return all(p[x]!=p[y] or p[t[x]]==p[t[y]] for x,y in itertools.combinations(range(n),2))
        for k,ts in partials.items():
            truth=all(closed(t) for t in ts);ok,q=universal([k],p)
            _,w=g.closure(np.array([k]),np.array(p));assert ok==truth==(w is None)
            if w is not None:
                t=w['completion'];x,y=w['pair'];assert tuple(t) in ts and p[x]==p[y] and p[t[x]]!=p[t[y]]
                counts['constructed_counterexamples']+=1
            counts['partial_partition_cases']+=1;counts['enumerated_completions']+=len(ts)
        for t in perms:
            if not closed(t):continue
            best=min(sum(y>=0 for y in k) for k,ts in partials.items() if t in ts and all(closed(u) for u in ts))
            assert best==g.lower_bound(np.array(p),1)
            counts['optimal_closure_bounds']+=1
    return dict(counts)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('receipt',type=Path);a=ap.parse_args()
    print(json.dumps({'receipt':verify_receipt(a.receipt),'tiny':tiny_census()},indent=2))
