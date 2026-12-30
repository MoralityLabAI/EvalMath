"""Post-hoc class-balanced training control on the frozen GC35 test panel."""
import argparse,json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from pathlib import Path
from sklearn.tree import DecisionTreeRegressor
import game_comp35 as m
import verify_game_comp35 as v

def fit(records):
    models={};stats={}
    for sc,kind in [('root','entry'),('incumbent','entry'),('incumbent','halt')]:
        rows=[]
        for r in records:
            for row in r['rows']:
                if row['schedule']!=sc:continue
                for z in row['labels']:
                    if (z['index']==0)!=(kind=='entry'):continue
                    rows.append((r['seed'],z['features']+[int(r['prior']=='anchor'),1/row['denom']],float(F(z['net']))))
        counts=Counter(s for s,_,_ in rows);mass=Counter()
        for s,_,y in rows:mass[y>0]+=1/counts[s]
        weights=[1/(counts[s]*mass[y>0]) for s,_,y in rows]
        model=DecisionTreeRegressor(max_depth=2,min_samples_leaf=8,random_state=35099)
        model.fit([x for _,x,_ in rows],[y for _,_,y in rows],sample_weight=weights);key=sc+'_'+kind;models[key]=model;stats[key]=dict(positive=sum(y>0 for _,_,y in rows),count=len(rows),positive_root_weight=mass[True],nonpositive_root_weight=mass[False])
    return models,stats

def run(args):
    r,models=args;arms=m.ARMS;m.ARMS=('learn_root','learn_incumbent')
    try:return m.test_one((r,models))
    finally:m.ARMS=arms

def audit(args):
    original,balanced,models=args;assert original['root']==balanced['root'];r=original['root'];merged=json.loads(json.dumps(original));balanced=json.loads(json.dumps(balanced))
    for prior in m.PRIORS:
        for d in m.DENOMS:merged['reports'][prior]['reports'][str(d)].update(balanced['reports'][prior]['reports'][str(d)])
    c=v.job((r,None,merged,models));return c,merged

def main(p,workers):
    train=json.loads((p/'retained35.json').read_text())['records'];models,stats=fit(train);original=json.loads((p/'receipt35.json').read_text());rows=[];counts=Counter()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for r in pool.map(run,[(r['root'],models) for r in original]):rows.append(r)
        m.dump(p/'balanced35.json',rows)
        merged=[]
        for c,r in pool.map(audit,[(x,y,models) for x,y in zip(original,rows)]):counts.update(c);merged.append(r)
    result=dict(training=stats,audit=dict(counts),summary=v.summarize(merged),source_sha256=m.g.g.g.m.sha(__file__),receipt_sha256=m.g.g.g.m.sha(p/'balanced35.json'))
    m.dump(p/'balanced_audit35.json',result);print('PASS',dict(counts),stats,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--workers',type=int,default=4);r=p.parse_args();main(r.directory,r.workers)
