"""Independent certificate audit and paired proof-policy scorecard."""
import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np
import game_comp19 as p
import game_comp17 as g
import game_comp15 as oldg
import game_comp11 as prior
import verify_game_comp16 as audit
import verify_game_comp13 as oldaudit


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(directory, training):
    old=json.loads(training.read_text())['roots']; fresh=json.loads((directory/'train.json').read_text())['roots']; test=json.loads((directory/'test.json').read_text())
    assert test['training_sha256']==sha(training) and test['source_sha256']==sha(Path(p.__file__))
    assert len(fresh)==24 and len(test['roots'])==36
    p.MODEL,p.KEYS,meta=p.fit(old,fresh); assert meta==test['fit']
    seeds=[{r['seed'] for r in roots} for roots in (old,fresh,test['roots'])]
    assert all(not a&b for a,b in itertools.combinations(seeds,2))
    assert len(seeds[1])==24 and len(seeds[2])==36
    counts=Counter(); cache={}; export=[]
    for split,roots in [('train',fresh),('test',test['roots'])]:
        for root in roots:
            t,o,gold=root['table'],root['obs'],root['gold'];n=len(o);T,O=np.array(t),np.array(o);pairs=list(itertools.combinations(range(n),2))
            truth=audit.distinguish(t,o)
            assert all(sorted(row)==list(range(n)) for row in t)
            assert truth=={(x,y) for x,y in pairs if gold[x]!=gold[y]}
            def verify_run(v,arm,prefix=(),forced=None,degree=1):
                part=v['partition'];trace=v['trace'];k=[[-1]*n for _ in t]
                assert len(trace)==v['queries']<=252 and trace[:len(prefix)]==list(prefix)
                assert truth=={(x,y) for x,y in pairs if part[x]!=part[y]}
                for a,x,y in trace:
                    assert 0<=a<len(t) and 0<=x<n and k[a][x]==-1 and y not in k[a] and t[a][x]==y
                    k[a][x]=y
                key=(root['seed'],tuple(part),tuple(map(tuple,k)))
                if key not in cache:
                    q,qo=oldaudit.independent_forced(k,part,o);m=len(qo);target=set(itertools.combinations(range(m),2));d=audit.distinguish(q,qo)
                    assert all(o[x]==qo[part[x]] for x in range(n))
                    if d==target:method='forward'
                    else:
                        inv=[[-1]*m for _ in q]
                        for a,row in enumerate(q):
                            for x,y in enumerate(row):
                                if y>=0:inv[a][y]=x
                        d=audit.distinguish(q+inv,qo)
                        if d==target:method='inverse'
                        else:
                            ok,nodes=audit.no_coarsening(q,[part.count(i) for i in range(m)],d);assert ok
                            counts['independent_nodes']+=nodes;method='coarsening'
                    cache[key]=method
                counts[cache[key]]+=1;counts[split+'_certificates']+=1;counts['charged_extension_cells']+=len(trace)-len(prefix)
                assert sum(e['nodes'] for e in v['events'])==v['nodes']
                end=len(prefix)
                for j,e in enumerate(v['events']):
                    at=e['at'];assert degree==e['degree'] and end<=at<=e['end']<=len(trace) and 0<=e['nodes']<=g.CAP
                    oracle=oldg.oracle_from(T,trace[:at]);pd=prior.fit(oracle,degree)
                    assert len(oracle.trace)==at and e['features']==g.features(oracle,pd,O,degree)
                    expected=forced if j==0 and forced is not None else p.choice(e['features'],arm)
                    assert e['action']==expected and expected in g.available(e['features'])
                    if expected=='quadratic':degree=2
                    if expected=='prove':assert e['status'] in ('certified','refuted','unknown')
                    else:assert e['nodes']==0
                    end=e['end'];counts['events']+=1
                if forced is not None:assert v['events'] and v['events'][0]['at']==len(prefix)
            if split=='train':
                for c in root['cases']:
                    f=c['features'];prefix=c['prefix'];degree=f['degree'];oracle=oldg.oracle_from(T,prefix);pd=prior.fit(oracle,degree)
                    assert len(oracle.trace)==len(prefix) and f==g.features(oracle,pd,O,degree) and p.eligible(f)
                    assert set(c['runs'])=={'query','prove'}
                    for action,vs in c['runs'].items():
                        assert len(vs)==p.REPS
                        for v in vs:verify_run(v,'conservative',prefix,action,degree)
                    gains=p.gains(c)
                    export.append(dict(root=g.base.digest([root['seed'],root['family']]),task=dict(observations=o,known_transitions=prefix,permutation_promise=True,degree=degree,features=f,available_actions=['query','prove'],seen_checkpoints=c['seen'],first_closed_degrees=c['special'],proof_node_cap=g.CAP,node_price=p.PRICE),target=dict(samples={a:[dict(remaining_queries=v['queries']-len(prefix),proof_nodes=v['nodes'],certificate_method=v['method']) for v in vs] for a,vs in c['runs'].items()},paired_gains=gains,mean_upside=float(np.mean([max(0,v) for v in gains])),mean_downside=float(np.mean([max(0,-v) for v in gains]))),evidence='audited paired continuation outcomes; no optimal decision claim'))
                    counts['fresh_cases']+=1
            else:
                assert set(root['runs'])==set(p.ARMS)
                for arm,v in root['runs'].items():verify_run(v,arm)
            counts[split+'_roots']+=1
    out=directory/'verified_dev.jsonl';out.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in export));counts['export_records']=len(export);counts['unique_certificates']=len(cache)
    rows={}
    for arm in p.ARMS:
        runs=[r['runs'][arm] for r in test['roots']];costs=np.array([v['queries']+p.PRICE*v['nodes'] for v in runs]);base=np.array([r['runs']['conservative']['queries']+p.PRICE*r['runs']['conservative']['nodes'] for r in test['roots']]);gains=base-costs
        rows[arm]=dict(queries=sum(v['queries'] for v in runs),nodes=sum(v['nodes'] for v in runs),mean_cost=float(costs.mean()),mean_cpu_seconds=float(np.mean([v['seconds'] for v in runs])),proof_calls=sum(e['action']=='prove' for v in runs for e in v['events']),eligible_proof_calls=sum(e['action']=='prove' and p.eligible(e['features']) for v in runs for e in v['events']),wins=int((gains>0).sum()),ties=int((gains==0).sum()),losses=int((gains<0).sum()),upside=float(np.maximum(gains,0).mean()),downside=float(np.maximum(-gains,0).mean()),families={f:float(np.mean([r['runs'][arm]['queries']+p.PRICE*r['runs'][arm]['nodes'] for r in test['roots'] if r['family']==f])) for f in p.TEST})
    result=dict(counts=counts,fit=meta,policies=rows,sha256={x.name:sha(x) for x in (training,directory/'train.json',directory/'test.json',out,Path(p.__file__),Path(__file__))})
    (directory/'audit.json').write_text(json.dumps(result,indent=2)+'\n');return result


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('directory',type=Path);ap.add_argument('training',type=Path);a=ap.parse_args();print(json.dumps(verify(a.directory,a.training),indent=2))
