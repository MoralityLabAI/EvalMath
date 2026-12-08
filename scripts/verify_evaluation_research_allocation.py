"""RDA-01 source-hashed exact synthetic receipt."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from spiral_ln import evaluation_research_allocation as r  # noqa: E402

SOURCES=("src/spiral_ln/evaluation_research_allocation.py",
         "tests/test_evaluation_research_allocation.py",
         "scripts/verify_evaluation_research_allocation.py",
         "paper/reusable_discovery_allocation.md")


def receipt():
    cases=[]
    for name,p in r.development_cases().items():
        a=r.action_values(p)
        ref=r.exhaustive_policy_values(p)
        greedy=r.ratio_action(p)
        cases.append(dict(id=name,public=r.packet(p),values={k:str(v) for k,v in a.items()},
                          reference={k:str(v) for k,v in ref.items()},
                          optimal=list(r.optimal_actions(a)),ratio_first=greedy,
                          ratio_first_regret=str(max(a.values())-a[greedy])))
    checks={"independent_plan_enumeration":all(c["values"]==c["reference"] for c in cases),
            "eight_cases":len(cases)==8,
            "unlock_regret":cases[0]["ratio_first_regret"]=="5",
            "scout_regret":cases[1]["ratio_first_regret"]=="3",
            "gate_not_available":"confirm" not in cases[3]["values"],
            "null_stops":cases[5]["optimal"]==["stop"]}
    return dict(schema="rda01-development-v1",evidence_level="exact finite synthetic; unsealed",
                authorization="NONE",cases=cases,checks=checks,
                source_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCES})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    r=receipt()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(json.dumps([(c["id"],c["optimal"],c["ratio_first_regret"]) for c in r["cases"]]))
    return 0 if all(r["checks"].values()) else 1


if __name__=="__main__":
    raise SystemExit(main())
