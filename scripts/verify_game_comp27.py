"""Independent tuple-posterior label/decision replay and exact orbit-overlap audit."""
import argparse, itertools, json, random
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from pathlib import Path
import numpy as np
import game_comp27 as m
import verify_game_comp26 as v

MODEL=None


def canon(k,o):
    best=None;n=len(o)
    for color in (0,1):
        a=tuple(i for i,x in enumerate(o) if x==color);b=tuple(i for i,x in enumerate(o) if x!=color)
        for first in itertools.permutations(a):
            for second in itertools.permutations(b):
                order=first+second
                rows=tuple(sorted(tuple(-1 if row[x]<0 else order.index(row[x]) for x in order) for row in k))
                key=(n,len(first),rows)
                if best is None or key<best:best=key
    return best


def inv(k,o):
    rows=[]
    for flip in (0,1):
        oo=[x^flip for x in o];r=[]
        for row in k:
            counts=Counter((oo[i],2 if y<0 else oo[y]) for i,y in enumerate(row))
            r.append(tuple(counts[i,j] for i in (0,1) for j in (0,1,2)))
        rows.append((len(o),len(k),sum(oo),tuple(sorted(r))))
    return min(rows)


def known(a,s):
    k=[[-1]*len(a.ws[0][0]) for _ in a.ws[0]]
    for i,row in enumerate(k):
        for x in range(len(row)):
            ys={a.ws[j][i][x] for j in s}
            if len(ys)==1:row[x]=next(iter(ys))
    return k


def features(a,s):
    mass=a.mass(s);hist=Counter()
    for i in s:hist[a.ps[i]]+=a.w[i]
    pr={p:F(w,mass) for p,w in hist.items()};imp=1-sum(x*x for x in pr.values());opts=a.options(s);result=[]
    for cell,cs in opts:
        cm=[a.mass(c) for c in cs];probs=[F(w,mass) for w in cm];terminal=F(0);gain=F(0);child_labels=[]
        for c,p,cmass in zip(cs,probs,cm):
            hh=Counter()
            for i in c:hh[a.ps[i]]+=a.w[i]
            child_labels.append(len(hh));terminal+=p*(len(hh)==1)
            gain+=p*sum((F(hh[h],cmass)-pr[h])**2 for h in pr)
        response=1-sum(p*p for p in probs)
        f=[len(a.ws[0][0]),len(a.ws[0]),len(s),len(pr),float(imp),float(max(pr.values())),len(opts),sum(x[0]==cell[0] for x,_ in opts),len(cs),float(terminal),float(gain),float(response),float(max(probs)),float(min(probs)),max(child_labels),float(sum(p*l for p,l in zip(probs,child_labels))),float(sum(p*len(c) for p,c in zip(probs,cs))/len(s))]
        result.append((cell,cs,f,(terminal,gain,response)))
    return result


def make_audit(root,prior):
    ws=v.enumerate_tables(root['k']);ps=[v.label(w,root['o']) for w in ws]
    return v.Audit(ws,ps,root['k'],prior,root['seed'])


def audit_training(manifest,records):
    by_seed=defaultdict(list);counts=Counter();orbits=defaultdict(set)
    for r in records:by_seed[r['seed']].append(r)
    roots=[r for r in manifest if r['split']=='dev'];assert set(by_seed)<={r['seed'] for r in roots}
    for root in roots:
        for prior in m.PRIORS:
            a=make_audit(root,prior)
            for r in by_seed[root['seed']]:
                if r['prior']!=prior:continue
                mask=int(r['mask'],16);s=tuple(i for i in a.root if mask>>i&1);assert s and not a.leaf(s)
                k=known(a,s);o=r['observations'];assert k==r['partial'] and o==root['o'];assert r['weights']==[a.w[i] for i in s]
                assert F(r['optimal'])==F(a.dp(s)[0],a.mass(s))
                expect=a.action_costs(s);assert expect=={tuple(x['cell']):(F(x['expected']),F(x['regret']),x['worst'],x['worst_regret']) for x in r['actions']}
                fs={cell:f for cell,cs,f,score in features(a,s)};assert fs.keys()=={tuple(x['cell']) for x in r['features']}
                for x in r['features']:assert np.allclose(fs[tuple(x['cell'])],x['values'],rtol=0,atol=1e-12)
                orbits[inv(k,o)].add(canon(k,o));counts['train_states']+=1;counts['train_action_labels']+=len(expect)
            a.close()
    assert counts['train_states']==len(records)
    keys=[]
    for root in manifest:
        a=make_audit(root,'uniform');k=known(a,a.root);key=canon(k,root['o']);assert key==m.canonical(k,root['o']);keys.append(key)
        if root['split']=='confirm':
            todo=[a.root];seen=set()
            while todo:
                s=todo.pop()
                if s in seen:continue
                seen.add(s)
                if a.leaf(s):continue
                counts['reachable_confirm_states']+=1;k=known(a,s);i=inv(k,root['o'])
                if i in orbits:
                    assert canon(k,root['o']) not in orbits[i];counts['canonical_comparisons']+=1
                for _,cs in a.options(s):todo.extend(cs)
        a.close()
    assert len(set(keys))==len(manifest);counts['distinct_root_orbits']=len(keys)
    counts['distinct_training_orbits']=sum(map(len,orbits.values()))
    return dict(counts)


def pick(a,s,arm,counts):
    counts['decisions']+=1
    if arm=='optimal':return a.pick(s,'optimal'),[]
    if arm=='gini':counts['first_scores']+=len(a.options(s));return a.gini(s),[]
    rows=features(a,s);counts['first_scores']+=len(rows)
    if arm in ('learned','learned2'):
        scores=MODEL.predict([r[2] for r in rows]);order=[r for r,_ in sorted(zip(rows,scores),key=lambda v:(float(v[1]),v[0][0]))]
    elif arm in ('terminal','terminal2'):order=sorted(rows,key=lambda r:(-r[3][0],-r[3][1],-r[3][2],r[0]))
    elif arm=='gini2':order=sorted(rows,key=lambda r:(-r[3][1],-r[3][2],r[0]))
    elif arm=='random2':order=rows.copy();random.Random(a.seed*100000+sum(1<<i for i in s)).shuffle(order)
    else:assert arm=='look2';order=rows
    if arm in ('terminal','learned'):return order[0][0],[]
    candidates=order if arm=='look2' else order[:2];scores=[]
    for cell,cs,_,_ in candidates:
        counts['look2_candidates']+=1;cost=a.mass(s);risk=F(0)
        for c in cs:
            if a.leaf(c):continue
            cost+=a.mass(c);opts=a.options(c);counts['second_scores']+=len(opts)
            risk+=min(sum(a.impurity(z) for z in zs) for _,zs in opts)
        scores.append((cost,risk,cell))
    return min(scores)[2],[r[0] for r in candidates]


def check(report):
    root=report['root'];counts=Counter(roots=1)
    ws=v.enumerate_tables(root['k']);ps=[v.label(w,root['o']) for w in ws];counts['completion_labels']=len(ws)
    if 'physical' in root:
        p=root['projection'];reps=[p.index(i) for i in range(len(root['o']))];ts=v.enumerate_tables(root['physical']);projected=set()
        assert len(ts)==len(ws)
        for t in ts:
            q=tuple(tuple(p[row[i]] for i in reps) for row in t);assert all(p[row[i]]==q[j][p[i]] for j,row in enumerate(t) for i in range(len(p)));projected.add(q)
            ids={};l=v.label(q,root['o']);lift=tuple(ids.setdefault(l[i],len(ids)) for i in p);assert lift==v.label(t,root['physical_obs']);counts['physical_lifts']+=1
        assert projected==set(ws)
    for prior,r in report['reports'].items():
        a=v.Audit(ws,ps,root['k'],prior,root['seed']);assert a.dp(a.root)==(r['opt'],r['worst']) and a.mass(a.root)==r['mass']
        for arm,out in r['arms'].items():
            tree={tuple(i for i in a.root if int(x['mask'],16)>>i&1):x for x in out['tree']};assert len(tree)==len(out['tree']);seen=set();stats=Counter()
            def walk(s):
                assert s not in seen and s in tree;seen.add(s);item=tree[s]
                if a.leaf(s):assert tuple(item['label'])==a.ps[s[0]];counts['leaves']+=1;counts['completion_paths']+=len(s);return 0,0
                cell,short=pick(a,s,arm,stats);assert cell==tuple(item['cell']) and short==list(map(tuple,item['shortlist']))
                assert len(short)<=2 or arm=='look2';counts['decisions']+=1
                cs=dict(a.options(s))[cell];vs=[walk(c) for c in cs];return a.mass(s)+sum(x[0] for x in vs),1+max(x[1] for x in vs)
            val,worst=walk(a.root);assert len(seen)==len(tree) and val==out['total'] and worst==out['worst']
            assert F(val,r['mass'])==F(out['mean']) and F(val-r['opt'],r['mass'])==F(out['regret']) and dict(stats)==out['stats']
            counts['trees']+=1
        counts['dp_states']+=a.dp.cache_info().currsize;counts['root_priors']+=1;a.close()
    return dict(counts)


def summary(rows):
    return {prior:{arm:dict(mean=float(sum((F(r['reports'][prior]['arms'][arm]['mean']) for r in rows),F(0))/len(rows)),regret=float(sum((F(r['reports'][prior]['arms'][arm]['regret']) for r in rows),F(0))/len(rows)),optimal_roots=sum(F(r['reports'][prior]['arms'][arm]['regret'])==0 for r in rows),cpu=sum(r['reports'][prior]['arms'][arm]['cpu'] for r in rows),look2_candidates=sum(r['reports'][prior]['arms'][arm]['stats'].get('look2_candidates',0) for r in rows),second_scores=sum(r['reports'][prior]['arms'][arm]['stats'].get('second_scores',0) for r in rows)) for arm in m.ARMS} for prior in m.PRIORS}


def main(p,workers):
    global MODEL
    manifest=json.loads((p/'manifest.json').read_text());train=json.loads((p/'train.json').read_text());receipt=json.loads((p/'receipt.json').read_text());rows=receipt['reports'];assert receipt['source_sha256']==m.sha(m.__file__) and receipt['train_sha256']==m.sha(p/'train.json') and receipt['manifest_sha256']==m.sha(p/'manifest.json')
    assert [r['root'] for r in rows]==[r for r in manifest if r['split']=='confirm'];MODEL=m.fit(train['records'])
    counts=audit_training(manifest,train['records']);print('training and orbit audit',counts,flush=True)
    assert counts['reachable_confirm_states']==train['split_audit']['confirm_reachable_incidences']
    import multiprocessing as mp
    total=Counter()
    with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context('fork')) as pool:
        for i,c in enumerate(pool.map(check,rows)):
            total.update(c)
            if i%8==7:print('confirmed',i+1,dict(total),flush=True)
    result=dict(training=counts,confirmation=dict(total),summary=summary(rows),source_sha256=m.sha(__file__),receipt_sha256=m.sha(p/'receipt.json'),train_sha256=m.sha(p/'train.json'))
    (p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--workers',type=int,default=4);a=p.parse_args();main(a.directory,a.workers)
