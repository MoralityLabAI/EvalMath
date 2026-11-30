"""Audit all branch and sequential certificates, reconstruct policy choices and export dev only."""
import argparse, hashlib, itertools, json
from collections import Counter
from pathlib import Path
import numpy as np
import game_comp17 as g
import game_comp15 as oldg
import game_comp11 as prior
import verify_game_comp16 as audit
import verify_game_comp13 as oldaudit


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(directory):
    datasets={name:json.loads((directory/f'{name}.json').read_text()) for name in ('dev','confirm','replication')}
    g.MODELS,g.KEYS=g.fit(datasets['dev']['roots']);counts=Counter();cache={};export=[];seedsets={}
    for split,data in datasets.items():
        seedsets[split]={r['seed'] for r in data['roots']};counts[split+'_roots']=len(data['roots'])
        for root in data['roots']:
            t,o,gold=root['table'],root['obs'],root['gold'];n=len(o);pairs=list(itertools.combinations(range(n),2));true=audit.distinguish(t,o)
            assert all(sorted(row)==list(range(n)) for row in t)
            assert true=={(x,y) for x,y in pairs if gold[x]!=gold[y]}
            T,O=np.array(t),np.array(o)
            def verify_run(v,kind,forced=None,prefix=()):
                p=v['partition'];trace=v['trace'];k=[[-1]*n for _ in t]
                assert len(trace)==v['queries']<=252 and trace[:len(prefix)]==list(prefix)
                assert true=={(x,y) for x,y in pairs if p[x]!=p[y]}
                for i,x,y in trace:
                    assert 0<=i<len(t) and 0<=x<n and k[i][x]==-1 and y not in k[i] and t[i][x]==y;k[i][x]=y
                key=(root['seed'],root['family'],tuple(p),tuple(map(tuple,k)))
                if key not in cache:
                    q,qo=oldaudit.independent_forced(k,p,o);m=len(qo);target=set(itertools.combinations(range(m),2));d=audit.distinguish(q,qo)
                    assert all(o[x]==qo[p[x]] for x in range(n))
                    if d==target:method='forward'
                    else:
                        inv=[[-1]*m for _ in q]
                        for a,row in enumerate(q):
                            for x,y in enumerate(row):
                                if y>=0:inv[a][y]=x
                        d=audit.distinguish(q+inv,qo)
                        if d==target:method='inverse'
                        else:
                            ok,nodes=audit.no_coarsening(q,[p.count(i) for i in range(m)],d);assert ok
                            counts['independent_nodes']+=nodes;method='coarsening'
                    cache[key]=method
                counts[cache[key]]+=1;counts['certificates']+=1;counts['charged_extension_cells']+=len(trace)-len(prefix)
                assert sum(e['nodes'] for e in v['events'])==v['nodes']
                degree=v['events'][0]['degree'] if forced is not None else 1
                previous_end=len(prefix)
                for j,e in enumerate(v['events']):
                    start=e['at'];assert degree==e['degree'] and previous_end<=start<=e['end']<=len(trace) and 0<=e['nodes']<=g.CAP
                    oracle=oldg.oracle_from(T,trace[:start]);pred=prior.fit(oracle,degree)
                    assert len(oracle.trace)==start and e['features']==g.features(oracle,pred,O,degree)
                    expected=forced if j==0 and forced is not None else g.choice(e['features'],kind)
                    assert e['action']==expected and expected in g.available(e['features'])
                    if expected=='quadratic':degree=2
                    if expected=='prove':assert e['status'] in ('certified','refuted','unknown')
                    else:assert e['nodes']==0
                    previous_end=e['end'];counts['events']+=1
                if forced is not None:assert v['events'] and v['events'][0]['at']==len(prefix)
            if split=='dev':
                for c in root['cases']:
                    prefix=c['prefix'];oracle=oldg.oracle_from(T,prefix);degree=c['features']['degree'];pred=prior.fit(oracle,degree)
                    assert len(oracle.trace)==len(prefix) and c['features']==g.features(oracle,pred,O,degree)
                    assert set(c['runs'])==set(g.available(c['features']))
                    for action,v in c['runs'].items():verify_run(v,'conservative',action,prefix)
                    export.append(dict(root=g.base.digest([root['seed'],root['family']]),task=dict(observations=o,known_transitions=prefix,permutation_promise=True,degree=degree,features=c['features'],available_actions=g.available(c['features']),proof_node_cap=g.CAP,seen_checkpoints=c['seen'],first_closed_degrees=c['special']),target={a:dict(remaining_queries=v['queries']-len(prefix),proof_nodes=v['nodes'],certificate_method=v['method'],subsequent_decisions=len(v['events'])-1) for a,v in c['runs'].items()},evidence='audited sampled cost under specified sequential conservative continuation; not optimality'))
                    counts['dev_cases']+=1;counts['dev_degree_'+str(degree)]+=1
            else:
                for arm,v in root['runs'].items():verify_run(v,arm)
    assert all(not a&b for a,b in itertools.combinations(seedsets.values(),2))
    out=directory/'verified_dev.jsonl';out.write_text(''.join(json.dumps(x,separators=(',',':'))+'\n' for x in export))
    counts['unique_certificates']=len(cache);counts['export_records']=len(export)
    return dict(counts=counts,sha256={p.name:sha(p) for p in [directory/'dev.json',directory/'confirm.json',directory/'replication.json',out,Path(g.__file__),Path(__file__)]})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args();r=verify(a.directory);(a.directory/'audit.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
