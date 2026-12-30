"""Regenerate the EET-01--03 exact synthetic receipt."""
import argparse
import hashlib
import json
from fractions import Fraction as Q
from itertools import combinations, product
from pathlib import Path

from spiral_ln.evaluation_efficacy import (
    balanced_accuracy, calibration_interval, detection_frontier,
    projected_parity, reported_score, tv,
)


def verify():
    checks = {}
    bayes = []
    for a, b in product(range(5), repeat=2):
        p, q = ({0: Q(i, 4), 1: Q(4-i, 4)} for i in (a, b))
        best = max(sum((q[z] if d[z] else p[z])/2 for z in p)
                   for d in product((0, 1), repeat=2))
        bayes.append(balanced_accuracy(p, q) == best)
    checks['bayes_enumeration'] = all(bayes)
    roc = []
    p = {0: Q(1, 2), 1: Q(1, 2)}
    for b, k in product(range(5), range(9)):
        q, alpha = {0: Q(b, 4), 1: Q(4-b, 4)}, Q(k, 8)
        brute = max(sum(q[z]*d[z] for z in p)
                    for d in product((Q(i, 4) for i in range(5)), repeat=2)
                    if sum(p[z]*d[z] for z in p) <= alpha)
        roc.append(detection_frontier(p, q, alpha) == brute)
    checks['roc_enumeration'] = all(roc)
    parity = []
    for n in range(1, 9):
        for k in range(n+1):
            for idx in combinations(range(n), k):
                p, q = projected_parity(n, idx)
                parity.append(tv(p, q) == int(k == n) and
                              detection_frontier(p, q, Q(1, 20)) == (1 if k == n else Q(1, 20)))
    checks['parity_all_projections'] = all(parity)
    a, b = Q(3, 4), Q(2, 3)
    qa, qb = reported_score(a, Q(4, 5), Q(1, 10)), reported_score(b, 1, Q(1, 4))
    checks['rank_reversal'] = a > b and qa < qb
    s, f = (Q(3, 4), Q(1)), (Q(0), Q(1, 4))
    lo, hi = calibration_interval(qa, s, f)
    checks['calibration_sharp'] = (lo, hi) == (Q(1, 2), Q(5, 6)) and reported_score(lo, s[1], f[1]) == qa and reported_score(hi, s[0], f[0]) == qa
    checks['zero_false_alarm'] = detection_frontier({0: 1}, {0: Q(1, 3), 1: Q(2, 3)}, 0) == Q(2, 3)
    root = Path(__file__).resolve().parents[1]
    sources = ('src/spiral_ln/evaluation_efficacy.py', 'tests/test_evaluation_efficacy.py', 'scripts/verify_evaluation_efficacy.py')
    return {'schema_version': '0.1', 'evidence': 'exact finite synthetic',
            'checks': checks, 'all_passed': all(checks.values()),
            'case_counts': {'bayes': len(bayes), 'roc': len(roc), 'parity': len(parity)},
            'rank_reversal': {'true': [str(a), str(b)], 'reported': [str(qa), str(qb)]},
            'calibration_interval': [str(lo), str(hi)],
            'source_sha256': {s: hashlib.sha256((root / s).read_bytes()).hexdigest() for s in sources}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report = verify()
    rendered = json.dumps(report, indent=2) + '\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('x', encoding='utf-8') as stream:
            stream.write(rendered)
    else:
        print(rendered, end='')
    return 0 if report['all_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
