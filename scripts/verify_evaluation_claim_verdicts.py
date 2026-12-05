"""Generate a claim-local receipt from exact fixtures; no model or sealed data."""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from spiral_ln.evaluation_claim_lanes_fixture import fixture_report  # noqa: E402

SOURCES = (
    "src/spiral_ln/evaluation_claim_verdicts.py",
    "src/spiral_ln/evaluation_claim_lanes_fixture.py",
    "src/spiral_ln/evaluation_bpd.py",
    "src/spiral_ln/evaluation_frozen_evidence.py",
    "skills/evalmath-mechinterp-power/scripts/preflight.py",
    "tests/test_evaluation_claim_verdicts.py",
    "scripts/verify_evaluation_claim_verdicts.py",
    "paper/claim_level_verdicts.md",
)


def receipt():
    spec = importlib.util.spec_from_file_location("planner",ROOT/SOURCES[4])
    planner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(planner)
    r = fixture_report(planner.preflight)
    return {**r,"source_sha256":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCES}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    a = p.parse_args()
    r = receipt()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print(json.dumps([(c["id"],c["verdict"]) for c in r["claims"]]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
