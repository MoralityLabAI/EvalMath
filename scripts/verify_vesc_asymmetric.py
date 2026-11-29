"""Regenerate the registered VESC-12 receipt."""
import argparse
import hashlib
import json
from pathlib import Path
from spiral_ln.evaluation_vesc_asymmetric import receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    r = receipt()
    root = Path(__file__).resolve().parents[1]
    paths = ('src/spiral_ln/evaluation_vesc_asymmetric.py',
             'src/spiral_ln/evaluation_vesc_gym.py',
             'tests/test_vesc_asymmetric.py', 'scripts/verify_vesc_asymmetric.py')
    r['source_sha256'] = {p: hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths}
    r['oracle_check_count'] = r.pop('checks')
    r['checks'] = {'exact_oracle_assertions_passed': r['oracle_check_count'] == 2469}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(r, sort_keys=True, separators=(',', ':'))+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
