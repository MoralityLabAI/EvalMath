"""Regenerate the HG-HARNESS-02 finite audit receipt."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from spiral_ln.harness_native import ARMS, digest, experiment

SOURCES = ('src/spiral_ln/harness_native.py', 'tests/test_harness_native.py',
           'scripts/verify_harness_native.py', 'paper/harness_native.md',
           'skills/evalmath-mechinterp-power/scripts/preflight.py')


def verify():
    result = experiment()
    rows, totals = result['rows'], result['totals']
    plan = result['plan']
    preflight = runpy.run_path(str(ROOT/SOURCES[-1]))['preflight'](plan)
    checks = {
        'positive_only_ambiguous': len(result['positive_graph']) == 2,
        'negative_traces_resolve': len(result['graph']) == 4 and all(not r['complete'] for r in result['training'][-2:]),
        'unseen_family_uses_fallback': all(r['skips']==0 for r in rows if r['arm']=='learned' and r['family']=='certificate'),
        'unique_rows': len(rows)==len({(r['root'],r['arm'],r['fault']) for r in rows})==288,
        'safe_and_complete': all((totals[a]['tools'],totals[a]['stops'],totals[a]['complete'],totals[a]['correct'])==(108,60,12,72) for a in ARMS),
        'callback_counts': [totals[a]['callbacks'] for a in ARMS]==[168,132,152,144],
        'clean_familiar_two_skips': all(r['skips']==2 for r in rows if r['arm']=='learned' and r['fault']=='clean' and r['family']!='certificate'),
        'preflight_blocks_confirmation': preflight['decision']=='REDESIGN_OR_PILOT_ONLY',
    }
    return {'schema':'HG-HARNESS-02/v1', 'evidence':'finite exploratory native-tool fixture census',
            'source_sha256':{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCES},
            'checks':checks, 'totals':totals, 'graph':result['graph'], 'positive_graph':result['positive_graph'],
            'trace_sha256':{k:digest(result[k]) for k in ('training','dev','rows')},
            'preflight_input':plan,'preflight':preflight}, result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=ROOT/'output/harnessgym/hg_harness_02.json')
    p.add_argument('--rows',type=Path)
    a=p.parse_args(); receipt,rows=verify()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    if a.rows: a.rows.write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    return 0 if all(receipt['checks'].values()) else 1


if __name__=='__main__': raise SystemExit(main())
