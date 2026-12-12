"""Resume a partially completed campaign by atomically checkpointing individual branches."""
import argparse,json,os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import game_comp22 as g

def write(path,data):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,separators=(',',':'))+'\n');tmp.replace(path)

def arm_job(task):
    item,arm,output=task
    b,a,r,seed,f=item;t,o,p=g.g.world(*item)
    v=g.simulate(t,o,b,seed+123,arm)
    assert np.array_equal(np.equal.outer(v['partition'],v['partition']),np.equal.outer(p,p))
    write(Path(output),v);return seed,arm,v['queries'],v['nodes']

def pair_job(task):
    item,ref,rep,arm,output=task
    b,a,r,seed,f=item;t,o,p=g.g.world(*item)
    v=g.simulate(t,o,b,seed*1000+rep,'absolute',ref,arm)
    assert np.array_equal(np.equal.outer(v['partition'],v['partition']),np.equal.outer(p,p))
    write(Path(output),v);return seed,rep,arm,v['queries'],v['nodes']

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--workers',type=int,default=4);ap.add_argument('--batch',type=int,default=4);args=ap.parse_args()
    out=args.out;file=out/'receipt.json';roots=json.loads(file.read_text());manifest=g.manifest();cache=out/'branches';cache.mkdir(exist_ok=True)
    assert [tuple(x['job']) for x in roots]==manifest[:len(roots)]
    todo=[]
    for item in manifest[len(roots):]:
        seed=item[3]
        for arm in g.ARMS:
            path=cache/f'{seed}_{arm}.json'
            if not path.exists():todo.append((item,arm,str(path)))
    if todo:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            for v in pool.map(arm_job,todo[:args.batch]):print(v,flush=True)
        return
    for item in manifest[len(roots):]:
        seed=item[3];runs={arm:json.loads((cache/f'{seed}_{arm}.json').read_text()) for arm in g.ARMS}
        ref=next((runs[arm]['refutation'] for arm in ('absolute','density','weighted') if runs[arm]['refutation'] is not None),None)
        paired=[]
        if ref:
            todo=[]
            for rep in range(2):
                for arm in ('witness','target'):
                    path=cache/f'{seed}_{rep}_{arm}.json'
                    if not path.exists():todo.append((item,ref,rep,arm,str(path)))
            if todo:
                with ProcessPoolExecutor(max_workers=args.workers) as pool:
                    for v in pool.map(pair_job,todo[:args.batch]):print(v,flush=True)
                return
            paired=[{arm:json.loads((cache/f'{seed}_{rep}_{arm}.json').read_text()) for arm in ('witness','target')} for rep in range(2)]
        t,o,p=g.g.world(*item);roots.append(dict(job=item,table=t.tolist(),obs=o.tolist(),gold=p.tolist(),runs=runs,refutation=ref,paired=paired));write(file,roots);print('assembled',len(roots),seed,flush=True)

if __name__=='__main__':main()
