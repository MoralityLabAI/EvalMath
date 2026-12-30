"""Tuple-posterior replay, independent orbit checks and exact cost accounting."""
import argparse,json,statistics
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from pathlib import Path
import numpy as np
import game_comp30 as g
import verify_game_comp29 as v
import verify_game_comp27 as a

MODELS=None

def features(sol,s,root,prior,price,i):
    if i==0:return float(price)
    if i==1:return len(root['o'])
    if i==2:return len(root['k'])
    if i==3:return len(s)
    if i==4:return len(sol.options(s))
    if i==5:return len({sol.ps[j] for j in s})
    if i==6:return int(prior=='anchor')
    raise ValueError(i)

def choose(sol,s,root,prior,price,arm):
    if arm in g.m.MODES:return g.m.MODES.index(arm),0
    if arm=='threshold':return (0 if price*len(sol.options(s))>=F(1,4) else 2),3
    node=MODELS[arm];work=1
    while 'mode' not in node:
        f=features(sol,s,root,prior,price,node['feature']);work+=2
        node=node['left'] if f<=node['threshold'] else node['right']
    return node['mode'],work

def check(row):
    root=row['root'];counts=Counter(roots=1)
    for prior,r in row['reports'].items():
        u=v.Audit(root,prior);sol=u.sol;s=sol.root;assert r['mass']==sol.mass(s);counts['completion_incidences']+=len(s);counts['root_priors']+=1
        if root['kind']=='diagnostic' and prior=='uniform':
            p=F(1,10000);vals=[u.conditional(s,p,d) for d in range(6)];costs=[q+p*c for q,c,d in vals];gap=(min(costs[:4])-min(costs[4:]))/sol.mass(s);assert gap>0 and gap==F(r['diagnostic_gap']);counts['strict_deep_roots']+=1
        else:assert r['diagnostic_gap'] is None
        for price,arms in r['rows'].items():
            p=F(price)
            for arm,tree in arms.items():
                lookup={tuple(g.m.w.Solver.ids(int(x['mask'],16))):x for x in tree['tree']};seen=set();modes=Counter();assert len(lookup)==len(tree['tree'])
                def walk(s):
                    assert s in lookup and s not in seen;seen.add(s);x=lookup[s]
                    if sol.leaf(s):
                        assert tuple(x['label'])==sol.ps[s[0]] and 'mode' not in x;counts['policy_leaves']+=1;counts['policy_paths']+=len(s);return 0,0,0
                    if arm=='oracle':
                        q,c,d=u.solve(s,p);over=0;cell,local=u.modes(s)[d];assert (x['mode'],tuple(x['cell']),x['local_work'])==(g.m.MODES[d],cell,local)
                    else:
                        d,over=choose(sol,s,root,prior,p,arm);cell,local=u.modes(s)[d];assert (x['mode'],tuple(x['cell']),x['local'],x['over'])==(d,cell,local,over)
                    modes[g.m.MODES[d]]+=1;counts['policy_decisions']+=1
                    vs=[walk(c0) for c0 in dict(sol.options(s))[cell]];mass=sol.mass(s);pair=(mass+sum(z[0] for z in vs),mass*local+sum(z[1] for z in vs),mass*over+sum(z[2] for z in vs))
                    if arm=='oracle':assert pair[:2]==(q,c)
                    return pair
                assert list(walk(sol.root))==tree['pair'] and len(seen)==len(lookup)
                if arm=='oracle':
                    assert dict(modes)=={k:v for k,v in tree['counts'].items() if k!='leaves'};assert tree['counts']['leaves']==sum('label' in x for x in tree['tree']);assert tuple(tree['pair'][:2])==u.solve(sol.root,p)[:2]
                else:assert dict(modes)==tree['counts']
                counts['policy_trees']+=1
        counts.update(u.counts);u.clear()
    return dict(counts)

def split(p,roots,train):
    previous=json.loads((p/'manifest.json').read_text())+json.loads((p/'test_manifest.json').read_text())+json.loads((p/'manifest29.json').read_text())['roots'];used={a.canon(r['k'],r['o']) for r in previous};buckets=defaultdict(set);counts=Counter();seeds={r['seed'] for r in previous}
    for r in train:
        t=r['task'];buckets[a.inv(t['partial'],t['observations'])].add(a.canon(t['partial'],t['observations']))
    for root in roots:
        assert root['seed'] not in seeds;seeds.add(root['seed']);sol=a.make_audit(root,'uniform');key=a.canon(a.known(sol,sol.root),root['o']);assert key not in used;used.add(key);counts['root_orbits']+=1
        todo=[sol.root] if any(v[0]==len(root['o']) and v[1]==len(root['k']) for v in buckets) else [];seen=set()
        while todo:
            s=todo.pop()
            if s in seen:continue
            seen.add(s)
            if sol.leaf(s):continue
            counts['reachable']+=1;k=a.known(sol,s);i=a.inv(k,root['o'])
            if i in buckets:assert a.canon(k,root['o']) not in buckets[i];counts['canonical_checks']+=1
            for _,cs in sol.options(s):todo.extend(cs)
        sol.close()
    return dict(counts)

def summary(rows):
    out={}
    for kind in ('main','diagnostic'):
        rr=[r for r in rows if r['root']['kind']==kind];out[kind]={}
        for prior in g.m.PRIORS:
            out[kind][prior]={}
            for price in g.PRICES:
                ar={}
                for arm in g.ARMS:
                    pairs=[];counts=Counter();cpu=0
                    for r in rr:
                        report=r['reports'][prior];v=report['rows'][str(price)].get(arm,report['rows']['0'][arm]);pairs.append([F(x,report['mass']) for x in v['pair']]);counts.update(v['counts']);cpu+=v.get('cpu',0)
                    q,c,o=[statistics.mean(x) for x in zip(*pairs)];ar[arm]=dict(queries=float(q),mode_work=float(c),controller_work=float(o),cost=float(q+price*(c+o)),cpu=cpu,modes=dict(counts))
                out[kind][prior][str(price)]=ar
    return out

def main(p,workers,batch):
    global MODELS
    rows=json.loads((p/'receipt30.json').read_text());roots=json.loads((p/'manifest30.json').read_text())['roots'];assert [r['root'] for r in rows]==roots and len(roots)==20
    X,Y,W,train=g.training(p);MODELS=json.loads((p/'models.json').read_text());assert MODELS=={'tree':g.fit(X,Y,W,False),'charged_tree':g.fit(X,Y,W,True)}
    checkpoint=p/'audit_partial.json';source=g.m.sha(__file__);receipt=g.m.sha(p/'receipt30.json')
    if checkpoint.exists():
        saved=json.loads(checkpoint.read_text());assert saved['source']==source and saved['receipt']==receipt;orbit=saved['orbit'];parts=saved['parts']
    else:
        orbit=split(p,roots,train);parts=[];print('orbit',orbit,flush=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for c in pool.map(check,rows[len(parts):len(parts)+batch]):
            parts.append(c);g.m.dump(checkpoint,dict(source=source,receipt=receipt,orbit=orbit,parts=parts));print('checked',len(parts),dict(c),flush=True)
    if len(parts)<len(rows):return
    counts=Counter()
    for c in parts:counts.update(c)
    result=dict(counts=dict(counts),split=orbit,summary=summary(rows),sha256={x.name:g.m.sha(x) for x in (p/'receipt30.json',p/'manifest30.json',p/'models.json',p/'train29.jsonl',Path(g.__file__),Path(__file__))});g.m.dump(p/'audit30.json',result);print('PASS',dict(counts),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--workers',type=int,default=4);p.add_argument('--batch',type=int,default=20);args=p.parse_args();main(args.directory,args.workers,args.batch)
