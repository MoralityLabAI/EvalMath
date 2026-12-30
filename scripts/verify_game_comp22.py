"""Audit crossed-panel certificates, checkpoint decisions and paired first queries."""
import argparse,hashlib,itertools,json,random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import game_comp22 as m
import verify_game_comp21 as v
import verify_game_comp16 as a
import verify_game_comp13 as old


def check(root):
    b,na,rank,seed,family=root['job'];t=root['table'];o=root['obs'];n=len(o);T=np.array(t);O=np.array(o);truth=a.distinguish(t,o);counts=Counter();cache={}
    assert T.shape==(na,1<<b) and all(sorted(row)==list(range(n)) for row in t)
    def pairs(p):return {(x,y) for x,y in itertools.combinations(range(n),2) if p[x]!=p[y]}
    assert truth==pairs(root['gold'])
    def checkpoint(trace):
        orc,pred=v.replay_prefix(T,trace,b);k,c,p,q,bad=m.g.state(orc,pred,O);assert bad is None
        qo=O[[block[0] for block in m.g.old.blocks(p)]];d=m.g.prev.reversible_distinctions(q,qo)
        assert int(d.sum())<len(d)*(len(d)-1)
        return k,c,p,q,d,pred
    def run(r,arm,context=None,rep=None,first=None):
        trace=r['trace'];p=r['partition'];prefix=context['prefix'] if context else []
        assert trace[:len(prefix)]==prefix and len(trace)==r['queries']<=na*(n-1) and truth==pairs(p)
        k=[[-1]*n for _ in t]
        for i,x,y in trace:
            assert 0<=i<na and 0<=x<n and k[i][x]==-1 and y not in k[i] and t[i][x]==y;k[i][x]=y
        key=(tuple(p),tuple(map(tuple,k)))
        if key not in cache:
            q,qo=old.independent_forced(k,p,o);nc=len(qo);target=set(itertools.combinations(range(nc),2));d=a.distinguish(q,qo)
            assert all(o[x]==qo[p[x]] for x in range(n))
            if d==target:method='forward'
            else:
                inv=[[-1]*nc for _ in q]
                for i,row in enumerate(q):
                    for x,y in enumerate(row):
                        if y>=0:inv[i][y]=x
                d=a.distinguish(q+inv,qo)
                if d==target:method='inverse'
                else:
                    ok,nodes=a.no_coarsening(q,[p.count(i) for i in range(nc)],d);assert ok
                    counts['independent_nodes']+=nodes;method='coarsening'
            cache[key]=method
        counts[cache[key]]+=1;counts['certificates']+=1;counts['charged_cells']+=len(trace)-len(prefix)
        if context:
            K,C,P,Q,D,pred=checkpoint(prefix);s=m.g.Search(K,P,Q,D);s.advance(m.g.CAP)
            assert s.status=='refuted' and np.array_equal(s.witness,context['witness'])
            # Verify the witness itself against observed partial injection and coarsening.
            w=s.witness;assert all(sorted(row)==list(range(n)) for row in w.tolist())
            assert np.all(w[K>=0]==K[K>=0])
            distinct=a.distinguish(w.tolist(),o);assert distinct < pairs(P.tolist())
            opts=np.argwhere((w!=C)&(K<0));rng=random.Random(seed*1000+rep)
            expected=rng.choice(opts.tolist()) if first=='witness' else m.g.old.target(K,P,rng,None)
            assert list(map(int,expected))==trace[len(prefix)][:2]
            counts['paired_first_queries']+=1
        last=len(prefix)-1;assert sum(e['nodes'] for e in r['events'])==r['nodes']
        for e in r['events']:
            at=e['at'];assert last<at<=len(trace);last=at
            K,C,P,Q,D,pred=checkpoint(trace[:at]);assert e['features']==m.g.features(K,P,Q,D,pred,b)
            attempt=m.gate(arm,P,D);assert attempt==e['attempted'];s=m.g.Search(K,P,Q,D)
            if attempt:s.advance(m.g.CAP)
            assert s.nodes==e['nodes'] and s.status==e['status'];counts['events']+=1
            counts['proof_attempts']+=int(attempt)
    for arm,r in root['runs'].items():run(r,arm)
    ref=next((root['runs'][arm]['refutation'] for arm in ('absolute','density','weighted') if root['runs'][arm]['refutation'] is not None),None)
    assert ref==root['refutation'] and len(root['paired'])==(2 if ref else 0)
    for i,rs in enumerate(root['paired']):
        for arm,r in rs.items():run(r,'absolute',ref,i,arm)
    counts['unique_certificates']=len(cache);return dict(counts)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('directory',type=Path);ap.add_argument('--workers',type=int,default=4);args=ap.parse_args();p=args.directory
    roots=json.loads((p/'receipt.json').read_text());assert [tuple(r['job']) for r in roots]==m.manifest();counts=Counter()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i,r in enumerate(pool.map(check,roots)):
            counts.update(r)
            if i%6==5:print('audited',i+1,dict(counts),flush=True)
    rows={}
    for arm in m.ARMS:
        rs=[r['runs'][arm] for r in roots];costs=[r['queries']+m.PRICE*r['nodes'] for r in rs];base=[r['runs']['query']['queries'] for r in roots];delta=np.array(base)-costs
        rows[arm]=dict(queries=sum(r['queries'] for r in rs),nodes=sum(r['nodes'] for r in rs),mean_cost=float(np.mean(costs)),mean_cpu=float(np.mean([r['cpu'] for r in rs])),wins=int((delta>0).sum()),ties=int((delta==0).sum()),losses=int((delta<0).sum()),strata={f'{b}/{na}':float(np.mean([r['runs'][arm]['queries']+m.PRICE*r['runs'][arm]['nodes'] for r in roots if r['job'][:2]==[b,na]])) for b in (6,7) for na in (4,5)})
    paired=[dict(seed=r['job'][3],gains=[v['target']['queries']-v['witness']['queries']+m.PRICE*(v['target']['nodes']-v['witness']['nodes']) for v in r['paired']]) for r in roots if r['paired']]
    result=dict(counts=dict(counts),policies=rows,paired=paired,sha256={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in (p/'receipt.json',p/'game_comp22.py',p/'resume_game_comp22.py',Path(__file__))})
    (p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':main()
