"""Audit final certificates, brute-force small worlds, and export checked dev records."""
import argparse
from collections import Counter
from itertools import combinations, permutations, product
import json
import hashlib
from pathlib import Path
import random
import numpy as np
import game_comp14 as new
import game_comp13 as prev
import game_comp12 as old
import game_comp10 as base
import game_comp11 as prior
import verify_game_comp13 as audit


def multi_action():
    rng=random.Random(71499); ps=list(audit.partitions(4)); perms=list(permutations(range(4))); counts=Counter()
    for _ in range(300):
        true=rng.choices(perms,k=2); k=[[v if rng.random()<.65 else -1 for v in row] for row in true]
        ts=[[t for t in perms if all(v<0 or v==t[x] for x,v in enumerate(row))] for row in k]
        for p in ps:
            if not all(audit.closed([t],p) for rows in ts for t in rows): continue
            for qo in product(range(2),repeat=max(p)+1):
                o=[qo[c] for c in p]; target={(x,y) for x,y in combinations(range(4),2) if p[x]!=p[y]}
                truth=all(audit.distinguish(t,o)==target for t in product(*ts))
                res=new.propagated(k,p,o); assert (res['status']=='certified')==truth
                if not truth:
                    w=res['witness']; c=w['partition']; t=w['completion']
                    assert all(tuple(row) in allowed for row,allowed in zip(t,ts)) and audit.closed(t,c)
                    assert len(set(c))<len(set(p)) and all(p[x]!=p[y] or c[x]==c[y] for x,y in combinations(range(4),2))
                    assert all(c[x]!=c[y] or o[x]==o[y] for x,y in combinations(range(4),2))
                counts['decisions']+=1; counts[res['status']]+=1
    return dict(counts)


def partial(trace,n,a):
    k=np.full((a,n),-1,dtype=int)
    for i,x,y in trace:
        assert k[i,x]<0 and y not in k[i];k[i,x]=y
    return k


def replay_and_export(data,out):
    counts=Counter(); records=[]; paired=[]
    for root in data['roots']:
        t=np.array(root['table']); o=np.array(root['obs']); n=len(o); a=len(t)
        key=base.digest([root['seed'],root['family']]); run=root['runs']['adaptive_bounded']; trace=run['trace']
        assert run['nodes']<=new.TOTAL_NODES
        for d in run['decisions']:
            k=old.infer(partial(trace[:d['at']],n,a))
            if d['kind']=='closure_query':
                p=d['partition']; w=d['witness']; i=w['action']; x,y=w['pair']; row=w['completion']
                assert sorted(row)==list(range(n)) and all(v<0 or v==z for v,z in zip(k[i],row))
                assert p[x]==p[y] and p[row[x]]!=p[row[y]]
                assert trace[d['at']]==d['query']+[d['response']]
                counts['closure_witnesses']+=1
                target=dict(query=d['query'],compatible_refutation=w,observed_response=d['response'])
                task=dict(kind='closure_query',observations=o.tolist(),known=k.tolist(),partition=list(p))
                evidence='completion witness and actual response independently checked; query choice is heuristic'
            else:
                assert d['kind']=='escalate'
                # Reconstruct affine prior from the already revealed fitting entries.
                fake=base.Oracle(t); fake.k=partial(trace[:d['at']],n,a)
                pred=prior.fit(fake,1); assert not fake.trace
                low=sum(k[i,x]>=0 and k[i,x]!=pred[i,x] for i in range(a) for x in prior.supports(2))
                assert low==d['contradictions'] and low>0
                assert all(x.bit_count()<=2 for i,x,y in trace[d['at']:d['end']])
                counts['escalations']+=1
                task=dict(kind='prior_escalation',observations=o.tolist(),known=k.tolist(),degree=1)
                target=dict(degree=2,observed_low_weight_contradictions=int(low),additional_queries=trace[d['at']:d['end']])
                evidence='contradiction and fitting queries checked; escalation is heuristic'
            if root['split']=='dev':records.append(dict(root=key,task=task,target=target,evidence=evidence))
        # Fixed transcript checkpoints: compare exact solvers at same candidate and cap.
        for budget in sorted(set([64,96,128,160,192,224,len(trace)])):
            if budget>len(trace):continue
            k=old.infer(partial(trace[:budget],n,a)); fake=base.Oracle(t);fake.k=partial(trace[:budget],n,a)
            p=base.refine(prev.repair(prior.fit(fake,1),k),o); assert not fake.trace
            if old.closure(k,p)[1] is not None:continue
            first=prev.minimality(k,p,o,cap=256); second=new.propagated(k,p,o,cap=256)
            if first['status']!='unknown' and second['status']!='unknown':assert first['status']==second['status']
            paired.append(dict(root=key,split=root['split'],budget=budget,old_status=first['status'],new_status=second['status'],old_nodes=first['nodes'],new_nodes=second['nodes']))
        if root['split']=='dev':
            records.append(dict(root=key,task=dict(kind='certify_quotient',observations=o.tolist(),known=partial(trace,n,a).tolist(),permutation_promise=True),target=dict(partition=run['partition'],method=run['final_method'],queries=run['queries']),evidence='independently verified universal closure and minimality'))
    out.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in records))
    counts['dev_records']=len(records)
    return dict(counts=counts,paired=paired,export_sha256=hashlib.sha256(out.read_bytes()).hexdigest())


def main():
    p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--export',type=Path,required=True);a=p.parse_args()
    final=audit.verify(a.receipt)
    # The old tiny verifier supplies brute-force truth and checks the new witnesses.
    saved=prev.minimality;prev.minimality=new.propagated
    try: tiny=audit.tiny()
    finally:prev.minimality=saved
    multi=multi_action();other=replay_and_export(json.loads(a.receipt.read_text()),a.export)
    result=dict(final=final,tiny=tiny,multi_action=multi,decision_audit=other,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest());a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='decision_audit'},indent=2))


if __name__=='__main__':main()
