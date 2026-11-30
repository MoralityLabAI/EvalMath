"""Fresh-cache root decision timings; paired randomized order, no support setup charge."""
import argparse,json,random,statistics,time
from pathlib import Path
import game_comp33 as m

def main(p,reps):
    training=json.loads((p/'train33.json').read_text());models=m.fit(training);rows=json.loads((p/'receipt33.json').read_text());out=[];rng=random.Random(33199)
    for row in rows:
        r=row['root'];sol=m.g.g.W.Solver(r['k'],r['o'],'uniform',r['seed']);rs,n,f=m.g.stage(sol,sol.full);sol.clear()
        if len(rs)==1:continue
        arms=('terminal','lazy','reverse','root_gate','anytime','balanced');timings={a:[] for a in arms};marginal={a:[] for a in ('lazy','anytime','balanced')}
        for rep in range(reps):
            order=list(arms);rng.shuffle(order)
            for arm in order:
                sol=m.g.g.W.Solver(r['k'],r['o'],'uniform',r['seed']);meta=m.Meta(sol);start=time.process_time_ns();a,w,o,i,gates=m.decide(sol,sol.full,arm,models,meta);elapsed=time.process_time_ns()-start
                expected=row['arms'][arm]['tree'][0];assert (list(a),w,o,i)==(expected['cell'],expected['work'],expected['over'],expected['prefix']);timings[arm].append(elapsed);meta.close()
            order=list(marginal);rng.shuffle(order)
            for arm in order:
                sol=m.g.g.W.Solver(r['k'],r['o'],'uniform',r['seed']);prepared=m.g.stage(sol,sol.full);stop=row['arms'][arm]['tree'][0]['prefix'];t=time.process_time_ns()
                for i,x in enumerate(m.tape(sol,sol.full,prepared=prepared)):
                    if i==stop:break
                elapsed=time.process_time_ns()-t;assert i==stop and list(x['cell'])==row['arms'][arm]['tree'][0]['cell'];marginal[arm].append(elapsed);sol.clear()
        out.append(dict(seed=r['seed'],kind=r['kind'],decision_ns=timings,tape_only_ns=marginal))
    summary={}
    for kind in ('ordinary','diagnostic'):
        rs=[r for r in out if r['kind']==kind];summary[kind]=dict(roots=len(rs))
        for field in ('decision_ns','tape_only_ns'):
            summary[kind][field]={a:statistics.mean(statistics.median(r[field][a]) for r in rs) for a in rs[0][field]}
    m.g.g.m.dump(p/'bench33.json',dict(reps=reps,rows=out,summary=summary,receipt_sha256=m.g.g.m.sha(p/'receipt33.json'),source_sha256=m.g.g.m.sha(__file__)));print(json.dumps(summary,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--reps',type=int,default=7);r=p.parse_args();main(r.directory,r.reps)
