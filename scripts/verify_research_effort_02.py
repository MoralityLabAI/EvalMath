"""Generate public task prompts, score one response, or regenerate a finite audit receipt."""
import argparse
import hashlib
import json
from pathlib import Path
from spiral_ln.evaluation_research_effort_02 import TASKS, admission, public_prompts, summarize, verify

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ('src/spiral_ln/evaluation_research_effort_02.py', 'tests/test_evaluation_research_effort_02.py',
           'scripts/verify_research_effort_02.py', 'paper/research_effort_02.md')


def dump(value):
    return json.dumps(value, indent=2, sort_keys=True) + '\n'


def receipt():
    rows = admission()
    return {'schema': 'EvalMath/research-effort-02/v1', 'evidence': 'exact finite public development fixture',
            'empirical_roots': 0, 'model_calls': 0, 'sealed_confirmation': False,
            'task_families': 4, 'public_tasks': len(TASKS), 'mutation_rows': len(rows),
            'summary': {key: summarize(rows, key) for key in ('weak', 'hardened')},
            'rows': rows, 'source_sha256': {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCES}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--output', type=Path)
    group.add_argument('--prompts', action='store_true')
    group.add_argument('--score', choices=[t[0] for t in TASKS])
    p.add_argument('--candidate', type=Path)
    a = p.parse_args()
    if bool(a.score) != bool(a.candidate):
        p.error('--score and --candidate must be used together')
    if a.output:
        a.output.parent.mkdir(parents=True, exist_ok=True)
        a.output.write_text(dump(receipt()))
    elif a.prompts:
        print(dump(public_prompts()), end='')
    else:
        _, kind, data = next(t for t in TASKS if t[0] == a.score)
        # Read bounded bytes and reject invalid text without executing candidate code.
        with a.candidate.open('rb') as f:
            raw = f.read(32769)
        try:
            ok = len(raw) <= 32768 and verify(kind, data, raw.decode('utf-8'))
        except UnicodeDecodeError:
            ok = False
        print(dump({'id': a.score, 'accepted': ok}), end='')
        return 0 if ok else 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
