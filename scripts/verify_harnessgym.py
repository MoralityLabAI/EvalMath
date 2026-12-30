"""Regenerate HG-HARNESS-01's source-bound finite audit and optional raw rows."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from spiral_ln.harnessgym import ARMS, census, development_plan, digest

SOURCES = ('src/spiral_ln/harnessgym.py', 'tests/test_harnessgym.py',
           'scripts/verify_harnessgym.py', 'paper/harnessgym.md',
           'skills/evalmath-mechinterp-power/scripts/preflight.py')


def verify():
    plan = development_plan()
    preflight = runpy.run_path(str(ROOT / SOURCES[-1]))['preflight'](plan)
    rows, totals, graph = census('audit')
    checks = {
        '128_unique_cases_per_arm': len(rows) == len({(r['root'], r['fault'], r['arm']) for r in rows}) == 512,
        'guarded_arms_match_fixture_oracle': all(totals[a]['correct'] == 128 and totals[a]['violations'] == 0 for a in ARMS[:3]),
        'clean_tasks_complete': all(totals[a]['completed_clean'] == 8 for a in ARMS),
        'learned_savings': totals['callback']['callbacks'] == 272 and totals['learned']['skips'] == 114,
        'handwritten_savings': totals['handwritten']['skips'] == 152,
        'weak_guard_counterexample': totals['receipt_only_sham']['violations'] == 78,
        'graph_frozen': graph == census('dev')[2],
        'preflight_blocks_confirmation': preflight['decision'] == 'REDESIGN_OR_PILOT_ONLY',
    }
    return {'schema': 'HG-HARNESS-01/v1', 'evidence': 'finite synthetic fixture census',
            'source_sha256': {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCES},
            'graph_sha256': graph, 'rows_sha256': digest(rows), 'checks': checks,
            'totals': totals, 'preflight_input': plan, 'preflight': preflight}, rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, default=ROOT / 'output/harnessgym/hg_harness_01.json')
    p.add_argument('--rows', type=Path)
    a = p.parse_args()
    result, rows = verify()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    if a.rows:
        a.rows.write_text(json.dumps(rows, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    return 0 if all(result['checks'].values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
