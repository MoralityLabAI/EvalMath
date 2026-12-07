"""Generate TF-01 finite-fixture and exact-law receipt."""
import argparse
import hashlib
import json
from fractions import Fraction as F
from pathlib import Path
from spiral_ln.evaluation_task_factory import FAMILIES, generate, validate, digest, rescue, screen_law, semantic_id

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ['src/spiral_ln/evaluation_task_factory.py', 'tests/test_evaluation_task_factory.py', 'scripts/verify_evaluation_task_factory.py']


def build():
    tasks = [generate(f, s) for f in FAMILIES for s in range(32)]
    answers = [validate(t) for t in tasks]
    variants = [rescue(t, 'Inspect the relevant relation.') for t in tasks]
    laws = {}
    checks = {'unique_root_ids': len({t['root'] for t in tasks}) == 128,
              'unique_revision_ids': len({digest(t) for t in tasks+variants}) == 256,
              'variant_gold_preserved': [validate(t) for t in variants] == answers,
              'public_dev_only': all(t['split'] == 'public_dev' for t in tasks)}
    for p in map(F, ('0', '1/4', '1/2', '3/4', '1')):
        law = screen_law(p)
        laws[str(p)] = {'mass': {f'{n}:{k}': str(v) for (n,k),v in sorted(law.items())},
                        'expected_attempts': str(sum(n*v for (n,_),v in law.items()))}
        checks[f'law_normalized_{p}'] = sum(law.values()) == 1
        checks[f'early_tails_{p}'] = law[4,'easy_drop'] == p**4 and law[8,'audit_zero'] == (1-p)**8
    return {'schema': 'TF-01/v1', 'evidence': 'exact finite synthetic fixtures and Bernoulli law',
            'roots': len(tasks), 'unique_base_payloads': len({semantic_id(t) for t in tasks}),
            'unique_payloads_by_family': {f:len({semantic_id(t) for t in tasks if t['family'] == f}) for f in FAMILIES},
            'variants': len(variants), 'model_attempts': 0,
            'checks': checks, 'screen_laws': laws, 'root_manifest_sha256': digest(tasks),
            'source_sha256': {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCES}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'output/evaluation_task_factory/tf01_v1.json')
    args = parser.parse_args()
    receipt = build()
    assert all(receipt['checks'].values())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2, sort_keys=True)+'\n', encoding='utf-8')
