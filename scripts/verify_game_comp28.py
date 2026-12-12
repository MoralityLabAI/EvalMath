"""Independent tuple-posterior Bellman, policy and split audit for GAME-COMP-28."""
import argparse, json, itertools, statistics, time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from pathlib import Path
import numpy as np
from sklearn.tree import DecisionTreeClassifier
import game_comp28 as m
import verify_game_comp26 as v
import verify_game_comp27 as a

MODEL=GATE=COMPILED=None


def order(rows,counts):
    X=[r[2] for r in rows];p=MODEL.predict(X);q=COMPILED(X)
    assert np.allclose(p,q,rtol=0,atol=1e-12)
    counts['compiled_predictions']+=len(X)
    return [r for r,_ in sorted(zip(rows,p),key=lambda z:(round(float(z[1]),12),z[0][0]))],p


def ties(rows):
    top=max(row[3][0] for row in rows);return [r for r in rows if r[3][0]==top]


def gate_x(rows,scores):
    p=sorted(float(v) for v in scores);t=sorted((float(r[3][0]) for r in rows),reverse=True)
    return rows[0][2][:7]+[len(ties(rows)),t[0],t[0]-t[1],p[0],p[1]-p[0],p[-1]-p[0],max(float(r[3][1]) for r in rows)]


def score(sol,s,row):
    cell,children,_,_=row;nt=[c for c in children if not sol.leaf(c)];cost=sol.mass(s);residual=F(0);second=0
    for c in nt:
        cost+=sol.mass(c);opts=sol.options(c);second+=len(opts)
        residual+=min(sum(sol.impurity(z) for z in zs) for _,zs in opts)
    return (cost,residual,cell),second


def choose(sol,s,rows,force_full=False):
    if len(rows)==1 and not force_full:return rows[0][0],0,0
    scored=[score(sol,s,r) for r in rows];return min(x[0] for x in scored)[2],len(rows),sum(x[1] for x in scored)


def gate_audit(train,manifest):
    roots={r['seed']:r for r in manifest if r['split']=='dev'};groups=Counter(r['seed'] for r in train);by=defaultdict(list);stats=Counter();X=[];Y=[];W=[]
    for r in train:by[r['seed'],r['prior']].append(r)
    for (seed,prior),rs in by.items():
        root=roots[seed];sol=a.make_audit(root,prior)
        for r in rs:
            s=tuple(i for i in sol.root if int(r['mask'],16)>>i&1);assert not sol.leaf(s);rows=a.features(sol,s);rank,p=order(rows,stats)
            labels=sol.action_costs(s);assert {tuple(v['cell']):F(v['regret']) for v in r['actions']}=={c:v[1] for c,v in labels.items()}
            menu=[rank[:1],rank[:2],rank[:4],ties(rows)];values=[]
            for i,cs in enumerate(menu):
                cell,n,sec=choose(sol,s,cs);values.append((labels[cell][1]+m.PRICE*(n+sec),n+sec,i))
            i=min(values)[2];stats[m.MODES[i]]+=1;stats['gate_labels']+=1;X.append(gate_x(rows,p));Y.append(i);W.append(1/groups[seed])
        sol.close()
    gate=DecisionTreeClassifier(max_depth=3,min_samples_leaf=12,random_state=28099);gate.fit(X,Y,sample_weight=W)
    assert np.array_equal(gate.predict(X),GATE.predict(X))
    return dict(stats),gate


def check(row):
    root=row['root'];ws=v.enumerate_tables(root['k']);ps=[v.label(w,root['o']) for w in ws];counts=Counter(roots=1,completions=len(ws))
    for prior,report in row['reports'].items():
        sol=v.Audit(ws,ps,root['k'],prior,root['seed']);mass=sol.mass(sol.root);assert mass==report['mass'] and sol.dp(sol.root)==(report['opt'],report['worst'])
        assert sol.dp.cache_info().currsize==report['dp_states']
        counts['dp_states']+=sol.dp.cache_info().currsize;counts['root_priors']+=1
        for arm,out in report['arms'].items():
            tree={tuple(i for i in sol.root if int(x['mask'],16)>>i&1):x for x in out['tree']};seen=set();stats=Counter();assert len(tree)==len(out['tree'])
            def walk(s):
                assert s in tree and s not in seen;seen.add(s);r=tree[s]
                if sol.leaf(s):
                    assert tuple(r['label'])==ps[s[0]] and 'cell' not in r;counts['leaves']+=1;counts['completion_paths']+=len(s);return 0,0,0
                mode=None;n=sec=0;stats['decisions']+=1
                if arm=='optimal':cell=sol.pick(s,'optimal')
                elif arm=='gini':cell=sol.gini(s)
                else:
                    rr=a.features(sol,s);term=sorted(rr,key=lambda z:(-z[3][0],-z[3][1],-z[3][2],z[0]));candidates=[]
                    if arm=='terminal':cell=term[0][0]
                    elif arm=='terminal2':candidates=term[:2]
                    elif arm=='look2':candidates=rr
                    elif arm=='pruned':candidates=ties(rr)
                    else:
                        rank,p=order(rr,counts)
                        if arm=='forest1':cell=rank[0][0]
                        elif arm=='forest2':candidates=rank[:2]
                        else:
                            assert arm=='adaptive';mode=int(GATE.predict([gate_x(rr,p)])[0]);candidates=[rank[:1],rank[:2],rank[:4],ties(rr)][mode];stats[m.MODES[mode]]+=1
                    if candidates:cell,n,sec=choose(sol,s,candidates,arm=='look2')
                assert tuple(r['cell'])==cell and r['mode']==mode and r['candidates']==n and r['second_scores']==sec
                stats['candidates']+=n;stats['second_scores']+=sec;counts['policy_decisions']+=1
                children=dict(sol.options(s))[cell];w=sol.mass(s);vs=[walk(c) for c in children]
                return w+sum(v[0] for v in vs),w*(n+sec)+sum(v[1] for v in vs),1+max(v[2] for v in vs)
            q,work,worst=walk(sol.root);assert len(seen)==len(tree) and (q,work,worst)==(out['total'],out['work'],out['worst']) and dict(stats)==out['counts']
            assert F(out['mean'])==F(q,mass) and F(out['mean_work'])==F(work,mass) and F(out['priced'])==F(q,mass)+m.PRICE*F(work,mass)
            counts['trees']+=1
        assert [(r['mask'],r.get('cell'),r.get('label')) for r in report['arms']['pruned']['tree']]==[(r['mask'],r.get('cell'),r.get('label')) for r in report['arms']['look2']['tree']]
        counts['exact_pruning_trees']+=1;sol.close()
    return dict(counts)


def split_check(train,manifest,previous,roots):
    seed_set={r['seed'] for r in manifest+previous};assert len({r['seed'] for r in roots})==len(roots) and not seed_set&{r['seed'] for r in roots}
    buckets=defaultdict(set)
    for r in train:buckets[a.inv(r['partial'],r['observations'])].add(a.canon(r['partial'],r['observations']))
    prior_keys={a.canon(r['k'],r['o']) for r in manifest+previous if len(r['o'])<=8};new_keys=set();counts=Counter()
    for root in roots:
        sol=a.make_audit(root,'uniform');k=a.known(sol,sol.root);key=a.canon(k,root['o']);assert key not in prior_keys and key not in new_keys;new_keys.add(key)
        if not any(key[0]==len(root['o']) and key[1]==len(root['k']) for key in buckets):
            counts['dimension_disjoint_roots']+=1;sol.close();continue
        todo=[sol.root];seen=set()
        while todo:
            s=todo.pop()
            if s in seen:continue
            seen.add(s)
            if sol.leaf(s):continue
            counts['reachable_test_states']+=1;k=a.known(sol,s);i=a.inv(k,root['o'])
            if i in buckets:assert a.canon(k,root['o']) not in buckets[i];counts['canonical_comparisons']+=1
            for _,cs in sol.options(s):todo.extend(cs)
        sol.close()
    counts['distinct_new_root_orbits']=len(new_keys);return dict(counts)


def summarize(rows):
    out={}
    for group,rs in [('all',rows),('in_domain',[r for r in rows if r['root']['stratum']<4]),('large',[r for r in rows if r['root']['stratum']==4])]:
        out[group]={}
        for prior in m.g.PRIORS:
            out[group][prior]={}
            for arm in m.ARMS:
                reports=[r['reports'][prior] for r in rs];vs=[r['arms'][arm] for r in reports];counts=Counter()
                for v0 in vs:counts.update(v0['counts'])
                out[group][prior][arm]=dict(mean_queries=float(statistics.mean(F(v0['mean']) for v0 in vs)),mean_work=float(statistics.mean(F(v0['mean_work']) for v0 in vs)),mean_priced=float(statistics.mean(F(v0['priced']) for v0 in vs)),optimal_roots=sum(F(v0['mean'])==F(r['opt'],r['mass']) for v0,r in zip(vs,reports)),cpu_seconds=sum(v0['cpu'] for v0 in vs),counts=dict(counts))
    return out


def main(p,workers):
    global MODEL,GATE,COMPILED
    r=json.loads((p/'receipt.json').read_text());train=json.loads((p/'train.json').read_text())['records'];manifest=json.loads((p/'manifest.json').read_text());previous=[v['root'] for f in ('replication.json','transfer.json') for v in json.loads((p/f).read_text())['reports']]
    assert m.g.sha(p/'train.json')==r['training_sha256'];rows=r['reports'];roots=[x['root'] for x in rows];assert roots==json.loads((p/'test_manifest.json').read_text()) and len(roots)==16
    MODEL=m.g.fit(train);COMPILED,_=m.compile_forest(MODEL,p);m.COMPILED=COMPILED;GATE,_=m.train_gate(train,manifest)
    gate_counts,gate=gate_audit(train,manifest);assert {x:gate_counts.get(x,0) for x in m.MODES if gate_counts.get(x,0)}==r['gate_counts'];GATE=gate
    print('gate audit',gate_counts,flush=True)
    split=split_check(train,manifest,previous,roots);print('split audit',split,flush=True)
    import multiprocessing as mp
    counts=Counter()
    with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context('fork')) as pool:
        for i,x in enumerate(pool.map(check,rows)):counts.update(x);print('audited',i+1,dict(counts),flush=True)
    out=dict(counts=dict(counts),gate_audit=gate_counts,split=split,summary=summarize(rows),sha256={x.name:m.g.sha(x) for x in (p/'receipt.json',p/'test_manifest.json',p/'train.json',Path(m.__file__),Path(__file__),p/'forest.c')})
    m.dump(p/'audit.json',out);print('PASS',dict(counts),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--workers',type=int,default=4);a0=p.parse_args();main(a0.directory,a0.workers)
