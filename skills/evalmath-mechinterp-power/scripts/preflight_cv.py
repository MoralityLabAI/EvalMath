"""Add development allocation advice without changing the existing power gate."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from preflight import preflight, report_view
from spiral_ln.evaluation_cv02 import preflight_advice


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pilot", type=Path, required=True)
    p.add_argument("--cv", type=Path, help="optional audited development-only CV manifest")
    p.add_argument("--out", type=Path)
    p.add_argument("--strict", action="store_true")
    p.add_argument("--report", action="store_true", help="human-facing v2 report without legacy decision")
    a = p.parse_args()
    result = preflight(json.loads(a.pilot.read_text()))
    cv = json.loads(a.cv.read_text()) if a.cv else None
    result.update(preflight_advice(result, cv))
    s = json.dumps(report_view(result) if a.report else result, indent=2, sort_keys=True) + "\n"
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(s)
    else:
        print(s, end="")
    return 2 if a.strict and result["decision"] != "READY_FOR_CONFIRMATION" else 0


if __name__ == "__main__":
    raise SystemExit(main())
