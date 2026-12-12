"""Frozen-quotient completion bound: resolve only genuinely uncertain transitions."""
import argparse, hashlib, itertools, json, time
from collections import Counter
from pathlib import Path
import numpy as np
import game_comp24 as m
import verify_game_comp23 as v
import verify_game_comp16 as a
import verify_game_comp13 as old


def run(root):
    t,o=root['table'],root['obs'];n=len(o);T,O=np.array(t),np.array(o);b=root['job'][0];trace=root['context']['prefix'];start=time.process_time()
    k,c,p,q=m.prev.reconstruct(T,O,b,dict(prefix=trace));p=p.tolist();q=q.tolist();reps=[p.index(i) for i in range(len(q[0]))];qo=[o[x] for x in reps];orc=m.g.Oracle(T)
    for i,x,y in trace:assert orc.query(i,x)==y
    before=len(orc.trace);unknown=[row.count(-1) for row in q];bound=sum(max(0,u-1) for u in unknown)
    for i,row in enumerate(q):
        xs=[j for j,y in enumerate(row) if y<0]
        for j in xs[:-1]:
            x=reps[j];assert p.count(j)==1 and orc.k[i,x]<0
            y=orc.query(i,x);row[j]=p[y]
        if xs:row[xs[-1]]=next(iter(set(range(len(reps)))-set(row)))
        assert sorted(row)==list(range(len(reps)))
    assert len(orc.trace)-before==bound
    # Refine only the frozen quotient; lift the resulting classes to physical states.
    h=m.g.refine(np.array(q),np.array(qo)).tolist();out=m.canon([h[j] for j in p]);elapsed=time.process_time()-start
    assert out==m.canon(root['gold'])
    # Independently verify original and final induced transitions from the actual trace.
    observed=v.partial(t,orc.trace);qcheck,qocheck=old.independent_forced(observed,p,o);assert qcheck==q and qocheck==qo
    assert v.partition(t,o)==v.canon(list(out))
    fq,fo=old.independent_forced(observed,out,o);assert all(y>=0 for row in fq for y in row)
    assert len(a.distinguish(fq,fo))==len(fo)*(len(fo)-1)//2
    return dict(seed=root['job'][3],family=root['job'][4],prefix=before,remaining=bound,unknown=unknown,partition=out,trace=orc.trace,cpu=elapsed)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('directory',type=Path);args=ap.parse_args();path=args.directory/'receipt.json';roots=json.loads(path.read_text());rows=[run(r) for r in roots if r['context']]
    base=json.loads((args.directory/'audit.json').read_text())['by_root'];base={r['seed']:r for r in base};assert set(base)=={r['seed'] for r in rows}
    summary={};rng=np.random.default_rng(72899);idx=np.concatenate([rng.choice([i for i,r in enumerate(rows) if r['family']==f],size=(5000,sum(r['family']==f for r in rows)),replace=True) for f in m.FAMILIES],axis=1)
    for arm in m.ARMS:
        gains=np.array([base[r['seed']]['arms'][arm]['cost']-r['remaining'] for r in rows]);summary[arm]=dict(mean_gain=float(gains.mean()),wins=int((gains>0).sum()),ties=int((gains==0).sum()),losses=int((gains<0).sum()),ci=np.quantile(gains[idx].mean(1),[.025,.975]).tolist(),without_best=float((gains.sum()-gains.max())/(len(rows)-1)))
    out=dict(roots=len(rows),mean_remaining=float(np.mean([r['remaining'] for r in rows])),total_remaining=sum(r['remaining'] for r in rows),mean_cpu=float(np.mean([r['cpu'] for r in rows])),mean_unused_physical=float(np.mean([252-r['prefix']-r['remaining'] for r in rows])),comparison=summary,rows=rows,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),receipt_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (args.directory/'freeze.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='rows'},indent=2))

if __name__=='__main__':main()
