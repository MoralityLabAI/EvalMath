"""Independent finite completion census and final-trace audit."""
import argparse
from collections import Counter
from itertools import combinations, permutations, product
import json
import hashlib
from pathlib import Path
import numpy as np
import game_comp13 as g


def partitions(n):
    def gen(p):
        if len(p)==n:
            yield tuple(p)
        else:
            for c in range(max(p)+2):
                yield from gen(p+[c])
    return gen([0])


def closed(t,p):
    return all(p[x]!=p[y] or p[row[x]]==p[row[y]] for row in t for x,y in combinations(range(len(p)),2))


def distinguish(t,o):
    pairs=list(combinations(range(len(o)),2));d={(x,y) for x,y in pairs if o[x]!=o[y]}
    while True:
        new=d|{(x,y) for x,y in pairs if any(row[x]>=0 and row[y]>=0 and tuple(sorted((row[x],row[y]))) in d for row in t)}
        if new==d:return d
        d=new


def tiny():
    n=4;ps=list(partitions(n));perms=list(permutations(range(n)));partials={};counts=Counter();examples={}
    for t in perms:
        for mask in range(1<<n):
            k=tuple(t[x] if mask>>x&1 else -1 for x in range(n));partials.setdefault(k,[]).append(t)
    # Cache complete equivalences for every binary observation vector.
    gold={(t,o):distinguish([t],o) for t in perms for o in product(range(2),repeat=n)}
    for k,ts in partials.items():
        for p in ps:
            feasible=[t for t in ts if closed([t],p)]
            w=g.compatible_completion([k],p);assert (w is not None)==bool(feasible)
            if w is not None:assert tuple(w[0]) in feasible
            counts['compatibility_checks']+=1
            if len(feasible)!=len(ts):continue
            target={(x,y) for x,y in combinations(range(n),2) if p[x]!=p[y]}
            for qo in product(range(2),repeat=max(p)+1):
                o=tuple(qo[c] for c in p)
                truth=all(gold[t,o]==target for t in ts)
                r=g.minimality([k],p,o,cap=None)
                assert (r['status']=='certified')==truth
                counts['universal_minimality_checks']+=1
                counts[r['method']+'/'+r['status']]+=1
                if r['status']=='refuted':
                    w=r['witness'];t=tuple(w['completion'][0]);c=w['partition']
                    assert t in ts and closed([t],c) and len(set(c))<len(set(p))
                    assert all(c[x]==c[y] if p[x]==p[y] else True for x,y in combinations(range(n),2))
                    assert all(o[x]==o[y] if c[x]==c[y] else True for x,y in combinations(range(n),2))
                elif r['method']!='forward':
                    examples.setdefault(r['method'],dict(partial=k,partition=p,obs=o,compatible_completions=len(ts)))
    return dict(counts=counts,examples=examples)


def independent_forced(k,p,o):
    n=len(p);bs=[[x for x in range(n) if p[x]==c] for c in range(max(p)+1)];qo=[o[b[0]] for b in bs];q=[]
    for row in k:
        free=set(range(n))-set(row);poss=[{y} if y>=0 else free for y in row];r=[]
        for b in bs:
            for x,y in combinations(b,2):
                assert not any(p[u]!=p[v] for u in poss[x] for v in poss[y] if u!=v)
            s={p[y] for x in b for y in poss[x]};r.append(next(iter(s)) if len(s)==1 else -1)
        q.append(r)
    return q,qo


def coarsening_exists(k,p,d):
    """Independent clique-partition enumeration with block-size feasibility."""
    m=max(p)+1
    order=sorted(range(m),key=lambda x:(-sum(x in pair for pair in d),x))
    groups=[]
    nodes=0
    def search(i):
        nonlocal nodes
        nodes+=1
        if i==m:
            if len(groups)==m:return False
            label={x:j for j,group in enumerate(groups) for x in group}
            c=[label[x] for x in p];sizes=Counter(c)
            for row in k:
                edges={(c[x],c[y]) for x,y in enumerate(row) if y>=0}
                if any(sizes[u]!=sizes[v] for u,v in edges):return False
                if len(edges)!=len({u for u,v in edges}) or len(edges)!=len({v for u,v in edges}):return False
            return True
        x=order[i]
        for group in groups:
            if any(tuple(sorted((x,y))) in d for y in group):continue
            group.append(x);found=search(i+1);group.pop()
            if found:return True
        groups.append([x]);found=search(i+1);groups.pop()
        return found
    return search(0),nodes


def verify(path):
    data=json.loads(path.read_text());counts=Counter()
    for root in data['roots']:
        t,o,gold=root['table'],root['obs'],root['gold'];n=len(o);truth=distinguish(t,o)
        assert truth=={(x,y) for x,y in combinations(range(n),2) if gold[x]!=gold[y]}
        for name,run in root['runs'].items():
            p=run['partition'];assert truth=={(x,y) for x,y in combinations(range(n),2) if p[x]!=p[y]}
            k=[[-1]*n for _ in t]
            for a,x,y in run['trace']:
                assert k[a][x]==-1 and y not in k[a] and t[a][x]==y;k[a][x]=y
            assert len(run['trace'])==run['queries']
            q,qo=independent_forced(k,p,o);m=len(qo);target=set(combinations(range(m),2));assert all(o[x]==qo[p[x]] for x in range(n))
            d=distinguish(q,qo)
            if d==target:counts['forward']+=1
            else:
                inv=[[-1]*m for _ in q]
                for a,row in enumerate(q):
                    for x,y in enumerate(row):
                        if y>=0:inv[a][y]=x
                if distinguish(q+inv,qo)==target:counts['inverse']+=1
                else:
                    found,nodes=coarsening_exists(k,p,distinguish(q+inv,qo))
                    assert not found
                    counts['independent_coarsening_nodes']+=nodes
                    counts['coarsening']+=1
            counts['certificates']+=1;counts['queries']+=len(run['trace'])
        counts['roots']+=1
    return dict(counts=counts,sha256=hashlib.sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('receipt',type=Path,nargs='?');a=ap.parse_args()
    out={'tiny':tiny()}
    if a.receipt:out['receipt']=verify(a.receipt)
    print(json.dumps(out,indent=2))
