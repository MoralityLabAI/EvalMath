"""Exact-task-disjoint replication and conservative development export decontamination."""
import argparse, hashlib, json, time
from collections import Counter
from pathlib import Path
import game_comp25 as g
import verify_game_comp25 as audit

STRATA=((4,(3,)),)+g.STRATA[1:]


def key(k,o): return tuple(map(tuple,k)),tuple(o)


def reachable(solver):
    """All nonterminal posterior tasks reachable by any informative query."""
    seen=set(); tasks=set(); todo=[solver.full]
    while todo:
        s=todo.pop()
        if s in seen:continue
        seen.add(s)
        if solver.terminal(s):continue
        tasks.add(key(solver.known(s),solver.obs))
        for _,children in solver.options(s):todo.extend(children)
    return tasks


def main(pilot,out):
    out.mkdir(parents=True,exist_ok=True);start=time.perf_counter()
    old=json.loads((pilot/'receipt.json').read_text());used={key(r['partial'],r['observations']) for r in old['records']}
    records=[];export=[];screened=Counter();duplicates=Counter();confirmation=set();dev_root_keys=set()
    for split,offset in [('dev',74900),('confirm',75900)]:
        for si,(n,unknown) in enumerate(STRATA):
            count=attempt=0
            while count<8:
                seed=offset*1000+si*10000+attempt;attempt+=1;assert attempt<20000
                k,o=g.make_case(n,unknown,seed);x=key(k,o);screened[split,si]+=1
                if x in used:duplicates[split,si]+=1;continue
                s=g.Solver(k,o)
                if s.terminal(s.full):s.clear();continue
                used.add(x)
                if split=='dev':dev_root_keys.add(x)
                else:confirmation.update(reachable(s))
                root=f'{split}-{si}-{seed}';r=s.report(root,export if split=='dev' else None)
                records.append(dict(root=root,split=split,stratum=si,seed=seed,partial=k,observations=o,**r));count+=1
            print(split,si,'screened',attempt,'duplicates skipped',duplicates[split,si],flush=True)
    receipt=dict(records=records,screened={f'{k[0]}/{k[1]}':v for k,v in screened.items()},duplicate_roots_skipped=sum(duplicates.values()),strata=STRATA,per_split=8,source_sha256=audit.sha(g.__file__),replication_sha256=audit.sha(__file__),elapsed_seconds=time.perf_counter()-start)
    (out/'receipt.json').write_text(json.dumps(receipt,separators=(',',':'))+'\n')
    (out/'dev_candidates.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in export))
    audit.main(out)
    # Retain only independently audited development tasks, unique by exact input,
    # with no match to any nonterminal confirmation posterior or pilot root.
    pilot_tasks={key(r['partial'],r['observations']) for r in old['records']}
    old_rows=[json.loads(s) for s in (out/'verified_dev.jsonl').read_text().splitlines()]
    kept=[];seen=set();removed=Counter()
    for r in old_rows:
        k=key(r['task']['partial'],r['task']['observations'])
        if k in confirmation:removed['confirmation_overlap']+=1
        elif k in pilot_tasks:removed['pilot_overlap']+=1
        elif k in seen:removed['within_dev_duplicate']+=1
        else:seen.add(k);kept.append(r)
    assert not seen & confirmation and not seen & pilot_tasks
    (out/'verified_dev.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in kept))
    result=dict(root_tasks=len(records),unique_root_tasks=len({key(r['partial'],r['observations']) for r in records}),
                confirmation_reachable_tasks=len(confirmation),candidates=len(old_rows),removed=dict(removed),retained=len(kept),
                retained_action_labels=sum(len(r['target']['actions']) for r in kept),source_sha256=audit.sha(__file__),
                export_sha256=audit.sha(out/'verified_dev.jsonl'),receipt_sha256=audit.sha(out/'receipt.json'))
    (out/'decontamination.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('pilot',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();main(a.pilot,a.out)
