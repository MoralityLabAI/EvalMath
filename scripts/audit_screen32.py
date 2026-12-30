"""Audit every eligible development root, export all exact VOC labels separately."""
import argparse,json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import game_comp32 as m
import verify_game_comp32 as v
import verify_game_comp27 as a

def main(p,workers,batch):
    dev=json.loads((p/'dev.json').read_text());roots=[r for r in dev['rows'] if r['eligible']];assert len(roots)==227
    test=[r for k in ('main','diagnostic') for r in json.loads((p/f'{k}.json').read_text())['accepted']];keys=[a.canon(r['k'],r['o']) for r in roots];assert len(keys)==len(set(keys)) and not set(keys)&{a.canon(r['k'],r['o']) for r in test}
    assert all(sorted(sum(x<0 for x in row) for row in r['k'])==[3,5] for r in roots+test)
    file=p/'screen_audit_partial.json';source=m.g.m.sha(__file__);base=m.g.m.sha(p/'dev.json')
    if file.exists():
        saved=json.loads(file.read_text());assert saved['source']==source and saved['base']==base;parts=saved['parts']
    else:parts=[]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for c,e in pool.map(v.check,[(r,None,{}) for r in roots[len(parts):len(parts)+batch]]):
            parts.append(dict(counts=c,record=e));m.g.m.dump(file,dict(source=source,base=base,parts=parts))
    print('audited',len(parts),len(roots),flush=True)
    if len(parts)<len(roots):return
    records=[x['record'] for x in parts];assert [r['seed'] for r in records]==[r['seed'] for r in roots]
    assert sum(r['target']['positive'] for r in records)==8
    counts=Counter()
    for x in parts:counts.update(x['counts'])
    out=p/'verified_screen_dev.jsonl';out.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in records))
    m.g.m.dump(p/'screen_audit.json',dict(counts=dict(counts),eligible=len(records),positive=8,nonpositive=219,distinct_root_orbits=len(keys),export_sha256=m.g.m.sha(out),source_sha256=source,dev_sha256=base));print('PASS',dict(counts),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--workers',type=int,default=4);p.add_argument('--batch',type=int,default=80);r=p.parse_args();main(r.directory,r.workers,r.batch)
