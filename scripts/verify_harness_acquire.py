"""Regenerate HG-HARNESS-03's exact finite receipt and optional raw traces."""
import argparse
from hashlib import sha256
import json
from math import factorial
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from spiral_ln.harness_acquire import experiment, plan_input

SOURCES = ('src/spiral_ln/harness_acquire.py','src/spiral_ln/harness_native.py',
           'tests/test_harness_acquire.py','scripts/verify_harness_acquire.py','paper/harness_acquire.md',
           'skills/evalmath-mechinterp-power/scripts/preflight.py')


def verify():
    plan = plan_input()
    preflight = runpy.run_path(str(ROOT/SOURCES[-1]))['preflight'](plan)
    r = experiment(include_rows=True)
    traces = r.pop('traces'); e = r['economics']
    checks = {
        'active_separates_all_pairs': all(p['active'][0]['separated_pairs']==6 and p['final_hypotheses']==1 and p['active_callbacks']==3 for p in r['pools']),
        'passive_order_census': all(sum(p['passive_histogram'].values())==factorial(6) and p['passive_mean_callbacks']=='7' for p in r['pools']),
        'joint_order_census':sum(e['passive_total_histogram'].values())==factorial(6)**3,
        'graph_doubles':len(r['positive_graph'])==3 and len(r['active_graph'])==6,
        'safe_correct_outcomes':all((t['tools'],t['stops'],t['complete'],t['correct'])==(108,60,12,72) for t in r['totals'].values()),
        'exact_acquisition_costs':(e['active_acquisition_callbacks'],e['passive_mean_acquisition_callbacks'],e['seed_callbacks'])==(9,'21',18),
        'net_accounting':(e['active_net_full'],e['passive_mean_net_full'],e['active_net_incremental'],e['passive_mean_net_incremental'])==(9,'-3',3,'-9'),
        'preflight_blocks_confirmation':preflight['decision']=='REDESIGN_OR_PILOT_ONLY',
    }
    return dict(r,schema='HG-HARNESS-03/v1',evidence='exact finite candidate-pool census; native tools with reference callback',checks=checks,
                preflight_input=plan,preflight=preflight,source_sha256={p:sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCES}), traces


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=ROOT/'output/harnessgym/hg_harness_03.json')
    p.add_argument('--rows',type=Path)
    a=p.parse_args(); r, traces=verify()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    if a.rows: a.rows.write_text(json.dumps(traces,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    return 0 if all(r['checks'].values()) else 1


if __name__=='__main__':raise SystemExit(main())
