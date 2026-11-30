"""Frozen ranker: fresh ambiguity-conditioned physical quotients and greedy counterexamples."""
import argparse, itertools, json, random
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from pathlib import Path
import numpy as np
import game_comp27 as m
import verify_game_comp27 as audit
import game_comp21 as physical


def physical_roots(b):
    out=[];eligible=0
    for i in range(5000):
        seed=970000+b*10000+i;r=(2,3,5)[i%3];family=('sparse','cluster','quadratic','opaque')[i%4]
        t,o,p=physical.world(b,4,r,seed,family);p=p.tolist();t=t.tolist();o=o.tolist();reps=[p.index(j) for j in range(max(p)+1)]
        if len(reps)<=7:continue
        qo=[o[x] for x in reps];q=[[p[row[x]] for x in reps] for row in t];single=[j for j in range(len(reps)) if p.count(j)==1]
        if len(single)<5:continue
        rng=random.Random(seed+1);a=rng.randrange(4);selected=rng.sample(single,5);k=[row.copy() for row in q]
        for x in selected:k[a][x]=-1
        eligible+=1;label=m.old.partition(q,qo);ambiguous=False
        for x,y in itertools.combinations(selected,2):
            z=[row.copy() for row in q];z[a][x],z[a][y]=z[a][y],z[a][x]
            if m.old.partition(z,qo)!=label:ambiguous=True;break
        if not ambiguous:continue
        pk=[row.copy() for row in t]
        for x in selected:pk[a][reps[x]]=-1
        out.append(dict(seed=seed,kind='physical',width=b,family=family,k=k,o=qo,physical=pk,physical_obs=o,projection=p,screened=eligible))
        if len(out)==4:break
    assert len(out)==4;return out


def counterexamples(manifest,train):
    used={m.canonical(r['k'],r['o']) for r in manifest};buckets=defaultdict(set)
    for r in train:
        k,o=r['partial'],r['observations'];buckets[m.invariant(k,o)].add(m.canonical(k,o))
    out=[]
    for i in range(10000):
        seed=29000000+i;k,o=m.old.make_case(7,(5,3),seed);key=m.canonical(k,o)
        if key in used:continue
        sol=m.weighted.Solver(k,o,'uniform',seed);s=sol.full
        if sol.leaf(s):sol.clear();continue
        opt=sol.dp(s)[0];a=sol.gini(s);cost=sol.mass(s)+sum(sol.dp(c)[0] for c in sol.children(s,a));reg=F(cost-opt,sol.mass(s))
        if reg<=0:sol.clear();continue
        todo=[s];seen=set();conflict=False
        while todo:
            s=todo.pop()
            if s in seen:continue
            seen.add(s)
            if sol.leaf(s):continue
            kk=m.known(sol,s);inv=m.invariant(kk,o)
            if inv in buckets and m.canonical(kk,o) in buckets[inv]:conflict=True;break
            for _,cs in sol.opts(s):todo.extend(cs)
        sol.clear()
        if conflict:continue
        used.add(key);out.append(dict(seed=seed,kind='greedy_counterexample',k=k,o=o,uniform_gini_first_regret=str(reg)))
        print('diagnostic',len(out),seed,reg,flush=True)
        if len(out)==6:break
    assert len(out)==6;return out


def main(p,workers):
    manifest=json.loads((p/'manifest.json').read_text());train=json.loads((p/'train.json').read_text())['records'];model=m.fit(train);audit.MODEL=model
    roots=physical_roots(6)+physical_roots(7)+counterexamples(manifest,train);file=p/'transfer.json';rows=[]
    for r in roots:
        rows.append(m.evaluate(r,model));tmp=file.with_suffix('.tmp');tmp.write_text(json.dumps(dict(reports=rows,train_sha256=m.sha(p/'train.json'),source_sha256=m.sha(__file__)),separators=(',',':'))+'\n');tmp.replace(file);print('evaluated',len(rows),r['seed'],flush=True)
    import multiprocessing as mp
    counts=Counter()
    with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context('fork')) as pool:
        for c in pool.map(audit.check,rows):counts.update(c)
    # Independently check diagnostic root choice and all reachable posterior orbits.
    diag=[r['root'] for r in rows if r['root']['kind']=='greedy_counterexample'];dev=[r for r in manifest if r['split']=='dev'];dmanifest=dev+[dict(r,split='confirm') for r in diag]
    for r in diag:
        a=audit.make_audit(r,'uniform');opt=a.dp(a.root)[0];gini=a.gini(a.root);assert a.action_costs(a.root)[gini][1]==F(r['uniform_gini_first_regret'])>0;a.close()
    orbit=audit.audit_training(dmanifest,train)
    result=dict(counts=dict(counts),diagnostic_orbits=orbit,summary={name:audit.summary(rs) for name,rs in [('physical64',[r for r in rows if r['root'].get('width')==6]),('physical128',[r for r in rows if r['root'].get('width')==7]),('diagnostic',[r for r in rows if r['root']['kind']=='greedy_counterexample'])]},receipt_sha256=m.sha(file),source_sha256=m.sha(__file__))
    (p/'transfer_audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--workers',type=int,default=4);a=p.parse_args();main(a.directory,a.workers)
