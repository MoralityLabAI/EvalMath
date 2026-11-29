"""Regenerate VESC-10's compact receipt, including a digest of all per-root rows."""
import argparse
import hashlib
import json
from pathlib import Path
from spiral_ln.evaluation_vesc_gym import receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    r = receipt()
    root = Path(__file__).resolve().parents[1]
    r['source_sha256'] = {
        p: hashlib.sha256((root/p).read_bytes()).hexdigest() for p in (
            'src/spiral_ln/evaluation_vesc_gym.py',
            'src/spiral_ln/evaluation_vesc_episode.py',
            'tests/test_vesc_gym.py', 'scripts/verify_vesc_gym.py')}
    rows = r.pop('rows')
    r['rows_sha256'] = hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    r['root_count'] = len(rows)
    r['oracle_check_count'] = r.pop('checks')
    r['checks'] = {'exact_oracle_assertions_passed': r['oracle_check_count'] == 1128}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()
