"""GAME-COMP-19: proof scheduling with paired upside/downside estimates."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import multiprocessing as mp
from pathlib import Path
import random
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
import game_comp17 as g
import game_comp18 as h

PRICE = .25
REPS = 3
TRAIN = ('quadratic', 'opaque', 'sparse8', 'cubic', 'random_sparse', 'cross_sparse')
TEST = ('quadratic', 'opaque', 'sparse8', 'cubic', 'two_cubic', 'mixed_degree')
ARMS = ('finish', 'query', 'conservative', 'always_prove', 'risk0', 'risk1', 'risk3')
RISK = {'risk0': 0., 'risk1': 1., 'risk3': 3.}
ORIGINAL = g.choice
MODEL = KEYS = None


def world(rank, seed, family):
    if family in h.FAMILIES:
        return h.world(rank, seed, family)
    if family in g.DEV or family in g.CONF:
        return g.world(rank, seed, family)
    t, o, _ = g.prior.world(rank, seed, 'linear')
    rng = random.Random(seed+19001)
    a, b = rng.sample(range(4), 2)
    for action in (a, b) if family == 'two_cubic' else (a,):
        i, *js = rng.sample(range(6), 4 if family == 'two_cubic' else 3)
        perm = [x ^ ((1 << i) if all(x >> j & 1 for j in js) else 0) for x in range(64)]
        t[action] = t[action, perm]
    if family == 'mixed_degree':
        x, y = rng.sample(range(64), 2)
        t[b, x], t[b, y] = t[b, y], t[b, x]
    assert family in ('two_cubic', 'mixed_degree')
    assert all(len(set(row)) == 64 for row in t)
    return t, o, g.base.refine(t, o)


def eligible(f):
    return bool(f['closed'] and g.conservative(f) == 'query')


def gains(c):
    return [(a['queries']-b['queries'])+PRICE*(a['nodes']-b['nodes'])
            for a, b in zip(c['runs']['query'], c['runs']['prove'], strict=True)]


def fresh_train(item):
    seed, rank, family = item
    t, o, p = world(rank, seed, family)
    cases = []
    for behavior, degree in [('query', 1), ('early_quadratic', 2)]:
        _, cs = g.run(t, o, behavior, seed+123, collect=True)
        options = [c for c in cs if c['features']['degree'] == degree and eligible(c['features'])]
        if not options:
            continue
        c = min(options, key=lambda c: (abs(c['features']['queries']-128), c['features']['queries']))
        c['runs'] = {}
        for a in ('query', 'prove'):
            c['runs'][a] = [g.run(t, o, 'conservative', seed*100000+len(c['prefix'])*10+rep,
                                  context=c, forced=a)[0] for rep in range(REPS)]
        cases.append(c)
    print('train', seed, family, len(cases), flush=True)
    return dict(seed=seed, rank=rank, family=family, table=t.tolist(), obs=o.tolist(), gold=p.tolist(), cases=cases)


def fit(old, fresh):
    cases = [(r['seed'], c) for r in old+fresh for c in r['cases'] if eligible(c['features'])]
    keys = list(cases[0][1]['features'])
    counts = Counter(s for s, c in cases)
    x = [[c['features'][k] for k in keys] for _, c in cases]
    y = [[float(np.mean([max(0, v) for v in gains(c)])), float(np.mean([max(0, -v) for v in gains(c)]))] for _, c in cases]
    weights = [1/counts[s] for s, c in cases]
    model = ExtraTreesRegressor(n_estimators=48, max_depth=5, min_samples_leaf=4,
                                random_state=72099, n_jobs=1)
    model.fit(x, y, sample_weight=weights)
    return model, keys, dict(cases=len(cases), groups=len(counts), fresh_cases=sum(len(r['cases']) for r in fresh),
                             fresh_groups=sum(bool(r['cases']) for r in fresh), old_cases=sum(eligible(c['features']) for r in old for c in r['cases']))


def estimates(f):
    up, down = MODEL.predict([[f[k] for k in KEYS]])[0]
    return float(up), float(down)


def choice(f, policy):
    if policy not in ('always_prove', *RISK):
        return ORIGINAL(f, policy)
    b = g.conservative(f)
    if not eligible(f):
        return b
    if policy == 'always_prove':
        return 'prove'
    up, down = estimates(f)
    return 'prove' if up-(1+RISK[policy])*down > 0 else b


def test_job(item):
    seed, rank, family = item
    t, o, p = world(rank, seed, family)
    g.choice = choice
    runs = {a: g.run(t, o, a, seed+123)[0] for a in ARMS}
    for v in runs.values():
        assert np.array_equal(np.equal.outer(v['partition'], v['partition']), np.equal.outer(p, p))
    print('test', seed, family, {k:(v['queries'],v['nodes']) for k,v in runs.items()}, flush=True)
    return dict(seed=seed, rank=rank, family=family, table=t.tolist(), obs=o.tolist(), gold=p.tolist(), runs=runs)


def main():
    global MODEL, KEYS
    ap=argparse.ArgumentParser(); ap.add_argument('training',type=Path); ap.add_argument('--out',type=Path,required=True); ap.add_argument('--workers',type=int,default=4); ap.add_argument('--reuse-train',action='store_true'); a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    old=json.loads(a.training.read_text())['roots']
    train=[(72000+i, (2,3,5)[(i//len(TRAIN)+i%len(TRAIN))%3], TRAIN[i%len(TRAIN)]) for i in range(24)]
    test=[(72100+i, (2,3,5)[(i//len(TEST)+i%len(TEST))%3], TEST[i%len(TEST)]) for i in range(36)]
    ctx=mp.get_context('fork')
    if a.reuse_train:
        fresh=json.loads((a.out/'train.json').read_text())['roots']
    else:
        with ProcessPoolExecutor(max_workers=a.workers,mp_context=ctx) as pool:
            fresh=list(pool.map(fresh_train,train))
        (a.out/'train.json').write_text(json.dumps({'roots':fresh},separators=(',',':'))+'\n')
    MODEL,KEYS,meta=fit(old,fresh); print('fitted',meta,flush=True)
    roots=[]
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=ctx) as pool:
        for root in pool.map(test_job,test):
            roots.append(root)
            r=dict(roots=roots,price=PRICE,risks=RISK,fit=meta,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),training_sha256=hashlib.sha256(a.training.read_bytes()).hexdigest())
            tmp=a.out/'test.tmp'; tmp.write_text(json.dumps(r,separators=(',',':'))+'\n'); tmp.replace(a.out/'test.json')


if __name__=='__main__':main()
