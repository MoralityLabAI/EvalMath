"""Regenerate the VESC-06/08B exact evidence-acquisition receipt."""
import argparse
import json
from pathlib import Path
from spiral_ln.evaluation_vesc_audit import receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = receipt()
    data['source_sha256'] = {'src/spiral_ln/evaluation_vesc_audit.py': data['source_sha256']}
    data['oracle_check_count'] = data.pop('checks')
    data['checks'] = {'exact_oracle_assertions_passed': data['oracle_check_count'] == 329}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
