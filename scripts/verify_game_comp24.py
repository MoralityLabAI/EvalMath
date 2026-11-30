"""Independent quotient completion, score, certificate and tiny-world audit."""
import argparse, hashlib, itertools, json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from pathlib import Path
import random
import numpy as np
import game_comp24 as m
import verify_game_comp23 as v
import verify_game_comp16 as a
import verify_game_comp13 as old


def reverse_pairs(q,o):
    inv=[[-1]*len(o) for _ in q]
    for i,row in enumerate(q):
        for x,y in enumerate(row):
            if y>=0:inv[i][y]=x
    return a.distinguish(list(q)+inv,o)


def tiny():
    n=4;perms=list(itertools.permutations(range(n)));partials={};counts=Counter()
    for t in perms:
        for mask in range(1<<n):
            k=tuple(y if mask>>i&1 else -1 for i,y in enumerate(t));partials.setdefault(k,[]).append(t)
    for k,ts in partials.items():
        for p in old.partitions(n):
            if not all(old.closed([t],p) for t in ts):continue
            reps=[p.index(i) for i in range(max(p)+1)];weights=[p.count(i) for i in range(len(reps))]
            q,_=old.independent_forced([k],p,[0]*n);row=q[0];counts['closed_partial_partitions']+=1
            physical={tuple(p[t[x]] for x in reps) for t in ts}
            unknown=[i for i,y in enumerate(row) if y<0];free=sorted(set(range(len(reps)))-set(row));assert all(weights[i]==1 for i in unknown+free)
            quotient=set()
            for ys in itertools.permutations(free):
                c=list(row)
                for x,y in zip(unknown,ys):c[x]=y
                quotient.add(tuple(c))
            assert physical==quotient;counts['quotient_completions']+=len(quotient);counts['physical_completions']+=len(ts)
            for h in old.partitions(len(reps)):
                feasible=[t for t in quotient if old.closed([t],h)]
                sample=m.complete(q,weights,h,random.Random(1));assert (sample is not None)==bool(feasible)
                if feasible:assert tuple(sample[0]) in feasible
                counts['coarsening_checks']+=1
            for x in range(n):
                if k[x]>=0:continue
                for y in range(n):
                    subset={tuple(p[t[z]] for z in reps) for t in ts if t[x]==y}
                    if not subset:continue
                    if row[p[x]]>=0:assert subset==quotient
                    else:assert subset=={t for t in quotient if t[p[x]]==p[y]}
                    counts['query_projection_checks']+=1
    return dict(counts)


def check(root):
    b,na,rank,seed,f=root['job'];t,o=root['table'],root['obs'];n=len(o);T,O=np.array(t),np.array(o);truth=v.partition(t,o);counts=Counter();cache={}
    assert truth==v.canon(root['gold']) and all(sorted(row)==list(range(n)) for row in t)
    def cert(p,trace):
        k=v.partial(t,trace);assert v.canon(p)==truth;key=(tuple(p),tuple(map(tuple,k)))
        if key not in cache:
            q,qo=old.independent_forced(k,p,o);nc=len(qo);target=set(itertools.combinations(range(nc),2));d=a.distinguish(q,qo)
            assert all(o[x]==qo[p[x]] for x in range(n))
            if d==target:method='forward'
            else:
                d=reverse_pairs(q,qo)
                if d==target:method='inverse'
                else:
                    ok,nodes=a.no_coarsening(q,[p.count(i) for i in range(nc)],d);assert ok;counts['independent_nodes']+=nodes;method='coarsening'
            cache[key]=method
        counts[cache[key]]+=1;counts['certificates']+=1
    screen=root['screen'];trace=screen['trace'];v.partial(t,trace);counts['screen_cells']+=len(trace);assert sum(e['nodes'] for e in screen['attempts'])==screen['nodes']
    ctx=root['context'];k0,c0,p0,q0=m.prev.reconstruct(T,O,b,dict(prefix=trace));p=p0.tolist();q,qo=old.independent_forced(v.partial(t,trace),p,o);assert q==q0.tolist()
    # Replay recorded screening proofs against their original prefixes.
    for e in screen['attempts']:
        K,C,P,Q=m.prev.reconstruct(T,O,b,dict(prefix=trace[:e['at']]))
        d=m.g.prev.reversible_distinctions(Q,O[[xs[0] for xs in m.g.old.blocks(P)]]);search=m.g.Search(K,P,Q,d);search.advance(m.g.CAP)
        assert (search.nodes,search.status)==(e['nodes'],e['status']);counts['screen_proofs']+=1
    if ctx is None:
        assert not root['streams'];cert(p,trace);counts['screen_terminal']+=1;counts['roots']=1;return dict(counts)
    assert ctx['prefix']==trace and len(root['streams'])==m.REPS
    w=ctx['witness'];assert all(sorted(row)==list(range(n)) for row in w) and np.all(np.array(w)[k0>=0]==k0[k0>=0]);assert set(a.distinguish(w,o))<set(a.distinguish(c0.tolist(),o))
    opts=np.argwhere((np.array(w)!=c0)&(k0<0)).tolist();reps=[p.index(i) for i in range(len(qo))];weights=[p.count(i) for i in range(len(qo))];d=reverse_pairs(q,qo);cells=[]
    for i,row in enumerate(q):
        free=sorted(set(range(len(qo)))-set(row))
        for x,y in enumerate(row):
            if y<0:
                assert weights[x]==1 and all(weights[z]==1 for z in free) and k0[i,reps[x]]<0;cells.append((i,reps[x],x,free))
    assert cells
    for rep,s in enumerate(root['streams']):
        assert s['rep']==rep and s['search_nodes']<=m.CAP and 2<=len(s['groups'])<=8
        groups=[tuple(z) for z in s['groups']];assert len(set(groups))==len(groups)
        for h in groups:
            assert all(h[x]!=h[y] for x,y in d)
            sizes=Counter(h[x] for x in range(len(h))) # overwritten with physical weights
            sizes=Counter()
            for x,z in enumerate(h):sizes[z]+=weights[x]
            for row in q:
                edges={(h[x],h[y]) for x,y in enumerate(row) if y>=0}
                assert len(edges)==len({x for x,y in edges})==len({y for x,y in edges}) and all(sizes[x]==sizes[y] for x,y in edges)
            counts['feasible_coarsenings']+=1
        scores={}
        for name,labels_name,physical in [('fit','fit_labels',False),('hold','hold_labels',False),('physical','physical_labels',True),('physical_hold','physical_hold_labels',True)]:
            tables=s[name];labels=s[labels_name];ids={};ys=[];assert len(tables)==m.M
            for z in tables:
                if physical:
                    assert all(sorted(row)==list(range(n)) for row in z) and np.all(np.array(z)[k0>=0]==k0[k0>=0]);part=v.partition(z,o)
                else:
                    assert all(sorted(row)==list(range(len(qo))) for row in z)
                    assert all(y<0 or y==z[i][x] for i,row in enumerate(q) for x,y in enumerate(row))
                    assert all(weights[x]==weights[y] for row in z for x,y in enumerate(row))
                    assert any(old.closed(z,h) for h in groups);part=v.partition(z,qo)
                ys.append(ids.setdefault(part,len(ids)));counts['completion_checks']+=1
            assert ys==labels
            scores[name]={}
            for i,x in np.argwhere(k0<0).tolist():
                values=[z[i][x if physical else p[x]] for z in tables]
                scores[name][i,x]=v.exact_scores(values,labels);counts['score_checks']+=1
        expected={'direct':max([(i,x) for i,x,_,_ in cells],key=lambda z:(*scores['fit'][z],-z[0],-z[1])),
                  'physical':max(scores['physical'],key=lambda z:(*scores['physical'][z],-z[0],-z[1])),
                  'target':tuple(map(int,m.g.old.target(k0,p0,random.Random(seed*1000+rep+15),None))),
                  'witness':tuple(random.Random(seed*1000+rep+15).choice(opts))}
        degree=Counter(x for pair in d for x in pair);u=len(qo)*(len(qo)-1)//2-len(d)
        short=sorted(cells,key=lambda z:(-(len(qo)-1-degree[z[2]]),len(z[3]),z[0],z[1]))[:m.SHORTLIST];ms=[]
        for i,x,j,free in short:
            gains=[]
            for y in free:
                qq=[row.copy() for row in q];qq[i][j]=y
                if qq[i].count(-1)==1:qq[i][qq[i].index(-1)]=next(iter(set(range(len(qo)))-set(qq[i])))
                gains.append(len(reverse_pairs(qq,qo))-len(d));counts['minimax_responses']+=1
            ms.append(dict(cell=[i,x],worst=min(gains),mean=str(Fraction(sum(gains),len(gains))),responses=len(gains)))
        assert ms==s['minimax'];expected['minimax']=tuple(max(ms,key=lambda r:(r['worst'],Fraction(r['mean']),-r['cell'][0],-r['cell'][1]))['cell'])
        assert set(s['runs'])==set(m.ARMS)
        for arm,r in s['runs'].items():
            cell=tuple(r['first_cell']);assert cell==expected[arm] and tuple(r['trace'][len(trace)][:2])==cell
            assert r['trace'][:len(trace)]==trace and len(r['trace'])==r['queries']<=na*(n-1)
            for key,name in [('direct_fit','fit'),('direct_hold','hold'),('physical_fit','physical'),('physical_hold','physical_hold')]:assert r[key]==str(scores[name][cell][0])
            assert sum(e['nodes'] for e in r['events'])==r['nodes'];cert(r['partition'],r['trace']);counts['continuations']+=1;counts['extension_cells']+=len(r['trace'])-len(trace)
            for e in r['events']:
                K,C,P,Q=m.prev.reconstruct(T,O,b,dict(prefix=r['trace'][:e['at']]))
                D=m.g.prev.reversible_distinctions(Q,O[[xs[0] for xs in m.g.old.blocks(P)]]);s0=m.g.Search(K,P,Q,D)
                expected_action='prove' if int(np.triu(~D,1).sum())<=m.g.CAP else 'query';assert e['action']==expected_action
                if expected_action=='prove':s0.advance(m.g.CAP)
                assert (s0.nodes,s0.status)==(e['nodes'],e['status']);counts['continuation_events']+=1
        counts['hypothesis_nodes']+=s['search_nodes']
    counts['roots']=1;counts['unique_certificates']=len(cache);return dict(counts)


def analyze(roots):
    eligible=[r for r in roots if r['context']];streams=[s for r in eligible for s in r['streams']];rows=[]
    for r in eligible:
        pre=len(r['context']['prefix']);arms={}
        for arm in m.ARMS:
            q=float(np.mean([s['runs'][arm]['queries']-pre for s in r['streams']]));n=float(np.mean([s['runs'][arm]['nodes'] for s in r['streams']]));gen=float(np.mean([s['search_nodes'] if arm=='direct' else 0 for s in r['streams']]))
            arms[arm]=dict(q=q,nodes=n,generation_nodes=gen,cost=q+.25*n,all_node_cost=q+.25*(n+gen),cpu=float(np.mean([s['runs'][arm]['cpu']+s['selection_cpu'][arm] for s in r['streams']])))
        rows.append(dict(seed=r['job'][3],family=r['job'][4],arms=arms))
    rng=np.random.default_rng(72899);idx=np.concatenate([rng.choice([i for i,r in enumerate(rows) if r['family']==f],size=(5000,sum(r['family']==f for r in rows)),replace=True) for f in m.FAMILIES],axis=1);policies={}
    for arm in m.ARMS:
        gain=np.array([r['arms']['target']['cost']-r['arms'][arm]['cost'] for r in rows]);v0=[s['runs'][arm] for s in streams]
        policies[arm]={k:float(np.mean([r['arms'][arm][k] for r in rows])) for k in ('q','nodes','generation_nodes','cost','all_node_cost','cpu')}
        policies[arm].update(mean_gain=float(gain.mean()),wins=int((gain>0).sum()),ties=int((gain==0).sum()),losses=int((gain<0).sum()),ci=np.quantile(gain[idx].mean(1),[.025,.975]).tolist(),gain_without_best=float((gain.sum()-gain.max())/(len(gain)-1)),scores={k:float(np.mean([float(Fraction(v[k])) for v in v0])) for k in ('direct_fit','direct_hold','physical_fit','physical_hold')})
    return dict(eligible=len(eligible),streams=len(streams),screen=dict(Counter(r['screen']['status'] for r in roots)),distinct_direct=dict(Counter(len(set(s['fit_labels'])) for s in streams)),distinct_physical=dict(Counter(len(set(s['physical_labels'])) for s in streams)),positive_minimax=sum(max(r['worst'] for r in s['minimax'])>0 for s in streams),policies=policies,by_root=rows)


def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--workers',type=int,default=4);args=p.parse_args();path=args.directory/'receipt.json';roots=json.loads(path.read_text());assert [tuple(r['job']) for r in roots]==m.manifest();counts=Counter()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i,r in enumerate(pool.map(check,roots)):
            counts.update(r);print('audited',i+1,flush=True)
    result=dict(counts=dict(counts),tiny=tiny(),**analyze(roots),sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (path,Path(m.__file__),Path(__file__))})
    (args.directory/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='by_root'},indent=2))

if __name__=='__main__':main()
