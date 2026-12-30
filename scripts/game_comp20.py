"""GAME-COMP-20: frozen risk3 replication, 72 roots x two streams."""
import argparse, hashlib, json, multiprocessing as mp, random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import game_comp19 as p
import game_comp17 as g

FAMILIES = p.TEST + ('two_quartic', 'cluster_sparse')
ARMS = ('finish', 'query', 'conservative', 'always_prove', 'structural', 'risk3')
PRICE = .25
REPS = 2
BASE_SHA = '3453ce499f147fc76fdf06e7e8ba93c7ae06502860618a60a35bb1fd13ff82cf'
FRESH_SHA = 'c8ebf1ba05e16ec86f3306d0b20c8159e2b1d9bf10426db3df995731d33d60c6'
MODEL_SHA = '1c16915033aafd92198ccb362c22cd7ec6a38f22977da52b5ff3dc075e65a157'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def manifest():
    return [(72200 + 9*i+j, (2,3,5)[j%3], f) for i,f in enumerate(FAMILIES) for j in range(9)]


def world(rank, seed, family):
    if family in p.TEST:
        return p.world(rank, seed, family)
    t,o,_ = g.prior.world(rank,seed,'linear')
    rng = random.Random(seed+20001)
    if family == 'two_quartic':
        for a in rng.sample(range(4),2):
            i,*js = rng.sample(range(6),5)
            perm = [x ^ ((1<<i) if all(x>>j&1 for j in js) else 0) for x in range(64)]
            t[a] = t[a,perm]
    elif family == 'cluster_sparse':
        # One action perturbed within a randomly chosen three-dimensional face.
        a = rng.randrange(4); varying = rng.sample(range(6),3)
        fixed = rng.randrange(64) & ~sum(1<<j for j in varying)
        xs = [x for x in range(64) if x & ~sum(1<<j for j in varying) == fixed]
        rng.shuffle(xs)
        for x,y in zip(xs[::2],xs[1::2]): t[a,x],t[a,y] = t[a,y],t[a,x]
    else:
        raise ValueError(family)
    assert all(len(set(row))==64 for row in t)
    return t,o,g.base.refine(t,o)


def choice(f, arm):
    if arm != 'structural':
        return p.choice(f,arm)
    b = g.conservative(f)
    if not p.eligible(f):
        return b
    # A deliberately untrained gate: at most CAP unresolved pair seeds.
    n = f['classes']; unresolved = round((1-f['inverse_fraction'])*n*(n-1)/2)
    return 'prove' if 0 < unresolved <= g.CAP else b


def fit(base, fresh):
    assert sha(base)==BASE_SHA and sha(fresh)==FRESH_SHA and sha(p.__file__)==MODEL_SHA
    p.MODEL,p.KEYS,meta = p.fit(json.loads(base.read_text())['roots'],json.loads(fresh.read_text())['roots'])
    assert meta['cases']==115 and meta['groups']==26
    return meta


def job(item):
    seed,rank,family = item; t,o,truth = world(rank,seed,family)
    g.choice = choice
    streams=[]
    for rep in range(REPS):
        stream=seed*1000+rep+200
        runs={a:g.run(t,o,a,stream)[0] for a in ARMS}
        for r in runs.values():
            assert np.array_equal(np.equal.outer(r['partition'],r['partition']),np.equal.outer(truth,truth))
        streams.append(dict(rep=rep,stream=stream,runs=runs))
    print(seed,family,[(s['runs']['conservative']['queries'],s['runs']['risk3']['queries']) for s in streams],flush=True)
    return dict(seed=seed,rank=rank,family=family,table=t.tolist(),obs=o.tolist(),gold=truth.tolist(),streams=streams)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('base',type=Path);ap.add_argument('fresh',type=Path);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--workers',type=int,default=4);ap.add_argument('--batch',type=int,default=12);a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);meta=fit(a.base,a.fresh)
    jobs=manifest();header=dict(manifest=jobs,arms=ARMS,reps=REPS,price=PRICE,fit=meta,source_sha256=sha(__file__),base_sha256=sha(a.base),fresh_sha256=sha(a.fresh),policy_sha256=sha(p.__file__))
    header=json.loads(json.dumps(header)); file=a.out/'receipt.json'
    if file.exists():
        old=json.loads(file.read_text());roots=old.pop('roots');assert old==header
    else:
        (a.out/'manifest.json').write_text(json.dumps(header,indent=2)+'\n');roots=[]
    assert [r['seed'] for r in roots]==[j[0] for j in jobs[:len(roots)]]
    # Atomic checkpoint after every root, retaining completed work on interruption.
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=mp.get_context('fork')) as pool:
        for root in pool.map(job,jobs[len(roots):len(roots)+a.batch]):
            roots.append(root);tmp=a.out/'receipt.tmp';tmp.write_text(json.dumps(dict(header,roots=roots),separators=(',',':'))+'\n');tmp.replace(file)
    print('completed',len(roots),'of',len(jobs),flush=True)


if __name__=='__main__':main()
