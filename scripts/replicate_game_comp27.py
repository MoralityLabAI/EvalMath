"""Seed-disjoint replication of the frozen ranker, screened for posterior-orbit overlap."""
import argparse,json
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import game_comp27 as m
import verify_game_comp27 as audit


def make_roots(manifest,train,prior_tests,per):
    used={m.canonical(r['k'],r['o']) for r in manifest}
    used.update(m.canonical(r['k'],r['o']) for r in prior_tests if len(r['o'])<=7)
    seeds={r['seed'] for r in manifest+prior_tests};buckets=defaultdict(set);counts=Counter();out=[]
    for r in train:
        k,o=r['partial'],r['observations'];buckets[m.invariant(k,o)].add(m.canonical(k,o))
    for si,(n,unknown) in enumerate(m.STRATA):
        accepted=0
        for i in range(10000):
            seed=31000000+si*100000+i;assert seed not in seeds
            k,o=m.old.make_case(n,unknown,seed);counts['attempts']+=1
            sol=m.weighted.Solver(k,o,'uniform',seed);s=sol.full
            if sol.leaf(s):counts['terminal']+=1;sol.clear();continue
            key=m.canonical(m.known(sol,s),o)
            if key in used:counts['root_overlap']+=1;sol.clear();continue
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
            if conflict:counts['posterior_overlap']+=1;continue
            used.add(key);seeds.add(seed);out.append(dict(seed=seed,split='confirm',stratum=si,k=k,o=o));accepted+=1
            counts['accepted']+=1
            if accepted==per:break
        assert accepted==per,(si,accepted,dict(counts))
        print('stratum',si,dict(counts),flush=True)
    return out,dict(counts)


def main(p,per,workers):
    manifest=json.loads((p/'manifest.json').read_text());train=json.loads((p/'train.json').read_text())['records'];prior_tests=[r['root'] for r in json.loads((p/'transfer.json').read_text())['reports']]
    roots,screen=make_roots(manifest,train,prior_tests,per);model=m.fit(train);audit.MODEL=model;rows=[]
    file=p/'replication.json'
    for r in roots:
        rows.append(m.evaluate(r,model));tmp=file.with_suffix('.tmp');tmp.write_text(json.dumps(dict(reports=rows,screen=screen,train_sha256=m.sha(p/'train.json'),source_sha256=m.sha(__file__)),separators=(',',':'))+'\n');tmp.replace(file);print('evaluated',len(rows),r['seed'],flush=True)
    import multiprocessing as mp
    counts=Counter()
    with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context('fork')) as pool:
        for c in pool.map(audit.check,rows):counts.update(c)
    assert not {r['seed'] for r in roots}&{r['seed'] for r in manifest+prior_tests}
    orbit=audit.audit_training([r for r in manifest if r['split']=='dev']+roots,train)
    result=dict(counts=dict(counts),orbit=orbit,screen=screen,summary=audit.summary(rows),receipt_sha256=m.sha(file),source_sha256=m.sha(__file__))
    (p/'replication_audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--per',type=int,default=4);p.add_argument('--workers',type=int,default=4);a=p.parse_args();main(a.directory,a.per,a.workers)
