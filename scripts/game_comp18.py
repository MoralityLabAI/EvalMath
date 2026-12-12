"""Paired action advantages and seed-group calibration. CPU only."""
import argparse, hashlib, json, multiprocessing as mp, random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
import game_comp17 as g
PRICE=.25
REPS=2
FAMILIES=('cubic','fifth','cross_sparse')
MODELS=KEYS=None

def world(rank,seed,family):
    if family=='cubic':return g.world(rank,seed,family)
    t,o,_=g.prior.world(rank,seed,'linear');rng=random.Random(seed+18001)
    if family=='fifth':
        i,*js=rng.sample(range(6),6);a=rng.randrange(4)
        t[a]=t[a,[x^((1<<i) if all(x>>j&1 for j in js) else 0) for x in range(64)]]
    elif family=='cross_sparse':
        for a in range(4):
            x,y=rng.sample(range(64),2);t[a,x],t[a,y]=t[a,y],t[a,x]
    else:raise ValueError(family)
    assert all(len(set(row))==64 for row in t)
    return t,o,g.base.refine(t,o)

def expand(root,c,tag):
    t=np.array(root['table']);o=np.array(root['obs']);out=dict(c);out['runs']={}
    for a in g.available(c['features']):
        runs=[]
        for rep in range(REPS):
            if tag=='train' and rep==0:r=c['runs'][a]
            else:
                s=root['seed']*100000+len(c['prefix'])*100+rep+18000
                r,_=g.run(t,o,'conservative',s,context=c,forced=a)
            assert list(map(tuple,r['trace'][:len(c['prefix'])]))==list(map(tuple,c['prefix']))
            assert np.array_equal(np.equal.outer(r['partition'],r['partition']),np.equal.outer(root['gold'],root['gold']))
            runs.append(r)
        out['runs'][a]=runs
    return out

def train_job(root):
    return dict(root,cases=[expand(root,c,'train') for c in root['cases']])

def panel_job(item):
    split,seed,rank,family=item;t,o,p=world(rank,seed,family)
    root=dict(split=split,seed=seed,rank=rank,family=family,table=t.tolist(),obs=o.tolist(),gold=p.tolist())
    cases=[]
    for behavior in ('query','early_quadratic'):
        _,cs=g.run(t,o,behavior,seed+123,collect=True)
        eligible=[c for c in cs if c['features']['degree']==(1 if behavior=='query' else 2)]
        if eligible:
            c=min(eligible,key=lambda c:(not c['features']['closed'],abs(c['features']['queries']-128),c['features']['queries']))
            cases.append(expand(root,c,split))
    print(split,seed,family,len(cases),flush=True)
    return dict(root,cases=cases)

def cost(run):return run['queries']+PRICE*run['nodes']
def gain(c,a):
    b=g.conservative(c['features']);return float(np.mean([cost(v)-cost(w) for v,w in zip(c['runs'][b],c['runs'][a])]))
def fit(roots):
    cases=[c for r in roots for c in r['cases']];keys=list(cases[0]['features']);models={}
    for a in g.ORDER:
        data=[c for c in cases if a in c['runs']]
        X=[[c['features'][k] for k in keys] for c in data];y=[gain(c,a) for c in data]
        m=ExtraTreesRegressor(n_estimators=24,max_depth=5,min_samples_leaf=4,random_state=71899,n_jobs=1)
        m.fit(X,y);models[a]=m
    return models,keys

def prediction(f):
    b=g.conservative(f);x=[[f[k] for k in KEYS]]
    scores={a:float(MODELS[a].predict(x)[0]) if a!=b else 0. for a in g.available(f)}
    a=max(scores,key=lambda a:(scores[a],-g.ORDER.index(a)))
    return b,a,scores[a]

def calibration(roots):
    groups={}
    for r in roots:
        s=r['seed'];groups.setdefault(s,[])
        for c in r['cases']:
            b,a,p=prediction(c['features']);groups[s].append(p-gain(c,a))
    assert all(groups.values())
    maxima={s:max(v) for s,v in groups.items()}
    return max(0.,max(maxima.values())),maxima

def decision_rows(roots,threshold):
    rows=[]
    for r in roots:
        for c in r['cases']:
            f=c['features'];b,a,p=prediction(f);observed=gain(c,a)
            rows.append(dict(seed=r['seed'],rank=r['rank'],family=r['family'],degree=f['degree'],at=f['queries'],baseline=b,proposal=a,predicted_gain=p,observed_gain=observed,lower_bound=p-threshold,covered=bool(observed>=p-threshold-1e-9),gate=bool(a!=b and p>threshold)))
    return rows

def main():
    global MODELS,KEYS
    p=argparse.ArgumentParser();p.add_argument('training',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=4);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    train=json.loads(a.training.read_text())['roots'];ctx=mp.get_context('fork')
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=ctx) as pool:
        train=list(pool.map(train_job,train))
    (a.out/'train.json').write_text(json.dumps({'roots':train},separators=(',',':'))+'\n')
    MODELS,KEYS=fit(train);print('fitted',sum(len(r['cases']) for r in train),flush=True)
    panels={}
    for split,offset in [('cal',71800),('test',71900)]:
        jobs=[(split,s,random.Random(s+420).choice((2,3,5)),f) for s in range(offset,offset+6) for f in FAMILIES]
        with ProcessPoolExecutor(max_workers=a.workers,mp_context=ctx) as pool:roots=list(pool.map(panel_job,jobs))
        (a.out/f'{split}.json').write_text(json.dumps({'roots':roots},separators=(',',':'))+'\n');panels[split]=roots
        if split=='cal':threshold,maxima=calibration(roots);print('threshold',threshold,maxima,flush=True)
    result=dict(threshold=threshold,cal_group_maxima=maxima,cal=decision_rows(panels['cal'],threshold),test=decision_rows(panels['test'],threshold),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),training_sha256=hashlib.sha256(a.training.read_bytes()).hexdigest(),reps=REPS,price=PRICE)
    (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print('complete',flush=True)

if __name__=='__main__':main()
