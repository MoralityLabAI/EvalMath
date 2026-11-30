"""Independent quotient/certificate audit and exact empirical information checks."""
import argparse, hashlib, itertools, json, random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from pathlib import Path
import numpy as np
import game_comp23 as m
import verify_game_comp16 as a
import verify_game_comp13 as old


def canon(p):
    return tuple(p.index(x) for x in p)


def partition(table,o):
    d=a.distinguish(table,o);n=len(o)
    return tuple(next(j for j in range(i+1) if (j,i) not in d) for i in range(n))


def exact_scores(values, labels):
    # Independent variance identity: E||P(H|Y)-P(H)||^2.
    M=len(labels); hs=set(labels); h0={h:Fraction(labels.count(h),M) for h in hs}
    bins={y:[h for yy,h in zip(values,labels) if yy==y] for y in set(values)}
    q=sum(Fraction(len(v),M)*sum((Fraction(v.count(h),len(v))-h0[h])**2 for h in hs) for v in bins.values())
    r=1-sum(Fraction(len(v),M)**2 for v in bins.values())
    return q,r


def partial(t,trace):
    k=[[-1]*len(t[0]) for _ in t]
    for i,x,y in trace:
        assert 0<=i<len(t) and 0<=x<len(t[0]) and k[i][x]==-1 and y not in k[i] and t[i][x]==y
        k[i][x]=y
    return k


def check(root):
    b,na,r,seed,f=root['job'];t,o=root['table'],root['obs'];n=len(o);T,O=np.array(t),np.array(o);counts=Counter();cache={}
    truth=partition(t,o);assert truth==canon(root['gold']);assert all(sorted(row)==list(range(n)) for row in t)
    def certificate(p,trace):
        assert canon(p)==truth;key=(tuple(p),tuple(map(tuple,trace)))
        if key in cache:counts[cache[key]]+=1;counts['certificates']+=1;return
        k=partial(t,trace);q,qo=old.independent_forced(k,p,o);nc=len(qo);target=set(itertools.combinations(range(nc),2));d=a.distinguish(q,qo)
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
        cache[key]=method;counts[method]+=1;counts['certificates']+=1
    screen=root['screen'];trace=screen['trace'];partial(t,trace);counts['screen_cells']+=len(trace)
    assert sum(e['nodes'] for e in screen['attempts'])==screen['nodes']
    for e in screen['attempts']:
        K,C,P,Q=m.reconstruct(T,O,b,dict(prefix=trace[:e['at']]))
        d=m.g.prev.reversible_distinctions(Q,O[[v[0] for v in m.g.old.blocks(P)]])
        s=m.g.Search(K,P,Q,d);s.advance(m.g.CAP);assert (s.nodes,s.status)==(e['nodes'],e['status']);counts['screen_proofs']+=1
    ctx=root['context']
    if ctx is None:
        assert not root['streams'] and screen['status'] in ('distinguished','certified')
        K,C,P,Q=m.reconstruct(T,O,b,dict(prefix=trace));certificate(P.tolist(),trace)
        counts['screen_terminal']+=1
    else:
        assert screen['status']=='refuted' and ctx['prefix']==trace and len(root['streams'])==m.REPS
        K,C,P,Q=m.reconstruct(T,O,b,ctx);w=ctx['witness'];assert all(sorted(row)==list(range(n)) for row in w)
        assert np.all(np.array(w)[K>=0]==K[K>=0]);assert len(set(partition(w,o)))<len(set(partition(C.tolist(),o)))
        opts=np.argwhere((np.array(w)!=C)&(K<0)).tolist();counts['refutation_roots']+=1
        for rep,stream in enumerate(root['streams']):
            assert rep==stream['rep'];tables=stream['tables'];labels=stream['labels'];assert len(tables)==len(labels)==m.M
            assert tables[0]==C.tolist() and tables[1]==w
            labels_check={};ys=[]
            for table in tables:
                assert all(sorted(row)==list(range(n)) for row in table)
                assert np.all(np.array(table)[K>=0]==K[K>=0]);p=partition(table,o);ys.append(labels_check.setdefault(p,len(labels_check)));counts['completion_checks']+=1
            assert ys==labels and len(set(labels))==stream['distinct_partitions']
            assert len(set(tuple(y for row in t for y in row) for t in tables))==stream['distinct_tables']
            values={}
            for i,x in np.argwhere(K<0).tolist():
                v=[t[i][x] for t in tables];values[i,x]=exact_scores(v,labels);counts['score_checks']+=1
            assert len(values)==stream['scored_cells']
            expected={'quotient':max(values,key=lambda ax:(*values[ax],-ax[0],-ax[1])),
                      'response':max(values,key=lambda ax:(*values[ax][::-1],-ax[0],-ax[1])),
                      'target':tuple(map(int,m.g.old.target(K,P,random.Random(seed*1000+rep+400),None))),
                      'witness':tuple(random.Random(seed*1000+rep+400).choice(opts))}
            assert set(stream['runs'])==set(m.ARMS)
            for arm,v in stream['runs'].items():
                cell=tuple(v['first_cell']);assert cell==expected[arm];assert tuple(v['trace'][len(trace)][:2])==cell
                assert str(values[cell][0])==v['quotient_score'] and str(values[cell][1])==v['response_score']
                assert v['trace'][:len(trace)]==trace and len(v['trace'])==v['queries']<=na*(n-1)
                certificate(v['partition'],v['trace']);counts['continuations']+=1;counts['extension_cells']+=len(v['trace'])-len(trace)
                assert sum(e['nodes'] for e in v['events'])==v['nodes']
                for e in v['events']:
                    k,c,p,q=m.reconstruct(T,O,b,dict(prefix=v['trace'][:e['at']]))
                    d=m.g.prev.reversible_distinctions(q,O[[bl[0] for bl in m.g.old.blocks(p)]])
                    orc=m.g.Oracle(T)
                    for i,x,y in v['trace'][:e['at']]:assert orc.query(i,x)==y
                    pred=m.g.fit_prior(orc,b);assert e['features']==m.g.features(k,p,q,d,pred,b)
                    expected_action='prove' if int(np.triu(~d,1).sum())<=m.g.CAP else 'query'
                    assert e['action']==expected_action;s=m.g.Search(k,p,q,d)
                    if expected_action=='prove':s.advance(m.g.CAP)
                    assert (s.nodes,s.status)==(e['nodes'],e['status']);counts['continuation_events']+=1
    counts['unique_certificates']=len(cache);counts['roots']=1;return dict(counts)


def analysis(roots):
    eligible=[r for r in roots if r['context']];rows=[];totals={}
    for root in eligible:
        pre=len(root['context']['prefix']);scores={}
        for arm in m.ARMS:
            vs=[s['runs'][arm] for s in root['streams']]
            q=float(np.mean([v['queries']-pre for v in vs]));nodes=float(np.mean([v['nodes'] for v in vs]));cpu=float(np.mean([v['cpu']+s['ensemble_cpu' if arm in ('response','quotient') else arm+'_cpu'] for s,v in zip(root['streams'],vs)]))
            scores[arm]=dict(q=q,nodes=nodes,cost=q+.25*nodes,cpu=cpu)
        rows.append(dict(seed=root['job'][3],family=root['job'][4],arms=scores))
    rng=np.random.default_rng(72799)
    # Group the two continuation streams by independent root. Resample within family.
    idx=np.concatenate([rng.choice([i for i,r in enumerate(rows) if r['family']==f],size=(5000,sum(r['family']==f for r in rows)),replace=True) for f in m.FAMILIES if any(r['family']==f for r in rows)],axis=1)
    for arm in m.ARMS:
        gain=np.array([r['arms']['target']['cost']-r['arms'][arm]['cost'] for r in rows]);s=[s for r in eligible for s in r['streams']];v=[v['runs'][arm] for v in s]
        totals[arm]=dict(mean_q=float(np.mean([r['arms'][arm]['q'] for r in rows])),mean_nodes=float(np.mean([r['arms'][arm]['nodes'] for r in rows])),mean_cost=float(np.mean([r['arms'][arm]['cost'] for r in rows])),mean_cpu=float(np.mean([r['arms'][arm]['cpu'] for r in rows])),mean_gain=float(gain.mean()),wins=int((gain>0).sum()),ties=int((gain==0).sum()),losses=int((gain<0).sum()),gain_ci=np.quantile(gain[idx].mean(1),[.025,.975]).tolist(),gain_without_best=float((gain.sum()-gain.max())/(len(gain)-1)),mean_quotient_score=float(np.mean([float(Fraction(x['quotient_score'])) for x in v])),mean_response_score=float(np.mean([float(Fraction(x['response_score'])) for x in v])))
    streams=[s for r in eligible for s in r['streams']];counts=Counter(r['screen']['status'] for r in roots)
    return dict(screen=dict(counts),eligible_by_family=dict(Counter(r['job'][4] for r in eligible)),stream_count=len(streams),mean_distinct_partitions=float(np.mean([s['distinct_partitions'] for s in streams])),mean_distinct_tables=float(np.mean([s['distinct_tables'] for s in streams])),ensemble_cpu=float(np.mean([s['ensemble_cpu'] for s in streams])),ensemble_choice_agreement=sum(s['runs']['quotient']['first_cell']==s['runs']['response']['first_cell'] for s in streams),policies=totals,by_root=rows)


def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--workers',type=int,default=4);a0=p.parse_args();path=a0.directory/'receipt.json';roots=json.loads(path.read_text());assert [tuple(r['job']) for r in roots]==m.manifest()
    counts=Counter()
    with ProcessPoolExecutor(max_workers=a0.workers) as pool:
        for i,v in enumerate(pool.map(check,roots)):
            counts.update(v)
            if i%12==11:print('audited',i+1,dict(counts),flush=True)
    # Toy score separation: hypothesis-revealing binary response vs independent four-way response.
    h=[0]*4+[1]*4;assert exact_scores(h,h)==(Fraction(1,2),Fraction(1,2));assert exact_scores(list(range(4))*2,h)==(Fraction(0),Fraction(3,4))
    result=dict(counts=dict(counts),**analysis(roots),sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (path,Path(m.__file__),Path(__file__))})
    (a0.directory/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='by_root'},indent=2),flush=True)

if __name__=='__main__':main()
