"""Independent final certificates and exhaustive resumable search checks."""
import argparse, hashlib, itertools, json
from collections import Counter
from pathlib import Path
import numpy as np
import game_comp21 as g
import verify_game_comp16 as audit
import verify_game_comp13 as tiny_audit


def tiny():
    perms=list(itertools.permutations(range(4)));partials={};counts=Counter()
    for t in perms:
        for mask in range(16):
            k=tuple(t[i] if mask>>i&1 else -1 for i in range(4));partials.setdefault(k,[]).append(t)
    gold={(t,o):audit.distinguish([t],o) for t in perms for o in itertools.product(range(2),repeat=4)}
    for k,ts in partials.items():
        for p in tiny_audit.partitions(4):
            if not all(tiny_audit.closed([t],p) for t in ts):continue
            target={(x,y) for x,y in itertools.combinations(range(4),2) if p[x]!=p[y]}
            for qo in itertools.product(range(2),repeat=max(p)+1):
                o=tuple(qo[c] for c in p);truth=all(gold[t,o]==target for t in ts)
                q,_=g.old.closure(np.array([k]),np.array(p));d=g.prev.reversible_distinctions(q,np.array(qo))
                args=(np.array([k]),np.array(p),q,d);s=g.Search(*args);s.advance(4);s.advance(10000);r=g.Search(*args);r.advance(10000)
                assert s.status==r.status==('certified' if truth else 'refuted') and s.stats()==r.stats()
                if not truth:
                    assert np.array_equal(s.witness,r.witness);t=tuple(s.witness[0]);assert t in ts and gold[t,o]!=target
                counts['decisions']+=1;counts[s.status]+=1
    return dict(counts)


def replay_prefix(t,trace,b):
    orc=g.Oracle(t)
    for a,x,y in trace:assert orc.query(a,x)==y
    assert len(orc.trace)==len(trace);pred=g.fit_prior(orc,b);assert len(orc.trace)==len(trace)
    return orc,pred


def check_root(root,train):
    b,a,rank,seed,family=root['job'];t=root['table'];o=root['obs'];n=len(o);T=np.array(t);O=np.array(o);truth=audit.distinguish(t,o);counts=Counter();cache={};records=[]
    assert T.shape==(a,1<<b) and all(sorted(row)==list(range(n)) for row in t)
    def pairs(p):return {(i,j) for i,j in itertools.combinations(range(n),2) if p[i]!=p[j]}
    assert pairs(root['gold'])==truth
    def event_state(prefix):
        orc,pred=replay_prefix(T,prefix,b);k,c,p,q,bad=g.state(orc,pred,O);assert bad is None
        qo=O[[v[0] for v in g.old.blocks(p)]];d=g.prev.reversible_distinctions(q,qo)
        f=g.features(k,p,q,d,pred,b);assert f[4]>0
        return f,g.Search(k,p,q,d)
    def run(v,arm,prefix=(),forced=None):
        p=v['partition'];trace=v['trace'];k=[[-1]*n for _ in t];assert trace[:len(prefix)]==list(prefix) and len(trace)==v['queries']<=a*(n-1)
        assert truth==pairs(p)
        for i,x,y in trace:
            assert 0<=i<a and 0<=x<n and k[i][x]==-1 and y not in k[i] and t[i][x]==y;k[i][x]=y
        key=(tuple(p),tuple(map(tuple,k)))
        if key not in cache:
            q,qo=tiny_audit.independent_forced(k,p,o);m=len(qo);target=set(itertools.combinations(range(m),2));d=audit.distinguish(q,qo)
            assert all(o[x]==qo[p[x]] for x in range(n))
            if d==target:method='forward'
            else:
                inv=[[-1]*m for _ in q]
                for i,row in enumerate(q):
                    for x,y in enumerate(row):
                        if y>=0:inv[i][y]=x
                d=audit.distinguish(q+inv,qo)
                if d==target:method='inverse'
                else:
                    ok,nodes=audit.no_coarsening(q,[p.count(i) for i in range(m)],d);assert ok
                    counts['independent_nodes']+=nodes;method='coarsening'
            cache[key]=method
        counts[cache[key]]+=1;counts['certificates']+=1;counts['charged_cells']+=len(trace)-len(prefix)
        assert sum(e['nodes'] for e in v['events'])==v['nodes'];last=len(prefix)-1
        for i,e in enumerate(v['events']):
            at=e['at'];assert last<at<=len(trace);last=at;f,s=event_state(trace[:at]);assert f==e['features']
            base='prove' if f[4]<=g.CAP else 'query';assert e['baseline']==base
            action=forced if i==0 and forced is not None else base if arm=='structural' else 'prove' if arm=='always' else 'query'
            if arm=='residual':action='prove' if g.MODELS['static'].predict([f])[0]>0 else 'query'
            if arm=='probe':
                s.advance(g.PROBE);action='prove' if s.status!='unknown' or g.MODELS['probe'].predict([f+s.stats()])[0]+g.PRICE*s.nodes>0 else 'query'
            if action=='prove':s.advance(g.CAP)
            assert action==e['action'] and s.nodes==e['nodes'] and s.status==e['status']
            counts['events']+=1
        if forced is not None:assert v['events'][0]['at']==len(prefix)
    if train:
        for c in root['cases']:
            prefix=c['prefix'];f,s=event_state(prefix);s.advance(g.PROBE)
            assert f==c['f'] and s.stats()==c['probe'] and s.status==c['probe_status']
            for arm,v in c['runs'].items():run(v,'structural',prefix,arm)
            records.append(dict(root=seed,task=dict(observations=o,known_transitions=prefix,permutation_promise=True,features=f,available_actions=['query','prove'],proof_cap=g.CAP,probe=c['probe'],probe_status=c['probe_status'],seen=c['seen'],special=c['special']),target={arm:dict(remaining_queries=v['queries']-len(prefix),nodes=v['nodes'],method=v['method']) for arm,v in c['runs'].items()},evidence='single sampled continuation; terminal certificate audited; no optimality label'))
            counts['training_cases']+=1
    else:
        for arm,v in root['runs'].items():run(v,arm)
    counts['unique_certificates']=len(cache);return dict(counts),records


def job(item):return check_root(*item)


def main():
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor
    ap=argparse.ArgumentParser();ap.add_argument('directory',type=Path);ap.add_argument('--workers',type=int,default=4);a=ap.parse_args();p=a.directory
    tr=json.loads((p/'train.json').read_text());te=json.loads((p/'test.json').read_text());assert len(tr)==24 and len(te)==32
    assert not {r['job'][3] for r in tr}&{r['job'][3] for r in te};g.MODELS=g.train(tr);counts=Counter();records=[]
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=mp.get_context('fork')) as pool:
        for i,(c,r) in enumerate(pool.map(job,[(r,True) for r in tr]+[(r,False) for r in te])):
            counts.update(c);records.extend(r)
            if i%8==7:print('audited',i+1,dict(counts),flush=True)
    out=p/'verified_dev.jsonl';out.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in records));counts['export_records']=len(records)
    result=dict(counts=dict(counts),tiny=tiny(),sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in (p/'train.json',p/'test.json',out,Path(g.__file__),Path(__file__))})
    (p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result,flush=True)


if __name__=='__main__':main()
