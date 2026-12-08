"""Reconstruct and validate the frozen pilot; optionally rerun the fits."""
import argparse
import base64
import hashlib
import itertools
import json
import random
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ('single', 'loop', 'sham1', 'sham3', 'flat')


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',', ':')) + '\n').encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--planner', type=Path, default=HERE.parents[1] / 'skills/evalmath-mechinterp-power/scripts/preflight.py')
    p.add_argument('--replay', action='store_true')
    a = p.parse_args()
    r = json.loads((HERE / 'compact_receipt.json').read_text())
    assert digest((HERE / 'pilot.py').read_bytes()) == r['source_sha256']
    bank = list(itertools.permutations(range(8)))
    random.Random(8516).shuffle(bank)
    ids = ['dev-' + ''.join(map(str, v)) for v in bank[8192:8256]]
    assert ids == r.pop('root_ids') and len(set(bank[:8256])) == 8256
    packed = base64.b64decode(r.pop('packed_outcomes_base64'), validate=True)
    r.pop('packed_format')
    assert len(packed) == 64 * 2 * 5 * 4
    raw_hash, pilot_hash = r.pop('raw_receipt_sha256'), r.pop('preflight_input_sha256')
    bits = iter(packed)
    rows = [{'unit_id': rid, 'fits': [{arm: [[(next_byte >> i) & 1 for i in range(8)]
            for next_byte in itertools.islice(bits, 4)] for arm in ARMS} for _ in range(2)]} for rid in ids]
    assert next(bits, None) is None
    def score(row, arm, depths):
        return sum(sum(f[arm][d]) for f in row['fits'] for d in depths)
    for arm in ARMS:
        for label, depths in [('reasoning', (2, 3)), ('retention', (0, 1))]:
            assert r['arms'][arm][label] == sum(score(row, arm, depths) for row in rows)
    r['raw_rows'] = rows
    assert digest(canonical(r)) == raw_hash
    spec = dict(schema_version=1, experiment_id='MFL-LITE-01',
        independent_unit='distinct permutation table, conditional on fixed fits',
        alpha='0.05', scientific_min_effect='0.05', target_effect='0.10',
        measurement_resolution='1/32', sham_quantile='0.95', sham_confidence='0.95',
        planned_comparisons=1, confirm_units_planned=128,
        pilot_from_development_only=True, heldout_sealed=False, units_independent=False,
        pilot=[{'unit_id': row['unit_id'],
                'paired_effect': str(Fraction(score(row, 'loop', (2, 3)) - score(row, 'single', (2, 3)), 32)),
                'sham_effects': [str(Fraction(score(row, arm, (2, 3)) - score(row, 'single', (2, 3)), 32))
                                 for arm in ('sham1', 'sham3')]} for row in rows])
    assert digest(canonical(spec)) == pilot_hash
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / 'preflight_input.json').write_bytes(canonical(spec))
        run = subprocess.run([sys.executable, str(a.planner.resolve()), '--pilot', str(path / 'preflight_input.json'),
                              '--report', '--strict'], capture_output=True, text=True)
        assert run.returncode == 2, run.stderr
        assert json.loads(run.stdout) == json.loads((HERE / 'preflight_report.json').read_text())
        if a.replay:
            (path / 'pilot.py').write_bytes((HERE / 'pilot.py').read_bytes())
            subprocess.run([sys.executable, str(path / 'pilot.py')], check=True)
            assert digest((path / 'receipt.json').read_bytes()) == raw_hash
            assert digest((path / 'preflight_input.json').read_bytes()) == pilot_hash
    print('PASS: source, split, 20,480 binary outcomes, receipt digests, strict preflight' + (', training replay' if a.replay else ''))


if __name__ == '__main__':
    main()
