"""Regenerate the compact registered VESC-09 receipt, retaining exact certificates."""
import argparse
import json
from pathlib import Path
from spiral_ln.evaluation_vesc_endogenous import receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = receipt()
    data['source_sha256'] = {'src/spiral_ln/evaluation_vesc_endogenous.py': data['source_sha256']}
    data['oracle_check_count'] = data.pop('checks')
    data['checks'] = {'exact_oracle_assertions_passed': data['oracle_check_count'] == 305}
    # Preserve every value and the complete primal/dual certificate in compact form.
    data['columns'] = ['sizes', 'costs', 'budget', 'invalid', 'fixed_miss', 'minimax_miss', 'allocation_mix', 'least_favorable_mix']
    data['panels'] = [[r[k] if k not in ('allocation_mix', 'least_favorable_mix') else
                       [[x['counts'], x['probability']] for x in r[k]] for k in data['columns']]
                      for r in data['panels']]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, sort_keys=True, separators=(',', ':'))+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
