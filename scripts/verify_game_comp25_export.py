"""Independently check the final replication export against all reachable test posteriors."""
import argparse, json
from pathlib import Path
from collections import Counter
import verify_game_comp25 as v


def key(k,o):return tuple(map(tuple,k)),tuple(o)


def main(pilot,out):
    old=json.loads((pilot/'receipt.json').read_text())['records'];roots=json.loads((out/'receipt.json').read_text())['records']
    old_keys={key(r['partial'],r['observations']) for r in old};keys={key(r['partial'],r['observations']) for r in roots}
    assert len(keys)==len(roots) and not keys&old_keys
    test=set()
    for r in roots:
        if r['split']!='confirm':continue
        a=v.Audit(r['partial'],r['observations']);todo=[a.root];seen=set()
        while todo:
            s=todo.pop()
            if s in seen:continue
            seen.add(s)
            if a.leaf(s):continue
            test.add(key(a.known(s),a.o))
            for _,cs in a.options(s):todo.extend(cs)
        a.close()
    candidates=[json.loads(s) for s in (out/'dev_candidates.jsonl').read_text().splitlines()];retained=[json.loads(s) for s in (out/'verified_dev.jsonl').read_text().splitlines()]
    assert v.sha(out/'dev_candidates.jsonl')==json.loads((out/'audit.json').read_text())['sha256']['verified_dev.jsonl']
    expected=[];used=set();removed=Counter()
    for r in candidates:
        k=key(r['task']['partial'],r['task']['observations'])
        if k in test:removed['confirmation_overlap']+=1
        elif k in old_keys:removed['pilot_overlap']+=1
        elif k in used:removed['within_dev_duplicate']+=1
        else:used.add(k);expected.append(r)
    assert expected==retained
    declared=json.loads((out/'decontamination.json').read_text())
    assert declared['confirmation_reachable_tasks']==len(test) and declared['removed']==dict(removed)
    assert declared['retained']==len(retained) and declared['export_sha256']==v.sha(out/'verified_dev.jsonl')
    result=dict(unique_roots=len(keys),pilot_overlap=len(keys&old_keys),test_reachable=len(test),candidates=len(candidates),removed=dict(removed),retained=len(retained),action_labels=sum(len(r['target']['actions']) for r in retained),export_sha256=v.sha(out/'verified_dev.jsonl'),source_sha256=v.sha(__file__))
    (out/'export_audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('pilot',type=Path);p.add_argument('replication',type=Path);a=p.parse_args();main(a.pilot,a.replication)
