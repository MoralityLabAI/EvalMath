"""Independent stdlib reverse product-graph audit of the recorded campaign."""
import argparse
from collections import deque
import hashlib
import itertools
import json
from pathlib import Path

N,A=64,4
PAIRS=list(itertools.combinations(range(N),2))
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def distances(k,o):
    inv=[{} for _ in range(A)]
    for a,x in k:
        y=k[a,x];assert y not in inv[a];inv[a][y]=x
    d={p:0 for p in PAIRS if o[p[0]]!=o[p[1]]};q=deque(d)
    while q:
        x,y=q.popleft()
        for a in range(A):
            if x in inv[a] and y in inv[a]:
                p=tuple(sorted((inv[a][x],inv[a][y])))
                if p not in d:d[p]=d[x,y]+1;q.append(p)
    return d

def hyp_color(d):
    adj=[set() for _ in range(N)]
    for x,y in d:adj[x].add(y);adj[y].add(x)
    p={}
    for x in sorted(range(N),key=lambda x:(-len(adj[x]),x)):
        occupied={p[y] for y in adj[x] if y in p};p[x]=next(c for c in range(N) if c not in occupied)
    return p

def check(path):
    receipt=json.loads(path.read_text());checks=0;root_count=0;records=0
    for r in receipt['roots']:
        root_count+=1;o=r['obs'];g=r['gold'];full=None
        for p in r['policies'].values():
            t={(a,x):y for a,x,y in p['trace']};assert len(t)==len(p['trace'])==N*A
            assert all(0<=a<A and 0<=x<N and 0<=y<N for (a,x),y in t.items())
            if full is None:full=t
            assert full==t
        assert digest([[full[a,x] for x in range(N)] for a in range(A)])==r['table_sha256']
        truth=distances(full,o);assert all((x,y) in truth if g[x]!=g[y] else (x,y) not in truth for x,y in PAIRS)
        for p in r['policies'].values():
            for b in receipt['budgets']:
                rec=p['history'][str(b)];k={(a,x):y for a,x,y in p['trace'][:b]};d=distances(k,o);assert set(d)<=set(truth)
                assert len(d)==rec['witnessed'] and len(truth)==rec['distinct_pairs'] and max(d.values())==rec['max_witness_length']
                c=rec['clique'];assert len(c)==len(set(c))==rec['clique_size'];assert all(tuple(sorted(z)) in d for z in itertools.combinations(c,2))
                h=hyp_color(d);fm=sum(h[x]==h[y] and g[x]!=g[y] for x,y in PAIRS);fs=sum(h[x]!=h[y] and g[x]==g[y] for x,y in PAIRS)
                conflicts=sum(h[x]==h[y] and (a,x) in k and (a,y) in k and h[k[a,x]]!=h[k[a,y]] for x,y in PAIRS for a in range(A))
                assert (fm,fs,conflicts,len(set(h.values())),fm==fs==0,b==N*A,N*A-b)==tuple(rec[key] for key in ('false_merge_pairs','false_split_pairs','observed_closure_conflicts','hypothesis_classes','identified','certified','unobserved'))
                checks+=len(d);records+=1
        lp=r['linear_probe'];assert len(lp['trace'])==44
        k={(a,x):y for a,x,y in lp['trace']};assert len(k)==44 and all(full[z]==y for z,y in k.items())
        pred={}
        for a in range(A):
            for x in range(N):
                y=0
                for j in range(6):
                    if x>>j&1:y^=k[a,1<<j]
                pred[a,x]=y
        assert sum(full[z]!=y for z,y in pred.items())==lp['table_errors'];assert sum(pred[z]!=y for z,y in k.items())==lp['violations']
        # Predicted transitions need not be invertible in the misspecified case.
        # Independent forward fixed-point pair closure handles this general case.
        d={(x,y) for x,y in PAIRS if o[x]!=o[y]}
        while True:
            new=d|{(x,y) for x,y in PAIRS if any(tuple(sorted((pred[a,x],pred[a,y]))) in d for a in range(A))}
            if new==d:break
            d=new
        assert (d==set(truth))==lp['quotient_identified']
    return dict(roots=root_count,budget_records=records,witness_checks=checks,receipt_sha256=hashlib.sha256(path.read_bytes()).hexdigest())

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);a=p.parse_args();print(json.dumps(check(a.receipt),indent=2))
