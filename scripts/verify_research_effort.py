"""Regenerate the RESEARCH-EFFORT-01 finite receipt and a blocked planner fixture."""
import argparse
import hashlib
import json
from pathlib import Path
from spiral_ln.evaluation_research_effort import POLICIES, fixtures, replay, summarize

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ('src/spiral_ln/evaluation_research_effort.py', 'tests/test_evaluation_research_effort.py',
           'scripts/verify_research_effort.py', 'paper/research_effort_01.md')


def dump(value):
    return json.dumps(value, indent=2, sort_keys=True) + '\n'


def build():
    roots = fixtures()
    all_rows = [replay(r, p) for p in POLICIES for r in roots]
    summary = {p: summarize([r for r in all_rows if r['policy'] == p]) for p in POLICIES}
    expected = {'low_low': (8, 16, 2000), 'high_high': (24, 24, 4680),
                'low_high': (24, 32, 3280), 'failure_aware': (32, 40, 2656)}
    for p, (valid, accepted, cost) in expected.items():
        assert (summary[p]['valid'], summary[p]['accepted'], summary[p]['cost']) == (valid, accepted, cost)
    receipt = {'schema': 'EvalMath/research-effort-01/v1', 'evidence': 'synthetic finite fixture',
               'empirical_roots': 0, 'fixture_rows': len(all_rows), 'distinct_prototypes': 6,
               'summary': summary, 'raw_rows_sha256': hashlib.sha256(dump(all_rows).encode()).hexdigest(),
               'source_sha256': {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCES}}
    # Planner regression only. Six constructed prototypes are not independent model evidence.
    pilot = {'schema_version': 1, 'experiment_id': 'RESEARCH-EFFORT-01-synthetic-regression',
             'independent_unit': 'task family (unverified synthetic prototypes)', 'alpha': '0.05',
             'scientific_min_effect': '0.10', 'target_effect': '0.20', 'measurement_resolution': '0',
             'sham_quantile': '0.95', 'sham_confidence': '0.95', 'planned_comparisons': 3,
             'confirm_units_planned': 48, 'pilot_from_development_only': False,
             'units_independent': False, 'heldout_sealed': False,
             'pilot': [{'unit_id': r.mode, 'paired_effect': int(replay(r, 'failure_aware')['valid']) - int(replay(r, 'low_high')['valid']),
                        'sham_effects': [0]} for r in roots[:6]]}
    return receipt, pilot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--pilot', type=Path)
    args = parser.parse_args()
    receipt, pilot = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(dump(receipt))
    if args.pilot:
        args.pilot.write_text(dump(pilot))


if __name__ == '__main__':
    main()
