"""Generate HG-HARNESS-05's exact finite risk receipt."""
import argparse
from dataclasses import asdict, replace
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from spiral_ln.harness_risk import ARMS, Case, census, plan_input, solve, summarize

SOURCES=('src/spiral_ln/harness_risk.py','tests/test_harness_risk.py','scripts/verify_harness_risk.py',
         'paper/harness_risk.md','skills/evalmath-mechinterp-power/scripts/preflight.py')


def encode(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),default=str)


def verify():
    dev=census('dev'); plan=plan_input(dev)
    preflight=runpy.run_path(str(ROOT/SOURCES[-1]))['preflight'](plan)
    audit=census('audit'); summary=summarize(audit)
    oracle=runpy.run_path(str(ROOT/SOURCES[1]))['oracle']
    optima={n:{a:str(oracle(c,a)) for a in ARMS} for n,c,r in audit}
    c=Case(Q(1,2),Q(1,5),Q(0),Q(1,20),12,3)
    w=solve(c); cert=solve(replace(c,cap=4))
    checks={
        'grid':len(audit)==len({n for n,_,_ in audit})==288 and len(dev)==96,
        'independent_optima':all(str(r[a]['nominal_total'])==optima[n][a] for n,c,r in audit for a in ARMS),
        'caps':all(r[a]['peak']<=c.cap for n,c,r in audit for a in ARMS),
        'actual_cost_accounting':all(r[a]['total']==r[a]['acquisition']+r[a]['residual'] and (a=='naive' or r[a]['total']==r[a]['nominal_total']) for n,c,r in audit for a in ARMS),
        'aware_risk':all(r[a]['worst_leaf_error']<=c.risk and r[a]['false_auth']<=c.risk*r[a]['compile_mass'] for n,c,r in audit for a in ARMS if a!='naive'),
        'certificate_exact':all(r['certificate']['false_auth']==0 for n,c,r in audit),
        'aware_dominates_restrictions':all(r['aware']['total']<=min(r['aware_no_cert']['total'],r['certificate']['total'],r['stop']['total']) for n,c,r in audit),
        'naive_violation':summary['naive']['risk_violations']==59 and w['naive']['false_auth']==Q(1,5) and w['naive']['violating_mass']==1 and w['aware']['total']==12,
        'certificate_witness':cert['aware']['total']==4 and cert['aware']['false_auth']==0,
        'preflight_blocks_confirmation':preflight['decision']=='REDESIGN_OR_PILOT_ONLY'}
    raw={'dev':[(n,asdict(c),r) for n,c,r in dev],'audit':[(n,asdict(c),r) for n,c,r in audit],
         'optima':optima,'preflight_input':plan,'witness':w,'certificate_witness':cert}
    return {'schema':'HG-HARNESS-05/v1','evidence':'exact finite noisy-feedback model; expected callback units',
            'source_sha256':{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCES},'checks':checks,
            'summary':summary,'preflight':preflight,'raw_sha256':{k:sha256(encode(v).encode()).hexdigest() for k,v in raw.items()}},raw


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=ROOT/'output/harnessgym/hg_harness_05.json')
    p.add_argument('--rows',type=Path)
    a=p.parse_args(); r,raw=verify()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    if a.rows: a.rows.write_text(json.dumps(raw,sort_keys=True,indent=2,default=str)+'\n',encoding='utf-8')
    return 0 if all(r['checks'].values()) else 1


if __name__=='__main__': raise SystemExit(main())
