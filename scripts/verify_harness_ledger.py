"""Regenerate HG-HARNESS-07's source-bound exact finite receipt."""
import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from spiral_ln.harness_ledger import ARMS, MODELS, SCHEDULES, census, solve, summarize

SOURCES=('src/spiral_ln/harness_ledger.py','tests/test_harness_ledger.py','scripts/verify_harness_ledger.py',
         'paper/harness_ledger.md','skills/evalmath-mechinterp-power/scripts/preflight.py')


def encode(x): return json.dumps(x,sort_keys=True,separators=(',',':'),default=str)


def verify():
    dev=list(census('dev'))
    plan=dict(schema_version=1,experiment_id='HG-HARNESS-07',independent_unit='finite schedule/parameter cell (shared templates)',
              alpha='1/20',scientific_min_effect='1/20',target_effect='1/5',measurement_resolution='0',
              sham_quantile='19/20',sham_confidence='19/20',planned_comparisons=5,confirm_units_planned=216,
              pilot_from_development_only=True,heldout_sealed=False,units_independent=False,
              pilot=[dict(unit_id=n,paired_effect=str(Q(r['per_use']['cost']-r['joint']['cost'],r['stop']['cost'])),sham_effects=['0']) for n,e,r in dev])
    preflight=runpy.run_path(str(ROOT/SOURCES[-1]))['preflight'](plan)
    rows=list(census('audit')); s=summarize(rows)
    brute=runpy.run_path(str(ROOT/SOURCES[1]))['brute']; opt={}
    for name,e,r in rows:
        _,i,m,c,*_,k=name.split('/')
        opt[name]=brute(SCHEDULES[int(i)],MODELS[int(m)],e,int(c),int(k))
    q=Q(1,20)
    witness={name:{a:solve(sched,model,eps,cap,2,a) for a in ARMS} for name,sched,model,eps,cap in (
        ('persistent',SCHEDULES[0],((q,Q(0)),),q,0),('transient',SCHEDULES[0],((Q(0),q),),q,0),
        ('revocation',SCHEDULES[2],((Q(1,5),Q(0)),),Q(0),2),('off_grid',('a0','a0'),((q,q),),Q(29,200),0))}
    checks={
        'grid':len(rows)==len({n for n,_,_ in rows})==216 and len(dev)==96,
        'all_caps':all(r[a]['spent']<=int(n.split('/')[3]) for n,e,r in rows for a in ARMS),
        'joint_optimality':all(r['joint']['cost']==opt[n] for n,e,r in rows),
        'safe_controls':all(r[a]['worst']<=e for n,e,r in rows for a in ARMS if a!='stale'),
        'joint_dominates':all(r['joint']['cost']<=r[a]['cost'] for n,e,r in rows for a in ARMS if a!='stale'),
        'negative_union_result':all(r['joint']['cost']==r['domain_union']['cost'] for n,e,r in rows),
        'off_grid_separation':witness['off_grid']['joint']['cost']==0 and witness['off_grid']['domain_union']['cost']==1,
        'stale_witness':s['stale']['violating_cells']==7 and witness['revocation']['stale']['worst']==Q(1,5) and witness['revocation']['joint']['worst']==0,
        'persistent_vs_transient':witness['persistent']['joint']['cost']==0 and witness['transient']['joint']['cost']==5,
        'preflight_blocks_confirmation':preflight['decision']=='REDESIGN_OR_PILOT_ONLY'}
    raw=dict(dev=dev,audit=rows,plan=plan,optima=opt,witness=witness)
    return dict(schema='HG-HARNESS-07/v1',evidence='exact finite schedule census; stipulated fault laws',checks=checks,summary=s,
                strict_joint_vs_per_use=sum(r['joint']['cost']<r['per_use']['cost'] for n,e,r in rows),
                preflight=preflight,source_sha256={p:sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCES},
                raw_sha256={k:sha256(encode(v).encode()).hexdigest() for k,v in raw.items()}),raw


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=ROOT/'output/harnessgym/hg_harness_07.json')
    p.add_argument('--rows',type=Path)
    a=p.parse_args(); r,raw=verify()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    if a.rows: a.rows.write_text(json.dumps(raw,sort_keys=True,indent=2,default=str)+'\n',encoding='utf-8')
    return 0 if all(r['checks'].values()) else 1


if __name__=='__main__': raise SystemExit(main())
