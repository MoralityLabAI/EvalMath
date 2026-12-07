"""Regenerate the HG-HARNESS-04 finite economic acquisition audit."""
import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from spiral_ln.harness_budget import ARMS, Case, cases, census, plan_input, solve, summarize

SOURCES = ('src/spiral_ln/harness_budget.py','tests/test_harness_budget.py',
           'scripts/verify_harness_budget.py','paper/harness_budget.md',
           'skills/evalmath-mechinterp-power/scripts/preflight.py')


def encode(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),default=str)


def verify():
    dev = census('dev'); plan = plan_input(dev)
    preflight = runpy.run_path(str(ROOT/SOURCES[-1]))['preflight'](plan)
    independent = runpy.run_path(str(ROOT/SOURCES[1]))['independent_optimum']
    rows = census('audit'); summary = summarize(rows)
    domain = dict(cases('audit'))
    oracle = {name:str(independent(case)) for name,case in domain.items()}
    witnesses = {name:solve(case) for name,case in {
        'complementarity':Case((1,)*8,((3,5),),((1,1,Q(1)),(2,1,Q(1))),2),
        'erasures':Case((1,)*8,((3,5),),((1,1,Q(1,2)),(2,1,Q(1,2))),2),
        'expensive_information':Case((1,)*8,((1,1),),((1,2,Q(1)),),2)}.items()}
    checks = {
        'finite_grid':len(rows)==len(domain)==288 and len(dev)==96 and not set(domain)&{n for n,_ in dev},
        'independent_optimum':all(str(r['bellman']['total'])==oracle[n] for n,r in rows),
        'all_caps':all(r[a]['peak']<=domain[n].cap for n,r in rows for a in ARMS),
        'exact_accounting':all(r[a]['total']==r[a]['acquisition']+r[a]['residual'] for _,r in rows for a in ARMS),
        'bellman_dominates':all(r['bellman']['total']<=r[a]['total'] for _,r in rows for a in ARMS),
        'complementarity':witnesses['complementarity']['bellman']['total']==2 and witnesses['complementarity']['myopic']['total']==5,
        'uncertain_probe_stop':witnesses['erasures']['bellman']['total']==5 and witnesses['erasures']['information']['total']==Q(23,4),
        'expensive_information_stop':witnesses['expensive_information']['bellman']['total']==1 and witnesses['expensive_information']['information']['total']==2,
        'preflight_blocks_confirmation':preflight['decision']=='REDESIGN_OR_PILOT_ONLY',
    }
    raw = {'dev':dev,'audit':rows,'independent_optima':oracle,'preflight_input':plan,'witnesses':witnesses}
    return {'schema':'HG-HARNESS-04/v1','evidence':'exact finite parameter census; model-based expected callback units',
            'source_sha256':{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCES},
            'checks':checks,'summary':summary,'preflight':preflight,
            'raw_sha256':{k:sha256(encode(v).encode()).hexdigest() for k,v in raw.items()}},raw


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=ROOT/'output/harnessgym/hg_harness_04.json')
    p.add_argument('--rows',type=Path)
    a=p.parse_args(); r,raw=verify()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    if a.rows: a.rows.write_text(json.dumps(raw,sort_keys=True,indent=2,default=str)+'\n',encoding='utf-8')
    return 0 if all(r['checks'].values()) else 1


if __name__=='__main__':raise SystemExit(main())
