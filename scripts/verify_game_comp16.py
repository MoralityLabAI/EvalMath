"""Independent reverse-product and coarsening audit of sequential final transcripts."""
import argparse, hashlib, itertools, json
from collections import Counter, defaultdict, deque
from pathlib import Path
import numpy as np
import game_comp15 as g
import game_comp11 as prior
import verify_game_comp13 as old_audit


def distinguish(table,obs):
    pairs=list(itertools.combinations(range(len(obs)),2)); rev=defaultdict(list)
    for row in table:
        for x,y in pairs:
            u,v=row[x],row[y]
            if u>=0 and v>=0 and u!=v:rev[tuple(sorted((u,v)))].append((x,y))
    d={(x,y) for x,y in pairs if obs[x]!=obs[y]}; queue=deque(d)
    while queue:
        for p in rev[queue.popleft()]:
            if p not in d:d.add(p);queue.append(p)
    return d


def no_coarsening(q,weights,d):
    # Independent block-set implementation of compulsory merge search.
    m=len(weights); edges=[[(x,y) for x,y in enumerate(row) if y>=0] for row in q]; failed=set(); nodes=0
    def merge(blocks,a,b):
        return tuple(sorted((blocks[a]|blocks[b],)+tuple(v for i,v in enumerate(blocks) if i not in (a,b)),key=min))
    def search(blocks):
        nonlocal nodes
        nodes+=1
        while True:
            if any(tuple(sorted((x,y))) in d for b in blocks for x,y in itertools.combinations(b,2)):return False
            idx={x:i for i,b in enumerate(blocks) for x in b}; force=None
            for row in edges:
                f=defaultdict(set); inv=defaultdict(set)
                for x,y in row:f[idx[x]].add(idx[y]);inv[idx[y]].add(idx[x])
                conflict=next((v for v in itertools.chain(f.values(),inv.values()) if len(v)>1),None)
                if conflict is not None:force=tuple(sorted(conflict))[:2];break
            if force is None:break
            blocks=merge(blocks,*force)
        if blocks in failed:return False
        size=[sum(weights[x] for x in b) for b in blocks]
        smaller=None
        for row in edges:
            for x,y in row:
                a,b=idx[x],idx[y]
                if size[a]!=size[b]:smaller=a if size[a]<size[b] else b;break
            if smaller is not None:break
        if smaller is None:return True
        for j in range(len(blocks)):
            if j!=smaller and search(merge(blocks,smaller,j)):return True
        failed.add(blocks);return False
    init=tuple(frozenset([i]) for i in range(m))
    for x,y in itertools.combinations(range(m),2):
        if (x,y) not in d and search(merge(init,x,y)):return False,nodes
    return True,nodes


def check(path):
    r=json.loads(path.read_text());counts=Counter();cache={}
    for root in r['roots']:
        t,o,gold=root['table'],root['obs'],root['gold'];n=len(o);a=len(t);truth=distinguish(t,o)
        assert all(sorted(row)==list(range(n)) for row in t)
        assert truth=={(x,y) for x,y in itertools.combinations(range(n),2) if gold[x]!=gold[y]}
        for arm,v in root['runs'].items():
            p=v['partition'];trace=v['trace'];k=[[-1]*n for _ in t];assert len(trace)==v['queries']<=252
            assert truth=={(x,y) for x,y in itertools.combinations(range(n),2) if p[x]!=p[y]}
            for i,x,y in trace:assert k[i][x]<0 and y not in k[i] and t[i][x]==y;k[i][x]=y
            key=(root['seed'],root['family'],tuple(p),tuple(map(tuple,k)))
            if key not in cache:
                q,qo=old_audit.independent_forced(k,p,o);m=len(qo);assert all(o[x]==qo[p[x]] for x in range(n));d=distinguish(q,qo)
                if len(d)==m*(m-1)//2:method='forward'
                else:
                    inv=[[-1]*m for _ in q]
                    for i,row in enumerate(q):
                        for x,y in enumerate(row):
                            if y>=0:inv[i][y]=x
                    d=distinguish(q+inv,qo)
                    if len(d)==m*(m-1)//2:method='inverse'
                    else:
                        ok,nodes=no_coarsening(q,[p.count(i) for i in range(m)],d);assert ok
                        counts['independent_nodes']+=nodes;method='coarsening'
                cache[key]=method
            counts[cache[key]]+=1;counts['certificates']+=1;counts['queries']+=len(trace)
            assert sum(e['nodes'] for e in v['events'])==v['nodes']<=256
            for e in v['events']:
                start=e['at'];orc=g.oracle_from(np.array(t),trace[:start]);pred=prior.fit(orc,1)
                assert len(orc.trace)==start and e['features']==g.features(orc,pred,np.array(o))
                assert e['action']!='prove' or e['features']['closed']
                assert start<=e['end']<=len(trace);counts['decision_features']+=1
        counts['roots']+=1
    return dict(counts=counts,unique_certificates=len(cache),receipt_sha256=hashlib.sha256(path.read_bytes()).hexdigest())


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    result=check(a.receipt);a.out.write_text(json.dumps(result,indent=2)+'\n');print(result)
