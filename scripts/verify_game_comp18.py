"""Audit all sampled branches and reconstruct group calibration. CPU only."""
import argparse, hashlib, itertools, json
from collections import Counter
from pathlib import Path
import numpy as np
import game_comp18 as h
import game_comp17 as g
import game_comp15 as oldg
import game_comp11 as prior
import verify_game_comp16 as audit
import verify_game_comp13 as oldaudit


def verify(directory):
    data={s:json.loads((directory/f'{s}.json').read_text())['roots'] for s in ('train','cal','test')}
    summary=json.loads((directory/'summary.json').read_text());counts=Counter();cache={};seeds={s:{r['seed'] for r in roots} for s,roots in data.items()};export=[]
    assert all(not a&b for a,b in itertools.combinations(seeds.values(),2))
    for split,roots in data.items():
        for r in roots:
            t,o,gold=r['table'],r['obs'],r['gold'];n=len(o);T,O=np.array(t),np.array(o);pairs=list(itertools.combinations(range(n),2));truth=audit.distinguish(t,o)
            assert all(sorted(row)==list(range(n)) for row in t)
            assert truth=={(x,y) for x,y in pairs if gold[x]!=gold[y]}
            for c in r['cases']:
                prefix=c['prefix'];orc=oldg.oracle_from(T,prefix);degree=c['features']['degree'];pred=prior.fit(orc,degree)
                assert len(orc.trace)==len(prefix) and c['features']==g.features(orc,pred,O,degree)
                assert set(c['runs'])==set(g.available(c['features']))
                for a,runs in c['runs'].items():
                    assert len(runs)==h.REPS
                    for v in runs:
                        p=v['partition'];trace=v['trace'];k=[[-1]*n for _ in t]
                        assert len(trace)==v['queries']<=252 and trace[:len(prefix)]==prefix
                        assert truth=={(x,y) for x,y in pairs if p[x]!=p[y]}
                        for i,x,y in trace:
                            assert 0<=i<len(t) and 0<=x<n and k[i][x]==-1 and y not in k[i] and t[i][x]==y;k[i][x]=y
                        key=(r['seed'],r['family'],tuple(p),tuple(map(tuple,k)))
                        if key not in cache:
                            q,qo=oldaudit.independent_forced(k,p,o);m=len(qo);target=set(itertools.combinations(range(m),2));d=audit.distinguish(q,qo)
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
                        counts[cache[key]]+=1;counts['certificates']+=1;counts['charged_extension_cells']+=len(trace)-len(prefix)
                        assert sum(e['nodes'] for e in v['events'])==v['nodes']
                        assert v['events'] and v['events'][0]['at']==len(prefix) and v['events'][0]['action']==a
                        d=degree;last=len(prefix)
                        for j,e in enumerate(v['events']):
                            start=e['at'];assert d==e['degree'] and last<=start<=e['end']<=len(trace) and 0<=e['nodes']<=g.CAP
                            oracle=oldg.oracle_from(T,trace[:start]);pd=prior.fit(oracle,d)
                            assert len(oracle.trace)==start and e['features']==g.features(oracle,pd,O,d)
                            expected=a if j==0 else g.conservative(e['features']);assert e['action']==expected and expected in g.available(e['features'])
                            if expected=='quadratic':d=2
                            if expected=='prove':assert e['status'] in ('certified','refuted','unknown')
                            else:assert e['nodes']==0
                            last=e['end'];counts['events']+=1
                counts[split+'_cases']+=1;counts[split+'_degree_'+str(degree)]+=1
                if split=='train':export.append(dict(root=g.base.digest([r['seed'],r['family']]),task=dict(observations=o,known_transitions=prefix,permutation_promise=True,degree=degree,features=c['features'],available_actions=g.available(c['features']),seen_checkpoints=c['seen'],first_closed_degrees=c['special'],proof_node_cap=g.CAP),target={a:dict(samples=[dict(remaining_queries=v['queries']-len(prefix),proof_nodes=v['nodes'],method=v['method']) for v in vs],mean_paired_gain=h.gain(c,a)) for a,vs in c['runs'].items()},evidence='audited sampled costs against conservative continuation; not optimality or expected-cost guarantee'))
            counts[split+'_roots']+=1
        print(split,dict(counts),flush=True)
    h.MODELS,h.KEYS=h.fit(data['train']);threshold,maxima=h.calibration(data['cal']);assert threshold==summary['threshold'] and {str(k):v for k,v in maxima.items()}==summary['cal_group_maxima']
    for split in ('cal','test'):assert h.decision_rows(data[split],threshold)==summary[split]
    out=directory/'verified_dev.jsonl';out.write_text(''.join(json.dumps(x,separators=(',',':'))+'\n' for x in export));counts['export_records']=len(export);counts['unique_certificates']=len(cache)
    return dict(counts=counts,sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [directory/'train.json',directory/'cal.json',directory/'test.json',directory/'summary.json',out,Path(h.__file__),Path(__file__)]})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args();r=verify(a.directory);(a.directory/'audit.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2),flush=True)
