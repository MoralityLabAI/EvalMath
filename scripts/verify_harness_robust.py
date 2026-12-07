"""Generate HG-HARNESS-06 exact finite audit receipt."""
import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from spiral_ln.harness_robust import ARMS, SCENARIOS, census, solve, summarize

SOURCES = ('src/spiral_ln/harness_robust.py', 'tests/test_harness_robust.py',
           'scripts/verify_harness_robust.py', 'paper/harness_robust.md',
           'skills/evalmath-mechinterp-power/scripts/preflight.py')


def encode(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), default=str)


def verify():
    dev = list(census('dev'))
    plan = dict(schema_version=1, experiment_id='HG-HARNESS-06', independent_unit='finite parameter cell, shared templates',
                alpha='1/20', scientific_min_effect='1/20', target_effect='1/5', measurement_resolution='0',
                sham_quantile='19/20', sham_confidence='19/20', planned_comparisons=5, confirm_units_planned=108,
                pilot_from_development_only=True, heldout_sealed=False, units_independent=False,
                pilot=[dict(unit_id=n, paired_effect=str((r['stop']['cost']-r['joint']['cost'])/sum(t)), sham_effects=['0']) for n,c,e,t,r in dev])
    preflight = runpy.run_path(str(ROOT/SOURCES[-1]))['preflight'](plan)
    audit = list(census('audit')); summary = summarize(audit)
    common, mixed = (solve(SCENARIOS[i], (10,10), Q(1,20), 2) for i in range(2))
    checks = {
        'grid': len(dev)==36 and len(audit)==len({n for n,*_ in audit})==108,
        'caps': all(v['peak']<=cap for _,cap,_,_,r in audit for a in ARMS for v in r[a]['reports']),
        'robust_risk': all(v['worst']<=eps and not v['violating_mass'] for _,_,eps,_,r in audit for a in ('joint','union','certificate') for v in r[a]['reports']),
        'nested_cost': all(r['edgewise']['cost']<=r['joint']['cost']<=min(r['union']['cost'],r['certificate']['cost'],r['stop']['cost']) for _,_,_,_,r in audit),
        'certificate_exact': all(v['wrong']==0 for _,_,_,_,r in audit for v in r['certificate']['reports']),
        'common_witness': common['joint']['cost']==2 and common['union']['cost']==11 and common['joint']['reports'][1]['worst']==Q(1,20),
        'independent_witness': mixed['edgewise']['reports'][1]['worst']==1-Q(19,20)**2 and mixed['joint']['cost']==11,
        'violations': [summary[a]['violating_cells'] for a in ARMS]==[0,45,18,0,0,0],
        'preflight_blocks_confirmation': preflight['decision']=='REDESIGN_OR_PILOT_ONLY',
    }
    raw = dict(dev=dev, audit=audit, plan=plan, common=common, mixed=mixed)
    return dict(schema='HG-HARNESS-06/v1', evidence='exact finite model', checks=checks, summary=summary,
                strict_joint_over_union=sum(r['joint']['cost']<r['union']['cost'] for _,_,_,_,r in audit),
                preflight=preflight, source_sha256={p:sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCES},
                raw_sha256={k:sha256(encode(v).encode()).hexdigest() for k,v in raw.items()}), raw


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, default=ROOT/'output/harnessgym/hg_harness_06.json')
    p.add_argument('--rows', type=Path)
    a=p.parse_args(); receipt, raw=verify()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(receipt, sort_keys=True, indent=2)+'\n', encoding='utf-8')
    if a.rows: a.rows.write_text(json.dumps(raw, sort_keys=True, indent=2, default=str)+'\n', encoding='utf-8')
    return 0 if all(receipt['checks'].values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
